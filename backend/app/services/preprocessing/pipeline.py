import re
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd
from langdetect import DetectorFactory, LangDetectException, detect

DetectorFactory.seed = 42

SUPPORTED_LANGUAGES: Dict[str, str] = {
    "en": "English",
    "te": "Telugu",
    "hi": "Hindi",
    "ta": "Tamil",
    "kn": "Kannada",
    "ml": "Malayalam",
    "mixed": "Mixed Language",
}

# Unicode block ranges for Indian scripts so short phrases and code-mixed texts are detected reliably
SCRIPT_RANGES: List[Tuple[str, int, int]] = [
    ("te", 0x0C00, 0x0C7F),  # Telugu
    ("hi", 0x0900, 0x097F),  # Devanagari (Hindi)
    ("ta", 0x0B80, 0x0BFF),  # Tamil
    ("kn", 0x0C80, 0x0CFF),  # Kannada
    ("ml", 0x0D00, 0x0D7F),  # Malayalam
]

MISSING_TOKENS = {"", "na", "n/a", "none", "null", "nan", "-", "--", ".", "nil", "nothing"}


def normalize_whitespace(text: str) -> str:
    text = text.replace("\r\n", " ").replace("\n", " ").replace("\t", " ")
    return re.sub(r"\s+", " ", text).strip()


def normalize_for_dedup(text: str) -> str:
    return re.sub(r"[^\w\s]", "", text.lower()).strip()


def detect_language(text: str, explicit_lang: Optional[str] = None) -> str:
    if explicit_lang:
        low = explicit_lang.strip().lower()
        for code, name in SUPPORTED_LANGUAGES.items():
            if low == code or low == name.lower():
                return code

    script_counts: Dict[str, int] = {}
    latin_count = 0
    for ch in text:
        cp = ord(ch)
        if (65 <= cp <= 90) or (97 <= cp <= 122):
            latin_count += 1
            continue
        for code, start, end in SCRIPT_RANGES:
            if start <= cp <= end:
                script_counts[code] = script_counts.get(code, 0) + 1
                break

    total_indic = sum(script_counts.values())
    if total_indic > 0:
        dominant_indic = max(script_counts.items(), key=lambda x: x[1])[0]
        if latin_count > 10 and total_indic >= 4:
            return "mixed"
        if len(script_counts) > 1 and sorted(script_counts.values(), reverse=True)[1] >= 4:
            return "mixed"
        return dominant_indic

    if len(text) < 12:
        return "en"

    # Fast path for large datasets: pure ASCII English text skips slow langdetect unless non-ASCII exists
    if text.isascii():
        return "en"

    try:
        lang = detect(text)
        if lang in SUPPORTED_LANGUAGES:
            return lang
        return "en"
    except LangDetectException:
        return "en"


def parse_optional_date(val: Any) -> Optional[datetime]:
    if val is None or (isinstance(val, float) and pd.isna(val)):
        return None
    s = str(val).strip()
    if not s:
        return None
    try:
        ts = pd.to_datetime(s, errors="coerce")
        if pd.isna(ts):
            return None
        return ts.to_pydatetime()
    except Exception:
        return None


@dataclass
class PreprocessedRecord:
    question: str
    original_response: str
    normalized_response: str
    participant_id: Optional[str]
    participant_name: Optional[str]
    participant_email: Optional[str]
    language: str
    is_duplicate: bool
    is_valid: bool
    response_date: Optional[datetime]


def preprocess_dataframe(df: pd.DataFrame, mapping: Dict[str, Any]) -> Tuple[List[PreprocessedRecord], Dict[str, int]]:
    resp_col = mapping["response_column"]
    q_col = mapping.get("question_column")
    name_col = mapping.get("participant_name_column")
    email_col = mapping.get("participant_email_column")
    id_col = mapping.get("participant_id_column")
    lang_col = mapping.get("language_column")
    date_col = mapping.get("date_column")
    dedup_exact = bool(mapping.get("deduplicate_exact", True))

    if resp_col not in df.columns:
        raise ValueError(f"Selected response column '{resp_col}' was not found in the uploaded file.")

    n = len(df)
    resp_vals = df[resp_col].tolist()
    q_vals = df[q_col].tolist() if (q_col and q_col in df.columns) else [None] * n
    name_vals = df[name_col].tolist() if (name_col and name_col in df.columns) else [None] * n
    email_vals = df[email_col].tolist() if (email_col and email_col in df.columns) else [None] * n
    id_vals = df[id_col].tolist() if (id_col and id_col in df.columns) else [None] * n
    lang_vals = df[lang_col].tolist() if (lang_col and lang_col in df.columns) else [None] * n
    date_vals = df[date_col].tolist() if (date_col and date_col in df.columns) else [None] * n

    records: List[PreprocessedRecord] = []
    seen_keys = set()
    stats = {"row_count": n, "valid_count": 0, "invalid_count": 0, "duplicate_count": 0}
    num_re = re.compile(r"[\d.,/\-\s]+")

    for raw_resp, raw_q, raw_name, raw_email, raw_id, raw_lang, raw_date in zip(
        resp_vals, q_vals, name_vals, email_vals, id_vals, lang_vals, date_vals
    ):
        if raw_resp is None or (isinstance(raw_resp, float) and pd.isna(raw_resp)):
            stats["invalid_count"] += 1
            continue

        original_response = str(raw_resp).strip()
        normalized = normalize_whitespace(original_response)
        question = "General Feedback"
        if raw_q is not None and not (isinstance(raw_q, float) and pd.isna(raw_q)):
            q_str = normalize_whitespace(str(raw_q))
            if q_str:
                question = q_str

        if not normalized or normalized.lower() in MISSING_TOKENS or len(normalized) < 2:
            stats["invalid_count"] += 1
            records.append(
                PreprocessedRecord(
                    question=question,
                    original_response=original_response or "[Empty]",
                    normalized_response="",
                    participant_id=None,
                    participant_name=None,
                    participant_email=None,
                    language="en",
                    is_duplicate=False,
                    is_valid=False,
                    response_date=None,
                )
            )
            continue

        # Reject purely numeric responses (this platform is exclusively for open-ended textual feedback)
        if num_re.fullmatch(normalized):
            stats["invalid_count"] += 1
            records.append(
                PreprocessedRecord(
                    question=question,
                    original_response=original_response,
                    normalized_response=normalized,
                    participant_id=None,
                    participant_name=None,
                    participant_email=None,
                    language="en",
                    is_duplicate=False,
                    is_valid=False,
                    response_date=None,
                )
            )
            continue

        explicit_lang = None
        if raw_lang is not None and not (isinstance(raw_lang, float) and pd.isna(raw_lang)):
            explicit_lang = str(raw_lang)

        lang = detect_language(normalized, explicit_lang)

        dedup_key = f"{question.lower()}::{normalize_for_dedup(normalized)}"
        is_dup = False
        if dedup_exact and dedup_key in seen_keys:
            is_dup = True
            stats["duplicate_count"] += 1
        else:
            seen_keys.add(dedup_key)

        p_name = str(raw_name).strip() if (raw_name is not None and not (isinstance(raw_name, float) and pd.isna(raw_name))) else None
        p_email = str(raw_email).strip() if (raw_email is not None and not (isinstance(raw_email, float) and pd.isna(raw_email))) else None
        p_id = str(raw_id).strip() if (raw_id is not None and not (isinstance(raw_id, float) and pd.isna(raw_id))) else None
        r_date = parse_optional_date(raw_date) if raw_date is not None else None

        is_valid = not is_dup
        if is_valid:
            stats["valid_count"] += 1

        records.append(
            PreprocessedRecord(
                question=question,
                original_response=original_response,
                normalized_response=normalized,
                participant_id=p_id,
                participant_name=p_name,
                participant_email=p_email,
                language=lang,
                is_duplicate=is_dup,
                is_valid=is_valid,
                response_date=r_date,
            )
        )

    return records, stats
