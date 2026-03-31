import time
from functools import wraps
from .db import insert_pipeline_run

class MetricsTracker:
    """
    Tracks and aggregates latency across the RAG pipeline.
    Useful for decorating functions to compute step durations.
    """
    
    def __init__(self, run_id: str):
        self.run_id = run_id
        self.latencies = {
            'latency_retrieval': 0.0,
            'latency_rerank': 0.0,
            'latency_llm': 0.0,
            'latency_total': 0.0
        }
    
    def record(self, step_name: str, duration_sec: float):
        if step_name in self.latencies:
            self.latencies[step_name] = duration_sec

    def get_latencies(self):
        return self.latencies


def track_latency(step_name: str):
    """
    Decorator to wrap a pipeline step and record its latency.
    Expects the instance `self` to have an initialized `self.metrics_tracker`.
    """
    def decorator(func):
        @wraps(func)
        def wrapper(self, *args, **kwargs):
            start_time = time.time()
            result = func(self, *args, **kwargs)
            duration = time.time() - start_time
            
            # Record it if the calling class has a metrics_tracker
            if hasattr(self, 'metrics_tracker') and self.metrics_tracker:
                self.metrics_tracker.record(step_name, duration)
                
            return result
        return wrapper
    return decorator
