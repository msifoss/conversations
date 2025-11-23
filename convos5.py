#!/usr/bin/env python3
"""Get latest 10 threads with detailed info including contact details"""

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
    contact_cache = {}  # Cache contact lookups
    
    for i, t in enumerate(threads, 1):
        tid = t["id"]
        thread_ids.append(tid)
        
        # Get first message for this thread
        msg_r = requests.get(
            f"{base}/conversations/v3/conversations/threads/{tid}/messages",
            headers=headers,
            params={"limit": 1}
        )
        
        first_msg = {}
        if msg_r.status_code == 200:
            msgs = msg_r.json().get("results", [])
            if msgs:
                first_msg = msgs[0]
        
        # Display detailed info
        print(f"THREAD {i}: {tid}")
        print("-" * 40)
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
        print(f"Assigned to: {assignee}")
        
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
        
        # First message preview
        if first_msg:
            msg_type = first_msg.get('type', 'Unknown')
            msg_dir = first_msg.get('direction', '')
            msg_text = first_msg.get('text', '')[:100]
            sender = first_msg.get('createdBy', 'Unknown')
            print(f"First msg:   [{msg_type}] {msg_dir}")
            if msg_text:
                print(f"  Preview:   {msg_text}...")
            print(f"  Sender:    {sender}")
        
        # Spam/Archive status
        print(f"Spam:        {t.get('spam', False)}")
        print(f"Archived:    {t.get('archived', False)}")
        
        print()
    
    print("="*80)
    print(f"\nTHREAD IDS: {', '.join(thread_ids)}")
    print(f"\nUse these IDs with the forensic analyzer for deep inspection")
    
    return thread_ids

if __name__ == "__main__":
    get_detailed_threads()