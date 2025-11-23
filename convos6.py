#!/usr/bin/env python3
"""Get latest 10 threads with detailed info including contact details and message contents"""

import requests
import os
from dotenv import load_dotenv
from datetime import datetime

load_dotenv()

def get_detailed_threads(inbox_id="5920933", limit=10):
    token = os.getenv("HUBSPOT_API_KEY")
    if not token:
        print("ERROR: HUBSPOT_API_KEY not found")
        return
    
    headers = {"Authorization": f"Bearer {token}"}
    base = "https://api.hubapi.com"
    
    print(f"[{datetime.now().strftime('%H:%M:%S')}] Fetching {limit} threads from inbox {inbox_id}\n")
    
    # Get threads
    r = requests.get(
        f"{base}/conversations/v3/conversations/threads",
        headers=headers,
        params={"limit": limit}
    )
    
    if r.status_code != 200:
        print(f"Failed: {r.status_code} - {r.text[:200]}")
        return
    
    threads = r.json().get("results", [])
    
    print(f"{'='*80}")
    print(f"LATEST {len(threads)} THREADS - DETAILED ANALYSIS")
    print(f"{'='*80}\n")
    
    thread_ids = []
    contact_cache = {}
    
    for i, t in enumerate(threads, 1):
        tid = t["id"]
        thread_ids.append(tid)
        
        # Get ALL messages for this thread
        msg_r = requests.get(
            f"{base}/conversations/v3/conversations/threads/{tid}/messages",
            headers=headers,
            params={"limit": 100}  # Get up to 100 messages
        )
        
        messages = []
        if msg_r.status_code == 200:
            messages = msg_r.json().get("results", [])
        
        # Display thread header
        print(f"{'='*80}")
        print(f"THREAD {i}: {tid}")
        print(f"{'='*80}")
        print(f"Status:      {t.get('status', 'Unknown')}")
        print(f"Created:     {t.get('createdAt', 'Unknown')[:19]}")
        print(f"Closed:      {t.get('closedAt', 'Not closed')[:19] if t.get('closedAt') else 'Still open'}")
        print(f"Latest msg:  {t.get('latestMessageTimestamp', 'Unknown')[:19]}")
        
        # Channel info
        channel = t.get('originalChannelId', 'Unknown')
        channel_type = "Email" if "EMAIL" in str(channel).upper() else "Chat" if "1000" in str(channel) else "Unknown"
        print(f"Channel:     {channel} ({channel_type})")
        
        # Assignment
        assignee = t.get('assignedTo', 'Unassigned')
        actor_type = "Bot" if str(assignee).startswith("B-") else "Agent" if str(assignee).startswith("A-") else "Unknown"
        print(f"Assigned to: {assignee} ({actor_type})")
        
        # Inbox
        inbox = t.get('inboxId', 'No inbox')
        print(f"Inbox ID:    {inbox}")
        
        # Contact details
        contact_id = t.get('associatedContactId')
        if contact_id:
            print(f"Contact ID:  {contact_id}")
            
            # Get contact details (use cache if available)
            if contact_id not in contact_cache:
                contact_r = requests.get(
                    f"{base}/crm/v3/objects/contacts/{contact_id}",
                    headers=headers,
                    params={"properties": "firstname,lastname,email"}
                )
                
                if contact_r.status_code == 200:
                    contact_data = contact_r.json()
                    props = contact_data.get('properties', {})
                    contact_cache[contact_id] = {
                        'name': f"{props.get('firstname', '')} {props.get('lastname', '')}".strip() or "No name",
                        'email': props.get('email', 'No email'),
                        'id': contact_id
                    }
                else:
                    contact_cache[contact_id] = {
                        'name': 'Failed to retrieve',
                        'email': 'Failed to retrieve',
                        'id': contact_id
                    }
            
            contact = contact_cache[contact_id]
            print(f"  Name:      {contact['name']}")
            print(f"  Email:     {contact['email']}")
            print(f"  Profile:   https://app.hubspot.com/contacts/9221154/contact/{contact_id}")
        else:
            print(f"Contact:     No associated contact")
        
        # Spam/Archive status
        print(f"Spam:        {t.get('spam', False)}")
        print(f"Archived:    {t.get('archived', False)}")
        
        # Messages
        print(f"\nMESSAGES ({len(messages)} total):")
        print("-" * 40)
        
        if messages:
            # Show last 5 messages (or all if less than 5)
            messages_to_show = messages[:5] if len(messages) > 5 else messages
            
            for j, msg in enumerate(messages_to_show, 1):
                msg_type = msg.get('type', 'Unknown')
                timestamp = msg.get('createdAt', 'Unknown')[:19]
                sender = msg.get('createdBy', 'Unknown')
                direction = msg.get('direction', '')
                
                # Determine sender type
                sender_type = ""
                if str(sender).startswith("A-"):
                    sender_type = "Agent"
                elif str(sender).startswith("B-"):
                    sender_type = "Bot"
                elif str(sender).startswith("V-"):
                    sender_type = "Visitor"
                elif str(sender).startswith("S-"):
                    sender_type = "System"
                
                print(f"\n  Message {j}:")
                print(f"    Time:     {timestamp}")
                print(f"    Type:     {msg_type}")
                print(f"    Sender:   {sender} ({sender_type})")
                
                if direction:
                    print(f"    Direction: {direction}")
                
                # Get message content
                content = msg.get('text') or msg.get('body') or msg.get('richText', '')
                
                # Special handling for different message types
                if msg_type == "THREAD_STATUS_CHANGE":
                    new_status = msg.get('newStatus', 'Unknown')
                    print(f"    Content:  Status changed to {new_status}")
                elif msg_type == "ASSIGNMENT":
                    assigned_to = msg.get('assignedTo', 'Unknown')
                    assigned_from = msg.get('assignedFrom', 'Unknown')
                    print(f"    Content:  Assigned from {assigned_from} to {assigned_to}")
                elif content:
                    # Clean up HTML if present
                    import re
                    clean_content = re.sub('<[^<]+?>', '', content)
                    # Limit to 200 chars for display
                    if len(clean_content) > 200:
                        clean_content = clean_content[:200] + "..."
                    print(f"    Content:  {clean_content}")
                else:
                    print(f"    Content:  [No text content]")
            
            if len(messages) > 5:
                print(f"\n  ... and {len(messages) - 5} more messages")
        else:
            print("  No messages found")
        
        print()
    
    print("="*80)
    print(f"\nTHREAD IDS: {', '.join(thread_ids)}")
    print(f"\nUse these IDs with the forensic analyzer for deep inspection")
    
    return thread_ids

if __name__ == "__main__":
    get_detailed_threads()