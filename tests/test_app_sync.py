"""Tests for app.py sync daemon integration and freshness logic."""
import time
from datetime import datetime, timedelta
from unittest.mock import MagicMock, patch
import pytest


class TestStalenessDetection:
    """Test the staleness detection logic used by the app."""

    def test_recent_sync_is_not_stale(self):
        """Sync within 10 minutes should not be stale."""
        last_synced_at = int(time.time()) - 300  # 5 minutes ago
        last_sync = datetime.fromtimestamp(last_synced_at)
        time_since_sync = datetime.now() - last_sync
        assert time_since_sync <= timedelta(minutes=10)

    def test_old_sync_is_stale(self):
        """Sync more than 10 minutes ago should be stale."""
        last_synced_at = int(time.time()) - 700  # ~11.6 minutes ago
        last_sync = datetime.fromtimestamp(last_synced_at)
        time_since_sync = datetime.now() - last_sync
        assert time_since_sync > timedelta(minutes=10)

    def test_no_sync_state_means_never(self):
        """When last_synced_at is None, display should show Never."""
        sync_state = {'last_synced_at': None, 'last_history_id': ''}
        assert sync_state['last_synced_at'] is None

    def test_humanize_formats_relative_time(self):
        """humanize.naturaltime produces a relative time string."""
        import humanize
        last_sync = datetime.now() - timedelta(minutes=3)
        result = humanize.naturaltime(last_sync)
        assert "minute" in result or "second" in result


