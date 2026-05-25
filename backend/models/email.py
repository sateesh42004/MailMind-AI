from sqlalchemy import Column, Integer, String, Boolean, Float, DateTime, Text, JSON
from sqlalchemy.sql import func
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime

from backend.database.db import Base

class EmailMessage(Base):
    __tablename__ = "emails"

    id = Column(Integer, primary_key=True, index=True)
    message_id = Column(String, unique=True, index=True, nullable=False) # Gmail ID, to prevent duplicates
    
    # Original Email Data
    sender = Column(String, nullable=False)
    sender_email = Column(String, nullable=False)
    receiver_email = Column(String, nullable=False)
    subject = Column(String, nullable=False)
    body = Column(Text, nullable=False)
    date_received = Column(DateTime, nullable=False)
    
    # AI Classification Data
    category = Column(String, index=True)
    is_important = Column(Boolean, default=False, index=True)
    summary = Column(Text)
    company = Column(String, nullable=True)
    deadline = Column(String, nullable=True)
    action_required = Column(Boolean, default=False)
    key_links = Column(JSON, default=list)
    confidence = Column(Float, default=0.0)
    
    # System Status
    notified = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

# Pydantic Models for API Validation
class EmailCreate(BaseModel):
    message_id: str
    sender: str
    sender_email: str
    receiver_email: str
    subject: str
    body: str
    date_received: datetime

class EmailResponse(BaseModel):
    id: int
    message_id: str
    sender: str
    sender_email: str
    receiver_email: str
    subject: str
    date_received: datetime
    
    category: Optional[str] = None
    is_important: bool = False
    summary: Optional[str] = None
    company: Optional[str] = None
    deadline: Optional[str] = None
    action_required: bool = False
    key_links: List[str] = []
    confidence: float = 0.0
    
    notified: bool = False
    created_at: datetime

    class Config:
        orm_mode = True
        from_attributes = True
