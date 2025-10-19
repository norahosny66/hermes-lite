
```json
{
  "alert_type": "high_cpu",
  "severity": "high",
  "service": "web-service",
  "metric": "CPUUtilization",
  "current_value": 95.5,
  "threshold": 80.0,
  "description": "CPU utilization exceeded threshold"
}
```

## Compliance and Security

- All actions are logged with full provenance
- IAM roles follow least-privilege principle
- Sensitive data is encrypted at rest (S3, DynamoDB)
- Audit logs are immutable (S3 versioning enabled)