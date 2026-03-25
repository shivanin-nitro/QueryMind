# 🧠 QueryMind AI — AI Data Analyst

> Ask your data anything in plain English. Get SQL + interactive charts instantly.

![Python](https://img.shields.io/badge/Python-3.10+-blue)
![Streamlit](https://img.shields.io/badge/Streamlit-1.32+-red)
![License](https://img.shields.io/badge/License-MIT-green)

---

## What It Does

QueryMind AI turns natural language questions into SQL queries, executes them on your data, and returns interactive visualizations — all in a clean chat interface.

### Supported Data Sources

| Source | Type | Status |
|--------|------|--------|
| 📄 CSV | File upload | ✅ Ready |
| 📊 Excel (.xlsx) | File upload | ✅ Ready |
| 🏠 ClickHouse | Database | ✅ Ready |
| 🐘 PostgreSQL | Database | ✅ Ready |
| 🐬 MySQL | Database | ✅ Ready |
| 🔴 Amazon Redshift | Database | ✅ Ready |

### How It Works

```
You ask: "Show top 5 brands by revenue as a bar chart"
    ↓
AI generates SQL → Executes on your data → Returns interactive chart
```

1. **Upload** a CSV/Excel file or **connect** to a database
2. **Ask** questions in plain English
3. **Review** the generated SQL
4. **Execute** and see results as tables + charts
5. **Export** results as CSV or Excel

---

## Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Install Ollama (Local AI)

Download from [ollama.com](https://ollama.com), then pull a model:

```bash
ollama pull llama3
```

### 3. Run the App

```bash
streamlit run app.py
```

The app opens at `http://localhost:8501`.

---

## Project Structure

```
querymind-ai/
├── app.py                          # Main Streamlit app
├── config.py                       # Configuration
├── requirements.txt                # Dependencies
│
├── core/
│   ├── llm.py                      # LLM integration (Ollama / OpenAI)
│   ├── query_engine.py             # Question → SQL → Result pipeline
│   ├── visualizer.py               # Plotly chart generation
│   └── connectors/
│       ├── base.py                 # Abstract connector interface
│       ├── factory.py              # Connector factory
│       ├── file_connector.py       # CSV / Excel via DuckDB
│       ├── clickhouse_connector.py # ClickHouse
│       ├── postgres_connector.py   # PostgreSQL / Redshift
│       └── mysql_connector.py      # MySQL
│
├── ui/
│   ├── sidebar.py                  # Sidebar components
│   └── chat.py                     # Chat interface
│
├── utils/
│   └── helpers.py                  # Utility functions
│
└── assets/
    └── style.css                   # Custom styling
```

---

## Database Drivers

Install only the driver(s) you need:

```bash
# ClickHouse
pip install clickhouse-driver

# PostgreSQL / Redshift
pip install psycopg2-binary

# MySQL
pip install mysql-connector-python
```

---

## Using OpenAI Instead of Ollama

In the sidebar, switch the AI provider to **OpenAI** and enter your API key.
Or set environment variables:

```bash
set LLM_PROVIDER=openai
set OPENAI_API_KEY=sk-...
set OPENAI_MODEL=gpt-3.5-turbo
```

---

## Features

- **Natural Language to SQL** — Ask in English, get precise SQL
- **Multi-source** — CSV, Excel, ClickHouse, PostgreSQL, MySQL, Redshift
- **Interactive Charts** — Bar, line, pie, scatter, area, heatmap via Plotly
- **Manual Chart Builder** — Pick your own chart type, X/Y axes
- **Data Export** — Download results as CSV or Excel
- **Schema Explorer** — See all tables and columns in the sidebar
- **Chat History** — Conversational context for follow-up questions
- **Local AI** — Ollama keeps your data private, no cloud required
- **Clean UI** — Modern dark sidebar, chat interface, responsive layout

---

## Example Questions

Once your data is loaded, try:

- "Show the first 10 rows"
- "How many records are there?"
- "Top 5 brands by revenue as a bar chart"
- "Revenue trend by month as a line chart"
- "Distribution of categories as a pie chart"
- "Average price by city"
- "Show me outliers in the sales column"

---

## License

MIT — use it however you want.
