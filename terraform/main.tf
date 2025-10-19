terraform {
  required_version = ">= 1.0"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
}

provider "aws" {
  region = var.aws_region
}

# S3 Bucket for Runbooks
resource "aws_s3_bucket" "runbooks" {
  bucket = "${var.project_name}-runbooks-${var.environment}"

  tags = {
    Name        = "Hermes-Lite Runbooks"
    Environment = var.environment
    Project     = var.project_name
  }
}

resource "aws_s3_bucket_versioning" "runbooks" {
  bucket = aws_s3_bucket.runbooks.id

  versioning_configuration {
    status = "Enabled"
  }
}

# S3 Bucket for Audit Logs
resource "aws_s3_bucket" "audit_logs" {
  bucket = "${var.project_name}-audit-logs-${var.environment}"

  tags = {
    Name        = "Hermes-Lite Audit Logs"
    Environment = var.environment
    Project     = var.project_name
  }
}

# S3 Bucket for Rollback Artifacts
resource "aws_s3_bucket" "rollback_artifacts" {
  bucket = "${var.project_name}-rollback-artifacts-${var.environment}"

  tags = {
    Name        = "Hermes-Lite Rollback Artifacts"
    Environment = var.environment
    Project     = var.project_name
  }
}

resource "aws_s3_bucket_versioning" "rollback_artifacts" {
  bucket = aws_s3_bucket.rollback_artifacts.id

  versioning_configuration {
    status = "Enabled"
  }
}

# DynamoDB Table for Incident Data
resource "aws_dynamodb_table" "incidents" {
  name           = "${var.project_name}-incidents-${var.environment}"
  billing_mode   = "PAY_PER_REQUEST"
  hash_key       = "incident_id"
  range_key      = "timestamp"

  attribute {
    name = "incident_id"
    type = "S"
  }

  attribute {
    name = "timestamp"
    type = "N"
  }

  attribute {
    name = "runbook_id"
    type = "S"
  }

  global_secondary_index {
    name            = "RunbookIndex"
    hash_key        = "runbook_id"
    range_key       = "timestamp"
    projection_type = "ALL"
  }

  tags = {
    Name        = "Hermes-Lite Incidents"
    Environment = var.environment
    Project     = var.project_name
  }
}

# DynamoDB Table for Runbook Success Rates
resource "aws_dynamodb_table" "runbook_stats" {
  name         = "${var.project_name}-runbook-stats-${var.environment}"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "runbook_id"

  attribute {
    name = "runbook_id"
    type = "S"
  }

  tags = {
    Name        = "Hermes-Lite Runbook Statistics"
    Environment = var.environment
    Project     = var.project_name
  }
}

# IAM Role for Agent Runner (Reasoning)
resource "aws_iam_role" "agent_runner" {
  name = "${var.project_name}-agent-runner-${var.environment}"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Action = "sts:AssumeRole"
        Effect = "Allow"
        Principal = {
          Service = "lambda.amazonaws.com"
        }
      }
    ]
  })

  tags = {
    Name        = "Hermes-Lite Agent Runner Role"
    Environment = var.environment
    Project     = var.project_name
  }
}

# IAM Policy for Agent Runner (Read-only S3, Bedrock, DynamoDB read/write, CloudWatch)
resource "aws_iam_role_policy" "agent_runner_policy" {
  name = "${var.project_name}-agent-runner-policy-${var.environment}"
  role = aws_iam_role.agent_runner.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Action = [
          "s3:GetObject",
          "s3:ListBucket"
        ]
        Resource = [
          aws_s3_bucket.runbooks.arn,
          "${aws_s3_bucket.runbooks.arn}/*"
        ]
      },
      {
        Effect = "Allow"
        Action = [
          "s3:PutObject"
        ]
        Resource = [
          "${aws_s3_bucket.audit_logs.arn}/*"
        ]
      },
      {
        Effect = "Allow"
        Action = [
          "bedrock:InvokeModel",
          "bedrock:InvokeModelWithResponseStream"
        ]
        Resource = "*"
      },
      {
        Effect = "Allow"
        Action = [
          "dynamodb:PutItem",
          "dynamodb:GetItem",
          "dynamodb:Query",
          "dynamodb:UpdateItem"
        ]
        Resource = [
          aws_dynamodb_table.incidents.arn,
          "${aws_dynamodb_table.incidents.arn}/index/*",
          aws_dynamodb_table.runbook_stats.arn
        ]
      },
      {
        Effect = "Allow"
        Action = [
          "lambda:InvokeFunction"
        ]
        Resource = aws_lambda_function.canary_action.arn
      },
      {
        Effect = "Allow"
        Action = [
          "logs:CreateLogGroup",
          "logs:CreateLogStream",
          "logs:PutLogEvents"
        ]
        Resource = "arn:aws:logs:*:*:*"
      },
      {
        Effect = "Allow"
        Action = [
          "cloudwatch:GetMetricData",
          "cloudwatch:GetMetricStatistics"
        ]
        Resource = "*"
      }
    ]
  })
}

# IAM Role for Canary Action (Remediation)
resource "aws_iam_role" "canary_action" {
  name = "${var.project_name}-canary-action-${var.environment}"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Action = "sts:AssumeRole"
        Effect = "Allow"
        Principal = {
          Service = "lambda.amazonaws.com"
        }
      }
    ]
  })

  tags = {
    Name        = "Hermes-Lite Canary Action Role"
    Environment = var.environment
    Project     = var.project_name
  }
}

# IAM Policy for Canary Action (Limited remediation permissions)
resource "aws_iam_role_policy" "canary_action_policy" {
  name = "${var.project_name}-canary-action-policy-${var.environment}"
  role = aws_iam_role.canary_action.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Action = [
          "s3:GetObject",
          "s3:PutObject"
        ]
        Resource = [
          "${aws_s3_bucket.rollback_artifacts.arn}/*"
        ]
      },
      {
        Effect = "Allow"
        Action = [
          "ec2:DescribeInstances",
          "ec2:RebootInstances",
          "ec2:StopInstances",
          "ec2:StartInstances"
        ]
        Resource = "*"
        Condition = {
          StringEquals = {
            "aws:ResourceTag/ManagedBy" = "hermes-lite"
          }
        }
      },
      {
        Effect = "Allow"
        Action = [
          "ecs:UpdateService",
          "ecs:DescribeServices"
        ]
        Resource = "*"
        Condition = {
          StringEquals = {
            "aws:ResourceTag/ManagedBy" = "hermes-lite"
          }
        }
      },
      {
        Effect = "Allow"
        Action = [
          "logs:CreateLogGroup",
          "logs:CreateLogStream",
          "logs:PutLogEvents"
        ]
        Resource = "arn:aws:logs:*:*:*"
      },
      {
        Effect = "Allow"
        Action = [
          "cloudwatch:GetMetricData",
          "cloudwatch:GetMetricStatistics"
        ]
        Resource = "*"
      }
    ]
  })
}

# Lambda Function: Agent Runner
resource "aws_lambda_function" "agent_runner" {
  filename         = "${path.module}/../lambda/agent_runner.zip"
  function_name    = "${var.project_name}-agent-runner-${var.environment}"
  role            = aws_iam_role.agent_runner.arn
  handler         = "main.lambda_handler"
  source_code_hash = filebase64sha256("${path.module}/../lambda/agent_runner.zip")
  runtime         = "python3.11"
  timeout         = 300
  memory_size     = 512

  environment {
    variables = {
      RUNBOOKS_BUCKET        = aws_s3_bucket.runbooks.id
      AUDIT_LOGS_BUCKET      = aws_s3_bucket.audit_logs.id
      INCIDENTS_TABLE        = aws_dynamodb_table.incidents.name
      RUNBOOK_STATS_TABLE    = aws_dynamodb_table.runbook_stats.name
      CANARY_ACTION_FUNCTION = aws_lambda_function.canary_action.function_name
      AWS_REGION             = var.aws_region
    }
  }

  tags = {
    Name        = "Hermes-Lite Agent Runner"
    Environment = var.environment
    Project     = var.project_name
  }
}

# Lambda Function: Canary Action
resource "aws_lambda_function" "canary_action" {
  filename         = "${path.module}/../lambda/canary_action.zip"
  function_name    = "${var.project_name}-canary-action-${var.environment}"
  role            = aws_iam_role.canary_action.arn
  handler         = "main.lambda_handler"
  source_code_hash = filebase64sha256("${path.module}/../lambda/canary_action.zip")
  runtime         = "python3.11"
  timeout         = 300
  memory_size     = 256

  environment {
    variables = {
      ROLLBACK_ARTIFACTS_BUCKET = aws_s3_bucket.rollback_artifacts.id
      AWS_REGION                = var.aws_region
    }
  }

  tags = {
    Name        = "Hermes-Lite Canary Action"
    Environment = var.environment
    Project     = var.project_name
  }
}