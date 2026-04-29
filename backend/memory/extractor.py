"""
Memory Fact Extractor.

Uses LLM to extract durable facts from conversations
and store them in semantic memory.
"""

from __future__ import annotations

import json
import logging

import google.generativeai as genai

from backend.config import settings
from backend.memory.semantic import semantic_memory

logger = logging.getLogger(__name__)

EXTRACTION_PROMPT = """Analyze this conversation and extract any NEW facts about the user worth remembering long-term.
Focus on:
- Personal info (name, location, occupation)
- Preferences (languages, tools, frameworks, styles)
- Technical context (projects, tech stack, experience level)
- Goals and interests

Conversation:
{conversation}

Return a JSON array of extracted facts. If no new facts, return [].
[{{"fact": "...", "category": "personal|preference|technical|goal", "confidence": 0.0-1.0}}]

Respond with ONLY the JSON array."""


def extract_and_store_facts(messages: list[dict]) -> list[dict]:
    """
    Extract facts from conversation messages and store in semantic memory.

    Args:
        messages: Recent conversation messages.

    Returns:
        List of extracted facts.
    """
    if len(messages) < 2:
        return []

    # Build conversation text (last 10 messages)
    conv_text = "\n".join(
        f"{m['role'].upper()}: {m['content']}"
        for m in messages[-10:]
    )

    prompt = EXTRACTION_PROMPT.format(conversation=conv_text)

    try:
        model = genai.GenerativeModel(settings.GEMINI_MODEL)
        response = model.generate_content(
            prompt,
            generation_config=genai.types.GenerationConfig(temperature=0.0, max_output_tokens=1024),
        )

        text = response.text.strip()
        if text.startswith("```"):
            text = text.split("```")[1]
            if text.startswith("json"):
                text = text[4:]
            text = text.strip()

        facts = json.loads(text)
        stored = []

        for fact in facts:
            if fact.get("confidence", 0) >= 0.6:
                fact_id = semantic_memory.add_fact(
                    fact["fact"],
                    category=fact.get("category", "general"),
                    confidence=fact.get("confidence", 0.8),
                )
                stored.append({**fact, "id": fact_id})

        logger.info(f"Extracted {len(stored)} facts from conversation")
        return stored

    except Exception as e:
        logger.error(f"Fact extraction failed: {e}")
        return []
