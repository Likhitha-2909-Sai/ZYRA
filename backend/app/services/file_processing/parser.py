import hashlib
import re
from pathlib import Path
from typing import Any, Dict, List, Tuple

import pymupdf as fitz
import pandas as pd
from docx import Document

ALLOWED_EXTENSIONS = {".csv", ".xls", ".xlsx", ".pdf", ".docx"}

RESPONSE_HINTS = [
    "feedback", "response", "comment", "comments", "answer", "opinion",
    "review", "suggestion", "remarks", "text", "open_ended", "open ended",
]
QUESTION_HINTS = ["question", "prompt", "query", "topic", "section", "q_text"]
NAME_HINTS = ["participant_name", "name", "full_name", "attendee", "student_name", "author"]
EMAIL_HINTS = ["email", "e-mail", "mail", "participant_email"]
ID_HINTS = ["participant_id", "user_id", "attendee_id", "roll", "id"]
LANG_HINTS = ["language", "lang", "locale"]
DATE_HINTS = ["date", "timestamp", "submitted_at", "created_at", "time", "day"]


def compute_file_hash(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def validate_file_extension(filename: str) -> str:
    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise ValueError(
            f"Unsupported file format '{ext}'. Allowed formats: CSV, XLS, XLSX, PDF, DOCX."
        )
    return ext.lstrip(".")


def _clean_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    df = df.dropna(how="all").copy()
    df.columns = [str(c).strip() if str(c).strip() else f"column_{idx + 1}" for idx, c in enumerate(df.columns)]
    # Ensure unique column names
    seen: Dict[str, int] = {}
    unique_cols: List[str] = []
    for col in df.columns:
        if col in seen:
            seen[col] += 1
            unique_cols.append(f"{col}_{seen[col]}")
        else:
            seen[col] = 0
            unique_cols.append(col)
    df.columns = unique_cols
    return df


def _parse_pdf_to_dataframe(file_path: Path) -> pd.DataFrame:
    doc = fitz.open(str(file_path))
    rows: List[Dict[str, str]] = []
    current_question = "General Feedback"

    for page in doc:
        text = page.get_text("text") or ""
        for raw_line in text.splitlines():
            line = raw_line.strip()
            if not line:
                continue
            if line.endswith("?") and len(line) < 220:
                current_question = line
                continue
            # Support "Question | Response" or "Q: ... A: ..."
            if "|" in line:
                parts = [p.strip() for p in line.split("|", 1)]
                if len(parts) == 2 and parts[1]:
                    rows.append({"question": parts[0], "response": parts[1]})
                    continue
            qa_match = re.match(r"^(?:Q|Question)\s*:\s*(.+?)\s+(?:A|Answer|Response|Feedback)\s*:\s*(.+)$", line, re.I)
            if qa_match:
                rows.append({"question": qa_match.group(1).strip(), "response": qa_match.group(2).strip()})
                continue
            # Strip bullet markers or numbering
            cleaned = re.sub(r"^(?:[-•*]|\d+[.)])\s*", "", line).strip()
            if len(cleaned) >= 4:
                rows.append({"question": current_question, "response": cleaned})

    doc.close()
    if not rows:
        return pd.DataFrame(columns=["question", "response"])
    return pd.DataFrame(rows)


def _parse_docx_to_dataframe(file_path: Path) -> pd.DataFrame:
    doc = Document(str(file_path))
    rows: List[Dict[str, str]] = []

    # Prefer structured tables if present
    for table in doc.tables:
        if len(table.rows) >= 2:
            headers = [cell.text.strip() or f"col_{i+1}" for i, cell in enumerate(table.rows[0].cells)]
            for r in table.rows[1:]:
                vals = [cell.text.strip() for cell in r.cells]
                if any(vals):
                    rows.append({headers[i]: vals[i] if i < len(vals) else "" for i in range(len(headers))})
            if rows:
                return _clean_dataframe(pd.DataFrame(rows))

    current_question = "General Feedback"
    for para in doc.paragraphs:
        line = para.text.strip()
        if not line:
            continue
        if line.endswith("?") and len(line) < 220:
            current_question = line
            continue
        cleaned = re.sub(r"^(?:[-•*]|\d+[.)])\s*", "", line).strip()
        if len(cleaned) >= 4:
            rows.append({"question": current_question, "response": cleaned})

    if not rows:
        return pd.DataFrame(columns=["question", "response"])
    return pd.DataFrame(rows)


def load_feedback_dataframe(
    file_path: Path,
    file_type: str,
    preview_limit: int | None = None,
) -> pd.DataFrame:
    ft = file_type.lower()
    if ft == "csv":
        read_kw: Dict[str, Any] = {"low_memory": False}
        if preview_limit and preview_limit > 0:
            read_kw["nrows"] = preview_limit
        try:
            df = pd.read_csv(file_path, encoding="utf-8", **read_kw)
        except UnicodeDecodeError:
            df = pd.read_csv(file_path, encoding="latin-1", **read_kw)
        return _clean_dataframe(df)
    if ft in {"xls", "xlsx"}:
        read_kw = {}
        if preview_limit and preview_limit > 0:
            read_kw["nrows"] = preview_limit
        df = pd.read_excel(file_path, **read_kw)
        return _clean_dataframe(df)
    if ft == "pdf":
        return _clean_dataframe(_parse_pdf_to_dataframe(file_path))
    if ft == "docx":
        return _clean_dataframe(_parse_docx_to_dataframe(file_path))
    raise ValueError(f"Unsupported file type: {file_type}")


def _match_column(columns: List[str], hints: List[str]) -> str | None:
    lowered = {c: c.lower().strip() for c in columns}
    for hint in hints:
        for col, low in lowered.items():
            if low == hint:
                return col
    for hint in hints:
        for col, low in lowered.items():
            if hint in low:
                return col
    return None


def suggest_column_mapping(df: pd.DataFrame) -> Tuple[Dict[str, Any], bool]:
    columns = list(df.columns)
    response_col = _match_column(columns, RESPONSE_HINTS)
    question_col = _match_column(columns, QUESTION_HINTS)
    name_col = _match_column(columns, NAME_HINTS)
    email_col = _match_column(columns, EMAIL_HINTS)
    id_col = _match_column(columns, ID_HINTS)
    lang_col = _match_column(columns, LANG_HINTS)
    date_col = _match_column(columns, DATE_HINTS)

    ambiguous = False
    if not response_col:
        ambiguous = True
        # Heuristic: pick the column with highest average string length that isn't email/id/date
        excluded = {c for c in [email_col, id_col, date_col, lang_col] if c}
        best_col = None
        best_len = -1.0
        for col in columns:
            if col in excluded:
                continue
            series = df[col].head(500).dropna().astype(str)
            if series.empty:
                continue
            avg_len = float(series.str.len().mean())
            if avg_len > best_len:
                best_len = avg_len
                best_col = col
        response_col = best_col or (columns[0] if columns else "")

    mapping = {
        "response_column": response_col,
        "question_column": question_col,
        "participant_name_column": name_col,
        "participant_email_column": email_col,
        "participant_id_column": id_col,
        "language_column": lang_col,
        "date_column": date_col,
        "deduplicate_exact": True,
    }
    return mapping, ambiguous


def dataframe_preview(df: pd.DataFrame, limit: int = 12) -> List[Dict[str, Any]]:
    preview_df = df.head(limit).fillna("")
    records = preview_df.to_dict(orient="records")
    sanitized: List[Dict[str, Any]] = []
    for row in records:
        sanitized.append({str(k): ("" if v is None else str(v)) for k, v in row.items()})
    return sanitized
