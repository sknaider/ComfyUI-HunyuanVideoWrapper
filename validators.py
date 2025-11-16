"""
Input validation utilities for ComfyUI-HunyuanVideoWrapper.

Provides enterprise-grade validation for:
- Tensor shapes and dtypes
- Numerical ranges
- Model parameters
- File paths and downloads
"""

import torch
from pathlib import Path
from typing import Optional, Tuple, Union, List, Any
from dataclasses import dataclass

try:
    from .logging_config import get_logger
    log = get_logger(__name__)
except ImportError:
    import logging
    log = logging.getLogger(__name__)

try:
    from .config import get_config
except ImportError:
    get_config = None


class ValidationError(Exception):
    """Raised when validation fails."""
    pass


class VideoValidationError(ValidationError):
    """Raised when video-specific validation fails."""
    pass


class TensorValidationError(ValidationError):
    """Raised when tensor validation fails."""
    pass


@dataclass
class TensorSpec:
    """Specification for expected tensor properties."""
    shape: Optional[Tuple[Union[int, str], ...]] = None  # Use 'B' for batch, 'any' for variable
    dtype: Optional[torch.dtype] = None
    min_value: Optional[float] = None
    max_value: Optional[float] = None
    requires_grad: Optional[bool] = None
    device_type: Optional[str] = None  # 'cuda', 'cpu', or None


def validate_tensor(
    tensor: torch.Tensor,
    name: str,
    spec: TensorSpec,
    strict: bool = False
) -> None:
    """
    Validate tensor against specification.

    Args:
        tensor: Tensor to validate
        name: Name of tensor for error messages
        spec: TensorSpec defining expected properties
        strict: If True, raise errors; if False, log warnings

    Raises:
        TensorValidationError: If validation fails and strict=True
    """
    errors = []

    # Validate shape
    if spec.shape is not None:
        if len(tensor.shape) != len(spec.shape):
            errors.append(
                f"{name} has {len(tensor.shape)} dimensions, expected {len(spec.shape)}"
            )
        else:
            for i, (actual, expected) in enumerate(zip(tensor.shape, spec.shape)):
                if isinstance(expected, int) and actual != expected:
                    errors.append(
                        f"{name} dimension {i} has size {actual}, expected {expected}"
                    )

    # Validate dtype
    if spec.dtype is not None and tensor.dtype != spec.dtype:
        errors.append(
            f"{name} has dtype {tensor.dtype}, expected {spec.dtype}"
        )

    # Validate value range
    if spec.min_value is not None:
        min_val = tensor.min().item()
        if min_val < spec.min_value:
            errors.append(
                f"{name} has minimum value {min_val}, expected >= {spec.min_value}"
            )

    if spec.max_value is not None:
        max_val = tensor.max().item()
        if max_val > spec.max_value:
            errors.append(
                f"{name} has maximum value {max_val}, expected <= {spec.max_value}"
            )

    # Validate gradient requirement
    if spec.requires_grad is not None and tensor.requires_grad != spec.requires_grad:
        errors.append(
            f"{name} requires_grad={tensor.requires_grad}, expected {spec.requires_grad}"
        )

    # Validate device
    if spec.device_type is not None:
        actual_device = str(tensor.device).split(':')[0]
        if actual_device != spec.device_type:
            errors.append(
                f"{name} is on {actual_device}, expected {spec.device_type}"
            )

    # Handle errors
    if errors:
        error_msg = f"Tensor validation failed for {name}:\n" + "\n".join(f"  - {e}" for e in errors)
        if strict:
            raise TensorValidationError(error_msg)
        else:
            log.warning(error_msg)


def validate_video_dimensions(
    width: int,
    height: int,
    num_frames: int,
    name: str = "video",
    strict: bool = False
) -> None:
    """
    Validate video dimensions for HunyuanVideo.

    Args:
        width: Video width in pixels
        height: Video height in pixels
        num_frames: Number of frames
        name: Name for error messages
        strict: If True, raise errors; if False, log warnings

    Raises:
        VideoValidationError: If validation fails and strict=True
    """
    errors = []

    # Check positive dimensions
    if width <= 0:
        errors.append(f"width must be positive, got {width}")

    if height <= 0:
        errors.append(f"height must be positive, got {height}")

    if num_frames <= 0:
        errors.append(f"num_frames must be positive, got {num_frames}")

    # Check frame count divisibility
    if (num_frames - 1) % 4 != 0:
        errors.append(
            f"num_frames - 1 must be divisible by 4, got {num_frames} "
            f"(num_frames - 1 = {num_frames - 1})"
        )

    # Check reasonable limits (configurable)
    if width > 4096:
        errors.append(f"width {width} exceeds maximum recommended value of 4096")

    if height > 4096:
        errors.append(f"height {height} exceeds maximum recommended value of 4096")

    if num_frames > 1024:
        errors.append(f"num_frames {num_frames} exceeds maximum recommended value of 1024")

    # Handle errors
    if errors:
        error_msg = f"Video dimension validation failed for {name}:\n" + "\n".join(f"  - {e}" for e in errors)
        if strict:
            raise VideoValidationError(error_msg)
        else:
            log.warning(error_msg)


def validate_latent_dimensions(
    latents: torch.Tensor,
    expected_channels: int = 16,
    vae_scale_factor: int = 8,
    name: str = "latents",
    strict: bool = False
) -> Tuple[int, int, int]:
    """
    Validate latent tensor dimensions and return video dimensions.

    Args:
        latents: Latent tensor of shape (B, C, T, H, W)
        expected_channels: Expected number of channels
        vae_scale_factor: VAE scale factor
        name: Name for error messages
        strict: If True, raise errors; if False, log warnings

    Returns:
        Tuple of (height, width, num_frames) in pixel space

    Raises:
        TensorValidationError: If validation fails and strict=True
    """
    errors = []

    # Check tensor dimension count
    if len(latents.shape) != 5:
        error_msg = f"{name} must be 5D (B, C, T, H, W), got {len(latents.shape)}D"
        if strict:
            raise TensorValidationError(error_msg)
        else:
            log.warning(error_msg)
            return 0, 0, 0

    batch_size, num_channels, latent_frames, latent_height, latent_width = latents.shape

    # Check channel count
    if num_channels != expected_channels:
        errors.append(
            f"Expected {expected_channels} channels, got {num_channels}"
        )

    # Calculate pixel space dimensions
    height = latent_height * vae_scale_factor
    width = latent_width * vae_scale_factor
    num_frames = (latent_frames - 1) * 4 + 1

    # Validate resulting dimensions
    if height <= 0 or width <= 0 or num_frames <= 0:
        errors.append(
            f"Invalid resulting dimensions: {height}x{width}, {num_frames} frames"
        )

    # Handle errors
    if errors:
        error_msg = f"Latent validation failed for {name}:\n" + "\n".join(f"  - {e}" for e in errors)
        if strict:
            raise TensorValidationError(error_msg)
        else:
            log.warning(error_msg)

    return height, width, num_frames


def validate_range(
    value: Union[int, float],
    min_val: Optional[Union[int, float]] = None,
    max_val: Optional[Union[int, float]] = None,
    name: str = "value",
    strict: bool = False
) -> None:
    """
    Validate numerical value is within range.

    Args:
        value: Value to validate
        min_val: Minimum allowed value (inclusive)
        max_val: Maximum allowed value (inclusive)
        name: Name for error messages
        strict: If True, raise errors; if False, log warnings

    Raises:
        ValidationError: If validation fails and strict=True
    """
    errors = []

    if min_val is not None and value < min_val:
        errors.append(f"{name} is {value}, must be >= {min_val}")

    if max_val is not None and value > max_val:
        errors.append(f"{name} is {value}, must be <= {max_val}")

    if errors:
        error_msg = "Range validation failed:\n" + "\n".join(f"  - {e}" for e in errors)
        if strict:
            raise ValidationError(error_msg)
        else:
            log.warning(error_msg)


def validate_file_path(
    path: Union[str, Path],
    must_exist: bool = True,
    must_be_file: bool = False,
    must_be_dir: bool = False,
    extensions: Optional[List[str]] = None,
    name: str = "path",
    strict: bool = False
) -> Path:
    """
    Validate file path.

    Args:
        path: Path to validate
        must_exist: If True, path must exist
        must_be_file: If True, path must be a file
        must_be_dir: If True, path must be a directory
        extensions: List of allowed extensions (e.g., ['.pt', '.safetensors'])
        name: Name for error messages
        strict: If True, raise errors; if False, log warnings

    Returns:
        Path object

    Raises:
        ValidationError: If validation fails and strict=True
    """
    errors = []
    path_obj = Path(path)

    if must_exist and not path_obj.exists():
        errors.append(f"{name} does not exist: {path}")

    if must_be_file and path_obj.exists() and not path_obj.is_file():
        errors.append(f"{name} is not a file: {path}")

    if must_be_dir and path_obj.exists() and not path_obj.is_dir():
        errors.append(f"{name} is not a directory: {path}")

    if extensions and path_obj.suffix.lower() not in [ext.lower() for ext in extensions]:
        errors.append(
            f"{name} has extension {path_obj.suffix}, expected one of {extensions}"
        )

    if errors:
        error_msg = "Path validation failed:\n" + "\n".join(f"  - {e}" for e in errors)
        if strict:
            raise ValidationError(error_msg)
        else:
            log.warning(error_msg)

    return path_obj


def validate_seed(seed: int, name: str = "seed", strict: bool = False) -> None:
    """
    Validate random seed value.

    Args:
        seed: Seed value to validate
        name: Name for error messages
        strict: If True, raise errors; if False, log warnings

    Raises:
        ValidationError: If validation fails and strict=True
    """
    validate_range(
        seed,
        min_val=0,
        max_val=0xffffffffffffffff,
        name=name,
        strict=strict
    )


def validate_steps(steps: int, name: str = "steps", strict: bool = False) -> None:
    """
    Validate number of sampling steps.

    Args:
        steps: Number of steps
        name: Name for error messages
        strict: If True, raise errors; if False, log warnings

    Raises:
        ValidationError: If validation fails and strict=True
    """
    validate_range(
        steps,
        min_val=1,
        max_val=1000,
        name=name,
        strict=strict
    )


def should_validate() -> bool:
    """
    Check if validation is enabled in configuration.

    Returns:
        True if validation is enabled, False otherwise
    """
    if get_config is None:
        return True  # Default to validating if config not available

    try:
        config = get_config()
        return config.validation.validate_inputs
    except Exception:
        return True  # Default to validating on error


def is_strict_mode() -> bool:
    """
    Check if strict validation mode is enabled.

    Returns:
        True if strict mode is enabled, False otherwise
    """
    if get_config is None:
        return False  # Default to non-strict

    try:
        config = get_config()
        return config.validation.strict_mode
    except Exception:
        return False  # Default to non-strict on error
