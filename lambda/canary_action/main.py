"""
Hermes-Lite Canary Action Lambda Function

This Lambda function executes remediation actions in canary mode, collects
health metrics, and determines whether the fix should be promoted or rolled back.
"""

import json
import os
import boto3
import time
import random
from typing import Dict, Any, List

# Initialize AWS clients
s3_client = boto3.client('s3')
ec2_client = boto3.client('ec2')
ecs_client = boto3.client('ecs')
cloudwatch = boto3.client('cloudwatch')

# Environment variables
ROLLBACK_ARTIFACTS_BUCKET = os.environ['ROLLBACK_ARTIFACTS_BUCKET']
AWS_REGION = os.environ['AWS_REGION']


def lambda_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    Main Lambda handler for canary remediation actions.
    
    Args:
        event: Contains incident_id, runbook_id, and action
        context: Lambda context object
        
    Returns:
        Execution results with metrics
    """
    try:
        incident_id = event['incident_id']
        runbook_id = event['runbook_id']
        action = event.get('action', 'apply')
        
        print(f"Executing canary action for incident: {incident_id}")
        print(f"Runbook: {runbook_id}, Action: {action}")
        
        # Get baseline metrics before remediation
        baseline_metrics = collect_metrics('before')
        print(f"Baseline metrics: {json.dumps(baseline_metrics)}")
        
        # Execute the remediation action
        if action == 'apply':
            execution_result = apply_remediation(incident_id, runbook_id)
        elif action == 'rollback':
            execution_result = rollback_remediation(incident_id, runbook_id)
        else:
            raise ValueError(f"Unknown action: {action}")
        
        print(f"Execution result: {json.dumps(execution_result)}")
        
        # Wait for metrics to stabilize
        time.sleep(5)
        
        # Collect metrics after remediation
        after_metrics = collect_metrics('after')
        print(f"After metrics: {json.dumps(after_metrics)}")
        
        # Calculate deltas
        metrics_delta = calculate_metrics_delta(baseline_metrics, after_metrics)
        print(f"Metrics delta: {json.dumps(metrics_delta)}")
        
        return {
            'statusCode': 200,
            'success': execution_result['success'],
            'incident_id': incident_id,
            'runbook_id': runbook_id,
            'action': action,
            'baseline_metrics': baseline_metrics,
            'after_metrics': after_metrics,
            'metrics': metrics_delta,
            'execution_details': execution_result
        }
        
    except Exception as e:
        print(f"Error in canary action: {str(e)}")
        return {
            'statusCode': 500,
            'success': False,
            'error': str(e),
            'metrics': {}
        }


def apply_remediation(incident_id: str, runbook_id: str) -> Dict[str, Any]:
    """
    Apply the remediation action specified in the runbook.
    
    Args:
        incident_id: Unique incident identifier
        runbook_id: Runbook to execute
        
    Returns:
        Execution results
    """
    try:
        # In a real implementation, this would:
        # 1. Retrieve the runbook from S3
        # 2. Parse the remediation steps
        # 3. Execute each step (e.g., restart service, scale up, apply config)
        # 4. Save rollback artifacts to S3
        
        # For demo purposes, simulate different remediation actions
        if 'cpu' in runbook_id.lower():
            result = remediate_high_cpu(incident_id)
        elif 'memory' in runbook_id.lower():
            result = remediate_high_memory(incident_id)
        elif 'disk' in runbook_id.lower():
            result = remediate_disk_space(incident_id)
        else:
            result = generic_remediation(incident_id)
        
        # Save rollback artifact
        save_rollback_artifact(incident_id, result)
        
        return {
            'success': True,
            'action_taken': result['action'],
            'details': result.get('details', {})
        }
        
    except Exception as e:
        print(f"Error applying remediation: {str(e)}")
        return {
            'success': False,
            'error': str(e)
        }


def rollback_remediation(incident_id: str, runbook_id: str) -> Dict[str, Any]:
    """
    Rollback a previously applied remediation.
    
    Args:
        incident_id: Unique incident identifier
        runbook_id: Runbook that was executed
        
    Returns:
        Rollback results
    """
    try:
        # Retrieve rollback artifact from S3
        artifact_key = f'rollback/{incident_id}.json'
        
        try:
            response = s3_client.get_object(
                Bucket=ROLLBACK_ARTIFACTS_BUCKET,
                Key=artifact_key
            )
            artifact = json.loads(response['Body'].read().decode('utf-8'))
        except s3_client.exceptions.NoSuchKey:
            print(f"No rollback artifact found for {incident_id}")
            artifact = {}
        
        # Execute rollback steps
        # In a real implementation, this would reverse the remediation actions
        
        return {
            'success': True,
            'action_taken': 'rollback',
            'artifact': artifact
        }
        
    except Exception as e:
        print(f"Error rolling back remediation: {str(e)}")
        return {
            'success': False,
            'error': str(e)
        }


def remediate_high_cpu(incident_id: str) -> Dict[str, Any]:
    """
    Remediate high CPU usage.
    
    Typical actions:
    - Restart service
    - Kill runaway processes
    - Scale horizontally
    """
    print(f"Remediating high CPU for incident {incident_id}")
    
    # Simulate remediation
    action = random.choice([
        'restart_service',
        'kill_process',
        'scale_out'
    ])
    
    return {
        'action': f'high_cpu_{action}',
        'details': {
            'service': 'web-service',
            'previous_instances': 2,
            'new_instances': 3 if action == 'scale_out' else 2
        }
    }


def remediate_high_memory(incident_id: str) -> Dict[str, Any]:
    """
    Remediate high memory usage.
    
    Typical actions:
    - Clear caches
    - Restart service
    - Increase memory limits
    """
    print(f"Remediating high memory for incident {incident_id}")
    
    action = random.choice([
        'clear_cache',
        'restart_service',
        'increase_memory'
    ])
    
    return {
        'action': f'high_memory_{action}',
        'details': {
            'service': 'web-service',
            'previous_memory_mb': 512,
            'new_memory_mb': 1024 if action == 'increase_memory' else 512
        }
    }


def remediate_disk_space(incident_id: str) -> Dict[str, Any]:
    """
    Remediate disk space issues.
    
    Typical actions:
    - Clean up logs
    - Remove old artifacts
    - Expand volume
    """
    print(f"Remediating disk space for incident {incident_id}")
    
    action = random.choice([
        'cleanup_logs',
        'remove_artifacts',
        'expand_volume'
    ])
    
    return {
        'action': f'disk_space_{action}',
        'details': {
            'volume_id': 'vol-12345678',
            'previous_size_gb': 50,
            'new_size_gb': 100 if action == 'expand_volume' else 50,
            'freed_space_gb': 10 if action != 'expand_volume' else 0
        }
    }


def generic_remediation(incident_id: str) -> Dict[str, Any]:
    """
    Generic remediation action.
    """
    print(f"Applying generic remediation for incident {incident_id}")
    
    return {
        'action': 'generic_restart',
        'details': {
            'service': 'web-service',
            'action': 'restart'
        }
    }


def collect_metrics(phase: str) -> Dict[str, float]:
    """
    Collect health metrics from CloudWatch (simulated for demo).
    
    In a real implementation, this would call CloudWatch GetMetricData
    to retrieve actual metrics.
    
    Args:
        phase: 'before' or 'after'
        
    Returns:
        Dictionary of metric values
    """
    # Simulate CloudWatch metrics
    # In production, this would be actual CloudWatch API calls
    
    base_error_rate = random.uniform(0.01, 0.05)
    base_latency = random.uniform(100, 300)
    base_cpu = random.uniform(60, 90)
    
    # Simulate improvement in 'after' phase
    if phase == 'after':
        # 70% chance of improvement
        if random.random() < 0.7:
            base_error_rate *= 0.5
            base_latency *= 0.7
            base_cpu *= 0.6
    
    return {
        'error_rate': round(base_error_rate, 4),
        'latency_p99_ms': round(base_latency, 2),
        'cpu_utilization_percent': round(base_cpu, 2),
        'memory_utilization_percent': round(random.uniform(50, 80), 2),
        'request_count': random.randint(1000, 5000)
    }


def calculate_metrics_delta(
    baseline: Dict[str, float],
    after: Dict[str, float]
) -> Dict[str, float]:
    """
    Calculate the change in metrics.
    
    Args:
        baseline: Metrics before remediation
        after: Metrics after remediation
        
    Returns:
        Delta values (negative = improvement for error/latency/cpu)
    """
    return {
        'error_rate_delta': after['error_rate'] - baseline['error_rate'],
        'latency_delta': after['latency_p99_ms'] - baseline['latency_p99_ms'],
        'cpu_delta': after['cpu_utilization_percent'] - baseline['cpu_utilization_percent'],
        'memory_delta': after['memory_utilization_percent'] - baseline['memory_utilization_percent'],
        'error_rate_improvement_percent': (
            (baseline['error_rate'] - after['error_rate']) / baseline['error_rate'] * 100
            if baseline['error_rate'] > 0 else 0
        ),
        'latency_improvement_percent': (
            (baseline['latency_p99_ms'] - after['latency_p99_ms']) / baseline['latency_p99_ms'] * 100
            if baseline['latency_p99_ms'] > 0 else 0
        ),
        'cpu_improvement_percent': (
            (baseline['cpu_utilization_percent'] - after['cpu_utilization_percent']) / 
            baseline['cpu_utilization_percent'] * 100
            if baseline['cpu_utilization_percent'] > 0 else 0
        )
    }


def save_rollback_artifact(incident_id: str, remediation_result: Dict[str, Any]) -> None:
    """
    Save rollback information to S3.
    
    Args:
        incident_id: Unique incident identifier
        remediation_result: Details of the remediation action
    """
    try:
        artifact = {
            'incident_id': incident_id,
            'timestamp': int(time.time()),
            'remediation_action': remediation_result,
            'rollback_steps': generate_rollback_steps(remediation_result)
        }
        
        s3_client.put_object(
            Bucket=ROLLBACK_ARTIFACTS_BUCKET,
            Key=f'rollback/{incident_id}.json',
            Body=json.dumps(artifact, indent=2),
            ContentType='application/json'
        )
        
        print(f"Saved rollback artifact for {incident_id}")
        
    except Exception as e:
        print(f"Error saving rollback artifact: {str(e)}")


def generate_rollback_steps(remediation_result: Dict[str, Any]) -> List[str]:
    """
    Generate rollback steps based on the remediation action.
    
    Args:
        remediation_result: Details of the remediation action
        
    Returns:
        List of rollback steps
    """
    action = remediation_result.get('action', '')
    
    if 'scale_out' in action:
        return ['Scale back to original instance count']
    elif 'restart' in action:
        return ['No rollback needed - service already restarted']
    elif 'increase_memory' in action:
        return ['Revert memory limit to previous value']
    elif 'expand_volume' in action:
        return ['Note: Volume expansion cannot be automatically reversed']
    else:
        return ['Manual rollback may be required']
