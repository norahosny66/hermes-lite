#!/usr/bin/env python3
"""
Generate CSV metrics file for easy visualization and analysis.
"""

import json
import csv


def main():
    """Generate CSV from JSON data."""
    
    print("Generating metrics CSV...")
    
    # Load data
    with open("incidents.json") as f:
        incidents = json.load(f)
    
    with open("baseline_mttr.json") as f:
        baseline_data = json.load(f)
    
    with open("hermes_mttr.json") as f:
        hermes_data = json.load(f)
    
    # Create combined CSV
    with open("metrics_comparison.csv", "w", newline="") as f:
        writer = csv.writer(f)
        
        # Header
        writer.writerow([
            "Incident ID",
            "Alert Type",
            "Severity",
            "Service",
            "Baseline MTTR (min)",
            "Hermes MTTR (min)",
            "Improvement (%)",
            "Baseline Success",
            "Hermes Success",
            "Runbook Used",
            "Confidence Score"
        ])
        
        # Data rows
        for i, incident in enumerate(incidents):
            baseline = baseline_data[i]
            hermes = hermes_data[i]
            
            improvement = ((baseline["mttr_minutes"] - hermes["mttr_minutes"]) / 
                          baseline["mttr_minutes"] * 100)
            
            writer.writerow([
                incident["incident_id"],
                incident["alert_type"],
                incident["severity"],
                incident["service"],
                baseline["mttr_minutes"],
                hermes["mttr_minutes"],
                round(improvement, 2),
                "Yes" if baseline["success"] else "No",
                "Yes" if hermes["success"] else "No",
                hermes["runbook_used"],
                hermes["confidence_score"]
            ])
    
    print("✓ Generated metrics_comparison.csv")
    
    # Create summary CSV
    with open("summary_metrics.csv", "w", newline="") as f:
        writer = csv.writer(f)
        
        writer.writerow(["Metric", "Baseline (Manual)", "Hermes-Lite", "Improvement"])
        
        baseline_avg = sum(d["mttr_minutes"] for d in baseline_data) / len(baseline_data)
        hermes_avg = sum(d["mttr_minutes"] for d in hermes_data) / len(hermes_data)
        mttr_improvement = ((baseline_avg - hermes_avg) / baseline_avg) * 100
        
        baseline_success = sum(1 for d in baseline_data if d["success"]) / len(baseline_data) * 100
        hermes_success = sum(1 for d in hermes_data if d["success"]) / len(hermes_data) * 100
        
        writer.writerow([
            "Average MTTR (minutes)",
            round(baseline_avg, 2),
            round(hermes_avg, 2),
            f"{mttr_improvement:.1f}%"
        ])
        
        writer.writerow([
            "Success Rate (%)",
            round(baseline_success, 1),
            round(hermes_success, 1),
            f"+{hermes_success - baseline_success:.1f}%"
        ])
        
        # Calculate by alert type
        writer.writerow([])
        writer.writerow(["Alert Type", "Baseline MTTR", "Hermes MTTR", "Improvement"])
        
        alert_types = set(i["alert_type"] for i in incidents)
        for alert_type in sorted(alert_types):
            baseline_for_type = [b for i, b in zip(incidents, baseline_data) 
                                if i["alert_type"] == alert_type]
            hermes_for_type = [h for i, h in zip(incidents, hermes_data) 
                              if i["alert_type"] == alert_type]
            
            if baseline_for_type and hermes_for_type:
                baseline_avg_type = sum(d["mttr_minutes"] for d in baseline_for_type) / len(baseline_for_type)
                hermes_avg_type = sum(d["mttr_minutes"] for d in hermes_for_type) / len(hermes_for_type)
                improvement_type = ((baseline_avg_type - hermes_avg_type) / baseline_avg_type) * 100
                
                writer.writerow([
                    alert_type,
                    round(baseline_avg_type, 2),
                    round(hermes_avg_type, 2),
                    f"{improvement_type:.1f}%"
                ])
    
    print("✓ Generated summary_metrics.csv")
    print("\nAll CSV files generated successfully!")


if __name__ == "__main__":
    main()