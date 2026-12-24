# frontend/app.py

import sys
import asyncio
from pathlib import Path

# ── path setup ────────────────────────────────────────────────────────────────
# Add project root to path so orchestrator package is importable
sys.path.insert(0, str(Path(__file__).parent.parent))

if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())

import streamlit as st
from orchestrator.agent import run_agent
from orchestrator.rag import answer_from_notes, quiz_from_notes, summarize_notes

# ── page config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="AI Study Assistant",
    page_icon="📚",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── custom CSS ────────────────────────────────────────────────────────────────
st.markdown("""
<style>
    .main-header {
        font-size: 2rem;
        font-weight: 700;
        color: #1f77b4;
        margin-bottom: 0;
    }
    .sub-header {
        font-size: 1rem;
        color: #666;
        margin-bottom: 1.5rem;
    }
    .tool-badge {
        background: #e8f4fd;
        border-radius: 12px;
        padding: 2px 10px;
        font-size: 0.8rem;
        color: #1f77b4;
        margin: 2px;
        display: inline-block;
    }
    .stChatMessage {
        border-radius: 12px;
    }
</style>
""", unsafe_allow_html=True)


# ── session state init ────────────────────────────────────────────────────────
# These persist across Streamlit reruns for the current browser session
if "messages" not in st.session_state:
    st.session_state.messages = []

if "mode" not in st.session_state:
    st.session_state.mode = "chat"


# ── helpers ───────────────────────────────────────────────────────────────────

def run_async(coro):
    """
    Bridge between Streamlit's sync execution and our async agent.
    Creates a fresh event loop for each call to avoid conflicts.
    """
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


def display_chat_history():
    """Render all messages in the chat history."""
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])


# ── sidebar ───────────────────────────────────────────────────────────────────

with st.sidebar:
    st.markdown("## 📚 AI Study Assistant")
    st.markdown("Powered by MCP + LangGraph + Groq")
    st.divider()

    # Mode selector
    st.markdown("### 🎯 Mode")
    mode = st.radio(
        "Select mode",
        options=["💬 Chat Agent", "❓ Ask My Notes", "📊 Summarize Notes", "🧠 Quiz Me"],
        label_visibility="collapsed",
    )
    st.session_state.mode = mode

    st.divider()

    # RAG controls (shown only in relevant modes)
    if mode in ["❓ Ask My Notes", "📊 Summarize Notes", "🧠 Quiz Me"]:
        st.markdown("### 🔍 Topic Filter")
        rag_topic = st.text_input(
            "Topic (leave empty for all notes)",
            placeholder="e.g. recursion",
            key="rag_topic",
        )

    st.divider()

    # Available tools display
    st.markdown("### 🛠️ Available Tools")
    tools = [
        "search_youtube_tutorials",
        "save_progress",
        "get_study_summary",
        "add_reminder",
        "save_note_to_notion",
        "answer_question_from_notes",
        "quiz_me_on_topic",
    ]
    for tool in tools:
        st.markdown(f'<span class="tool-badge">{tool}</span>', unsafe_allow_html=True)

    st.divider()

    # Clear chat button
    if st.button("🗑️ Clear Chat", use_container_width=True):
        st.session_state.messages = []
        st.rerun()

    # Quick actions
    st.markdown("### ⚡ Quick Actions")
    if st.button("📈 Show Progress", use_container_width=True):
        st.session_state.messages.append({
            "role": "user",
            "content": "Show me a summary of all my study progress"
        })
        st.rerun()

    if st.button("📅 View Reminders", use_container_width=True):
        st.session_state.messages.append({
            "role": "user",
            "content": "Show me all my study reminders"
        })
        st.rerun()

    if st.button("📒 List My Notes", use_container_width=True):
        st.session_state.messages.append({
            "role": "user",
            "content": "Get all my notes from Notion"
        })
        st.rerun()


# ── main content ──────────────────────────────────────────────────────────────

st.markdown('<p class="main-header">📚 AI Study Assistant</p>', unsafe_allow_html=True)
st.markdown('<p class="sub-header">Your intelligent learning companion — powered by MCP</p>', unsafe_allow_html=True)

# ── mode: chat agent ──────────────────────────────────────────────────────────
if mode == "💬 Chat Agent":
    st.markdown("**Full agent mode** — search YouTube, save notes, track progress, set reminders")

    # Suggested prompts for new users
    if not st.session_state.messages:
        st.markdown("#### 💡 Try these:")
        cols = st.columns(2)
        suggestions = [
            "Find me 3 tutorials on binary search in Python",
            "Save my progress on recursion as 70% complete",
            "Add a reminder to study graphs tomorrow at 6pm",
            "Search for dynamic programming playlist and save a note",
        ]
        for i, suggestion in enumerate(suggestions):
            if cols[i % 2].button(suggestion, key=f"sug_{i}", use_container_width=True):
                st.session_state.messages.append({
                    "role": "user", "content": suggestion
                })
                st.rerun()

    display_chat_history()

    # Process any messages added by quick actions or suggestions
    if (st.session_state.messages and
            st.session_state.messages[-1]["role"] == "user" and
            len(st.session_state.messages) > 0):

        last_msg = st.session_state.messages[-1]
        # Check if this message has already been responded to
        if (len(st.session_state.messages) == 1 or
                st.session_state.messages[-2]["role"] == "user" or
                st.session_state.messages[-2]["role"] == "assistant" and
                len(st.session_state.messages) % 2 == 1):

            # Only process if last message is unanswered
            if len(st.session_state.messages) % 2 == 1:
                with st.chat_message("assistant"):
                    with st.spinner("🤔 Thinking and calling tools..."):
                        try:
                            response = run_async(run_agent(last_msg["content"]))
                        except Exception as e:
                            if "Rate limit" in str(e):
                                response = (
                                    "Groq API limit reached.\n"
                                    "Please wait a few minutes or switch to a smaller model."
                                )
                            else:
                                response = f"Error: {e}"
                    st.markdown(response)
                st.session_state.messages.append({
                    "role": "assistant", "content": response
                })

    # Chat input
    if user_input := st.chat_input("Ask anything — find videos, save notes, track progress..."):
        st.session_state.messages.append({"role": "user", "content": user_input})
        with st.chat_message("user"):
            st.markdown(user_input)
        with st.chat_message("assistant"):
            with st.spinner("🤔 Thinking and calling tools..."):
                response = run_async(run_agent(user_input))
            st.markdown(response)
        st.session_state.messages.append({"role": "assistant", "content": response})


# ── mode: ask my notes ────────────────────────────────────────────────────────
elif mode == "❓ Ask My Notes":
    st.markdown("**RAG mode** — ask questions answered directly from your saved Notion notes")

    question = st.text_area(
        "Your question",
        placeholder="e.g. What are the key concepts I should know about recursion?",
        height=100,
    )

    col1, col2 = st.columns([1, 4])
    if col1.button("🔍 Answer", use_container_width=True, type="primary"):
        if not question.strip():
            st.warning("Please enter a question first.")
        else:
            topic = st.session_state.get("rag_topic", "")
            with st.spinner("📖 Reading your notes and generating answer..."):
                answer = run_async(answer_from_notes(
                    question=question,
                    topic=topic,
                ))
            st.markdown("### 💡 Answer from Your Notes")
            st.markdown(answer)


# ── mode: summarize notes ─────────────────────────────────────────────────────
elif mode == "📊 Summarize Notes":
    st.markdown("**Summarize** — get a structured overview of everything you've saved on a topic")

    topic = st.session_state.get("rag_topic", "")

    if st.button("📊 Generate Summary", type="primary", use_container_width=False):
        if not topic.strip():
            st.warning("Please enter a topic in the sidebar first.")
        else:
            with st.spinner(f"📚 Summarizing your notes on '{topic}'..."):
                summary = run_async(summarize_notes(topic=topic))
            st.markdown(summary)


# ── mode: quiz me ─────────────────────────────────────────────────────────────
elif mode == "🧠 Quiz Me":
    st.markdown("**Quiz mode** — test yourself using questions generated from your own notes")

    st.info("💡 Tip: Topic must match your Notion note title keyword exactly. "
            "Type **OOP** (not 'oops'), **recursion**, **dynamic programming** etc. "
            "Switch to Chat Agent and ask 'List all my notes' to see exact titles.")
    # ─────────────────────────────────────────────────────────────────────────
    
    topic = st.session_state.get("rag_topic", "")

    if st.button("🎯 Generate Quiz", type="primary", use_container_width=False):
        if not topic.strip():
            st.warning("Please enter a topic in the sidebar to quiz yourself on.")
        else:
            with st.spinner(f"🧠 Generating quiz on '{topic}' from your notes..."):
                quiz = run_async(quiz_from_notes(topic=topic))

            st.markdown(f"### 🧠 Quiz: {topic.title()}")
            st.info("Try answering each question before revealing the answers!")

            # Split questions and answers for better UX
            if "ANSWERS:" in quiz:
                questions_part, answers_part = quiz.split("ANSWERS:", 1)
                st.markdown(questions_part)
                with st.expander("✅ Show Answers"):
                    st.markdown("**ANSWERS:**" + answers_part)
            else:
                st.markdown(quiz)