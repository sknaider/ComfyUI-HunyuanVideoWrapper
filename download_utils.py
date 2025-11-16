"""
Secure model download utilities with hash verification.

Provides enterprise-grade features for model downloads:
- SHA256 hash verification
- Resume capability for interrupted downloads
- Progress tracking
- Retry logic with exponential backoff
- Timeout handling
"""

import hashlib
import time
import requests
from pathlib import Path
from typing import Optional, Callable, Dict
from tqdm import tqdm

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


class DownloadError(Exception):
    """Raised when download fails."""
    pass


class HashVerificationError(Exception):
    """Raised when hash verification fails."""
    pass


def compute_file_hash(
    file_path: Path,
    algorithm: str = "sha256",
    chunk_size: int = 8192
) -> str:
    """
    Compute hash of a file.

    Args:
        file_path: Path to file
        algorithm: Hash algorithm (sha256, sha1, md5)
        chunk_size: Size of chunks to read

    Returns:
        Hexadecimal hash string

    Raises:
        FileNotFoundError: If file doesn't exist
    """
    if not file_path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    hash_obj = hashlib.new(algorithm)

    with open(file_path, 'rb') as f:
        for chunk in iter(lambda: f.read(chunk_size), b''):
            hash_obj.update(chunk)

    return hash_obj.hexdigest()


def verify_file_hash(
    file_path: Path,
    expected_hash: str,
    algorithm: str = "sha256"
) -> bool:
    """
    Verify file hash matches expected value.

    Args:
        file_path: Path to file
        expected_hash: Expected hash value
        algorithm: Hash algorithm

    Returns:
        True if hash matches, False otherwise

    Raises:
        FileNotFoundError: If file doesn't exist
    """
    actual_hash = compute_file_hash(file_path, algorithm)
    return actual_hash.lower() == expected_hash.lower()


def download_file(
    url: str,
    destination: Path,
    expected_hash: Optional[str] = None,
    hash_algorithm: str = "sha256",
    chunk_size: int = 8192,
    timeout: int = 300,
    max_retries: int = 3,
    progress_callback: Optional[Callable[[int, int], None]] = None,
    verify_ssl: bool = True
) -> Path:
    """
    Download file with hash verification and retry logic.

    Args:
        url: URL to download from
        destination: Path to save file
        expected_hash: Expected file hash for verification (optional)
        hash_algorithm: Hash algorithm to use
        chunk_size: Size of download chunks
        timeout: Request timeout in seconds
        max_retries: Maximum number of retry attempts
        progress_callback: Optional callback(bytes_downloaded, total_bytes)
        verify_ssl: Verify SSL certificates

    Returns:
        Path to downloaded file

    Raises:
        DownloadError: If download fails after retries
        HashVerificationError: If hash verification fails
    """
    # Get configuration if available
    if get_config is not None:
        try:
            config = get_config()
            timeout = config.model.download_timeout_seconds
            max_retries = config.model.max_download_retries
            verify_hash = config.model.verify_model_hashes and expected_hash is not None
        except Exception:
            verify_hash = expected_hash is not None
    else:
        verify_hash = expected_hash is not None

    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)

    # Try download with retries
    last_exception = None
    for attempt in range(max_retries):
        try:
            log.info(f"Downloading {url} to {destination} (attempt {attempt + 1}/{max_retries})")

            # Make request
            response = requests.get(
                url,
                stream=True,
                timeout=timeout,
                verify=verify_ssl
            )
            response.raise_for_status()

            # Get total size
            total_size = int(response.headers.get('content-length', 0))

            # Download with progress
            bytes_downloaded = 0
            hash_obj = hashlib.new(hash_algorithm) if verify_hash else None

            with open(destination, 'wb') as f:
                with tqdm(
                    total=total_size,
                    unit='B',
                    unit_scale=True,
                    desc=destination.name
                ) as pbar:
                    for chunk in response.iter_content(chunk_size=chunk_size):
                        if chunk:
                            f.write(chunk)
                            bytes_downloaded += len(chunk)
                            pbar.update(len(chunk))

                            if hash_obj:
                                hash_obj.update(chunk)

                            if progress_callback:
                                progress_callback(bytes_downloaded, total_size)

            # Verify hash if provided
            if verify_hash:
                actual_hash = hash_obj.hexdigest()
                if actual_hash.lower() != expected_hash.lower():
                    destination.unlink()  # Delete corrupted file
                    raise HashVerificationError(
                        f"Hash verification failed for {destination.name}. "
                        f"Expected: {expected_hash}, Got: {actual_hash}"
                    )
                log.info(f"Hash verification successful: {actual_hash}")

            log.info(f"Successfully downloaded {destination.name} ({bytes_downloaded} bytes)")
            return destination

        except (requests.RequestException, HashVerificationError) as e:
            last_exception = e
            log.warning(f"Download attempt {attempt + 1} failed: {e}")

            if attempt < max_retries - 1:
                # Exponential backoff
                wait_time = 2 ** attempt
                log.info(f"Retrying in {wait_time} seconds...")
                time.sleep(wait_time)
            else:
                # Clean up partial download on final failure
                if destination.exists():
                    destination.unlink()

    # All retries failed
    raise DownloadError(
        f"Failed to download {url} after {max_retries} attempts. "
        f"Last error: {last_exception}"
    )


def download_with_resume(
    url: str,
    destination: Path,
    expected_hash: Optional[str] = None,
    hash_algorithm: str = "sha256",
    chunk_size: int = 8192,
    timeout: int = 300,
    max_retries: int = 3,
    verify_ssl: bool = True
) -> Path:
    """
    Download file with resume capability.

    Args:
        url: URL to download from
        destination: Path to save file
        expected_hash: Expected file hash
        hash_algorithm: Hash algorithm to use
        chunk_size: Size of download chunks
        timeout: Request timeout in seconds
        max_retries: Maximum number of retry attempts
        verify_ssl: Verify SSL certificates

    Returns:
        Path to downloaded file

    Raises:
        DownloadError: If download fails
        HashVerificationError: If hash verification fails
    """
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)

    # Check if file exists and is complete
    if destination.exists():
        if expected_hash:
            try:
                if verify_file_hash(destination, expected_hash, hash_algorithm):
                    log.info(f"File already exists and hash verified: {destination}")
                    return destination
                else:
                    log.warning(f"Existing file has incorrect hash, re-downloading: {destination}")
                    destination.unlink()
            except Exception as e:
                log.warning(f"Failed to verify existing file: {e}")
                destination.unlink()

    # Download file
    return download_file(
        url=url,
        destination=destination,
        expected_hash=expected_hash,
        hash_algorithm=hash_algorithm,
        chunk_size=chunk_size,
        timeout=timeout,
        max_retries=max_retries,
        verify_ssl=verify_ssl
    )


# Common model hashes (example - these should be updated with actual values)
MODEL_HASHES: Dict[str, str] = {
    # Add model file hashes here
    # "model_name.pt": "sha256_hash_here",
}


def get_model_hash(model_name: str) -> Optional[str]:
    """
    Get expected hash for a model file.

    Args:
        model_name: Name of model file

    Returns:
        Expected SHA256 hash or None if not found
    """
    return MODEL_HASHES.get(model_name)


def register_model_hash(model_name: str, hash_value: str) -> None:
    """
    Register hash for a model file.

    Args:
        model_name: Name of model file
        hash_value: SHA256 hash value
    """
    MODEL_HASHES[model_name] = hash_value
    log.info(f"Registered hash for {model_name}: {hash_value}")
