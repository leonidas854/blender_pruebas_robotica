"""Lectura continua de webcam: consumir la imagen más reciente, sin cola."""
import threading
import time


class LatestFrame:
    def __init__(self, capture):
        self.capture = capture
        self.condition = threading.Condition()
        self.stopped = threading.Event()
        self.latest = None
        self.sequence = 0
        self.consumed = 0
        self.skipped = 0
        self.finished = False
        self.error = None
        self.thread = threading.Thread(target=self._read, name='webcam-reader', daemon=True)
        self.thread.start()

    def _read(self):
        try:
            while not self.stopped.is_set():
                ok, frame = self.capture.read()
                if not ok:
                    break
                with self.condition:
                    self.sequence += 1
                    self.latest = (frame, time.time_ns() // 1_000_000, time.monotonic())
                    self.condition.notify_all()
        except Exception as exc:
            self.error = exc
        finally:
            with self.condition:
                self.finished = True
                self.condition.notify_all()

    def read(self, timeout=2.):
        with self.condition:
            ready = self.condition.wait_for(
                lambda: self.sequence > self.consumed or self.finished, timeout)
            if self.error:
                raise RuntimeError('Error de lectura de webcam') from self.error
            if not ready:
                raise RuntimeError('La webcam no entrega imágenes')
            if self.sequence == self.consumed:
                return None
            self.skipped += max(0, self.sequence - self.consumed - 1)
            self.consumed = self.sequence
            return self.latest

    def close(self):
        self.stopped.set()
        self.thread.join(timeout=2.)
        # No llamar release mientras otro hilo está dentro de read().
        if not self.thread.is_alive():
            self.capture.release()
