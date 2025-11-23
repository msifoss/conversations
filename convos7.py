#!/usr/bin/env python3
"""Extract only visitor messages from latest threads with full content"""

import requests
import os
import re
from dotenv import load_dotenv
from datetime import datetime

load_dotenv()

def get_visitor_messages(limit=10):
    token = os.getenv("HUBSPOT_API_KEY")
    if not token:
        print("ERROR: HUBSPOT_API_KEY not found")
        return
    
    headers = {"Authorization": f"Bearer {token}"}
    base = "https://api.hubapi.com"
    
    print(f"[{datetime.now().strftime('%H:%M:%S')}] Fetching {limit} threads\n")
    
    # Get threads
    r = requests.get(
        f"{base}/conversations/v3/conversations/threads",
        headers=headers,
        params={"limit": limit}
    )
    
    if r.status_code != 200:
        print(f"Failed: {r.status_code}")
        return
    
    threads = r.json().get("results", [])
    
    print(f"{'='*80}")
    print(f"VISITOR MESSAGES FROM {len(threads)} THREADS")
    print(f"{'='*80}\n")
    
    for i, t in enumerate(threads, 1):
        tid = t["id"]
        
        # Get ALL messages
        msg_r = requests.get(
            f"{base}/conversations/v3/conversations/threads/{tid}/messages",
            headers=headers,
            params={"limit": 100}
        )
        
        if msg_r.status_code != 200:
            continue
            
        messages = msg_r.json().get("results", [])
        
        # Filter for visitor messages only
        visitor_messages = []
        for msg in messages:
            sender = str(msg.get('createdBy', ''))
            # Check if sender is visitor (V-) or if senders list contains visitor
            is_visitor = sender.startswith('V-')
            
            # Also check senders array
            if not is_visitor:
                senders = msg.get('senders', [])
                for s in senders:
                    if str(s.get('actorId', '')).startswith('V-'):
                        is_visitor = True
                        break
            
            if is_visitor and msg.get('type') == 'MESSAGE':
                visitor_messages.append(msg)
        
        if not visitor_messages:
            continue
            
        # Get contact info
        contact_id = t.get('associatedContactId')
        contact_info = "No contact info"
        if contact_id:
            c_r = requests.get(
                f"{base}/crm/v3/objects/contacts/{contact_id}",
                headers=headers,
                params={"properties": "firstname,lastname,email"}
            )
            if c_r.status_code == 200:
                props = c_r.json().get('properties', {})
                name = f"{props.get('firstname', '')} {props.get('lastname', '')}".strip()
                email = props.get('email', 'No email')
                contact_info = f"{name} ({email})"
        
        # Display thread with visitor messages
        print(f"{'='*80}")
        print(f"THREAD {i}: {tid}")
        print(f"Contact: {contact_info}")
        print(f"Status: {t.get('status')} | Created: {t.get('createdAt', '')[:19]}")
        print(f"Visitor sent {len(visitor_messages)} messages")
        print("-"*80)
        
        for j, msg in enumerate(visitor_messages, 1):
            timestamp = msg.get('createdAt', '')[:19]
            
            # Get full message text
            text = msg.get('text') or msg.get('body') or msg.get('richText', '')
            
            # Clean HTML
            text = re.sub('<[^<]+?>', '', text)
            text = text.replace('&nbsp;', ' ')
            text = text.replace('&#x27;', "'")
            text = text.replace('&amp;', '&')
            text = text.strip()
            
            print(f"\nMessage {j} [{timestamp}]:")
            print(f"{text}")
            
            # Check for attachments
            attachments = msg.get('attachments', [])
            if attachments:
                print(f"[Has {len(attachments)} attachment(s)]")
        
        print()
    
    print("="*80)

if __name__ == "__main__":
    get_visitor_messages()