# HubSpot Conversation Analysis Toolkit

A collection of Python scripts for analyzing and investigating HubSpot CRM data, with a focus on conversation threads, ticket creation patterns, and email flow automation.

## Overview

This toolkit was created to understand how emails sent to forwarding addresses flow through HubSpot's inbox system and how they create conversations, tickets, and contact records. It provides detailed investigation and analysis capabilities for HubSpot conversation data.

## Features

- **Email Flow Investigation**: Trace how emails move from sender → forwarding address → HubSpot inbox
- **Conversation Analysis**: Deep dive into conversation threads, messages, and channel types
- **Ticket Origin Tracing**: Determine exactly how tickets were created (workflow, automation, manual, API)
- **Contact Association Mapping**: Understand relationships between contacts, conversations, and tickets
- **Channel Detection**: Identify whether messages came from email, live chat, Facebook, WhatsApp, etc.
- **Visitor Message Extraction**: Extract and analyze visitor-sent messages with channel attribution

## Prerequisites

- Python 3.7+
- HubSpot account with API access
- HubSpot Private App token with the following scopes:
  - `crm.objects.contacts.read`
  - `crm.objects.tickets.read`
  - `conversations.read`

## Installation

1. Clone this repository:
```bash
git clone <repository-url>
cd Conversations
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Set up environment variables:
```bash
cp .env.example .env
```

4. Edit `.env` and add your HubSpot API key:
```
HUBSPOT_API_KEY=pat-na1-your-api-key-here
CHANNEL_EMAIL=your-inbox@domain.hs-inbox.com
```

## Usage

All scripts are standalone and can be run directly:

```bash
python <script_name>.py
```

### Investigation Scripts

**Email Flow Detective** (`hsconvo.py`)
Comprehensive investigation of how emails create conversations, tickets, and contacts.
```bash
python hsconvo.py
```
- Searches for contacts by email
- Finds associated tickets and conversations
- Analyzes inbox and channel setup
- Generates detailed JSON and summary reports

**Ticket Origin Analysis** (`convos11.py`, `ticky1.py`, `ticky2.py`)
Deep analysis of ticket creation methods.
```bash
python convos11.py
python ticky1.py
```
- Traces ticket creation source (workflow, API, conversation, manual)
- Shows associated conversations and timeline events
- Identifies automation rules

### Analysis Scripts

**Simple Conversation Analyzer** (`convos2.py`)
Tests API connection and analyzes conversation patterns.
```bash
python convos2.py
```
- Validates API credentials
- Lists inboxes and channels
- Analyzes thread samples

**Visitor Message Extractor** (`convos10.py`)
Extracts visitor messages with channel detection.
```bash
python convos10.py
```
- Configurable inbox ID and date range
- Detects channel type (email, live chat, etc.)
- Shows visitor-sent messages only

**Other Analysis Tools** (`convos3.py` through `convos9.py`)
Various specialized conversation analysis utilities.

## Configuration

Scripts that require configuration use constants at the top of the file:

```python
# Example from convos10.py
INBOX_ID = "5920933"           # Your inbox ID
EMAIL_CHANNEL = "1597363214"   # Your email channel ID
THREAD_LIMIT = 10              # Number of threads to fetch
START_DATE = "2022-07-01"      # Date range start
END_DATE = "2025-09-06"        # Date range end
```

## Output

Scripts generate timestamped output files:

- **JSON files**: Full detailed investigation results
  - Example: `email_flow_investigation_20250906_154500.json`
- **TXT files**: Human-readable summaries
  - Example: `email_flow_summary_20250906_154500.txt`
- **Console output**: Real-time progress with emoji status indicators

## Project Structure

```
Conversations/
├── hsconvo.py              # Email flow detective
├── convos2.py              # Simple conversation analyzer
├── convos10.py             # Visitor message extractor
├── convos11.py             # Ticket origin tracer
├── ticky1.py               # Deep ticket creation analysis
├── ticky2.py               # Ticket origin analysis
├── convos3-9.py            # Various analysis utilities
├── .env                    # Environment variables (not in git)
├── .env.example            # Template for environment variables
├── requirements.txt        # Python dependencies
├── CLAUDE.md               # Guide for Claude Code
├── logs/                   # Log files
├── output/                 # Generated analysis files
└── forensic_reports/       # Detailed forensic analysis reports
```

## Key Concepts

### HubSpot Data Flow
1. Email sent to forwarding address (e.g., `cancel@membersolutions.com`)
2. Email forwarded to HubSpot inbox (e.g., `hello-388@domain.hs-inbox.com`)
3. HubSpot creates:
   - Conversation thread with messages
   - Contact record (if new sender)
   - Ticket (if inbox automation rules configured)

### Actor ID Prefixes
- `V-` = Visitor (customer/contact)
- `B-` = Bot (automated chatbot)
- User IDs = HubSpot team members

### Common API Patterns
- Rate limiting: Automatic retry with `Retry-After` header
- Pagination: Use `limit` and `paging.next.after` parameters
- Property access: Always use `.get()` for safe access

## Troubleshooting

**401 Unauthorized**
- Check your API key is correct in `.env`
- Verify the key hasn't expired

**403 Forbidden**
- Check your HubSpot app has required scopes
- Verify `conversations.read` scope is enabled

**No results found**
- Verify the email addresses and IDs in configuration
- Check the date range if using time-based filters
- Ensure the inbox/channel IDs are correct

## Security Notes

- **Never commit `.env` file** - it contains sensitive API keys
- The `.gitignore` file excludes `.env` and other sensitive files
- API keys should be treated as passwords
- Use HubSpot Private Apps with minimal required scopes

## Contributing

When adding new scripts:
1. Follow the existing patterns (class-based, `_make_request()` method)
2. Include configuration constants at the top
3. Add emoji-prefixed console output for status updates
4. Generate both JSON (detailed) and TXT (summary) outputs
5. Update this README with the new script description

## License

[Add your license here]

## Author

[Add your information here]
