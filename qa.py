"""Optional follow-up Q&A about the selected hotspot only."""

import json

from ai import prompts
from ai.client import AIUnavailable, ask, has_key


def answer_question(question: str, hotspot_context: dict, history: list) -> str:
    """hotspot_context: facts about the hotspot and city (from ai.tools).
    history: [{"role": "user"|"assistant", "content": str}, ...]"""
    if not has_key():
        return "Q&A needs a GROQ_API_KEY. Add it to the app secrets to use this feature."
    messages = [{"role": "system", "content": prompts.QA_SYSTEM + "\n\nCONTEXT:\n" + json.dumps(hotspot_context)}]
    messages += history[-6:]  # keep the conversation short
    messages.append({"role": "user", "content": question})
    try:
        return (ask(messages).content or "").strip() or "No answer returned."
    except AIUnavailable as e:
        return f"AI is unavailable right now ({e}). Please try again in a minute."
