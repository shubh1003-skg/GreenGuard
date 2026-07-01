"""
utils/ai_analysis.py
----------------------
Integrates Google's Gemini API to analyze a complaint's uploaded image and:
  1. Detect the most likely category
  2. Generate a draft description
  3. Suggest a priority level (Low / Medium / High)

This module is written to be correct and production-ready, but it requires
a real GEMINI_API_KEY in your .env to actually call the API. Without a key,
analyze_complaint_image() returns a graceful fallback result so the rest of
the app (and the UI flow) keeps working without crashing.

Setup:
  1. Get a key at https://aistudio.google.com/app/apikey
  2. Add GEMINI_API_KEY=your-key to .env
  3. Restart the Flask app
"""

import json
import logging
import google.generativeai as genai
from flask import current_app

logger = logging.getLogger(__name__)

VALID_CATEGORIES = [
    "Illegal Tree Cutting",
    "Garbage Dumping",
    "Pollution",
    "Water Leakage",
    "Road Damage",
    "Injured Animal",
    "Wildlife Threat",
    "Other",
]

VALID_PRIORITIES = ["Low", "Medium", "High"]

_configured = False


def _configure_gemini():
    global _configured
    api_key = current_app.config.get("GEMINI_API_KEY")
    if not api_key:
        return False
    if not _configured:
        genai.configure(api_key=api_key)
        _configured = True
    return True


PROMPT_TEMPLATE = """You are an environmental complaint triage assistant for a civic-tech \
platform called GreenGuard. Analyze the attached image of a reported environmental or \
public issue and respond with ONLY a valid JSON object (no markdown, no backticks, no \
preamble) in exactly this shape:

{{
  "detected_category": "<one of: {categories}>",
  "generated_description": "<a clear, factual, 2-3 sentence description of what the image shows, written as a citizen complaint>",
  "suggested_priority": "<one of: Low, Medium, High>",
  "confidence_note": "<one short sentence explaining your reasoning>"
}}

User-provided context (may be empty): "{user_context}"

Rules:
- detected_category MUST be exactly one of the listed options.
- suggested_priority MUST be exactly one of: Low, Medium, High.
- Base priority on apparent severity/urgency (e.g. an injured animal or active pollution \
discharge is High; minor litter is Low).
- Do not include any text outside the JSON object.
"""


def analyze_complaint_image(image_bytes: bytes, mime_type: str, user_context: str = ""):
    """Sends the image to Gemini for analysis.

    Returns a dict:
    {
        "detected_category": str,
        "generated_description": str,
        "suggested_priority": str,
        "confidence_note": str,
        "ai_available": bool   # False if Gemini wasn't configured / call failed
    }
    """
    fallback = {
        "detected_category": "Other",
        "generated_description": "",
        "suggested_priority": "Medium",
        "confidence_note": "AI analysis unavailable — please fill in the details manually.",
        "ai_available": False,
    }

    if not _configure_gemini():
        logger.warning("GEMINI_API_KEY not set — skipping AI analysis.")
        return fallback

    try:
        model_name = current_app.config.get("GEMINI_MODEL", "gemini-1.5-flash")
        model = genai.GenerativeModel(model_name)

        prompt = PROMPT_TEMPLATE.format(
            categories=", ".join(VALID_CATEGORIES),
            user_context=user_context or "",
        )

        response = model.generate_content(
            [
                {"mime_type": mime_type, "data": image_bytes},
                prompt,
            ],
            generation_config={"temperature": 0.3, "max_output_tokens": 400},
        )

        raw_text = (response.text or "").strip()
        # Strip accidental markdown fences if the model adds them anyway.
        if raw_text.startswith("```"):
            raw_text = raw_text.strip("`")
            raw_text = raw_text.replace("json\n", "", 1).strip()

        data = json.loads(raw_text)

        category = data.get("detected_category", "Other")
        if category not in VALID_CATEGORIES:
            category = "Other"

        priority = data.get("suggested_priority", "Medium")
        if priority not in VALID_PRIORITIES:
            priority = "Medium"

        return {
            "detected_category": category,
            "generated_description": data.get("generated_description", "")[:1000],
            "suggested_priority": priority,
            "confidence_note": data.get("confidence_note", "")[:300],
            "ai_available": True,
        }

    except json.JSONDecodeError as exc:
        logger.error("Gemini returned non-JSON response: %s", exc)
        return fallback
    except Exception as exc:
        logger.error("Gemini analysis failed: %s", exc)
        return fallback
