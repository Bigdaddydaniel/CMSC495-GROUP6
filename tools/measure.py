"""Run from repository root: python tools/measure.py"""
from pathlib import Path
import ast
import inspect
import json
import os
import runpy
import statistics
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from importlib.metadata import version
from trace import Trace

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
os.chdir(root)


def run_suite():
    count = 0
    for path in sorted(Path("tests").glob("test_*.py")):
        for name, test in runpy.run_path(str(path)).items():
            if name.startswith("test_") and inspect.isfunction(test):
                test()
                count += 1
    return count


# Trace endpoint handlers, including sync handlers on TestClient worker threads.
import threading
tracer = Trace(count=True, trace=False)
threading.settrace(tracer.globaltrace)
try:
    passed = tracer.runfunc(run_suite)
finally:
    threading.settrace(None)
counts = tracer.results().counts
lines = {}
for path in sorted(Path("app").glob("*.py")):
    tree = ast.parse(path.read_text())
    # Count distinct statement start lines, excluding docstrings.
    statements = {node.lineno for node in ast.walk(tree) if isinstance(node, ast.stmt)
                  and not (isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant)
                           and isinstance(node.value.value, str))}
    hit = sorted(line for line in statements if counts.get((str(path.resolve()), line), 0))
    lines[str(path)] = {"hit": len(hit), "total": len(statements), "missed": sorted(statements-set(hit))}

from fastapi.testclient import TestClient
from app.main import app
messages = [("How do I reset my password?", "answered"), ("I need a refund", "escalated"),
            ("Can you diagnose why my laptop fan rattles?", "escalated")]
def measure(workers):
    def send(index):
        message, expected = messages[index % len(messages)]
        start = time.perf_counter()
        response = client.post("/chat", json={"customer_id": "fixture", "message": message})
        elapsed = (time.perf_counter()-start)*1000
        ok = response.status_code == 200 and response.json()["status"] == expected
        return elapsed, ok
    with TestClient(app) as client:
        for i in range(12):
            send(i)
        start = time.perf_counter()
        with ThreadPoolExecutor(max_workers=workers) as pool:
            results = list(pool.map(send, range(300)))
        elapsed = time.perf_counter()-start
    times = sorted(t for t, ok in results)
    return {"clients": workers, "requests": len(times), "correct": sum(ok for t, ok in results),
            "median_ms": round(statistics.median(times),2), "p95_ms": round(times[284],2),
            "requests_per_second": round(len(times)/elapsed,1)}
print(json.dumps({"tests_passed": passed, "coverage": lines,
                  "benchmarks": [measure(1), measure(8)], "versions": {p:version(p) for p in
                  ["fastapi","starlette","scikit-learn","httpx","uvicorn"]}, "python":sys.version.split()[0]},indent=2))
