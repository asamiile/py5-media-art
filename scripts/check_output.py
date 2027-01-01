"""
Check a rendered work for a blank frame, a flash, or an incomplete README (see lib/output_check.py).

  uv run python scripts/check_output.py {work_name}   # exit 0 = PASS, 1 = FAIL
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))

from lib.output_check import check_output

if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    problems = check_output(sys.argv[1])
    print("[FAIL]\n- " + "\n- ".join(problems) if problems else "[PASS]")
    sys.exit(1 if problems else 0)
