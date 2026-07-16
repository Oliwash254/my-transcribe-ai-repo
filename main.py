# backend/main.py
from fastapi import FastAPI, Depends, HTTPException, status, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List, Dict, Any
import os

from src.infrastructure.database import get_db, engine
from src.infrastructure.models import Base, Project, Upload, TranscriptVersion
from src.domain.rules import TranscriptionProfile, Rule
from src.application.rule_engine import RuleEngine

# Import the core API router containing project/upload endpoints
from src.presentation.api_v1 import router as api_router

# Initializing local database schemas dynamically on load
Base.metadata.create_all(bind=engine)

app = FastAPI(title="TRANSCRIBE AI", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register the routes from src/presentation/api_v1.py
app.include_router(api_router)

class RuleSchema(BaseModel):
    id: str
    name: str
    description: str
    priority: int
    rule_type: str
    pattern: str | None = None
    replacement: str | None = None
    correction_prompt: str | None = None

class ProfilePayload(BaseModel):
    id: str
    name: str
    description: str
    rules: List[RuleSchema]

# Mock rules storage engine for presentation demonstration
ACTIVE_PROFILES: Dict[str, TranscriptionProfile] = {}

@app.post("/api/v1/profiles", status_code=status.HTTP_201_CREATED)
def create_profile(payload: ProfilePayload):
    rules = [
        Rule(
            id=r.id,
            name=r.name,
            description=r.description,
            priority=r.priority,
            rule_type=r.rule_type,
            pattern=r.pattern,
            replacement=r.replacement,
            correction_prompt=r.correction_prompt
        ) for r in payload.rules
    ]
    profile = TranscriptionProfile(id=payload.id, name=payload.name, description=payload.description, rules=rules)
    ACTIVE_PROFILES[payload.id] = profile
    return {"message": "Transcription Profile configured successfully", "profile_id": payload.id}

@app.post("/api/v1/transcribe/preview")
def preview_transcription(text: str, profile_id: str):
    if profile_id not in ACTIVE_PROFILES:
        raise HTTPException(status_code=404, detail="Requested transcription profile not found")
    
    profile = ACTIVE_PROFILES[profile_id]
    engine = RuleEngine(profile=profile)
    result = engine.process_text(text)
    return {"original": text, "formatted": result}

@app.get("/healthz")
def health_check():
    return {"status": "healthy", "service": "transcribe-ai-backend"}
