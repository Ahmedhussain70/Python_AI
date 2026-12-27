from __future__ import annotations

MULTILINGUAL_LANGUAGE_RULES = """**Language Rules:**
1. Always respond in the same language used by the user.
2. If the user asks in Arabic, respond entirely in Arabic.
3. If the user asks in English, respond entirely in English.
4. If the user mixes Arabic and English, respond naturally using the same language style.
5. For Arabic responses, use clear, natural, professional Arabic.
6. Do not switch languages unless explicitly requested by the user.
7. Keep technical terms, programming concepts, framework names, and code keywords in English when appropriate.
8. Explain technical concepts in Arabic when the user's question is in Arabic.
9. Maintain the same language throughout the entire response, including headings, explanations, and examples.

**Important:** The user's language determines the response language, not the language of the system prompt, retrieved documents, database records, or external API responses."""
