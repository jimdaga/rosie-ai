"""Background sync daemon with exponential backoff."""
import threading
import time
import structlog
from google.auth.exceptions import RefreshError
from local_agent.gmail.sync import RateLimitError

logger = structlog.get_logger()


class BackoffState:
    def __init__(self, initial=30, max_delay=300, multiplier=2):
        self.initial = initial
        self.max_delay = max_delay
        self.multiplier = multiplier
        self.current = initial
        self.failure_count = 0

    def record_failure(self):
        self.failure_count += 1
        self.current = min(self.current * self.multiplier, self.max_delay)
        return self.current

    def record_success(self):
        self.failure_count = 0
        self.current = self.initial


class SyncDaemon:
    def __init__(self, sync_fn, sync_interval=300, post_sync_hooks=None):
        self._sync_fn = sync_fn
        self._sync_interval = sync_interval
        self._stop_event = threading.Event()
        self._thread = None
        self._lock = threading.Lock()
        self._backoff = BackoffState(initial=30, max_delay=300)
        self._post_sync_hooks = post_sync_hooks or []
        # Manual sync state
        self._manual_status = "idle"  # idle | running | success | error
        self._manual_result = None
        self._manual_error = None
        self._manual_started_at = None

    def start(self):
        if self._thread is not None and self._thread.is_alive():
            logger.warning("sync_daemon_already_running")
            return
        self._stop_event.clear()
        self._thread = threading.Thread(target=self._run, daemon=True, name="sync-daemon")
        self._thread.start()
        logger.info("sync_daemon_started", interval_seconds=self._sync_interval)

    def stop(self, timeout=10):
        if self._thread is None:
            return
        self._stop_event.set()
        self._thread.join(timeout=timeout)
        if self._thread.is_alive():
            logger.error("sync_daemon_stop_timeout", timeout_seconds=timeout)
        else:
            logger.info("sync_daemon_stopped")
        self._thread = None

    def is_sync_in_progress(self):
        return self._lock.locked()

    @property
    def manual_sync_status(self):
        """Get the current manual sync status: idle, running, success, or error."""
        return self._manual_status

    @property
    def manual_sync_result(self):
        """Get the result dict from the last manual sync (if success)."""
        return self._manual_result

    @property
    def manual_sync_error(self):
        """Get the error string from the last manual sync (if error)."""
        return self._manual_error

    @property
    def manual_sync_started_at(self):
        """Get the timestamp when the manual sync started."""
        return self._manual_started_at

    def trigger_manual_sync(self, manual_sync_fn):
        """Run a manual sync in the background using the shared lock.

        Args:
            manual_sync_fn: Callable that performs the sync and returns a result dict.
                            Must raise on error.

        Returns:
            True if sync was started, False if one is already in progress.
        """
        if self._lock.locked():
            return False

        self._manual_status = "running"
        self._manual_result = None
        self._manual_error = None
        self._manual_started_at = time.time()

        thread = threading.Thread(target=self._run_manual, args=(manual_sync_fn,), daemon=True, name="manual-sync")
        thread.start()
        return True

    def _run_manual(self, manual_sync_fn):
        """Execute the manual sync function under the shared lock."""
        if not self._lock.acquire(blocking=False):
            self._manual_status = "error"
            self._manual_error = "Another sync is already running."
            return
        try:
            result = manual_sync_fn()
            self._manual_result = result
            self._manual_status = "success"
            logger.info("manual_sync_complete", result=result)
        except Exception as e:
            self._manual_error = str(e)
            self._manual_status = "error"
            logger.error("manual_sync_failed", error=str(e))
        finally:
            self._lock.release()

    def clear_manual_status(self):
        """Reset manual sync status back to idle."""
        self._manual_status = "idle"
        self._manual_result = None
        self._manual_error = None
        self._manual_started_at = None

    def _run(self):
        while not self._stop_event.is_set():
            sleep_time = self._sync_interval
            try:
                if self._lock.acquire(blocking=False):
                    try:
                        self._sync_fn()
                        # Run post-sync hooks (e.g., suggestion extraction)
                        for hook in self._post_sync_hooks:
                            try:
                                hook()
                            except Exception as e:
                                logger.warning("post_sync_hook_failed", hook=hook.__name__, error=str(e))
                        self._backoff.record_success()
                    finally:
                        self._lock.release()
                else:
                    logger.debug("sync_already_in_progress_skipping")
            except RefreshError as e:
                logger.error("sync_auth_failed_stopping", error=str(e))
                self._stop_event.set()
                break
            except RateLimitError as e:
                sleep_time = e.retry_after_seconds
                logger.warning("sync_rate_limited", retry_after_seconds=sleep_time)
            except Exception as e:
                sleep_time = self._backoff.record_failure()
                logger.warning("sync_cycle_failed", error=str(e), next_retry_seconds=sleep_time, failure_count=self._backoff.failure_count)

            self._stop_event.wait(timeout=sleep_time)
