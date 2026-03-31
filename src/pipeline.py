import time
import uuid
import yaml
import json

import sys
import os

# Ensure src/ is in the python path for direct script execution
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from observability.logger import logger
from observability.tracing import Tracer, trace_step
from observability.metrics import MetricsTracker, track_latency
from observability.cost_tracker import CostTracker
from observability.evaluator import RAGASEvaluator
from observability.db import insert_pipeline_run

def load_prompt_config(path=os.path.join(os.path.dirname(__file__), 'prompts.yaml')):
    with open(path, 'r') as f:
        return yaml.safe_load(f)

class DummyRAGPipeline:
    """
    A Mock RAG Pipeline demonstrating how to inject the Observability Layer.
    """
    def __init__(self):
        self.config = load_prompt_config()
        self.model = self.config['defaults']['model']
        
        # Dynamic run state
        self.metrics_tracker = None
        self.cost_tracker = None
        self.tracer = None

    @trace_step("retrieval")
    @track_latency("latency_retrieval")
    def retrieve(self, query: str) -> list:
        logger.info("Executing retrieval", extra={"query": query})
        time.sleep(0.3)  # mock latency
        return ["Doc1: LangFuse is an open source LLM engineering platform.", 
                "Doc2: It features tracing and metrics."]

    @trace_step("reranking")
    @track_latency("latency_rerank")
    def rerank(self, documents: list, query: str) -> list:
        logger.info("Executing reranking", extra={"doc_count": len(documents)})
        time.sleep(0.15)  # mock latency
        return sorted(documents, reverse=True) # mock reranking logic

    @trace_step("generation")
    @track_latency("latency_llm")
    def generate(self, query: str, context: list) -> str:
        prompt_template = self.config['system_prompt']['template']
        prompt_version = self.config['system_prompt']['version']
        
        compiled_prompt = prompt_template.format(
            context="\\n".join(context), 
            question=query
        )
        
        logger.info("Calling LLM", extra={
            "model": self.model, 
            "prompt_version": prompt_version
        })
        
        # Call Local Ollama Instance
        try:
            import urllib.request
            import json
            
            # Allow fallback to specific ollama model if specified, else use llama3
            ollama_model = self.config['defaults'].get('ollama_model', 'llama3')
            
            req = urllib.request.Request(
                "http://localhost:11434/api/generate",
                data=json.dumps({
                    "model": ollama_model,
                    "prompt": compiled_prompt,
                    "stream": False,
                    "options": {
                        "temperature": self.config['defaults'].get('temperature', 0.1)
                    }
                }).encode('utf-8'),
                headers={'Content-Type': 'application/json'}
            )
            
            with urllib.request.urlopen(req) as response:
                result = json.loads(response.read().decode('utf-8'))
                
            response_text = result.get('response', '')
            input_tokens = result.get('prompt_eval_count', 0)
            output_tokens = result.get('eval_count', 0)
            
        except Exception as e:
            logger.error(f"Ollama generation failed: {e}. Falling back to mock.")
            # Fallback mock if Ollama isn't running
            time.sleep(1.2)
            response_text = "LangFuse is an open-source platform for LLM engineering featuring tracing. [1]"
            input_tokens = 150
            output_tokens = 45
        
        # Log to tracer
        if self.tracer:
            self.tracer.trace_generation(
                name="llm_generation",
                model=self.model,
                prompt=compiled_prompt,
                completion=response_text
            )
            
        # Add actual Ollama tokens to cost tracker
        if self.cost_tracker:
            self.cost_tracker.add_tokens(input_count=input_tokens, output_count=output_tokens)
            
        return response_text

    def run(self, query: str):
        # 1. Initialize per-request observability context
        run_id = str(uuid.uuid4())
        self.tracer = Tracer(session_id=run_id)
        self.metrics_tracker = MetricsTracker(run_id)
        self.cost_tracker = CostTracker(model_name=self.model)
        
        logger.info("Starting RAG Pipeline request", extra={"trace_id": run_id, "query": query})
        
        start_total = time.time()

        # 2. Execute Pipeline Operations
        docs = self.retrieve(query)
        reranked_docs = self.rerank(docs, query)
        response = self.generate(query, reranked_docs)

        # 3. Finalize Metrics & Costs
        duration_total = time.time() - start_total
        self.metrics_tracker.record("latency_total", duration_total)
        
        cost_summary = self.cost_tracker.get_summary()
        latencies = self.metrics_tracker.get_latencies()
        
        # 4. Evaluate Generation Quality (Mock RAGAS)
        quality_scores = RAGASEvaluator.evaluate_response(query, reranked_docs, response)
        RAGASEvaluator.log_evaluation(run_id, quality_scores)
        
        # 5. Flush Pipeline Log to DB
        run_data = {
            "run_id": run_id,
            "query": query,
            "response": response,
            "input_tokens": cost_summary['input_tokens'],
            "output_tokens": cost_summary['output_tokens'],
            "total_cost": cost_summary['total_cost'],
            "failure": quality_scores['failure']
        }
        run_data.update(latencies)
        insert_pipeline_run(run_data)
        
        if self.tracer:
            self.tracer.flush()

        logger.info("Pipeline request completed", extra={
            "trace_id": run_id,
            "latency_total": duration_total,
            "total_cost": cost_summary['total_cost'],
            "faithfulness": quality_scores['faithfulness']
        })

        return response

if __name__ == "__main__":
    import sys
    # Add project root to PYTHONPATH dynamically if ran directly
    import os
    sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
    
    pipeline = DummyRAGPipeline()
    query = "What is LangFuse?" if len(sys.argv) < 2 else sys.argv[1]
    
    print(f"\\n[RAGOps] Querying pipeline: '{query}'")
    answer = pipeline.run(query)
    print(f"[RAGOps] Answer: {answer}\\n")
