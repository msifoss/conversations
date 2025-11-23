#!/usr/bin/env python3
"""Trace ticket origin, channel, and creation process"""

import requests
import os
from dotenv import load_dotenv
from datetime import datetime

load_dotenv()

# ============= CONFIGURATION =============
TICKET_ID = "29482550622"  # The ticket ID to investigate
# =========================================

def trace_ticket_origin(ticket_id=TICKET_ID):
    token = os.getenv("HUBSPOT_API_KEY")
    if not token:
        print("ERROR: HUBSPOT_API_KEY not found")
        return
    
    headers = {"Authorization": f"Bearer {token}"}
    base = "https://api.hubapi.com"
    
    print(f"{'='*80}")
    print(f"TICKET ORIGIN ANALYSIS: {ticket_id}")
    print(f"{'='*80}\n")
    
    # 1. Get ticket details with all properties
    print("[1] Fetching ticket details...")
    r = requests.get(
        f"{base}/crm/v3/objects/tickets/{ticket_id}",
        headers=headers,
        params={"properties": "*"}  # Get all properties
    )
    
    if r.status_code != 200:
        print(f"Failed to get ticket: {r.status_code}")
        return
    
    ticket = r.json()
    props = ticket.get("properties", {})
    
    # Display key ticket info
    print("\n📋 TICKET INFORMATION:")
    print(f"  ID: {ticket_id}")
    print(f"  Created: {props.get('createdate', 'Unknown')}")
    print(f"  Status: {props.get('hs_ticket_status', 'Unknown')}")
    print(f"  Pipeline: {props.get('hs_pipeline', 'Unknown')}")
    print(f"  Stage: {props.get('hs_pipeline_stage', 'Unknown')}")
    
    # 2. Analyze origin channel
    print("\n📨 ORIGIN CHANNEL:")
    print(f"  Channel Type: {props.get('hs_originating_channel_type', 'Unknown')}")
    print(f"  Channel Account: {props.get('hs_originating_channel_account', 'Unknown')}")
    print(f"  Source: {props.get('source_type', props.get('hs_source', 'Unknown'))}")
    
    # Check for conversation origin
    conversation_id = props.get('hs_originating_conversation_id')
    if conversation_id:
        print(f"  Originating Conversation: {conversation_id}")
    
    # 3. Check for associated conversation thread
    print("\n💬 CHECKING FOR ASSOCIATED CONVERSATIONS...")
    
    # Get associations
    r = requests.get(
        f"{base}/crm/v4/objects/tickets/{ticket_id}/associations/conversations",
        headers=headers
    )
    
    if r.status_code == 200:
        conversations = r.json().get("results", [])
        if conversations:
            print(f"  Found {len(conversations)} associated conversation(s)")
            for conv in conversations[:3]:  # Show first 3
                conv_id = conv.get("toObjectId")
                print(f"  - Conversation ID: {conv_id}")
                
                # Get conversation details
                conv_r = requests.get(
                    f"{base}/conversations/v3/conversations/threads/{conv_id}",
                    headers=headers
                )
                if conv_r.status_code == 200:
                    conv_data = conv_r.json()
                    print(f"    Inbox ID: {conv_data.get('inboxId')}")
                    print(f"    Channel: {conv_data.get('originalChannelId')}")
                    print(f"    Created: {conv_data.get('createdAt', '')[:19]}")
        else:
            print("  No associated conversations found")
    
    # 4. Check creation source (workflow, automation, manual)
    print("\n⚙️ CREATION ANALYSIS:")
    
    # Check for workflow properties
    workflow_id = props.get('hs_created_by_workflow_id')
    if workflow_id:
        print(f"  Created by Workflow ID: {workflow_id}")
    
    # Check user/integration that created it
    created_by = props.get('hs_created_by_user_id', props.get('hubspot_owner_id'))
    if created_by:
        print(f"  Created by User/Integration: {created_by}")
    
    # Check for automation clues
    if props.get('hs_originating_email_engagement_id'):
        print(f"  Email Engagement ID: {props['hs_originating_email_engagement_id']}")
        print("  → Created from email interaction")
    
    if props.get('hs_originating_channel_instance_id'):
        print(f"  Channel Instance: {props['hs_originating_channel_instance_id']}")
    
    # 5. Get audit history to trace creation
    print("\n📜 AUDIT TRAIL:")
    r = requests.get(
        f"{base}/crm/v3/objects/tickets/{ticket_id}/audit-logs",
        headers=headers
    )
    
    if r.status_code == 200:
        logs = r.json().get("results", [])[:5]  # First 5 logs
        for log in logs:
            print(f"  {log.get('timestamp', '')[:19]}: {log.get('event', 'Unknown event')}")
    else:
        # Try property history as alternative
        print("  Checking property history...")
        r = requests.get(
            f"{base}/crm/v3/objects/tickets/{ticket_id}",
            headers=headers,
            params={"propertiesWithHistory": "hs_pipeline_stage,hs_ticket_status"}
        )
        if r.status_code == 200:
            history = r.json().get("propertiesWithHistory", {})
            if history:
                print("  Property changes detected")
    
    # 6. Summary
    print("\n" + "="*80)
    print("SUMMARY:")
    
    # Determine creation method
    if workflow_id:
        print(f"✓ Ticket created by Workflow {workflow_id}")
    elif conversation_id:
        print(f"✓ Ticket created from Conversation {conversation_id}")
    elif props.get('hs_originating_email_engagement_id'):
        print("✓ Ticket created from email engagement")
    else:
        print("✓ Ticket creation method: Manual or API")
    
    # Confirm channel
    channel_account = props.get('hs_originating_channel_account', 'Unknown')
    if "hello-388" in channel_account:
        print(f"✓ Confirmed: Originated from {channel_account}")
    
    print("\n📝 All Ticket Properties:")
    for key, value in sorted(props.items()):
        if value and "hs_" in key:  # Show HubSpot system properties
            print(f"  {key}: {str(value)[:100]}")

if __name__ == "__main__":
    trace_ticket_origin()