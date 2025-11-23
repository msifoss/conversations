import os
import json
import logging
import time
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from collections import defaultdict, Counter
import requests
from dotenv import load_dotenv

# Load environment variables
load_dotenv()
API_KEY = os.getenv("HUBSPOT_API_KEY")

if not API_KEY:
    print("❌ ERROR: HUBSPOT_API_KEY environment variable is required")
    exit(1)

BASE_URL = "https://api.hubapi.com"

print("🚀 Starting Simple Conversation Analyzer...")
print(f"✅ API Key loaded: {API_KEY[:10]}...")
print(f"🌐 Base URL: {BASE_URL}")

class SimpleConversationAnalyzer:
    """Simple analyzer for HubSpot conversations"""
    
    def __init__(self, api_key: str):
        print("🔧 Initializing analyzer...")
        self.api_key = api_key
        self.session = requests.Session()
        self.session.headers.update({
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        })
        print("✅ Session configured")
    
    def test_connection(self):
        """Test API connection"""
        print("\n🔌 Testing API connection...")
        try:
            url = f"{BASE_URL}/conversations/v3/conversations/inboxes"
            print(f"   Making request to: {url}")
            
            response = self.session.get(url, timeout=30)
            print(f"   Response status: {response.status_code}")
            
            if response.status_code == 200:
                data = response.json()
                results = data.get('results', [])
                print(f"✅ Success! Found {len(results)} inboxes")
                for inbox in results:
                    print(f"   📥 {inbox.get('name')} (ID: {inbox.get('id')})")
                return True, results
            elif response.status_code == 401:
                print("❌ 401 Unauthorized - Check your API key")
                return False, None
            elif response.status_code == 403:
                print("❌ 403 Forbidden - Check API scopes (need 'conversations.read')")
                return False, None
            else:
                print(f"❌ Unexpected status: {response.status_code}")
                print(f"   Response: {response.text[:300]}")
                return False, None
                
        except Exception as e:
            print(f"❌ Connection failed: {e}")
            return False, None
    
    def get_channels(self):
        """Get conversation channels"""
        print("\n📡 Getting conversation channels...")
        try:
            url = f"{BASE_URL}/conversations/v3/conversations/channels"
            response = self.session.get(url, timeout=30)
            
            if response.status_code == 200:
                data = response.json()
                channels = data.get('results', [])
                print(f"✅ Found {len(channels)} channels")
                
                for channel in channels:
                    channel_id = channel.get('id')
                    channel_type = channel.get('type')
                    print(f"   📡 Channel {channel_id}: {channel_type}")
                    
                    # Get channel accounts
                    self.get_channel_accounts(channel_id)
                
                return channels
            else:
                print(f"❌ Failed to get channels: {response.status_code}")
                return []
                
        except Exception as e:
            print(f"❌ Error getting channels: {e}")
            return []
    
    def get_channel_accounts(self, channel_id):
        """Get accounts for a specific channel"""
        try:
            url = f"{BASE_URL}/conversations/v3/conversations/channel-accounts"
            params = {"channelId": channel_id}
            response = self.session.get(url, params=params, timeout=30)
            
            if response.status_code == 200:
                data = response.json()
                accounts = data.get('results', [])
                
                for account in accounts:
                    email = account.get('emailAddress', '')
                    inbox_id = account.get('inboxId')
                    
                    if email:
                        print(f"      📧 {email} → Inbox {inbox_id}")
                        if 'hello-388@membersolutions.hs-inbox.com' in email:
                            print(f"      🎯 TARGET EMAIL FOUND!")
                    else:
                        print(f"      📱 Account {account.get('id')} → Inbox {inbox_id}")
                
                return accounts
            else:
                print(f"      ⚠️  Failed to get accounts for channel {channel_id}")
                return []
                
        except Exception as e:
            print(f"      ❌ Error getting accounts: {e}")
            return []
    
    def get_threads(self, limit=50):
        """Get conversation threads"""
        print(f"\n💬 Getting last {limit} conversation threads...")
        try:
            url = f"{BASE_URL}/conversations/v3/conversations/threads"
            params = {
                "limit": limit,
                "sort": "id"
            }
            
            print(f"   Making request to: {url}")
            print(f"   Parameters: {params}")
            
            response = self.session.get(url, params=params, timeout=30)
            print(f"   Response status: {response.status_code}")
            
            if response.status_code == 200:
                data = response.json()
                threads = data.get('results', [])
                print(f"✅ Found {len(threads)} threads")
                
                # Show thread breakdown
                if threads:
                    channel_types = Counter([t.get('channelType', 'Unknown') for t in threads])
                    print(f"   📊 Channel breakdown:")
                    for channel, count in channel_types.items():
                        print(f"      {channel}: {count}")
                    
                    # Show first few threads
                    print(f"   📋 Sample threads:")
                    for i, thread in enumerate(threads[:5]):
                        thread_id = thread.get('id')
                        channel = thread.get('channelType', 'Unknown')
                        created = thread.get('createdAt', 'Unknown')[:19]
                        print(f"      {i+1}. {thread_id} | {channel} | {created}")
                
                return threads
            else:
                print(f"❌ Failed to get threads: {response.status_code}")
                print(f"   Response: {response.text[:300]}")
                return []
                
        except Exception as e:
            print(f"❌ Error getting threads: {e}")
            return []
    
    def analyze_thread_sample(self, threads, sample_size=10):
        """Analyze a sample of threads"""
        print(f"\n🔍 Analyzing sample of {min(sample_size, len(threads))} threads...")
        
        sample_threads = threads[:sample_size]
        
        for i, thread in enumerate(sample_threads, 1):
            thread_id = thread.get('id')
            print(f"\n   Thread {i}: {thread_id}")
            print(f"      Channel: {thread.get('channelType')}")
            print(f"      Created: {thread.get('createdAt', 'Unknown')[:19]}")
            print(f"      Status: {thread.get('status')}")
            
            # Get first message
            self.get_thread_first_message(thread_id)
    
    def get_thread_first_message(self, thread_id):
        """Get the first message of a thread"""
        try:
            url = f"{BASE_URL}/conversations/v3/conversations/threads/{thread_id}/messages"
            response = self.session.get(url, timeout=30)
            
            if response.status_code == 200:
                data = response.json()
                messages = data.get('results', [])
                
                if messages:
                    # Sort by creation time
                    sorted_messages = sorted(messages, key=lambda m: m.get('createdAt', 0))
                    first_message = sorted_messages[0]
                    
                    direction = first_message.get('direction', 'Unknown')
                    sender = first_message.get('sender', 'Unknown')
                    subject = first_message.get('subject', 'No subject')
                    
                    print(f"         First message: {direction} from {sender}")
                    print(f"         Subject: {subject}")
                    
                    # Check for email recipients
                    recipients = first_message.get('recipients', {})
                    if recipients:
                        from_email = recipients.get('from', {}).get('email', '')
                        to_emails = [r.get('email', '') for r in recipients.get('to', [])]
                        
                        if from_email:
                            print(f"         From: {from_email}")
                        if to_emails:
                            print(f"         To: {', '.join(to_emails)}")
                            
                            # Check if our target email is involved
                            target_found = any('hello-388@membersolutions.hs-inbox.com' in email for email in to_emails)
                            forwarding_found = any('cancel@membersolutions.com' in email for email in to_emails)
                            
                            if target_found:
                                print(f"         🎯 SENT TO TARGET EMAIL!")
                            if forwarding_found:
                                print(f"         📧 FORWARDED FROM CANCEL EMAIL!")
                else:
                    print(f"         No messages found")
            else:
                print(f"         Failed to get messages: {response.status_code}")
                
        except Exception as e:
            print(f"         Error getting messages: {e}")

def main():
    print("\n" + "="*80)
    print("🎯 HUBSPOT CONVERSATION ANALYSIS")
    print("="*80)
    print("Goal: Find conversation sources for hello-388@membersolutions.hs-inbox.com")
    print("="*80)
    
    try:
        analyzer = SimpleConversationAnalyzer(API_KEY)
        
        # Step 1: Test connection
        success, inboxes = analyzer.test_connection()
        if not success:
            print("\n❌ Cannot continue - API connection failed")
            return
        
        # Step 2: Get channels and accounts
        channels = analyzer.get_channels()
        
        # Step 3: Get conversation threads
        threads = analyzer.get_threads(limit=100)
        
        if not threads:
            print("\n❌ No threads found - cannot analyze")
            return
        
        # Step 4: Analyze sample threads
        analyzer.analyze_thread_sample(threads, sample_size=20)
        
        print(f"\n🎉 ANALYSIS COMPLETE!")
        print(f"✅ Found {len(threads)} total threads")
        print(f"🔍 Analyzed sample for conversation patterns")
        
    except Exception as e:
        print(f"\n💥 ANALYSIS FAILED: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()