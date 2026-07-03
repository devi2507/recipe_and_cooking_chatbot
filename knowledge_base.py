import json
import os
import math
from typing import List, Dict, Any

# ─────────────────────────────────────────────
# Knowledge Base Loader
# ─────────────────────────────────────────────

DATA_DIR = os.path.join(os.path.dirname(__file__), "data")

def load_knowledge_base() -> List[Dict[str, Any]]:
    """Load all documents from recipes.json and cooking_knowledge.json."""
    docs = []

    for filename in ["recipes.json", "cooking_knowledge.json"]:
        filepath = os.path.join(DATA_DIR, filename)
        with open(filepath, "r", encoding="utf-8") as f:
            entries = json.load(f)
            docs.extend(entries)

    return docs


# ─────────────────────────────────────────────
# TF-IDF Retriever
# ─────────────────────────────────────────────

def _tokenize(text: str) -> List[str]:
    """Lowercase, strip punctuation, split into tokens."""
    import re
    text = text.lower()
    text = re.sub(r"[^\w\s]", " ", text)
    return text.split()


def _build_text(doc: Dict[str, Any]) -> str:
    """Flatten a knowledge-base document into a single searchable string."""
    parts = [
        doc.get("title", ""),
        doc.get("category", ""),
        " ".join(doc.get("tags", [])),
        doc.get("content", ""),
        " ".join(doc.get("instructions", []) if isinstance(doc.get("instructions"), list) else [doc.get("instructions", "")]),
        " ".join(doc.get("ingredients", [])),
        doc.get("tips", ""),
        " ".join(str(v) for v in doc.get("substitutions", {}).values()),
        doc.get("dietary", ""),
        str(doc.get("dietary", [])),
    ]
    return " ".join(str(p) for p in parts if p)


class TFIDFRetriever:
    """Lightweight TF-IDF retriever for the recipe knowledge base."""

    def __init__(self, docs: List[Dict[str, Any]]):
        self.docs = docs
        self.texts = [_build_text(d) for d in docs]
        self.N = len(docs)
        self._idf = self._compute_idf()

    def _compute_idf(self) -> Dict[str, float]:
        df: Dict[str, int] = {}
        for text in self.texts:
            tokens = set(_tokenize(text))
            for tok in tokens:
                df[tok] = df.get(tok, 0) + 1
        idf = {tok: math.log((self.N + 1) / (cnt + 1)) + 1 for tok, cnt in df.items()}
        return idf

    def _tf(self, tokens: List[str]) -> Dict[str, float]:
        freq: Dict[str, int] = {}
        for t in tokens:
            freq[t] = freq.get(t, 0) + 1
        total = max(len(tokens), 1)
        return {t: c / total for t, c in freq.items()}

    def _tfidf_score(self, query_tokens: List[str], doc_text: str) -> float:
        doc_tokens = _tokenize(doc_text)
        doc_tf = self._tf(doc_tokens)
        score = 0.0
        for tok in set(query_tokens):
            tfidf = doc_tf.get(tok, 0.0) * self._idf.get(tok, 0.0)
            score += tfidf
        return score

    def retrieve(self, query: str, top_k: int = 3) -> List[Dict[str, Any]]:
        """Return the top_k most relevant documents for the query."""
        query_tokens = _tokenize(query)
        scored = []
        for i, text in enumerate(self.texts):
            score = self._tfidf_score(query_tokens, text)
            if score > 0:
                scored.append((score, i))

        scored.sort(reverse=True)
        results = []
        for score, idx in scored[:top_k]:
            entry = dict(self.docs[idx])
            entry["_relevance_score"] = round(score, 4)
            results.append(entry)

        return results


# ─────────────────────────────────────────────
# Source Formatter
# ─────────────────────────────────────────────

def format_source(doc: Dict[str, Any]) -> Dict[str, str]:
    """Return a user-friendly source card for the frontend."""
    category = doc.get("category", "knowledge").title()
    title = doc.get("title", "Cooking Reference")
    tags = ", ".join(doc.get("tags", [])[:4])
    difficulty = doc.get("difficulty", "")
    cook_time = doc.get("cook_time", "")

    meta_parts = []
    if difficulty:
        meta_parts.append(f"Difficulty: {difficulty.title()}")
    if cook_time:
        meta_parts.append(f"Time: {cook_time}")
    if tags:
        meta_parts.append(f"Tags: {tags}")

    return {
        "id": doc.get("id", ""),
        "title": title,
        "category": category,
        "meta": " | ".join(meta_parts),
        "score": doc.get("_relevance_score", 0),
    }


# ─────────────────────────────────────────────
# Build context string for the LLM prompt
# ─────────────────────────────────────────────

def build_context(docs: List[Dict[str, Any]]) -> str:
    """Build a readable context block from retrieved documents."""
    parts = []
    for doc in docs:
        lines = [f"### {doc.get('title', 'Reference')}"]

        if doc.get("ingredients"):
            lines.append("**Ingredients:** " + ", ".join(doc["ingredients"]))
        if doc.get("instructions"):
            instr = doc["instructions"]
            if isinstance(instr, list):
                instr = " ".join(instr)
            lines.append("**Instructions:** " + instr)
        if doc.get("content"):
            lines.append("**Info:** " + doc["content"])
        if doc.get("tips"):
            tips = doc["tips"]
            if isinstance(tips, list):
                tips = "; ".join(tips)
            lines.append("**Tips:** " + tips)
        if doc.get("substitutions"):
            subs = "; ".join(f"{k} → {v}" for k, v in doc["substitutions"].items())
            lines.append("**Substitutions:** " + subs)
        if doc.get("nutrition"):
            n = doc["nutrition"]
            lines.append(f"**Nutrition (per serving):** {n}")
        if doc.get("dietary"):
            d = doc["dietary"]
            if isinstance(d, list):
                d = ", ".join(d)
            lines.append("**Dietary:** " + d)
        if doc.get("cook_time"):
            lines.append(f"**Cook Time:** {doc['cook_time']}")

        parts.append("\n".join(lines))

    return "\n\n---\n\n".join(parts)
