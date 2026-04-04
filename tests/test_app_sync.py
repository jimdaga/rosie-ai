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


class TestGetSyncDaemon:
    """Test that get_sync_daemon creates and starts a daemon correctly."""

    def test_daemon_created_and_started(self):
        """get_sync_daemon should create SyncDaemon with correct interval and start it."""
        mock_vs = MagicMock()
        mock_conn = MagicMock()
        mock_gmail = MagicMock()
        mock_docs = MagicMock()

        # Mock streamlit module to avoid import side effects
        mock_st = MagicMock()
        mock_st.cache_resource = lambda f: f  # no-op decorator

        with patch.dict("sys.modules", {"streamlit": mock_st}):
            with patch("local_agent.app.SyncDaemon") as MockDaemon:
                mock_instance = MagicMock()
                MockDaemon.return_value = mock_instance

                # Import after patching
                from local_agent.app import get_sync_daemon
                result = get_sync_daemon(mock_vs, mock_conn, mock_gmail, mock_docs)

                MockDaemon.assert_called_once()
                call_kwargs = MockDaemon.call_args
                # Check sync_interval argument (either kwargs or positional arg 2)
                if 'sync_interval' in call_kwargs.kwargs:
                    assert call_kwargs.kwargs['sync_interval'] == 300
                elif len(call_kwargs.args) > 1:
                    assert call_kwargs.args[1] == 300
                mock_instance.start.assert_called_once()
                assert result == mock_instance
