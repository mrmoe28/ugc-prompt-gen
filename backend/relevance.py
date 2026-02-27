"""Relevance and validation utilities for prompt generation.

This module helps ensure generated prompts:
1. Stay on-topic for the user's request
2. Use personas consistently (one persona per prompt)
3. Include required phrases or keywords
4. Avoid repeated selections and bad outputs
"""

import re
from typing import Optional, Dict, List, Tuple, Set

# Import text cleanup functions
try:
    from text_cleanup import (
        extract_phrases, count_phrase_occurrences, dedupe_consecutive_words
    )
except ImportError:
    from .text_cleanup import (
        extract_phrases, count_phrase_occurrences, dedupe_consecutive_words
    )


# Common persona strings by category
PERSONAS = {
    "mom": ["mom", "mother", "mommy"],
    "dad": ["dad", "father", "daddy"],
    "young_man": ["young man", "young guy", "guy", "male"],
    "young_woman": ["young woman", "young girl", "girl", "female"],
    "middle_aged": ["middle aged", "adult"],
    "working_pro": ["professional", "expert", "specialist"],
    "homeowner": ["homeowner", "homeowner"],
}

# Industry keywords and required phrases (for relevance validation)
INDUSTRY_KEYWORDS = {
    "dry_cleaning": {
        "keywords": ["dry clean", "cleaning", "laundry", "stain", "fabric"],
        "required_phrases": ["pickup", "delivery", "dry cleaning"],
    },
    "home_improvement": {
        "keywords": ["home", "renovation", "furniture", "decor", "room"],
        "required_phrases": ["home", "product"],
    },
    "kitchen": {
        "keywords": ["kitchen", "appliance", "cooking", "food", "meal"],
        "required_phrases": ["kitchen appliance", "cooking"],
    },
    "tech": {
        "keywords": ["tech", "app", "software", "device", "digital"],
        "required_phrases": ["app", "device", "technology"],
    },
}


def build_generation_spec(user_message: str) -> Dict:
    """Extract generation spec from user message.
    
    Returns:
        {
            "topic_keywords": ["dry", "cleaning"],
            "required_phrases": ["dry cleaning", "pickup"],
            "persona_tag": "mom" or None,
            "tone_tags": ["friendly"],
            "industry_tag": "dry_cleaning" or None,
        }
    """
    message_lower = user_message.lower()
    
    # Extract topic keywords (words with 3+ chars that aren't stop words)
    stop_words = {"the", "and", "for", "with", "from", "that", "this", "are", "you", "how", "what", "can", "need"}
    words = re.findall(r'\b\w{3,}\b', message_lower)
    topic_keywords = [w for w in words if w not in stop_words]
    
    # Infer required phrases (longer chunks that appear in message)
    required_phrases = []
    for phrase in ["pickup and delivery", "dry cleaning", "kitchen appliance", 
                   "smart home", "home delivery", "same day"]:
        if phrase in message_lower:
            required_phrases.append(phrase)
    
    # Infer persona
    persona_tag = None
    for tag, variants in PERSONAS.items():
        for variant in variants:
            if variant in message_lower:
                persona_tag = tag
                break
        if persona_tag:
            break
    
    # Infer industry
    industry_tag = None
    for ind, cfg in INDUSTRY_KEYWORDS.items():
        for kw in cfg["keywords"]:
            if kw in message_lower:
                industry_tag = ind
                break
        if industry_tag:
            break
    
    # Infer tone
    tone_tags = []
    if any(w in message_lower for w in ["excited", "amazing", "love", "awesome"]):
        tone_tags.append("excited")
    if any(w in message_lower for w in ["relatable", "real", "authentic", "natural"]):
        tone_tags.append("relatable")
    if any(w in message_lower for w in ["quick", "fast", "easy"]):
        tone_tags.append("quick")
    if not tone_tags:
        tone_tags.append("friendly")
    
    return {
        "topic_keywords": topic_keywords,
        "required_phrases": required_phrases or [" ".join(topic_keywords[:2])] if len(topic_keywords) >= 2 else [],
        "persona_tag": persona_tag,
        "tone_tags": tone_tags,
        "industry_tag": industry_tag,
        "original_message": user_message,
    }


def validate_prompt(prompt_text: str, spec: Dict) -> Tuple[bool, List[str]]:
    """Validate prompt against spec.
    
    Returns:
        (is_valid, list_of_issues)
    """
    issues = []
    prompt_lower = prompt_text.lower()
    
    # Check for conflicting personas (multiple in single prompt)
    persona_counts = {}
    for tag, variants in PERSONAS.items():
        count = 0
        for variant in variants:
            count += count_phrase_occurrences(prompt_text, variant)
        if count > 0:
            persona_counts[tag] = count
    
    # If multiple persona tags present, that's a conflict
    if len(persona_counts) > 1:
        issues.append(f"Multiple personas detected: {list(persona_counts.keys())}")
    
    # Check if expected persona matches spec
    if spec.get("persona_tag") and spec["persona_tag"] not in persona_counts:
        issues.append(f"Persona '{spec['persona_tag']}' not found in prompt")
    
    # Check for required phrases
    missing_phrases = []
    for phrase in spec.get("required_phrases", []):
        if phrase.lower() not in prompt_lower:
            missing_phrases.append(phrase)
    
    if missing_phrases and spec.get("required_phrases"):
        issues.append(f"Missing required phrases: {missing_phrases}")
    
    # Check for topic keywords (should include at least 1-2)
    found_keywords = sum(
        1 for kw in spec.get("topic_keywords", [])
        if kw in prompt_lower
    )
    
    required_kw_count = max(1, len(spec.get("topic_keywords", [])) // 2)
    if found_keywords < required_kw_count:
        issues.append(
            f"Only {found_keywords} of {required_kw_count} expected topic keywords found"
        )
    
    # Check for repeated consecutive words (sign of bad fill)
    if "  " in prompt_text:
        issues.append("Contains excessive whitespace")
    
    deduped = dedupe_consecutive_words(prompt_text)
    if deduped != prompt_text and len(prompt_text) - len(deduped) > 20:
        issues.append("Contains repeated consecutive words/phrases")
    
    is_valid = len(issues) == 0
    return is_valid, issues


def score_prompt(prompt_text: str, spec: Dict) -> int:
    """Score prompt quality 0-10.
    
    Returns:
        Score 0-10
    """
    prompt_lower = prompt_text.lower()
    score = 10
    
    # Check persona consistency
    persona_counts = {}
    for tag, variants in PERSONAS.items():
        count = 0
        for variant in variants:
            count += count_phrase_occurrences(prompt_text, variant)
        if count > 0:
            persona_counts[tag] = count
    
    if len(persona_counts) > 1:
        score -= 3
    if len(persona_counts) == 0:
        score -= 1
    
    # Check for required phrases
    required_found = sum(
        1 for phrase in spec.get("required_phrases", [])
        if phrase.lower() in prompt_lower
    )
    required_total = len(spec.get("required_phrases", []))
    if required_total > 0:
        score -= (required_total - required_found) * 2
    
    # Check for topic keywords
    found_keywords = sum(
        1 for kw in spec.get("topic_keywords", [])
        if kw in prompt_lower
    )
    required_kw_count = max(1, len(spec.get("topic_keywords", [])) // 2)
    if found_keywords < required_kw_count:
        score -= 2
    
    # Deduction for repeated words
    deduped = dedupe_consecutive_words(prompt_text)
    if deduped != prompt_text:
        score -= 1
    
    # Bonus for including tone markers
    tone_found = sum(
        1 for tone in spec.get("tone_tags", [])
        if tone in prompt_lower
    )
    score += tone_found
    
    return max(0, min(10, score))


# Persona detection/normalization
def detect_personas_in_text(text: str) -> Set[str]:
    """Detect all persona tags present in text."""
    detected = set()
    text_lower = text.lower()
    
    for tag, variants in PERSONAS.items():
        for variant in variants:
            if variant in text_lower:
                detected.add(tag)
                break
    
    return detected


def normalize_persona_to_single(text: str, target_persona: Optional[str] = None) -> str:
    """Replace multiple personas with a single one.
    
    If target_persona not specified, keeps the first found.
    """
    detected = detect_personas_in_text(text)
    
    if len(detected) <= 1:
        return text
    
    # If target persona specified, keep that one
    if target_persona and target_persona in detected:
        keep_persona = target_persona
    else:
        # Keep first detected
        keep_persona = list(detected)[0]
    
    result = text
    
    # Replace other personas with the kept one
    keep_variants = PERSONAS.get(keep_persona, [keep_persona])
    keep_text = keep_variants[0]
    
    for tag, variants in PERSONAS.items():
        if tag != keep_persona:
            for variant in variants:
                result = re.sub(
                    r'\b' + re.escape(variant) + r'\b',
                    keep_text,
                    result,
                    flags=re.IGNORECASE
                )
    
    return result
