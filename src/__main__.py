"""Allow ``py -m src`` as an alternative to ``py run.py``."""

from .cli import main

if __name__ == "__main__":
    raise SystemExit(main())
