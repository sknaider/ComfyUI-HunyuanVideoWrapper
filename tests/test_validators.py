"""
Tests for validators module.
"""

import pytest
import torch
from validators import (
    validate_tensor,
    validate_video_dimensions,
    validate_latent_dimensions,
    validate_range,
    validate_file_path,
    validate_seed,
    validate_steps,
    TensorSpec,
    ValidationError,
    VideoValidationError,
    TensorValidationError
)


class TestTensorValidation:
    """Test tensor validation functions."""

    def test_validate_tensor_shape(self):
        """Test tensor shape validation."""
        tensor = torch.randn(2, 16, 5, 64, 64)
        spec = TensorSpec(shape=(2, 16, 5, 64, 64))

        # Should not raise
        validate_tensor(tensor, "test_tensor", spec, strict=True)

    def test_validate_tensor_wrong_shape(self):
        """Test tensor validation fails with wrong shape."""
        tensor = torch.randn(2, 16, 5, 64, 64)
        spec = TensorSpec(shape=(1, 16, 5, 64, 64))

        with pytest.raises(TensorValidationError):
            validate_tensor(tensor, "test_tensor", spec, strict=True)

    def test_validate_tensor_dtype(self):
        """Test tensor dtype validation."""
        tensor = torch.randn(2, 16, 5, 64, 64, dtype=torch.float32)
        spec = TensorSpec(dtype=torch.float32)

        validate_tensor(tensor, "test_tensor", spec, strict=True)

    def test_validate_tensor_value_range(self):
        """Test tensor value range validation."""
        tensor = torch.ones(2, 3) * 5.0
        spec = TensorSpec(min_value=0.0, max_value=10.0)

        validate_tensor(tensor, "test_tensor", spec, strict=True)

    def test_validate_tensor_value_out_of_range(self):
        """Test tensor validation fails when values out of range."""
        tensor = torch.ones(2, 3) * 15.0
        spec = TensorSpec(min_value=0.0, max_value=10.0)

        with pytest.raises(TensorValidationError):
            validate_tensor(tensor, "test_tensor", spec, strict=True)


class TestVideoValidation:
    """Test video dimension validation."""

    def test_valid_video_dimensions(self):
        """Test validation passes with valid dimensions."""
        # (num_frames - 1) must be divisible by 4
        validate_video_dimensions(512, 512, 17, strict=True)  # 17 - 1 = 16, divisible by 4
        validate_video_dimensions(1024, 768, 33, strict=True)  # 33 - 1 = 32, divisible by 4

    def test_invalid_frame_count(self):
        """Test validation fails with invalid frame count."""
        with pytest.raises(VideoValidationError):
            validate_video_dimensions(512, 512, 18, strict=True)  # 18 - 1 = 17, not divisible by 4

    def test_negative_dimensions(self):
        """Test validation fails with negative dimensions."""
        with pytest.raises(VideoValidationError):
            validate_video_dimensions(-512, 512, 17, strict=True)

        with pytest.raises(VideoValidationError):
            validate_video_dimensions(512, -512, 17, strict=True)

        with pytest.raises(VideoValidationError):
            validate_video_dimensions(512, 512, -17, strict=True)

    def test_zero_dimensions(self):
        """Test validation fails with zero dimensions."""
        with pytest.raises(VideoValidationError):
            validate_video_dimensions(0, 512, 17, strict=True)


class TestLatentValidation:
    """Test latent tensor validation."""

    def test_valid_latent(self):
        """Test validation passes with valid latent."""
        latents = torch.randn(1, 16, 5, 64, 64)
        height, width, num_frames = validate_latent_dimensions(latents, strict=True)

        assert height == 64 * 8  # 512
        assert width == 64 * 8   # 512
        assert num_frames == (5 - 1) * 4 + 1  # 17

    def test_wrong_channels(self):
        """Test validation fails with wrong channel count."""
        latents = torch.randn(1, 8, 5, 64, 64)  # Wrong channel count

        with pytest.raises(TensorValidationError):
            validate_latent_dimensions(latents, expected_channels=16, strict=True)

    def test_wrong_dimensions(self):
        """Test validation fails with wrong tensor dimensions."""
        latents = torch.randn(1, 16, 64, 64)  # 4D instead of 5D

        with pytest.raises(TensorValidationError):
            validate_latent_dimensions(latents, strict=True)


class TestRangeValidation:
    """Test range validation."""

    def test_valid_range(self):
        """Test validation passes with value in range."""
        validate_range(5, min_val=0, max_val=10, strict=True)
        validate_range(0, min_val=0, max_val=10, strict=True)
        validate_range(10, min_val=0, max_val=10, strict=True)

    def test_below_min(self):
        """Test validation fails when value below minimum."""
        with pytest.raises(ValidationError):
            validate_range(-1, min_val=0, max_val=10, strict=True)

    def test_above_max(self):
        """Test validation fails when value above maximum."""
        with pytest.raises(ValidationError):
            validate_range(11, min_val=0, max_val=10, strict=True)


class TestFilePathValidation:
    """Test file path validation."""

    def test_valid_file_path(self, temp_dir):
        """Test validation passes with valid file path."""
        test_file = temp_dir / "test.txt"
        test_file.write_text("test")

        result = validate_file_path(test_file, must_exist=True, must_be_file=True, strict=True)
        assert result == test_file

    def test_nonexistent_file(self, temp_dir):
        """Test validation fails with nonexistent file."""
        test_file = temp_dir / "nonexistent.txt"

        with pytest.raises(ValidationError):
            validate_file_path(test_file, must_exist=True, strict=True)

    def test_file_extension(self, temp_dir):
        """Test file extension validation."""
        test_file = temp_dir / "test.pt"
        test_file.write_text("test")

        validate_file_path(test_file, must_exist=True, extensions=['.pt', '.safetensors'], strict=True)

    def test_wrong_extension(self, temp_dir):
        """Test validation fails with wrong extension."""
        test_file = temp_dir / "test.txt"
        test_file.write_text("test")

        with pytest.raises(ValidationError):
            validate_file_path(test_file, must_exist=True, extensions=['.pt'], strict=True)


class TestSeedValidation:
    """Test seed validation."""

    def test_valid_seed(self):
        """Test validation passes with valid seed."""
        validate_seed(0, strict=True)
        validate_seed(12345, strict=True)
        validate_seed(0xffffffffffffffff, strict=True)

    def test_negative_seed(self):
        """Test validation fails with negative seed."""
        with pytest.raises(ValidationError):
            validate_seed(-1, strict=True)

    def test_too_large_seed(self):
        """Test validation fails with too large seed."""
        with pytest.raises(ValidationError):
            validate_seed(0xffffffffffffffff + 1, strict=True)


class TestStepsValidation:
    """Test steps validation."""

    def test_valid_steps(self):
        """Test validation passes with valid steps."""
        validate_steps(1, strict=True)
        validate_steps(30, strict=True)
        validate_steps(1000, strict=True)

    def test_zero_steps(self):
        """Test validation fails with zero steps."""
        with pytest.raises(ValidationError):
            validate_steps(0, strict=True)

    def test_negative_steps(self):
        """Test validation fails with negative steps."""
        with pytest.raises(ValidationError):
            validate_steps(-1, strict=True)

    def test_too_many_steps(self):
        """Test validation fails with too many steps."""
        with pytest.raises(ValidationError):
            validate_steps(10000, strict=True)
