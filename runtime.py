import json
import os
import sys

from . import escalation, git_ops, yaml_store


def cmd_record(project_root: str, args: list[str]) -> None:
    request = " ".join(args[1:])
    if not request:
        sys.exit("Usage: record <request>")

    changed = _changed_doc_files(project_root)
    sha = git_ops.commit(project_root, f"doc-log: {request}", changed) if changed else \
          git_ops.run(["git", "rev-parse", "HEAD"], project_root)

    rec = yaml_store.record(project_root, request,
                            [{"file": f, "description": ""} for f in changed],
                            sha)
    total = yaml_store.total_count(project_root)
    print(f"#{rec['id']}: {request} ({sha[:8]})")

    if total % 10 == 0:
        print(f"当前 {total} 条，已创建新文件 log-{total // 10 + 1:03d}.yaml")


def cmd_rollback(project_root: str, args: list[str]) -> None:
    rid = int(args[1])
    rec = yaml_store.get_by_id(project_root, rid)
    if not rec:
        sys.exit(f"#{rid} not found")
    git_ops.reset_to(project_root, rec["commit"])


def cmd_feedback(project_root: str, args: list[str]) -> None:
    rid = int(args[1])
    status = args[2]
    reason = " ".join(args[3:]) if len(args) > 3 else ""
    yaml_store.update_feedback(project_root, rid, status, reason)
    print(f"#{rid} → {status}" + (f" ({reason})" if reason else ""))

    result = escalation.check(project_root)
    if result:
        print(_escalation_text(result))


def cmd_summary(project_root: str, _args: list[str]) -> None:
    print(json.dumps(yaml_store.summary(project_root), ensure_ascii=False, indent=2))


def cmd_inject(project_root: str, _args: list[str]) -> None:
    data = yaml_store.summary(project_root)
    lines = ["[OPERATION MEMORY] .sisyphus/"]
    for r in data["latest"]:
        fb = r["feedback"]
        status = fb["status"]
        reason = f" — {fb['reason']}" if fb["reason"] else ""
        lines.append(f"#{r['id']}: {r['request']} → {status}{reason}")
        for c in r["changes"]:
            if c.get("description"):
                lines.append(f"     {c['file']} — {c['description']}")
            else:
                lines.append(f"     {c['file']}")
    if data["total"] > 5:
        lines.append(f"Earlier: {data['satisfied']} 满意, {data['unsatisfied']} 不满意")
    lines.append(f"Consecutive 不满意: {data['consecutive_unsatisfied']}  |  Total: {data['total']}")
    print("\n".join(lines))


def cmd_init(project_root: str, _args: list[str]) -> None:
    log_dir = os.path.join(project_root, yaml_store.LOG_DIR)
    os.makedirs(log_dir, exist_ok=True)
    init = os.path.join(log_dir, "log-001.yaml")
    if not os.path.exists(init):
        with open(init, "w") as f:
            f.write("version: 1\nrecords: []\n")
    print(f"Initialized {log_dir}")


def _changed_doc_files(project_root: str) -> list[str]:
    out = git_ops.run(["git", "diff", "--name-only", "--cached"], project_root)
    if not out:
        out = git_ops.run(["git", "diff", "--name-only"], project_root)
    return [f for f in out.split("\n") if f]


def _escalation_text(result: dict) -> str:
    items = []
    for r in result["last_three"]:
        files = ", ".join(c["file"] for c in r["changes"])
        items.append(f"#{r['id']}: {r['request']} ({files})\n  → {r['reason']}")
    return f"""三次不满意 (总计 {result['consecutive']} 次):
{chr(10).join(items)}

推测用户意图 → 提议写 E2E 测试锁定行为。"""


def main() -> None:
    cmd = sys.argv[1]
    root = sys.argv[2] if len(sys.argv) > 2 else "."
    args = sys.argv[3:] if len(sys.argv) > 3 else []

    dispatch = {
        "init": cmd_init,
        "record": cmd_record,
        "rollback": cmd_rollback,
        "feedback": cmd_feedback,
        "summary": cmd_summary,
        "inject": cmd_inject,
    }
    fn = dispatch.get(cmd)
    if fn:
        fn(root, args)
    else:
        sys.exit(f"Unknown: {cmd}")


if __name__ == "__main__":
    main()
