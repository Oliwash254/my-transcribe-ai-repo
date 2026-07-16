from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, status
from sqlalchemy.orm import Session
from src.infrastructure.database import get_db
from src.infrastructure.models import Project, Upload, TranscriptVersion, User
from src.infrastructure.storage import StorageAdapter
from src.infrastructure.celery_tasks import execute_transcription_task
import json
import os
import uuid

router = APIRouter(prefix="/api/v1", tags=["transcribe-core"])

# 1. Bypassed User Dependency: Corrected to only use standard fields
def get_mock_user(db: Session = Depends(get_db)) -> User:
    # Try to find an existing test user
    test_user = db.query(User).filter(User.email == "testuser@example.com").first()
    if not test_user:
        # If no user exists, create one without the invalid 'is_active' parameter
        test_user = User(
            id=str(uuid.uuid4()),
            email="testuser@example.com",
            hashed_password="mocked_password_placeholder"
        )
        db.add(test_user)
        db.commit()
        db.refresh(test_user)
    return test_user

@router.post("/projects", status_code=status.HTTP_201_CREATED)
def create_project(name: str, current_user: User = Depends(get_mock_user), db: Session = Depends(get_db)):
    project = Project(id=str(uuid.uuid4()), name=name, owner_id=current_user.id)
    db.add(project)
    db.commit()
    db.refresh(project)
    return {"id": project.id, "name": project.name}

@router.post("/projects/{project_id}/upload")
def upload_audio_file(
    project_id: str, 
    file: UploadFile = File(...), 
    current_user: User = Depends(get_mock_user), 
    db: Session = Depends(get_db)
):
    project = db.query(Project).filter(Project.id == project_id, Project.owner_id == current_user.id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    # Secure unique file name generation using UUID patterns
    file_extension = os.path.splitext(file.filename)[1]
    s3_key = f"uploads/{current_user.id}/{uuid.uuid4()}{file_extension}"

    storage = StorageAdapter()
    storage.upload_file(file.file, s3_key)

    upload = Upload(id=str(uuid.uuid4()), project_id=project.id, filename=file.filename, s3_key=s3_key, status="PENDING")
    db.add(upload)
    db.commit()
    db.refresh(upload)

    # Basic baseline fallback rule profile configuration
    sample_profile = {
        "id": "gotranscript-profile",
        "name": "GoTranscript Basic Rules",
        "description": "Standard conversion profiles for strict transcribing guidelines",
        "rules": [
            {
                "id": "r-01",
                "name": "Normalize Slang Expressions",
                "description": "Convert verbal slang representations into grammatically correct text",
                "priority": 100,
                "rule_type": "regex",
                "pattern": r"\bgonna\b",
                "replacement": "going to"
            }
        ]
    }

    # Delegate audio preprocessing and transcript extraction off-thread
    execute_transcription_task.delay(upload.id, json.dumps(sample_profile))

    return {"upload_id": upload.id, "status": upload.status}

@router.get("/projects", status_code=status.HTTP_200_OK)
def list_projects(current_user: User = Depends(get_mock_user), db: Session = Depends(get_db)):
    # Returns all projects owned by our mock user
    projects = db.query(Project).filter(Project.owner_id == current_user.id).all()
    return [
        {
            "id": p.id,
            "name": p.name,
            "status": "completed" if len(p.uploads) > 0 else "pending", 
            "created_at": p.created_at.isoformat() if p.created_at else None
        }
        for p in projects
    ]

@router.get("/uploads/{upload_id}/transcript")
def get_latest_transcript(
    upload_id: str, 
    current_user: User = Depends(get_mock_user), 
    db: Session = Depends(get_db)
):
    upload = db.query(Upload).join(Project).filter(
        Upload.id == upload_id, 
        Project.owner_id == current_user.id
    ).first()
    if not upload:
        raise HTTPException(status_code=404, detail="Upload file not found")

    version = db.query(TranscriptVersion).filter(
        TranscriptVersion.upload_id == upload_id
    ).order_by(TranscriptVersion.version_number.desc()).first()

    if not version:
        return {"status": upload.status, "message": "Transcript extraction in progress."}

    return {
        "status": upload.status,
        "compliance_score": version.compliance_score,
        "content": version.raw_content
    }
