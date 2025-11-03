#!/bin/bash
# Test runner script for storage infrastructure

set -e

echo "Running Storage Infrastructure Tests"
echo "==================================="

# Check if required tools are installed
check_tool() {
    if ! command -v $1 &> /dev/null; then
        echo "Error: $1 is not installed. Please install it first."
        exit 1
    fi
}

echo "Checking prerequisites..."
check_tool python3
check_tool pip3

# Install Python dependencies
echo "Installing Python dependencies..."
pip3 install -r requirements.txt

# Run Python tests
echo ""
echo "Running Python unit tests..."
python3 -m pytest tests/test_storage_client.py -v

echo ""
echo "Running Python integration tests..."
python3 -m pytest tests/test_integration.py -v

echo ""
echo "Running Terraform validation tests..."
python3 -m pytest tests/test_terraform_validation.py -v

# Check if Terraform is installed for additional tests
if command -v terraform &> /dev/null; then
    echo ""
    echo "Running Terraform validation..."
    cd terraform
    
    echo "Validating Terraform configuration..."
    terraform validate
    
    echo "Checking Terraform formatting..."
    terraform fmt -check -diff
    
    echo "Running Terraform plan (dry run)..."
    # Create temporary backend config for testing
    cat > temp_backend.tf << 'EOF'
# Temporary backend config for testing
terraform {
  backend "local" {}
}
EOF
    
    terraform init -upgrade
    terraform plan -out=test.tfplan
    
    # Clean up
    rm -f temp_backend.tf test.tfplan
    rm -rf .terraform
    
    cd ..
    
    echo "Terraform validation completed successfully!"
else
    echo "Warning: Terraform not found. Skipping Terraform validation tests."
    echo "Install Terraform to run infrastructure validation."
fi

echo ""
echo "All tests completed successfully!"
echo ""
echo "To run specific test categories:"
echo "  Unit tests: python3 -m pytest tests/test_storage_client.py"
echo "  Integration tests: python3 -m pytest tests/test_integration.py" 
echo "  Terraform tests: python3 -m pytest tests/test_terraform_validation.py"