"""Template library management."""

import os
import yaml
from pathlib import Path
from typing import Dict, List, Optional
from jinja2 import Environment, FileSystemLoader, Template

from .models import TemplateMetadata


class TemplateLibrary:
    """Manages template loading, metadata, and Jinja2 environment."""

    def __init__(self, templates_dir: Optional[str] = None, metadata_dir: Optional[str] = None):
        """Initialize the template library.
        
        Args:
            templates_dir: Directory containing Jinja2 templates
            metadata_dir: Directory containing YAML metadata files
        """
        # Default to package directories if not specified
        base_dir = Path(__file__).parent.parent
        self.templates_dir = Path(templates_dir or base_dir / "templates")
        self.metadata_dir = Path(metadata_dir or base_dir / "metadata")
        
        # Initialize Jinja2 environment
        self.jinja_env = Environment(
            loader=FileSystemLoader(str(self.templates_dir)),
            trim_blocks=True,
            lstrip_blocks=True,
        )
        
        # Cache for templates and metadata
        self._templates: Dict[str, Template] = {}
        self._metadata: Dict[str, TemplateMetadata] = {}
        
        # Load available templates and metadata
        self._load_templates()

    def _load_templates(self) -> None:
        """Load all available templates and their metadata."""
        # Load Jinja2 templates
        if self.templates_dir.exists():
            for template_file in self.templates_dir.glob("*.j2"):
                template_name = template_file.stem
                try:
                    self._templates[template_name] = self.jinja_env.get_template(template_file.name)
                except Exception as e:
                    print(f"Warning: Failed to load template {template_name}: {e}")
        
        # Load metadata
        if self.metadata_dir.exists():
            for metadata_file in self.metadata_dir.glob("*.yaml"):
                template_name = metadata_file.stem
                try:
                    with open(metadata_file, 'r', encoding='utf-8') as f:
                        metadata_dict = yaml.safe_load(f)
                        self._metadata[template_name] = TemplateMetadata(**metadata_dict)
                except Exception as e:
                    print(f"Warning: Failed to load metadata for {template_name}: {e}")

    def get_template(self, name: str) -> Optional[Template]:
        """Get a Jinja2 template by name."""
        return self._templates.get(name)

    def get_metadata(self, name: str) -> Optional[TemplateMetadata]:
        """Get template metadata by name."""
        return self._metadata.get(name)

    def list_templates(self) -> List[str]:
        """List all available template names."""
        return list(self._templates.keys())

    def list_templates_by_category(self, category: str) -> List[str]:
        """List templates by category."""
        return [
            name for name, metadata in self._metadata.items()
            if metadata.category == category and name in self._templates
        ]

    def get_categories(self) -> List[str]:
        """Get all available categories."""
        categories = set()
        for metadata in self._metadata.values():
            categories.add(metadata.category)
        return sorted(list(categories))

    def template_exists(self, name: str) -> bool:
        """Check if a template exists."""
        return name in self._templates

    def metadata_exists(self, name: str) -> bool:
        """Check if metadata exists for a template."""
        return name in self._metadata

    def validate_template_integrity(self, name: str) -> bool:
        """Validate that template and metadata are consistent."""
        template = self.get_template(name)
        metadata = self.get_metadata(name)
        
        if not template and not metadata:
            return False  # Neither exists
        
        if template and not metadata:
            print(f"Warning: Template {name} exists but no metadata found")
            return False
        
        if metadata and not template:
            print(f"Warning: Metadata for {name} exists but no template found")
            return False
        
        return True

    def get_template_info(self, name: str) -> Optional[Dict[str, Any]]:
        """Get comprehensive information about a template."""
        if not self.template_exists(name):
            return None
        
        metadata = self.get_metadata(name)
        if not metadata:
            return None
        
        return {
            "name": metadata.name,
            "description": metadata.description,
            "category": metadata.category,
            "version": metadata.version,
            "parameters": [
                {
                    "name": param.name,
                    "type": param.type.value,
                    "required": param.required,
                    "default": param.default,
                    "description": param.description
                }
                for param in metadata.parameters
            ],
            "tags": metadata.tags,
            "usage_examples": metadata.usage_examples,
            "recommender_config": metadata.recommender_config,
            "rl_config": metadata.rl_config
        }

    def reload(self) -> None:
        """Reload all templates and metadata."""
        self._templates.clear()
        self._metadata.clear()
        self._load_templates()