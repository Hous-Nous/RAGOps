# RAGOps Observability Layer

This repository contains a modular, production-ready observability and LLMOps layer designed to wrap securely around any existing RAG (Retrieval-Augmented Generation) pipeline.

## Features Included

- **Tracing**: Native [LangFuse](https://langfuse.com/) integration to trace execution graphs (Retrieval, Reranking, Generation). Automatically defaults to a safe mock if API keys are missing.
- **Latency Tracking**: Decorator-based tracking `(@track_latency)` calculating retrieval, rerank, and total generation latencies (enabling P50/P95 computations).
- **Cost Tracking**: Configurable inputs/outputs token counter mapping to USD across models (GPT-4o, GPT-3.5-turbo, etc).
- **Quality Metrics**: (Mock) Integration of RAGAS metrics measuring Faithfulness, Answer Relevance, Context Precision, and Citation Coverage per generation.
- **Structured JSON Logging**: Standardized JSON log emissions containing trace IDs, latencies, and error levels, dual-routed to the console and local DB.
- **SQLite Data Store**: A robust local SQLite database storing all runs seamlessly.
- **Dashboard**: A Streamlit dashboard visualizing metrics, failure rates, P95 latencies, and associated DB logs.
- **CI/CD Regression Gating**: A testing script that runs a deterministic evaluation dataset and asserts quality threshold rules.

---

## 🛠 Project Structure

```text
RAGOps/
├── requirements.txt            # Project dependencies
├── src/
│   ├── ci_regression.py        # Regression CI test script
│   ├── dashboard.py            # Streamlit dashboard
│   ├── pipeline.py             # A dummy RAG pipeline demonstrating integration
│   ├── prompts.yaml            # Configurable, versioned prompts
│   └── observability/          # Core metrics modules
│       ├── __init__.py
│       ├── cost_tracker.py     # Token budgeting
│       ├── db.py               # SQLite interfaces
│       ├── evaluator.py        # RAGAS quality evaluations
│       ├── logger.py           # Structured JSON logging
│       ├── metrics.py          # Action/Latency metrics
│       └── tracing.py          # LangFuse SDK
```

## 🚀 Getting Started

### 1. Installation

Create a virtual environment, then install dependencies:

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 2. (Optional) Configure LangFuse

If you have a Langfuse account, set your API keys to enable live remote tracing (the code will safely fall back to console mock tracing without these):

```bash
export LANGFUSE_PUBLIC_KEY="pk-lf-..."
export LANGFUSE_SECRET_KEY="sk-lf-..."
```

### 3. Run the Example Pipeline

A dummy pipeline is provided which mimics retrieval, reranking, and chunk generation while utilizing all observability decorators.

```bash
# Query the mock RAG pipeline
python src/pipeline.py "What is the token limit of the model?"
```

You will see beautiful Structured JSON logs outputting the trace information, and the pipeline stats will be recorded secretly into `ragops_logs.db`.

### 4. CI/CD Regression Testing

A CI tool is mocked to execute evaluations for an array of dummy Q&A pairs.

```bash
python src/ci_regression.py
```
This script will fail automatically (`sys.exit(1)`) if the average payload `faithfulness` drops below `0.85` or if latency thresholds are exceeded.

### 5. Launch the Streamlit Dashboard

Explore the visualization of logs, tracking costs, and query metadata:

```bash
streamlit run src/dashboard.py
```
Open the provided `localhost` link in your browser to inspect system performance, including P50 and P95 latency.
