#!/usr/bin/env python3
"""
Simulate an incident trigger for testing the Hermes-Lite agent.

This script can be used to trigger the agent_runner Lambda function
with a test incident.
"""

import json
import sys
import random
from datetime import datetime


INCIDENT_TEMPLATES = {
    "high_cpu": {
        "alert_type": "high_cpu",
        "severity": "high",
        "service": "web-service",
        "metric": "CPUUtilization",
        "current_value": 92.5,
        "threshold": 80.0,
        "description": "CPU utilization exceeded threshold on web-service",
        "tags": {
            "environment": "production",
            "region": "us-east-1",
            "team": "platform"
        }
    },
    "high_memory": {
        "alert_type": "high_memory",
        "severity": "high",
        "service": "api-service",
        "metric": "MemoryUtilization",
        "current_value": 88.3,
        "threshold": 75.0,
        "description": "Memory utilization exceeded threshold on api-service",
        "tags": {
            "environment": "production",
            "region": "us-east-1",
            "team": "backend"
        }
    },
    "disk_space": {
        "alert_type": "disk_space_low",
        "severity": "critical",
        "service": "database-service",
        "metric": "DiskSpaceUtilization",
        "current_value": 94.7,
        "threshold": 85.0,
        "description": "Disk space critically low on database-service",
        "tags": {
            "environment": "production",
            "region": "us-east-1",
            "team": "infrastructure"
        }
    },
    "high_error_rate": {
        "alert_type": "high_error_rate",
        "severity": "critical",
        "service": "web-service",
        "metric": "ErrorRate",
        "current_value": 0.08,
        "threshold": 0.02,
        "description": "Error rate exceeded threshold on web-service",
        "tags": {
            "environment": "production",
            "region": "us-east-1",
            "team": "platform"
        }
    },
    "high_latency": {
        "alert_type": "high_latency",
        "severity": "medium",
        "service": "api-service",
        "metric": "p99_latency_ms",
        "current_value": 1250.0,
        "threshold": 500.0,
        "description": "P99 latency exceeded threshold on api-service",
        "tags": {
            "environment": "production",
            "region": "us-east-1",
            "team": "backend"
        }
    }
}


def generate_incident_payload(incident_type: str = None) -> dict:
    """
    Generate an incident payload for testing.
    
    Args:
        incident_type: Type of incident (high_cpu, high_memory, etc.)
                      If None, randomly selects one.
    
    Returns:
        Incident payload dictionary
    """
    if incident_type is None:
        incident_type = random.choice(list(INCIDENT_TEMPLATES.keys()))
    
    if incident_type not in INCIDENT_TEMPLATES:
        print(f"Error: Unknown incident type '{incident_type}'")
        print(f"Available types: {', '.join(INCIDENT_TEMPLATES.keys())}")
        sys.exit(1)
    
    # Copy template and add timestamp
    payload = INCIDENT_TEMPLATES[incident_type].copy()
    payload["timestamp"] = datetime.utcnow().isoformat() + "Z"
    
    return payload


def main():
    """Main function."""
    
    if len(sys.argv) > 1:
        incident_type = sys.argv[1]
    else:
        incident_type = None
    
    payload = generate_incident_payload(incident_type)
    
    # Save to file
    output_file = "test_incident.json"
    with open(output_file, "w") as f:
        json.dump(payload, f, indent=2)
    
    print(f"Generated test incident: {payload['alert_type']}")
    print(f"Severity: {payload['severity']}")
    print(f"Service: {payload['service']}")
    print(f"Metric: {payload['metric']} = {payload['current_value']} (threshold: {payload['threshold']})")
    print(f"\nSaved to: {output_file}")
    print("\nTo invoke the Lambda function:")
    print(f"aws lambda invoke --function-name hermes-lite-agent-runner-dev \\")
    print(f"  --payload file://{output_file} \\")
    print(f"  response.json")
    print("\nPayload:")
    print(json.dumps(payload, indent=2))


if __name__ == "__main__":
    main()
