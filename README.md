# Template Library

A template library using Jinja2 with parameter validation, designed to support recommender and reinforcement learning modules.

## Features

- **Jinja2 Template Rendering**: Fast and flexible template rendering
- **Parameter Validation**: Built-in validation using Pydantic models
- **Metadata Support**: Rich metadata for downstream systems
- **Type Safety**: Full type annotations and validation
- **Extensible**: Easy to add new templates and validation rules

## Quick Start

```python
from template_library import TemplateRenderer, TemplateLibrary

# Load the template library
library = TemplateLibrary()
renderer = TemplateRenderer(library)

# Render a template
result = renderer.render("email_welcome", {
    "user_name": "John Doe",
    "company": "Acme Corp",
    "plan": "premium"
})
print(result)
```

## Structure

```
src/
├── template_library/
│   ├── __init__.py
│   ├── core/
│   │   ├── __init__.py
│   │   ├── models.py          # Pydantic models for validation
│   │   ├── renderer.py        # Main renderer service
│   │   └── library.py         # Template library management
│   ├── templates/
│   │   ├── email_welcome.j2
│   │   ├── contract_employment.j2
│   │   └── notification_alert.j2
│   └── metadata/
│       ├── email_welcome.yaml
│       ├── contract_employment.yaml
│       └── notification_alert.yaml
tests/
├── test_renderer.py
├── test_library.py
├── test_models.py
└── fixtures/
    ├── sample_data.py
    └── expected_outputs.py
```

## Development

Install dependencies:
```bash
pip install -e ".[dev]"
```

Run tests:
```bash
pytest
```

Format code:
```bash
black src tests
isort src tests
```

Type checking:
```bash
mypy src
```