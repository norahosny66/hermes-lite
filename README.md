# Hermes-Lite: Autonomous Incident Remediator Agent

An AI-powered autonomous agent that detects, analyzes, and remediates production incidents using AWS Bedrock, AgentCore, and safe canary deployments.

## Overview

Hermes-Lite is an intelligent incident response system that combines the reasoning capabilities of large language models with proven SRE runbooks to automatically remediate production incidents. The agent detects incidents, selects appropriate remediation strategies, executes fixes in a safe canary environment, and learns from outcomes to improve future performance.

### Key Features

- **Autonomous Reasoning**: Uses AWS Bedrock (Claude 3 Sonnet) to analyze incidents and select optimal remediation strategies
- **AgentCore Architecture**: Structured workflow with composable primitives for maintainability and extensibility
- **Safe Canary Deployments**: Tests fixes on a small subset before full rollout
- **Automatic Rollback**: Reverts changes if metrics don't improve
- **Comprehensive Auditing**: Full provenance tracking for compliance and learning
- **Continuous Learning**: Tracks runbook success rates to improve future decisions

### Performance Metrics

Based on simulation with 30 incidents:

| Metric | Manual (Baseline) | Hermes-Lite | Improvement |
|--------|------------------|-------------|-------------|
| **Average MTTR** | 21.4 minutes | 4.2 minutes | **80.4% reduction** |
| **Success Rate** | 86.7% | 100.0% | **+13.3%** |

## Architecture

![Architecture Diagram](docs/architecture.png)

### Components

1. **CloudWatch Alerts**: Trigger incidents based on metric thresholds
2. **Agent Runner Lambda**: Orchestrates the remediation workflow
3. **AWS Bedrock**: Provides AI reasoning for runbook selection
4. **S3 Buckets**: Store runbooks, audit logs, and rollback artifacts
5. **Canary Action Lambda**: Executes remediation in safe canary mode
6. **DynamoDB**: Tracks incidents and runbook statistics
7. **CloudWatch Metrics**: Monitor agent performance

### AgentCore Workflow

![Workflow Diagram](agentcore_workflow.png)

The agent follows a 7-step workflow:

1. **Analyze Alert**: Parse and structure incoming alerts
2. **Retrieve Runbooks**: Fetch relevant SRE runbooks from S3
3. **Propose Fix**: Use Bedrock to reason about the best remediation
4. **Execute Canary**: Apply fix to a test environment
5. **Make Decision**: Analyze metrics and decide promote/rollback
6. **Audit Trail**: Log all actions for compliance
7. **Update Learning**: Track runbook success rates

## Project Structure

```
hermes-lite/
├── terraform/              # Infrastructure as Code
│   ├── main.tf            # Main Terraform configuration
│   ├── variables.tf       # Variable definitions
│   ├── outputs.tf         # Output values
│   └── README.md          # Terraform documentation
├── lambda/                # Lambda function code
│   ├── agent_runner/      # Main orchestrator
│   │   ├── main.py
│   │   └── requirements.txt
│   ├── canary_action/     # Remediation executor
│   │   ├── main.py
│   │   └── requirements.txt
│   └── build.sh           # Build script for deployment packages
├── runbooks/              # SRE runbooks in JSON format
│   ├── RB001_high_cpu.json
│   ├── RB002_high_memory.json
│   ├── RB003_disk_space.json
│   ├── RB004_high_error_rate.json
│   └── RB005_high_latency.json
├── test_data/             # Test incidents and metrics
│   ├── generate_incidents.py
│   ├── generate_metrics_csv.py
│   ├── simulate_incident.py
│   ├── incidents.json
│   ├── baseline_mttr.json
│   ├── hermes_mttr.json
│   └── metrics_comparison.csv
├── docs/                  # Documentation
│   ├── architecture.png
│   └── project_plan.md
├── agentcore_plan.json    # AgentCore workflow definition
├── agentcore_README.md    # AgentCore documentation
└── README.md              # This file
```

## Getting Started

### Prerequisites

- AWS Account with appropriate permissions
- AWS CLI configured
- Terraform >= 1.0
- Python 3.11+
- Access to AWS Bedrock (Claude 3 Sonnet)

### Installation

1. **Clone the repository**

```bash
git clone <repository-url>
cd hermes-lite
```

2. **Build Lambda packages**

```bash
cd lambda
./build.sh
cd ..
```

3. **Deploy infrastructure**

```bash
cd terraform
terraform init
terraform plan
terraform apply
cd ..
```

4. **Upload runbooks to S3**

```bash
aws s3 sync runbooks/ s3://hermes-lite-runbooks-dev/runbooks/
```

### Testing

1. **Generate test data**

```bash
cd test_data
python3 generate_incidents.py
python3 generate_metrics_csv.py
```

2. **Simulate an incident**

```bash
python3 simulate_incident.py high_cpu
```

3. **Invoke the agent**

```bash
aws lambda invoke \
  --function-name hermes-lite-agent-runner-dev \
  --payload file://test_incident.json \
  response.json

cat response.json | jq .
```

4. **Check audit logs**

```bash
aws s3 ls s3://hermes-lite-audit-logs-dev/audits/
aws s3 cp s3://hermes-lite-audit-logs-dev/audits/INC-xxxxx.json - | jq .
```

## Configuration

### Environment Variables

The Lambda functions use the following environment variables (automatically set by Terraform):

- `RUNBOOKS_BUCKET`: S3 bucket for runbooks
- `AUDIT_LOGS_BUCKET`: S3 bucket for audit logs
- `ROLLBACK_ARTIFACTS_BUCKET`: S3 bucket for rollback artifacts
- `INCIDENTS_TABLE`: DynamoDB table for incidents
- `RUNBOOK_STATS_TABLE`: DynamoDB table for statistics
- `CANARY_ACTION_FUNCTION`: Name of the canary action Lambda
- `AWS_REGION`: AWS region

### Terraform Variables

Customize deployment in `terraform/variables.tf`:

```hcl
variable "aws_region" {
  default = "us-east-1"
}

variable "project_name" {
  default = "hermes-lite"
}

variable "environment" {
  default = "dev"
}
```

## Security

### IAM Roles

The system uses two separate IAM roles following the principle of least privilege:

1. **Reasoning Role** (agent_runner):
   - Read-only access to S3 runbooks
   - Bedrock InvokeModel permissions
   - DynamoDB read/write for incidents and statistics
   - CloudWatch Logs for monitoring

2. **Remediation Role** (canary_action):
   - Limited EC2/ECS permissions (only resources tagged with `ManagedBy: hermes-lite`)
   - S3 access for rollback artifacts
   - CloudWatch metrics read access

### Data Protection

- All S3 buckets support versioning
- Audit logs are immutable (append-only)
- Sensitive data encrypted at rest
- IAM policies enforce least privilege

## Monitoring

### CloudWatch Metrics

The agent emits custom metrics:

- `incident_count`: Total incidents processed
- `remediation_success_rate`: Percentage of successful remediations
- `average_mttr`: Mean Time to Resolution
- `canary_success_rate`: Canary deployment success rate
- `rollback_rate`: Percentage of rollbacks

### CloudWatch Logs

Lambda execution logs are available in:

- `/aws/lambda/hermes-lite-agent-runner-dev`
- `/aws/lambda/hermes-lite-canary-action-dev`

## Runbooks

The system includes 5 production-ready runbooks:

1. **RB001**: High CPU Utilization
   - Scale horizontally
   - Restart service
   - Estimated MTTR: 5 minutes

2. **RB002**: High Memory Utilization
   - Clear caches
   - Restart service
   - Increase memory limits
   - Estimated MTTR: 7 minutes

3. **RB003**: Disk Space Exhaustion
   - Clean up logs
   - Archive to S3
   - Expand volume
   - Estimated MTTR: 10 minutes

4. **RB004**: High Error Rate
   - Analyze error logs
   - Rollback deployment
   - Enable circuit breaker
   - Estimated MTTR: 8 minutes

5. **RB005**: High Latency
   - Scale out service
   - Enable caching
   - Optimize connection pool
   - Estimated MTTR: 6 minutes

## Future Enhancements

### Optional: SageMaker Integration

Replace the simple heuristic learning with a SageMaker model:

- Train on historical incident data
- Predict optimal runbook based on context
- Continuous model retraining

### Optional: Bedrock Memory

Use Bedrock's memory capabilities:

- Maintain context across incidents
- Learn from similar past incidents
- Improve reasoning over time

### Optional: Amazon Q Integration

Replace S3 runbooks with Amazon Q:

- Natural language runbook queries
- Dynamic runbook generation
- Integration with organizational knowledge base

## Contributing

Contributions are welcome! Please follow these guidelines:

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Submit a pull request

## License

This project is licensed under the MIT License.

## Acknowledgments

- AWS Bedrock team for the Claude 3 Sonnet model
- AgentCore framework for structured agent workflows
- The SRE community for runbook best practices

## Support

For issues, questions, or contributions:

- Open an issue on GitHub
- Contact the maintainers
- Check the documentation in the `docs/` directory

## Demo Video

A 3-minute demo video is available showing:

1. Incident trigger
2. Bedrock reasoning output
3. Canary deployment
4. Promote/rollback decision
5. Audit logs
6. Learning effect over time

---

**Built with ❤️ for the AWS Hackathon**