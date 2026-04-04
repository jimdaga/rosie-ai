import threading
import time
import pytest
from unittest.mock import MagicMock, patch
from local_agent.sync.daemon import SyncDaemon, BackoffState


class TestBackoffState:
    def test_record_failure_doubles_delay(self):
        b = BackoffState(initial=30, max_delay=300, multiplier=2)
        assert b.record_failure() == 60
        assert b.record_failure() == 120
        assert b.record_failure() == 240
        assert b.record_failure() == 300  # capped
        assert b.record_failure() == 300  # stays capped

    def test_record_success_resets(self):
        b = BackoffState(initial=30, max_delay=300, multiplier=2)
        b.record_failure()
        b.record_failure()
        b.record_success()
        assert b.current == 30
        assert b.failure_count == 0


class TestSyncDaemon:
    def test_start_creates_alive_thread(self):
        daemon = SyncDaemon(sync_fn=MagicMock(), sync_interval=1)
        daemon.start()
        assert daemon._thread is not None
        assert daemon._thread.is_alive()
        daemon.stop(timeout=3)

    def test_stop_terminates_thread(self):
        daemon = SyncDaemon(sync_fn=MagicMock(), sync_interval=1)
        daemon.start()
        daemon.stop(timeout=3)
        assert daemon._thread is None or not daemon._thread.is_alive()

    def test_lock_prevents_concurrent_sync(self):
        slow_fn = MagicMock(side_effect=lambda: time.sleep(0.5))
        daemon = SyncDaemon(sync_fn=slow_fn, sync_interval=60)
        daemon.start()
        time.sleep(0.1)  # Let sync start
        assert daemon.is_sync_in_progress()
        daemon.stop(timeout=3)

    def test_auth_error_stops_daemon(self):
        from google.auth.exceptions import RefreshError
        fail_fn = MagicMock(side_effect=RefreshError("Token expired"))
        daemon = SyncDaemon(sync_fn=fail_fn, sync_interval=1)
        daemon.start()
        time.sleep(0.5)  # Let it attempt sync
        assert daemon._stop_event.is_set()
        daemon.stop(timeout=3)

    def test_transient_error_triggers_backoff(self):
        call_count = 0
        def fail_then_stop():
            nonlocal call_count
            call_count += 1
            if call_count <= 2:
                raise ConnectionError("Network down")
        daemon = SyncDaemon(sync_fn=fail_then_stop, sync_interval=1)
        daemon._backoff = BackoffState(initial=1, max_delay=5, multiplier=2)
        daemon.start()
        time.sleep(3)  # Let it retry
        daemon.stop(timeout=3)
        assert daemon._backoff.failure_count >= 1

    def test_success_resets_backoff(self):
        call_count = 0
        def fail_once_then_succeed():
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                raise ConnectionError("Temporary")
        daemon = SyncDaemon(sync_fn=fail_once_then_succeed, sync_interval=1)
        daemon._backoff = BackoffState(initial=1, max_delay=5, multiplier=2)
        daemon.start()
        time.sleep(4)  # Let it fail once then succeed
        daemon.stop(timeout=3)
        assert daemon._backoff.current == 1  # Reset after success
