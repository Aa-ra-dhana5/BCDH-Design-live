"""
Centralized Logging Configuration
Writes all logs to logs/app.log for easy debugging
"""

import logging
import os
from pathlib import Path
from datetime import datetime

# Create logs directory
LOG_DIR = Path(__file__).parent.parent / 'logs'
LOG_DIR.mkdir(exist_ok=True)

LOG_FILE = LOG_DIR / 'app.log'

# Create formatter
formatter = logging.Formatter(
    '%(asctime)s | %(levelname)-8s | %(name)s | %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)

# File handler - logs everything
file_handler = logging.FileHandler(LOG_FILE, encoding='utf-8')
file_handler.setLevel(logging.DEBUG)
file_handler.setFormatter(formatter)

# Console handler - logs INFO and above
console_handler = logging.StreamHandler()
console_handler.setLevel(logging.INFO)
console_handler.setFormatter(formatter)

def setup_logging():
    """Configure logging for the entire application"""
    # Get root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.DEBUG)

    # Remove existing handlers to avoid duplicates
    root_logger.handlers.clear()

    # Add our handlers
    root_logger.addHandler(file_handler)
    root_logger.addHandler(console_handler)

    # Log startup
    logging.info("="*60)
    logging.info(f"Application started at {datetime.now().isoformat()}")
    logging.info(f"Log file: {LOG_FILE}")
    logging.info("="*60)

    return LOG_FILE

def get_logger(name: str) -> logging.Logger:
    """Get a logger with the specified name"""
    return logging.getLogger(name)

def log_error(message: str, exc_info=True):
    """Log an error with full traceback"""
    logging.error(message, exc_info=exc_info)

def log_api_call(endpoint: str, method: str, status_code: int, response_text: str = None):
    """Log API calls for debugging"""
    logger = logging.getLogger('api')
    logger.info(f"{method} {endpoint} -> {status_code}")
    if response_text and status_code >= 400:
        logger.debug(f"Response: {response_text[:500]}")
