"""Entry point for Projectlab5 - JFET Analyzer.

Examples
--------
    py run.py                                  # default self-bias case (J4)
    py run.py bias --vdd 15 --rd 2 --rs 1
    py run.py bias --vgs -2 --idss 8 --vp -4   # transfer check (J3)
    py run.py transfer --vgs -2
    py run.py selftest                         # J1-J7 validation
"""

from __future__ import annotations

from src.cli import main

if __name__ == "__main__":
    raise SystemExit(main())
