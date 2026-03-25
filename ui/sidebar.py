"""
Sidebar UI - data source, connection, file upload, LLM config, data enrichment.
"""

from __future__ import annotations

import shutil
from pathlib import Path

import streamlit as st

import config
from core.connectors.factory import get_connector
from core.llm import LLMClient

UPLOAD_DIR = Path(__file__).resolve().parent.parent / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)


def render_sidebar() -> None:
    with st.sidebar:
        st.markdown(
            '<h1 style="margin-bottom:0">🧠 QueryMind</h1>'
            '<p style="color:#64748b;margin-top:0">AI Data Analyst</p>',
            unsafe_allow_html=True,
        )
        st.divider()
        _render_data_source_section()
        st.divider()
        _render_llm_section()
        st.divider()
        _render_actions()


def _render_data_source_section() -> None:
    st.markdown("### 📁 Data Source")
    source_options = {k: f'{v["icon"]} {v["label"]}' for k, v in config.DATA_SOURCES.items()}
    selected = st.selectbox("Choose data source", options=list(source_options.keys()),
                            format_func=lambda k: source_options[k], key="data_source_type")
    source_info = config.DATA_SOURCES[selected]
    if source_info["type"] == "file":
        _render_file_upload(selected)
    else:
        _render_db_connection(selected)


def _render_file_upload(source_key: str) -> None:
    saved_files = _get_saved_files()
    if saved_files and st.session_state.get("connected"):
        st.success(f"📂 {len(saved_files)} file(s) loaded")
        for f in saved_files:
            st.caption(f"  • {f}")

    uploaded = st.file_uploader(
        f"Upload file(s)", type=["csv", "xlsx", "xls"],
        accept_multiple_files=True, key="file_uploader",
    )

    c1, c2 = st.columns(2)
    with c1:
        if uploaded and st.button("📂 Load", type="primary", use_container_width=True):
            _save_and_connect(uploaded)
    with c2:
        demo_path = Path(__file__).resolve().parent.parent / "demo" / "sample_fmcg_sales.xlsx"
        if demo_path.exists() and st.button("🧪 Demo", use_container_width=True):
            with open(demo_path, "rb") as f:
                _save_and_connect_bytes([("sample_fmcg_sales.xlsx", f.read())])

    if not st.session_state.get("connected") and saved_files:
        _reload_saved_files()


def _save_and_connect(files) -> None:
    tuples = []
    for f in files:
        data = f.getvalue()
        (UPLOAD_DIR / f.name).write_bytes(data)
        tuples.append((f.name, data))
    _connect_files(tuples)


def _save_and_connect_bytes(file_tuples):
    for name, data in file_tuples:
        (UPLOAD_DIR / name).write_bytes(data)
    _connect_files(file_tuples)


def _connect_files(file_tuples):
    with st.spinner("Loading files..."):
        try:
            connector = get_connector("csv")
            connector.connect(files=file_tuples)
            if connector.test_connection():
                st.session_state["connector"] = connector
                st.session_state["connected"] = True
                schema = connector.get_schema()
                st.session_state["schema"] = schema
                st.session_state["query_engine"] = None
                st.success(f"✅ Loaded {len(schema)} table(s): {', '.join(schema.keys())}")
            else:
                st.error("Failed to load files.")
        except Exception as e:
            st.error(f"Error: {e}")


def _get_saved_files():
    if not UPLOAD_DIR.exists():
        return []
    return [f.name for f in UPLOAD_DIR.iterdir() if f.is_file() and f.suffix in (".csv", ".xlsx", ".xls")]


def _reload_saved_files():
    saved = _get_saved_files()
    if not saved:
        return
    tuples = [(n, (UPLOAD_DIR / n).read_bytes()) for n in saved]
    _connect_files(tuples)


def _render_db_connection(source_key: str) -> None:
    with st.expander("🔌 Connection Details", expanded=not st.session_state.get("connected")):
        host = st.text_input("Host", value="localhost", key=f"{source_key}_host")
        port_defaults = {"clickhouse": 9000, "postgresql": 5432, "mysql": 3306, "redshift": 5439}
        port = st.number_input("Port", value=port_defaults.get(source_key, 5432),
                               min_value=1, max_value=65535, key=f"{source_key}_port")
        database = st.text_input("Database", key=f"{source_key}_database")
        user = st.text_input("User", key=f"{source_key}_user")
        password = st.text_input("Password", type="password", key=f"{source_key}_password")
        if st.button("🔗 Connect", type="primary", use_container_width=True):
            _connect_db(source_key, host, int(port), database, user, password)


def _connect_db(source_key, host, port, database, user, password):
    with st.spinner(f"Connecting to {source_key}..."):
        try:
            connector = get_connector(source_key)
            connector.connect(host=host, port=port, database=database, user=user, password=password)
            if connector.test_connection():
                st.session_state["connector"] = connector
                st.session_state["connected"] = True
                st.session_state["schema"] = connector.get_schema()
                st.success(f"Connected! Found {len(st.session_state['schema'])} table(s).")
            else:
                st.error("Connection test failed.")
        except Exception as e:
            st.error(f"Connection error: {e}")


def _render_llm_section() -> None:
    st.markdown("### 🤖 AI Model")
    provider = st.selectbox("Provider", options=["groq", "ollama", "openai"],
                            key="llm_provider",
                            help="Groq = free & fast. Ollama = local. OpenAI = API key.")

    if provider == "groq":
        api_key = st.text_input("Groq API Key", type="password", value=config.GROQ_API_KEY, key="groq_key")
        model = st.text_input("Model", value=config.GROQ_MODEL, key="groq_model")
        st.session_state["llm_client"] = LLMClient(provider="groq", base_url=config.GROQ_BASE_URL, model=model, api_key=api_key)
    elif provider == "ollama":
        base_url = st.text_input("Ollama URL", value=config.OLLAMA_BASE_URL, key="ollama_url")
        model = st.text_input("Model", value=config.OLLAMA_MODEL, key="ollama_model")
        st.session_state["llm_client"] = LLMClient(provider="ollama", base_url=base_url, model=model)
    else:
        api_key = st.text_input("API Key", type="password", key="openai_key")
        model = st.text_input("Model", value=config.OPENAI_MODEL, key="openai_model")
        base_url = st.text_input("Base URL", value="https://api.openai.com/v1", key="openai_url")
        st.session_state["llm_client"] = LLMClient(provider="openai", base_url=base_url, model=model, api_key=api_key)

    if st.button("🧪 Test AI", use_container_width=True):
        llm = st.session_state.get("llm_client")
        if llm:
            ok, msg = llm.test_connection()
            st.success(f"AI ready! {msg}") if ok else st.warning(f"Cannot reach AI: {msg}")


def _render_actions() -> None:
    st.markdown("### ⚙️ Actions")
    c1, c2 = st.columns(2)
    with c1:
        if st.button("🗑️ Clear Chat", use_container_width=True):
            st.session_state["messages"] = []
            st.session_state["results"] = []
            st.session_state["query_engine"] = None
            st.rerun()
    with c2:
        if st.button("🔌 Disconnect", use_container_width=True):
            conn = st.session_state.get("connector")
            if conn:
                conn.disconnect()
            for k in ["connected", "connector", "schema", "query_engine"]:
                st.session_state[k] = None
            st.session_state["connected"] = False
            st.session_state["schema"] = {}
            if UPLOAD_DIR.exists():
                shutil.rmtree(UPLOAD_DIR, ignore_errors=True)
                UPLOAD_DIR.mkdir(exist_ok=True)
            st.rerun()

    if st.session_state.get("connected") and st.session_state.get("schema"):
        with st.expander("📋 Data Schema", expanded=False):
            for table, cols in st.session_state["schema"].items():
                st.markdown(f"**{table}**")
                for c in cols:
                    st.markdown(f"- `{c['column']}` ({c['type']})")
