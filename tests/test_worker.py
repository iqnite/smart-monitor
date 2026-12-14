import unittest
from typing import Any, Callable

from PySide6.QtCore import QRunnable, QThreadPool

from smartmonitor.worker import AsyncWorkerMixin


class QueuedThreadPool(QThreadPool):
    def __init__(self):
        super().__init__()
        self.workers = []
        self.priorities = []

    def start(
        self,
        worker: QRunnable | Callable[[], Any],
        priority: int | None = None,
    ):
        self.workers.append(worker)
        self.priorities.append(priority)


class WorkerHarness(AsyncWorkerMixin):
    pass


class AsyncWorkerMixinTests(unittest.TestCase):
    def test_repeated_refresh_keeps_in_flight_worker(self):
        harness = WorkerHarness()
        harness.thread_pool = QueuedThreadPool()
        results = []

        worker = harness.start_worker(lambda: "fresh", results.append, self.fail)
        repeated_worker = harness.start_worker(
            lambda: "duplicate", results.append, self.fail
        )

        self.assertIs(repeated_worker, worker)
        self.assertFalse(worker.is_cancelled)
        self.assertEqual(len(harness.thread_pool.workers), 1)

        worker.run()

        self.assertEqual(results, ["fresh"])
        self.assertIsNone(harness.current_worker)


if __name__ == "__main__":
    unittest.main()
