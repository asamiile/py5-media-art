"""
Check a work for a blank frame, a flash, or an incomplete README (see lib/output_check.py).

  uv run python scripts/check_output.py --trial {work_name}  # before rendering: draw the first 5 seconds (lib/trial.py)
  uv run python scripts/check_output.py {work_name}          # after rendering
                                                             # exit 0 = PASS, 1 = FAIL
An empty start or an almost empty picture that main.py declares in INTENT is listed, and passes.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))

from lib.output_check import check_output, split_intended
from lib.trial import check_trial

if __name__ == "__main__":
    names = [a for a in sys.argv[1:] if a != "--trial"]
    if len(names) != 1:
        sys.exit(__doc__)
    problems = (check_trial if "--trial" in sys.argv else check_output)(names[0])
    problems, intended = split_intended(names[0], problems)
    print("[FAIL]\n- " + "\n- ".join(problems) if problems else "[PASS]")
    for finding in intended:
        print(f"[INTENDED] {finding}")
    sys.exit(1 if problems else 0)
