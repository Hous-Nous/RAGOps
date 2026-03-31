import sqlite3
import os
import json
from datetime import datetime
from contextlib import contextmanager

DB_PATH = os.environ.get("RAGOPS_DB_PATH", "ragops_logs.db")

def init_db():
    """Initializes the SQLite database with tracking tables."""
    with get_db() as conn:
        cursor = conn.cursor()
        
        # Table for pipeline run metrics (latency, cost, etc)
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS pipeline_runs (
            run_id TEXT PRIMARY KEY,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            query TEXT,
            response TEXT,
            latency_retrieval REAL,
            latency_rerank REAL,
            latency_llm REAL,
            latency_total REAL,
            input_tokens INTEGER,
            output_tokens INTEGER,
            total_cost REAL,
            failure INTEGER DEFAULT 0
        )
        ''')
        
        # Table for quality evaluation metrics
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS quality_metrics (
            run_id TEXT,
            faithfulness REAL,
            answer_relevance REAL,
            context_precision REAL,
            citation_coverage REAL,
            FOREIGN KEY (run_id) REFERENCES pipeline_runs (run_id)
        )
        ''')

        # Table for raw structured logs
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS structured_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            level TEXT,
            message TEXT,
            trace_id TEXT,
            extra_data TEXT
        )
        ''')
        conn.commit()

@contextmanager
def get_db():
    """Context manager for database connections"""
    conn = sqlite3.connect(DB_PATH)
    try:
        yield conn
    finally:
        conn.close()

# Initialize DB on import
init_db()

def insert_pipeline_run(run_data: dict):
    """Inserts pipeline metrics into the SQLite DB."""
    fields = ['run_id', 'query', 'response', 'latency_retrieval', 'latency_rerank', 
              'latency_llm', 'latency_total', 'input_tokens', 'output_tokens', 'total_cost', 'failure']
    
    values = [run_data.get(f) for f in fields]
    
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute(f'''
            INSERT INTO pipeline_runs ({','.join(fields)}) 
            VALUES ({','.join(['?']*len(fields))})
        ''', values)
        conn.commit()
