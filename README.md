# 🧠 Custom AI Agent with Memory

An autonomous AI agent with **persistent long-term memory**, tool use, observable reasoning, and session management — powered by Google Gemini.

![Python](https://img.shields.io/badge/Python-3.10+-blue?logo=python)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688?logo=fastapi)
![Gemini](https://img.shields.io/badge/Gemini%201.5%20Pro-4285F4?logo=google)
![ChromaDB](https://img.shields.io/badge/ChromaDB-Memory-orange)

---

## ✨ Features

| Feature | Description |
|---------|-------------|
| 🧠 **Persistent Memory** | Remembers facts and preferences across sessions |
| 🔀 **Dual Memory System** | Episodic (conversations) + Semantic (facts) |
| 🔧 **Tool Use** | Web search, calculator, Python code execution |
| ⚡ **Observable Reasoning** | Real-time Think → Act → Observe trace |
| 💬 **Session Management** | Create, resume, and delete conversation sessions |
| 🔍 **Memory Search** | Semantic search across all stored memories |
| 🎨 **Premium Dark UI** | Split-panel chat with reasoning trace |

---

## 🏗️ Architecture

```
User Input
    │
    ▼
┌──────────────────────────────────────────────┐
│               Agent Core                      │
│                                                │
│  1. INJECT MEMORY                              │
│     ├── Search semantic memory for relevance   │
│     └── Build system prompt with user facts    │
│                                                │
│  2. THINK (Gemini LLM)                         │
│     ├── Analyze query + memory context         │
│     └── Decide: respond or use a tool?         │
│                                                │
│  3. ACT (if tool needed)                       │
│     ├── Execute: web_search / calculator /     │
│     │           execute_python                 │
│     └── Return to THINK with results           │
│                                                │
│  4. RESPOND                                    │
│     └── Generate final answer                  │
│                                                │
│  5. REMEMBER                                   │
│     ├── Save to episodic memory (SQLite)       │
│     └── Extract facts → semantic memory        │
│         (ChromaDB)                             │
└──────────────────────────────────────────────┘
```

### Memory Architecture

| Type | Storage | Purpose | Example |
|------|---------|---------|---------|
| **Working** | In-context | Current conversation | Last 20 messages |
| **Episodic** | SQLite | Session histories | "User asked about AWS deployment" |
| **Semantic** | ChromaDB | Extracted facts | "User prefers Python", "User's name is Jaswanth" |

---

## 🚀 Quick Start

```bash
cd ai-agent-memory
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Edit .env: add GEMINI_API_KEY
uvicorn backend.main:app --reload --port 8002
```

Open `http://localhost:8002` and start chatting!

---

## 📁 Project Structure

```
ai-agent-memory/
├── backend/
│   ├── main.py              # FastAPI + all endpoints
│   ├── config.py            # Configuration
│   ├── agent/
│   │   └── core.py          # Agent with Think/Act/Observe/Remember
│   ├── memory/
│   │   ├── semantic.py      # ChromaDB fact storage
│   │   ├── episodic.py      # SQLite session storage
│   │   └── extractor.py     # LLM fact extraction
│   └── tools/
│       └── registry.py      # Web search, calculator, code exec
├── frontend/
│   ├── index.html           # Agent chat UI
│   ├── style.css            # Purple dark theme
│   └── app.js               # Frontend logic
├── requirements.txt
└── README.md
```

---

## 📄 License

MIT License
