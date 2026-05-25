import sys, os, webbrowser
sys.path.insert(0, 'backend')
os.chdir('backend')
from dotenv import load_dotenv
load_dotenv('../.env')

from google_auth_oauthlib.flow import InstalledAppFlow

SCOPES = [
    "https://www.googleapis.com/auth/gmail.readonly",
    "https://www.googleapis.com/auth/gmail.modify",
]

print("=" * 50)
print(" MailMind AI - Gmail Authentication")
print("=" * 50)
print()
print("Opening browser for Google login...")
print("If browser does not open, copy the URL printed below and paste it in your browser.")
print()

flow = InstalledAppFlow.from_client_secrets_file(
    '../credentials/credentials.json',
    SCOPES
)

# Use open_browser=True and explicitly try to open
creds = flow.run_local_server(
    port=8080,
    prompt='consent',
    open_browser=True,
    authorization_prompt_message="Please visit this URL to authorize: {url}"
)

os.makedirs('../credentials', exist_ok=True)
with open('../credentials/token.json', 'w') as f:
    f.write(creds.to_json())

print()
print("=" * 50)
print(" Gmail Authentication SUCCESSFUL!")
print("=" * 50)

from googleapiclient.discovery import build
service = build('gmail', 'v1', credentials=creds)
profile = service.users().getProfile(userId='me').execute()
print(f" Email  : {profile.get('emailAddress')}")
print(f" Inbox  : {profile.get('messagesTotal')} total messages")
print()
print("You can now close this window and start the server.")
input("Press ENTER to exit...")
