"""Comprehensive logging configuration for the MCP server."""

import logging
import logging.handlers
import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, Any


class ColoredFormatter(logging.Formatter):
    """Custom formatter with color support for console output."""
    
    # ANSI color codes
    COLORS = {
        'DEBUG': '\033[36m',    # Cyan
        'INFO': '\033[32m',     # Green
        'WARNING': '\033[33m',  # Yellow
        'ERROR': '\033[31m',    # Red
        'CRITICAL': '\033[35m', # Magenta
        'RESET': '\033[0m'      # Reset
    }
    
    def format(self, record):
        """Format log record with colors."""
        # Add color to levelname
        if hasattr(record, 'levelname') and record.levelname in self.COLORS:
            colored_levelname = (
                f"{self.COLORS[record.levelname]}{record.levelname}{self.COLORS['RESET']}"
            )
            record.levelname = colored_levelname
        
        return super().format(record)


class StructuredFormatter(logging.Formatter):
    """Formatter for structured JSON logging."""
    
    def format(self, record):
        """Format log record as JSON structure."""
        import json
        
        log_entry = {
            'timestamp': datetime.fromtimestamp(record.created).isoformat(),
            'level': record.levelname,
            'logger': record.name,
            'message': record.getMessage(),
            'module': record.module,
            'function': record.funcName,
            'line': record.lineno
        }
        
        # Add exception info if present
        if record.exc_info:
            log_entry['exception'] = self.formatException(record.exc_info)
        
        # Add extra fields
        for key, value in record.__dict__.items():
            if key not in ['name', 'msg', 'args', 'levelname', 'levelno', 'pathname',
                          'filename', 'module', 'lineno', 'funcName', 'created',
                          'msecs', 'relativeCreated', 'thread', 'threadName',
                          'processName', 'process', 'getMessage', 'exc_info',
                          'exc_text', 'stack_info']:
                log_entry[key] = value
        
        return json.dumps(log_entry)


class MCPLoggerConfig:
    """Centralized logging configuration for the MCP server."""
    
    def __init__(self):
        """Initialize logger configuration."""
        self.loggers = {}
        self.handlers = {}
        self.formatters = {}
        self._setup_formatters()
    
    def _setup_formatters(self):
        """Set up different log formatters."""
        # Console formatter with colors
        self.formatters['console'] = ColoredFormatter(
            fmt='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        
        # File formatter (detailed)
        self.formatters['file'] = logging.Formatter(
            fmt='%(asctime)s - %(name)s - %(levelname)s - %(module)s:%(funcName)s:%(lineno)d - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        
        # Structured JSON formatter
        self.formatters['json'] = StructuredFormatter()
        
        # Error formatter (extra detailed)
        self.formatters['error'] = logging.Formatter(
            fmt='%(asctime)s - %(name)s - %(levelname)s - %(pathname)s:%(lineno)d - %(funcName)s() - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
    
    def setup_logging(
        self,
        level: str = "INFO",
        log_file: Optional[str] = None,
        json_log_file: Optional[str] = None,
        error_log_file: Optional[str] = None,
        max_file_size: int = 10 * 1024 * 1024,  # 10MB
        backup_count: int = 5,
        enable_console: bool = True,
        enable_colors: bool = True
    ) -> None:
        """Set up comprehensive logging configuration.
        
        Args:
            level: Logging level
            log_file: Path to main log file
            json_log_file: Path to JSON structured log file
            error_log_file: Path to error-only log file
            max_file_size: Maximum size of log files before rotation
            backup_count: Number of backup files to keep
            enable_console: Enable console logging
            enable_colors: Enable colored console output
        """
        # Clear existing handlers
        root_logger = logging.getLogger()
        root_logger.handlers.clear()
        
        # Set root level
        root_logger.setLevel(getattr(logging, level.upper()))
        
        # Console handler
        if enable_console:
            console_handler = logging.StreamHandler(sys.stdout)
            console_handler.setLevel(getattr(logging, level.upper()))
            
            if enable_colors and sys.stdout.isatty():
                console_handler.setFormatter(self.formatters['console'])
            else:
                console_handler.setFormatter(self.formatters['file'])
            
            root_logger.addHandler(console_handler)
            self.handlers['console'] = console_handler
        
        # Main log file handler
        if log_file:
            log_path = Path(log_file)
            log_path.parent.mkdir(parents=True, exist_ok=True)
            
            file_handler = logging.handlers.RotatingFileHandler(
                log_file,
                maxBytes=max_file_size,
                backupCount=backup_count,
                encoding='utf-8'
            )
            file_handler.setLevel(getattr(logging, level.upper()))
            file_handler.setFormatter(self.formatters['file'])
            
            root_logger.addHandler(file_handler)
            self.handlers['file'] = file_handler
        
        # JSON structured log file handler
        if json_log_file:
            json_path = Path(json_log_file)
            json_path.parent.mkdir(parents=True, exist_ok=True)
            
            json_handler = logging.handlers.RotatingFileHandler(
                json_log_file,
                maxBytes=max_file_size,
                backupCount=backup_count,
                encoding='utf-8'
            )
            json_handler.setLevel(getattr(logging, level.upper()))
            json_handler.setFormatter(self.formatters['json'])
            
            root_logger.addHandler(json_handler)
            self.handlers['json'] = json_handler
        
        # Error-only log file handler
        if error_log_file:
            error_path = Path(error_log_file)
            error_path.parent.mkdir(parents=True, exist_ok=True)
            
            error_handler = logging.handlers.RotatingFileHandler(
                error_log_file,
                maxBytes=max_file_size,
                backupCount=backup_count,
                encoding='utf-8'
            )
            error_handler.setLevel(logging.ERROR)
            error_handler.setFormatter(self.formatters['error'])
            
            root_logger.addHandler(error_handler)
            self.handlers['error'] = error_handler
        
        # Set specific logger levels
        self._configure_module_loggers(level)
        
        # Log configuration info
        logger = logging.getLogger(__name__)
        logger.info("Logging configuration completed")
        logger.info(f"Log level: {level}")
        logger.info(f"Handlers configured: {list(self.handlers.keys())}")
    
    def _configure_module_loggers(self, base_level: str):
        """Configure specific loggers for different modules."""
        base_level_int = getattr(logging, base_level.upper())
        
        # MCP server loggers
        logging.getLogger('windows_file_operations_mcp').setLevel(base_level_int)
        logging.getLogger('windows_file_operations_mcp.server').setLevel(base_level_int)
        logging.getLogger('windows_file_operations_mcp.modules').setLevel(base_level_int)
        logging.getLogger('windows_file_operations_mcp.tools').setLevel(base_level_int)
        logging.getLogger('windows_file_operations_mcp.utils').setLevel(base_level_int)
        
        # External library loggers (reduce noise)
        logging.getLogger('mcp').setLevel(max(base_level_int, logging.WARNING))
        logging.getLogger('psutil').setLevel(max(base_level_int, logging.WARNING))
        logging.getLogger('urllib3').setLevel(max(base_level_int, logging.WARNING))
        logging.getLogger('asyncio').setLevel(max(base_level_int, logging.WARNING))
    
    def get_logger(self, name: str) -> logging.Logger:
        """Get a configured logger instance.
        
        Args:
            name: Logger name
            
        Returns:
            Configured logger instance
        """
        if name not in self.loggers:
            self.loggers[name] = logging.getLogger(name)
        
        return self.loggers[name]
    
    def add_context_filter(self, context: Dict[str, Any]):
        """Add context information to all log records.
        
        Args:
            context: Context information to add to logs
        """
        class ContextFilter(logging.Filter):
            def filter(self, record):
                for key, value in context.items():
                    setattr(record, key, value)
                return True
        
        context_filter = ContextFilter()
        
        # Add to all handlers
        for handler in self.handlers.values():
            handler.addFilter(context_filter)
    
    def log_performance(self, operation: str, duration: float, **kwargs):
        """Log performance metrics.
        
        Args:
            operation: Operation name
            duration: Duration in seconds
            **kwargs: Additional metrics
        """
        logger = self.get_logger('performance')
        
        metrics = {
            'operation': operation,
            'duration': duration,
            'duration_ms': duration * 1000,
            **kwargs
        }
        
        logger.info(f"Performance: {operation} completed in {duration:.3f}s", extra=metrics)
    
    def log_security_event(self, event_type: str, details: Dict[str, Any]):
        """Log security-related events.
        
        Args:
            event_type: Type of security event
            details: Event details
        """
        logger = self.get_logger('security')
        
        security_info = {
            'event_type': event_type,
            'timestamp': datetime.now().isoformat(),
            **details
        }
        
        logger.warning(f"Security event: {event_type}", extra=security_info)
    
    def log_audit_trail(self, action: str, resource: str, user: str, result: str, **kwargs):
        """Log audit trail information.
        
        Args:
            action: Action performed
            resource: Resource affected
            user: User performing action
            result: Result of action
            **kwargs: Additional audit information
        """
        logger = self.get_logger('audit')
        
        audit_info = {
            'action': action,
            'resource': resource,
            'user': user,
            'result': result,
            'timestamp': datetime.now().isoformat(),
            **kwargs
        }
        
        logger.info(f"Audit: {user} {action} {resource} -> {result}", extra=audit_info)


# Global logger configuration instance
logger_config = MCPLoggerConfig()


def get_logger(name: str) -> logging.Logger:
    """Convenience function to get a configured logger.
    
    Args:
        name: Logger name
        
    Returns:
        Configured logger instance
    """
    return logger_config.get_logger(name)


def setup_logging(**kwargs):
    """Convenience function to set up logging.
    
    Args:
        **kwargs: Arguments passed to MCPLoggerConfig.setup_logging()
    """
    return logger_config.setup_logging(**kwargs)


def log_performance(operation: str, duration: float, **kwargs):
    """Convenience function to log performance metrics."""
    return logger_config.log_performance(operation, duration, **kwargs)


def log_security_event(event_type: str, details: Dict[str, Any]):
    """Convenience function to log security events."""
    return logger_config.log_security_event(event_type, details)


def log_audit_trail(action: str, resource: str, user: str, result: str, **kwargs):
    """Convenience function to log audit trail."""
    return logger_config.log_audit_trail(action, resource, user, result, **kwargs)