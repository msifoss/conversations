"""
HubSpot Thread Complete Data Extractor
Extracts ALL information chunks related to a thread - messages, metadata, associations, events, etc.
"""

import requests
import json
from datetime import datetime
from typing import Dict, List, Any, Optional
import os
from dotenv import load_dotenv

class HubSpotThreadDataExtractor:
    def __init__(self, access_token: str):
        self.access_token = access_token
        self.base_url = "https://api.hubapi.com"
        self.headers = {
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json"
        }
        
    def extract_all_thread_data(self, thread_id: str) -> Dict[str, Any]:
        """Extract ALL data related to a thread"""
        print(f"\n{'='*80}")
        print(f"COMPLETE DATA EXTRACTION FOR THREAD: {thread_id}")
        print(f"{'='*80}\n")
        
        all_data = {
            "thread_id": thread_id,
            "extraction_timestamp": datetime.now().isoformat(),
            "thread_core": {},
            "messages": {},
            "associations": {},
            "timeline_events": {},
            "actors": {},
            "attachments": {},
            "properties": {},
            "metadata": {},
            "raw_api_responses": {}
        }
        
        # 1. THREAD CORE DATA
        print("[1/10] Extracting thread core data...")
        all_data["thread_core"] = self._get_thread_all_versions(thread_id)
        
        # 2. ALL MESSAGES
        print("[2/10] Extracting all messages...")
        all_data["messages"] = self._get_all_messages_comprehensive(thread_id)
        
        # 3. TIMELINE EVENTS
        print("[3/10] Extracting timeline events...")
        all_data["timeline_events"] = self._get_timeline_events(thread_id)
        
        # 4. ASSOCIATIONS
        print("[4/10] Extracting associations...")
        all_data["associations"] = self._get_all_associations(thread_id)
        
        # 5. ACTORS/PARTICIPANTS
        print("[5/10] Extracting actors and participants...")
        all_data["actors"] = self._get_actors_comprehensive(thread_id)
        
        # 6. ATTACHMENTS
        print("[6/10] Extracting attachments...")
        all_data["attachments"] = self._get_attachments(thread_id)
        
        # 7. EXTENDED PROPERTIES
        print("[7/10] Extracting extended properties...")
        all_data["properties"] = self._get_extended_properties(thread_id)
        
        # 8. METADATA AND HISTORY
        print("[8/10] Extracting metadata and history...")
        all_data["metadata"] = self._get_metadata_and_history(thread_id)
        
        # 9. RELATED OBJECTS
        print("[9/10] Extracting related objects...")
        all_data["related_objects"] = self._get_related_objects(thread_id)
        
        # 10. RAW DUMPS
        print("[10/10] Collecting raw API responses...")
        all_data["raw_api_responses"] = self._get_raw_dumps(thread_id)
        
        # Generate comprehensive report
        self._generate_comprehensive_report(all_data)
        
        # Save to file
        filename = f"thread_{thread_id}_complete_dump.json"
        with open(filename, "w") as f:
            json.dump(all_data, f, indent=2, default=str)
        print(f"\n✓ Complete data saved to {filename}")
        
        return all_data
    
    def _get_thread_all_versions(self, thread_id: str) -> Dict:
        """Get thread data from all API versions"""
        results = {}
        
        endpoints = [
            ("v3_conversations", f"/conversations/v3/conversations/threads/{thread_id}"),
            ("v1_threads", f"/conversations/v1/threads/{thread_id}"),
            ("v1_conversations", f"/conversations/v1/conversations/{thread_id}"),
            ("crm_v3", f"/crm/v3/objects/conversations/{thread_id}"),
            ("crm_v3_extended", f"/crm/v3/objects/conversations/{thread_id}?properties=*"),
        ]
        
        for name, endpoint in endpoints:
            try:
                response = requests.get(f"{self.base_url}{endpoint}", headers=self.headers)
                if response.status_code == 200:
                    results[name] = response.json()
                    print(f"  ✓ Found via {name}")
                else:
                    results[name] = {"error": f"Status {response.status_code}", "text": response.text[:500]}
            except Exception as e:
                results[name] = {"error": str(e)}
        
        return results
    
    def _get_all_messages_comprehensive(self, thread_id: str) -> Dict:
        """Get all messages with complete details"""
        messages_data = {
            "summary": {},
            "messages_list": [],
            "by_type": {},
            "raw_responses": {}
        }
        
        # Try multiple endpoints
        endpoints = [
            ("v1_messages", f"/conversations/v1/threads/{thread_id}/messages"),
            ("v3_messages", f"/conversations/v3/conversations/threads/{thread_id}/messages"),
            ("v1_messages_paged", f"/conversations/v1/threads/{thread_id}/messages?limit=100"),
        ]
        
        all_messages = []
        
        for name, endpoint in endpoints:
            try:
                response = requests.get(f"{self.base_url}{endpoint}", headers=self.headers)
                if response.status_code == 200:
                    data = response.json()
                    messages_data["raw_responses"][name] = data
                    
                    # Extract messages from response
                    if isinstance(data, list):
                        all_messages.extend(data)
                    elif isinstance(data, dict):
                        if "results" in data:
                            all_messages.extend(data["results"])
                        elif "messages" in data:
                            all_messages.extend(data["messages"])
                    
                    print(f"  ✓ Retrieved messages via {name}")
            except Exception as e:
                messages_data["raw_responses"][name] = {"error": str(e)}
        
        # Process and organize messages
        if all_messages:
            messages_data["messages_list"] = all_messages
            messages_data["summary"]["total_count"] = len(all_messages)
            messages_data["summary"]["first_message"] = all_messages[0] if all_messages else None
            messages_data["summary"]["last_message"] = all_messages[-1] if all_messages else None
            
            # Group by type
            for msg in all_messages:
                msg_type = msg.get("type", "unknown")
                if msg_type not in messages_data["by_type"]:
                    messages_data["by_type"][msg_type] = []
                messages_data["by_type"][msg_type].append(msg)
            
            # Extract message details
            for i, msg in enumerate(all_messages):
                print(f"\n  Message {i+1}:")
                print(f"    Type: {msg.get('type', 'N/A')}")
                print(f"    Created: {msg.get('createdAt', 'N/A')}")
                print(f"    Direction: {msg.get('direction', 'N/A')}")
                
                # Get message body/text
                body = msg.get("body") or msg.get("text") or msg.get("richText") or msg.get("plainText")
                if body:
                    preview = str(body)[:200]
                    print(f"    Content preview: {preview}...")
                
                # Get sender info
                senders = msg.get("senders", [])
                if senders:
                    print(f"    Senders: {senders}")
                
                # Get recipients
                recipients = msg.get("recipients", [])
                if recipients:
                    print(f"    Recipients: {recipients}")
        else:
            print("  ✗ No messages found")
            
        return messages_data
    
    def _get_timeline_events(self, thread_id: str) -> Dict:
        """Get all timeline events related to the thread"""
        events_data = {
            "events": [],
            "by_type": {},
            "count": 0
        }
        
        # Try different timeline endpoints
        endpoints = [
            f"/crm/v3/timeline/events?objectType=conversation&objectId={thread_id}",
            f"/conversations/v3/conversations/threads/{thread_id}/events",
            f"/conversations/v1/threads/{thread_id}/events",
        ]
        
        for endpoint in endpoints:
            try:
                response = requests.get(f"{self.base_url}{endpoint}", headers=self.headers)
                if response.status_code == 200:
                    data = response.json()
                    events = data.get("results", []) if isinstance(data, dict) else data
                    
                    for event in events:
                        events_data["events"].append(event)
                        event_type = event.get("eventType", "unknown")
                        if event_type not in events_data["by_type"]:
                            events_data["by_type"][event_type] = []
                        events_data["by_type"][event_type].append(event)
                    
                    if events:
                        print(f"  ✓ Found {len(events)} timeline events")
                        break
            except:
                pass
        
        events_data["count"] = len(events_data["events"])
        return events_data
    
    def _get_all_associations(self, thread_id: str) -> Dict:
        """Get all CRM associations"""
        associations = {
            "contacts": [],
            "companies": [],
            "deals": [],
            "tickets": [],
            "custom_objects": {},
            "raw": {}
        }
        
        # Get associations via different methods
        try:
            # Method 1: Direct associations endpoint
            url = f"{self.base_url}/crm/v3/objects/conversations/{thread_id}/associations"
            response = requests.get(url, headers=self.headers)
            if response.status_code == 200:
                associations["raw"]["v3_associations"] = response.json()
                print("  ✓ Retrieved v3 associations")
        except:
            pass
        
        # Method 2: Get associations by type
        association_types = [
            ("contacts", "conversation_to_contact"),
            ("companies", "conversation_to_company"),
            ("deals", "conversation_to_deal"),
            ("tickets", "conversation_to_ticket")
        ]
        
        for object_type, assoc_type in association_types:
            try:
                url = f"{self.base_url}/crm/v4/objects/conversations/{thread_id}/associations/{object_type}"
                response = requests.get(url, headers=self.headers)
                if response.status_code == 200:
                    data = response.json()
                    results = data.get("results", [])
                    associations[object_type] = results
                    if results:
                        print(f"  ✓ Found {len(results)} associated {object_type}")
            except:
                pass
        
        return associations
    
    def _get_actors_comprehensive(self, thread_id: str) -> Dict:
        """Get all actors/participants"""
        actors_data = {
            "actors": [],
            "by_role": {},
            "contacts": [],
            "users": [],
            "visitors": []
        }
        
        # Get actors
        try:
            url = f"{self.base_url}/conversations/v1/threads/{thread_id}/actors"
            response = requests.get(url, headers=self.headers)
            if response.status_code == 200:
                data = response.json()
                actors = data.get("results", []) if isinstance(data, dict) else data
                
                for actor in actors:
                    actors_data["actors"].append(actor)
                    
                    # Categorize by type
                    actor_type = actor.get("type", "unknown")
                    if actor_type == "CONTACT":
                        actors_data["contacts"].append(actor)
                    elif actor_type == "USER":
                        actors_data["users"].append(actor)
                    elif actor_type == "VISITOR":
                        actors_data["visitors"].append(actor)
                    
                    # Group by role
                    role = actor.get("role", "unknown")
                    if role not in actors_data["by_role"]:
                        actors_data["by_role"][role] = []
                    actors_data["by_role"][role].append(actor)
                
                print(f"  ✓ Found {len(actors)} actors")
        except:
            pass
        
        return actors_data
    
    def _get_attachments(self, thread_id: str) -> Dict:
        """Get all attachments related to the thread"""
        attachments_data = {
            "files": [],
            "inline_images": [],
            "count": 0
        }
        
        # Try to get attachments from messages
        try:
            url = f"{self.base_url}/conversations/v1/threads/{thread_id}/messages"
            response = requests.get(url, headers=self.headers)
            if response.status_code == 200:
                data = response.json()
                messages = data.get("results", []) if isinstance(data, dict) else data
                
                for msg in messages:
                    # Check for attachments
                    if msg.get("attachments"):
                        for attachment in msg["attachments"]:
                            attachments_data["files"].append({
                                "message_id": msg.get("id"),
                                "attachment": attachment
                            })
                    
                    # Check for inline images
                    if msg.get("inlineImages"):
                        for image in msg["inlineImages"]:
                            attachments_data["inline_images"].append({
                                "message_id": msg.get("id"),
                                "image": image
                            })
                
                total = len(attachments_data["files"]) + len(attachments_data["inline_images"])
                if total > 0:
                    print(f"  ✓ Found {total} attachments/images")
                    attachments_data["count"] = total
        except:
            pass
        
        return attachments_data
    
    def _get_extended_properties(self, thread_id: str) -> Dict:
        """Get all extended properties"""
        properties = {}
        
        # Get all properties
        try:
            url = f"{self.base_url}/crm/v3/objects/conversations/{thread_id}?properties=*"
            response = requests.get(url, headers=self.headers)
            if response.status_code == 200:
                data = response.json()
                properties = data.get("properties", {})
                
                if properties:
                    print(f"  ✓ Found {len(properties)} properties")
                    
                    # Show interesting properties
                    interesting_props = [
                        "hs_email_headers", "hs_email_text", "hs_email_subject",
                        "hs_chat_transcript", "hs_conversation_source",
                        "hs_integration_source", "hs_app_id", "hs_inbox_id"
                    ]
                    
                    for prop in interesting_props:
                        if prop in properties and properties[prop]:
                            print(f"    {prop}: {str(properties[prop])[:100]}...")
        except:
            pass
        
        return properties
    
    def _get_metadata_and_history(self, thread_id: str) -> Dict:
        """Get metadata and history"""
        metadata = {
            "audit_logs": [],
            "property_history": {},
            "state_changes": []
        }
        
        # Try to get property history
        try:
            url = f"{self.base_url}/crm/v3/objects/conversations/{thread_id}/audit-logs"
            response = requests.get(url, headers=self.headers)
            if response.status_code == 200:
                metadata["audit_logs"] = response.json()
                print("  ✓ Retrieved audit logs")
        except:
            pass
        
        # Try to get state changes
        try:
            url = f"{self.base_url}/conversations/v1/threads/{thread_id}/state-changes"
            response = requests.get(url, headers=self.headers)
            if response.status_code == 200:
                metadata["state_changes"] = response.json()
                print("  ✓ Retrieved state changes")
        except:
            pass
        
        return metadata
    
    def _get_related_objects(self, thread_id: str) -> Dict:
        """Get any related objects"""
        related = {
            "engagements": [],
            "notes": [],
            "tasks": [],
            "meetings": [],
            "calls": []
        }
        
        # Check if thread ID exists as other object types
        object_types = ["engagements", "notes", "tasks", "meetings", "calls", "emails"]
        
        for obj_type in object_types:
            try:
                url = f"{self.base_url}/crm/v3/objects/{obj_type}/{thread_id}"
                response = requests.get(url, headers=self.headers)
                if response.status_code == 200:
                    related[obj_type] = response.json()
                    print(f"  ✓ Found as {obj_type}")
            except:
                pass
        
        return related
    
    def _get_raw_dumps(self, thread_id: str) -> Dict:
        """Get raw API dumps for debugging"""
        raw_dumps = {}
        
        # List of all possible endpoints to try
        endpoints = [
            ("thread_search", f"/conversations/v1/threads/search?threadId={thread_id}"),
            ("inbox_threads", f"/conversations/v1/threads?threadId={thread_id}"),
            ("crm_search", f"/crm/v3/objects/conversations/search"),
        ]
        
        for name, endpoint in endpoints:
            try:
                if "search" in endpoint and endpoint.endswith("search"):
                    # POST request for search
                    body = {
                        "filterGroups": [{
                            "filters": [{
                                "propertyName": "hs_thread_id",
                                "operator": "EQ",
                                "value": thread_id
                            }]
                        }]
                    }
                    response = requests.post(f"{self.base_url}{endpoint}", 
                                           headers=self.headers, 
                                           json=body)
                else:
                    response = requests.get(f"{self.base_url}{endpoint}", headers=self.headers)
                
                if response.status_code == 200:
                    raw_dumps[name] = response.json()
                    print(f"  ✓ Got raw dump: {name}")
            except:
                pass
        
        return raw_dumps
    
    def _generate_comprehensive_report(self, all_data: Dict):
        """Generate human-readable report of all data"""
        print("\n" + "="*80)
        print("COMPREHENSIVE DATA REPORT")
        print("="*80)
        
        # Thread Core Summary
        print("\n[THREAD CORE DATA]")
        thread_found = False
        for api_version, data in all_data["thread_core"].items():
            if not isinstance(data, dict) or "error" not in data:
                thread_found = True
                print(f"✓ Found via {api_version}")
                if isinstance(data, dict):
                    print(f"  Status: {data.get('status', 'N/A')}")
                    print(f"  Created: {data.get('createdAt', 'N/A')}")
                    print(f"  Subject: {data.get('subject', 'N/A')}")
        
        if not thread_found:
            print("✗ Thread not found in any API version")
        
        # Messages Summary
        print("\n[MESSAGES SUMMARY]")
        msg_data = all_data["messages"]
        if msg_data.get("summary", {}).get("total_count", 0) > 0:
            print(f"✓ Total messages: {msg_data['summary']['total_count']}")
            
            # Show message types
            if msg_data.get("by_type"):
                print("  Message types:")
                for msg_type, msgs in msg_data["by_type"].items():
                    print(f"    - {msg_type}: {len(msgs)} messages")
            
            # Show first message
            if msg_data["summary"].get("first_message"):
                first = msg_data["summary"]["first_message"]
                print(f"\n  First message:")
                print(f"    Created: {first.get('createdAt', 'N/A')}")
                print(f"    Type: {first.get('type', 'N/A')}")
                body = first.get("body") or first.get("text") or first.get("richText", "")
                if body:
                    print(f"    Preview: {str(body)[:150]}...")
        else:
            print("✗ No messages found")
        
        # Timeline Events
        print("\n[TIMELINE EVENTS]")
        events = all_data["timeline_events"]
        if events["count"] > 0:
            print(f"✓ Total events: {events['count']}")
            for event_type, event_list in events["by_type"].items():
                print(f"  - {event_type}: {len(event_list)} events")
        else:
            print("✗ No timeline events found")
        
        # Associations
        print("\n[ASSOCIATIONS]")
        assoc = all_data["associations"]
        has_associations = False
        for obj_type in ["contacts", "companies", "deals", "tickets"]:
            if assoc.get(obj_type):
                print(f"✓ {obj_type.capitalize()}: {len(assoc[obj_type])}")
                has_associations = True
        if not has_associations:
            print("✗ No associations found")
        
        # Actors
        print("\n[ACTORS/PARTICIPANTS]")
        actors = all_data["actors"]
        if actors.get("actors"):
            print(f"✓ Total actors: {len(actors['actors'])}")
            if actors.get("contacts"):
                print(f"  - Contacts: {len(actors['contacts'])}")
            if actors.get("users"):
                print(f"  - Users: {len(actors['users'])}")
            if actors.get("visitors"):
                print(f"  - Visitors: {len(actors['visitors'])}")
        else:
            print("✗ No actors found")
        
        # Attachments
        print("\n[ATTACHMENTS]")
        attach = all_data["attachments"]
        if attach["count"] > 0:
            print(f"✓ Total attachments: {attach['count']}")
            print(f"  - Files: {len(attach['files'])}")
            print(f"  - Inline images: {len(attach['inline_images'])}")
        else:
            print("✗ No attachments found")
        
        # Properties
        print("\n[PROPERTIES]")
        props = all_data["properties"]
        if props:
            print(f"✓ Found {len(props)} properties")
            # Show key properties
            key_props = ["hs_email_subject", "hs_conversation_source", "hs_inbox_id"]
            for prop in key_props:
                if prop in props and props[prop]:
                    print(f"  {prop}: {props[prop]}")
        else:
            print("✗ No properties found")
        
        print("\n" + "="*80)


if __name__ == "__main__":
    # Load environment variables
    load_dotenv()
    
    # Get the access token
    ACCESS_TOKEN = os.getenv("HUBSPOT_API_KEY")
    
    if not ACCESS_TOKEN:
        print("ERROR: HUBSPOT_API_KEY not found in environment variables!")
        print("\nPlease ensure you have either:")
        print("1. A .env file with HUBSPOT_API_KEY=your-token-here")
        print("2. Or set the environment variable: export HUBSPOT_API_KEY=your-token-here")
        exit(1)
    
    # Initialize extractor
    extractor = HubSpotThreadDataExtractor(ACCESS_TOKEN)
    
    # Extract all data for the thread
    thread_id = "5958730419"
    print(f"Extracting all data for thread {thread_id}...")
    
    all_data = extractor.extract_all_thread_data(thread_id)
    
    print("\n✓ Extraction complete!")
    print(f"Check thread_{thread_id}_complete_dump.json for full details")