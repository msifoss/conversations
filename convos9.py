#!/usr/bin/env python3
"""Extract visitor messages from last 10 days (Aug 28 - Sep 6, 2025) with channel detection"""

import requests
import os
import re
from dotenv import load_dotenv
from datetime import datetime, timedelta

load_dotenv()

def get_recent_visitor_messages():
    token = os.getenv("HUBSPOT_API_KEY")
    if not token:
        print("ERROR: HUBSPOT_API_KEY not found")
        return
    
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    base = "https://api.hubapi.com"
    
    # Date range: Aug 28 - Sep 6, 2025
    start_date = "2025-08-28T00:00:00Z"
    end_date = "2025-09-06T23:59:59Z"
    
    print(f"[{datetime.now().strftime('%H:%M:%S')}] Searching for threads from Aug 28 - Sep 6, 2025\n")
    
    # Search for threads in date range
    search_params = {
        "filterGroups": [{
            "filters": [
                {
                    "propertyName": "hs_createdate",
                    "operator": "GTE",
                    "value": "2025-08-28T00:00:00Z"
                },
                {
                    "propertyName": "hs_createdate", 
                    "operator": "LTE",
                    "value": "2025-09-06T23:59:59Z"
                }
            ]
        }],
        "sorts": [{
            "propertyName": "hs_lastmessage_received_at",
            "direction": "DESCENDING"
        }],
        "limit": 100  # Get up to 100 threads
    }
    
    r = requests.post(
        f"{base}/conversations/v3/conversations/threads/search",
        headers=headers,
        json=search_params
    )
    
    if r.status_code != 200:
        # Fallback to regular GET with date filtering
        print(f"Search failed ({r.status_code}), trying alternative method...")
        r = requests.get(
            f"{base}/conversations/v3/conversations/threads",
            headers={"Authorization": f"Bearer {token}"},
            params={"limit": 100}
        )
        
        if r.status_code != 200:
            print(f"Failed: {r.status_code}")
            return
            
        # Manual filter by date
        all_threads = r.json().get("results", [])
        threads = []
        for t in all_threads:
            created = t.get('createdAt', '')
            if created >= start_date and created <= end_date:
                threads.append(t)
    else:
        threads = r.json().get("results", [])
    
    print(f"{'='*80}")
    print(f"VISITOR MESSAGES FROM LAST 10 DAYS (Aug 28 - Sep 6, 2025)")
    print(f"Found {len(threads)} threads in date range")
    print(f"{'='*80}\n")
    
    thread_count = 0
    
    for t in threads:
        tid = t["id"]
        thread_date = t.get('createdAt', '')[:10]
        
        # Determine channel/source
        channel_id = t.get('originalChannelId', '')
        inbox_id = t.get('inboxId', '')
        
        # Channel detection
        channel_type = "Unknown"
        channel_details = []
        
        if str(channel_id) == "1000":
            channel_type = "LIVE CHAT (Website Widget)"
            channel_details.append("Initiated via chatbot on website")
        elif "EMAIL" in str(channel_id).upper():
            channel_type = "EMAIL"
            channel_details.append("Direct email to inbox")
        elif "FACEBOOK" in str(channel_id).upper() or "FB" in str(channel_id).upper():
            channel_type = "FACEBOOK MESSENGER"
        elif "WHATSAPP" in str(channel_id).upper():
            channel_type = "WHATSAPP"
        
        # Get messages
        msg_r = requests.get(
            f"{base}/conversations/v3/conversations/threads/{tid}/messages",
            headers={"Authorization": f"Bearer {token}"},
            params={"limit": 100}
        )
        
        if msg_r.status_code != 200:
            continue
            
        messages = msg_r.json().get("results", [])
        
        # Check for bot interaction
        has_bot_interaction = False
        has_welcome_message = False
        
        for msg in messages[:5]:
            if msg.get('type') == 'WELCOME_MESSAGE':
                has_welcome_message = True
            if str(msg.get('createdBy', '')).startswith('B-'):
                has_bot_interaction = True
        
        if has_welcome_message or has_bot_interaction:
            channel_details.append("Started with chatbot")
        
        # Filter visitor messages only
        visitor_messages = []
        for msg in messages:
            # Check if message is within date range
            msg_date = msg.get('createdAt', '')
            if msg_date < start_date or msg_date > end_date:
                continue
                
            sender = str(msg.get('createdBy', ''))
            is_visitor = sender.startswith('V-')
            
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
            
        thread_count += 1
        
        # Get contact info
        contact_id = t.get('associatedContactId')
        contact_info = "No contact info"
        if contact_id:
            c_r = requests.get(
                f"{base}/crm/v3/objects/contacts/{contact_id}",
                headers={"Authorization": f"Bearer {token}"},
                params={"properties": "firstname,lastname,email"}
            )
            if c_r.status_code == 200:
                props = c_r.json().get('properties', {})
                name = f"{props.get('firstname', '')} {props.get('lastname', '')}".strip()
                email = props.get('email', 'No email')
                contact_info = f"{name} ({email})"
        
        # Display thread
        print(f"{'='*80}")
        print(f"THREAD {thread_count}: {tid}")
        print(f"Date: {thread_date} | Contact: {contact_info}")
        print(f"Status: {t.get('status')}")
        print(f"\n📨 CHANNEL: {channel_type}")
        for detail in channel_details:
            print(f"   • {detail}")
        
        print(f"\n💬 Visitor messages ({len(visitor_messages)}):")
        print("-"*80)
        
        for j, msg in enumerate(visitor_messages, 1):
            timestamp = msg.get('createdAt', '')[:19]
            date_part = timestamp[:10]
            time_part = timestamp[11:19] if len(timestamp) > 11 else ""
            
            # Get message text
            text = msg.get('text') or msg.get('body') or msg.get('richText', '')
            
            # Clean HTML
            text = re.sub('<[^<]+?>', '', text)
            text = text.replace('&nbsp;', ' ')
            text = text.replace('&#x27;', "'")
            text = text.replace('&amp;', '&')
            text = text.strip()
            
            print(f"\n[{date_part} {time_part}]")
            print(f"{text}")
            
            # Check for quick replies
            attachments = msg.get('attachments', [])
            for att in attachments:
                if att.get('type') == 'QUICK_REPLIES':
                    print(f"[Selected quick reply]")
        
        print()
    
    print("="*80)
    print(f"\nSummary: {thread_count} threads with visitor messages in date range")
    print(f"Date range: Aug 28 - Sep 6, 2025")

if __name__ == "__main__":
    get_recent_visitor_messages()