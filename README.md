# 📚 AI Study Assistant

> An intelligent study companion powered by **Model Context Protocol (MCP)**,
> **LangGraph**, and **Groq LLaMA** — built to search, save, track, and quiz
> you using your own notes.

![Python](https://img.shields.io/badge/Python-3.10+-blue?logo=python)
![MCP](https://img.shields.io/badge/MCP-Architecture-purple)
![LangGraph](https://img.shields.io/badge/LangGraph-ReAct_Agent-orange)
![Streamlit](https://img.shields.io/badge/Streamlit-Frontend-red)
![License](https://img.shields.io/badge/License-MIT-green)

---

## 🎯 What It Does

The AI Study Assistant is an **agentic application** that helps students
learn more effectively through four core capabilities:

| Feature | Description |
|---|---|
| 🎥 **YouTube Search** | Finds relevant tutorial videos for any study topic |
| 📝 **Notion Notes** | Saves structured study notes to your Notion workspace |
| 📊 **Progress Tracking** | Stores and visualizes your learning progress locally |
| 🧠 **RAG Quiz & Q&A** | Answers questions and generates quizzes from YOUR saved notes |

---

## 🏗️ Architecture

┌─────────────────────────────────────────┐
│         Streamlit Frontend              │
│   Chat · Ask Notes · Summarize · Quiz  │
└──────────────────┬──────────────────────┘
│
┌──────────────────▼──────────────────────┐
│      LangGraph ReAct Orchestrator       │
│   Groq LLaMA 3.3 · MCP Client · RAG   │
└──────┬───────────┬──────────────┬───────┘
│           │              │
▼           ▼              ▼
┌──────────┐ ┌──────────┐ ┌──────────────┐
│Filesystem│ │ YouTube  │ │    Notion    │
│MCP Server│ │MCP Server│ │  MCP Server  │
└──────────┘ └──────────┘ └──────────────┘
│           │              │
▼           ▼              ▼
┌──────────┐ ┌──────────┐ ┌──────────────┐
│Local JSON│ │YouTube   │ │Notion Cloud  │
│  Files   │ │ Data API │ │  Database    │
└──────────┘ └──────────┘ └──────────────┘

**Key design decision:** The agent never calls external APIs directly.
Every tool invocation goes through the MCP protocol, making each server
independently reusable and swappable.

---

## 🛠️ Tech Stack

| Layer | Technology |
|---|---|
| **Agent Framework** | LangGraph (ReAct pattern) |
| **LLM** | Groq — LLaMA 3.3 70B Versatile |
| **Tool Protocol** | Model Context Protocol (MCP) SDK |
| **Note Storage** | Notion API |
| **Video Search** | YouTube Data API v3 |
| **Local Storage** | JSON (progress + reminders) |
| **RAG** | Direct retrieval + LLM generation |
| **Frontend** | Streamlit |
| **LLM Abstraction** | LangChain (provider-agnostic) |

---

## ✨ Features

### 💬 Chat Agent Mode
Natural language multi-tool queries powered by LangGraph ReAct:
"Find me 3 Python tutorials on recursion, save my progress as
50% complete, and add a reminder to practice tomorrow at 6pm"
The agent autonomously calls `search_youtube_tutorials` +
`save_progress` + `add_reminder` from one sentence.

### ❓ Ask My Notes (RAG)
Ask questions answered from your own saved Notion notes:
"What are the key concepts I should know about recursion?"
→ Retrieves your notes → LLM generates a grounded answer

### 📊 Summarize Notes
Structured summaries with Key Concepts, Gaps to Review,
and Suggested Next Steps — all from your own notes.

### 🧠 Quiz Me
Auto-generated 5-question quizzes (Recall + Understanding +
Application) derived from your saved notes on any topic.

---

## 🚀 Getting Started

### Prerequisites
- Python 3.10+
- YouTube Data API v3 key
- Groq API key (free)
- Notion integration token + database ID

### Installation

```bash
# Clone the repo
git clone https://github.com/yourusername/ai-study-assistant.git
cd ai-study-assistant

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Set up environment variables
cp .env.example .env
# Edit .env with your API keys
```

### Environment Variables

```bash
# .env
YOUTUBE_API_KEY=your_youtube_data_api_v3_key
GEMINI_API_KEY=your_gemini_api_key         # optional
GROQ_API_KEY=your_groq_api_key
NOTION_TOKEN=your_notion_integration_token
NOTION_DATABASE_ID=your_notion_database_id
LLM_PROVIDER=groq                          # groq or gemini
```

### Notion Setup

Go to https://www.notion.so/profile/integrations
Create integration named "AI Study Assistant"
Create a new database page in Notion
Share the database with your integration
Copy the database ID from the URL


### Run the App

```bash
streamlit run frontend/app.py
```

Open `http://localhost:8501` in your browser.

---

## 🧪 Running Tests

```bash
# Test individual MCP servers
python tests/test_filesystem.py
python tests/test_youtube.py
python tests/test_notion.py

# Test the full agent
python tests/test_agent.py

# Test RAG pipeline
python tests/test_rag.py
```

---

## 📁 Project Structure
ai-study-assistant/
├── mcp_servers/
│   ├── filesystem_server/   # Local progress & reminders
│   ├── youtube_server/      # YouTube search tools
│   └── notion_server/       # Notion notes + RAG tools
├── orchestrator/
│   ├── agent.py             # LangGraph ReAct agent
│   ├── llm_config.py        # Provider-agnostic LLM setup
│   ├── mcp_client.py        # Multi-server MCP client
│   └── rag.py               # RAG retrieval + generation
├── frontend/
│   └── app.py               # Streamlit UI (4 modes)
├── tests/                   # Per-server + integration tests
└── data/                    # Local JSON storage

---

## 🔌 MCP Servers

### Filesystem Server (7 tools)
`save_progress` · `get_progress` · `update_time_spent` ·
`get_study_summary` · `add_reminder` · `get_reminders` ·
`delete_reminder`

### YouTube Server (4 tools)
`search_youtube_tutorials` · `get_video_details` ·
`search_playlists` · `get_trending_topics`

### Notion Server (6 tools)
`save_note_to_notion` · `get_notes_from_notion` ·
`get_note_content` · `search_notes` ·
`answer_question_from_notes` · `quiz_me_on_topic`

---

## 🧠 How RAG Works

User asks: "What do I know about recursion?"
Notion MCP fetches all notes matching topic "recursion"
rag.py assembles note content into a context string
Groq LLM receives: [context notes] + [user question]
LLM generates answer grounded ONLY in saved notes
Response highlights gaps and suggests next steps


---

## 🤝 Contributing

Pull requests welcome. For major changes, open an issue first.

---

## 📄 License

MIT License — see [LICENSE](LICENSE) for details.

---

## 👤 Author

**Your Name**
- GitHub: [@vandanamarripati](https://github.com/vandanamarripati)
