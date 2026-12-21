"""Local-only Graphify smoke test; run with the isolated graphifyy 0.9.132 venv Python."""
import importlib.metadata
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

VERSION = "0.9.132"


def main():
    try:
        version = importlib.metadata.version("graphifyy")
    except importlib.metadata.PackageNotFoundError:
        raise SystemExit("Run using the isolated graphifyy virtualenv Python.") from None
    if version != VERSION:
        raise SystemExit(f"Expected graphifyy {VERSION}, got {version}")
    cli = Path(sys.executable).parent / "graphify"
    with tempfile.TemporaryDirectory(prefix="graphify-smoke-") as tmp:
        root = Path(tmp)
        (root / "fixture.py").write_text(
            "def normalize(name):\n    return name.strip()\n\n"
            "def preview(name):\n    return normalize(name)\n",
            encoding="utf-8",
        )
        env = {"PATH": os.environ["PATH"], "HOME": tmp, "GRAPHIFY_BACKEND": "none"}
        def run(*args):
            return subprocess.run(
                [str(cli), *args], cwd=root, env=env, check=True,
                capture_output=True, text=True, timeout=60,
            ).stdout
        run("extract", ".", "--code-only", "--max-workers", "1")
        graph = json.loads((root / "graphify-out" / "graph.json").read_text())
        nodes, edges = len(graph["nodes"]), len(graph.get("links", graph.get("edges", [])))
        callers = run("callers", "normalize")
        if nodes < 3 or edges < 1 or "preview()" not in callers or "fixture.py:5" not in callers:
            raise RuntimeError(f"Graph or expected caller missing: {nodes=} {edges=} {callers=}")
        print(json.dumps({"version": version, "nodes": nodes, "edges": edges,
                          "expected_caller_found": True, "backend": "none"}))


if __name__ == "__main__":
    main()
