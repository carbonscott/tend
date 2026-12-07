#!/usr/bin/env python3
"""Run the end-to-end checks and write a JSON record for the proof page.

    python3 tests/run.py [results.json]
"""
import json
import sys
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))


class Recorder(unittest.TextTestResult):
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.rows, self._t = [], {}

    def startTest(self, test):
        self._t[test.id()] = time.time()
        super().startTest(test)

    def _row(self, test, status, detail=""):
        doc = (test._testMethodDoc or "").strip().splitlines()
        claim = doc[0] if doc else test.id()
        expected = " ".join(l.strip() for l in doc[1:]).replace("expected:", "").strip()
        self.rows.append({"id": test.id().split(".", 1)[1], "group": test.id().split(".")[1][3:],
                          "claim": claim, "expected": expected, "status": status, "detail": detail,
                          "seconds": round(time.time() - self._t.get(test.id(), time.time()), 2)})

    def addSuccess(self, test):
        super().addSuccess(test)
        self._row(test, "PASS")

    def addFailure(self, test, err):
        super().addFailure(test, err)
        self._row(test, "FAIL", self._exc_info_to_string(err, test)[-1500:])

    def addError(self, test, err):
        super().addError(test, err)
        self._row(test, "FAIL", self._exc_info_to_string(err, test)[-1500:])


if __name__ == "__main__":
    suite = unittest.defaultTestLoader.loadTestsFromName("test_e2e")
    runner = unittest.TextTestRunner(resultclass=Recorder, verbosity=2)
    t0 = time.time()
    res = runner.run(suite)
    out = {"ran": res.testsRun, "passed": sum(r["status"] == "PASS" for r in res.rows),
           "failed": sum(r["status"] == "FAIL" for r in res.rows), "seconds": round(time.time() - t0, 1),
           "python": sys.version.split()[0], "rows": res.rows}
    if len(sys.argv) > 1:
        Path(sys.argv[1]).write_text(json.dumps(out, indent=1))
    sys.exit(0 if res.wasSuccessful() else 1)
