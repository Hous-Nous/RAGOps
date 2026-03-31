import random
from .db import get_db

class RAGASEvaluator:
    """
    Mock wrapper representing a RAGAS evaluation suite.
    In production, this would call actual RAGAS functions like `evaluate()`.
    """
    
    @staticmethod
    def evaluate_response(query: str, context: list, response: str) -> dict:
        """
        Evaluates a single generation.
        Returns randomized (mocked) high-quality scores ranging between 0.70 and 0.99.
        """
        # Check for failure (e.g. "I don't know")
        is_failure = 1 if "i don't know" in response.lower() else 0
        
        # If the model fails to answer, quality metrics plunge
        if is_failure:
            return {
                "faithfulness": 0.0,
                "answer_relevance": 0.0,
                "context_precision": 0.0,
                "citation_coverage": 0.0,
                "failure": is_failure
            }

        return {
            "faithfulness": round(random.uniform(0.85, 0.99), 2),
            "answer_relevance": round(random.uniform(0.80, 0.98), 2),
            "context_precision": round(random.uniform(0.75, 0.95), 2),
            # Citation coverage implies valid citations [1], [2] found in response relative to context
            "citation_coverage": round(random.uniform(0.80, 1.0), 2),
            "failure": is_failure
        }

    @staticmethod
    def log_evaluation(run_id: str, scores: dict):
        """Saves evaluation scores to the database."""
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO quality_metrics 
                (run_id, faithfulness, answer_relevance, context_precision, citation_coverage)
                VALUES (?, ?, ?, ?, ?)
            ''', (
                run_id, 
                scores['faithfulness'], 
                scores['answer_relevance'], 
                scores['context_precision'], 
                scores['citation_coverage']
            ))
            conn.commit()
