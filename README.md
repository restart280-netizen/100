# Storage Infrastructure with Terraform

This project provisions AWS storage infrastructure using Terraform, including S3 buckets for artifacts, logs, and metrics, along with appropriate IAM roles and policies following least privilege principles.

## Architecture Overview

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Artifacts     │    │      Logs       │    │     Metrics     │
│   S3 Bucket     │    │   S3 Bucket     │    │   S3 Bucket     │
│                 │    │                 │    │                 │
│ • 365-day       │    │ • 90-day        │    │ • 30-day        │
│   retention     │    │   retention     │    │   retention     │
│ • Versioning    │    │ • Versioning    │    │ • Versioning    │
│ • Encryption    │    │ • Encryption    │    │ • Encryption    │
└─────────────────┘    └─────────────────┘    └─────────────────┘
         │                       │                       │
         └───────────────────────┼───────────────────────┘
                                 │
                    ┌─────────────────┐
                    │ Application IAM │
                    │      Role       │
                    │                 │
                    │ • Least         │
                    │   privilege     │
                    │ • Scoped        │
                    │   permissions   │
                    └─────────────────┘
```

## Prerequisites

- [Terraform](https://www.terraform.io/downloads.html) >= 1.0
- [AWS CLI](https://aws.amazon.com/cli/) configured with appropriate credentials
- [Python](https://www.python.org/downloads/) >= 3.8 (for bootstrap scripts)
- [Boto3](https://boto3.amazonaws.com/) Python package

## Quick Start

### 1. Clone and Setup

```bash
git clone <repository-url>
cd storage-infrastructure
```

### 2. Bootstrap Backend Infrastructure

Before running Terraform, you need to create the S3 bucket and DynamoDB table for Terraform state management:

**Option A: Using Python script**
```bash
# Install dependencies
pip install boto3

# Run bootstrap script
python scripts/bootstrap_buckets.py --region us-east-1 --environment dev
```

**Option B: Using Bash script**
```bash
# Make script executable
chmod +x scripts/bootstrap_buckets.sh

# Run bootstrap script
./scripts/bootstrap_buckets.sh --region us-east-1 --environment dev
```

### 3. Initialize Terraform

```bash
cd terraform
terraform init
```

### 4. Plan and Apply

```bash
# Review the changes
terraform plan

# Apply the changes
terraform apply
```

### 5. Configure Application

After Terraform completes, configure your application with the bucket names:

```bash
# Get Terraform outputs
terraform output -json > ../config/terraform_outputs.json

# Set environment variables
export ARTIFACTS_BUCKET=$(terraform output -raw artifacts_bucket_name)
export LOGS_BUCKET=$(terraform output -raw logs_bucket_name)
export METRICS_BUCKET=$(terraform output -raw metrics_bucket_name)
export AWS_ROLE_ARN=$(terraform output -raw iam_role_arn)
```

## Configuration

### Terraform Variables

Create a `terraform.tfvars` file to customize your deployment:

```hcl
aws_region = "us-east-1"
environment = "dev"
project_name = "storage-infrastructure"

# Retention periods (in days)
artifacts_bucket_retention_days = 365
logs_bucket_retention_days = 90
metrics_bucket_retention_days = 30
```

### Environment Variables

The application configuration uses these environment variables:

```bash
# Required
ARTIFACTS_BUCKET=your-project-artifacts-dev
LOGS_BUCKET=your-project-logs-dev
METRICS_BUCKET=your-project-metrics-dev

# Optional
AWS_REGION=us-east-1
AWS_ROLE_arn=arn:aws:iam::account:role/your-project-application-role-dev
```

## Usage Examples

### Python Application Integration

```python
from config.storage_client import get_storage_client
from config.aws_config import initialize_from_terraform_outputs
import json

# Initialize with Terraform outputs (optional)
with open('config/terraform_outputs.json', 'r') as f:
    outputs = json.load(f)
    initialize_from_terraform_outputs(outputs)

# Get storage client
storage = get_storage_client()

# Test connectivity
if storage.test_connectivity():
    print("All buckets accessible!")
    
    # Upload an artifact
    storage.upload_artifact(
        key="builds/app-v1.0.tar.gz",
        data=binary_data,
        metadata={"version": "1.0", "environment": "dev"}
    )
    
    # Upload logs
    storage.upload_log(
        log_type="application",
        content="Application started successfully"
    )
    
    # Upload metrics
    storage.upload_metrics({
        "cpu_usage": 45.2,
        "memory_usage": 67.8,
        "request_count": 1234
    })
```

### Boto3 Direct Usage

```python
import boto3
import os

# Initialize boto3 client
s3_client = boto3.client('s3')

# Upload file to artifacts bucket
s3_client.upload_file(
    'local-file.txt',
    os.getenv('ARTIFACTS_BUCKET'),
    'remote-file.txt'
)

# List objects in logs bucket
response = s3_client.list_objects_v2(
    Bucket=os.getenv('LOGS_BUCKET'),
    Prefix='logs/application/'
)
```

## Testing

### Infrastructure Testing

```bash
# Validate Terraform configuration
terraform validate

# Run security scanning (requires tfsec)
tfsec .

# Run compliance checks (requires checkov)
checkov -d .
```

### Application Testing

```bash
# Install Python dependencies
pip install -r requirements.txt

# Run connectivity tests
python -m pytest tests/test_storage_client.py -v

# Run integration tests
python -m pytest tests/test_integration.py -v
```

## Security Considerations

- All S3 buckets have public access blocked
- Server-side encryption enabled for all buckets
- IAM roles follow least privilege principle
- Versioning enabled for data recovery
- Lifecycle policies manage data retention

## Monitoring and Maintenance

### Recommended CloudWatch Alarms

- S3 bucket size monitoring
- Unusual access patterns
- API error rates
- Data deletion events

### Regular Maintenance

- Review IAM permissions quarterly
- Update retention policies as needed
- Monitor cost optimization opportunities
- Review lifecycle policies

## Troubleshooting

### Common Issues

**Terraform state bucket doesn't exist**
```bash
# Run bootstrap script first
python scripts/bootstrap_buckets.py
```

**Access denied errors**
```bash
# Check AWS credentials
aws sts get-caller-identity

# Verify IAM role permissions
aws iam get-role-policy --role-name <role-name> --policy-name <policy-name>
```

**Bucket creation fails**
```bash
# Check bucket name uniqueness
aws s3api head-bucket --bucket <bucket-name>

# Verify region permissions
aws s3api get-bucket-location --bucket <bucket-name>
```

## Documentation

- [Compliance Documentation](docs/compliance.md) - Detailed compliance and data retention policies
- [API Reference](docs/api_reference.md) - Storage client API documentation
- [Architecture Guide](docs/architecture.md) - Detailed architecture information

## Support

For issues and questions:
- Create an issue in the repository
- Contact the infrastructure team
- Review troubleshooting documentation

## License

This project is licensed under the MIT License - see the LICENSE file for details.