"""
Tests for config module.
"""

import pytest
import os
from config import (
    Config,
    LoggingConfig,
    ModelConfig,
    PerformanceConfig,
    ValidationConfig,
    get_config,
    set_config,
    reset_config
)


class TestLoggingConfig:
    """Test LoggingConfig."""

    def test_default_config(self):
        """Test default logging configuration."""
        config = LoggingConfig()
        assert config.level == "INFO"
        assert config.log_file is None
        assert config.json_logs is False
        assert config.max_file_size_mb == 10
        assert config.backup_count == 5

    def test_invalid_log_level(self):
        """Test invalid log level raises error."""
        with pytest.raises(ValueError):
            LoggingConfig(level="INVALID")

    def test_invalid_max_file_size(self):
        """Test invalid max file size raises error."""
        with pytest.raises(ValueError):
            LoggingConfig(max_file_size_mb=-1)

    def test_invalid_backup_count(self):
        """Test invalid backup count raises error."""
        with pytest.raises(ValueError):
            LoggingConfig(backup_count=-1)


class TestModelConfig:
    """Test ModelConfig."""

    def test_default_config(self):
        """Test default model configuration."""
        config = ModelConfig()
        assert config.vae_scaling_factor == 0.476986
        assert config.default_scheduler == "FlowMatchDiscreteScheduler"
        assert config.verify_model_hashes is True
        assert config.download_timeout_seconds == 300
        assert config.max_download_retries == 3

    def test_invalid_vae_scaling_factor(self):
        """Test invalid VAE scaling factor raises error."""
        with pytest.raises(ValueError):
            ModelConfig(vae_scaling_factor=-0.5)

    def test_invalid_steps(self):
        """Test invalid default steps raises error."""
        with pytest.raises(ValueError):
            ModelConfig(default_steps=0)

    def test_invalid_timeout(self):
        """Test invalid timeout raises error."""
        with pytest.raises(ValueError):
            ModelConfig(download_timeout_seconds=-1)


class TestPerformanceConfig:
    """Test PerformanceConfig."""

    def test_default_config(self):
        """Test default performance configuration."""
        config = PerformanceConfig()
        assert config.enable_metrics is True
        assert config.enable_performance_logging is True
        assert config.slow_operation_threshold_ms == 1000.0
        assert config.enable_memory_tracking is True

    def test_invalid_threshold(self):
        """Test invalid threshold raises error."""
        with pytest.raises(ValueError):
            PerformanceConfig(slow_operation_threshold_ms=-1.0)

    def test_invalid_memory_threshold(self):
        """Test invalid memory threshold raises error."""
        with pytest.raises(ValueError):
            PerformanceConfig(memory_warning_threshold_gb=1.5)


class TestValidationConfig:
    """Test ValidationConfig."""

    def test_default_config(self):
        """Test default validation configuration."""
        config = ValidationConfig()
        assert config.validate_inputs is True
        assert config.validate_tensor_shapes is True
        assert config.validate_tensor_dtypes is True
        assert config.strict_mode is False


class TestConfig:
    """Test main Config class."""

    def test_default_config(self):
        """Test default configuration."""
        config = Config()
        assert isinstance(config.logging, LoggingConfig)
        assert isinstance(config.model, ModelConfig)
        assert isinstance(config.performance, PerformanceConfig)
        assert isinstance(config.validation, ValidationConfig)

    def test_from_env(self, monkeypatch):
        """Test configuration from environment variables."""
        monkeypatch.setenv('HYVIDEO_LOG_LEVEL', 'DEBUG')
        monkeypatch.setenv('HYVIDEO_ENABLE_METRICS', 'true')
        monkeypatch.setenv('HYVIDEO_STRICT_MODE', 'true')

        config = Config.from_env()

        assert config.logging.level == 'DEBUG'
        assert config.performance.enable_metrics is True
        assert config.validation.strict_mode is True

    def test_to_dict(self):
        """Test conversion to dictionary."""
        config = Config()
        config_dict = config.to_dict()

        assert 'logging' in config_dict
        assert 'model' in config_dict
        assert 'performance' in config_dict
        assert 'validation' in config_dict

    def test_get_set_reset_config(self):
        """Test global config management."""
        reset_config()

        # Get default config
        config1 = get_config()
        assert config1 is not None

        # Set new config
        new_config = Config()
        new_config.logging.level = "DEBUG"
        set_config(new_config)

        config2 = get_config()
        assert config2.logging.level == "DEBUG"

        # Reset
        reset_config()
        config3 = get_config()
        assert config3 is not config2
