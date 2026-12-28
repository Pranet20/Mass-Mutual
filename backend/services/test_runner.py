"""Run only the system suite, outside the application process and storage."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import unittest


class TimedResult(unittest.TestResult):
    def __init__(self):
        super().__init__()
        self.details = []

    def startTest(self, test):
        self.started = time.perf_counter()
        super().startTest(test)

    def stopTest(self, test):
        duration = (time.perf_counter() - self.started) * 1000
        status = "PASSED"
        for entries, outcome in ((self.errors, "ERROR"), (self.failures, "FAILED"), (self.skipped, "SKIPPED")):
            if any(case is test for case, _ in entries):
                status = outcome
                break
        self.details.append(dict(test_name=test.id().split(".")[-1],
                                 module=type(test).__module__, status=status,
                                 duration_ms=round(duration, 3)))
        super().stopTest(test)


def _run_suite(root):
    suite = unittest.defaultTestLoader.discover(str(root / "tests"), pattern="test_system.py")
    result = TimedResult()
    suite.run(result)
    total = result.testsRun
    passed = sum(item["status"] == "PASSED" for item in result.details)
    return dict(status="SUCCESS" if total and result.wasSuccessful() else "FAILED",
                total_tests=total, passed=passed, failures=len(result.failures),
                errors=len(result.errors), skipped=len(result.skipped),
                pass_rate_pct=f"{100 * passed / total:.1f}%" if total else "0%",
                test_details=result.details,
                raw_output="\n".join(f"{d['test_name']}: {d['status']}" for d in result.details))


def execute_automated_system_tests() -> dict:
    source = Path(__file__).resolve().parents[1]
    with tempfile.TemporaryDirectory(prefix="travel-check-") as directory:
        root = Path(directory)
        # Only copy code. The fixture writes CSVs relative to seed_data.py.
        for pattern in ("database/*.py", "pipeline/*.py", "services/auth.py", "services/runtime.py",
                        "tests/test_system.py", "seed_data.py", "services/test_runner.py"):
            for path in source.glob(pattern):
                dest = root / path.relative_to(source)
                dest.parent.mkdir(exist_ok=True)
                shutil.copyfile(path, dest)
        env = {key: os.environ[key] for key in ("PATH", "SYSTEMROOT", "PYTHONPATH") if key in os.environ}
        env["DATABASE_URL"] = "sqlite:///" + (root / "checks.db").as_posix()
        subprocess.run([sys.executable, "-B", str(root / "services/test_runner.py")],
                       cwd=root, env=env, check=True, timeout=60, capture_output=True)
        return json.loads((root / "result.json").read_text(encoding="utf-8"))


if __name__ == "__main__":
    workspace = Path(__file__).resolve().parents[1]
    if (workspace != Path.cwd() or
            os.environ.get("DATABASE_URL") != "sqlite:///" + (workspace / "checks.db").as_posix() or
            not workspace.name.startswith("travel-check-")):
        raise SystemExit("Run checks through execute_automated_system_tests()")
    sys.path.insert(0, str(workspace))
    (workspace / "result.json").write_text(json.dumps(_run_suite(workspace)), encoding="utf-8")
