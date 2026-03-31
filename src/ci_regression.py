import sys
import os

# Add local src to path to import pipeline and db
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from pipeline import DummyRAGPipeline
from observability.db import get_db

EVALUATION_DATASET = [
    {"query": "What is LangFuse?", "expected": "An open source LLM engineering platform."},
    {"query": "How do you calculate ML loss?", "expected": "I don't know"},
    {"query": "Does the system support tracing?", "expected": "Yes, it supports tracing."},
    {"query": "What are the token limits?", "expected": "I don't know"},
    {"query": "How is cost calculated?", "expected": "Based on input and output tokens."}
]

# Evaluation Thresholds
THRESHOLDS = {
    "min_faithfulness": 0.85,
    "max_avg_latency": 2.5,
    "max_failure_rate": 0.40 # we expect 2/5 to fail in this dummy set based on prompt knowledge
}

def run_evaluation_suite():
    print("🚀 Starting CI/CD Regression Gating Evaluation on RAG Pipeline...")
    pipeline = DummyRAGPipeline()
    
    run_ids = []
    
    for i, item in enumerate(EVALUATION_DATASET):
        print(f"\\n[{i+1}/{len(EVALUATION_DATASET)}] Evaluating Query: '{item['query']}'")
        # Run pipeline (automatically logs to db)
        pipeline.run(item['query'])
        # Store trace IDs to fetch results
        run_ids.append(pipeline.metrics_tracker.run_id)

    print("\\n\\n📊 Evaluation complete. Aggregating metrics from Database...")
    
    # Query Database for results of these runs
    with get_db() as conn:
        placeholders = ','.join(['?']*len(run_ids))
        
        # Latency & Failures
        pipeline_stats = conn.execute(f'''
            SELECT AVG(latency_total), SUM(failure) 
            FROM pipeline_runs 
            WHERE run_id IN ({placeholders})
        ''', run_ids).fetchone()
        
        avg_latency = pipeline_stats[0]
        failures = pipeline_stats[1]
        failure_rate = failures / len(run_ids)
        
        # Quality Metrics
        quality_stats = conn.execute(f'''
            SELECT AVG(faithfulness), AVG(answer_relevance)
            FROM quality_metrics
            WHERE run_id IN ({placeholders})
        ''', run_ids).fetchone()
        
        avg_faithfulness = quality_stats[0]
        
    print(f"--- Results ---")
    print(f"Avg Faithfulness:  {avg_faithfulness:.2f} (Required: > {THRESHOLDS['min_faithfulness']})")
    print(f"Avg Latency:       {avg_latency:.2fs} (Required: < {THRESHOLDS['max_avg_latency']}s)")
    print(f"Failure Rate:      {failure_rate*100:.1f}% (Required: < {THRESHOLDS['max_failure_rate']*100}%)")
    
    # Assert Thresholds
    errors = []
    if avg_faithfulness < THRESHOLDS["min_faithfulness"]:
        errors.append(f"❌ Faithfulness threshold failed: {avg_faithfulness:.2f} < {THRESHOLDS['min_faithfulness']}")
    else:
        print("✅ Faithfulness PASSED")
        
    if avg_latency > THRESHOLDS["max_avg_latency"]:
        errors.append(f"❌ Latency threshold failed: {avg_latency:.2f} > {THRESHOLDS['max_avg_latency']}")
    else:
        print("✅ Latency PASSED")
        
    if failure_rate > THRESHOLDS["max_failure_rate"]:
        errors.append(f"❌ Failure rate threshold failed: {failure_rate*100:.1f}% > {THRESHOLDS['max_failure_rate']*100}%")
    else:
        print("✅ Failure rate PASSED")
        
    if errors:
        print("\\n🚨 Regression Evaluation FAILED! Preventing deployment.")
        for err in errors:
            print(err)
        sys.exit(1)
        
    print("\\n🎉 All Regression tests passed perfectly! Deployment allowed.")
    sys.exit(0)

if __name__ == "__main__":
    run_evaluation_suite()
