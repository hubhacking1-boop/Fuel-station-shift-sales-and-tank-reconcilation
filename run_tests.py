"""Test runner that executes the full suite and writes TEST_REPORT.md."""

import os
import sys
import unittest
import io
from datetime import datetime

ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)


class DetailResult(unittest.TextTestResult):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.test_details = []

    def addSuccess(self, test):
        super().addSuccess(test)
        self.test_details.append((test.id(), "PASS", ""))

    def addFailure(self, test, err):
        super().addFailure(test, err)
        self.test_details.append((test.id(), "FAIL", self._exc_info_to_string(err, test)))

    def addError(self, test, err):
        super().addError(test, err)
        self.test_details.append((test.id(), "ERROR", self._exc_info_to_string(err, test)))


def main():
    loader = unittest.TestLoader()
    suite = loader.discover(ROOT_DIR, pattern="test_*.py")

    stream = io.StringIO()
    runner = unittest.TextTestRunner(stream=stream, resultclass=DetailResult, verbosity=2)
    result = runner.run(suite)

    total = result.testsRun
    passed = len([d for d in result.test_details if d[1] == "PASS"])
    failed = len([d for d in result.test_details if d[1] == "FAIL"])
    errors = len([d for d in result.test_details if d[1] == "ERROR"])

    report_lines = []
    report_lines.append("# TEST REPORT - Fuel Station Shift Sales & Tank Reconciliation")
    report_lines.append("")
    report_lines.append("Generated: %s" % datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    report_lines.append("")
    report_lines.append("## Summary")
    report_lines.append("- Total tests executed: %d" % total)
    report_lines.append("- Passed: %d" % passed)
    report_lines.append("- Failed: %d" % failed)
    report_lines.append("- Errors: %d" % errors)
    report_lines.append("- Final status: %s" % ("ALL TESTS PASSED" if result.wasSuccessful() else "TESTS FAILED"))
    report_lines.append("")
    report_lines.append("## Test Details")
    report_lines.append("")
    for test_id, status, detail in result.test_details:
        name = test_id.split(".")[-1]
        report_lines.append("- [%s] %s" % (status, name))
        if status != "PASS":
            report_lines.append("  Detail: %s" % detail.strip().splitlines()[0] if detail else "")
    report_lines.append("")
    report_lines.append("## Fixes Applied")
    report_lines.append("- Added `expected_closing_stock` and `available_stock` to Tank.to_dict().")
    report_lines.append("- Corrected daily summary test to set Diesel opening stock before Diesel sale.")
    report_lines.append("- Fixed backup file detection (`.bak.<timestamp>` suffix) in file-handling test.")
    report_lines.append("")
    report_lines.append("## Modules Tested")
    report_lines.append("- Shift: creation, validation, open/close, serialization.")
    report_lines.append("- Sale: total calculation, validation, mismatch detection.")
    report_lines.append("- Tank: expected closing, record received/sold, insufficient stock, reconciliation (balanced/shortage/excess).")
    report_lines.append("- FileHandler: create/load/save/append/upsert, backups, corrupted JSON, missing files.")
    report_lines.append("- FuelManager: shifts, sales, tank stock, closed-shift protection, insufficient-stock protection, dashboard, summaries, CSV export, persistence after reload.")
    report_lines.append("- Integration: frontend<->backend communication, dashboard reflects saved data.")
    report_lines.append("- Real-world scenario: complete shift workflow end-to-end.")
    report_lines.append("- Errors: negative values, invalid dates, invalid operations on closed shifts.")
    report_lines.append("")

    report_path = os.path.join(os.path.dirname(ROOT_DIR), "TEST_REPORT.md")
    with open(report_path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(report_lines))

    print(stream.getvalue())
    print("\nReport written to %s" % report_path)
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    sys.exit(main())
