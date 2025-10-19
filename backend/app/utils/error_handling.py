"""
FactFinder AI - Comprehensive Error Handling Module
Provides centralized error handling, logging, and graceful degradation.
"""

import logging
import sys
from typing import Optional, Any
from functools import wraps
import traceback

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)

logger = logging.getLogger("factfinder")

def safe_import(module_name: str, package_name: Optional[str] = None) -> Optional[Any]:
    """
    Safely import a module with fallback handling.
    
    Args:
        module_name: Name of the module to import
        package_name: Optional package name for better error messages
        
    Returns:
        The imported module or None if import fails
    """
    try:
        return __import__(module_name)
    except ImportError as e:
        pkg = package_name or module_name
        logger.warning(f"Optional dependency '{pkg}' not installed: {e}")
        logger.info(f"Install with: pip install {pkg}")
        return None
    except Exception as e:
        logger.error(f"Error importing {module_name}: {e}")
        return None

def with_fallback(fallback_value=None, log_error=True):
    """
    Decorator to provide fallback values on exceptions.
    
    Args:
        fallback_value: Value to return if function raises an exception
        log_error: Whether to log the error
    """
    def decorator(func):
        @wraps(func)
        async def async_wrapper(*args, **kwargs):
            try:
                return await func(*args, **kwargs)
            except Exception as e:
                if log_error:
                    logger.error(f"Error in {func.__name__}: {e}")
                    logger.debug(traceback.format_exc())
                return fallback_value
        
        @wraps(func)
        def sync_wrapper(*args, **kwargs):
            try:
                return func(*args, **kwargs)
            except Exception as e:
                if log_error:
                    logger.error(f"Error in {func.__name__}: {e}")
                    logger.debug(traceback.format_exc())
                return fallback_value
        
        # Return appropriate wrapper based on function type
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        return sync_wrapper
    
    return decorator

def validate_environment() -> dict:
    """
    Validate environment configuration and return status.
    
    Returns:
        Dict with validation results
    """
    import os
    
    results = {
        "llm_available": False,
        "search_available": False,
        "vector_db_available": False,
        "metadata_db_available": False,
        "warnings": []
    }
    
    # Check LLM keys
    if os.getenv("OPENAI_API_KEY") or os.getenv("GEMINI_API_KEY"):
        results["llm_available"] = True
    else:
        results["warnings"].append("No LLM API keys configured - extractive summarization only")
    
    # Check search keys
    if os.getenv("TAVILY_API_KEY") or os.getenv("SERPAPI_API_KEY"):
        results["search_available"] = True
    else:
        results["warnings"].append("No premium search keys - using DuckDuckGo only")
    
    # Check vector DB
    if os.getenv("QDRANT_URL") or os.getenv("PINECONE_API_KEY"):
        results["vector_db_available"] = True
    else:
        results["warnings"].append("No vector database configured - semantic search disabled")
    
    # Check metadata DB
    if os.getenv("PG_DSN"):
        results["metadata_db_available"] = True
    else:
        results["warnings"].append("No PostgreSQL configured - metadata logging disabled")
    
    return results

# Make asyncio available for the decorator
import asyncio
