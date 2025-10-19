#!/bin/bash

# Hermes-Lite Deployment Script
# This script deploys the complete Hermes-Lite system to AWS

set -e  # Exit on error

echo "============================================================"
echo "  Hermes-Lite: Autonomous Incident Remediator"
echo "  AWS Deployment Script"
echo "============================================================"
echo ""

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Check prerequisites
echo "Checking prerequisites..."

# Check AWS CLI
if ! command -v aws &> /dev/null; then
    echo -e "${RED}✗ AWS CLI not found. Please install it first.${NC}"
    exit 1
fi
echo -e "${GREEN}✓ AWS CLI found${NC}"

# Check Terraform
if ! command -v terraform &> /dev/null; then
    echo -e "${RED}✗ Terraform not found. Please install it first.${NC}"
    exit 1
fi
echo -e "${GREEN}✓ Terraform found${NC}"

# Check Python
if ! command -v python3 &> /dev/null; then
    echo -e "${RED}✗ Python 3 not found. Please install it first.${NC}"
    exit 1
fi
echo -e "${GREEN}✓ Python 3 found${NC}"

# Check AWS credentials
if ! aws sts get-caller-identity &> /dev/null; then
    echo -e "${RED}✗ AWS credentials not configured. Run 'aws configure' first.${NC}"
    exit 1
fi
echo -e "${GREEN}✓ AWS credentials configured${NC}"

# Get AWS account info
AWS_ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
AWS_REGION=$(aws configure get region || echo "us-east-1")
echo -e "${GREEN}✓ AWS Account: ${AWS_ACCOUNT_ID}${NC}"
echo -e "${GREEN}✓ AWS Region: ${AWS_REGION}${NC}"

echo ""
echo "============================================================"
echo "Step 1: Building Lambda Packages"
echo "============================================================"

cd lambda
if [ -f "build.sh" ]; then
    chmod +x build.sh
    ./build.sh
else
    echo -e "${RED}✗ build.sh not found in lambda directory${NC}"
    exit 1
fi
cd ..

echo ""
echo "============================================================"
echo "Step 2: Initializing Terraform"
echo "============================================================"

cd terraform
terraform init

echo ""
echo "============================================================"
echo "Step 3: Planning Terraform Deployment"
echo "============================================================"

terraform plan -out=tfplan

echo ""
echo -e "${YELLOW}Review the plan above. Press Enter to continue with deployment or Ctrl+C to cancel...${NC}"
read

echo ""
echo "============================================================"
echo "Step 4: Deploying Infrastructure to AWS"
echo "============================================================"

terraform apply tfplan

# Get outputs
RUNBOOKS_BUCKET=$(terraform output -raw runbooks_bucket_name)
AGENT_FUNCTION=$(terraform output -raw agent_runner_function_name)

echo ""
echo -e "${GREEN}✓ Infrastructure deployed successfully!${NC}"
echo ""
echo "Resources created:"
echo "  - S3 Buckets: 3 (runbooks, audit logs, rollback artifacts)"
echo "  - DynamoDB Tables: 2 (incidents, runbook stats)"
echo "  - Lambda Functions: 2 (agent_runner, canary_action)"
echo "  - IAM Roles: 2 (reasoning, remediation)"

cd ..

echo ""
echo "============================================================"
echo "Step 5: Uploading Runbooks to S3"
echo "============================================================"

aws s3 sync runbooks/ s3://${RUNBOOKS_BUCKET}/runbooks/
echo -e "${GREEN}✓ Runbooks uploaded to s3://${RUNBOOKS_BUCKET}/runbooks/${NC}"

echo ""
echo "============================================================"
echo "Step 6: Testing the Deployment"
echo "============================================================"

cd test_data

# Generate test incident
echo "Generating test incident..."
python3 simulate_incident.py high_cpu

# Invoke Lambda
echo "Invoking agent..."
aws lambda invoke \
  --function-name ${AGENT_FUNCTION} \
  --payload file://test_incident.json \
  response.json

# Check response
if [ -f "response.json" ]; then
    echo ""
    echo "Response:"
    cat response.json | python3 -m json.tool
    echo ""
    
    # Check if successful
    if grep -q '"statusCode": 200' response.json; then
        echo -e "${GREEN}✓ Test invocation successful!${NC}"
    else
        echo -e "${YELLOW}⚠ Test invocation completed with warnings. Check response above.${NC}"
    fi
else
    echo -e "${RED}✗ No response received${NC}"
fi

cd ..

echo ""
echo "============================================================"
echo "Deployment Complete!"
echo "============================================================"
echo ""
echo "Next steps:"
echo ""
echo "1. View CloudWatch Logs:"
echo "   aws logs tail /aws/lambda/${AGENT_FUNCTION} --follow"
echo ""
echo "2. Check audit logs:"
echo "   aws s3 ls s3://hermes-lite-audit-logs-dev/audits/"
echo ""
echo "3. Query incident data:"
echo "   aws dynamodb scan --table-name hermes-lite-incidents-dev"
echo ""
echo "4. Run more tests:"
echo "   cd test_data"
echo "   python3 simulate_incident.py high_memory"
echo "   aws lambda invoke --function-name ${AGENT_FUNCTION} \\"
echo "     --payload file://test_incident.json response.json"
echo ""
echo "5. Generate visualizations:"
echo "   cd test_data"
echo "   python3 visualize_metrics.py"
echo ""
echo -e "${GREEN}🎉 Hermes-Lite is now live on AWS!${NC}"
echo ""
