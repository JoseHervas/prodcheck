"""
OpenAI client for AI-powered project assessment.

This module provides a sophisticated interface to OpenAI's API for analyzing
projects against production readiness checklists.
"""

import asyncio
import json
from typing import Any, Dict, List, Optional, Union

import openai
import structlog
from openai import AsyncOpenAI

from prodcheck.domain.entities import (
    AssessmentEvidence,
    ChecklistItem,
    ComplianceStatus,
    FileInfo,
    ItemAssessmentResult,
    ProjectStructure,
)
from prodcheck.domain.value_objects import ConfidenceScore, ModelConfig

logger = structlog.get_logger()


class OpenAIAssessmentClient:
    """Client for OpenAI-powered project assessment."""
    
    def __init__(self, api_key: str, model_config: Optional[ModelConfig] = None):
        self.client = AsyncOpenAI(api_key=api_key)
        self.model_config = model_config or ModelConfig.for_analysis()
        
    async def assess_checklist_items(
        self,
        items: List[ChecklistItem],
        project_structure: ProjectStructure,
        priority_files: Dict[str, List[FileInfo]],
    ) -> List[ItemAssessmentResult]:
        """Assess multiple checklist items against a project."""
        logger.info("Starting OpenAI assessment", item_count=len(items))
        
        # Group items by category for efficient processing
        items_by_category = self._group_items_by_category(items)
        
        all_results = []
        
        # For small checklists, do everything in one call for maximum speed
        total_items = len(items)
        if total_items <= 15:  # Reduced threshold for reliability
            logger.info("Small checklist detected, using single API call optimization", total_items=total_items)
            
            # Get all relevant files at once
            all_relevant_files = []
            for category in items_by_category.keys():
                relevant_files = self._get_relevant_files_for_category(
                    category, priority_files, project_structure
                )
                all_relevant_files.extend(relevant_files)
            
            # Remove duplicates
            seen = set()
            unique_files = []
            for file_info in all_relevant_files:
                if file_info.path not in seen:
                    seen.add(file_info.path)
                    unique_files.append(file_info)
            
            # Assess all items at once
            try:
                all_results = await self._assess_item_batch(
                    items, project_structure, unique_files[:5]  # Top 5 files
                )
                logger.info("Completed single-call assessment", total_results=len(all_results))
                return all_results
            except Exception as e:
                logger.warning("Single-call assessment failed, falling back to category-based", error=str(e))
        
        # Fallback to category-based processing for larger checklists
        for category, category_items in items_by_category.items():
            logger.info("Assessing category", category=category.value, items=len(category_items))
            
            # Get relevant files for this category
            relevant_files = self._get_relevant_files_for_category(
                category, priority_files, project_structure
            )
            
            # Smart batch sizing based on total items
            if total_items <= 50:
                batch_size = 10  # Small batches for medium checklists
            else:
                batch_size = 8   # Even smaller batches for large checklists
            for i in range(0, len(category_items), batch_size):
                batch = category_items[i:i + batch_size]
                
                try:
                    batch_results = await self._assess_item_batch(
                        batch, project_structure, relevant_files
                    )
                    all_results.extend(batch_results)
                except Exception as e:
                    logger.error("Error assessing batch", error=str(e), category=category.value)
                    # Create unknown status results for failed batch
                    for item in batch:
                        result = ItemAssessmentResult(
                            item=item,
                            status=ComplianceStatus.UNKNOWN,
                            evidence=AssessmentEvidence(
                                reasoning=f"Assessment failed: {str(e)}",
                                confidence_score=0.0,
                            ),
                            recommendations=["Manual review required due to assessment error"],
                        )
                        all_results.append(result)
                
                # Dynamic rate limiting based on batch size
                if total_items <= 15:
                    await asyncio.sleep(0.05)  # Very fast for tiny checklists
                elif total_items <= 50:
                    await asyncio.sleep(0.2)   # Moderate for medium checklists  
                else:
                    await asyncio.sleep(0.3)   # Slightly slower for large checklists
        
        logger.info("Completed OpenAI assessment", total_results=len(all_results))
        return all_results
    
    async def _assess_item_batch(
        self,
        items: List[ChecklistItem],
        project_structure: ProjectStructure,
        relevant_files: List[FileInfo],
    ) -> List[ItemAssessmentResult]:
        """Assess a batch of checklist items."""
        
        # Prepare context
        context = self._build_assessment_context(
            project_structure, relevant_files
        )
        
        # Create assessment prompt
        prompt = self._create_assessment_prompt(items, context)
        
        try:
            # Handle model-specific parameters
            api_params = {}
            
            # Token parameter (varies by model)
            if "o4" in self.model_config.model_name or "o1" in self.model_config.model_name:
                api_params["max_completion_tokens"] = self.model_config.max_tokens
            else:
                api_params["max_tokens"] = self.model_config.max_tokens
            
            # Temperature parameter (some models only support default)
            if "o4" in self.model_config.model_name or "o1" in self.model_config.model_name:
                # These models only support default temperature (1)
                pass  # Don't set temperature, use default
            else:
                api_params["temperature"] = self.model_config.temperature
            
            # Response format (supported by most newer models)
            if ("gpt-3.5-turbo" in self.model_config.model_name or 
                "gpt-4" not in self.model_config.model_name or
                "gpt-4-turbo" in self.model_config.model_name or
                "gpt-4o" in self.model_config.model_name):
                api_params["response_format"] = {"type": "json_object"}
            
            response = await self.client.chat.completions.create(
                model=self.model_config.model_name,
                messages=[
                    {
                        "role": "system",
                        "content": self._get_system_prompt(),
                    },
                    {
                        "role": "user", 
                        "content": prompt,
                    }
                ],
                **api_params,
            )
            
            # Parse response
            response_content = response.choices[0].message.content
            if not response_content:
                raise ValueError("Empty response from OpenAI")
            
            assessment_data = json.loads(response_content)
            return self._parse_assessment_response(items, assessment_data)
            
        except json.JSONDecodeError as e:
            logger.error("Failed to parse OpenAI response", error=str(e))
            raise ValueError(f"Invalid JSON response from OpenAI: {e}")
        except Exception as e:
            logger.error("OpenAI API error", error=str(e))
            raise
    
    def _get_system_prompt(self) -> str:
        """Get the system prompt for the AI assistant."""
        return """Expert software architect assessing production readiness. 

Analyze each checklist item against the project and respond with JSON:

{
  "assessments": [
    {
      "item_id": "string",
      "status": "compliant|non_compliant|partial|not_applicable",
      "confidence": 0.8,
      "evidence": {
        "file_paths": ["file1.py"],
        "reasoning": "Brief reasoning"
      },
      "recommendations": ["action1", "action2"]
    }
  ]
}

Be fast and practical. Focus on file existence and obvious indicators."""
    
    def _create_assessment_prompt(
        self, 
        items: List[ChecklistItem], 
        context: Dict[str, Any]
    ) -> str:
        """Create the assessment prompt for OpenAI."""
        
        # Format checklist items
        items_text = "\n".join([
            f"ID: {item.id}\n"
            f"Title: {item.title}\n"
            f"Description: {item.description}\n"
            f"Category: {item.category.value}\n"
            f"Priority: {item.priority}\n"
            f"---"
            for item in items
        ])
        
        # Format project context
        context_text = f"""
PROJECT STRUCTURE:
- Type: {context['project_type']}
- Total Files: {context['total_files']}
- Technologies: {', '.join(context['technologies'])}

RELEVANT FILES:
{context['files_summary']}

SELECTED FILE CONTENTS:
{context['file_contents']}
"""
        
        return f"""
Please assess the following checklist items against the provided project:

CHECKLIST ITEMS TO ASSESS:
{items_text}

{context_text}

Analyze each checklist item thoroughly and provide your assessment in the required JSON format.
"""
    
    def _build_assessment_context(
        self,
        project_structure: ProjectStructure,
        relevant_files: List[FileInfo],
    ) -> Dict[str, Any]:
        """Build context information for assessment."""
        
        # Summarize project structure
        files_summary = "\n".join([
            f"- {file_info.relative_path} ({file_info.size_mb:.2f}MB)"
            for file_info in relevant_files[:20]  # Limit to first 20 files
        ])
        
        if len(relevant_files) > 20:
            files_summary += f"\n... and {len(relevant_files) - 20} more files"
        
        # Include minimal file content for maximum speed
        file_contents = ""
        for file_info in relevant_files[:2]:  # Reduced from 5 to 2 files
            if not file_info.is_binary and file_info.content_preview:
                file_contents += f"\n=== {file_info.relative_path} ===\n"
                file_contents += file_info.content_preview[:200]  # Reduced from 500 to 200 chars
                file_contents += "\n"
        
        return {
            'project_type': project_structure.project_type.value,
            'total_files': project_structure.total_files,
            'technologies': list(project_structure.discovered_technologies),
            'files_summary': files_summary,
            'file_contents': file_contents,
        }
    
    def _group_items_by_category(
        self, items: List[ChecklistItem]
    ) -> Dict[Any, List[ChecklistItem]]:
        """Group checklist items by category."""
        from collections import defaultdict
        groups = defaultdict(list)
        
        for item in items:
            groups[item.category].append(item)
        
        return dict(groups)
    
    def _get_relevant_files_for_category(
        self,
        category: Any,
        priority_files: Dict[str, List[FileInfo]],
        project_structure: ProjectStructure,
    ) -> List[FileInfo]:
        """Get files relevant to a specific category."""
        relevant_files = []
        
        # Category to file type mapping
        category_mappings = {
            'ide': ['configuration'],
            'software_design': ['dependencies', 'configuration'],
            'infrastructure': ['infrastructure', 'ci_cd', 'monitoring'],
            'documentation': ['documentation'],
            'security': ['security', 'configuration'],
            'monitoring': ['monitoring', 'infrastructure'],
            'testing': ['testing'],
        }
        
        category_key = category.value if hasattr(category, 'value') else str(category)
        
        # Get relevant file categories
        file_categories = category_mappings.get(category_key, ['configuration'])
        
        for file_category in file_categories:
            if file_category in priority_files:
                relevant_files.extend(priority_files[file_category])
        
        # Always include some core project files
        core_patterns = ['README*', 'requirements.txt', 'package.json', 'go.mod']
        for pattern in core_patterns:
            matching_files = project_structure.get_files_by_pattern(pattern)
            relevant_files.extend(matching_files)
        
        # Remove duplicates while preserving order
        seen = set()
        unique_files = []
        for file_info in relevant_files:
            if file_info.path not in seen:
                seen.add(file_info.path)
                unique_files.append(file_info)
        
        return unique_files[:3]  # Reduced from 8 to 3 for maximum speed
    
    def _parse_assessment_response(
        self,
        items: List[ChecklistItem],
        response_data: Dict[str, Any],
    ) -> List[ItemAssessmentResult]:
        """Parse the OpenAI response into ItemAssessmentResult objects."""
        results = []
        
        # Create lookup for items by ID
        items_by_id = {item.id: item for item in items}
        
        assessments = response_data.get('assessments', [])
        
        for assessment in assessments:
            item_id = assessment.get('item_id')
            if item_id not in items_by_id:
                logger.warning("Unknown item ID in response", item_id=item_id)
                continue
            
            item = items_by_id[item_id]
            
            # Parse compliance status
            status_str = assessment.get('status', 'unknown')
            try:
                status = ComplianceStatus(status_str)
            except ValueError:
                logger.warning("Invalid status in response", status=status_str)
                status = ComplianceStatus.UNKNOWN
            
            # Parse evidence
            evidence_data = assessment.get('evidence', {})
            evidence = AssessmentEvidence(
                file_paths=evidence_data.get('file_paths', []),
                code_snippets=evidence_data.get('code_snippets', []),
                reasoning=evidence_data.get('reasoning', ''),
                confidence_score=assessment.get('confidence', 0.0),
            )
            
            # Parse recommendations
            recommendations = assessment.get('recommendations', [])
            
            result = ItemAssessmentResult(
                item=item,
                status=status,
                evidence=evidence,
                recommendations=recommendations,
            )
            
            results.append(result)
        
        # Handle any items that weren't in the response
        assessed_ids = {assessment.get('item_id') for assessment in assessments}
        for item in items:
            if item.id not in assessed_ids:
                logger.warning("Item not assessed by AI", item_id=item.id)
                result = ItemAssessmentResult(
                    item=item,
                    status=ComplianceStatus.UNKNOWN,
                    evidence=AssessmentEvidence(
                        reasoning="Item was not assessed by AI",
                        confidence_score=0.0,
                    ),
                    recommendations=["Manual review required"],
                )
                results.append(result)
        
        return results
