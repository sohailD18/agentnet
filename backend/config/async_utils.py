from concurrent.futures import ThreadPoolExecutor

from django.db import close_old_connections

_pool = ThreadPoolExecutor(max_workers=4)


def run_async(fn, *args, **kwargs):
    """Run fn in a background thread. At scale, swap this one function for Celery's .delay()."""

    def wrapper():
        try:
            fn(*args, **kwargs)
        except Exception as exc:  # never let a worker die silently
            print(f"[run_async] {fn.__name__} failed: {exc}")
        finally:
            close_old_connections()

    _pool.submit(wrapper)