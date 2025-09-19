"""
Checklist parsing service for extracting requirements from markdown files.

This service parses production readiness checklists in markdown format
and converts them into structured ChecklistItem objects.
"""

import re
from pathlib import Path
from typing import Dict, List, Optional, Set

import structlog

from prodcheck.domain.entities import ChecklistItem, ChecklistCategory
from prodcheck.domain.value_objects import FilePath

logger = structlog.get_logger()


class ChecklistParser:
    """Parses markdown checklist files into structured ChecklistItem objects."""
    
    # Mapping of common section headings to categories
    CATEGORY_MAPPINGS = {
        'ide': ChecklistCategory.IDE,
        'software design': ChecklistCategory.SOFTWARE_DESIGN,
        'infra': ChecklistCategory.INFRASTRUCTURE,
        'infrastructure': ChecklistCategory.INFRASTRUCTURE,
        'docs': ChecklistCategory.DOCUMENTATION,
        'documentation': ChecklistCategory.DOCUMENTATION,
        'security': ChecklistCategory.SECURITY,
        'monitoring': ChecklistCategory.MONITORING,
        'testing': ChecklistCategory.TESTING,
        'tests': ChecklistCategory.TESTING,
        'deployment': ChecklistCategory.INFRASTRUCTURE,
        'deploy': ChecklistCategory.INFRASTRUCTURE,
        'ci/cd': ChecklistCategory.INFRASTRUCTURE,
        'ci': ChecklistCategory.INFRASTRUCTURE,
        'cd': ChecklistCategory.INFRASTRUCTURE,
    }
    
    # Priority indicators in checklist items
    PRIORITY_INDICATORS = {
        1: ['critical', 'high', 'must', 'required', 'essential'],
        2: ['medium', 'should', 'important', 'recommended'],
        3: ['low', 'nice', 'optional', 'could', 'bonus'],
    }
    
    def __init__(self):
        # Regex patterns for parsing
        self.header_pattern = re.compile(r'^(#{1,6})\s+(.+)$', re.MULTILINE)
        self.checklist_pattern = re.compile(
            r'^(\s*)-\s+\[([ x])\]\s+(.+)$', 
            re.MULTILINE | re.IGNORECASE
        )
        self.nested_pattern = re.compile(
            r'^(\s{2,})-\s+\[([ x])\]\s+(.+)$', 
            re.MULTILINE | re.IGNORECASE
        )
    
    async def parse_checklist(self, checklist_path: FilePath) -> List[ChecklistItem]:
        """Parse a markdown checklist file and return ChecklistItem objects."""
        logger.info("Parsing checklist", file_path=str(checklist_path))
        
        if not checklist_path.exists:
            raise FileNotFoundError(f"Checklist file not found: {checklist_path}")
        
        content = await self._read_file_content(checklist_path)
        
        # Parse structure
        sections = self._parse_sections(content)
        items = []
        
        for section_title, section_content in sections.items():
            category = self._determine_category(section_title)
            section_items = self._parse_section_items(
                section_content, 
                category, 
                section_title
            )
            items.extend(section_items)
        
        logger.info("Parsed checklist items", count=len(items))
        return items
    
    async def _read_file_content(self, file_path: FilePath) -> str:
        """Read the content of a file."""
        try:
            with open(file_path.path, 'r', encoding='utf-8') as f:
                return f.read()
        except UnicodeDecodeError:
            # Try with different encodings
            for encoding in ['latin1', 'cp1252']:
                try:
                    with open(file_path.path, 'r', encoding=encoding) as f:
                        return f.read()
                except UnicodeDecodeError:
                    continue
            raise ValueError(f"Could not decode file: {file_path}")
    
    def _parse_sections(self, content: str) -> Dict[str, str]:
        """Parse the markdown content into sections."""
        sections = {}
        current_section = ""
        current_content = []
        
        lines = content.split('\n')
        
        for line in lines:
            header_match = self.header_pattern.match(line)
            
            if header_match:
                # Save previous section
                if current_section:
                    sections[current_section] = '\n'.join(current_content)
                
                # Start new section
                current_section = header_match.group(2).strip()
                current_content = []
            else:
                current_content.append(line)
        
        # Save last section
        if current_section:
            sections[current_section] = '\n'.join(current_content)
        
        return sections
    
    def _parse_section_items(
        self, 
        content: str, 
        category: ChecklistCategory,
        section_title: str
    ) -> List[ChecklistItem]:
        """Parse checklist items from a section's content."""
        items = []
        
        # Find all checklist items
        matches = self.checklist_pattern.findall(content)
        
        for indent, checked, item_text in matches:
            # Skip nested items for now (they'll be handled as sub-items)
            if len(indent) > 0:
                continue
            
            # Parse item details
            title, description, priority, tags = self._parse_item_details(item_text)
            
            # Create checklist item
            item = ChecklistItem(
                title=title,
                description=description,
                category=category,
                priority=priority,
                tags=tags,
                is_required=priority <= 2,  # High and medium priority are required
            )
            
            items.append(item)
        
        return items
    
    def _parse_item_details(self, item_text: str) -> tuple[str, str, int, Set[str]]:
        """Parse details from a checklist item text."""
        # Extract tags (words in parentheses)
        tag_pattern = re.compile(r'\(([^)]+)\)')
        tag_matches = tag_pattern.findall(item_text)
        tags = set()
        
        for tag_match in tag_matches:
            # Split comma-separated tags
            item_tags = [tag.strip().lower() for tag in tag_match.split(',')]
            tags.update(item_tags)
        
        # Remove tag text from item
        clean_text = tag_pattern.sub('', item_text).strip()
        
        # Split title and description
        if ' - ' in clean_text:
            title, description = clean_text.split(' - ', 1)
        elif ': ' in clean_text:
            title, description = clean_text.split(': ', 1)
        else:
            title = clean_text
            description = ""
        
        title = title.strip()
        description = description.strip()
        
        # Determine priority based on keywords
        priority = self._determine_priority(title, description, tags)
        
        return title, description, priority, tags
    
    def _determine_category(self, section_title: str) -> ChecklistCategory:
        """Determine the category based on section title."""
        section_lower = section_title.lower()
        
        for keyword, category in self.CATEGORY_MAPPINGS.items():
            if keyword in section_lower:
                return category
        
        # Default category
        return ChecklistCategory.SOFTWARE_DESIGN
    
    def _determine_priority(
        self, 
        title: str, 
        description: str, 
        tags: Set[str]
    ) -> int:
        """Determine the priority level of a checklist item."""
        text_to_check = f"{title} {description}".lower()
        
        # Check tags first
        for tag in tags:
            for priority, indicators in self.PRIORITY_INDICATORS.items():
                if tag in indicators:
                    return priority
        
        # Check text content
        for priority, indicators in self.PRIORITY_INDICATORS.items():
            for indicator in indicators:
                if indicator in text_to_check:
                    return priority
        
        # Default to medium priority
        return 2
    
    def validate_checklist(self, items: List[ChecklistItem]) -> List[str]:
        """Validate a parsed checklist and return any issues."""
        issues = []
        
        if not items:
            issues.append("Checklist is empty")
            return issues
        
        # Check for duplicate titles
        titles = [item.title for item in items]
        duplicates = set([title for title in titles if titles.count(title) > 1])
        if duplicates:
            issues.append(f"Duplicate checklist items: {', '.join(duplicates)}")
        
        # Check for missing categories
        categories = set(item.category for item in items)
        essential_categories = {
            ChecklistCategory.SOFTWARE_DESIGN,
            ChecklistCategory.INFRASTRUCTURE,
        }
        missing_categories = essential_categories - categories
        if missing_categories:
            cat_names = [cat.value for cat in missing_categories]
            issues.append(f"Missing essential categories: {', '.join(cat_names)}")
        
        # Check for items without descriptions
        items_without_desc = [
            item.title for item in items 
            if not item.description and item.priority <= 2
        ]
        if items_without_desc:
            issues.append(
                f"High/medium priority items missing descriptions: "
                f"{', '.join(items_without_desc[:3])}..."
            )
        
        return issues
    
    def get_checklist_summary(self, items: List[ChecklistItem]) -> Dict[str, int]:
        """Get a summary of the checklist."""
        summary = {
            'total_items': len(items),
            'required_items': len([i for i in items if i.is_required]),
            'optional_items': len([i for i in items if not i.is_required]),
            'high_priority': len([i for i in items if i.priority == 1]),
            'medium_priority': len([i for i in items if i.priority == 2]),
            'low_priority': len([i for i in items if i.priority == 3]),
        }
        
        # Add category breakdown
        for category in ChecklistCategory:
            count = len([i for i in items if i.category == category])
            summary[f'{category.value}_items'] = count
        
        return summary
