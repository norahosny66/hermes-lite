"""
Hermes-Lite Agent Runner Lambda Function

This Lambda function serves as the main orchestrator for the Hermes-Lite
autonomous incident remediator. It receives incident alerts, uses AWS Bedrock
to reason about the incident, retrieves relevant runbooks from S3, and
coordinates the remediation process.
"""

import json
import os
import boto3
import time
from datetime import datetime
from typing import Dict, List, Any, Optional

# Initialize AWS clients
s3_client = boto3.client('s3')
dynamodb = boto3.resource('dynamodb')
bedrock_runtime = boto3.client('bedrock-runtime')
lambda_client = boto3.client('lambda')
cloudwatch = boto3.client('cloudwatch')

# Environment variables
RUNBOOKS_BUCKET = os.environ['RUNBOOKS_BUCKET']
AUDIT_LOGS_BUCKET = os.environ['AUDIT_LOGS_BUCKET']
INCIDENTS_TABLE = os.environ['INCIDENTS_TABLE']
RUNBOOK_STATS_TABLE = os.environ['RUNBOOK_STATS_TABLE']
CANARY_ACTION_FUNCTION = os.environ['CANARY_ACTION_FUNCTION']
AWS_REGION = os.environ['AWS_REGION']

# DynamoDB tables
incidents_table = dynamodb.Table(INCIDENTS_TABLE)
runbook_stats_table = dynamodb.Table(RUNBOOK_STATS_TABLE)


def lambda_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    Main Lambda handler for incident remediation.
    
    Args:
        event: CloudWatch alert or incident trigger event
        context: Lambda context object
        
    Returns:
        Response with incident_id and remediation status
    """
    try:
        # Generate unique incident ID
        incident_id = f"INC-{int(time.time() * 1000)}"
        timestamp = int(time.time())
        
        print(f"Processing incident: {incident_id}")
        print(f"Event: {json.dumps(event)}")
        
        # Step 1: Analyze the alert
        alert_analysis = analyze_alert(event)
        print(f"Alert analysis: {json.dumps(alert_analysis)}")
        
        # Step 2: Retrieve relevant runbooks
        runbooks = retrieve_runbooks(alert_analysis)
        print(f"Retrieved {len(runbooks)} runbooks")
        
        # Step 3: Use Bedrock to reason about the incident and propose fixes
        remediation_plan = propose_remediation(alert_analysis, runbooks)
        print(f"Remediation plan: {json.dumps(remediation_plan)}")
        
        # Step 4: Execute canary remediation
        canary_result = execute_canary_remediation(
            incident_id,
            remediation_plan
        )
        print(f"Canary result: {json.dumps(canary_result)}")
        
        # Step 5: Decide whether to promote or rollback
        decision = make_decision(canary_result)
        print(f"Decision: {decision}")
        
        # Step 6: Save audit trail
        save_audit_trail(
            incident_id,
            timestamp,
            event,
            alert_analysis,
            remediation_plan,
            canary_result,
            decision
        )
        
        # Step 7: Update runbook statistics
        update_runbook_stats(
            remediation_plan['runbook_id'],
            decision == 'promote'
        )
        
        return {
            'statusCode': 200,
            'body': json.dumps({
                'incident_id': incident_id,
                'decision': decision,
                'runbook_id': remediation_plan['runbook_id'],
                'timestamp': timestamp
            })
        }
        
    except Exception as e:
        print(f"Error processing incident: {str(e)}")
        return {
            'statusCode': 500,
            'body': json.dumps({
                'error': str(e)
            })
        }


def analyze_alert(event: Dict[str, Any]) -> Dict[str, Any]:
    """
    Analyze the incoming alert to extract key information.
    
    Args:
        event: Raw alert event
        
    Returns:
        Structured alert analysis
    """
    # Extract alert details
    alert_type = event.get('alert_type', 'unknown')
    severity = event.get('severity', 'medium')
    service = event.get('service', 'unknown')
    metric = event.get('metric', 'unknown')
    current_value = event.get('current_value', 0)
    threshold = event.get('threshold', 0)
    
    return {
        'alert_type': alert_type,
        'severity': severity,
        'service': service,
        'metric': metric,
        'current_value': current_value,
        'threshold': threshold,
        'description': event.get('description', ''),
        'tags': event.get('tags', {})
    }


def retrieve_runbooks(alert_analysis: Dict[str, Any]) -> List[Dict[str, Any]]:
    """
    Retrieve relevant runbooks from S3 based on alert analysis.
    
    Args:
        alert_analysis: Structured alert information
        
    Returns:
        List of relevant runbooks
    """
    runbooks = []
    
    try:
        # List all runbooks in S3
        response = s3_client.list_objects_v2(
            Bucket=RUNBOOKS_BUCKET,
            Prefix='runbooks/'
        )
        
        if 'Contents' not in response:
            return runbooks
        
        # Retrieve each runbook
        for obj in response['Contents']:
            key = obj['Key']
            if not key.endswith('.json'):
                continue
                
            runbook_obj = s3_client.get_object(
                Bucket=RUNBOOKS_BUCKET,
                Key=key
            )
            runbook_content = json.loads(runbook_obj['Body'].read().decode('utf-8'))
            
            # Check if runbook is relevant to this alert
            if is_runbook_relevant(runbook_content, alert_analysis):
                runbooks.append(runbook_content)
        
        # Sort by relevance score (if available)
        runbooks.sort(
            key=lambda x: x.get('relevance_score', 0),
            reverse=True
        )
        
    except Exception as e:
        print(f"Error retrieving runbooks: {str(e)}")
    
    return runbooks


def is_runbook_relevant(runbook: Dict[str, Any], alert: Dict[str, Any]) -> bool:
    """
    Check if a runbook is relevant to the current alert.
    
    Args:
        runbook: Runbook content
        alert: Alert analysis
        
    Returns:
        True if runbook is relevant
    """
    # Check if alert type matches
    if alert['alert_type'] in runbook.get('applicable_alerts', []):
        return True
    
    # Check if service matches
    if alert['service'] in runbook.get('applicable_services', []):
        return True
    
    # Check if metric matches
    if alert['metric'] in runbook.get('applicable_metrics', []):
        return True
    
    return False


def propose_remediation(
    alert_analysis: Dict[str, Any],
    runbooks: List[Dict[str, Any]]
) -> Dict[str, Any]:
    """
    Use AWS Bedrock to reason about the incident and propose a remediation plan.
    
    Args:
        alert_analysis: Structured alert information
        runbooks: List of relevant runbooks
        
    Returns:
        Remediation plan with ranked options
    """
    # Prepare prompt for Bedrock
    prompt = f"""You are an expert Site Reliability Engineer analyzing a production incident.

Incident Details:
- Alert Type: {alert_analysis['alert_type']}
- Severity: {alert_analysis['severity']}
- Service: {alert_analysis['service']}
- Metric: {alert_analysis['metric']}
- Current Value: {alert_analysis['current_value']}
- Threshold: {alert_analysis['threshold']}
- Description: {alert_analysis['description']}

Available Runbooks:
{json.dumps(runbooks, indent=2)}

Based on this information, please:
1. Identify the most likely root cause
2. Select the most appropriate runbook
3. Explain your reasoning
4. Provide any safety considerations

Respond in JSON format with the following structure:
{{
    "root_cause": "...",
    "runbook_id": "...",
    "reasoning": "...",
    "safety_notes": "...",
    "confidence": 0.0-1.0
}}
"""
    
    try:
        # Call Bedrock
        response = bedrock_runtime.invoke_model(
            modelId='anthropic.claude-3-sonnet-20240229-v1:0',
            contentType='application/json',
            accept='application/json',
            body=json.dumps({
                'anthropic_version': 'bedrock-2023-05-31',
                'max_tokens': 2000,
                'messages': [
                    {
                        'role': 'user',
                        'content': prompt
                    }
                ]
            })
        )
        
        # Parse response
        response_body = json.loads(response['body'].read())
        content = response_body['content'][0]['text']
        
        # Extract JSON from response
        import re
        json_match = re.search(r'\{.*\}', content, re.DOTALL)
        if json_match:
            remediation_plan = json.loads(json_match.group())
        else:
            # Fallback to first runbook
            remediation_plan = {
                'root_cause': 'Unable to determine',
                'runbook_id': runbooks[0]['id'] if runbooks else 'unknown',
                'reasoning': 'Fallback to first available runbook',
                'safety_notes': 'Manual review recommended',
                'confidence': 0.5
            }
        
        # Add full reasoning output for audit
        remediation_plan['full_reasoning'] = content
        
        return remediation_plan
        
    except Exception as e:
        print(f"Error calling Bedrock: {str(e)}")
        # Fallback plan
        return {
            'root_cause': 'Error in reasoning',
            'runbook_id': runbooks[0]['id'] if runbooks else 'unknown',
            'reasoning': f'Error: {str(e)}',
            'safety_notes': 'Manual intervention required',
            'confidence': 0.0,
            'full_reasoning': ''
        }


def execute_canary_remediation(
    incident_id: str,
    remediation_plan: Dict[str, Any]
) -> Dict[str, Any]:
    """
    Execute the remediation in canary mode via the canary_action Lambda.
    
    Args:
        incident_id: Unique incident identifier
        remediation_plan: Plan from Bedrock reasoning
        
    Returns:
        Canary execution results including metrics
    """
    try:
        # Invoke canary action Lambda
        response = lambda_client.invoke(
            FunctionName=CANARY_ACTION_FUNCTION,
            InvocationType='RequestResponse',
            Payload=json.dumps({
                'incident_id': incident_id,
                'runbook_id': remediation_plan['runbook_id'],
                'action': 'apply'
            })
        )
        
        # Parse response
        payload = json.loads(response['Payload'].read())
        
        return payload
        
    except Exception as e:
        print(f"Error executing canary remediation: {str(e)}")
        return {
            'success': False,
            'error': str(e),
            'metrics': {}
        }


def make_decision(canary_result: Dict[str, Any]) -> str:
    """
    Decide whether to promote or rollback based on canary metrics.
    
    Args:
        canary_result: Results from canary execution
        
    Returns:
        'promote' or 'rollback'
    """
    if not canary_result.get('success', False):
        return 'rollback'
    
    metrics = canary_result.get('metrics', {})
    
    # Check if metrics improved
    error_rate_improved = metrics.get('error_rate_delta', 0) < 0
    latency_improved = metrics.get('latency_delta', 0) < 0
    cpu_improved = metrics.get('cpu_delta', 0) < 0
    
    # Simple heuristic: promote if at least 2 out of 3 metrics improved
    improvements = sum([error_rate_improved, latency_improved, cpu_improved])
    
    if improvements >= 2:
        return 'promote'
    else:
        return 'rollback'


def save_audit_trail(
    incident_id: str,
    timestamp: int,
    original_event: Dict[str, Any],
    alert_analysis: Dict[str, Any],
    remediation_plan: Dict[str, Any],
    canary_result: Dict[str, Any],
    decision: str
) -> None:
    """
    Save comprehensive audit trail to S3 and DynamoDB.
    
    Args:
        incident_id: Unique incident identifier
        timestamp: Incident timestamp
        original_event: Original alert event
        alert_analysis: Structured alert analysis
        remediation_plan: Bedrock reasoning output
        canary_result: Canary execution results
        decision: Final decision (promote/rollback)
    """
    # Save to DynamoDB
    try:
        incidents_table.put_item(
            Item={
                'incident_id': incident_id,
                'timestamp': timestamp,
                'runbook_id': remediation_plan['runbook_id'],
                'alert_type': alert_analysis['alert_type'],
                'service': alert_analysis['service'],
                'decision': decision,
                'success': decision == 'promote',
                'confidence': remediation_plan.get('confidence', 0.0)
            }
        )
    except Exception as e:
        print(f"Error saving to DynamoDB: {str(e)}")
    
    # Save detailed audit to S3
    try:
        audit_data = {
            'incident_id': incident_id,
            'timestamp': timestamp,
            'datetime': datetime.fromtimestamp(timestamp).isoformat(),
            'original_event': original_event,
            'alert_analysis': alert_analysis,
            'remediation_plan': remediation_plan,
            'canary_result': canary_result,
            'decision': decision
        }
        
        s3_client.put_object(
            Bucket=AUDIT_LOGS_BUCKET,
            Key=f'audits/{incident_id}.json',
            Body=json.dumps(audit_data, indent=2),
            ContentType='application/json'
        )
    except Exception as e:
        print(f"Error saving audit to S3: {str(e)}")


def update_runbook_stats(runbook_id: str, success: bool) -> None:
    """
    Update success rate statistics for the runbook.
    
    Args:
        runbook_id: Runbook identifier
        success: Whether the remediation was successful
    """
    try:
        # Get current stats
        response = runbook_stats_table.get_item(
            Key={'runbook_id': runbook_id}
        )
        
        if 'Item' in response:
            stats = response['Item']
            total_uses = stats.get('total_uses', 0) + 1
            total_successes = stats.get('total_successes', 0) + (1 if success else 0)
        else:
            total_uses = 1
            total_successes = 1 if success else 0
        
        success_rate = total_successes / total_uses if total_uses > 0 else 0.0
        
        # Update stats
        runbook_stats_table.put_item(
            Item={
                'runbook_id': runbook_id,
                'total_uses': total_uses,
                'total_successes': total_successes,
                'success_rate': success_rate,
                'last_updated': int(time.time())
            }
        )
        
    except Exception as e:
        print(f"Error updating runbook stats: {str(e)}")