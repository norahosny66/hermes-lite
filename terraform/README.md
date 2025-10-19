# Hermes-Lite Terraform Infrastructure

This directory contains the Terraform configuration for deploying the Hermes-Lite autonomous incident remediator agent infrastructure on AWS.

## Resources Created

### Storage
- **S3 Buckets:**
  - `runbooks`: Stores SRE runbooks with versioning enabled
  - `audit_logs`: Stores audit logs of all agent actions
  - `rollback_artifacts`: Stores previous versions of artifacts for rollback with versioning enabled

### Database
- **DynamoDB Tables:**
  - `incidents`: Stores incident data with incident_id as primary key and timestamp as sort key
  - `runbook_stats`: Tracks success rates and statistics for each runbook

### Compute
- **Lambda Functions:**
  - `agent_runner`: Main agent that handles reasoning and orchestration
  - `canary_action`: Executes remediation actions in canary mode

### Security
- **IAM Roles:**
  - `agent_runner`: Reasoning role with read-only S3 access, Bedrock access, and DynamoDB read/write
  - `canary_action`: Remediation role with limited EC2/ECS permissions and S3 access for artifacts

## Prerequisites

1. AWS CLI configured with appropriate credentials
2. Terraform >= 1.0 installed
3. Lambda deployment packages created (agent_runner.zip and canary_action.zip)

## Usage

### Initialize Terraform
```bash
terraform init
```

### Plan Deployment
```bash
terraform plan
```

### Apply Configuration
```bash
terraform apply
```

### Destroy Infrastructure
```bash
terraform destroy
```

## Variables

- `aws_region`: AWS region for deployment (default: us-east-1)
- `project_name`: Project name prefix for resources (default: hermes-lite)
- `environment`: Environment name (default: dev)

## Outputs

After successful deployment, Terraform will output:
- S3 bucket names
- DynamoDB table names
- Lambda function names and ARNs

## Security Considerations

- The agent_runner role has read-only access to runbooks
- The canary_action role can only modify resources tagged with `ManagedBy: hermes-lite`
- All S3 buckets should have appropriate bucket policies in production
- Lambda functions have CloudWatch Logs permissions for monitoring
