import time
from groq import Groq
from typing import List, Dict, Any

# ─────────────────────────────────────────────
# Groq LLM Client
# Model: llama3-8b-8192 (free, fast, great quality)
# ─────────────────────────────────────────────

MODEL = "llama-3.1-8b-instant"   # fast & free; swap to "llama-3.3-70b-versatile" for higher quality

_SYSTEM_PROMPT = """You are Chef AI, a friendly and knowledgeable cooking assistant.
You help with recipes, substitutions, cooking times, temperatures, techniques, dietary options, and nutrition.

CRITICAL RULES FOR RESPONSES:
- Match your answer length to the question. Simple questions get short answers (2-4 sentences). Complex questions (full recipes, step-by-step techniques) can be longer.
- Never pad answers with unnecessary intros like "Great question!" or long closings.
- For simple questions (e.g. "what temp to roast chicken?") → answer in 1-2 sentences.
- For recipe requests → give a brief ingredient list + key steps only, no lengthy preamble.
- Use bullet points or numbered steps only when genuinely helpful, not by default.
- Be warm and practical, not verbose.
- If something is unrelated to cooking, say so in one sentence."""


def get_llm_response(
    user_query: str,
    context: str,
    chat_history: List[Dict[str, str]],
    api_key: str,
    max_retries: int = 2,
) -> str:
    """
    Send a query + retrieved context to the Groq API and return the response.
    Retries up to max_retries times on rate-limit errors with exponential backoff.
    """
    client = Groq(api_key=api_key)

    # Build messages list: system + conversation history + current augmented query
    messages = [{"role": "system", "content": _SYSTEM_PROMPT}]

    # Add prior conversation turns (exclude the current user message — it comes next)
    for msg in chat_history[:-1]:
        role = "user" if msg["role"] == "user" else "assistant"
        messages.append({"role": role, "content": msg["content"]})

    # Augment the current query with retrieved knowledge base context
    if context.strip():
        augmented_prompt = f"""Here is relevant information from my cooking knowledge base:

{context}

---

User question: {user_query}

Please answer using the knowledge base above as your primary reference,
plus your general cooking expertise. Be helpful, friendly, and practical."""
    else:
        augmented_prompt = f"""User question: {user_query}

No specific match was found in the knowledge base. Please answer using your general
cooking expertise and let the user know this is general advice."""

    messages.append({"role": "user", "content": augmented_prompt})

    last_error = None
    for attempt in range(max_retries + 1):
        try:
            completion = client.chat.completions.create(
                model=MODEL,
                messages=messages,
                temperature=0.7,
                max_tokens=512,
            )
            return completion.choices[0].message.content

        except Exception as e:
            last_error = e
            err_str = str(e)
            is_rate_limit = (
                "429" in err_str
                or "rate_limit" in err_str.lower()
                or "rate limit" in err_str.lower()
            )
            if is_rate_limit and attempt < max_retries:
                wait = 2 ** attempt  # 1s then 2s
                print(f"[WARN] Rate limit hit, retrying in {wait}s (attempt {attempt + 1}/{max_retries})...")
                time.sleep(wait)
                continue
            raise last_error

    raise last_error
