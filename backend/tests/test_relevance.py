"""Tests for relevance and text cleanup utilities."""

import sys
from pathlib import Path

# Add parent directory to path for imports
backend_dir = Path(__file__).parent.parent
sys.path.insert(0, str(backend_dir))

# Use direct imports since we're adding backend_dir to sys.path
import relevance
import text_cleanup

from relevance import (
    build_generation_spec,
    validate_prompt,
    score_prompt,
    detect_personas_in_text,
    normalize_persona_to_single,
)
from text_cleanup import dedupe_consecutive_words, dedupe_comma_phrases, cleanup_prompt


def test_build_spec_dry_cleaning():
    """Test spec building for dry cleaning scenario."""
    message = "Create 5 homeowner testimonials about pickup and delivery dry cleaning"
    spec = build_generation_spec(message)
    
    assert "dry" in spec["topic_keywords"]
    assert "cleaning" in spec["topic_keywords"] or "pickup" in spec["topic_keywords"]
    assert spec["industry_tag"] == "dry_cleaning"
    assert spec["persona_tag"] == "homeowner"
    print("✓ test_build_spec_dry_cleaning passed")


def test_validate_fails_duplicate_personas():
    """Test that validation fails when multiple personas in single prompt."""
    prompt = "A dad, mom, mom standing in a room"
    spec = {"required_phrases": [], "persona_tag": None, "topic_keywords": []}
    
    is_valid, issues = validate_prompt(prompt, spec)
    
    assert not is_valid
    assert any("Multiple personas" in issue for issue in issues)
    print("✓ test_validate_fails_duplicate_personas passed")


def test_cleanup_removes_repeated_words():
    """Test that cleanup removes repeated consecutive words."""
    prompt = "Vertical standing standing in a"
    cleaned = cleanup_prompt(prompt)
    
    assert "standing standing" not in cleaned
    assert "standing" in cleaned
    print("✓ test_cleanup_removes_repeated_words passed")


def test_dedupe_comma_phrases():
    """Test comma phrase deduplication."""
    text = "A mom, dad, dad, happy"
    cleaned = dedupe_comma_phrases(text)
    
    assert cleaned == "A mom, dad, happy"
    print("✓ test_dedupe_comma_phrases passed")


def test_validate_missing_required_phrase():
    """Test that validation catches missing required phrases."""
    prompt = "A young woman speaking about laundry"
    spec = {
        "required_phrases": ["pickup and delivery"],
        "persona_tag": None,
        "topic_keywords": ["laundry"],
    }
    
    is_valid, issues = validate_prompt(prompt, spec)
    
    assert not is_valid
    assert any("required phrases" in issue.lower() for issue in issues)
    print("✓ test_validate_missing_required_phrase passed")


def test_detect_personalities():
    """Test persona detection in text."""
    text = "A young man and young woman standing together"
    personas = detect_personas_in_text(text)
    
    assert "young_man" in personas
    assert "young_woman" in personas
    print("✓ test_detect_personalities passed")


def test_normalize_persona_single():
    """Test normalizing multiple personas to one."""
    text = "A young man and young woman standing together"
    normalized = normalize_persona_to_single(text, "young_man")
    
    # Should have young man present and not have woman
    assert "young man" in normalized.lower()
    print("✓ test_normalize_persona_single passed")


def test_score_good_prompt():
    """Test scoring for good prompt."""
    prompt = "Vertical video. A mom speaking about pickup and delivery dry cleaning service in her kitchen."
    spec = {
        "required_phrases": ["pickup and delivery", "dry cleaning"],
        "persona_tag": "mom",
        "topic_keywords": ["dry", "cleaning", "delivery"],
        "tone_tags": ["friendly"],
    }
    
    score = score_prompt(prompt, spec)
    
    # Should score high because it includes required phrases and persona
    assert score >= 7, f"Expected score >= 7, got {score}"
    print(f"✓ test_score_good_prompt passed (score: {score})")


def test_score_bad_prompt():
    """Test scoring for bad prompt with repeated words."""
    prompt = "A dad dad dad standing in a room room room"
    spec = {
        "required_phrases": ["dry cleaning"],
        "persona_tag": "dad",
        "topic_keywords": ["dry", "cleaning"],
        "tone_tags": ["friendly"],
    }
    
    score = score_prompt(prompt, spec)
    
    # Should score low because of repetition and missing required phrases
    assert score <= 5, f"Expected score <= 5, got {score}"
    print(f"✓ test_score_bad_prompt passed (score: {score})")


if __name__ == "__main__":
    test_build_spec_dry_cleaning()
    test_validate_fails_duplicate_personas()
    test_cleanup_removes_repeated_words()
    test_dedupe_comma_phrases()
    test_validate_missing_required_phrase()
    test_detect_personalities()
    test_normalize_persona_single()
    test_score_good_prompt()
    test_score_bad_prompt()
    
    print("\n✅ All tests passed!")
