import os
from langfuse import Langfuse
from langfuse.decorators import observe, langfuse_context
from .logger import setup_logger

logger = setup_logger("Tracing")

# Check if LangFuse keys exist, else we create a mock/stub singleton
_LL_MOCK_FALLBACK = not (os.environ.get("LANGFUSE_PUBLIC_KEY") and os.environ.get("LANGFUSE_SECRET_KEY"))

_langfuse = None

def get_langfuse():
    """Returns the LangFuse client or None if mock."""
    global _langfuse
    if _LL_MOCK_FALLBACK:
        if _langfuse is None:
            logger.warning("LangFuse keys not found. Running with tracing disabled (mocking trace calls).")
        return None
    
    if _langfuse is None:
        _langfuse = Langfuse()
    return _langfuse

class Tracer:
    """
    A layer handling programmatic tracing. 
    It delegates to Langfuse if keys are present, doing nothing otherwise.
    """
    def __init__(self, session_id: str = None):
        self.session_id = session_id
        self.client = get_langfuse()
        
    def trace_generation(self, **kwargs):
        if self.client:
            self.client.generation(**kwargs)
    
    def flush(self):
        if self.client:
             self.client.flush()

# We can also expose the decorator. 
# Langfuse's `@observe()` safely no-ops if no keys are set, but still requires the library.
def trace_step(name: str):
    """Decorator injecting langfuse context."""
    return observe(as_type="span", name=name)
