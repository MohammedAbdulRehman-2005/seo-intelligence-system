import json
import logging
import time
from logging.handlers import RotatingFileHandler
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response
from app.core.config import get_settings

settings = get_settings()
LOG_FILE = "seo_system.log"

class JSONFormatter(logging.Formatter):
    def format(self, record):
        log_obj = {
            "timestamp": self.formatTime(record, self.datefmt),
            "level": record.levelname,
            "name": record.name,
            "message": record.getMessage(),
        }
        if hasattr(record, "event"):
            log_obj["event"] = record.event
        if hasattr(record, "model"):
            log_obj["model"] = record.model
        if hasattr(record, "inputs"):
            log_obj["inputs"] = record.inputs
        if hasattr(record, "output"):
            log_obj["output"] = record.output
        if hasattr(record, "ms"):
            log_obj["ms"] = record.ms
            
        return json.dumps(log_obj)

class ColoredFormatter(logging.Formatter):
    COLORS = {
        'WARNING': '\033[93m',
        'INFO': '\033[92m',
        'DEBUG': '\033[94m',
        'CRITICAL': '\033[91m',
        'ERROR': '\033[91m'
    }
    RESET = '\033[0m'
    
    def format(self, record):
        color = self.COLORS.get(record.levelname, self.RESET)
        record.msg = f"{color}{record.msg}{self.RESET}"
        return super().format(record)

def setup_logging():
    root_logger = logging.getLogger()
    
    # Clear existing handlers
    if root_logger.hasHandlers():
        root_logger.handlers.clear()
        
    is_prod = settings.environment != "development"
    # Set level: DEBUG in dev, INFO in prod
    level = logging.INFO if is_prod else logging.DEBUG
    root_logger.setLevel(level)

    # File Handler - always JSON rotating 5MB max 3 backups
    file_handler = RotatingFileHandler(LOG_FILE, maxBytes=5*1024*1024, backupCount=3)
    file_handler.setFormatter(JSONFormatter())
    root_logger.addHandler(file_handler)

    # Console Handler
    console_handler = logging.StreamHandler()
    if is_prod:
        console_handler.setFormatter(JSONFormatter())
    else:
        # Colored pretty formatter in development
        formatter = ColoredFormatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
        console_handler.setFormatter(formatter)
    root_logger.addHandler(console_handler)

    # Silences noisy libraries
    logging.getLogger("sqlalchemy.engine").setLevel(logging.WARNING)
    logging.getLogger("prophet").setLevel(logging.WARNING)
    logging.getLogger("cmdstanpy").setLevel(logging.WARNING)

    return logging.getLogger(__name__)

def log_prediction_event(predictor_name: str, inputs: dict, output: dict, duration_ms: float):
    logger = logging.getLogger("ml.predictions")
    logger.info(
        f"Prediction event: {predictor_name}", 
        extra={
            "event": "prediction", 
            "model": predictor_name, 
            "inputs": inputs, 
            "output": output, 
            "ms": duration_ms
        }
    )

class RequestLoggingMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next) -> Response:
        skip_paths = ["/health", "/docs", "/openapi.json"]
        
        if request.url.path in skip_paths:
            return await call_next(request)
            
        start_time = time.time()
        logger = logging.getLogger("api.requests")
        
        response = await call_next(request)
        
        duration_ms = (time.time() - start_time) * 1000
        logger.info(
            f"{request.method} {request.url.path} - {response.status_code} - {duration_ms:.2f}ms",
            extra={
                "event": "api_request",
                "method": request.method,
                "path": request.url.path,
                "status_code": response.status_code,
                "ms": duration_ms
            }
        )
        return response
