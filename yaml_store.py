import sys
from datetime import datetime, timezone
from pathlib import Path

import yaml


LOG_DIR = ".sisyphus"
MAX_PER_FILE = 10


def _log_paths(project_root: str) -> list[Path]:
    d = Path(project_root, LOG_DIR)
    if not d.is_dir():
        return []
    return sorted(d.glob("log-*.yaml"))


def _active_log(project_root: str) -> Path:
    paths = _log_paths(project_root)
    if not paths:
        raise FileNotFoundError(f"No log files in {project_root}/{LOG_DIR}. Run init first.")
    last = paths[-1]
    data = yaml.safe_load(last.read_text())["records"]
    if len(data) >= MAX_PER_FILE:
        n = len(paths) + 1
        path = Path(project_root, LOG_DIR, f"log-{n:03d}.yaml")
        path.write_text("version: 1\nrecords: []\n")
        return path
    return last


def _next_id(project_root: str) -> int:
    max_id = 0
    for path in _log_paths(project_root):
        for r in yaml.safe_load(path.read_text())["records"]:
            if r["id"] > max_id:
                max_id = r["id"]
    return max_id + 1


def record(project_root: str, request: str, changes: list[dict],
           commit_sha: str) -> dict:
    path = _active_log(project_root)
    rec = {
        "id": _next_id(project_root),
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "request": request,
        "changes": changes,
        "commit": commit_sha,
        "feedback": {"status": "待确认", "reason": ""},
    }
    data = yaml.safe_load(path.read_text())
    data["records"].append(rec)
    path.write_text(yaml.dump(data, allow_unicode=True, sort_keys=False))
    return rec


def update_feedback(project_root: str, record_id: int,
                    status: str, reason: str) -> bool:
    for path in _log_paths(project_root):
        data = yaml.safe_load(path.read_text())
        for r in data["records"]:
            if r["id"] == record_id:
                r["feedback"] = {"status": status, "reason": reason}
                path.write_text(yaml.dump(data, allow_unicode=True, sort_keys=False))
                return True
    return False


def get_all(project_root: str) -> list[dict]:
    all_records = []
    for path in _log_paths(project_root):
        all_records.extend(yaml.safe_load(path.read_text())["records"])
    return sorted(all_records, key=lambda r: r["id"])


def get_by_id(project_root: str, record_id: int) -> dict | None:
    for r in get_all(project_root):
        if r["id"] == record_id:
            return r
    return None


def feedback_status(r: dict) -> str:
    return r.get("feedback", {}).get("status", "待确认")


def consec_unsatisfied(project_root: str) -> int:
    records = get_all(project_root)
    count = 0
    for r in reversed(records):
        s = feedback_status(r)
        if s == "不满意":
            count += 1
        elif s == "满意":
            break
    return count


def total_count(project_root: str) -> int:
    return len(get_all(project_root))


def summary(project_root: str) -> dict:
    records = get_all(project_root)
    total = len(records)
    satisfied = sum(1 for r in records if feedback_status(r) == "满意")
    unsatisfied = sum(1 for r in records if feedback_status(r) == "不满意")
    latest = records[-5:] if len(records) >= 5 else records
    return {
        "latest": latest,
        "total": total,
        "satisfied": satisfied,
        "unsatisfied": unsatisfied,
        "pending": total - satisfied - unsatisfied,
        "consecutive_unsatisfied": consec_unsatisfied(project_root),
    }
