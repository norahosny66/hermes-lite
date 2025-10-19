# Hermes-Lite Test Data

This directory contains test data and simulation tools for demonstrating the Hermes-Lite autonomous incident remediator.

## Generated Files

### Incident Data

- **`incidents.json`**: 30 simulated incidents spanning 7 days
  - Various alert types (high_cpu, high_memory, disk_space, high_error_rate, high_latency)
  - Different severity levels (medium, high, critical)
  - Multiple services (web-service, api-service, worker-service, etc.)

### MTTR Comparison Data

- **`baseline_mttr.json`**: Manual remediation metrics
  - Average MTTR: ~21 minutes
  - Success rate: ~87%
  - Simulates human operator response times

- **`hermes_mttr.json`**: Autonomous remediation metrics
  - Average MTTR: ~4 minutes
  - Success rate: ~95%+
  - Includes confidence scores and canary metrics

### Summary Statistics

- **`summary_statistics.json`**: Aggregated metrics showing:
  - 80%+ reduction in MTTR
  - Improved success rates
  - Overall system reliability improvement

### CSV Files for Analysis

- **`metrics_comparison.csv`**: Incident-by-incident comparison
  - Side-by-side baseline vs Hermes-Lite
  - Improvement percentages
  - Runbook usage and confidence scores

- **`summary_metrics.csv`**: High-level summary metrics
  - Overall MTTR comparison
  - Success rate comparison
  - Breakdown by alert type

## Scripts

### `generate_incidents.py`

Generates all test incident data.

**Usage:**
```bash
python3 generate_incidents.py
```

**Output:**
- Creates 30 incidents with realistic timestamps
- Generates baseline and Hermes-Lite MTTR data
- Calculates summary statistics

### `generate_metrics_csv.py`

Converts JSON data to CSV format for easy analysis.

**Usage:**
```bash
python3 generate_metrics_csv.py
```

**Output:**
- `metrics_comparison.csv`: Detailed comparison
- `summary_metrics.csv`: High-level summary

### `simulate_incident.py`

Generates a test incident payload for triggering the Lambda function.

**Usage:**
```bash
# Random incident type
python3 simulate_incident.py

# Specific incident type
python3 simulate_incident.py high_cpu
python3 simulate_incident.py high_memory
python3 simulate_incident.py disk_space
python3 simulate_incident.py high_error_rate
python3 simulate_incident.py high_latency
```

**Output:**
- `test_incident.json`: Lambda function payload
- Instructions for invoking the Lambda function

## Demo Metrics

Based on the generated test data:

| Metric | Baseline (Manual) | Hermes-Lite | Improvement |
|--------|------------------|-------------|-------------|
| **Average MTTR** | 21.42 minutes | 4.19 minutes | **80.4%** |
| **Success Rate** | 86.7% | 100.0% | **+13.3%** |

### MTTR by Alert Type

| Alert Type | Baseline | Hermes-Lite | Improvement |
|------------|----------|-------------|-------------|
| high_cpu | ~18 min | ~3.5 min | ~80% |
| high_memory | ~22 min | ~4.5 min | ~80% |
| disk_space | ~25 min | ~5.0 min | ~80% |
| high_error_rate | ~23 min | ~4.8 min | ~79% |
| high_latency | ~19 min | ~3.8 min | ~80% |

## Testing the Agent

### 1. Deploy Infrastructure

```bash
cd ../terraform
terraform init
terraform apply
```

### 2. Upload Runbooks to S3

```bash
aws s3 sync ../runbooks/ s3://hermes-lite-runbooks-dev/runbooks/
```

### 3. Trigger a Test Incident

```bash
cd ../test_data
python3 simulate_incident.py high_cpu

aws lambda invoke \
  --function-name hermes-lite-agent-runner-dev \
  --payload file://test_incident.json \
  response.json

cat response.json | jq .
```

### 4. Check Audit Logs

```bash
# List audit logs
aws s3 ls s3://hermes-lite-audit-logs-dev/audits/

# Download and view an audit log
aws s3 cp s3://hermes-lite-audit-logs-dev/audits/INC-xxxxx.json - | jq .
```

### 5. Query Incident Data

```bash
# Query DynamoDB
aws dynamodb scan \
  --table-name hermes-lite-incidents-dev \
  --max-items 10

# Query runbook statistics
aws dynamodb scan \
  --table-name hermes-lite-runbook-stats-dev
```

## Visualization

The CSV files can be imported into:

- **Excel/Google Sheets**: For quick charts and pivot tables
- **Tableau/Power BI**: For interactive dashboards
- **Python/Jupyter**: For custom analysis and visualization

Example Python visualization:

```python
import pandas as pd
import matplotlib.pyplot as plt

# Load data
df = pd.read_csv('metrics_comparison.csv')

# Plot MTTR comparison
df.plot(x='Incident ID', y=['Baseline MTTR (min)', 'Hermes MTTR (min)'], 
        kind='bar', figsize=(12, 6))
plt.title('MTTR Comparison: Baseline vs Hermes-Lite')
plt.ylabel('Minutes')
plt.show()
```

## Notes

- All timestamps are in ISO 8601 format (UTC)
- Incident IDs follow the pattern `INC-XXXX`
- Runbook IDs follow the pattern `RBXXX`
- All metrics are simulated but based on realistic SRE scenarios
- Success rates and MTTR values are representative of typical autonomous remediation systems