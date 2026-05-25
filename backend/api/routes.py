from fastapi import APIRouter, Query, HTTPException, BackgroundTasks
from typing import List

from backend.models.email import EmailResponse
from backend.services.crud import get_all_emails, get_stats
from backend.scheduler.tasks import poll_and_process
from backend.services.gmail import archive_email, trash_email, mark_as_read
from backend.utils.logger import setup_logger

logger = setup_logger("api_routes")
router = APIRouter(prefix="/api")

@router.get("/emails", response_model=List[EmailResponse])
async def list_emails(
    skip: int = Query(0, ge=0), 
    limit: int = Query(50, le=100),
    category: str = None
):
    """Get processed emails with pagination and optional category filter."""
    emails = await get_all_emails(skip=skip, limit=limit, category=category)
    return emails

@router.get("/stats")
async def email_stats():
    """Get system statistics for the dashboard."""
    stats = await get_stats()
    return stats

@router.post("/trigger")
async def trigger_manual_poll(background_tasks: BackgroundTasks):
    """Trigger an email poll manually in the background."""
    logger.info("Manual poll triggered via API.")
    background_tasks.add_task(poll_and_process)
    return {"message": "Email poll started in the background."}

# --- Advanced Features ---

from backend.services.search import search_engine
from backend.services.resume import match_resume
from pydantic import BaseModel

class SearchQuery(BaseModel):
    query: str
    top_k: int = 5

@router.post("/search")
async def semantic_search(search: SearchQuery):
    """Search emails semantically using AI embeddings."""
    results = await search_engine.search(search.query, search.top_k)
    return {"results": results}

class ResumeMatchRequest(BaseModel):
    job_details: str
    resume_text: str

@router.post("/match_resume")
async def check_resume_match(request: ResumeMatchRequest):
    """Match a job description against a resume."""
    result = await match_resume(request.job_details, request.resume_text)
    return result

# --- Gmail Actions ---
from backend.services.crud import get_email_by_message_id
from backend.services.gmail import get_service_for_email

@router.post("/actions/{action_type}/{message_id}")
async def perform_gmail_action(action_type: str, message_id: str):
    """Perform direct actions on the user's Gmail inbox."""
    email_record = await get_email_by_message_id(message_id)
    if not email_record:
        raise HTTPException(status_code=404, detail="Email not found in database.")
        
    service = get_service_for_email(email_record.receiver_email)
    if not service:
        raise HTTPException(status_code=500, detail="Gmail service not authenticated for this receiver.")
        
    success = False
    
    if action_type == "archive":
        success = archive_email(service, message_id)
    elif action_type == "delete":
        success = trash_email(service, message_id)
    elif action_type == "read":
        success = mark_as_read(service, message_id)
    else:
        raise HTTPException(status_code=400, detail="Invalid action type. Use archive, delete, or read.")
        
    if not success:
        raise HTTPException(status_code=500, detail=f"Failed to {action_type} email in Gmail.")
        
    return {"message": f"Email successfully {action_type}d.", "message_id": message_id}
