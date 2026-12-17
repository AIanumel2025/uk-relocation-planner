"""
gunicorn's settings (it reads this file automatically).

Each worker is one process that answers one request at a time. That suits the
agent: PydanticAI keeps one event loop per thread and the Claude client is
created once per process, so a process must not run agent calls on several
threads at once. Three workers means three people can ask at the same time.
"""

import os

bind = "0.0.0.0:8000"
workers = int(os.environ.get("GUNICORN_WORKERS", "3"))
worker_class = "sync"

# an agent question can take a minute or two; the frontend waits up to 120 s
timeout = 150
graceful_timeout = 30

accesslog = "-"  # request log to the console, where `docker compose logs` shows it
