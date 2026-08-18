# app/services/gmail_client.py

"""
Gmail client helper using Gmail API.

Steps to use:
1. Go to Google Cloud Console and enable the Gmail API.
2. Create OAuth 2.0 credentials (Desktop app) and download credentials.json.
3. Place credentials.json in the project root (same level as app/).
4. On first run, this module will open a browser window to authorize.
   It saves a token.json file so it won't ask again.

Scopes: Gmail send only (no read access).
"""

import os
import base64
from email.mime.text import MIMEText
from typing import Optional

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

# We only need send access
SCOPES = ["https://www.googleapis.com/auth/gmail.send"]

# Where credentials and token are stored
CREDENTIALS_FILE = os.getenv("GMAIL_CREDENTIALS_FILE", "credentials.json")
TOKEN_FILE = os.getenv("GMAIL_TOKEN_FILE", "token.json")


def get_gmail_service():
    """
    Returns an authorized Gmail API service instance.
    Handles loading / refreshing tokens as needed.
    """
    creds: Optional[Credentials] = None

    # Load stored token if it exists
    if os.path.exists(TOKEN_FILE):
        creds = Credentials.from_authorized_user_file(TOKEN_FILE, SCOPES)

    # If there are no valid credentials, let user log in.
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            # Try to refresh expired credentials
            creds.refresh(Request())
        else:
            # Launch local browser to authorize
            flow = InstalledAppFlow.from_client_secrets_file(
                CREDENTIALS_FILE, SCOPES
            )
            creds = flow.run_local_server(port=0)
        # Save the credentials for later
        with open(TOKEN_FILE, "w") as token:
            token.write(creds.to_json())

    service = build("gmail", "v1", credentials=creds)
    return service


def create_message(to: str, subject: str, body: str, sender: Optional[str] = None) -> dict:
    """
    Create a Gmail API-compatible message dict from plain text.
    """
    message = MIMEText(body, _charset="utf-8")
    if sender:
        message["From"] = sender
    message["To"] = to
    message["Subject"] = subject

    raw = base64.urlsafe_b64encode(message.as_bytes()).decode("utf-8")
    return {"raw": raw}


def send_email_reply(to: str, subject: str, body: str, sender: Optional[str] = None) -> str:
    """
    Send an email using the Gmail API.
    Returns the Gmail message ID if successful.
    """
    service = get_gmail_service()
    message = create_message(to, subject, body, sender)

    sent = (
        service.users()
        .messages()
        .send(userId="me", body=message)
        .execute()
    )
    msg_id = sent.get("id")
    print(f"[gmail] Sent message to {to}, id={msg_id}")
    return msg_id