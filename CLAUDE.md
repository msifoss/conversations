# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is a collection of Python scripts for analyzing and investigating HubSpot CRM data, specifically focused on:
- Conversation threads and message flows
- Ticket creation patterns and origins
- Email forwarding and inbox automation
- Contact associations and data relationships

## Environment Setup

The codebase uses environment variables stored in `.env`:
- `HUBSPOT_API_KEY`: Required API key for all scripts (format: `pat-na1-...`)
- `CHANNEL_EMAIL`: Target email address being investigated (`hello-388@membersolutions.hs-inbox.com`)

**Important**: The `.env` file contains a real API key and should be treated as sensitive.

## Running Scripts

Each Python script is standalone and can be run directly:

```bash
python <script_name>.py
```

All scripts follow these patterns:
- Load environment variables using `python-dotenv`
- Use the `requests` library for HubSpot API calls
- Handle rate limiting with 429 retry logic
- Output results to console with emoji-prefixed status messages
- Generate timestamped JSON and/or TXT output files

## Script Categories

### Investigation Scripts
- `hsconvo.py` - Comprehensive email flow detective that traces how emails create conversations, tickets, and contacts
- `convos11.py` - Ticket origin analysis tracing creation method and channel
- `ticky1.py` - Deep analysis of ticket creation method (workflow, API, conversation, manual)
- `ticky2.py` - Simpler ticket origin tracer

### Analysis Scripts
- `convos2.py` - Simple conversation analyzer with API connection testing
- `convos10.py` - Visitor message extraction with channel detection
- `convos3.py` through `convos9.py` - Various conversation analysis utilities

## HubSpot API Integration

### Base Configuration
```python
BASE_URL = "https://api.hubapi.com"
headers = {"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"}
```

### Key API Endpoints Used
- `/crm/v3/objects/contacts/search` - Contact search with filters
- `/crm/v3/objects/tickets/{ticket_id}` - Ticket details
- `/crm/v4/objects/contacts/{id}/associations/tickets` - Contact-ticket associations
- `/conversations/v3/conversations/inboxes` - Inbox listing
- `/conversations/v3/conversations/channels` - Channel configuration
- `/conversations/v3/conversations/threads` - Thread retrieval
- `/conversations/v3/conversations/threads/{id}/messages` - Message details

### Common Patterns

**Rate Limiting**: All scripts implement retry logic for 429 responses:
```python
if response.status_code == 429:
    retry_after = int(response.headers.get('Retry-After', 60))
    time.sleep(retry_after)
    return self._make_request(url, params, method, data)
```

**Pagination**: Use `limit` parameters and check for `paging` in responses

**Property Access**: Use `.get()` for safe property access as API responses may have missing fields

## Data Structure Patterns

### Investigations Save Data As:
- `<description>_<timestamp>.json` - Full detailed results
- `<description>_summary_<timestamp>.txt` - Human-readable summary

### Key Data Patterns
- Contact IDs: Numeric strings (e.g., "5958730419")
- Thread IDs: Numeric strings (e.g., "29482550622")
- Actor IDs: Prefixed strings (e.g., "V-" for visitors, "B-" for bots)
- Timestamps: ISO format with Z suffix

## Investigation Use Case

The scripts are primarily investigating a specific email flow:
1. Email sent to `kcannon0904@gmail.com` (original sender: Katie Cannon)
2. Forwarded to `cancel@membersolutions.com`
3. Forwarded to HubSpot inbox email `hello-388@membersolutions.hs-inbox.com`
4. Creates conversation thread and potentially tickets/contacts

This pattern is used to understand HubSpot's inbox automation rules and conversation-to-ticket creation flows.

## Code Architecture Notes

- Scripts are self-contained with minimal dependencies (requests, dotenv)
- Most scripts define a main class (e.g., `ConversationFlowDetective`, `SimpleConversationAnalyzer`) with methods for different analysis steps
- Common structure: initialization → API calls → analysis → save results
- Error handling uses try/except blocks with logging to console
- No shared library code - each script is independent
