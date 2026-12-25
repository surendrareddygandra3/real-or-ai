# Logging

Every program writes what it does to the screen and to `logs/<program>.log`.

```
2026-12-25 16:10:02 | INFO    | 1225-161002-3fa9 | scripts.check_setup | Python 3.11.4
```

| Part | Meaning |
|---|---|
| Date and time | When it happened |
| Level | `DEBUG`, `INFO`, `WARNING` or `ERROR` |
| Run ID | The same for every line of one run. Search for it to see that run only |
| Module | Which file wrote the line |
| Message | What happened |

The first line of each run records the Git branch and commit, so any result can be traced to the exact code. If a program crashes, the full error is saved too.

## Use it in code

```python
from src.common.logger import get_logger, setup_logging

logger = get_logger(__name__)


def main():
    setup_logging("train")  # once, when the program starts
    logger.info("Loaded %d images", 500)
```

- Use `logger`, not `print`.
- Use `logger.exception("...")` inside `except` to save the full error.
- Never log passwords, keys or a user's private details.

For more detail, set the level before running: `$env:LOG_LEVEL = "DEBUG"`.

A log file is split at 5 MB, and the five older parts are kept.
