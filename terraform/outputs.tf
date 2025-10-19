output "runbooks_bucket_name" {
  description = "Name of the S3 bucket for runbooks"
  value       = aws_s3_bucket.runbooks.id
}

output "audit_logs_bucket_name" {
  description = "Name of the S3 bucket for audit logs"
  value       = aws_s3_bucket.audit_logs.id
}

output "rollback_artifacts_bucket_name" {
  description = "Name of the S3 bucket for rollback artifacts"
  value       = aws_s3_bucket.rollback_artifacts.id
}

output "incidents_table_name" {
  description = "Name of the DynamoDB table for incidents"
  value       = aws_dynamodb_table.incidents.name
}

output "runbook_stats_table_name" {
  description = "Name of the DynamoDB table for runbook statistics"
  value       = aws_dynamodb_table.runbook_stats.name
}

output "agent_runner_function_name" {
  description = "Name of the agent runner Lambda function"
  value       = aws_lambda_function.agent_runner.function_name
}

output "agent_runner_function_arn" {
  description = "ARN of the agent runner Lambda function"
  value       = aws_lambda_function.agent_runner.arn
}

output "canary_action_function_name" {
  description = "Name of the canary action Lambda function"
  value       = aws_lambda_function.canary_action.function_name
}

output "canary_action_function_arn" {
  description = "ARN of the canary action Lambda function"
  value       = aws_lambda_function.canary_action.arn
}



