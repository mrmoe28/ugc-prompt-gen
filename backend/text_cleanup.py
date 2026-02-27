"""Text cleanup utilities to remove repetition and normalize prompts."""

import re
from typing import List


def _normalize_phrase_key(text: str) -> str:
    """Build a loose comparison key for phrase de-duplication."""
    key = text.lower().strip()
    key = re.sub(r"^[\"'(\[]+|[\"')\].,!?;:]+$", "", key)
    key = re.sub(r"^(a|an|the)\s+", "", key)
    key = re.sub(r"\s+", " ", key)
    return key


def dedupe_consecutive_words(text: str) -> str:
    """Remove consecutive duplicate words, keeping first occurrence.
    
    Example:
        "A young man, young man, dad" -> "A young man, dad"
        "happy happy excited" -> "happy excited"
    """
    words = text.split()
    result = []
    prev = None
    
    for word in words:
        # Compare lowercase, but preserve original case
        cleaned = re.sub(r"^[\"'(\[]+|[\"')\].,!?;:]+$", "", word.lower())
        if cleaned != prev:
            result.append(word)
            prev = cleaned
    
    return " ".join(result)


def dedupe_comma_phrases(text: str) -> str:
    """Remove consecutive duplicate phrases in comma-separated lists.
    
    Example:
        "A mom, dad, dad" -> "A mom, dad"
        "happy, excited, happy" -> "happy, excited"
    """
    # Split by comma and clean
    parts = [p.strip() for p in text.split(",")]
    
    result = []
    prev = None
    
    for part in parts:
        part_key = _normalize_phrase_key(part)
        if part_key and part_key != prev:
            result.append(part)
            prev = part_key
    
    return ", ".join(result)


def normalize_whitespace(text: str) -> str:
    """Normalize whitespace: collapse multiple spaces, trim."""
    # Collapse multiple spaces
    text = re.sub(r" +", " ", text)
    # Trim
    text = text.strip()
    return text


def cleanup_prompt(text: str) -> str:
    """Full cleanup: dedupe, normalize whitespace."""
    text = dedupe_consecutive_words(text)
    text = dedupe_comma_phrases(text)
    text = normalize_whitespace(text)
    return text


def extract_phrases(text: str) -> List[str]:
    """Extract key phrases from text (comma/period separated)."""
    # Split by comma or period, keep case
    phrases = re.split(r'[,.]', text)
    return [p.strip() for p in phrases if p.strip()]


def count_phrase_occurrences(text: str, phrase: str) -> int:
    """Count occurrences of phrase (case-insensitive)."""
    pattern = re.escape(phrase)
    matches = re.findall(pattern, text, re.IGNORECASE)
    return len(matches)
