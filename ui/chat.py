"""
Chat interface - conversation area with auto-execute, insights, and data enrichment.
"""

from __future__ import annotations

import io
import uuid
from pathlib import Path
from typing import Any

import pandas as pd
import streamlit as st

import config
from core.query_engine import QueryEngine, QueryResult
from core.visualizer import create_chart, compute_quick_stats
from core.insights import generate_insights, enrich_data


def render_chat() -> None:
    _render_header()
    _render_message_history()
    _render_input()


# --- Header ---

def _render_header() -> None:
    if not st.session_state.get("connected", False):
        st.markdown('''
        <div style="text-align:center; padding:3rem 1rem;">
            <h1 style="font-size:2.5rem; margin-bottom:0.5rem;">🧠 QueryMind AI</h1>
            <p style="color:#64748b; font-size:1.1rem; max-width:600px; margin:auto;">
                Ask your data anything in plain English.<br>
                Upload a CSV/Excel or connect to a database to get started.
            </p>
        </div>
        ''', unsafe_allow_html=True)
        _render_quick_start_cards()


def _render_quick_start_cards() -> None:
    cols = st.columns(3)
    cards = [
        ("📄 Upload Files", "Drop a CSV or Excel file to start querying instantly"),
        ("🔌 Connect DB", "Link ClickHouse, PostgreSQL, MySQL, or Redshift"),
        ("💬 Ask Questions", "\"Top 5 brands by revenue as a bar chart\""),
    ]
    for col, (title, desc) in zip(cols, cards):
        with col:
            st.markdown(f'''
            <div style="border:1px solid #e2e8f0; border-radius:12px; padding:1.5rem;
                 text-align:center; background:linear-gradient(135deg,#f8fafc,#f1f5f9);">
                <h4 style="margin:0 0 0.5rem 0;">{title}</h4>
                <p style="color:#64748b; font-size:0.9rem; margin:0;">{desc}</p>
            </div>''', unsafe_allow_html=True)


# --- Message History ---

def _render_message_history() -> None:
    messages = st.session_state.get("messages", [])

    for msg in messages:
        role = msg["role"]
        avatar = "🧑‍💻" if role == "user" else "🧠"
        with st.chat_message(role, avatar=avatar):
            st.markdown(msg["content"])
            # Render stored result if present
            if msg.get("result_key"):
                result = st.session_state.get(msg["result_key"])
                if result and isinstance(result, dict) and result.get("df") is not None:
                    _render_stored_result(result, msg["result_key"])


# --- Input ---

def _render_input() -> None:
    if not st.session_state.get("connected"):
        return
    question = st.chat_input("Ask a question about your data...", key="chat_input")
    if question:
        _handle_question(question)


def _handle_question(question: str) -> None:
    if "messages" not in st.session_state:
        st.session_state["messages"] = []

    st.session_state["messages"].append({"role": "user", "content": question})

    with st.chat_message("user", avatar="🧑‍💻"):
        st.markdown(question)

    # Detect if this is a data enrichment request
    enrich_keywords = ["add column", "create category", "assign", "enrich", "add a",
                       "create a", "pack band", "price band", "price segment",
                       "subcategory", "modify", "transform", "classify"]
    is_enrich = any(kw in question.lower() for kw in enrich_keywords)

    if is_enrich:
        _handle_enrichment(question)
    else:
        _handle_query(question)


def _handle_query(question: str) -> None:
    engine = _get_query_engine()
    if not engine:
        st.error("Please connect a data source and configure AI first.")
        return

    with st.chat_message("assistant", avatar="🧠"):
        with st.spinner("🤔 Thinking..."):
            result = engine.ask(question)

        if result.error:
            st.markdown(f"❌ {result.error}")
            st.session_state["messages"].append({"role": "assistant", "content": f"❌ {result.error}"})
            return

        # Show thinking
        if result.thinking:
            with st.expander("💭 Thinking", expanded=False):
                st.markdown(result.thinking)

        if result.answer_hint:
            st.markdown(f"**{result.answer_hint}**")

        if result.sql:
            st.markdown("**Generated SQL:**")
            st.code(result.sql, language="sql")

            # Auto-execute
            with st.spinner("⚡ Running query..."):
                result = engine.execute(result)

            if result.error:
                st.error(f"Execution error: {result.error}")
                st.session_state["messages"].append({"role": "assistant", "content": f"❌ {result.error}"})
                return

            if result.dataframe is not None and not result.dataframe.empty:
                rkey = f"result_{uuid.uuid4().hex[:8]}"
                stored = {
                    "df": result.dataframe,
                    "chart_spec": result.chart_spec,
                    "exec_time": result.execution_time_ms,
                    "sql": result.sql,
                    "question": question,
                }
                st.session_state[rkey] = stored
                _render_stored_result(stored, rkey)

                # Generate AI insights
                _render_insights(result.dataframe, question, result.sql)

                st.session_state["messages"].append({
                    "role": "assistant",
                    "content": result.answer_hint or "Here are your results.",
                    "result_key": rkey,
                })
                return

        st.session_state["messages"].append({
            "role": "assistant",
            "content": result.answer_hint or "Query generated.",
        })


def _handle_enrichment(question: str) -> None:
    with st.chat_message("assistant", avatar="🧠"):
        api_key = _get_groq_key()
        if not api_key:
            st.error("Groq API key required for data enrichment.")
            return

        connector = st.session_state.get("connector")
        if not connector:
            st.error("No data source connected.")
            return

        # Get the first table's data
        schema = connector.get_schema()
        table_name = list(schema.keys())[0]
        df = connector.execute_query(f"SELECT * FROM {table_name}")

        with st.spinner("🔧 AI is transforming your data..."):
            new_df, description, error = enrich_data(df, question, api_key)

        if error:
            st.error(f"Enrichment error: {error}")
            st.session_state["messages"].append({"role": "assistant", "content": f"❌ {error}"})
            return

        st.success(f"✅ {description}")
        st.markdown(f"**Added {len(new_df.columns) - len(df.columns)} new column(s)**")

        new_cols = [c for c in new_df.columns if c not in df.columns]
        if new_cols:
            st.markdown("New columns: " + ", ".join(f"`{c}`" for c in new_cols))

        # Update connector with enriched data
        connector._tables[table_name] = new_df
        connector._conn.unregister(table_name)
        connector._conn.register(table_name, new_df)
        st.session_state["schema"] = connector.get_schema()
        st.session_state["query_engine"] = None

        # Show preview
        rkey = f"enrich_{uuid.uuid4().hex[:8]}"
        stored = {"df": new_df.head(100), "chart_spec": {"type": "none"}, "exec_time": 0,
                  "sql": "Data Enrichment", "question": question}
        st.session_state[rkey] = stored
        _render_stored_result(stored, rkey)

        # Offer download of full enriched file
        st.markdown("---")
        st.markdown("**📥 Download enriched data:**")
        c1, c2 = st.columns(2)
        with c1:
            csv_bytes = new_df.to_csv(index=False).encode("utf-8")
            st.download_button("📥 CSV", data=csv_bytes, file_name="enriched_data.csv",
                              mime="text/csv", key=f"dl_enrich_csv_{rkey}", use_container_width=True)
        with c2:
            buf = io.BytesIO()
            new_df.to_excel(buf, index=False, engine="openpyxl")
            st.download_button("📥 Excel", data=buf.getvalue(), file_name="enriched_data.xlsx",
                              mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                              key=f"dl_enrich_xlsx_{rkey}", use_container_width=True)

        st.session_state["messages"].append({
            "role": "assistant", "content": f"✅ {description}",
            "result_key": rkey,
        })


# --- Result Rendering ---

def _render_stored_result(stored: dict, rkey: str) -> None:
    df = stored["df"]
    chart_spec = stored.get("chart_spec", {"type": "none"})
    exec_time = stored.get("exec_time", 0)

    stats = compute_quick_stats(df)
    if stats:
        mc = st.columns(4)
        with mc[0]:
            st.metric("Rows", f"{stats['rows']:,}")
        with mc[1]:
            st.metric("Columns", stats["columns"])
        with mc[2]:
            st.metric("Query Time", f"{exec_time:.0f}ms")
        with mc[3]:
            ns = stats.get("numeric_summary")
            if ns:
                first = list(ns.keys())[0]
                st.metric(f"Avg {first}", f"{ns[first]['mean']:,.2f}")

    tab_data, tab_chart, tab_export = st.tabs(["📊 Data", "📈 Chart", "💾 Export"])

    with tab_data:
        st.dataframe(df.head(500), use_container_width=True,
                     height=min(400, 35 * min(len(df), 15) + 38))

    with tab_chart:
        fig = create_chart(df, chart_spec)
        if fig:
            st.plotly_chart(fig, use_container_width=True, key=f"pc_{rkey}")
        else:
            st.info("No chart for this query. Build your own below:")
            _render_manual_chart_builder(df, rkey)

    with tab_export:
        _render_export(df, rkey)


def _render_insights(df: pd.DataFrame, question: str, sql: str) -> None:
    api_key = _get_groq_key()
    if not api_key:
        return

    with st.expander("🔍 AI Insights", expanded=True):
        with st.spinner("Generating insights..."):
            insights = generate_insights(df, question, sql, api_key)

        if insights.get("headline"):
            st.markdown(f"### 💡 {insights['headline']}")

        for i, insight in enumerate(insights.get("insights", []), 1):
            st.markdown(f"**{i}.** {insight}")

        suggestions = insights.get("suggested_questions", [])
        if suggestions:
            st.markdown("---")
            st.markdown("**💬 Follow-up questions:**")
            for q in suggestions:
                st.markdown(f"- {q}")


def _render_manual_chart_builder(df: pd.DataFrame, key_suffix: str) -> None:
    cols = list(df.columns)
    c1, c2, c3 = st.columns(3)
    with c1:
        chart_type = st.selectbox("Chart type", ["bar", "line", "pie", "scatter", "area"],
                                  key=f"mct_{key_suffix}")
    with c2:
        x_col = st.selectbox("X axis", cols, key=f"mx_{key_suffix}")
    with c3:
        y_col = st.selectbox("Y axis", cols, index=min(1, len(cols) - 1), key=f"my_{key_suffix}")

    if st.button("🎨 Generate Chart", key=f"gc_{key_suffix}"):
        spec = {"type": chart_type, "x": x_col, "y": y_col, "title": f"{y_col} by {x_col}"}
        fig = create_chart(df, spec)
        if fig:
            st.plotly_chart(fig, use_container_width=True, key=f"mcf_{key_suffix}")


def _render_export(df: pd.DataFrame, key_suffix: str) -> None:
    c1, c2 = st.columns(2)
    with c1:
        st.download_button("📥 Download CSV", data=df.to_csv(index=False).encode("utf-8"),
                          file_name="querymind_result.csv", mime="text/csv",
                          key=f"dc_{key_suffix}", use_container_width=True)
    with c2:
        buf = io.BytesIO()
        df.to_excel(buf, index=False, engine="openpyxl")
        st.download_button("📥 Download Excel", data=buf.getvalue(),
                          file_name="querymind_result.xlsx",
                          mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                          key=f"de_{key_suffix}", use_container_width=True)


# --- Helpers ---

def _get_query_engine():
    if st.session_state.get("query_engine"):
        return st.session_state["query_engine"]
    connector = st.session_state.get("connector")
    llm = st.session_state.get("llm_client")
    if connector and llm:
        engine = QueryEngine(connector=connector, llm=llm)
        st.session_state["query_engine"] = engine
        return engine
    return None


def _get_groq_key() -> str:
    key = st.session_state.get("groq_key", "")
    if not key:
        key = config.GROQ_API_KEY
    return key
