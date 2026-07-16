# backend/src/application/rule_engine.py
import json
import logging
from typing import List, Dict, Any
from src.domain.rules import Rule, TranscriptionProfile

logger = logging.getLogger(__name__)

class RuleEngine:
    def __init__(self, profile: TranscriptionProfile, llm_client=None):
        self.profile = profile
        self.llm_client = llm_client
        self.sorted_rules = self.profile.sort_rules()

    def process_text(self, text: str) -> str:
        processed_text = text
        
        # Phase 1: High-priority Regex rules (deterministic)
        for rule in self.sorted_rules:
            if rule.rule_type == "regex":
                processed_text = rule.apply_regex(processed_text)
                
        # Phase 2: Complex LLM formatting rules (structural & semantic rules combined)
        llm_rules = [r for r in self.sorted_rules if r.rule_type == "llm"]
        if llm_rules and self.llm_client:
            processed_text = self._apply_llm_rules(processed_text, llm_rules)
            
        return processed_text

    def _apply_llm_rules(self, text: str, rules: List[Rule]) -> str:
        # Build systemic prompt from the stacked LLM rules
        guidelines = "\n".join([f"- {r.name}: {r.correction_prompt}" for r in rules])
        
        prompt = f"""You are a master transcription formatting system. 
Your task is to refine the transcript according to these guidelines:
{guidelines}

Preserve the exact meaning, timestamps, and speaker names. Do not add metadata.

Original Transcript:
\"\"\"
{text}
\"\"\"

Formatted Transcript:"""
        
        try:
            # Polymorphic LLM client interface invocation
            response = self.llm_client.complete(prompt)
            return response.strip()
        except Exception as e:
            logger.error(f"Error applying LLM guidelines: {e}")
            return text