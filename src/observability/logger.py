import logging
import sys
from pythonjsonlogger import jsonlogger
import json
from .db import get_db

class SQLiteJSONHandler(logging.Handler):
    """Custom handler that writes structured JSON logs into our SQLite DB."""
    def emit(self, record):
        try:
            log_entry = self.format(record)
            log_dict = json.loads(log_entry)
            
            level = log_dict.pop('levelname', 'INFO')
            message = log_dict.pop('message', '')
            trace_id = log_dict.pop('trace_id', None)
            
            # Serialize the rest of the dict as extra JSON data
            extra_data = json.dumps(log_dict)
            
            with get_db() as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    INSERT INTO structured_logs (level, message, trace_id, extra_data)
                    VALUES (?, ?, ?, ?)
                ''', (level, message, trace_id, extra_data))
                conn.commit()
        except Exception:
            self.handleError(record)

def setup_logger(name="RAGOps", level=logging.INFO):
    """
    Sets up a structured JSON logger for the RAG pipeline.
    It logs to stdout (console) and to the local SQLite database.
    """
    logger = logging.getLogger(name)
    logger.setLevel(level)
    
    # Avoid duplicate handlers if setup_logger is called multiple times
    if logger.handlers:
        return logger

    # 1. Console Handler (JSON format for stdout)
    console_handler = logging.StreamHandler(sys.stdout)
    formatter = jsonlogger.JsonFormatter(
        '%(asctime)s %(levelname)s %(name)s %(message)s'
    )
    console_handler.setFormatter(formatter)
    
    # 2. SQLite DB Handler
    db_handler = SQLiteJSONHandler()
    db_handler.setFormatter(formatter)
    
    logger.addHandler(console_handler)
    logger.addHandler(db_handler)
    
    return logger

# Create a singleton logger instance
logger = setup_logger()
