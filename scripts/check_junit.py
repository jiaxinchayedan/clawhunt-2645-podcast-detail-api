"""读取 pytest --junitxml 产物，输出 tests/failures/errors/skipped。"""
from __future__ import annotations

import sys
import xml.etree.ElementTree as ET
from pathlib import Path


def main() -> int:
    path = Path(sys.argv[1] if len(sys.argv) > 1 else ".artifacts/junit.xml")
    root = ET.parse(path).getroot()
    suites = [root] if root.tag == "testsuite" else list(root.iter("testsuite"))
    totals = {"tests": 0, "failures": 0, "errors": 0, "skipped": 0}
    for suite in suites:
        for key in totals:
            totals[key] += int(suite.get(key, 0) or 0)
    print(" ".join(f"{k}={v}" for k, v in totals.items()))
    return 0 if totals["failures"] == 0 and totals["errors"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
