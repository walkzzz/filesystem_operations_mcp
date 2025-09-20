"""Utility decorators for error handling, logging, and performance monitoring."""

import asyncio
import functools
import logging
import time
import traceback
from typing import Any, Callable, Dict, Optional, Union

from .logging_config import log_performance, log_security_event, log_audit_trail
from .error_handling import ErrorHandler
from ..models.data_models import OperationResult, ErrorCodes


def handle_errors(
    operation_name: str,
    log_errors: bool = True,
    return_operation_result: bool = True,
    security_sensitive: bool = False
):
    """Decorator for comprehensive error handling.
    
    Args:
        operation_name: Name of the operation for logging
        log_errors: Whether to log errors
        return_operation_result: Whether to return OperationResult on error
        security_sensitive: Whether this is a security-sensitive operation
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        async def async_wrapper(*args, **kwargs) -> Any:
            logger = logging.getLogger(func.__module__)
            
            try:
                if security_sensitive:
                    log_security_event("operation_start", {
                        "operation": operation_name,
                        "function": func.__name__,
                        "args_count": len(args),
                        "kwargs_keys": list(kwargs.keys())
                    })
                
                result = await func(*args, **kwargs)
                
                if security_sensitive:
                    log_security_event("operation_success", {
                        "operation": operation_name,
                        "function": func.__name__
                    })
                
                return result
                
            except Exception as e:
                error_info = {
                    "operation": operation_name,
                    "function": func.__name__,
                    "error_type": type(e).__name__,
                    "error_message": str(e),
                    "args": str(args)[:200],  # Truncate for logging
                    "kwargs": str(kwargs)[:200]
                }
                
                if log_errors:
                    logger.error(
                        f"Error in {operation_name}: {str(e)}",
                        extra=error_info,
                        exc_info=True
                    )
                
                if security_sensitive:
                    log_security_event("operation_error", {
                        "operation": operation_name,
                        "function": func.__name__,
                        "error_type": type(e).__name__,
                        "error_message": str(e)
                    })
                
                if return_operation_result:
                    return ErrorHandler.create_error_result(
                        message=f"Error in {operation_name}: {str(e)}",
                        error_code=ErrorCodes.OPERATION_FAILED,
                        data=error_info
                    )
                else:
                    raise
        
        @functools.wraps(func)
        def sync_wrapper(*args, **kwargs) -> Any:
            logger = logging.getLogger(func.__module__)
            
            try:
                if security_sensitive:
                    log_security_event("operation_start", {
                        "operation": operation_name,
                        "function": func.__name__,
                        "args_count": len(args),
                        "kwargs_keys": list(kwargs.keys())
                    })
                
                result = func(*args, **kwargs)
                
                if security_sensitive:
                    log_security_event("operation_success", {
                        "operation": operation_name,
                        "function": func.__name__
                    })
                
                return result
                
            except Exception as e:
                error_info = {
                    "operation": operation_name,
                    "function": func.__name__,
                    "error_type": type(e).__name__,
                    "error_message": str(e),
                    "args": str(args)[:200],
                    "kwargs": str(kwargs)[:200]
                }
                
                if log_errors:
                    logger.error(
                        f"Error in {operation_name}: {str(e)}",
                        extra=error_info,
                        exc_info=True
                    )
                
                if security_sensitive:
                    log_security_event("operation_error", {
                        "operation": operation_name,
                        "function": func.__name__,
                        "error_type": type(e).__name__,
                        "error_message": str(e)
                    })
                
                if return_operation_result:
                    return ErrorHandler.create_error_result(
                        message=f"Error in {operation_name}: {str(e)}",
                        error_code=ErrorCodes.OPERATION_FAILED,
                        data=error_info
                    )
                else:
                    raise
        
        # Return appropriate wrapper based on function type
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        else:
            return sync_wrapper
    
    return decorator


def measure_performance(
    operation_name: str,
    log_slow_operations: bool = True,
    slow_threshold: float = 1.0,
    include_args: bool = False
):
    """Decorator for performance measurement and logging.
    
    Args:
        operation_name: Name of the operation for logging
        log_slow_operations: Whether to log slow operations
        slow_threshold: Threshold in seconds for considering operation slow
        include_args: Whether to include function arguments in performance logs
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        async def async_wrapper(*args, **kwargs) -> Any:
            start_time = time.time()
            
            try:
                result = await func(*args, **kwargs)
                duration = time.time() - start_time
                
                # Prepare performance data
                perf_data = {
                    "function": func.__name__,
                    "module": func.__module__
                }
                
                if include_args:
                    perf_data.update({
                        "args_count": len(args),
                        "kwargs_keys": list(kwargs.keys())
                    })
                
                # Log performance
                log_performance(operation_name, duration, **perf_data)
                
                # Log slow operations
                if log_slow_operations and duration > slow_threshold:
                    logger = logging.getLogger(func.__module__)
                    logger.warning(
                        f"Slow operation detected: {operation_name} took {duration:.3f}s",
                        extra={
                            "operation": operation_name,
                            "duration": duration,
                            "threshold": slow_threshold,
                            **perf_data
                        }
                    )
                
                return result
                
            except Exception as e:
                duration = time.time() - start_time
                log_performance(f"{operation_name}_failed", duration, error=str(e))
                raise
        
        @functools.wraps(func)
        def sync_wrapper(*args, **kwargs) -> Any:
            start_time = time.time()
            
            try:
                result = func(*args, **kwargs)
                duration = time.time() - start_time
                
                # Prepare performance data
                perf_data = {
                    "function": func.__name__,
                    "module": func.__module__
                }
                
                if include_args:
                    perf_data.update({
                        "args_count": len(args),
                        "kwargs_keys": list(kwargs.keys())
                    })
                
                # Log performance
                log_performance(operation_name, duration, **perf_data)
                
                # Log slow operations
                if log_slow_operations and duration > slow_threshold:
                    logger = logging.getLogger(func.__module__)
                    logger.warning(
                        f"Slow operation detected: {operation_name} took {duration:.3f}s",
                        extra={
                            "operation": operation_name,
                            "duration": duration,
                            "threshold": slow_threshold,
                            **perf_data
                        }
                    )
                
                return result
                
            except Exception as e:
                duration = time.time() - start_time
                log_performance(f"{operation_name}_failed", duration, error=str(e))
                raise
        
        # Return appropriate wrapper based on function type
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        else:
            return sync_wrapper
    
    return decorator


def audit_operation(
    action: str,
    resource_param: str = "path",
    user_param: Optional[str] = None,
    include_result: bool = True
):
    """Decorator for audit trail logging.
    
    Args:
        action: Action being performed
        resource_param: Parameter name that contains the resource path
        user_param: Parameter name that contains the user (optional)
        include_result: Whether to include operation result in audit log
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        async def async_wrapper(*args, **kwargs) -> Any:
            # Extract resource and user from parameters
            resource = kwargs.get(resource_param, "unknown")
            user = kwargs.get(user_param, "system") if user_param else "system"
            
            try:
                result = await func(*args, **kwargs)
                
                # Determine result status
                if isinstance(result, OperationResult):
                    result_status = "success" if result.success else "failure"
                    audit_data = {"error_code": result.error_code} if not result.success else {}
                else:
                    result_status = "success"
                    audit_data = {}
                
                if include_result and isinstance(result, OperationResult):
                    audit_data["message"] = result.message
                
                log_audit_trail(action, str(resource), user, result_status, **audit_data)
                
                return result
                
            except Exception as e:
                log_audit_trail(
                    action, 
                    str(resource), 
                    user, 
                    "error",
                    error_type=type(e).__name__,
                    error_message=str(e)
                )
                raise
        
        @functools.wraps(func)
        def sync_wrapper(*args, **kwargs) -> Any:
            # Extract resource and user from parameters
            resource = kwargs.get(resource_param, "unknown")
            user = kwargs.get(user_param, "system") if user_param else "system"
            
            try:
                result = func(*args, **kwargs)
                
                # Determine result status
                if isinstance(result, OperationResult):
                    result_status = "success" if result.success else "failure"
                    audit_data = {"error_code": result.error_code} if not result.success else {}
                else:
                    result_status = "success"
                    audit_data = {}
                
                if include_result and isinstance(result, OperationResult):
                    audit_data["message"] = result.message
                
                log_audit_trail(action, str(resource), user, result_status, **audit_data)
                
                return result
                
            except Exception as e:
                log_audit_trail(
                    action, 
                    str(resource), 
                    user, 
                    "error",
                    error_type=type(e).__name__,
                    error_message=str(e)
                )
                raise
        
        # Return appropriate wrapper based on function type
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        else:
            return sync_wrapper
    
    return decorator


def retry_on_failure(
    max_retries: int = 3,
    delay: float = 1.0,
    backoff_factor: float = 2.0,
    exceptions: tuple = (Exception,)
):
    """Decorator for retrying operations on failure.
    
    Args:
        max_retries: Maximum number of retry attempts
        delay: Initial delay between retries in seconds
        backoff_factor: Factor to multiply delay by after each retry
        exceptions: Tuple of exceptions to retry on
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        async def async_wrapper(*args, **kwargs) -> Any:
            logger = logging.getLogger(func.__module__)
            current_delay = delay
            
            for attempt in range(max_retries + 1):
                try:
                    return await func(*args, **kwargs)
                except exceptions as e:
                    if attempt == max_retries:
                        logger.error(
                            f"Operation {func.__name__} failed after {max_retries} retries: {e}",
                            extra={
                                "function": func.__name__,
                                "attempts": attempt + 1,
                                "final_error": str(e)
                            }
                        )
                        raise
                    
                    logger.warning(
                        f"Operation {func.__name__} failed (attempt {attempt + 1}/{max_retries + 1}), retrying in {current_delay}s: {e}",
                        extra={
                            "function": func.__name__,
                            "attempt": attempt + 1,
                            "max_retries": max_retries,
                            "delay": current_delay,
                            "error": str(e)
                        }
                    )
                    
                    await asyncio.sleep(current_delay)
                    current_delay *= backoff_factor
        
        @functools.wraps(func)
        def sync_wrapper(*args, **kwargs) -> Any:
            logger = logging.getLogger(func.__module__)
            current_delay = delay
            
            for attempt in range(max_retries + 1):
                try:
                    return func(*args, **kwargs)
                except exceptions as e:
                    if attempt == max_retries:
                        logger.error(
                            f"Operation {func.__name__} failed after {max_retries} retries: {e}",
                            extra={
                                "function": func.__name__,
                                "attempts": attempt + 1,
                                "final_error": str(e)
                            }
                        )
                        raise
                    
                    logger.warning(
                        f"Operation {func.__name__} failed (attempt {attempt + 1}/{max_retries + 1}), retrying in {current_delay}s: {e}",
                        extra={
                            "function": func.__name__,
                            "attempt": attempt + 1,
                            "max_retries": max_retries,
                            "delay": current_delay,
                            "error": str(e)
                        }
                    )
                    
                    time.sleep(current_delay)
                    current_delay *= backoff_factor
        
        # Return appropriate wrapper based on function type
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        else:
            return sync_wrapper
    
    return decorator


def validate_parameters(**validators):
    """Decorator for parameter validation.
    
    Args:
        **validators: Dictionary of parameter_name: validation_function pairs
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs) -> Any:
            logger = logging.getLogger(func.__module__)
            
            # Get function signature for parameter mapping
            import inspect
            sig = inspect.signature(func)
            bound_args = sig.bind(*args, **kwargs)
            bound_args.apply_defaults()
            
            # Validate parameters
            for param_name, validator in validators.items():
                if param_name in bound_args.arguments:
                    value = bound_args.arguments[param_name]
                    try:
                        if not validator(value):
                            error_msg = f"Parameter validation failed for {param_name}: {value}"
                            logger.error(error_msg, extra={
                                "function": func.__name__,
                                "parameter": param_name,
                                "value": str(value)[:100]
                            })
                            raise ValueError(error_msg)
                    except Exception as e:
                        error_msg = f"Parameter validation error for {param_name}: {e}"
                        logger.error(error_msg, extra={
                            "function": func.__name__,
                            "parameter": param_name,
                            "value": str(value)[:100],
                            "validator_error": str(e)
                        })
                        raise ValueError(error_msg)
            
            return func(*args, **kwargs)
        
        return wrapper
    
    return decorator