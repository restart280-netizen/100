output "artifacts_bucket_name" {
  description = "Name of the artifacts S3 bucket"
  value       = aws_s3_bucket.artifacts_bucket.id
}

output "artifacts_bucket_arn" {
  description = "ARN of the artifacts S3 bucket"
  value       = aws_s3_bucket.artifacts_bucket.arn
}

output "logs_bucket_name" {
  description = "Name of the logs S3 bucket"
  value       = aws_s3_bucket.logs_bucket.id
}

output "logs_bucket_arn" {
  description = "ARN of the logs S3 bucket"
  value       = aws_s3_bucket.logs_bucket.arn
}

output "metrics_bucket_name" {
  description = "Name of the metrics S3 bucket"
  value       = aws_s3_bucket.metrics_bucket.id
}

output "metrics_bucket_arn" {
  description = "ARN of the metrics S3 bucket"
  value       = aws_s3_bucket.metrics_bucket.arn
}

output "state_bucket_name" {
  description = "Name of the Terraform state S3 bucket"
  value       = aws_s3_bucket.terraform_state_bucket.id
}

output "state_lock_table_name" {
  description = "Name of the Terraform state lock DynamoDB table"
  value       = aws_dynamodb_table.terraform_state_lock.name
}

output "iam_role_arn" {
  description = "ARN of the application IAM role"
  value       = aws_iam_role.application_role.arn
}