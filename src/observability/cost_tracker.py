class CostTracker:
    """
    Tracks token usage and computes the associated cost 
    based on predefined model pricing matrices.
    """
    
    PRICING = {
        "gpt-3.5-turbo": {"input": 0.0005, "output": 0.0015},
        "gpt-4-turbo": {"input": 0.0100, "output": 0.0300},
        "gpt-4o": {"input": 0.0050, "output": 0.0150},
    }
    
    def __init__(self, model_name: str):
        self.model_name = model_name
        self.tokens_input = 0
        self.tokens_output = 0

    def add_tokens(self, input_count: int, output_count: int):
        self.tokens_input += input_count
        self.tokens_output += output_count
        
    def calculate_cost(self) -> float:
        """Returns the total cost for the recorded tokens in USD."""
        rates = self.PRICING.get(self.model_name, {"input": 0, "output": 0})
        
        # If it's an unrecognized model or standard local model, default to 0
        if rates["input"] == 0 and rates["output"] == 0:
            return 0.0
            
        # prices are often per 1k tokens, so adjusting token count logic below.
        cost_in = (self.tokens_input / 1000) * rates["input"]
        cost_out = (self.tokens_output / 1000) * rates["output"]
        return cost_in + cost_out
    
    def get_summary(self) -> dict:
        return {
            "model": self.model_name,
            "input_tokens": self.tokens_input,
            "output_tokens": self.tokens_output,
            "total_cost": self.calculate_cost()
        }
