"""
Project analysis service for discovering and analyzing project structure.

This service implements the smart file filtering strategy to efficiently
analyze projects while respecting token limits and performance constraints.
"""

import asyncio
import mimetypes
from pathlib import Path
from typing import Dict, List, Optional, Set

import aiofiles
import structlog

from prodcheck.domain.entities import FileInfo, ProjectStructure, ProjectType
from prodcheck.domain.value_objects import FilePath, FileSize, IgnorePatterns

logger = structlog.get_logger()


class ProjectAnalyzer:
    """Analyzes project structure and identifies relevant files."""
    
    # Priority file patterns for different categories
    PRIORITY_PATTERNS = {
        'infrastructure': [
            'docker-compose.yml', 'docker-compose.yaml',
            'Dockerfile', 'Dockerfile.*',
            'nginx.conf', 'nginx.*.conf',
            'k8s/**/*.yaml', 'k8s/**/*.yml',
            'kubernetes/**/*.yaml', 'kubernetes/**/*.yml',
            'helm/**/*.yaml', 'helm/**/*.yml',
            'terraform/**/*.tf',
            'ansible/**/*.yml', 'ansible/**/*.yaml',
        ],
        'ci_cd': [
            '.github/**/*.yml', '.github/**/*.yaml',
            '.gitlab-ci.yml', '.gitlab/**/*.yml',
            'Jenkinsfile', 'jenkins/**/*',
            '.circleci/**/*.yml',
            '.travis.yml',
            'azure-pipelines.yml',
            'buildspec.yml',
        ],
        'dependencies': [
            'requirements.txt', 'requirements-*.txt',
            'package.json', 'package-lock.json',
            'yarn.lock', 'pnpm-lock.yaml',
            'go.mod', 'go.sum',
            'Cargo.toml', 'Cargo.lock',
            'pom.xml', 'build.gradle',
            'Pipfile', 'Pipfile.lock',
            'poetry.lock', 'pyproject.toml',
        ],
        'configuration': [
            'config.py', 'config.js', 'config.json',
            'settings.py', 'settings.js', 'settings.json',
            'app.config', 'web.config',
            '.env.example', '.env.template',
            'application.yml', 'application.yaml',
            'application.properties',
        ],
        'documentation': [
            'README.md', 'README.rst', 'README.txt',
            'docs/**/*.md', 'docs/**/*.rst',
            'CHANGELOG.md', 'CHANGELOG.rst',
            'CONTRIBUTING.md', 'LICENSE', 'LICENSE.txt',
            'API.md', 'ARCHITECTURE.md',
        ],
        'monitoring': [
            'prometheus.yml', 'prometheus/**/*.yml',
            'grafana/**/*.json', 'grafana/**/*.yml',
            'alertmanager.yml', 'alertmanager/**/*.yml',
            'tempo.yaml', 'tempo/**/*.yaml',
            'jaeger.yml', 'jaeger/**/*.yml',
            'otel-collector.yml', 'otel-collector/**/*.yml',
        ],
        'security': [
            '.gitignore', '.dockerignore',
            'secrets.yml', 'secrets/**/*.yml',
            'vault.yml', 'vault/**/*.yml',
            'auth.py', 'auth.js',
            'middleware.py', 'middleware.js',
        ],
        'testing': [
            'test_*.py', '*_test.py', 'tests/**/*.py',
            '*.test.js', '*.spec.js', 'test/**/*.js',
            '*_test.go', '*Test.java',
            'pytest.ini', 'tox.ini',
            'jest.config.js', 'karma.conf.js',
        ],
    }
    
    # Project type detection patterns
    PROJECT_TYPE_INDICATORS = {
        ProjectType.PYTHON: {
            'files': ['requirements.txt', 'setup.py', 'pyproject.toml', 'Pipfile'],
            'extensions': ['.py'],
            'directories': ['__pycache__', '.venv', 'venv'],
        },
        ProjectType.NODEJS: {
            'files': ['package.json', 'yarn.lock', 'pnpm-lock.yaml'],
            'extensions': ['.js', '.ts', '.jsx', '.tsx'],
            'directories': ['node_modules', '.npm'],
        },
        ProjectType.GO: {
            'files': ['go.mod', 'go.sum'],
            'extensions': ['.go'],
            'directories': ['vendor'],
        },
        ProjectType.RUST: {
            'files': ['Cargo.toml', 'Cargo.lock'],
            'extensions': ['.rs'],
            'directories': ['target'],
        },
        ProjectType.JAVA: {
            'files': ['pom.xml', 'build.gradle', 'gradlew'],
            'extensions': ['.java', '.kt', '.scala'],
            'directories': ['target', 'build'],
        },
        ProjectType.DOCKER: {
            'files': ['Dockerfile', 'docker-compose.yml', 'docker-compose.yaml'],
            'extensions': [],
            'directories': [],
        },
    }
    
    def __init__(
        self,
        ignore_patterns: Optional[IgnorePatterns] = None,
        max_file_size_mb: float = 1.0,
        include_hidden: bool = False,
    ):
        self.ignore_patterns = ignore_patterns or IgnorePatterns.default()
        self.max_file_size = FileSize(int(max_file_size_mb * 1024 * 1024))
        self.include_hidden = include_hidden
    
    async def analyze_project(self, project_path: FilePath) -> ProjectStructure:
        """Analyze a project and return its structure."""
        logger.info("Starting project analysis", project_path=str(project_path))
        
        if not project_path.exists:
            raise ValueError(f"Project path does not exist: {project_path}")
        
        if not project_path.is_dir:
            raise ValueError(f"Project path is not a directory: {project_path}")
        
        # Discover all files
        all_files = await self._discover_files(project_path)
        logger.info("Discovered files", count=len(all_files))
        
        # Filter files based on ignore patterns and size
        filtered_files = await self._filter_files(all_files)
        logger.info("Filtered files", count=len(filtered_files))
        
        # Detect project type
        project_type = self._detect_project_type(filtered_files)
        logger.info("Detected project type", project_type=project_type.value)
        
        # Discover technologies
        technologies = self._discover_technologies(filtered_files)
        
        # Calculate total size
        total_size = sum(f.size_bytes for f in filtered_files)
        
        return ProjectStructure(
            root_path=project_path.path,
            project_type=project_type,
            files=filtered_files,
            ignored_patterns=self.ignore_patterns.patterns,
            total_files=len(filtered_files),
            total_size_bytes=total_size,
            discovered_technologies=technologies,
        )
    
    async def get_priority_files(
        self,
        project_structure: ProjectStructure,
        categories: Optional[List[str]] = None,
    ) -> Dict[str, List[FileInfo]]:
        """Get priority files organized by category."""
        if categories is None:
            categories = list(self.PRIORITY_PATTERNS.keys())
        
        priority_files = {}
        
        for category in categories:
            if category not in self.PRIORITY_PATTERNS:
                continue
            
            category_files = []
            patterns = self.PRIORITY_PATTERNS[category]
            
            for pattern in patterns:
                matching_files = project_structure.get_files_by_pattern(pattern)
                category_files.extend(matching_files)
            
            # Remove duplicates while preserving order
            seen = set()
            unique_files = []
            for file_info in category_files:
                if file_info.path not in seen:
                    seen.add(file_info.path)
                    unique_files.append(file_info)
            
            priority_files[category] = unique_files
        
        return priority_files
    
    async def _discover_files(self, project_path: FilePath) -> List[FileInfo]:
        """Recursively discover all files in the project."""
        files = []
        
        async def _scan_directory(dir_path: Path) -> None:
            try:
                for item in dir_path.iterdir():
                    # Skip hidden files/directories unless explicitly included
                    if not self.include_hidden and item.name.startswith('.'):
                        continue
                    
                    if item.is_file():
                        try:
                            stat = item.stat()
                            file_info = FileInfo(
                                path=item,
                                size_bytes=stat.st_size,
                                is_binary=self._is_binary_file(item),
                                mime_type=mimetypes.guess_type(str(item))[0],
                            )
                            files.append(file_info)
                        except (OSError, PermissionError):
                            # Skip files we can't access
                            continue
                    
                    elif item.is_dir():
                        # Recursively scan subdirectories
                        await _scan_directory(item)
            
            except (OSError, PermissionError):
                # Skip directories we can't access
                pass
        
        await _scan_directory(project_path.path)
        return files
    
    async def _filter_files(self, files: List[FileInfo]) -> List[FileInfo]:
        """Filter files based on ignore patterns and size constraints."""
        filtered = []
        
        for file_info in files:
            file_path = FilePath(file_info.path)
            
            # Check ignore patterns
            if self.ignore_patterns.should_ignore(file_path):
                continue
            
            # Check file size
            if FileSize(file_info.size_bytes) > self.max_file_size:
                continue
            
            # Add content preview for text files
            if not file_info.is_binary:
                try:
                    async with aiofiles.open(file_info.path, 'r', encoding='utf-8') as f:
                        content = await f.read(500)  # First 500 characters
                        file_info.content_preview = content
                except (UnicodeDecodeError, OSError):
                    # Treat as binary if we can't read as text
                    file_info.is_binary = True
            
            filtered.append(file_info)
        
        return filtered
    
    def _detect_project_type(self, files: List[FileInfo]) -> ProjectType:
        """Detect the primary project type based on files."""
        type_scores = {project_type: 0 for project_type in ProjectType}
        
        for file_info in files:
            file_path = Path(file_info.path)
            
            for project_type, indicators in self.PROJECT_TYPE_INDICATORS.items():
                # Check file names
                if file_path.name in indicators['files']:
                    type_scores[project_type] += 10
                
                # Check extensions
                if file_path.suffix in indicators['extensions']:
                    type_scores[project_type] += 1
                
                # Check if file is in project-specific directory
                for directory in indicators['directories']:
                    if directory in str(file_path):
                        type_scores[project_type] += 5
        
        # Return the type with the highest score
        best_type = max(type_scores.items(), key=lambda x: x[1])
        return best_type[0] if best_type[1] > 0 else ProjectType.UNKNOWN
    
    def _discover_technologies(self, files: List[FileInfo]) -> Set[str]:
        """Discover technologies used in the project."""
        technologies = set()
        
        technology_patterns = {
            'Docker': ['Dockerfile', 'docker-compose.yml', 'docker-compose.yaml'],
            'Kubernetes': ['k8s/', 'kubernetes/', '*.yaml', '*.yml'],
            'Terraform': ['*.tf', 'terraform/'],
            'Ansible': ['ansible/', 'playbook.yml'],
            'Prometheus': ['prometheus.yml', 'prometheus/'],
            'Grafana': ['grafana/', 'dashboard.json'],
            'Nginx': ['nginx.conf', 'nginx/'],
            'PostgreSQL': ['postgresql/', 'postgres/', '*.sql'],
            'Redis': ['redis.conf', 'redis/'],
            'MongoDB': ['mongodb/', 'mongo/'],
            'Flask': ['app.py', 'wsgi.py', 'flask'],
            'FastAPI': ['main.py', 'fastapi'],
            'Django': ['manage.py', 'django'],
            'React': ['package.json', 'react', '*.jsx', '*.tsx'],
            'Vue': ['vue.config.js', 'vue', '*.vue'],
            'Angular': ['angular.json', 'angular', 'ng'],
        }
        
        for tech, patterns in technology_patterns.items():
            for file_info in files:
                file_path_str = str(file_info.path).lower()
                
                for pattern in patterns:
                    if pattern.lower() in file_path_str:
                        technologies.add(tech)
                        break
        
        return technologies
    
    def _is_binary_file(self, file_path: Path) -> bool:
        """Check if a file is binary."""
        # Common binary extensions
        binary_extensions = {
            '.pyc', '.pyo', '.so', '.dll', '.exe', '.bin',
            '.jpg', '.jpeg', '.png', '.gif', '.bmp', '.ico',
            '.mp3', '.mp4', '.avi', '.mov', '.wmv',
            '.pdf', '.doc', '.docx', '.xls', '.xlsx',
            '.zip', '.tar', '.gz', '.bz2', '.7z',
            '.db', '.sqlite', '.sqlite3',
        }
        
        if file_path.suffix.lower() in binary_extensions:
            return True
        
        # Try to read first few bytes to detect binary content
        try:
            with open(file_path, 'rb') as f:
                chunk = f.read(1024)
                # If we find null bytes, it's likely binary
                return b'\0' in chunk
        except (OSError, PermissionError):
            return True  # Assume binary if we can't read
        
        return False
