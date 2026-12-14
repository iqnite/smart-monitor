from typing import Any, Callable
from PySide6.QtCore import QObject, QRunnable, QThreadPool, Signal, Slot


class WorkerSignals(QObject):
    finished = Signal(object)
    error = Signal(str)


class ApiWorker(QRunnable):
    def __init__(self, func: Callable, *args, **kwargs):
        super().__init__()
        self.func = func
        self.args = args
        self.kwargs = kwargs
        self.signals = WorkerSignals()
        self._is_cancelled = False

    def cancel(self) -> None:
        self._is_cancelled = True

    @property
    def is_cancelled(self) -> bool:
        return self._is_cancelled

    @Slot()
    def run(self) -> None:
        if self._is_cancelled:
            return
        try:
            response = self.func(*self.args, **self.kwargs)
            if not self._is_cancelled:
                self.signals.finished.emit(response)
        except Exception as e:
            if not self._is_cancelled:
                self.signals.error.emit(str(e))


class AsyncWorkerMixin:
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._current_worker: ApiWorker | None = None
        self._thread_pool: QThreadPool | None = None

    @property
    def thread_pool(self) -> QThreadPool:
        if getattr(self, "_thread_pool", None) is None:
            self._thread_pool = QThreadPool.globalInstance()
        assert self._thread_pool is not None
        return self._thread_pool

    @thread_pool.setter
    def thread_pool(self, pool: QThreadPool) -> None:
        self._thread_pool = pool

    @property
    def current_worker(self) -> ApiWorker | None:
        return getattr(self, "_current_worker", None)

    @current_worker.setter
    def current_worker(self, worker: ApiWorker | None) -> None:
        self._current_worker = worker

    def start_worker(
        self,
        func: Callable,
        on_finished: Callable[[Any], None],
        on_error: Callable[[str], None],
        *args,
        **kwargs,
    ) -> ApiWorker:
        if self.current_worker is not None:
            return self.current_worker

        self.cancel_worker()

        worker = ApiWorker(func, *args, **kwargs)
        self._current_worker = worker

        def _on_finished(result: Any) -> None:
            if worker.is_cancelled or self._current_worker is not worker:
                return
            self._current_worker = None
            on_finished(result)

        def _on_error(error_message: str) -> None:
            if worker.is_cancelled or self._current_worker is not worker:
                return
            self._current_worker = None
            on_error(error_message)

        worker.signals.finished.connect(_on_finished)
        worker.signals.error.connect(_on_error)
        self.thread_pool.start(worker)
        return worker

    def cancel_worker(self) -> None:
        if getattr(self, "_current_worker", None) is not None:
            assert self._current_worker is not None
            self._current_worker.cancel()
            self._current_worker = None
