# Contributing to ComfyUI-HunyuanVideoWrapper

Thank you for considering contributing to ComfyUI-HunyuanVideoWrapper! This document provides guidelines and instructions for contributing.

## Code of Conduct

### Our Pledge

We are committed to providing a welcoming and inclusive environment for all contributors.

### Our Standards

- Using welcoming and inclusive language
- Being respectful of differing viewpoints
- Gracefully accepting constructive criticism
- Focusing on what is best for the community
- Showing empathy towards other community members

## How to Contribute

### Reporting Bugs

Before creating bug reports, please check existing issues to avoid duplicates.

**Bug Report Template:**

```markdown
**Describe the bug**
A clear description of what the bug is.

**To Reproduce**
Steps to reproduce the behavior:
1. Go to '...'
2. Click on '....'
3. See error

**Expected behavior**
What you expected to happen.

**Screenshots**
If applicable, add screenshots.

**Environment:**
- OS: [e.g. Ubuntu 22.04]
- Python version: [e.g. 3.10.12]
- CUDA version: [e.g. 12.1]
- GPU: [e.g. RTX 4090]

**Additional context**
Any other context about the problem.
```

### Suggesting Enhancements

Enhancement suggestions are tracked as GitHub issues.

**Enhancement Template:**

```markdown
**Is your feature request related to a problem?**
A clear description of the problem.

**Describe the solution you'd like**
A clear description of what you want to happen.

**Describe alternatives you've considered**
Other solutions or features you've considered.

**Additional context**
Any other context or screenshots.
```

### Pull Requests

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Make your changes
4. Run tests (`pytest`)
5. Run code quality checks (`pre-commit run --all-files`)
6. Commit your changes (`git commit -m 'Add amazing feature'`)
7. Push to the branch (`git push origin feature/amazing-feature`)
8. Open a Pull Request

## Development Setup

### Prerequisites

- Python 3.9+
- Git
- CUDA-capable GPU (for testing)

### Setup Development Environment

```bash
# Clone your fork
git clone https://github.com/YOUR_USERNAME/ComfyUI-HunyuanVideoWrapper.git
cd ComfyUI-HunyuanVideoWrapper

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Install development dependencies
pip install pre-commit pytest pytest-cov black flake8 mypy

# Setup pre-commit hooks
pre-commit install
```

## Coding Standards

### Python Style Guide

We follow PEP 8 with some modifications:

- Line length: 120 characters
- Use Black for formatting
- Use isort for import sorting

### Code Quality Tools

```bash
# Format code
black .

# Sort imports
isort .

# Lint
flake8 .

# Type checking
mypy .
```

### Documentation

- All public functions must have docstrings
- Use Google-style docstrings
- Include type hints for all function parameters and returns

**Example:**

```python
def process_video(
    video_path: str,
    output_path: str,
    num_frames: int = 17
) -> Path:
    """
    Process video with HunyuanVideo model.

    Args:
        video_path: Path to input video file
        output_path: Path to save processed video
        num_frames: Number of frames to generate

    Returns:
        Path to processed video file

    Raises:
        FileNotFoundError: If video_path doesn't exist
        ValidationError: If num_frames is invalid

    Example:
        >>> result = process_video("input.mp4", "output.mp4", num_frames=33)
        >>> print(result)
        PosixPath('output.mp4')
    """
    pass
```

## Testing

### Writing Tests

- Write tests for all new features
- Maintain or improve code coverage
- Use pytest for testing
- Use fixtures for common test data

**Example Test:**

```python
import pytest
from validators import validate_video_dimensions

def test_valid_video_dimensions():
    """Test validation passes with valid dimensions."""
    validate_video_dimensions(512, 512, 17, strict=True)

def test_invalid_frame_count():
    """Test validation fails with invalid frame count."""
    with pytest.raises(VideoValidationError):
        validate_video_dimensions(512, 512, 18, strict=True)
```

### Running Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=. --cov-report=html

# Run specific test
pytest tests/test_validators.py::test_valid_video_dimensions

# Run with verbose output
pytest -v
```

### Test Coverage

- Aim for >80% code coverage
- Critical paths should have >95% coverage
- All public APIs must be tested

## Git Workflow

### Branch Naming

- `feature/description` - New features
- `bugfix/description` - Bug fixes
- `docs/description` - Documentation updates
- `refactor/description` - Code refactoring
- `test/description` - Test additions/updates

### Commit Messages

Follow [Conventional Commits](https://www.conventionalcommits.org/):

```
type(scope): subject

body

footer
```

**Types:**
- `feat`: New feature
- `fix`: Bug fix
- `docs`: Documentation changes
- `style`: Code style changes (formatting)
- `refactor`: Code refactoring
- `test`: Adding or updating tests
- `chore`: Maintenance tasks

**Examples:**

```
feat(validators): add video dimension validation

Implement comprehensive validation for video dimensions including
frame count divisibility check and reasonable size limits.

Closes #123
```

```
fix(security): use weights_only in torch.load

Replace unsafe torch.load() calls with safe version using
weights_only=True to prevent arbitrary code execution.

BREAKING CHANGE: Requires PyTorch 2.0+
```

### Pull Request Guidelines

1. **Title**: Clear and descriptive
2. **Description**: Explain what and why
3. **Tests**: Include test cases
4. **Documentation**: Update relevant docs
5. **Breaking Changes**: Clearly document

**PR Template:**

```markdown
## Description
[Describe what this PR does]

## Type of Change
- [ ] Bug fix
- [ ] New feature
- [ ] Breaking change
- [ ] Documentation update

## Testing
- [ ] Tests pass locally
- [ ] Added new tests
- [ ] Updated existing tests

## Checklist
- [ ] Code follows style guidelines
- [ ] Self-review completed
- [ ] Comments added for complex code
- [ ] Documentation updated
- [ ] No new warnings generated
- [ ] Tests added/updated
- [ ] All tests passing
```

## Review Process

### Review Criteria

- Code quality and style
- Test coverage
- Documentation completeness
- Performance impact
- Security considerations
- Backward compatibility

### Review Timeline

- Initial review: Within 2 business days
- Follow-up reviews: Within 1 business day
- Minor fixes: Can be merged by maintainers

## Release Process

### Versioning

We use [Semantic Versioning](https://semver.org/):

- MAJOR: Incompatible API changes
- MINOR: Backward-compatible functionality
- PATCH: Backward-compatible bug fixes

### Release Checklist

1. Update CHANGELOG.md
2. Bump version number
3. Run full test suite
4. Update documentation
5. Create release tag
6. Push to main branch
7. Create GitHub release

## Community

### Communication Channels

- GitHub Issues: Bug reports and feature requests
- GitHub Discussions: General questions and discussions
- Discord: Real-time chat and support
- Email: security@example.com for security issues

### Getting Help

- Check documentation first
- Search existing issues
- Ask in Discord
- Create a GitHub issue

## Recognition

Contributors will be recognized in:

- CONTRIBUTORS.md file
- Release notes
- Project README

Thank you for contributing to ComfyUI-HunyuanVideoWrapper!
