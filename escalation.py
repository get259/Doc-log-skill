from . import yaml_store


THRESHOLD = 3


def check(project_root: str) -> dict | None:
    count = yaml_store.consec_unsatisfied(project_root)
    if count < THRESHOLD:
        return None

    records = yaml_store.get_all(project_root)
    latest = [r for r in records if yaml_store.feedback_status(r) == "不满意"][-THRESHOLD:]

    return {
        "triggered": True,
        "consecutive": count,
        "last_three": [
            {
                "id": r["id"],
                "request": r["request"],
                "changes": r["changes"],
                "reason": r["feedback"]["reason"],
            }
            for r in latest
        ],
    }
