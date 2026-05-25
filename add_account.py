import os
from google_auth_oauthlib.flow import InstalledAppFlow

CREDENTIALS_DIR = os.path.join(os.path.dirname(__file__), "credentials")
GMAIL_CREDENTIALS_PATH = os.path.join(CREDENTIALS_DIR, "credentials.json")
TOKENS_DIR = os.path.join(CREDENTIALS_DIR, "tokens")

GMAIL_SCOPES = [
    "https://www.googleapis.com/auth/gmail.readonly",
    "https://www.googleapis.com/auth/gmail.modify",
]

def add_new_account():
    if not os.path.exists(GMAIL_CREDENTIALS_PATH):
        print(f"Error: credentials.json not found at {GMAIL_CREDENTIALS_PATH}")
        return

    os.makedirs(TOKENS_DIR, exist_ok=True)
    
    # Determine the next token number
    existing_tokens = [f for f in os.listdir(TOKENS_DIR) if f.endswith(".json")]
    next_id = len(existing_tokens) + 1
    if next_id > 4:
        print("Warning: You already have 4 or more accounts authenticated. Are you sure you want to add another? (Press Ctrl+C to cancel)")

    token_path = os.path.join(TOKENS_DIR, f"account{next_id}.json")

    print(f"\n--- Adding Account #{next_id} ---")
    print("A browser window will open. Please log in with the Gmail account you want to add.")
    
    try:
        flow = InstalledAppFlow.from_client_secrets_file(GMAIL_CREDENTIALS_PATH, GMAIL_SCOPES)
        creds = flow.run_local_server(port=8080, prompt="consent")
        
        with open(token_path, "w") as token_file:
            token_file.write(creds.to_json())
            
        print(f"\n✅ Success! Account successfully authenticated.")
        print(f"Token saved to {token_path}")
        print("MailMind AI will automatically pick up this account on the next poll cycle.")
        
    except Exception as e:
        print(f"Failed to authenticate: {e}")

if __name__ == "__main__":
    add_new_account()
