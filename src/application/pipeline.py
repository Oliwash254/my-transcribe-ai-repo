# backend/src/application/pipeline.py
import logging
from typing import Dict, Any, List
from src.application.rule_engine import RuleEngine
from src.domain.rules import TranscriptionProfile, Rule

logger = logging.getLogger(__name__)

class AIPipeline:
    def __init__(self, audio_adapter, diarization_adapter, stt_adapter, rule_engine: RuleEngine):
        self.audio_adapter = audio_adapter
        self.diarization_adapter = diarization_adapter
        self.stt_adapter = stt_adapter
        self.rule_engine = rule_engine

    def execute(self, file_path: str) -> Dict[str, Any]:
        logger.info("Initializing transcription pipeline.")
        
        # Stage 1: Noise Reduction & Audio Normalization
        clean_audio_path = self.audio_adapter.reduce_noise(file_path)
        
        # Stage 2: Speaker Diarization
        speakers = self.diarization_adapter.diarize(clean_audio_path)
        
        # Stage 3: Speech Recognition
        raw_segments = self.stt_adapter.transcribe(clean_audio_path, speakers)
        
        # Stage 4: Rule Formatting Engine
        formatted_segments = []
        for seg in raw_segments:
            formatted_text = self.rule_engine.process_text(seg["text"])
            formatted_segments.append({
                "start": seg["start"],
                "end": seg["end"],
                "speaker": seg["speaker"],
                "text": formatted_text,
                "confidence": seg.get("confidence", 1.0)
            })
            
        # Stage 5: Structural Quality Assurance Check
        compliance_score = self._calculate_compliance(raw_segments, formatted_segments)
        
        return {
            "segments": formatted_segments,
            "compliance_score": compliance_score
        }

    def _calculate_compliance(self, raw: List[Dict], formatted: List[Dict]) -> float:
        # Evaluate standard formatting rules metrics
        if not raw:
            return 100.0
        violations = 0
        for r, f in zip(raw, formatted):
            # Check for double-space occurrences
            if "  " in f["text"]:
                violations += 1
            # Check for trailing unformatted symbols
            if f["text"].endswith((".", ",", "?", "!")) and not r["text"].endswith((".", ",", "?", "!")):
                pass # valid formatting
        score = max(0.0, 100.0 - (violations * 5.0))
        return score