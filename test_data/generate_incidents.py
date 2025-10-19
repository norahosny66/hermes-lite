#!/usr/bin/env python3
"""
Generate test incident data for Hermes-Lite demo.

This script generates 30 simulated incidents with varying:
- Alert types (high_cpu, high_memory, disk_space, high_error_rate, high_latency)
- Severity levels
- Services
- Timestamps
"""

import json
import random
from datetime import datetime, timedelta
from typing import List, Dict, Any


# Configuration
ALERT_TYPES = [
    {
        "type": "high_cpu",
        "metric": "CPUUtilization",
        "threshold": 80.0,
        "runbook": "RB001"
    },
    {
        "type": "high_memory",
        "metric": "MemoryUtilization",
        "threshold": 75.0,
        "runbook": "RB002"
    },
    {
        "type": "disk_space_low",
        "metric": "DiskSpaceUtilization",
        "threshold": 85.0,
        "runbook": "RB003"
    },
    {
        "type": "high_error_rate",
        "metric": "ErrorRate",
        "threshold": 0.02,
        "runbook": "RB004"
    },
    {
        "type": "high_latency",
        "metric": "p99_latency_ms",
        "threshold": 500.0,
        "runbook": "RB005"
    }
]

SERVICES = [
    "web-service",
    "api-service",
    "worker-service",
    "database-service",
    "cache-service"
]

SEVERITIES = ["medium", "high", "critical"]


def generate_incident(incident_id: int, timestamp: datetime) -> Dict[str, Any]:
    """Generate a single incident."""
    
    alert_config = random.choice(ALERT_TYPES)
    service = random.choice(SERVICES)
    severity = random.choice(SEVERITIES)
    
    # Generate realistic metric values based on alert type
    if alert_config["type"] == "high_cpu":
        current_value = random.uniform(85.0, 98.0)
    elif alert_config["type"] == "high_memory":
        current_value = random.uniform(80.0, 95.0)
    elif alert_config["type"] == "disk_space_low":
        current_value = random.uniform(88.0, 99.0)
    elif alert_config["type"] == "high_error_rate":
        current_value = random.uniform(0.03, 0.15)
    else:  # high_latency
        current_value = random.uniform(600.0, 2000.0)
    
    incident = {
        "incident_id": f"INC-{incident_id:04d}",
        "timestamp": timestamp.isoformat(),
        "alert_type": alert_config["type"],
        "severity": severity,
        "service": service,
        "metric": alert_config["metric"],
        "current_value": round(current_value, 2),
        "threshold": alert_config["threshold"],
        "description": f"{alert_config['type'].replace('_', ' ').title()} detected on {service}",
        "expected_runbook": alert_config["runbook"],
        "tags": {
            "environment": "production",
            "region": "us-east-1",
            "team": random.choice(["platform", "backend", "infrastructure"])
        }
    }
    
    return incident


def generate_baseline_mttr(incidents: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Generate baseline MTTR data (without Hermes-Lite).
    
    Simulates manual remediation times.
    """
    baseline_data = []
    
    for incident in incidents:
        # Manual remediation takes longer and is more variable
        if incident["severity"] == "critical":
            mttr_minutes = random.uniform(15, 45)
        elif incident["severity"] == "high":
            mttr_minutes = random.uniform(10, 30)
        else:
            mttr_minutes = random.uniform(8, 20)
        
        baseline_data.append({
            "incident_id": incident["incident_id"],
            "alert_type": incident["alert_type"],
            "severity": incident["severity"],
            "mttr_minutes": round(mttr_minutes, 2),
            "remediation_method": "manual",
            "success": random.random() > 0.15  # 85% success rate for manual
        })
    
    return baseline_data


def generate_hermes_mttr(incidents: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Generate Hermes-Lite MTTR data.
    
    Simulates autonomous remediation with faster, more consistent times.
    """
    hermes_data = []
    
    for incident in incidents:
        # Autonomous remediation is faster and more consistent
        if incident["severity"] == "critical":
            mttr_minutes = random.uniform(3, 8)
        elif incident["severity"] == "high":
            mttr_minutes = random.uniform(2, 6)
        else:
            mttr_minutes = random.uniform(1, 4)
        
        hermes_data.append({
            "incident_id": incident["incident_id"],
            "alert_type": incident["alert_type"],
            "severity": incident["severity"],
            "mttr_minutes": round(mttr_minutes, 2),
            "remediation_method": "hermes-lite",
            "runbook_used": incident["expected_runbook"],
            "success": random.random() > 0.05,  # 95% success rate for Hermes
            "confidence_score": round(random.uniform(0.75, 0.98), 2),
            "canary_metrics": {
                "error_rate_improvement": round(random.uniform(30, 70), 2),
                "latency_improvement": round(random.uniform(20, 60), 2),
                "cpu_improvement": round(random.uniform(25, 65), 2)
            }
        })
    
    return hermes_data


def main():
    """Generate all test data."""
    
    print("Generating test incident data...")
    
    # Generate 30 incidents over the past 7 days
    incidents = []
    start_time = datetime.now() - timedelta(days=7)
    
    for i in range(1, 31):
        # Distribute incidents across the week
        incident_time = start_time + timedelta(
            hours=random.uniform(0, 168)  # 7 days * 24 hours
        )
        incident = generate_incident(i, incident_time)
        incidents.append(incident)
    
    # Sort by timestamp
    incidents.sort(key=lambda x: x["timestamp"])
    
    # Save incidents
    with open("incidents.json", "w") as f:
        json.dump(incidents, f, indent=2)
    print(f"✓ Generated {len(incidents)} incidents -> incidents.json")
    
    # Generate baseline MTTR data
    baseline_data = generate_baseline_mttr(incidents)
    with open("baseline_mttr.json", "w") as f:
        json.dump(baseline_data, f, indent=2)
    print(f"✓ Generated baseline MTTR data -> baseline_mttr.json")
    
    # Generate Hermes-Lite MTTR data
    hermes_data = generate_hermes_mttr(incidents)
    with open("hermes_mttr.json", "w") as f:
        json.dump(hermes_data, f, indent=2)
    print(f"✓ Generated Hermes-Lite MTTR data -> hermes_mttr.json")
    
    # Calculate statistics
    baseline_avg = sum(d["mttr_minutes"] for d in baseline_data) / len(baseline_data)
    hermes_avg = sum(d["mttr_minutes"] for d in hermes_data) / len(hermes_data)
    improvement = ((baseline_avg - hermes_avg) / baseline_avg) * 100
    
    baseline_success = sum(1 for d in baseline_data if d["success"]) / len(baseline_data) * 100
    hermes_success = sum(1 for d in hermes_data if d["success"]) / len(hermes_data) * 100
    
    print("\n" + "="*60)
    print("STATISTICS")
    print("="*60)
    print(f"Baseline (Manual) MTTR:     {baseline_avg:.2f} minutes")
    print(f"Hermes-Lite MTTR:           {hermes_avg:.2f} minutes")
    print(f"Improvement:                {improvement:.1f}%")
    print(f"Baseline Success Rate:      {baseline_success:.1f}%")
    print(f"Hermes-Lite Success Rate:   {hermes_success:.1f}%")
    print("="*60)
    
    # Save summary statistics
    summary = {
        "total_incidents": len(incidents),
        "baseline": {
            "average_mttr_minutes": round(baseline_avg, 2),
            "success_rate_percent": round(baseline_success, 2)
        },
        "hermes_lite": {
            "average_mttr_minutes": round(hermes_avg, 2),
            "success_rate_percent": round(hermes_success, 2)
        },
        "improvement": {
            "mttr_reduction_percent": round(improvement, 2),
            "success_rate_increase_percent": round(hermes_success - baseline_success, 2)
        }
    }
    
    with open("summary_statistics.json", "w") as f:
        json.dump(summary, f, indent=2)
    print("\n✓ Generated summary statistics -> summary_statistics.json")


if __name__ == "__main__":
    main()