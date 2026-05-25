from typing import List, Optional
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.models.email import EmailMessage, EmailCreate
from backend.database.db import AsyncSessionLocal
from backend.utils.logger import setup_logger

logger = setup_logger("crud_service")

async def email_exists(message_id: str) -> bool:
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(EmailMessage.id).where(EmailMessage.message_id == message_id)
        )
        return result.scalar_one_or_none() is not None

async def get_email_by_message_id(message_id: str) -> Optional[EmailMessage]:
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(EmailMessage).where(EmailMessage.message_id == message_id)
        )
        return result.scalar_one_or_none()

async def save_email(email_data: dict, ai_result: dict) -> Optional[int]:
    async with AsyncSessionLocal() as session:
        # Final safety check before saving
        if await email_exists(email_data["message_id"]):
            logger.warning(f"Duplicate email detected right before saving: {email_data['message_id']}")
            return None
            
        new_email = EmailMessage(
            message_id=email_data["message_id"],
            sender=email_data["sender"],
            sender_email=email_data["sender_email"],
            receiver_email=email_data["receiver_email"],
            subject=email_data["subject"],
            body=email_data["body"],
            date_received=email_data["date_received"],
            
            category=ai_result.get("category"),
            is_important=ai_result.get("importance", False),
            summary=ai_result.get("summary"),
            company=ai_result.get("company"),
            deadline=ai_result.get("deadline"),
            action_required=ai_result.get("action_required", False),
            key_links=ai_result.get("key_links", []),
            confidence=ai_result.get("confidence", 0.0)
        )
        
        session.add(new_email)
        await session.commit()
        await session.refresh(new_email)
        return new_email.id

async def mark_email_notified(email_id: int):
    async with AsyncSessionLocal() as session:
        email = await session.get(EmailMessage, email_id)
        if email:
            email.notified = True
            await session.commit()

async def get_all_emails(skip: int = 0, limit: int = 50, category: str = None) -> List[EmailMessage]:
    async with AsyncSessionLocal() as session:
        query = select(EmailMessage).order_by(EmailMessage.date_received.desc())
        if category:
            query = query.where(EmailMessage.category == category)
        query = query.offset(skip).limit(limit)
        
        result = await session.execute(query)
        return result.scalars().all()

async def get_stats() -> dict:
    async with AsyncSessionLocal() as session:
        total = await session.execute(select(EmailMessage.id))
        total_count = len(total.scalars().all())
        
        important = await session.execute(select(EmailMessage.id).where(EmailMessage.is_important == True))
        important_count = len(important.scalars().all())
        
        # Count by category
        categories = {}
        all_emails = await session.execute(select(EmailMessage.category))
        for cat in all_emails.scalars().all():
            if cat:
                categories[cat] = categories.get(cat, 0) + 1
                
        return {
            "total": total_count,
            "important": important_count,
            "categories": categories
        }
