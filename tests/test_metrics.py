"""
Tests for metrics module.
"""

import pytest
import time
from metrics import (
    MetricsCollector,
    TimingMetric,
    Timer,
    get_metrics
)


class TestTimingMetric:
    """Test TimingMetric class."""

    def test_initialization(self):
        """Test TimingMetric initialization."""
        metric = TimingMetric(operation="test_op")
        assert metric.operation == "test_op"
        assert metric.count == 0
        assert metric.total_ms == 0.0
        assert metric.avg_ms == 0.0

    def test_add_timing(self):
        """Test adding timing measurements."""
        metric = TimingMetric(operation="test_op")

        metric.add(100.0)
        assert metric.count == 1
        assert metric.total_ms == 100.0
        assert metric.min_ms == 100.0
        assert metric.max_ms == 100.0
        assert metric.avg_ms == 100.0

        metric.add(200.0)
        assert metric.count == 2
        assert metric.total_ms == 300.0
        assert metric.min_ms == 100.0
        assert metric.max_ms == 200.0
        assert metric.avg_ms == 150.0

    def test_percentiles(self):
        """Test percentile calculations."""
        metric = TimingMetric(operation="test_op")

        # Add 100 measurements
        for i in range(1, 101):
            metric.add(float(i))

        assert metric.p50_ms == pytest.approx(50.0, rel=0.1)
        assert metric.p95_ms == pytest.approx(95.0, rel=0.1)
        assert metric.p99_ms == pytest.approx(99.0, rel=0.1)

    def test_to_dict(self):
        """Test conversion to dictionary."""
        metric = TimingMetric(operation="test_op")
        metric.add(100.0)

        result = metric.to_dict()
        assert result['operation'] == "test_op"
        assert result['count'] == 1
        assert result['avg_ms'] == 100.0


class TestMetricsCollector:
    """Test MetricsCollector class."""

    def test_initialization(self):
        """Test MetricsCollector initialization."""
        collector = MetricsCollector()
        assert collector is not None

    def test_record_timing(self):
        """Test recording timing metrics."""
        collector = MetricsCollector()
        collector.record_timing("test_op", 100.0)

        stats = collector.get_timing_stats("test_op")
        assert stats['count'] == 1
        assert stats['avg_ms'] == 100.0

    def test_increment_counter(self):
        """Test incrementing counters."""
        collector = MetricsCollector()

        collector.increment_counter("test_counter")
        collector.increment_counter("test_counter")
        collector.increment_counter("test_counter", value=3)

        counters = collector.get_counters()
        assert counters['test_counter'] == 5

    def test_set_gauge(self):
        """Test setting gauge values."""
        collector = MetricsCollector()

        collector.set_gauge("test_gauge", 42.0)
        collector.set_gauge("test_gauge", 43.0)

        gauges = collector.get_gauges()
        assert gauges['test_gauge'] == 43.0

    def test_record_error(self):
        """Test recording errors."""
        collector = MetricsCollector()

        collector.record_error("ValueError", "test_op")
        collector.record_error("ValueError", "test_op")

        errors = collector.get_errors()
        assert errors['test_op:ValueError'] == 2

        counters = collector.get_counters()
        assert counters['errors_total_type=ValueError'] == 2

    def test_get_summary(self):
        """Test getting metrics summary."""
        collector = MetricsCollector()

        collector.record_timing("test_op", 100.0)
        collector.increment_counter("test_counter")
        collector.set_gauge("test_gauge", 42.0)
        collector.record_error("ValueError")

        summary = collector.get_summary()

        assert 'uptime_seconds' in summary
        assert 'timings' in summary
        assert 'counters' in summary
        assert 'gauges' in summary
        assert 'errors' in summary

    def test_reset(self):
        """Test resetting metrics."""
        collector = MetricsCollector()

        collector.record_timing("test_op", 100.0)
        collector.increment_counter("test_counter")

        collector.reset()

        assert len(collector.get_counters()) == 0
        assert len(collector.get_timing_stats()) == 0


class TestTimer:
    """Test Timer context manager."""

    def test_timer_basic(self):
        """Test basic timer functionality."""
        collector = MetricsCollector()

        # Monkeypatch get_metrics to return our collector
        import metrics
        original_get_metrics = metrics.get_metrics
        metrics.get_metrics = lambda: collector

        try:
            with Timer("test_operation"):
                time.sleep(0.01)

            stats = collector.get_timing_stats("test_operation")
            assert stats['count'] == 1
            assert stats['avg_ms'] >= 10.0  # At least 10ms (we slept for 10ms)
        finally:
            metrics.get_metrics = original_get_metrics

    def test_timer_with_exception(self):
        """Test timer records errors on exception."""
        collector = MetricsCollector()

        import metrics
        original_get_metrics = metrics.get_metrics
        metrics.get_metrics = lambda: collector

        try:
            with pytest.raises(ValueError):
                with Timer("test_operation"):
                    raise ValueError("Test error")

            errors = collector.get_errors()
            assert 'ValueError' in str(errors)
        finally:
            metrics.get_metrics = original_get_metrics


class TestGlobalMetrics:
    """Test global metrics functions."""

    def test_get_metrics(self):
        """Test getting global metrics collector."""
        metrics1 = get_metrics()
        metrics2 = get_metrics()

        # Should return same instance
        assert metrics1 is metrics2
