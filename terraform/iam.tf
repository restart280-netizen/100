# IAM Role for Application
resource "aws_iam_role" "application_role" {
  name = "${var.project_name}-application-role-${var.environment}"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Action = "sts:AssumeRole"
        Effect = "Allow"
        Principal = {
          Service = "ec2.amazonaws.com"
        }
      },
      {
        Action = "sts:AssumeRole"
        Effect = "Allow"
        Principal = {
          Service = "lambda.amazonaws.com"
        }
      }
    ]
  })

  tags = merge(local.common_tags, {
    Purpose = "application-access"
  })
}

# IAM Policy for Artifacts Bucket Access
resource "aws_iam_policy" "artifacts_policy" {
  name        = "${var.project_name}-artifacts-policy-${var.environment}"
  description = "Policy for accessing artifacts S3 bucket"

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Action = [
          "s3:GetObject",
          "s3:PutObject",
          "s3:DeleteObject",
          "s3:ListBucket"
        ]
        Resource = [
          aws_s3_bucket.artifacts_bucket.arn,
          "${aws_s3_bucket.artifacts_bucket.arn}/*"
        ]
      }
    ]
  })
}

# IAM Policy for Logs Bucket Access
resource "aws_iam_policy" "logs_policy" {
  name        = "${var.project_name}-logs-policy-${var.environment}"
  description = "Policy for accessing logs S3 bucket"

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Action = [
          "s3:GetObject",
          "s3:PutObject",
          "s3:DeleteObject",
          "s3:ListBucket"
        ]
        Resource = [
          aws_s3_bucket.logs_bucket.arn,
          "${aws_s3_bucket.logs_bucket.arn}/*"
        ]
      }
    ]
  })
}

# IAM Policy for Metrics Bucket Access
resource "aws_iam_policy" "metrics_policy" {
  name        = "${var.project_name}-metrics-policy-${var.environment}"
  description = "Policy for accessing metrics S3 bucket"

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Action = [
          "s3:GetObject",
          "s3:PutObject",
          "s3:DeleteObject",
          "s3:ListBucket"
        ]
        Resource = [
          aws_s3_bucket.metrics_bucket.arn,
          "${aws_s3_bucket.metrics_bucket.arn}/*"
        ]
      }
    ]
  })
}

# Attach policies to the application role
resource "aws_iam_role_policy_attachment" "artifacts_attachment" {
  role       = aws_iam_role.application_role.name
  policy_arn = aws_iam_policy.artifacts_policy.arn
}

resource "aws_iam_role_policy_attachment" "logs_attachment" {
  role       = aws_iam_role.application_role.name
  policy_arn = aws_iam_policy.logs_policy.arn
}

resource "aws_iam_role_policy_attachment" "metrics_attachment" {
  role       = aws_iam_role.application_role.name
  policy_arn = aws_iam_policy.metrics_policy.arn
}

# Instance Profile for EC2 instances
resource "aws_iam_instance_profile" "application_profile" {
  name = "${var.project_name}-application-profile-${var.environment}"
  role = aws_iam_role.application_role.name
}