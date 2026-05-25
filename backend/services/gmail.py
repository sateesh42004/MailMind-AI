import base64
import os
import re
from datetime import datetime, timezone
from typing import Optional, List, Dict, Any, Tuple

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from backend.utils.logger import setup_logger

logger = setup_logger("gmail_service")

# Paths (relative to root)
CREDENTIALS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "credentials")
GMAIL_CREDENTIALS_PATH = os.path.join(CREDENTIALS_DIR, "credentials.json")
TOKENS_DIR = os.path.join(CREDENTIALS_DIR, "tokens")

GMAIL_SCOPES = [
    "https://www.googleapis.com/auth/gmail.readonly",
    "https://www.googleapis.com/auth/gmail.modify",
]

# In-memory cache of authenticated services (receiver_email -> service)
_services_cache = {}

def get_gmail_service(token_path: str):
    """Authenticate and return a Gmail API service object for a specific token."""
    creds: Optional[Credentials] = None

    if os.path.exists(token_path):
        creds = Credentials.from_authorized_user_file(token_path, GMAIL_SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            try:
                creds.refresh(Request())
                logger.info(f"Gmail token refreshed successfully: {token_path}")
            except Exception as e:
                logger.warning(f"Token refresh failed for {token_path}: {e}")
                return None
        else:
            return None # Must use add_account.py to authenticate initially

        with open(token_path, "w") as token_file:
            token_file.write(creds.to_json())

    return build("gmail", "v1", credentials=creds)

def load_all_authenticated_services() -> Dict[str, Any]:
    """Load all valid tokens from the tokens directory and return a map of {email: service}."""
    global _services_cache
    _services_cache = {}
    
    if not os.path.exists(TOKENS_DIR):
        os.makedirs(TOKENS_DIR, exist_ok=True)
        # Migrate old token if exists
        old_token = os.path.join(CREDENTIALS_DIR, "token.json")
        if os.path.exists(old_token):
            os.rename(old_token, os.path.join(TOKENS_DIR, "account1.json"))
            
    for filename in os.listdir(TOKENS_DIR):
        if filename.endswith(".json"):
            token_path = os.path.join(TOKENS_DIR, filename)
            service = get_gmail_service(token_path)
            if service:
                try:
                    profile = service.users().getProfile(userId='me').execute()
                    email_addr = profile.get('emailAddress')
                    if email_addr:
                        _services_cache[email_addr] = service
                        logger.info(f"Loaded Gmail service for: {email_addr}")
                except Exception as e:
                    logger.error(f"Failed to get profile for token {filename}: {e}")
                    
    return _services_cache

def get_service_for_email(email_addr: str):
    """Return the service object for a given email address."""
    if not _services_cache:
        load_all_authenticated_services()
    return _services_cache.get(email_addr)

def _decode_body(payload: dict) -> str:
    """Recursively extract plain text from Gmail message payload."""
    body = ""
    if payload.get("mimeType") == "text/plain":
        data = payload.get("body", {}).get("data", "")
        if data:
            body = base64.urlsafe_b64decode(data + "==").decode("utf-8", errors="replace")
    elif payload.get("mimeType") == "text/html":
        data = payload.get("body", {}).get("data", "")
        if data:
            html = base64.urlsafe_b64decode(data + "==").decode("utf-8", errors="replace")
            body = re.sub(r"<[^>]+>", " ", html)
            body = re.sub(r"\s+", " ", body).strip()
    elif "parts" in payload:
        parts = payload["parts"]
        for part in parts:
            body = _decode_body(part)
            if body:
                break
    return body.strip()

def _parse_email_metadata(headers: list) -> dict:
    metadata = {"sender": "", "sender_email": "", "subject": "", "date": ""}
    for header in headers:
        name = header["name"].lower()
        value = header["value"]
        if name == "from":
            match = re.match(r"^(.*?)\s*<(.+?)>$", value)
            if match:
                metadata["sender"] = match.group(1).strip().strip('"')
                metadata["sender_email"] = match.group(2).strip()
            else:
                metadata["sender"] = value
                metadata["sender_email"] = value
        elif name == "subject":
            metadata["subject"] = value
        elif name == "date":
            metadata["date"] = value
    return metadata

def fetch_unread_emails(service: Any, receiver_email: str, max_results: int = 20) -> List[Dict[str, Any]]:
    """Fetch unread emails using a specific authenticated service."""
    try:
        results = service.users().messages().list(
            userId="me",
            labelIds=["INBOX", "UNREAD"],
            maxResults=max_results,
            q="-category:promotions -category:social -label:spam"
        ).execute()

        messages = results.get("messages", [])
        if not messages:
            return []

        emails = []
        for msg_ref in messages:
            try:
                msg = service.users().messages().get(
                    userId="me", id=msg_ref["id"], format="full"
                ).execute()

                headers = msg["payload"].get("headers", [])
                metadata = _parse_email_metadata(headers)
                body = _decode_body(msg["payload"])

                internal_date = int(msg.get("internalDate", 0)) / 1000
                received_at = datetime.fromtimestamp(internal_date, tz=timezone.utc)

                emails.append({
                    "message_id": msg["id"],
                    "sender": metadata["sender"],
                    "sender_email": metadata["sender_email"],
                    "receiver_email": receiver_email, # New field added
                    "subject": metadata["subject"],
                    "date_received": received_at,
                    "body": body[:4000],
                })
            except Exception as e:
                logger.error(f"Error fetching message {msg_ref['id']}: {e}")
                
        logger.info(f"Fetched {len(emails)} unread emails for {receiver_email}.")
        return emails
    except HttpError as e:
        logger.error(f"Gmail API error for {receiver_email}: {e}")
        return []

def modify_message(service: Any, message_id: str, add_labels: list = None, remove_labels: list = None) -> bool:
    """Modify labels of an email."""
    try:
        body = {}
        if add_labels:
            body['addLabelIds'] = add_labels
        if remove_labels:
            body['removeLabelIds'] = remove_labels
            
        service.users().messages().modify(userId='me', id=message_id, body=body).execute()
        return True
    except HttpError as e:
        logger.error(f"Error modifying message {message_id}: {e}")
        return False

def mark_as_read(service: Any, message_id: str) -> bool:
    return modify_message(service, message_id, remove_labels=["UNREAD"])

def archive_email(service: Any, message_id: str) -> bool:
    return modify_message(service, message_id, remove_labels=["INBOX"])

def trash_email(service: Any, message_id: str) -> bool:
    try:
        service.users().messages().trash(userId='me', id=message_id).execute()
        return True
    except HttpError as e:
        logger.error(f"Error trashing message {message_id}: {e}")
        return False
