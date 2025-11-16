"""
Enterprise configuration management for ComfyUI-HunyuanVideoWrapper.

This module provides:
- Centralized configuration management
- Environment variable support
- Type validation
- Default values
- Configuration validation
"""

import os
from dataclasses import dataclass, field
from typing import Optional, Dict, Any
from pathlib import Path


@dataclass
class LoggingConfig:
    """Logging configuration."""
    level: str = "INFO"
    log_file: Optional[str] = None
    json_logs: bool = False
    max_file_size_mb: int = 10
    backup_count: int = 5

    def __post_init__(self):
        """Validate logging configuration."""
        valid_levels = ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
        if self.level.upper() not in valid_levels:
            raise ValueError(f"Invalid log level: {self.level}. Must be one of {valid_levels}")

        if self.max_file_size_mb <= 0:
            raise ValueError(f"max_file_size_mb must be positive, got {self.max_file_size_mb}")

        if self.backup_count < 0:
            raise ValueError(f"backup_count must be non-negative, got {self.backup_count}")


@dataclass
class ModelConfig:
    """Model configuration."""
    vae_scaling_factor: float = 0.476986
    default_scheduler: str = "FlowMatchDiscreteScheduler"
    default_flow_shift: float = 9.0
    default_embedded_guidance_scale: float = 6.0
    default_steps: int = 30

    # Memory management
    enable_auto_offload: bool = True
    enable_sequential_cpu_offload: bool = False

    # Model download
    verify_model_hashes: bool = True
    download_timeout_seconds: int = 300
    max_download_retries: int = 3

    def __post_init__(self):
        """Validate model configuration."""
        if self.vae_scaling_factor <= 0:
            raise ValueError(f"vae_scaling_factor must be positive, got {self.vae_scaling_factor}")

        if self.default_steps <= 0:
            raise ValueError(f"default_steps must be positive, got {self.default_steps}")

        if self.download_timeout_seconds <= 0:
            raise ValueError(f"download_timeout_seconds must be positive, got {self.download_timeout_seconds}")

        if self.max_download_retries < 0:
            raise ValueError(f"max_download_retries must be non-negative, got {self.max_download_retries}")


@dataclass
class PerformanceConfig:
    """Performance and monitoring configuration."""
    enable_metrics: bool = True
    enable_performance_logging: bool = True
    slow_operation_threshold_ms: float = 1000.0

    # Memory monitoring
    enable_memory_tracking: bool = True
    memory_warning_threshold_gb: float = 0.9  # Warn at 90% memory usage

    def __post_init__(self):
        """Validate performance configuration."""
        if self.slow_operation_threshold_ms < 0:
            raise ValueError(f"slow_operation_threshold_ms must be non-negative, got {self.slow_operation_threshold_ms}")

        if not 0 <= self.memory_warning_threshold_gb <= 1:
            raise ValueError(f"memory_warning_threshold_gb must be between 0 and 1, got {self.memory_warning_threshold_gb}")


@dataclass
class ValidationConfig:
    """Input validation configuration."""
    validate_inputs: bool = True
    validate_tensor_shapes: bool = True
    validate_tensor_dtypes: bool = True
    strict_mode: bool = False  # Raise errors instead of warnings


@dataclass
class Config:
    """Main configuration class."""
    logging: LoggingConfig = field(default_factory=LoggingConfig)
    model: ModelConfig = field(default_factory=ModelConfig)
    performance: PerformanceConfig = field(default_factory=PerformanceConfig)
    validation: ValidationConfig = field(default_factory=ValidationConfig)

    # Project paths
    project_root: Path = field(default_factory=lambda: Path(__file__).parent)

    def __post_init__(self):
        """Post-initialization validation."""
        if not self.project_root.exists():
            raise ValueError(f"Project root does not exist: {self.project_root}")

    @classmethod
    def from_env(cls) -> 'Config':
        """
        Create configuration from environment variables.

        Environment variables:
        - HYVIDEO_LOG_LEVEL: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        - HYVIDEO_LOG_FILE: Path to log file
        - HYVIDEO_JSON_LOGS: Enable JSON logging (true/false)
        - HYVIDEO_ENABLE_METRICS: Enable metrics collection (true/false)
        - HYVIDEO_VALIDATE_INPUTS: Enable input validation (true/false)
        - HYVIDEO_VERIFY_MODEL_HASHES: Verify model file hashes (true/false)
        - HYVIDEO_STRICT_MODE: Enable strict validation mode (true/false)
        """
        def get_bool(key: str, default: bool) -> bool:
            """Get boolean from environment variable."""
            value = os.environ.get(key, str(default)).lower()
            return value in ('true', '1', 'yes', 'on')

        def get_int(key: str, default: int) -> int:
            """Get integer from environment variable."""
            return int(os.environ.get(key, str(default)))

        def get_float(key: str, default: float) -> float:
            """Get float from environment variable."""
            return float(os.environ.get(key, str(default)))

        def get_str(key: str, default: str) -> str:
            """Get string from environment variable."""
            return os.environ.get(key, default)

        # Logging configuration
        logging_config = LoggingConfig(
            level=get_str('HYVIDEO_LOG_LEVEL', 'INFO'),
            log_file=os.environ.get('HYVIDEO_LOG_FILE'),
            json_logs=get_bool('HYVIDEO_JSON_LOGS', False),
            max_file_size_mb=get_int('HYVIDEO_MAX_LOG_SIZE_MB', 10),
            backup_count=get_int('HYVIDEO_LOG_BACKUP_COUNT', 5)
        )

        # Model configuration
        model_config = ModelConfig(
            verify_model_hashes=get_bool('HYVIDEO_VERIFY_MODEL_HASHES', True),
            download_timeout_seconds=get_int('HYVIDEO_DOWNLOAD_TIMEOUT', 300),
            max_download_retries=get_int('HYVIDEO_MAX_DOWNLOAD_RETRIES', 3),
            enable_auto_offload=get_bool('HYVIDEO_AUTO_OFFLOAD', True)
        )

        # Performance configuration
        performance_config = PerformanceConfig(
            enable_metrics=get_bool('HYVIDEO_ENABLE_METRICS', True),
            enable_performance_logging=get_bool('HYVIDEO_PERFORMANCE_LOGGING', True),
            slow_operation_threshold_ms=get_float('HYVIDEO_SLOW_THRESHOLD_MS', 1000.0),
            enable_memory_tracking=get_bool('HYVIDEO_MEMORY_TRACKING', True),
            memory_warning_threshold_gb=get_float('HYVIDEO_MEMORY_WARNING_THRESHOLD', 0.9)
        )

        # Validation configuration
        validation_config = ValidationConfig(
            validate_inputs=get_bool('HYVIDEO_VALIDATE_INPUTS', True),
            validate_tensor_shapes=get_bool('HYVIDEO_VALIDATE_SHAPES', True),
            validate_tensor_dtypes=get_bool('HYVIDEO_VALIDATE_DTYPES', True),
            strict_mode=get_bool('HYVIDEO_STRICT_MODE', False)
        )

        return cls(
            logging=logging_config,
            model=model_config,
            performance=performance_config,
            validation=validation_config
        )

    def to_dict(self) -> Dict[str, Any]:
        """Convert configuration to dictionary."""
        return {
            'logging': {
                'level': self.logging.level,
                'log_file': self.logging.log_file,
                'json_logs': self.logging.json_logs,
                'max_file_size_mb': self.logging.max_file_size_mb,
                'backup_count': self.logging.backup_count
            },
            'model': {
                'vae_scaling_factor': self.model.vae_scaling_factor,
                'default_scheduler': self.model.default_scheduler,
                'default_flow_shift': self.model.default_flow_shift,
                'default_embedded_guidance_scale': self.model.default_embedded_guidance_scale,
                'default_steps': self.model.default_steps,
                'enable_auto_offload': self.model.enable_auto_offload,
                'verify_model_hashes': self.model.verify_model_hashes,
                'download_timeout_seconds': self.model.download_timeout_seconds,
                'max_download_retries': self.model.max_download_retries
            },
            'performance': {
                'enable_metrics': self.performance.enable_metrics,
                'enable_performance_logging': self.performance.enable_performance_logging,
                'slow_operation_threshold_ms': self.performance.slow_operation_threshold_ms,
                'enable_memory_tracking': self.performance.enable_memory_tracking,
                'memory_warning_threshold_gb': self.performance.memory_warning_threshold_gb
            },
            'validation': {
                'validate_inputs': self.validation.validate_inputs,
                'validate_tensor_shapes': self.validation.validate_tensor_shapes,
                'validate_tensor_dtypes': self.validation.validate_tensor_dtypes,
                'strict_mode': self.validation.strict_mode
            }
        }


# Global configuration instance
_config: Optional[Config] = None


def get_config() -> Config:
    """
    Get global configuration instance.

    Returns:
        Global Config instance (creates from environment if not exists)
    """
    global _config
    if _config is None:
        _config = Config.from_env()
    return _config


def set_config(config: Config):
    """
    Set global configuration instance.

    Args:
        config: Config instance to set as global
    """
    global _config
    _config = config


def reset_config():
    """Reset global configuration to defaults."""
    global _config
    _config = None
