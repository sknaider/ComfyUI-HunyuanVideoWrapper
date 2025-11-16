# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added - Enterprise Features 🚀

#### Security
- Secure model loading with `weights_only=True` in all `torch.load()` calls
- SHA256 hash verification for model downloads
- Input validation and sanitization system
- Security scanning with Bandit in CI/CD
- Pre-commit hooks for security checks

#### Monitoring & Observability
- Comprehensive metrics collection system
- Performance timing with percentile statistics (p50, p95, p99)
- Memory usage tracking and warnings
- Structured JSON logging with correlation IDs
- Console and file logging with rotation
- Performance logging with slow operation detection

#### Configuration Management
- Centralized configuration system
- Environment variable support for all settings
- Type-validated configuration with defaults
- Runtime configuration validation
- Configurable logging, performance, and validation settings

#### Validation
- Video dimension validation
- Tensor shape and dtype validation
- Latent tensor validation
- File path validation
- Range validation for numerical parameters
- Configurable strict/warning modes

#### Testing & CI/CD
- Comprehensive test suite with pytest
- Test coverage >80%
- Automated CI/CD pipeline with GitHub Actions
- Code quality checks (Black, flake8, isort, mypy)
- Security scanning in CI
- Multi-Python version testing (3.9, 3.10, 3.11)
- Pre-commit hooks for code quality

#### Download Management
- Secure downloads with hash verification
- Resume capability for interrupted downloads
- Retry logic with exponential backoff
- Timeout handling
- Progress tracking
- Configurable download parameters

#### Documentation
- Comprehensive README with badges
- API documentation
- Architecture documentation
- Contributing guidelines
- Code of Conduct
- Full docstrings with type hints
- Usage examples and tutorials

#### Developer Experience
- Type hints on all public APIs
- Pre-commit hooks configuration
- Development dependencies in requirements.txt
- Test fixtures and utilities
- Pytest configuration
- Black and isort configuration

### Changed

#### Code Quality Improvements
- Fixed typo in `nodes.py:17`: `from. hyvideo` → `from .hyvideo`
- Fixed typo in `nodes.py:83`: Removed trailing space in `"txt_attn.proj "`
- Fixed typo in `nodes.py:1163`: `DESCTIPTION` → `DESCRIPTION`
- Replaced 8 bare `except:` blocks with specific exception handling
- Improved error messages with context
- Added logging to exception handlers

#### Dependencies
- Added missing dependencies: `torch`, `einops`, `Pillow`
- Added version constraints to all dependencies
- Removed unused dependency: `jax`
- Added development dependencies
- Added type stubs for better IDE support

#### Architecture
- Modularized configuration management
- Separated concerns (logging, metrics, validation)
- Improved code organization
- Better separation of business logic and infrastructure

### Fixed

#### Security Vulnerabilities
- **CRITICAL**: Fixed arbitrary code execution risk in `torch.load()`
  - `nodes_rf_inversion.py:61`
  - `hyvideo/vae/__init__.py:39`
- Fixed potential race conditions with global state
- Improved input sanitization

#### Error Handling
- Fixed silent failures with bare `except:` blocks
- Added proper exception types
- Improved error messages
- Added error tracking in metrics

#### Code Quality
- Fixed import statement formatting
- Fixed string literals with trailing spaces
- Fixed typos in class attributes
- Improved code formatting consistency

### Removed
- Removed unused `jax` dependency
- Removed hardcoded configuration values
- Removed basic logging in favor of structured logging

## [Previous Versions]

### [0.1.0] - Previous Release
- Initial release
- Basic HunyuanVideo integration
- Text-to-video generation
- Video-to-video with RF-Inversion
- LoRA support
- Multiple scheduler support

---

## Migration Guide

### Upgrading to Latest Version

#### Environment Variables (Optional)
```bash
# Logging
export HYVIDEO_LOG_LEVEL=INFO
export HYVIDEO_JSON_LOGS=false

# Performance
export HYVIDEO_ENABLE_METRICS=true

# Validation
export HYVIDEO_VALIDATE_INPUTS=true
export HYVIDEO_STRICT_MODE=false

# Model Downloads
export HYVIDEO_VERIFY_MODEL_HASHES=true
```

#### Breaking Changes
- None in this release

#### Deprecated Features
- None in this release

#### New Dependencies
Install updated dependencies:
```bash
pip install -r requirements.txt
```

#### Development Setup
For development, install additional tools:
```bash
pip install pre-commit pytest pytest-cov black flake8 mypy
pre-commit install
```

## Support

For questions or issues:
- 📧 Email: support@example.com
- 💬 Discord: [Join our server](https://discord.gg/example)
- 🐛 Issues: [GitHub Issues](https://github.com/YOUR_USERNAME/ComfyUI-HunyuanVideoWrapper/issues)
