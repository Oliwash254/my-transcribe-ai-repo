import os
import sys
import json
import shutil
import re
from celery import Celery
import whisper
import imageio_ffmpeg
from src.infrastructure.database import SessionLocal
from src.infrastructure.models import Upload, TranscriptVersion
from src.infrastructure.storage import StorageAdapter

# 1. Platform-safe FFmpeg dynamic copy & rename helper
try:
    raw_ffmpeg_path = imageio_ffmpeg.get_ffmpeg_exe()
    local_bin_dir = os.path.abspath("ffmpeg_bin")
    os.makedirs(local_bin_dir, exist_ok=True)
    standard_ffmpeg_path = os.path.join(local_bin_dir, "ffmpeg.exe")
    
    if not os.path.exists(standard_ffmpeg_path):
        print(f"[Engine Setup] Copying and standardizing FFmpeg to: {standard_ffmpeg_path}")
        shutil.copy(raw_ffmpeg_path, standard_ffmpeg_path)
    
    os.environ["PATH"] = local_bin_dir + os.pathsep + os.environ["PATH"]
    print(f"[Engine Setup] Successfully bound standardized FFmpeg from: {standard_ffmpeg_path}")
except Exception as e:
    print(f"[Engine Setup] Warning: Could not standardize FFmpeg binary: {e}")

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")

celery_app = Celery(
    "transcribe_tasks",
    broker=REDIS_URL,
    backend=REDIS_URL
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
)

_WHISPER_MODEL = None

def get_whisper_model():
    global _WHISPER_MODEL
    if _WHISPER_MODEL is None:
        print("[Whisper AI] Loading 'base' engine model weights into memory...")
        _WHISPER_MODEL = whisper.load_model("base")
    return _WHISPER_MODEL

def apply_gotranscript_clean_verbatim(text: str) -> str:
    """
    Inasafisha maandishi kulingana na miongozo ya Matamshi Masafi ya GoTranscript.
    """
    if not text:
        return text
        
    # 1. Badilisha "ehnhe", "dah", "mm" kuwa "Ndio"
    text = re.sub(r'\b(ehnhe|dah|mm)\b', 'Ndio', text, flags=re.IGNORECASE)
    
    # 2. Ondoa maneno ya kujaza (Fillers) kama vile um, uh, ati, kwani
    fillers = [r'\bum\b', r'\buh\b', r'\bati\b', r'\bkwani\b']
    for filler in fillers:
        text = re.sub(filler, '', text, flags=re.IGNORECASE)
        
    # 3. Rekebisha alama za mshangao (!) kuwa vitone (.) kulingana na sheria za GoTranscript
    text = text.replace('!', '.')
    
    # 4. Safisha mabano yote ya matukio ya sauti yawe kwa herufi ndogo na mabano ya mraba []
    # Mfano: [Simu] au [Kicheko] inakuwa [simu], [kicheko]
    text = re.sub(r'\[([A-Za-z]+)\]', lambda m: f"[{m.group(1).lower()}]", text)
    
    # 5. Ondoa nafasi zilizozidi zilizosababishwa na usafishaji
    text = re.sub(r'\s+', ' ', text).strip()
    
    # Hakikisha sentensi inaishia na kitone kama ilivyo kwenye mwongozo
    if text and not text.endswith('.') and not text.endswith('--'):
        text += '.'
        
    return text

@celery_app.task(name="src.infrastructure.celery_tasks.execute_transcription_task")
def execute_transcription_task(upload_id: str, profile_json: str):
    db = SessionLocal()
    try:
        # 1. Update system state to processing
        upload = db.query(Upload).filter(Upload.id == upload_id).first()
        if not upload:
            return f"Upload {upload_id} not found"
        
        upload.status = "processing"
        db.commit()

        # 2. Grab the physical file location using our Storage Adapter
        storage = StorageAdapter()
        local_audio_path = storage.get_file_path(upload.s3_key)
        
        if not os.path.exists(local_audio_path):
            raise FileNotFoundError(f"Audio file target not found on storage vector at: {local_audio_path}")

        # 3. Fire up the local AI Inference Model and run live transcription
        print(f"[Whisper AI] Commencing transcription analysis on target: {local_audio_path}")
        model = get_whisper_model()
        
        result = model.transcribe(local_audio_path, language="sw")
        raw_text = result.get("text", "").strip()
        print(f"[Whisper AI] Raw Audio Extraction Text output: {raw_text}")

        # 4. Tenda kazi kulingana na Miongozo ya GoTranscript
        # Tunafanya usafishaji wa Matamshi Masafi (Clean Verbatim) kama mfumo chaguo-msingi
        formatted_text = apply_gotranscript_clean_verbatim(raw_text)

        # 5. Update database
        new_version = TranscriptVersion(
            id=os.urandom(16).hex(),
            upload_id=upload_id,
            version_number=1,
            raw_content=raw_text,
            formatted_content=formatted_text,
            compliance_score=100.0
        )
        db.add(new_version)
        
        upload.status = "completed"
        db.commit()
        return f"Successfully processed and transcribed audio upload {upload_id} with GoTranscript rules"

    except Exception as e:
        db.rollback()
        print(f"[Pipeline Failure] Error during AI transcription routine: {str(e)}")
        if upload:
            upload.status = "failed"
            db.commit()
        return f"Task failed: {str(e)}"
    finally:
        db.close()