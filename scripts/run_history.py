#!/usr/bin/env python3
"""run_history.py — Workflow run history tracker."""
import json, os, sys
from datetime import datetime, timezone
from pathlib import Path
CTRL = Path(__file__).resolve().parent.parent

def history_path():
    artifacts_dir = Path(os.environ.get("DEVFRAME_ARTIFACTS_DIR", CTRL / "artifacts"))
    return artifacts_dir / "run_history.jsonl"

def log(workflow, status, details=""):
    entry = {"workflow": workflow, "status": status, "timestamp": datetime.now(timezone.utc).isoformat(), "details": details}
    path = history_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as f: f.write(json.dumps(entry) + "\n")
    return entry

def tail(n=5):
    path = history_path()
    if not path.exists(): return []
    lines = path.read_text(encoding="utf-8").strip().split("\n")[-n:]
    return [json.loads(l) for l in lines if l.strip()]

def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else "tail"
    if cmd == "log":
        log(sys.argv[2] if len(sys.argv) > 2 else "manual", sys.argv[3] if len(sys.argv) > 3 else "PASS")
        print("logged")
    elif cmd == "tail":
        for e in tail(int(sys.argv[2]) if len(sys.argv) > 2 else 5):
            print(f"  [{e['status']}] {e['workflow']} @ {e['timestamp'][:19]}")
    else: print("Usage: log|tail [n]")
if __name__ == "__main__": main()
