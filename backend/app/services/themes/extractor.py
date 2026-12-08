import json
import logging
import re
from collections import Counter
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from sklearn.cluster import KMeans, MiniBatchKMeans
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS, TfidfVectorizer
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import normalize

from app.services.llm_client import LLMClient

logger = logging.getLogger(__name__)

CUSTOM_STOPWORDS = set(ENGLISH_STOP_WORDS) | {
    "workshop", "session", "sessions", "event", "training", "program", "good",
    "great", "nice", "very", "really", "also", "like", "just", "would", "could",
    "make", "made", "much", "more", "well", "overall", "please", "thank", "thanks",
}


def compute_semantic_embeddings(texts: List[str], llm: Optional[LLMClient] = None) -> np.ndarray:
    """
    Computes L2-normalized semantic embeddings for feedback texts.
    Uses the configured API embedding model if available, otherwise uses
    a hybrid word+char-ngram TF-IDF + TruncatedSVD semantic representation.
    """
    if not texts:
        return np.zeros((0, 1))

    if llm is not None and len(texts) <= 1500 and hasattr(llm, "create_embeddings"):
        api_embs = llm.create_embeddings(texts)
        if api_embs and len(api_embs) == len(texts):
            arr = np.asarray(api_embs, dtype=np.float32)
            return normalize(arr)

    n_samples = len(texts)
    word_vec = TfidfVectorizer(
        ngram_range=(1, 2),
        min_df=2 if n_samples > 2000 else 1,
        max_features=1200 if n_samples > 2000 else 1500,
        stop_words="english",
        sublinear_tf=True,
    )
    char_vec = TfidfVectorizer(
        analyzer="char_wb",
        ngram_range=(3, 5),
        min_df=2 if n_samples > 2000 else 1,
        max_features=800 if n_samples > 2000 else 1500,
        sublinear_tf=True,
    )

    from scipy.sparse import hstack

    # For 10,000 - 100,000+ rows, fit fast word n-grams & SVD on stratified sample then transform all rows in < 3s
    if n_samples > 8000:
        step = max(1, n_samples // 8000)
        fit_texts = texts[::step][:8000]
        fast_vec = TfidfVectorizer(
            ngram_range=(1, 2),
            min_df=3,
            max_features=1200,
            stop_words="english",
            sublinear_tf=True,
        )
        try:
            fit_mat = fast_vec.fit_transform(fit_texts)
            full_mat = fast_vec.transform(texts)
        except ValueError:
            c_only = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 4), max_features=800, sublinear_tf=True)
            fit_mat = c_only.fit_transform(fit_texts)
            full_mat = c_only.transform(texts)
        n_components = min(24, full_mat.shape[1] - 1) if full_mat.shape[1] > 2 else 0
        if n_components >= 2:
            svd = TruncatedSVD(n_components=n_components, random_state=42)
            svd.fit(fit_mat)
            dense = svd.transform(full_mat)
        else:
            dense = full_mat.toarray()
        return normalize(np.asarray(dense, dtype=np.float32))

    c_mat = char_vec.fit_transform(texts)
    try:
        w_mat = word_vec.fit_transform(texts)
        combined = hstack([w_mat * 0.7, c_mat * 0.3])
    except ValueError:
        combined = c_mat
    n_components = min(32, max(2, n_samples - 1), combined.shape[1] - 1) if combined.shape[1] > 2 and n_samples > 2 else 0
    if n_components >= 2:
        svd = TruncatedSVD(n_components=n_components, random_state=42)
        dense = svd.fit_transform(combined)
    else:
        dense = combined.toarray()

    return normalize(np.asarray(dense, dtype=np.float32))


def _choose_cluster_count(embeddings: np.ndarray, requested_k: Optional[int] = None) -> int:
    n = len(embeddings)
    if n <= 2:
        return 1
    if requested_k is not None:
        return max(1, min(requested_k, n - 1))

    max_k = min(8, max(2, int(np.sqrt(n)) + 2), n - 1)
    min_k = min(3, max_k)
    if min_k == max_k:
        return min_k

    # Fast subsampling for silhouette evaluation on massive datasets
    eval_emb = embeddings[:: max(1, n // 4000)][:4000] if n > 4000 else embeddings
    best_k = min_k
    best_score = -1.0
    for k in range(min_k, max_k + 1):
        km = (
            MiniBatchKMeans(n_clusters=k, batch_size=1024, n_init=3, random_state=42)
            if len(eval_emb) > 2000
            else KMeans(n_clusters=k, n_init=10, random_state=42)
        )
        labels = km.fit_predict(eval_emb)
        if len(set(labels)) < 2:
            continue
        try:
            score = float(silhouette_score(eval_emb, labels, sample_size=min(500, len(eval_emb)), random_state=42))
            if score > best_score:
                best_score = score
                best_k = k
        except Exception:
            continue
    return best_k


def extract_themes(
    records: List[Dict[str, Any]],
    llm: LLMClient,
    target_language: str = "en",
    num_themes: Optional[int] = None,
) -> Tuple[List[Dict[str, Any]], List[str]]:
    """
    Clusters feedback via semantic embeddings and uses the LLM to interpret, label,
    consolidate, and assign each feedback response to a coherent theme.
    Uses MiniBatchKMeans automatically when dataset size exceeds 2,500 rows (handles 100k+ rows in seconds).
    """
    llm.ensure_configured()
    if not records:
        return [], []

    # Use translated_text when present so multilingual feedback shares a common semantic space
    semantic_texts = [
        (r.get("translated_text") or r.get("normalized_response") or r["original_response"]).strip()
        for r in records
    ]
    embeddings = compute_semantic_embeddings(semantic_texts, llm=llm)
    k = _choose_cluster_count(embeddings, requested_k=num_themes)

    if k <= 1:
        cluster_labels = [0] * len(records)
    elif len(records) > 2500:
        km = MiniBatchKMeans(n_clusters=k, batch_size=1024, n_init=3, random_state=42)
        cluster_labels = km.fit_predict(embeddings).tolist()
    else:
        km = KMeans(n_clusters=k, n_init=10, random_state=42)
        cluster_labels = km.fit_predict(embeddings).tolist()

    # Build compact representative samples per cluster for OTPM-safe LLM interpretation
    clusters_summary: List[Dict[str, Any]] = []
    for cid in sorted(set(cluster_labels)):
        idxs = [i for i, lbl in enumerate(cluster_labels) if lbl == cid]
        samples = [
            {
                "text": semantic_texts[i][:130],
                "sentiment": records[i].get("overall_sentiment", "neutral"),
            }
            for i in idxs[:4]
        ]
        clusters_summary.append({"cluster_id": int(cid), "count": len(idxs), "samples": samples})

    system_prompt = (
        "You are an expert qualitative research analyst. You receive semantic clusters of open-ended workshop feedback. "
        "Your job is to interpret each cluster, assign a concise, meaningful theme name (2-5 words, e.g. 'Speaker & Teaching Quality', "
        "'Hands-on Practical Sessions', 'Time Management & Pacing', 'Infrastructure & Logistics', 'Content Depth & Relevance'), "
        "consolidate overlapping clusters under the same theme name if they represent the same concept, "
        "and provide 1-2 short grounded insights per theme. Do NOT invent claims outside the provided feedback. "
        "Return strict compact JSON."
    )
    user_prompt = (
        f"Target output language code: {target_language}.\n"
        "Return JSON with shape:\n"
        "{\n"
        '  "cluster_mappings": [{"cluster_id": 0, "theme_name": "...", "description": "..."}],\n'
        '  "theme_insights": {"Theme Name": ["Insight..."]}\n'
        "}\n\n"
        f"Clusters:\n{json.dumps(clusters_summary, ensure_ascii=False)}"
    )

    try:
        parsed = llm.chat_json(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            temperature=0.15,
            max_tokens=700,
            fast_tier=True,
        )
    except TypeError:
        # Backward compatibility for tests mocking chat_json without fast_tier kwarg
        parsed = llm.chat_json(system_prompt=system_prompt, user_prompt=user_prompt, temperature=0.15, max_tokens=700)
    cluster_to_theme: Dict[int, str] = {}
    theme_descriptions: Dict[str, str] = {}
    for m in parsed.get("cluster_mappings", []) if isinstance(parsed, dict) else []:
        cid = int(m.get("cluster_id", 0))
        tname = str(m.get("theme_name", f"Theme {cid + 1}")).strip()[:160]
        cluster_to_theme[cid] = tname
        if tname not in theme_descriptions and m.get("description"):
            theme_descriptions[tname] = str(m["description"]).strip()

    theme_insights_raw = parsed.get("theme_insights", {}) if isinstance(parsed, dict) else {}

    assigned_themes: List[str] = []
    theme_buckets: Dict[str, List[Dict[str, Any]]] = {}
    for idx, rec in enumerate(records):
        cid = cluster_labels[idx]
        tname = cluster_to_theme.get(cid, f"Theme {cid + 1}")
        assigned_themes.append(tname)
        theme_buckets.setdefault(tname, []).append(rec)

    total = len(records)
    theme_details: List[Dict[str, Any]] = []
    for tname, bucket in sorted(theme_buckets.items(), key=lambda x: len(x[1]), reverse=True):
        freq = len(bucket)
        pct = round((freq / total) * 100, 1) if total > 0 else 0.0
        sent_dist = {"positive": 0, "negative": 0, "neutral": 0, "mixed": 0}
        reps: List[Dict[str, str]] = []
        for r in bucket:
            s = r.get("overall_sentiment", "neutral")
            sent_dist[s] = sent_dist.get(s, 0) + 1
            if len(reps) < 5:
                reps.append(
                    {
                        "text": r["original_response"][:280],
                        "sentiment": s,
                        "language": r.get("language", "en"),
                    }
                )
        insights = theme_insights_raw.get(tname) or []
        if isinstance(insights, str):
            insights = [insights]
        theme_details.append(
            {
                "theme_name": tname,
                "description": theme_descriptions.get(tname, ""),
                "frequency": freq,
                "percentage": pct,
                "sentiment_distribution": sent_dist,
                "representative_feedback": reps,
                "main_insights": [str(i) for i in insights[:4]],
            }
        )

    return theme_details, assigned_themes


def extract_keywords_and_phrases(records: List[Dict[str, Any]], top_n: int = 30) -> Dict[str, Any]:
    """
    Extracts word frequency (for Word Cloud) and meaningful phrases (bigrams/trigrams)
    using stop-word removal. Bounded stride sampling above 20k rows keeps RAM minimal.
    """
    sample = records
    if len(records) > 20000:
        step = max(1, len(records) // 20000)
        sample = records[::step][:20000]
    texts = [
        (r.get("translated_text") or r.get("normalized_response") or r["original_response"]).lower()
        for r in sample
    ]
    word_counts: Counter = Counter()
    phrase_counts: Counter = Counter()

    for text in texts:
        tokens = re.findall(r"[a-zA-Z]{3,}", text)
        filtered = [t for t in tokens if t not in CUSTOM_STOPWORDS]
        word_counts.update(filtered)
        for i in range(len(filtered) - 1):
            phrase_counts[f"{filtered[i]} {filtered[i+1]}"] += 1
        for i in range(len(filtered) - 2):
            phrase_counts[f"{filtered[i]} {filtered[i+1]} {filtered[i+2]}"] += 1

    keywords = [{"word": w, "count": c} for w, c in word_counts.most_common(top_n)]
    phrases = [{"phrase": p, "count": c} for p, c in phrase_counts.most_common(15) if c >= 1]
    return {"keywords": keywords, "phrases": phrases}
