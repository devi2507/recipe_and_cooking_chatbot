# 🍳 Chef AI — Recipe & Cooking Assistant

An AI-powered cooking assistant that combines a curated recipe knowledge base with the Gemini LLM to answer your cooking questions in a friendly, conversational way.

## ✨ Features

- 💬 **Chat interface** — ask natural language questions about cooking
- 📚 **Knowledge base retrieval** — TF-IDF search over 20+ recipes & technique articles
- 🤖 **Gemini LLM** — generates friendly, accurate responses using retrieved context
- 📎 **Source display** — see exactly which knowledge base entries informed the answer
- 🥗 **Covers**: recipes, substitutions, cooking times/temps, techniques, vegan/vegetarian/GF options, nutrition
- 🌙 **Dark mode UI** with smooth animations and responsive layout

## 📁 Project Structure

```
recipe_llm/
├── app.py                  # Flask server & API routes
├── knowledge_base.py       # TF-IDF retriever + context builder
├── llm.py                  # Gemini API integration
├── requirements.txt
├── data/
│   ├── recipes.json        # 10 detailed recipes
│   └── cooking_knowledge.json  # Techniques, nutrition, dietary guides
├── templates/
│   └── index.html          # Main UI template
└── static/
    ├── style.css           # Dark-mode premium styles
    └── script.js           # Chat logic, markdown rendering
```

## 🚀 Quick Start

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

### 2. Get a Gemini API key

Visit [Google AI Studio](https://aistudio.google.com/apikey) and create a free API key.

### 3. Run the app

```bash
python app.py
```

### 4. Open in browser

Go to **http://localhost:5000**, enter your API key in the sidebar, and start cooking! 🍳

## 🏗️ Architecture

```
User Query
    │
    ▼
TF-IDF Retriever  ──▶  Top-3 relevant docs from knowledge base
    │
    ▼
Context Builder   ──▶  Formats docs into a readable prompt
    │
    ▼
Gemini LLM        ──▶  Generates friendly, context-aware response
    │
    ▼
Response + Sources  ──▶  Displayed in chat UI
```

### How Retrieval Works

The retriever uses **TF-IDF (Term Frequency–Inverse Document Frequency)**:
1. Each knowledge base document is flattened to a searchable string (title, tags, ingredients, content, etc.)
2. IDF weights are pre-computed at startup
3. For each query, the top-3 documents are retrieved by cosine-style TF-IDF dot product
4. Retrieved documents are used to build a context block injected into the Gemini prompt

### Adding More Recipes

Simply add entries to `data/recipes.json` or `data/cooking_knowledge.json` following the existing format. The retriever reloads at startup automatically.

## 🔧 Configuration

| Setting | Default | How to change |
|---------|---------|---------------|
| Port | 5000 | Edit `app.py` last line |
| Gemini model | `gemini-2.0-flash` | Edit `llm.py` |
| Retrieved docs | 3 | `retriever.retrieve(query, top_k=3)` in `app.py` |
| Max history turns | 10 | `chat_history[-10:]` in `app.py` |

## 📝 Sample Questions to Try

- "How do I make spaghetti carbonara?"
- "What can I substitute for eggs in cookies?"
- "What temperature do I roast chicken at?"
- "Give me a vegan dinner recipe"
- "How do I caramelize onions properly?"
- "What are gluten-free flour alternatives?"
- "How do I make crispy tofu?"
- "What's the difference between al dente and overcooked pasta?"
