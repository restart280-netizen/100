#!/bin/bash
# Bootstrap script for creating S3 buckets and DynamoDB table
# This script sets up the infrastructure needed for Terraform backend configuration

set -e

# Default values
REGION="us-east-1"
PROJECT="storage-infrastructure"
ENVIRONMENT="dev"

# Parse command line arguments
while [[ $# -gt 0 ]]; do
    case $1 in
        --region)
            REGION="$2"
            shift 2
            ;;
        --project)
            PROJECT="$2"
            shift 2
            ;;
        --environment)
            ENVIRONMENT="$2"
            shift 2
            ;;
        *)
            echo "Unknown option $1"
            exit 1
            ;;
    esac
done

echo "Bootstrapping infrastructure for Terraform backend..."
echo "Region: $REGION"
echo "Project: $PROJECT"
echo "Environment: $ENVIRONMENT"

# Check if AWS CLI is installed
if ! command -v aws &> /dev/null; then
    echo "Error: AWS CLI is not installed. Please install it first."
    exit 1
fi

# Check if user is authenticated
if ! aws sts get-caller-identity &> /dev/null; then
    echo "Error: AWS credentials not found. Please configure AWS credentials."
    exit 1
fi

# Create state bucket
STATE_BUCKET="${PROJECT}-terraform-state-${ENVIRONMENT}"
echo "Creating state bucket: $STATE_BUCKET"

if aws s3api head-bucket --bucket "$STATE_BUCKET" --region "$REGION" 2>/dev/null; then
    echo "State bucket already exists"
else
    aws s3api create-bucket \
        --bucket "$STATE_BUCKET" \
        --region "$REGION" \
        $(if [ "$REGION" != "us-east-1" ]; then echo "--create-bucket-configuration LocationConstraint=$REGION"; fi)
    
    echo "Waiting for bucket to be created..."
    aws s3api wait bucket-exists --bucket "$STATE_BUCKET" --region "$REGION"
    
    # Configure bucket
    aws s3api put-public-access-block \
        --bucket "$STATE_BUCKET" \
        --public-access-block-configuration "BlockPublicAcls=true,BlockPublicPolicy=true,IgnorePublicAcls=true,RestrictPublicBuckets=true" \
        --region "$REGION"
    
    aws s3api put-bucket-versioning \
        --bucket "$STATE_BUCKET" \
        --versioning-configuration Status=Enabled \
        --region "$REGION"
    
    aws s3api put-bucket-encryption \
        --bucket "$STATE_BUCKET" \
        --server-side-encryption-configuration '{"Rules":[{"ApplyServerSideEncryptionByDefault":{"SSEAlgorithm":"AES256"}}]}' \
        --region "$REGION"
    
    echo "State bucket created and configured"
fi

# Create DynamoDB table for state locking
LOCK_TABLE="${PROJECT}-terraform-state-lock-${ENVIRONMENT}"
echo "Creating DynamoDB table: $LOCK_TABLE"

if aws dynamodb describe-table --table-name "$LOCK_TABLE" --region "$REGION" &>/dev/null; then
    echo "DynamoDB table already exists"
else
    aws dynamodb create-table \
        --table-name "$LOCK_TABLE" \
        --attribute-definitions AttributeName=LockID,AttributeType=S \
        --key-schema AttributeName=LockID,KeyType=HASH \
        --billing-mode PAY_PER_REQUEST \
        --region "$REGION"
    
    echo "Waiting for table to be created..."
    aws dynamodb wait table-exists --table-name "$LOCK_TABLE" --region "$REGION"
    
    echo "DynamoDB table created"
fi

echo "Bootstrap completed successfully!"
echo "State bucket: $STATE_BUCKET"
echo "Lock table: $LOCK_TABLE"
echo ""
echo "You can now run 'terraform init' and 'terraform apply' in the terraform directory."