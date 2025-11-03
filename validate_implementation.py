#!/usr/bin/env python3
"""
Validation script to check that all required components are properly defined.
This script checks syntax and structure without requiring database connection.
"""

import ast
import sys
from pathlib import Path

def check_class_methods(file_path, class_name, required_methods):
    """Check if a class has all required methods."""
    with open(file_path, 'r') as f:
        tree = ast.parse(f.read())
    
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef) and node.name == class_name:
            methods = {
                m.name for m in node.body 
                if isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef))
            }
            missing = set(required_methods) - methods
            if missing:
                print(f"❌ {class_name} missing methods: {missing}")
                return False
            print(f"✓ {class_name} has all required methods")
            return True
    
    print(f"❌ Class {class_name} not found in {file_path}")
    return False

def check_functions(file_path, required_functions):
    """Check if a module has all required functions."""
    with open(file_path, 'r') as f:
        tree = ast.parse(f.read())
    
    functions = {
        node.name for node in ast.walk(tree) 
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and not node.name.startswith('_')
    }
    
    missing = set(required_functions) - functions
    if missing:
        print(f"❌ {file_path.name} missing functions: {missing}")
        return False
    print(f"✓ {file_path.name} has all required functions")
    return True

def main():
    base_path = Path(__file__).parent
    all_passed = True
    
    print("Validating Filter Engine Implementation")
    print("=" * 60)
    
    # Check FilterManager
    print("\n1. Checking FilterManager...")
    all_passed &= check_class_methods(
        base_path / "shared/filters/manager.py",
        "FilterManager",
        [
            "create_filter",
            "get_filter",
            "update_filter",
            "delete_filter",
            "get_user_filters",
            "get_active_user_filters",
            "activate_filter",
            "deactivate_filter",
            "get_templates",
            "create_filter_from_template",
            "assign_templates_to_user",
        ]
    )
    
    # Check VacancyMatcher
    print("\n2. Checking VacancyMatcher...")
    all_passed &= check_class_methods(
        base_path / "shared/filters/matcher.py",
        "VacancyMatcher",
        [
            "match_vacancy_against_filter",
            "process_vacancy",
            "get_unnotified_matches",
            "mark_as_notified",
        ]
    )
    
    # Check FilterHelpers
    print("\n3. Checking FilterHelpers...")
    all_passed &= check_class_methods(
        base_path / "shared/filters/helpers.py",
        "FilterHelpers",
        [
            "get_available_templates",
            "get_template_details",
            "get_user_filter_settings",
            "assign_template_to_user",
            "assign_multiple_templates_to_user",
            "search_templates_by_category",
            "get_templates_by_category",
            "get_filters_for_admin",
        ]
    )
    
    # Check templates functions
    print("\n4. Checking templates module...")
    all_passed &= check_functions(
        base_path / "shared/filters/templates.py",
        [
            "get_default_templates",
            "seed_default_templates",
            "get_default_template_ids_for_onboarding",
        ]
    )
    
    # Check FilterRepository extensions
    print("\n5. Checking FilterRepository...")
    all_passed &= check_class_methods(
        base_path / "shared/db/repositories/filter.py",
        "FilterRepository",
        [
            "get_templates",
            "get_template_by_id",
            "create_from_template",
        ]
    )
    
    # Check model fields
    print("\n6. Checking database models...")
    models_file = base_path / "shared/db/models.py"
    with open(models_file, 'r') as f:
        content = f.read()
        
        # Check Filter model fields
        filter_fields = ["is_template", "category_tags"]
        for field in filter_fields:
            if field in content:
                print(f"✓ Filter model has {field} field")
            else:
                print(f"❌ Filter model missing {field} field")
                all_passed = False
        
        # Check VacancyMatch model fields
        match_fields = ["matched_criteria"]
        for field in match_fields:
            if field in content:
                print(f"✓ VacancyMatch model has {field} field")
            else:
                print(f"❌ VacancyMatch model missing {field} field")
                all_passed = False
    
    # Check that all files exist
    print("\n7. Checking file structure...")
    required_files = [
        "shared/filters/__init__.py",
        "shared/filters/manager.py",
        "shared/filters/matcher.py",
        "shared/filters/templates.py",
        "shared/filters/helpers.py",
        "shared/filters/examples.py",
        "shared/filters/README.md",
    ]
    
    for file_path in required_files:
        full_path = base_path / file_path
        if full_path.exists():
            print(f"✓ {file_path} exists")
        else:
            print(f"❌ {file_path} missing")
            all_passed = False
    
    print("\n" + "=" * 60)
    if all_passed:
        print("✅ All validations passed!")
        return 0
    else:
        print("❌ Some validations failed")
        return 1

if __name__ == "__main__":
    sys.exit(main())
