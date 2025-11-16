"""
Pytest configuration and fixtures for ComfyUI-HunyuanVideoWrapper tests.
"""

import pytest
import torch
import tempfile
from pathlib import Path


@pytest.fixture
def temp_dir():
    """Provide a temporary directory for tests."""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield Path(tmpdir)


@pytest.fixture
def mock_device():
    """Provide a mock device (CPU for testing)."""
    return torch.device('cpu')


@pytest.fixture
def sample_tensor():
    """Provide a sample tensor for testing."""
    return torch.randn(1, 16, 5, 64, 64)


@pytest.fixture
def sample_latent():
    """Provide a sample latent dictionary."""
    return {
        "samples": torch.randn(1, 16, 5, 64, 64)
    }


@pytest.fixture
def mock_config():
    """Provide a mock configuration."""
    from config import Config, LoggingConfig, ModelConfig, PerformanceConfig, ValidationConfig

    return Config(
        logging=LoggingConfig(level="DEBUG"),
        model=ModelConfig(verify_model_hashes=False),
        performance=PerformanceConfig(enable_metrics=True),
        validation=ValidationConfig(validate_inputs=True, strict_mode=False)
    )
