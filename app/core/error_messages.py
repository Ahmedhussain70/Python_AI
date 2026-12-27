from __future__ import annotations

import re
from typing import Literal

LanguageCode = Literal["en", "ar"]

_ARABIC_CHAR_RE = re.compile(r"[\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF]")
_LATIN_CHAR_RE = re.compile(r"[A-Za-z]")

_USER_ERROR_MESSAGES: dict[str, dict[LanguageCode, str]] = {
    "upstream_timeout": {
        "en": "The external service timed out while processing your request. Please try again.",
        "ar": "انتهت مهلة الاتصال بالخدمة الخارجية أثناء معالجة طلبك. يرجى المحاولة مرة أخرى.",
    },
    "upstream_unavailable": {
        "en": "The external service is currently unavailable. Please try again later.",
        "ar": "الخدمة الخارجية غير متاحة حالياً. يرجى المحاولة مرة أخرى لاحقاً.",
    },
    "upstream_network_error": {
        "en": "A network error occurred while communicating with the external service.",
        "ar": "حدث خطأ في الشبكة أثناء الاتصال بالخدمة الخارجية.",
    },
    "upstream_retry_failed": {
        "en": "The request to the external service failed after multiple retry attempts.",
        "ar": "فشل الطلب إلى الخدمة الخارجية بعد عدة محاولات لإعادة الإرسال.",
    },
    "upstream_invalid_json": {
        "en": "Received an invalid response from the external service.",
        "ar": "تم استلام استجابة غير صالحة من الخدمة الخارجية.",
    },
    "upstream_http_error": {
        "en": "The external service returned an error response (HTTP {status_code}).",
        "ar": "أرجعت الخدمة الخارجية استجابة خطأ (HTTP {status_code}).",
    },
    "question_processing_failed": {
        "en": "Question processing failed. Please try again later.",
        "ar": "فشلت معالجة السؤال. يرجى المحاولة مرة أخرى لاحقاً.",
    },
    "gemini_not_configured": {
        "en": "AI question processing (Gemini) is not configured yet (GEMINI_API_KEY is empty). Use the GET /api/v1/ai/* endpoints to retrieve data from the .NET API.",
        "ar": "معالجة الأسئلة بالذكاء الاصطناعي (Gemini) غير مهيأة بعد (مفتاح GEMINI_API_KEY فارغ). استخدم نقاط النهاية GET /api/v1/ai/* لاسترجاع البيانات.",
    },
    "claude_not_configured": {
        "en": "AI question processing (Claude) is not configured yet (ANTHROPIC_API_KEY is empty). Use the GET /api/v1/accounting/* endpoints to retrieve data from the .NET API.",
        "ar": "معالجة الأسئلة بالذكاء الاصطناعي (Claude) غير مهيأة بعد (مفتاح ANTHROPIC_API_KEY فارغ). استخدم نقاط النهاية GET /api/v1/accounting/* لاسترجاع البيانات.",
    },
    "unsupported_ai_provider": {
        "en": "Unsupported AI provider configured. Expected 'gemini' or 'claude'.",
        "ar": "مزود الذكاء الاصطناعي المهيأ غير مدعوم. المتوقع 'gemini' أو 'claude'.",
    },
}


def normalize_language(language: str | None) -> LanguageCode:
    """Normalize a language code to 'ar' or 'en' (defaults to 'en')."""
    if isinstance(language, str) and language.strip().lower().startswith("ar"):
        return "ar"
    return "en"


def detect_language_from_text(
    text: str | None,
    *,
    fallback_text: str | None = None,
) -> LanguageCode:
    """Detect user prompt language ('ar' or 'en', default 'en')."""
    for candidate in (text or "", fallback_text or ""):
        ar_count = len(_ARABIC_CHAR_RE.findall(candidate))
        en_count = len(_LATIN_CHAR_RE.findall(candidate))
        if ar_count == 0 and en_count == 0:
            continue
        return "ar" if ar_count >= en_count else "en"
    return "en"


def get_user_error_message(
    error_key: str,
    language: str | None = "en",
    **format_kwargs: object,
) -> str:
    """Return a safe, localized user-facing error message without internal details."""
    lang = normalize_language(language)
    entry = _USER_ERROR_MESSAGES.get(error_key)
    if not entry:
        return (
            "An unexpected error occurred while processing your request."
            if lang == "en"
            else "حدث خطأ غير متوقع أثناء معالجة طلبك."
        )
    template = entry.get(lang) or entry["en"]
    return template.format(**format_kwargs) if format_kwargs else template
