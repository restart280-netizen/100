variable "aws_region" {
  description = "AWS region for deployment"
  type        = string
  default     = "us-east-1"
}

variable "environment" {
  description = "Environment name (dev, staging, prod)"
  type        = string
  default     = "dev"
}

variable "project_name" {
  description = "Project name for resource naming"
  type        = string
  default     = "storage-infrastructure"
}

variable "artifacts_bucket_retention_days" {
  description = "Retention period for artifacts bucket in days"
  type        = number
  default     = 365
}

variable "logs_bucket_retention_days" {
  description = "Retention period for logs bucket in days"
  type        = number
  default     = 90
}

variable "metrics_bucket_retention_days" {
  description = "Retention period for metrics bucket in days"
  type        = number
  default     = 30
}