import httpx
from typing import Dict, Any

from backend.utils.config import config
from backend.utils.logger import setup_logger

logger = setup_logger("telegram_service")

# Map categories to emoji headers
CATEGORY_EMOJIS = {
    "internship": "🚀 Internship Alert",
    "placement": "💼 Placement Alert",
    "job": "💼 Job Opportunity",
    "interview": "🎯 Interview Scheduled",
    "hackathon": "💻 Hackathon Alert",
    "college_update": "🎓 College Update",
    "exam": "📝 Exam Notification",
    "scholarship": "💰 Scholarship Alert",
    "urgent": "🚨 URGENT ACTION REQUIRED"
}

def escape_md(text: str) -> str:
    """Escapes characters for Telegram MarkdownV2 format."""
    if not text:
        return ""
    # Characters needing escaping in MarkdownV2: _ * [ ] ( ) ~ ` > # + - = | { } . !
    escape_chars = ['_', '*', '[', ']', '(', ')', '~', '`', '>', '#', '+', '-', '=', '|', '{', '}', '.', '!']
    for char in escape_chars:
        text = str(text).replace(char, f'\\{char}')
    return text

async def send_telegram_notification(email_data: Dict[str, Any]) -> bool:
    """Sends a beautifully formatted MarkdownV2 message to Telegram."""
    if not config.TELEGRAM_BOT_TOKEN or not config.TELEGRAM_CHAT_ID:
        logger.warning("Telegram credentials not set. Skipping notification.")
        return False
        
    category = email_data.get("category", "important")
    header = CATEGORY_EMOJIS.get(category, "🔔 Important Email")
    
    # Build message blocks
    blocks = [f"*{escape_md(header)}*\n"]
    
    # New Fields
    if email_data.get('receiver_email'):
        blocks.append(f"📩 *Received By:* {escape_md(email_data['receiver_email'])}")
        
    if email_data.get('date_received'):
        # Format date nicely e.g., "10:30 AM, 25 May"
        date_obj = email_data['date_received']
        formatted_time = date_obj.strftime("%I:%M %p, %d %b")
        blocks.append(f"⏱️ *Time:* {escape_md(formatted_time)}")
        
    if email_data.get('company'):
        blocks.append(f"🏢 *Company:* {escape_md(email_data['company'])}")
        
    if email_data.get('deadline'):
        blocks.append(f"⏰ *Deadline:* {escape_md(email_data['deadline'])}")
        
    blocks.append(f"\n📝 *Summary:*\n{escape_md(email_data.get('summary', ''))}")
    
    if email_data.get('action_required'):
        blocks.append(f"\n⚡ *Action Required:* Yes, please review immediately\\.")
        
    blocks.append(f"\n🔗 *Links:*")
    if email_data.get('message_id'):
        gmail_link = f"https://mail.google.com/mail/u/0/#inbox/{email_data['message_id']}"
        blocks.append(f"• [Open in Gmail]({gmail_link})")
        
    if email_data.get('key_links'):
        for link in email_data['key_links']:
            blocks.append(f"• [Link]({link})")
            
    # Add footer
    blocks.append(f"\n_From: {escape_md(email_data.get('sender', 'Unknown'))}_")
    
    message_text = "\n".join(blocks)
    
    url = f"https://api.telegram.org/bot{config.TELEGRAM_BOT_TOKEN}/sendMessage"
    payload = {
        "chat_id": config.TELEGRAM_CHAT_ID,
        "text": message_text,
        "parse_mode": "MarkdownV2"
    }
    
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(url, json=payload, timeout=10.0)
            if response.status_code == 200:
                logger.info(f"Telegram notification sent for: {email_data.get('subject')}")
                return True
            else:
                logger.error(f"Telegram failed ({response.status_code}): {response.text}")
                return False
    except Exception as e:
        logger.error(f"Error sending to Telegram: {e}")
        return False
