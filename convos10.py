#!/usr/bin/env python3
"""Extract visitor messages with channel detection to identify how they were sent"""

import requests
import os
import re
from dotenv import load_dotenv
from datetime import datetime

load_dotenv()

# ============= CONFIGURATION =============
# Change these values to switch between different inboxes/channels
INBOX_ID = "5920933"           # From URL: /inboxes/5920933/
EMAIL_CHANNEL = "1597363214"   # From URL: /edit/email/1597363214
THREAD_LIMIT = 10              # Number of threads to fetch

# Date range settings (format: YYYY-MM-DD)
START_DATE = "2022-07-01"      # Start date for filtering threads
END_DATE = "2025-09-06"        # End date for filtering threads
# =========================================

def get_visitor_messages():
    token = os.getenv("HUBSPOT_API_KEY")
    if not token:
        print("ERROR: HUBSPOT_API_KEY not found")
        return
    
    headers = {"Authorization": f"Bearer {token}"}
    base = "https://api.hubapi.com"
    
    # Convert dates to API format
    start_datetime = f"{START_DATE}T00:00:00Z"
    end_datetime = f"{END_DATE}T23:59:59Z"
    
    print(f"[{datetime.now().strftime('%H:%M:%S')}] Fetching threads from inbox {INBOX_ID}")
    print(f"Date range: {START_DATE} to {END_DATE}\n")
    
    # Get threads from specific inbox
    r = requests.get(
        f"{base}/conversations/v3/conversations/threads",
        headers=headers,
        params={"limit": THREAD_LIMIT, "inboxId": INBOX_ID}
    )
    
    if r.status_code != 200:
        print(f"Failed: {r.status_code}")
        return
    
    all_threads = r.json().get("results", [])
    
    # Filter threads by date range
    threads = []
    for t in all_threads:
        created_at = t.get('createdAt', '')
        if created_at >= start_datetime and created_at <= end_datetime:
            threads.append(t)
    
    print(f"{'='*80}")
    print(f"VISITOR MESSAGES FROM INBOX {INBOX_ID}")
    print(f"Email Channel: {EMAIL_CHANNEL}")
    print(f"Date Range: {START_DATE} to {END_DATE}")
    print(f"Threads Found: {len(threads)} (of {len(all_threads)} total)")
    print(f"{'='*80}\n")
    
    for i, t in enumerate(threads, 1):
        tid = t["id"]
        
        # Determine channel/source
        channel_id = t.get('originalChannelId', '')
        channel_account = t.get('originalChannelAccountId', '')
        inbox_id = t.get('inboxId', '')
        
        # Channel detection logic
        channel_type = "Unknown"
        channel_details = []
        
        if str(channel_id) == "1000":
            channel_type = "LIVE CHAT (Website Widget)"
            channel_details.append("Initiated via chatbot on website")
        elif str(channel_id) == EMAIL_CHANNEL:
            channel_type = "EMAIL (Configured Channel)"
            channel_details.append(f"Via configured email channel {EMAIL_CHANNEL}")
        elif "EMAIL" in str(channel_id).upper():
            channel_type = "EMAIL"
            channel_details.append("Direct email to inbox")
        elif "FACEBOOK" in str(channel_id).upper() or "FB" in str(channel_id).upper():
            channel_type = "FACEBOOK MESSENGER"
            channel_details.append("Facebook Messenger integration")
        elif "WHATSAPP" in str(channel_id).upper():
            channel_type = "WHATSAPP"
            channel_details.append("WhatsApp Business integration")
        elif channel_id:
            # Try to identify by patterns
            if channel_account and "@" in str(channel_account):
                channel_type = "EMAIL"
                channel_details.append(f"Email channel: {channel_account}")
        
        # Get ALL messages
        msg_r = requests.get(
            f"{base}/conversations/v3/conversations/threads/{tid}/messages",
            headers=headers,
            params={"limit": 100}
        )
        
        if msg_r.status_code != 200:
            continue
            
        messages = msg_r.json().get("results", [])
        
        # Analyze first messages for bot interaction
        has_bot_interaction = False
        has_welcome_message = False
        first_assignment = None
        
        for msg in messages[:5]:  # Check first 5 messages
            if msg.get('type') == 'WELCOME_MESSAGE':
                has_welcome_message = True
            if str(msg.get('createdBy', '')).startswith('B-'):
                has_bot_interaction = True
            if msg.get('type') == 'ASSIGNMENT':
                if not first_assignment:
                    first_assignment = msg.get('assignedTo', '')
        
        # Determine interaction type
        if has_welcome_message or has_bot_interaction:
            channel_details.append("Started with chatbot")
        if first_assignment and str(first_assignment).startswith('B-'):
            channel_details.append("Initially handled by bot")
        
        # Filter for visitor messages only
        visitor_messages = []
        for msg in messages:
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
        
        # Display thread with channel info
        print(f"{'='*80}")
        print(f"THREAD {i}: {tid}")
        print(f"Contact: {contact_info}")
        print(f"Status: {t.get('status')} | Created: {t.get('createdAt', '')[:19]}")
        print(f"\n📨 CHANNEL: {channel_type}")
        for detail in channel_details:
            print(f"   • {detail}")
        print(f"   • Channel ID: {channel_id}")
        print(f"   • Inbox ID: {inbox_id}")
        
        print(f"\n💬 Visitor sent {len(visitor_messages)} messages:")
        print("-"*80)
        
        for j, msg in enumerate(visitor_messages, 1):
            timestamp = msg.get('createdAt', '')[:19]
            
            # Check message-specific channel info
            msg_channel = msg.get('channelId', '')
            msg_client = msg.get('client', {}).get('clientType', '')
            
            # Get full message text
            text = msg.get('text') or msg.get('body') or msg.get('richText', '')
            
            # Clean HTML
            text = re.sub('<[^<]+?>', '', text)
            text = text.replace('&nbsp;', ' ')
            text = text.replace('&#x27;', "'")
            text = text.replace('&amp;', '&')
            text = text.strip()
            
            print(f"\nMessage {j} [{timestamp}]:")
            
            # Show per-message channel if different
            if msg_channel and msg_channel != channel_id:
                print(f"[Sent via: Channel {msg_channel}]")
            if msg_client:
                print(f"[Client type: {msg_client}]")
                
            print(f"{text}")
            
            # Check for attachments or special message features
            attachments = msg.get('attachments', [])
            if attachments:
                for att in attachments:
                    att_type = att.get('type', 'Unknown')
                    if att_type == 'QUICK_REPLIES':
                        print(f"[Selected quick reply option]")
                    else:
                        print(f"[Attachment: {att_type}]")
        
        print()
    
    print("="*80)

if __name__ == "__main__":
    get_visitor_messages()