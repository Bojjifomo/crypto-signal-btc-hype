"""Jalankan kerjaan yang bisa nyangkut (jaringan, folder yang ditahan izin macOS) tanpa nahan halaman."""

from __future__ import annotations

import threading
import time

_jobs: dict = {}
_lock = threading.Lock()
GIVE_UP = 1800  # Lewat dari ini kerjaan yang nyangkut dianggap hilang dan boleh dimulai lagi.


class Job:
    def __init__(self):
        self.done, self.value, self.error, self.started = threading.Event(), None, None, time.monotonic()


def start(key, fn) -> Job:
    """Mulai di thread daemon. Kalau kerjaan yang sama masih jalan, ikut nunggu yang itu."""
    with _lock:
        old = _jobs.get(key)
        if old and not old.done.is_set() and time.monotonic() - old.started < GIVE_UP:
            return old
        job = _jobs[key] = Job()

    def run():
        try:
            job.value = fn()
        except Exception as exc:
            job.error = exc
        finally:
            job.done.set()
            with _lock:
                if _jobs.get(key) is job:
                    del _jobs[key]

    threading.Thread(target=run, name=f"job-{key}", daemon=True).start()
    return job


def result(job: Job, seconds: float):
    if not job.done.wait(max(0.0, seconds)):
        raise TimeoutError("belum selesai dalam batas waktu")
    if job.error:
        raise job.error
    return job.value


def bounded(key, fn, seconds: float):
    return result(start(key, fn), seconds)
