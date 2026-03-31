import os
import sqlite3
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Dict, Any

# Ensure correct path for DummyRAGPipeline import
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from pipeline import DummyRAGPipeline
from observability.db import DB_PATH

app = FastAPI(title="RAGOps API", description="API backing the RAGOps Premium Frontend")

# Allow local frontend to chat with it
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

pipeline = DummyRAGPipeline()

class ChatRequest(BaseModel):
    query: str

class ChatResponse(BaseModel):
    response: str
    run_id: str
    latencies: Dict[str, float]
    cost: Dict[str, Any]

@app.post("/chat", response_model=ChatResponse)
def chat_endpoint(request: ChatRequest):
    try:
        # Run the pipeline
        answer = pipeline.run(request.query)
        
        # Gather metrics directly from the singleton trackers
        if not pipeline.metrics_tracker or not pipeline.cost_tracker:
            raise HTTPException(status_code=500, detail="Metrics trackers not initialized properly.")
            
        return ChatResponse(
            response=answer,
            run_id=pipeline.metrics_tracker.run_id,
            latencies=pipeline.metrics_tracker.get_latencies(),
            cost=pipeline.cost_tracker.get_summary()
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/metrics")
def get_metrics():
    """Fetches aggregated latency and quality metrics from SQLite."""
    if not os.path.exists(DB_PATH):
        return {"error": f"Database {DB_PATH} not found. Run a query first."}
    
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        # P50 / P95 requires calculating over rows, but for a quick endpoint we'll just return raw rows or simple aggregates
        # We will fetch up to 50 runs to return to the frontend to chart
        runs = conn.execute("SELECT * FROM pipeline_runs ORDER BY timestamp DESC LIMIT 50").fetchall()
        quality = conn.execute("SELECT * FROM quality_metrics LIMIT 50").fetchall()
        
        # basic averages
        agg = conn.execute("""
            SELECT 
                AVG(latency_total) as avg_latency, 
                SUM(total_cost) as lifetime_cost,
                SUM(failure)*1.0/COUNT(*) as failure_rate
            FROM pipeline_runs
        """).fetchone()
        
        return {
            "aggregate": dict(agg),
            "runs": [dict(r) for r in runs],
            "quality": [dict(q) for q in quality]
        }
    finally:
        conn.close()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("api:app", host="0.0.0.0", port=8000, reload=True)
