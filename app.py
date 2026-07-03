# -*- coding: utf-8 -*-
import os
import sys

# Force UTF-8 output on Windows
if sys.stdout.encoding != 'utf-8':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

# Load .env file before anything else
from dotenv import load_dotenv
load_dotenv()

from flask import Flask, request, jsonify, render_template
from flask_cors import CORS
from knowledge_base import load_knowledge_base, TFIDFRetriever, format_source, build_context
from llm import get_llm_response

# ─────────────────────────────────────────────
# Load API key from environment (set in .env)
# ─────────────────────────────────────────────

GROQ_API_KEY = os.environ.get("GROQ_API_KEY", "")

if not GROQ_API_KEY or GROQ_API_KEY == "your_groq_api_key_here":
    print("[WARNING] GROQ_API_KEY is not set in .env — chat will not work.")
    print("          Get a free key at https://console.groq.com/keys")
    print("          Then add to .env: GROQ_API_KEY=gsk_...")
else:
    print("[INFO] Groq API key loaded from .env")

# ─────────────────────────────────────────────
# App Initialization
# ─────────────────────────────────────────────

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET", "chef-ai-secret-key-2024")
CORS(app)

# Load knowledge base once at startup
print("[INFO] Loading knowledge base...")
docs = load_knowledge_base()
retriever = TFIDFRetriever(docs)
print(f"[INFO] Loaded {len(docs)} knowledge base entries.")


# ─────────────────────────────────────────────
# Routes
# ─────────────────────────────────────────────

@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/chat", methods=["POST"])
def chat():
    data = request.get_json()
    user_message = data.get("message", "").strip()
    chat_history = data.get("history", [])

    if not user_message:
        return jsonify({"error": "Message cannot be empty."}), 400

    if not GROQ_API_KEY or GROQ_API_KEY == "your_groq_api_key_here":
        return jsonify({
            "error": "Server API key not configured. "
                     "Add GROQ_API_KEY to .env and restart. "
                     "Get a free key at https://console.groq.com/keys"
        }), 503

    # Step 1: Retrieve relevant documents
    retrieved_docs = retriever.retrieve(user_message, top_k=3)

    # Step 2: Build context for the LLM
    context = build_context(retrieved_docs)

    # Step 3: Format sources for the UI
    sources = [format_source(doc) for doc in retrieved_docs]

    # Step 4: Call the LLM
    try:
        full_history = chat_history + [{"role": "user", "content": user_message}]
        response_text = get_llm_response(
            user_query=user_message,
            context=context,
            chat_history=full_history,
            api_key=GROQ_API_KEY,
        )
    except Exception as e:
        error_msg = str(e)
        print(f"[ERROR] Groq API error: {error_msg}")

        if "401" in error_msg or "invalid_api_key" in error_msg.lower() or "authentication" in error_msg.lower():
            return jsonify({"error": (
                "Invalid Groq API key. Get a free key at https://console.groq.com/keys "
                "— it should start with 'gsk_'."
            )}), 401
        if "429" in error_msg or "rate_limit" in error_msg.lower():
            return jsonify({"error": (
                "Rate limit reached. Groq free tier allows 30 requests/min. "
                "Please wait a moment and try again."
            )}), 429
        if "503" in error_msg or "service_unavailable" in error_msg.lower():
            return jsonify({"error": "Groq service temporarily unavailable. Please try again shortly."}), 503
        return jsonify({"error": f"Unexpected error: {error_msg}"}), 500

    return jsonify({
        "response": response_text,
        "sources": sources,
        "retrieved_count": len(retrieved_docs),
    })


@app.route("/api/suggestions", methods=["GET"])
def suggestions():
    samples = [
        "How do I make spaghetti carbonara?",
        "What can I substitute for eggs in baking?",
        "What temperature should I roast chicken at?",
        "How do I caramelize onions properly?",
        "Give me a vegan dinner recipe",
        "What are gluten-free flour alternatives?",
        "How do I make my pasta al dente?",
        "What are good protein sources for vegans?",
        "How do I cook salmon perfectly?",
        "Tips for making crispy tofu",
    ]
    return jsonify({"suggestions": samples})


@app.route("/api/health", methods=["GET"])
def health():
    return jsonify({
        "status": "ok",
        "docs_loaded": len(docs),
        "llm": "Groq (llama3-8b-8192)",
        "api_key_configured": bool(GROQ_API_KEY and GROQ_API_KEY != "your_groq_api_key_here"),
    })


# ─────────────────────────────────────────────
# Entry Point
# ─────────────────────────────────────────────

if __name__ == "__main__":
    print("Chef AI -- Recipe & Cooking Assistant (powered by Groq)")
    print("-" * 50)
    print("Open http://localhost:5000 in your browser")
    print("-" * 50)
    app.run(debug=True, port=5000)
