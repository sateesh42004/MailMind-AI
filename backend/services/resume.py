import httpx
from typing import Dict, Any

from backend.utils.config import config
from backend.utils.logger import setup_logger

logger = setup_logger("resume_service")
BASE_URL = "https://generativelanguage.googleapis.com/v1beta/models"

RESUME_MATCH_PROMPT = """
You are an expert technical recruiter and AI resume screener.
I will provide you with a Job/Internship Description (from an email) and a candidate's Resume Text.

Evaluate how well the candidate matches the job.
Return a STRICT JSON response in the following format:
{{
    "compatibility_score": <0 to 100 integer>,
    "verdict": "<Strong Match, Good Match, Partial Match, or Poor Match>",
    "matching_skills": ["<skill1>", "<skill2>"],
    "missing_skills": ["<skill1>", "<skill2>"],
    "recommendation": "<1-2 sentence concise advice on what to improve or highlight>"
}}

---
Job/Internship Details:
{job_details}

---
Candidate Resume:
{resume_text}
"""

async def match_resume(job_details: str, resume_text: str) -> Dict[str, Any]:
    prompt = RESUME_MATCH_PROMPT.format(
        job_details=job_details[:2000],
        resume_text=resume_text[:3000]
    )
    
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": 0.2,
            "maxOutputTokens": 800,
            "responseMimeType": "application/json",
        },
    }
    
    url = f"{BASE_URL}/gemini-2.5-flash:generateContent?key={config.GEMINI_API_KEY}"
    
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(url, json=payload, timeout=20.0)
            if response.status_code == 200:
                data = response.json()
                import json
                text = data["candidates"][0]["content"]["parts"][0]["text"]
                return json.loads(text)
            else:
                logger.error(f"Resume matcher failed: {response.text}")
    except Exception as e:
        logger.error(f"Error in resume matcher: {e}")
        
    return {
        "compatibility_score": 0,
        "verdict": "Error",
        "matching_skills": [],
        "missing_skills": [],
        "recommendation": "Failed to analyze."
    }
