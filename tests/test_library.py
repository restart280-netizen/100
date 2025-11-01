"""Test template library functionality."""

import pytest
import tempfile
import shutil
from pathlib import Path

from template_library.core.library import TemplateLibrary


class TestTemplateLibrary:
    """Test TemplateLibrary class."""

    def setup_method(self):
        """Set up test environment."""
        # Create temporary directories for templates and metadata
        self.temp_dir = Path(tempfile.mkdtemp())
        self.templates_dir = self.temp_dir / "templates"
        self.metadata_dir = self.temp_dir / "metadata"
        
        self.templates_dir.mkdir()
        self.metadata_dir.mkdir()
        
        # Create test template
        test_template = self.templates_dir / "test_template.j2"
        test_template.write_text("Hello {{ name }}!")
        
        # Create test metadata
        test_metadata = self.metadata_dir / "test_template.yaml"
        test_metadata.write_text("""
name: test_template
description: A test template
category: test
parameters:
  - name: name
    type: string
    required: true
    description: User name
""")
        
        # Create template without metadata
        orphan_template = self.templates_dir / "orphan_template.j2"
        orphan_template.write_text("Orphan template content")
        
        # Create metadata without template
        orphan_metadata = self.metadata_dir / "orphan_metadata.yaml"
        orphan_metadata.write_text("""
name: orphan_metadata
description: Orphan metadata
category: test
parameters: []
""")

    def teardown_method(self):
        """Clean up test environment."""
        shutil.rmtree(self.temp_dir)

    def test_library_initialization_with_custom_paths(self):
        """Test library initialization with custom paths."""
        library = TemplateLibrary(
            templates_dir=str(self.templates_dir),
            metadata_dir=str(self.metadata_dir)
        )
        
        assert library.templates_dir == self.templates_dir
        assert library.metadata_dir == self.metadata_dir

    def test_library_initialization_with_default_paths(self):
        """Test library initialization with default paths."""
        library = TemplateLibrary()
        
        # Should use package default paths
        assert library.templates_dir.name == "templates"
        assert library.metadata_dir.name == "metadata"

    def test_get_template(self):
        """Test getting a template."""
        library = TemplateLibrary(
            templates_dir=str(self.templates_dir),
            metadata_dir=str(self.metadata_dir)
        )
        
        template = library.get_template("test_template")
        assert template is not None
        rendered = template.render(name="World")
        assert "Hello World!" in rendered

    def test_get_nonexistent_template(self):
        """Test getting a nonexistent template."""
        library = TemplateLibrary(
            templates_dir=str(self.templates_dir),
            metadata_dir=str(self.metadata_dir)
        )
        
        template = library.get_template("nonexistent")
        assert template is None

    def test_get_metadata(self):
        """Test getting template metadata."""
        library = TemplateLibrary(
            templates_dir=str(self.templates_dir),
            metadata_dir=str(self.metadata_dir)
        )
        
        metadata = library.get_metadata("test_template")
        assert metadata is not None
        assert metadata.name == "test_template"
        assert metadata.description == "A test template"
        assert metadata.category == "test"
        assert len(metadata.parameters) == 1

    def test_get_nonexistent_metadata(self):
        """Test getting nonexistent metadata."""
        library = TemplateLibrary(
            templates_dir=str(self.templates_dir),
            metadata_dir=str(self.metadata_dir)
        )
        
        metadata = library.get_metadata("nonexistent")
        assert metadata is None

    def test_list_templates(self):
        """Test listing all templates."""
        library = TemplateLibrary(
            templates_dir=str(self.templates_dir),
            metadata_dir=str(self.metadata_dir)
        )
        
        templates = library.list_templates()
        assert len(templates) == 2
        assert "test_template" in templates
        assert "orphan_template" in templates

    def test_list_templates_by_category(self):
        """Test listing templates by category."""
        library = TemplateLibrary(
            templates_dir=str(self.templates_dir),
            metadata_dir=str(self.metadata_dir)
        )
        
        test_templates = library.list_templates_by_category("test")
        assert len(test_templates) == 1
        assert "test_template" in test_templates
        
        other_templates = library.list_templates_by_category("other")
        assert len(other_templates) == 0

    def test_get_categories(self):
        """Test getting all categories."""
        library = TemplateLibrary(
            templates_dir=str(self.templates_dir),
            metadata_dir=str(self.metadata_dir)
        )
        
        categories = library.get_categories()
        assert len(categories) == 1
        assert "test" in categories

    def test_template_exists(self):
        """Test checking if template exists."""
        library = TemplateLibrary(
            templates_dir=str(self.templates_dir),
            metadata_dir=str(self.metadata_dir)
        )
        
        assert library.template_exists("test_template") is True
        assert library.template_exists("nonexistent") is False

    def test_metadata_exists(self):
        """Test checking if metadata exists."""
        library = TemplateLibrary(
            templates_dir=str(self.templates_dir),
            metadata_dir=str(self.metadata_dir)
        )
        
        assert library.metadata_exists("test_template") is True
        assert library.metadata_exists("nonexistent") is False

    def test_validate_template_integrity_valid(self):
        """Test template integrity validation for valid template."""
        library = TemplateLibrary(
            templates_dir=str(self.templates_dir),
            metadata_dir=str(self.metadata_dir)
        )
        
        assert library.validate_template_integrity("test_template") is True

    def test_validate_template_integrity_orphan_template(self):
        """Test template integrity validation for orphan template."""
        library = TemplateLibrary(
            templates_dir=str(self.templates_dir),
            metadata_dir=str(self.metadata_dir)
        )
        
        assert library.validate_template_integrity("orphan_template") is False

    def test_validate_template_integrity_orphan_metadata(self):
        """Test template integrity validation for orphan metadata."""
        library = TemplateLibrary(
            templates_dir=str(self.templates_dir),
            metadata_dir=str(self.metadata_dir)
        )
        
        assert library.validate_template_integrity("orphan_metadata") is False

    def test_validate_template_integrity_nonexistent(self):
        """Test template integrity validation for nonexistent template."""
        library = TemplateLibrary(
            templates_dir=str(self.templates_dir),
            metadata_dir=str(self.metadata_dir)
        )
        
        assert library.validate_template_integrity("nonexistent") is False

    def test_get_template_info(self):
        """Test getting comprehensive template information."""
        library = TemplateLibrary(
            templates_dir=str(self.templates_dir),
            metadata_dir=str(self.metadata_dir)
        )
        
        info = library.get_template_info("test_template")
        assert info is not None
        assert info["name"] == "test_template"
        assert info["description"] == "A test template"
        assert info["category"] == "test"
        assert len(info["parameters"]) == 1
        assert info["parameters"][0]["name"] == "name"
        assert info["parameters"][0]["type"] == "string"
        assert info["parameters"][0]["required"] is True

    def test_get_template_info_nonexistent(self):
        """Test getting template info for nonexistent template."""
        library = TemplateLibrary(
            templates_dir=str(self.templates_dir),
            metadata_dir=str(self.metadata_dir)
        )
        
        info = library.get_template_info("nonexistent")
        assert info is None

    def test_reload(self):
        """Test reloading templates and metadata."""
        library = TemplateLibrary(
            templates_dir=str(self.templates_dir),
            metadata_dir=str(self.metadata_dir)
        )
        
        # Initially should have 2 templates
        assert len(library.list_templates()) == 2
        
        # Add a new template file
        new_template = self.templates_dir / "new_template.j2"
        new_template.write_text("New template content")
        
        # Should still have 2 templates until reload
        assert len(library.list_templates()) == 2
        
        # Reload and should have 3 templates
        library.reload()
        assert len(library.list_templates()) == 3
        assert "new_template" in library.list_templates()

    def test_library_with_empty_directories(self):
        """Test library with empty template and metadata directories."""
        empty_dir = Path(tempfile.mkdtemp())
        empty_templates = empty_dir / "templates"
        empty_metadata = empty_dir / "metadata"
        
        empty_templates.mkdir()
        empty_metadata.mkdir()
        
        try:
            library = TemplateLibrary(
                templates_dir=str(empty_templates),
                metadata_dir=str(empty_metadata)
            )
            
            assert len(library.list_templates()) == 0
            assert len(library.get_categories()) == 0
        finally:
            shutil.rmtree(empty_dir)

    def test_library_with_nonexistent_directories(self):
        """Test library with nonexistent directories."""
        nonexistent_dir = Path(tempfile.mkdtemp()) / "nonexistent"
        
        library = TemplateLibrary(
            templates_dir=str(nonexistent_dir),
            metadata_dir=str(nonexistent_dir)
        )
        
        # Should handle gracefully
        assert len(library.list_templates()) == 0