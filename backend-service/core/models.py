# backend-service/models.py
import uuid
from pydantic import BaseModel, Field
from sqlalchemy import Column, Integer, String, ForeignKey, Text, Index, DateTime
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

# Import Base from database.py so all models share the same engine metadata
from core.database import Base


# ==========================================
# DATA ENGINEERING & DOCUMENT MODELS
# ==========================================

class Document(Base):
    __tablename__ = 'documents'

    id = Column(Integer, primary_key=True)
    filename = Column(String, unique=True, nullable=False)

    pages = relationship("Page", back_populates="document", cascade="all, delete-orphan")


class Page(Base):
    __tablename__ = 'pages'

    id = Column(Integer, primary_key=True)
    document_id = Column(Integer, ForeignKey('documents.id', ondelete='CASCADE'), nullable=False)
    page_number = Column(Integer, nullable=False)
    raw_json_content = Column(JSONB, nullable=False)

    document = relationship("Document", back_populates="pages")
    paragraphs = relationship("Paragraph", back_populates="page", cascade="all, delete-orphan")


class Paragraph(Base):
    __tablename__ = 'paragraphs'

    id = Column(Integer, primary_key=True)
    page_id = Column(Integer, ForeignKey('pages.id', ondelete='CASCADE'), nullable=False)
    paragraph_index = Column(Integer, nullable=False)
    text_content = Column(Text, nullable=False)

    page = relationship("Page", back_populates="paragraphs")


class CleanedCsvRecord(Base):
    __tablename__ = 'cleaned_csv_records'

    id = Column(Integer, primary_key=True)
    source_csv = Column(String, nullable=False)
    row_data = Column(JSONB, nullable=False)


# GIN Indexes for fast JSONB querying in PostgreSQL
Index('ix_pages_raw_json', Page.raw_json_content, postgresql_using='gin')
Index('ix_csv_row_data', CleanedCsvRecord.row_data, postgresql_using='gin')


# ==========================================
# BUSINESS RECORDS (TICKETS)
# ==========================================

class Ticket(Base):
    __tablename__ = 'tickets'

    id = Column(Integer, primary_key=True)
    title = Column(String(200), nullable=False)
    customer_name = Column(String(200), nullable=False)
    description = Column(Text, nullable=False)
    status = Column(String(50), nullable=False, default='new')
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)


# ==========================================
# CHAT HISTORY / RAG MEMORY MODELS
# ==========================================

class ChatSession(Base):
    __tablename__ = 'chat_sessions'

    session_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    title = Column(String(255), nullable=False, default='New Chat')
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    messages = relationship("ChatMessage", back_populates="session", cascade="all, delete-orphan")


class ChatMessage(Base):
    __tablename__ = 'chat_messages'

    id = Column(Integer, primary_key=True)
    session_id = Column(UUID(as_uuid=True), ForeignKey('chat_sessions.session_id', ondelete='CASCADE'), nullable=False)
    role = Column(String(50), nullable=False) 
    content = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    session = relationship("ChatSession", back_populates="messages")


# ==========================================
# PYDANTIC REQUEST/RESPONSE SCHEMAS
# ==========================================

class IngestionRequest(BaseModel):
    filename: str = Field(..., min_length=1, description="Target file name sitting inside data-engineering/data/")

    class Config:
        json_schema_extra = {
            "example": {"filename": "production_customer_feeds.csv"}
        }


class TicketCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    customer_name: str = Field(..., min_length=1, max_length=200)
    description: str = Field(..., min_length=1)
    status: str = Field(default="new", max_length=50)


class TicketUpdate(TicketCreate):
    pass