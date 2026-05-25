import json
import httpx
import asyncio
from typing import Dict, Any

from backend.utils.config import config
from backend.utils.logger import setup_logger

logger = setup_logger("ai_service")

# Priority fallback chain of models
MODELS = ["gemini-2.5-flash", "gemini-2.0-flash", "gemini-2.0-flash-lite"]
BASE_URL = "https://generativelanguage.googleapis.com/v1beta/models"

CATEGORIES = [
    "internship", "placement", "job", "interview", "hackathon", 
    "college_update", "exam", "scholarship", "spam", "promotion", 
    "newsletter", "personal", "finance", "urgent"
]

IMPORTANT_CATEGORIES = [
    "internship", "placement", "job", "interview", "hackathon", 
    "college_update", "exam", "scholarship", "urgent"
]

CLASSIFICATION_PROMPT = """
You are an intelligent email analyzer acting as a productivity assistant.
Analyze the following email and return a strictly formatted JSON object.

Valid Categories:
- internship, placement, job, interview, hackathon
- college_update, exam, scholarship
- spam, promotion, newsletter
- personal, finance, urgent

Determine if the email is 'important' based on these categories: 
{important_categories} are generally important. Others are not.

Required JSON format:
{{
  "category": "<one of the valid categories>",
  "importance": <true or false>,
  "summary": "<2-4 line plain-text concise summary>",
  "company": "<company name if applicable, else null>",
  "deadline": "<deadline date string if applicable, else null>",
  "action_required": <true or false>,
  "key_links": ["<list of urls extracted>"],
  "confidence": <0.0 to 1.0 float>
}}

Email Sender: {sender}
Email Subject: {subject}
Email Body: 
{body}
"""

async def classify_and_summarize(sender: str, subject: str, body: str) -> Dict[str, Any]:
    prompt = CLASSIFICATION_PROMPT.format(
        important_categories=", ".join(IMPORTANT_CATEGORIES),
        sender=sender,
        subject=subject,
        body=body[:2500]  # truncate body to save tokens
    )
    
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": 0.1,
            "maxOutputTokens": 1024,
            "responseMimeType": "application/json",
        },
    }
    
    async with httpx.AsyncClient() as client:
        for model in MODELS:
            url = f"{BASE_URL}/{model}:generateContent?key={config.GEMINI_API_KEY}"
            try:
                # Basic retry for 429
                for attempt in range(3):
                    response = await client.post(url, json=payload, timeout=30.0)
                    
                    if response.status_code == 200:
                        data = response.json()
                        text_response = data["candidates"][0]["content"]["parts"][0]["text"]
                        
                        try:
                            # Clean markdown if accidentally returned
                            clean_text = text_response.replace("```json", "").replace("```", "").strip()
                            result = json.loads(clean_text)
                            
                            # Fallback fix for old schema mapping
                            if "is_important" in result and "importance" not in result:
                                result["importance"] = result["is_important"]
                                
                            return result
                            
                        except json.JSONDecodeError as e:
                            logger.error(f"Failed to parse JSON from {model}: {e}. Text: {clean_text}")
                            break # don't retry on bad json output, move to next model
                            
                    elif response.status_code in [429, 503]:
                        logger.warning(f"Model {model} rate-limited ({response.status_code}). Attempt {attempt+1}/3. Sleeping...")
                        await asyncio.sleep(2 * (attempt + 1))
                    else:
                        logger.error(f"API Error {response.status_code} on {model}: {response.text}")
                        break # break retry loop, move to next model
            except Exception as e:
                logger.error(f"Request failed for {model}: {e}")
                
    # Complete fallback
    logger.error("All Gemini models failed. Returning fallback dict.")
    return {
        "category": "personal",
        "importance": False,
        "summary": "AI processing failed.",
        "company": None,
        "deadline": None,
        "action_required": False,
        "key_links": [],
        "confidence": 0.0
    }
