# backend/src/domain/rules.py
from dataclasses import dataclass
from typing import Optional, List, Dict, Any
import re

@dataclass(frozen=True)
class Rule:
    id: str
    name: str
    description: str
    priority: int
    rule_type: str  # "regex", "llm", "dictionary"
    pattern: Optional[str] = None
    replacement: Optional[str] = None
    correction_prompt: Optional[str] = None

    def apply_regex(self, text: str) -> str:
        if self.rule_type != "regex" or not self.pattern:
            return text
        try:
            compiled = re.compile(self.pattern, re.IGNORECASE | re.MULTILINE)
            return compiled.sub(self.replacement or "", text)
        except Exception:
            return text

@dataclass
class TranscriptionProfile:
    id: str
    name: str
    description: str
    rules: List[Rule]

    def sort_rules(self) -> List[Rule]:
        return sorted(self.rules, key=lambda x: x.priority, reverse=True)