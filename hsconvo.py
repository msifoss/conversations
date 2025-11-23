import os
import json
import logging
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
import requests
from dotenv import load_dotenv

# Load environment variables
load_dotenv()
API_KEY = os.getenv("HUBSPOT_API_KEY")

if not API_KEY:
    raise ValueError("HUBSPOT_API_KEY environment variable is required")

BASE_URL = "https://api.hubapi.com"
HEADERS = {
    "Authorization": f"Bearer {API_KEY}",
    "Content-Type": "application/json"
}

# Logging setup
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler("conversation_flow_detective.log", encoding="utf-8"),
        logging.StreamHandler()
    ]
)

class ConversationFlowDetective:
    """Detective class to understand email -> conversation -> ticket/contact flow"""
    
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.session = requests.Session()
        self.session.headers.update({
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        })
        self.investigation_data = {}
    
    def _make_request(self, url: str, params: Dict = None, method: str = "GET", data: Dict = None) -> Dict:
        """Make API request with error handling"""
        try:
            if method.upper() == "POST":
                response = self.session.post(url, json=data, params=params, timeout=30)
            else:
                response = self.session.get(url, params=params, timeout=30)
            
            if response.status_code == 429:
                retry_after = int(response.headers.get('Retry-After', 60))
                logging.warning(f"Rate limited. Waiting {retry_after} seconds...")
                time.sleep(retry_after)
                return self._make_request(url, params, method, data)
            
            response.raise_for_status()
            return response.json()
            
        except requests.exceptions.RequestException as e:
            logging.error(f"Request failed: {e}")
            if hasattr(e, 'response') and e.response is not None:
                try:
                    error_data = e.response.json()
                    logging.error(f"Error details: {error_data}")
                except:
                    logging.error(f"Response content: {e.response.text}")
            raise
    
    def find_katie_contact_proper(self) -> Optional[Dict]:
        """Find Katie's contact using her real email"""
        print("🔍 Searching for Katie Cannon's contact by real email...")
        
        # Search by Katie's actual email
        search_data = {
            "filterGroups": [{
                "filters": [{
                    "propertyName": "email",
                    "operator": "EQ",
                    "value": "kcannon0904@gmail.com"
                }]
            }],
            "properties": ["firstname", "lastname", "email", "createdate", "hs_object_source", 
                          "hs_object_source_detail_1", "hs_object_source_detail_2", "hs_object_source_detail_3"]
        }
        
        url = f"{BASE_URL}/crm/v3/objects/contacts/search"
        
        try:
            response = self._make_request(url, method="POST", data=search_data)
            contacts = response.get("results", [])
            
            if contacts:
                katie = contacts[0]
                print(f"✅ Found Katie's contact by real email: ID {katie['id']}")
                self.investigation_data['katie_contact'] = katie
                return katie
            else:
                print("❌ No contact found with kcannon0904@gmail.com")
                
        except Exception as e:
            logging.error(f"Katie contact search failed: {e}")
        
        return None
    
    def find_forwarding_email_contact(self) -> Optional[Dict]:
        """Find the contact created with the forwarding email address"""
        print("🔍 Searching for contact created with forwarding email...")
        
        search_data = {
            "filterGroups": [{
                "filters": [{
                    "propertyName": "email",
                    "operator": "EQ",
                    "value": "cancel@membersolutions.com"
                }]
            }],
            "properties": ["firstname", "lastname", "email", "createdate", "hs_object_source", 
                          "hs_object_source_detail_1", "hs_object_source_detail_2", "hs_object_source_detail_3",
                          "hs_object_source_user_id"]
        }
        
        url = f"{BASE_URL}/crm/v3/objects/contacts/search"
        
        try:
            response = self._make_request(url, method="POST", data=search_data)
            contacts = response.get("results", [])
            
            if contacts:
                contact = contacts[0]
                print(f"✅ Found forwarding email contact: ID {contact['id']}")
                print(f"   Email: {contact['properties'].get('email')}")
                print(f"   Created: {contact['properties'].get('createdate')}")
                print(f"   Source: {contact['properties'].get('hs_object_source')}")
                print(f"   Source Detail 1: {contact['properties'].get('hs_object_source_detail_1')}")
                self.investigation_data['forwarding_contact'] = contact
                return contact
                
        except Exception as e:
            logging.error(f"Forwarding contact search failed: {e}")
        
        return None
    
    def find_conversation_tickets(self, contact_id: str) -> List[Dict]:
        """Find tickets associated with the contact"""
        print(f"🎫 Searching for tickets associated with contact {contact_id}...")
        
        # Get associations between contact and tickets
        url = f"{BASE_URL}/crm/v4/objects/contacts/{contact_id}/associations/tickets"
        
        tickets = []
        
        try:
            response = self._make_request(url)
            associations = response.get("results", [])
            
            print(f"Found {len(associations)} ticket associations")
            
            # Get full ticket details for each association
            for assoc in associations:
                ticket_id = assoc.get("toObjectId")
                if ticket_id:
                    ticket_url = f"{BASE_URL}/crm/v3/objects/tickets/{ticket_id}"
                    ticket_params = {
                        "properties": ["subject", "content", "createdate", "hs_object_source", 
                                     "hs_object_source_detail_1", "hs_object_source_detail_2",
                                     "hs_pipeline_stage", "hs_ticket_priority", "source_type"]
                    }
                    
                    try:
                        ticket_response = self._make_request(ticket_url, params=ticket_params)
                        ticket = ticket_response
                        
                        print(f"✅ Found ticket: {ticket_id}")
                        print(f"   Subject: {ticket['properties'].get('subject')}")
                        print(f"   Source: {ticket['properties'].get('hs_object_source')}")
                        print(f"   Created: {ticket['properties'].get('createdate')}")
                        
                        tickets.append(ticket)
                        
                    except Exception as e:
                        logging.error(f"Failed to get ticket {ticket_id}: {e}")
            
            self.investigation_data['tickets'] = tickets
            return tickets
            
        except Exception as e:
            logging.error(f"Ticket association search failed: {e}")
            return []
    
    def find_inbox_and_channels(self) -> Dict:
        """Find the specific inbox and email channel setup"""
        print("📧 Investigating inbox and email channel setup...")
        
        inbox_data = {}
        
        # Get all inboxes
        try:
            url = f"{BASE_URL}/conversations/v3/conversations/inboxes"
            response = self._make_request(url)
            inboxes = response.get("results", [])
            
            print(f"Found {len(inboxes)} inboxes:")
            for inbox in inboxes:
                print(f"   - Inbox ID: {inbox.get('id')}, Name: {inbox.get('name')}")
            
            inbox_data['inboxes'] = inboxes
            
        except Exception as e:
            logging.error(f"Failed to get inboxes: {e}")
        
        # Get all channels
        try:
            url = f"{BASE_URL}/conversations/v3/conversations/channels"
            response = self._make_request(url)
            channels = response.get("results", [])
            
            email_channels = [ch for ch in channels if ch.get('type') == 'EMAIL']
            print(f"Found {len(email_channels)} email channels:")
            
            for channel in email_channels:
                print(f"   - Channel ID: {channel.get('id')}, Type: {channel.get('type')}")
                
                # Get channel accounts for this channel
                accounts_url = f"{BASE_URL}/conversations/v3/conversations/channel-accounts"
                accounts_params = {"channelId": channel.get('id')}
                
                try:
                    accounts_response = self._make_request(accounts_url, params=accounts_params)
                    accounts = accounts_response.get("results", [])
                    
                    for account in accounts:
                        email_addr = account.get('emailAddress', '')
                        print(f"     └─ Email: {email_addr}")
                        if 'hello-388@membersolutions.hs-inbox.com' in email_addr:
                            print(f"     🎯 FOUND TARGET EMAIL ACCOUNT: {email_addr}")
                            inbox_data['target_email_account'] = account
                            inbox_data['target_channel'] = channel
                
                except Exception as e:
                    logging.warning(f"Failed to get accounts for channel {channel.get('id')}: {e}")
            
            inbox_data['channels'] = channels
            inbox_data['email_channels'] = email_channels
            
        except Exception as e:
            logging.error(f"Failed to get channels: {e}")
        
        self.investigation_data['inbox_setup'] = inbox_data
        return inbox_data
    
    def find_conversation_threads_by_contact(self, contact_id: str) -> List[Dict]:
        """Find conversation threads associated with the contact"""
        print(f"💬 Searching for conversation threads for contact {contact_id}...")
        
        url = f"{BASE_URL}/conversations/v3/conversations/threads"
        params = {
            "associatedContactId": contact_id,
            "limit": 100
        }
        
        try:
            response = self._make_request(url, params=params)
            threads = response.get("results", [])
            
            print(f"✅ Found {len(threads)} conversation threads")
            
            for i, thread in enumerate(threads):
                print(f"   Thread {i+1}: ID {thread.get('id')}")
                print(f"     Channel: {thread.get('channelType')}")
                print(f"     Status: {thread.get('status')}")
                print(f"     Created: {thread.get('createdAt')}")
            
            self.investigation_data['conversation_threads'] = threads
            return threads
            
        except Exception as e:
            logging.error(f"Conversation thread search failed: {e}")
            return []
    
    def find_threads_by_time_window(self) -> List[Dict]:
        """Find conversation threads around the Katie timeline"""
        print("⏰ Searching for conversation threads around Katie's timeline...")
        
        # Katie was created on 2025-09-06T17:16:50.244Z
        # Let's search for threads around that time
        target_time = datetime(2025, 9, 6, 17, 16, 50)  # UTC time
        start_time = target_time - timedelta(minutes=30)  # 30 minutes before
        end_time = target_time + timedelta(minutes=30)    # 30 minutes after
        
        start_timestamp = int(start_time.timestamp() * 1000)
        
        url = f"{BASE_URL}/conversations/v3/conversations/threads"
        
        # Try different search approaches
        search_approaches = [
            {
                "name": "Latest message timestamp search",
                "params": {
                    "sort": "latestMessageTimestamp",
                    "latestMessageTimestampAfter": str(start_timestamp),
                    "limit": 50
                }
            },
            {
                "name": "Recent threads by ID",
                "params": {
                    "sort": "id",
                    "limit": 50
                }
            }
        ]
        
        all_threads = []
        
        for approach in search_approaches:
            print(f"  Trying: {approach['name']}")
            try:
                response = self._make_request(url, params=approach['params'])
                threads = response.get("results", [])
                
                print(f"    Found {len(threads)} threads")
                
                # Filter for threads around our time window
                time_filtered = []
                for thread in threads:
                    thread_time_str = thread.get('createdAt')
                    if thread_time_str:
                        try:
                            thread_time = datetime.fromisoformat(thread_time_str.replace('Z', '+00:00'))
                            if start_time <= thread_time <= end_time:
                                time_filtered.append(thread)
                                print(f"    ✅ Time match: Thread {thread.get('id')} at {thread_time}")
                        except:
                            pass
                
                all_threads.extend(time_filtered)
                
            except Exception as e:
                logging.warning(f"Search approach '{approach['name']}' failed: {e}")
        
        # Remove duplicates
        unique_threads = []
        seen_ids = set()
        for thread in all_threads:
            thread_id = thread.get('id')
            if thread_id not in seen_ids:
                unique_threads.append(thread)
                seen_ids.add(thread_id)
        
        print(f"✅ Found {len(unique_threads)} unique threads in time window")
        self.investigation_data['time_window_threads'] = unique_threads
        
        return unique_threads
    
    def analyze_thread_messages_detailed(self, thread_id: str) -> Dict:
        """Deep analysis of thread messages"""
        print(f"🔍 Deep analysis of thread {thread_id}...")
        
        url = f"{BASE_URL}/conversations/v3/conversations/threads/{thread_id}/messages"
        
        try:
            response = self._make_request(url)
            messages = response.get("results", [])
            
            analysis = {
                "thread_id": thread_id,
                "total_messages": len(messages),
                "messages": [],
                "katie_indicators": [],
                "flow_analysis": {}
            }
            
            for i, message in enumerate(messages):
                msg_data = {
                    "message_number": i + 1,
                    "id": message.get("id"),
                    "direction": message.get("direction"),
                    "type": message.get("type"),
                    "created_at": message.get("createdAt"),
                    "sender": message.get("sender"),
                    "recipients": message.get("recipients", {}),
                    "subject": message.get("subject"),
                    "text": message.get("text", ""),
                    "html": message.get("html", ""),
                    "plainText": message.get("plainText", "")
                }
                
                # Look for Katie indicators
                text_content = (msg_data["text"] + " " + msg_data.get("plainText", "")).lower()
                
                if any(indicator in text_content for indicator in [
                    "katie", "katharine", "cannon", "4513317", "kcannon0904@gmail.com", 
                    "cancel", "membership", "csw"
                ]):
                    print(f"    🎯 Katie indicator found in message {i+1}")
                    analysis["katie_indicators"].append(msg_data)
                
                # Check for email flow patterns
                recipients = message.get("recipients", {})
                if recipients:
                    from_addr = recipients.get("from", {}).get("email", "")
                    to_addrs = [r.get("email", "") for r in recipients.get("to", [])]
                    
                    if "kcannon0904@gmail.com" in from_addr:
                        analysis["flow_analysis"]["original_sender"] = "kcannon0904@gmail.com"
                    
                    if any("cancel@membersolutions.com" in addr for addr in to_addrs):
                        analysis["flow_analysis"]["sent_to_forwarding"] = True
                    
                    if any("hello-388@membersolutions.hs-inbox.com" in addr for addr in to_addrs):
                        analysis["flow_analysis"]["received_by_hubspot"] = True
                
                analysis["messages"].append(msg_data)
            
            return analysis
            
        except Exception as e:
            logging.error(f"Message analysis failed for thread {thread_id}: {e}")
            return {"error": str(e)}
    
    def run_full_investigation(self) -> Dict:
        """Run the complete email flow investigation"""
        print("🕵️ Starting Email Flow Investigation...")
        print("=" * 70)
        print("Goal: Understand how emails to cancel@membersolutions.com")
        print("      create conversations, tickets, and contacts in HubSpot")
        print("=" * 70)
        
        # Step 1: Find Katie's actual contact (if it exists)
        katie_real_contact = self.find_katie_contact_proper()
        
        # Step 2: Find the contact created with forwarding email
        forwarding_contact = self.find_forwarding_email_contact()
        
        # Step 3: If we found the forwarding contact, get its tickets
        if forwarding_contact:
            contact_id = forwarding_contact['id']
            tickets = self.find_conversation_tickets(contact_id)
            
            # Step 4: Find conversation threads for this contact
            threads = self.find_conversation_threads_by_contact(contact_id)
            
            # Step 5: Analyze each thread in detail
            for thread in threads:
                thread_id = thread.get('id')
                if thread_id:
                    analysis = self.analyze_thread_messages_detailed(thread_id)
                    thread['detailed_analysis'] = analysis
                    
                    if analysis.get('katie_indicators'):
                        print(f"🎯 FOUND KATIE'S CONVERSATION: Thread {thread_id}")
                        self.investigation_data['katie_conversation'] = {
                            'thread': thread,
                            'analysis': analysis
                        }
        
        # Step 6: Investigate inbox setup
        inbox_setup = self.find_inbox_and_channels()
        
        # Step 7: Find threads by time window as backup
        time_threads = self.find_threads_by_time_window()
        
        # Analyze promising time-based threads
        for thread in time_threads:
            thread_id = thread.get('id')
            if thread_id:
                analysis = self.analyze_thread_messages_detailed(thread_id)
                if analysis.get('katie_indicators'):
                    print(f"🎯 TIME-BASED MATCH: Thread {thread_id}")
                    if 'katie_conversation' not in self.investigation_data:
                        self.investigation_data['katie_conversation'] = {
                            'thread': thread,
                            'analysis': analysis
                        }
        
        # Step 8: Save results
        self.save_investigation_results()
        
        return self.investigation_data
    
    def save_investigation_results(self):
        """Save all investigation results"""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        
        # Save detailed JSON
        json_filename = f"email_flow_investigation_{timestamp}.json"
        try:
            with open(json_filename, "w", encoding="utf-8") as f:
                json.dump(self.investigation_data, f, indent=2, ensure_ascii=False, default=str)
            print(f"💾 Detailed results saved to {json_filename}")
        except Exception as e:
            logging.error(f"Failed to save JSON: {e}")
        
        # Save readable summary
        summary_filename = f"email_flow_summary_{timestamp}.txt"
        try:
            with open(summary_filename, "w", encoding="utf-8") as f:
                f.write("Email Flow Investigation Summary\n")
                f.write("=" * 50 + "\n\n")
                
                f.write("OBJECTIVE:\n")
                f.write("Understand how emails sent to cancel@membersolutions.com\n")
                f.write("flow through to create conversations, tickets, and contacts.\n\n")
                
                if 'katie_contact' in self.investigation_data:
                    f.write("KATIE'S REAL CONTACT:\n")
                    contact = self.investigation_data['katie_contact']
                    f.write(f"ID: {contact['id']}\n")
                    f.write(f"Email: {contact['properties'].get('email')}\n\n")
                
                if 'forwarding_contact' in self.investigation_data:
                    f.write("FORWARDING EMAIL CONTACT:\n")
                    contact = self.investigation_data['forwarding_contact']
                    f.write(f"ID: {contact['id']}\n")
                    f.write(f"Email: {contact['properties'].get('email')}\n")
                    f.write(f"Source: {contact['properties'].get('hs_object_source')}\n\n")
                
                if 'tickets' in self.investigation_data:
                    f.write(f"TICKETS FOUND: {len(self.investigation_data['tickets'])}\n")
                    for ticket in self.investigation_data['tickets']:
                        f.write(f"  - {ticket['id']}: {ticket['properties'].get('subject')}\n")
                    f.write("\n")
                
                if 'katie_conversation' in self.investigation_data:
                    f.write("🎯 KATIE'S CONVERSATION FOUND!\n")
                    conv = self.investigation_data['katie_conversation']
                    f.write(f"Thread ID: {conv['thread']['id']}\n")
                    f.write(f"Channel: {conv['thread'].get('channelType')}\n")
                    f.write(f"Messages with Katie indicators: {len(conv['analysis'].get('katie_indicators', []))}\n")
                    f.write("\n")
                
                if 'inbox_setup' in self.investigation_data:
                    inbox_data = self.investigation_data['inbox_setup']
                    f.write("INBOX SETUP:\n")
                    f.write(f"Total inboxes: {len(inbox_data.get('inboxes', []))}\n")
                    f.write(f"Email channels: {len(inbox_data.get('email_channels', []))}\n")
                    if 'target_email_account' in inbox_data:
                        f.write(f"Target email found: {inbox_data['target_email_account'].get('emailAddress')}\n")
                    f.write("\n")
            
            print(f"📋 Summary saved to {summary_filename}")
            
        except Exception as e:
            logging.error(f"Failed to save summary: {e}")

def main():
    """Run the email flow investigation"""
    try:
        detective = ConversationFlowDetective(API_KEY)
        results = detective.run_full_investigation()
        
        print("\n" + "=" * 70)
        print("🎯 INVESTIGATION COMPLETE!")
        print("=" * 70)
        
        # Summary of findings
        if 'katie_conversation' in results:
            conv = results['katie_conversation']
            thread_id = conv['thread']['id']
            print(f"🔥 FOUND KATIE'S CONVERSATION: Thread {thread_id}")
            print(f"   Channel: {conv['thread'].get('channelType')}")
            print(f"   Messages: {conv['analysis']['total_messages']}")
            print(f"   Katie indicators: {len(conv['analysis'].get('katie_indicators', []))}")
        
        if 'forwarding_contact' in results:
            contact = results['forwarding_contact']
            print(f"📧 Forwarding contact: {contact['id']} ({contact['properties'].get('email')})")
        
        if 'tickets' in results:
            print(f"🎫 Tickets found: {len(results['tickets'])}")
        
        print("\n💡 Files created:")
        print("   - Detailed JSON with all data")
        print("   - Readable summary")
        print("\n🔍 Next steps:")
        print("   1. Review the conversation thread details")
        print("   2. Analyze the email flow pattern")
        print("   3. Use this as a template for processing other emails")
        
    except Exception as e:
        logging.error(f"Investigation failed: {e}")
        raise

if __name__ == "__main__":
    main()