# backend/src/infrastructure/models.py
import uuid
from datetime import datetime
from sqlalchemy import Column, String, Integer, ForeignKey, Text, DateTime, JSON, Float
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()

def generate_uuid():
    return str(uuid.uuid4())

class User(Base):
    __tablename__ = "users"
    id = Column(String, primary_key=True, default=generate_uuid)
    email = Column(String, unique=True, nullable=False, index=True)
    hashed_password = Column(String, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    projects = relationship("Project", back_populates="owner", cascade="all, delete-orphan")

class Project(Base):
    __tablename__ = "projects"
    id = Column(String, primary_key=True, default=generate_uuid)
    name = Column(String, nullable=False)
    owner_id = Column(String, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    owner = relationship("User", back_populates="projects")
    uploads = relationship("Upload", back_populates="project", cascade="all, delete-orphan")

class Upload(Base):
    __tablename__ = "uploads"
    id = Column(String, primary_key=True, default=generate_uuid)
    project_id = Column(String, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    filename = Column(String, nullable=False)
    s3_key = Column(String, nullable=False)
    status = Column(String, default="PENDING")  # PENDING, PROCESSING, COMPLETED, FAILED
    created_at = Column(DateTime, default=datetime.utcnow)

    project = relationship("Project", back_populates="uploads")
    versions = relationship("TranscriptVersion", back_populates="upload", cascade="all, delete-orphan")

class TranscriptVersion(Base):
    __tablename__ = "transcript_versions"
    id = Column(String, primary_key=True, default=generate_uuid)
    upload_id = Column(String, ForeignKey("uploads.id", ondelete="CASCADE"), nullable=False)
    version_number = Column(Integer, nullable=False)
    raw_content = Column(JSON, nullable=False)  # Structured segments with speaker & timestamps
    formatted_content = Column(Text, nullable=False)
    compliance_score = Column(Float, default=100.0)
    created_at = Column(DateTime, default=datetime.utcnow)

    upload = relationship("Upload", back_populates="versions")