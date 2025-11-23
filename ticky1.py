#!/usr/bin/env python3
"""Deep analysis to determine exact ticket creation method"""

import requests
import os
from dotenv import load_dotenv
from datetime import datetime

load_dotenv()

# ============= CONFIGURATION =============
TICKET_ID = "29482550622"
# =========================================

def analyze_ticket_creation(ticket_id=TICKET_ID):
    token = os.getenv("HUBSPOT_API_KEY")
    if not token:
        print("ERROR: HUBSPOT_API_KEY not found")
        return
    
    headers = {"Authorization": f"Bearer {token}"}
    base = "https://api.hubapi.com"
    
    print(f"{'='*80}")
    print(f"TICKET CREATION DETECTIVE: {ticket_id}")
    print(f"{'='*80}\n")
    
    # 1. Get ALL ticket properties (not just default)
    print("[STEP 1] Fetching ALL ticket properties...")
    
    # First get list of all available properties
    prop_r = requests.get(f"{base}/crm/v3/properties/tickets", headers=headers)
    all_props = []
    if prop_r.status_code == 200:
        props_list = prop_r.json().get("results", [])
        all_props = [p["name"] for p in props_list]
        print(f"  Found {len(all_props)} possible properties")
    
    # Get ticket with ALL properties
    props_param = ",".join(all_props[:100]) if all_props else "*"
    r = requests.get(
        f"{base}/crm/v3/objects/tickets/{ticket_id}",
        headers=headers,
        params={"properties": props_param}
    )
    
    if r.status_code != 200:
        print(f"Failed: {r.status_code}")
        return
    
    ticket = r.json()
    props = ticket.get("properties", {})
    
    # 2. Analyze creation indicators
    print("\n[STEP 2] CREATION METHOD ANALYSIS:")
    
    creation_clues = {
        "workflow": False,
        "api": False,
        "conversation": False,
        "email": False,
        "form": False,
        "manual": False,
        "integration": False
    }
    
    # Check workflow indicators
    workflow_props = [
        "hs_created_by_workflow_id",
        "hs_enrollment_workflow_id",
        "hs_workflow_status"
    ]
    for prop in workflow_props:
        if props.get(prop):
            print(f"  ✓ WORKFLOW INDICATOR: {prop} = {props[prop]}")
            creation_clues["workflow"] = True
    
    # Check API/Integration indicators
    api_props = [
        "hs_integration_source",
        "hs_app_id",
        "hs_created_by_integration"
    ]
    for prop in api_props:
        if props.get(prop):
            print(f"  ✓ API/INTEGRATION: {prop} = {props[prop]}")
            creation_clues["api"] = True
    
    # Check conversation origin
    conv_props = [
        "hs_originating_conversation_id",
        "hs_conversation_id",
        "hs_originating_channel_instance_id"
    ]
    for prop in conv_props:
        if props.get(prop):
            print(f"  ✓ CONVERSATION ORIGIN: {prop} = {props[prop]}")
            creation_clues["conversation"] = True
    
    # Check email origin
    email_props = [
        "hs_originating_email_engagement_id",
        "hs_email_direction",
        "hs_email_sender_email"
    ]
    for prop in email_props:
        if props.get(prop):
            print(f"  ✓ EMAIL ORIGIN: {prop} = {props[prop]}")
            creation_clues["email"] = True
    
    # Check form submission
    form_props = [
        "hs_form_submission_id",
        "hs_form_guid"
    ]
    for prop in form_props:
        if props.get(prop):
            print(f"  ✓ FORM SUBMISSION: {prop} = {props[prop]}")
            creation_clues["form"] = True
    
    # Check user creation
    user_props = [
        "hs_created_by_user_id",
        "hubspot_owner_id",
        "hs_createdate_source_user_id"
    ]
    for prop in user_props:
        if props.get(prop):
            print(f"  ✓ USER CREATION: {prop} = {props[prop]}")
            if not any([creation_clues["workflow"], creation_clues["api"], creation_clues["conversation"]]):
                creation_clues["manual"] = True
    
    # 3. Check associated conversations for more clues
    print("\n[STEP 3] CONVERSATION ANALYSIS:")
    
    conv_r = requests.get(
        f"{base}/crm/v4/objects/tickets/{ticket_id}/associations/conversations",
        headers=headers
    )
    
    if conv_r.status_code == 200:
        conversations = conv_r.json().get("results", [])
        for conv in conversations:
            conv_id = conv.get("toObjectId")
            print(f"\n  Analyzing conversation {conv_id}...")
            
            # Get conversation details
            thread_r = requests.get(
                f"{base}/conversations/v3/conversations/threads/{conv_id}",
                headers=headers
            )
            
            if thread_r.status_code == 200:
                thread = thread_r.json()
                print(f"    Created: {thread.get('createdAt', '')[:19]}")
                print(f"    Channel: {thread.get('originalChannelId')}")
                
                # Check if conversation was created at same time as ticket
                conv_time = thread.get('createdAt', '')
                ticket_time = props.get('createdate', '')
                if conv_time and ticket_time:
                    # Compare timestamps (within 1 minute)
                    if abs((datetime.fromisoformat(conv_time.replace('Z', '+00:00')) - 
                           datetime.fromisoformat(ticket_time.replace('Z', '+00:00'))).total_seconds()) < 60:
                        print(f"    → Created simultaneously with ticket (likely same process)")
                        creation_clues["conversation"] = True
    
    # 4. Check timeline events
    print("\n[STEP 4] TIMELINE EVENTS:")
    
    timeline_r = requests.get(
        f"{base}/crm/v3/timeline/events",
        headers=headers,
        params={
            "objectType": "ticket",
            "objectId": ticket_id,
            "limit": 10
        }
    )
    
    if timeline_r.status_code == 200:
        events = timeline_r.json().get("results", [])
        for event in events:
            event_type = event.get("eventType", "")
            if "WORKFLOW" in event_type.upper():
                print(f"  ✓ Workflow event found: {event_type}")
                creation_clues["workflow"] = True
            elif "API" in event_type.upper():
                print(f"  ✓ API event found: {event_type}")
                creation_clues["api"] = True
    
    # 5. Final determination
    print("\n" + "="*80)
    print("CREATION METHOD DETERMINATION:")
    print("="*80)
    
    if creation_clues["workflow"]:
        print("\n🔧 PRIMARY METHOD: WORKFLOW")
        print("  The ticket was created by an automated workflow")
        if props.get("hs_created_by_workflow_id"):
            print(f"  Workflow ID: {props['hs_created_by_workflow_id']}")
    elif creation_clues["conversation"] and creation_clues["email"]:
        print("\n📧 PRIMARY METHOD: EMAIL-TO-TICKET AUTOMATION")
        print("  An email was received and automatically converted to a ticket")
        print("  This typically happens through inbox automation rules")
    elif creation_clues["api"]:
        print("\n🔌 PRIMARY METHOD: API/INTEGRATION")
        print("  Created programmatically via API or third-party integration")
    elif creation_clues["form"]:
        print("\n📝 PRIMARY METHOD: FORM SUBMISSION")
        print("  Created from a form submission")
    elif creation_clues["manual"]:
        print("\n👤 PRIMARY METHOD: MANUAL CREATION")
        print("  Created manually by a user in HubSpot")
    else:
        print("\n❓ PRIMARY METHOD: UNDETERMINED")
        print("  Likely created by an inbox automation or conversation rule")
    
    # Show all non-empty properties for investigation
    print("\n📋 NON-EMPTY TICKET PROPERTIES:")
    for key, value in sorted(props.items()):
        if value and value != "0" and value != "false":
            print(f"  {key}: {str(value)[:100]}")
    
    # Special check for inbox automations
    print("\n🔍 INBOX AUTOMATION CHECK:")
    if conversations and not creation_clues["workflow"]:
        print("  ✓ Has associated conversations but no workflow ID")
        print("  ✓ Created at same time as conversation")
        print("  → LIKELY CREATED BY INBOX AUTOMATION RULE")
        print("  → Check: Conversations > Inbox > hello-388 > Automation")

if __name__ == "__main__":
    analyze_ticket_creation()