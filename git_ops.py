import subprocess
import sys


def run(cmd: list[str], cwd: str) -> str:
    result = subprocess.run(cmd, capture_output=True, text=True, cwd=cwd)
    if result.returncode != 0:
        print(result.stderr.strip(), file=sys.stderr)
        raise SystemExit(result.returncode)
    return result.stdout.strip()


def commit(project_root: str, message: str, paths: list[str]) -> str:
    subprocess.run(
        ["git", "add", "--", *paths],
        capture_output=True, text=True, cwd=project_root, check=True
    )
    subprocess.run(
        ["git", "commit", "-m", message],
        capture_output=True, text=True, cwd=project_root, check=True
    )
    return run(["git", "rev-parse", "HEAD"], project_root)


def reset_to(project_root: str, sha: str) -> None:
    run(["git", "reset", "--hard", sha], project_root)
