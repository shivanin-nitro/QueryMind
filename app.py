"""
QueryMind AI — Main Streamlit Application
==========================================
AI-powered data analyst: ask questions in plain English,
get SQL + interactive visualizations instantly.

Run with:
    streamlit run app.py
"""

from __future__ import annotations

import streamlit as st

from ui.sidebar import render_sidebar
from ui.chat import render_chat
from utils.helpers import get_sample_questions


# ─── Page Config ─────────────────────────────────────────────────

st.set_page_config(
    page_title="QueryMind AI — AI Data Analyst",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded",
)


# ─── Load Custom CSS ─────────────────────────────────────────────

def _load_css() -> None:
    try:
        with open("assets/style.css") as f:
            st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)
    except FileNotFoundError:
        pass


_load_css()


# ─── Initialize Session State ────────────────────────────────────

def _init_state() -> None:
    defaults = {
        "connected": False,
        "connector": None,
        "schema": {},
        "llm_client": None,
        "query_engine": None,
        "messages": [],
        "results": [],
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


_init_state()


# ─── Layout ──────────────────────────────────────────────────────

render_sidebar()

# Main content
if st.session_state.get("connected") and st.session_state.get("schema"):
    # Show sample questions as quick-action chips
    schema = st.session_state["schema"]
    samples = get_sample_questions(schema)

    if not st.session_state.get("messages") and samples:
        st.markdown("#### 💡 Try asking:")
        chip_cols = st.columns(min(len(samples), 3))
        for i, q in enumerate(samples[:3]):
            with chip_cols[i]:
                if st.button(
                    q, key=f"sample_{i}",
                    use_container_width=True,
                ):
                    st.session_state["_pending_question"] = q
                    st.rerun()

    # Handle pending question from chip click
    pending = st.session_state.pop("_pending_question", None)
    if pending:
        from ui.chat import _handle_question
        st.session_state["messages"].append({"role": "user", "content": pending})
        # Will be processed in chat render

render_chat()


# ─── Footer ──────────────────────────────────────────────────────

st.markdown(
    """
    <div style="text-align:center; padding:2rem 0 1rem; color:#94a3b8; font-size:0.85rem;">
        QueryMind AI &mdash; Built with Streamlit, DuckDB & Ollama<br>
        Your data stays local. Always.
    </div>
    """,
    unsafe_allow_html=True,
)
