"""
Enterprise metrics and monitoring for ComfyUI-HunyuanVideoWrapper.

Provides:
- Performance metrics collection
- Operation timing
- Memory usage tracking
- Error rate monitoring
- Custom metrics
"""

import time
import torch
from datetime import datetime
from typing import Dict, Any, Optional, List
from collections import defaultdict, deque
from dataclasses import dataclass, field
from threading import Lock

try:
    from .logging_config import get_logger
    log = get_logger(__name__)
except ImportError:
    import logging
    log = logging.getLogger(__name__)


@dataclass
class MetricValue:
    """Single metric value with timestamp."""
    value: float
    timestamp: datetime
    labels: Dict[str, str] = field(default_factory=dict)


@dataclass
class TimingMetric:
    """Timing metric statistics."""
    operation: str
    count: int = 0
    total_ms: float = 0.0
    min_ms: float = float('inf')
    max_ms: float = 0.0
    recent_values: deque = field(default_factory=lambda: deque(maxlen=100))

    @property
    def avg_ms(self) -> float:
        """Average duration in milliseconds."""
        return self.total_ms / self.count if self.count > 0 else 0.0

    @property
    def p50_ms(self) -> float:
        """50th percentile (median) duration."""
        if not self.recent_values:
            return 0.0
        sorted_values = sorted(self.recent_values)
        return sorted_values[len(sorted_values) // 2]

    @property
    def p95_ms(self) -> float:
        """95th percentile duration."""
        if not self.recent_values:
            return 0.0
        sorted_values = sorted(self.recent_values)
        idx = int(len(sorted_values) * 0.95)
        return sorted_values[min(idx, len(sorted_values) - 1)]

    @property
    def p99_ms(self) -> float:
        """99th percentile duration."""
        if not self.recent_values:
            return 0.0
        sorted_values = sorted(self.recent_values)
        idx = int(len(sorted_values) * 0.99)
        return sorted_values[min(idx, len(sorted_values) - 1)]

    def add(self, duration_ms: float):
        """Add a timing measurement."""
        self.count += 1
        self.total_ms += duration_ms
        self.min_ms = min(self.min_ms, duration_ms)
        self.max_ms = max(self.max_ms, duration_ms)
        self.recent_values.append(duration_ms)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            'operation': self.operation,
            'count': self.count,
            'avg_ms': self.avg_ms,
            'min_ms': self.min_ms if self.min_ms != float('inf') else 0.0,
            'max_ms': self.max_ms,
            'p50_ms': self.p50_ms,
            'p95_ms': self.p95_ms,
            'p99_ms': self.p99_ms
        }


class MetricsCollector:
    """
    Thread-safe metrics collector.

    Collects and aggregates various metrics:
    - Timing metrics (operation duration)
    - Counter metrics (events)
    - Gauge metrics (current values)
    - Memory metrics
    """

    def __init__(self):
        self._lock = Lock()
        self._timings: Dict[str, TimingMetric] = {}
        self._counters: Dict[str, int] = defaultdict(int)
        self._gauges: Dict[str, float] = {}
        self._errors: Dict[str, int] = defaultdict(int)
        self._memory_samples: deque = deque(maxlen=1000)
        self._start_time = datetime.utcnow()

    def record_timing(self, operation: str, duration_ms: float, labels: Optional[Dict[str, str]] = None):
        """
        Record timing metric.

        Args:
            operation: Name of operation
            duration_ms: Duration in milliseconds
            labels: Optional labels for categorization
        """
        with self._lock:
            if operation not in self._timings:
                self._timings[operation] = TimingMetric(operation=operation)

            self._timings[operation].add(duration_ms)

            # Log slow operations
            try:
                from .config import get_config
                config = get_config()
                threshold = config.performance.slow_operation_threshold_ms
                if duration_ms > threshold:
                    log.warning(
                        f"Slow operation detected: {operation} took {duration_ms:.2f}ms "
                        f"(threshold: {threshold}ms)",
                        extra={'operation': operation, 'duration_ms': duration_ms}
                    )
            except Exception:
                pass

    def increment_counter(self, name: str, value: int = 1, labels: Optional[Dict[str, str]] = None):
        """
        Increment counter metric.

        Args:
            name: Counter name
            value: Amount to increment
            labels: Optional labels
        """
        with self._lock:
            key = name
            if labels:
                key = f"{name}_{':'.join(f'{k}={v}' for k, v in sorted(labels.items()))}"
            self._counters[key] += value

    def set_gauge(self, name: str, value: float, labels: Optional[Dict[str, str]] = None):
        """
        Set gauge metric value.

        Args:
            name: Gauge name
            value: Current value
            labels: Optional labels
        """
        with self._lock:
            key = name
            if labels:
                key = f"{name}_{':'.join(f'{k}={v}' for k, v in sorted(labels.items()))}"
            self._gauges[key] = value

    def record_error(self, error_type: str, operation: Optional[str] = None):
        """
        Record error occurrence.

        Args:
            error_type: Type of error
            operation: Optional operation name
        """
        with self._lock:
            key = f"{operation}:{error_type}" if operation else error_type
            self._errors[key] += 1
            self.increment_counter('errors_total', labels={'type': error_type})

    def record_memory(self, device: Optional[torch.device] = None):
        """
        Record current memory usage.

        Args:
            device: CUDA device (if None, use default)
        """
        if not torch.cuda.is_available():
            return

        try:
            if device is None:
                device = torch.device('cuda')

            allocated_gb = torch.cuda.memory_allocated(device) / 1024**3
            reserved_gb = torch.cuda.memory_reserved(device) / 1024**3
            max_allocated_gb = torch.cuda.max_memory_allocated(device) / 1024**3

            sample = {
                'timestamp': datetime.utcnow(),
                'allocated_gb': allocated_gb,
                'reserved_gb': reserved_gb,
                'max_allocated_gb': max_allocated_gb
            }

            with self._lock:
                self._memory_samples.append(sample)

            self.set_gauge('cuda_memory_allocated_gb', allocated_gb)
            self.set_gauge('cuda_memory_reserved_gb', reserved_gb)
            self.set_gauge('cuda_memory_max_allocated_gb', max_allocated_gb)

            # Check memory warning threshold
            try:
                from .config import get_config
                config = get_config()
                if config.performance.enable_memory_tracking:
                    total_memory = torch.cuda.get_device_properties(device).total_memory / 1024**3
                    usage_ratio = allocated_gb / total_memory
                    if usage_ratio > config.performance.memory_warning_threshold_gb:
                        log.warning(
                            f"High memory usage: {allocated_gb:.2f}GB / {total_memory:.2f}GB "
                            f"({usage_ratio:.1%})",
                            extra={'allocated_gb': allocated_gb, 'total_gb': total_memory}
                        )
            except Exception:
                pass

        except Exception as e:
            log.debug(f"Failed to record memory metrics: {e}")

    def get_timing_stats(self, operation: Optional[str] = None) -> Dict[str, Any]:
        """
        Get timing statistics.

        Args:
            operation: Specific operation name (None for all)

        Returns:
            Dictionary of timing statistics
        """
        with self._lock:
            if operation:
                metric = self._timings.get(operation)
                return metric.to_dict() if metric else {}
            else:
                return {op: metric.to_dict() for op, metric in self._timings.items()}

    def get_counters(self) -> Dict[str, int]:
        """Get all counter values."""
        with self._lock:
            return dict(self._counters)

    def get_gauges(self) -> Dict[str, float]:
        """Get all gauge values."""
        with self._lock:
            return dict(self._gauges)

    def get_errors(self) -> Dict[str, int]:
        """Get error counts."""
        with self._lock:
            return dict(self._errors)

    def get_memory_stats(self) -> Dict[str, Any]:
        """Get memory statistics."""
        with self._lock:
            if not self._memory_samples:
                return {}

            recent = list(self._memory_samples)
            current = recent[-1] if recent else {}

            return {
                'current': current,
                'samples_count': len(recent),
                'avg_allocated_gb': sum(s['allocated_gb'] for s in recent) / len(recent),
                'max_allocated_gb': max(s['allocated_gb'] for s in recent),
                'avg_reserved_gb': sum(s['reserved_gb'] for s in recent) / len(recent)
            }

    def get_summary(self) -> Dict[str, Any]:
        """
        Get comprehensive metrics summary.

        Returns:
            Dictionary containing all metrics
        """
        uptime_seconds = (datetime.utcnow() - self._start_time).total_seconds()

        return {
            'uptime_seconds': uptime_seconds,
            'timings': self.get_timing_stats(),
            'counters': self.get_counters(),
            'gauges': self.get_gauges(),
            'errors': self.get_errors(),
            'memory': self.get_memory_stats()
        }

    def reset(self):
        """Reset all metrics."""
        with self._lock:
            self._timings.clear()
            self._counters.clear()
            self._gauges.clear()
            self._errors.clear()
            self._memory_samples.clear()
            self._start_time = datetime.utcnow()

    def print_summary(self):
        """Print metrics summary to log."""
        summary = self.get_summary()

        log.info("=== METRICS SUMMARY ===")
        log.info(f"Uptime: {summary['uptime_seconds']:.2f} seconds")

        if summary['timings']:
            log.info("\nTiming Metrics:")
            for op, stats in summary['timings'].items():
                log.info(
                    f"  {op}: count={stats['count']}, "
                    f"avg={stats['avg_ms']:.2f}ms, "
                    f"p95={stats['p95_ms']:.2f}ms, "
                    f"max={stats['max_ms']:.2f}ms"
                )

        if summary['counters']:
            log.info("\nCounters:")
            for name, value in summary['counters'].items():
                log.info(f"  {name}: {value}")

        if summary['errors']:
            log.info("\nErrors:")
            for error, count in summary['errors'].items():
                log.info(f"  {error}: {count}")

        if summary['memory']:
            log.info("\nMemory:")
            mem = summary['memory']
            if 'current' in mem and mem['current']:
                log.info(f"  Current allocated: {mem['current']['allocated_gb']:.2f}GB")
                log.info(f"  Average allocated: {mem['avg_allocated_gb']:.2f}GB")
                log.info(f"  Max allocated: {mem['max_allocated_gb']:.2f}GB")


# Global metrics collector instance
_metrics_collector: Optional[MetricsCollector] = None


def get_metrics() -> MetricsCollector:
    """
    Get global metrics collector instance.

    Returns:
        MetricsCollector instance
    """
    global _metrics_collector
    if _metrics_collector is None:
        _metrics_collector = MetricsCollector()
    return _metrics_collector


class Timer:
    """
    Context manager for timing operations.

    Example:
        with Timer("model_inference"):
            result = model(input)
    """

    def __init__(self, operation: str, labels: Optional[Dict[str, str]] = None):
        self.operation = operation
        self.labels = labels
        self.start_time = None
        self.duration_ms = None

    def __enter__(self):
        self.start_time = time.perf_counter()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        duration = time.perf_counter() - self.start_time
        self.duration_ms = duration * 1000.0

        metrics = get_metrics()
        metrics.record_timing(self.operation, self.duration_ms, self.labels)

        if exc_type is not None:
            metrics.record_error(exc_type.__name__, self.operation)
