import os
import shutil
import sys
import tempfile
from pathlib import Path

import pytest

SKILL_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILL_DIR))

from yaml_store import (
    consec_unsatisfied,
    feedback_status,
    get_all,
    get_by_id,
    record,
    summary,
    total_count,
    update_feedback,
)


@pytest.fixture
def tmp_project():
    d = tempfile.mkdtemp()
    old = os.getcwd()
    os.chdir(d)
    os.makedirs(".sisyphus")
    Path(".sisyphus", "log-001.yaml").write_text("version: 1\nrecords: []\n")
    yield d
    os.chdir(old)
    shutil.rmtree(d)


def test_record_and_feedback(tmp_project):
    r = record(tmp_project, "展开二级标题",
               [{"file": "src/lib/page-tree.ts", "description": "getSectionItems fallback"}],
               "abc123")
    assert r["id"] == 1
    assert feedback_status(r) == "待确认"

    update_feedback(tmp_project, 1, "满意", "")
    rec = get_by_id(tmp_project, 1)
    assert feedback_status(rec) == "满意"

    update_feedback(tmp_project, 1, "不满意", "要求保留滚轮联动")
    rec = get_by_id(tmp_project, 1)
    assert rec["feedback"]["status"] == "不满意"
    assert rec["feedback"]["reason"] == "要求保留滚轮联动"


def test_records_are_append_only(tmp_project):
    r1 = record(tmp_project, "first", [{"file": "a.tsx", "description": "alpha"}], "s1")
    record(tmp_project, "second", [{"file": "b.tsx", "description": "beta"}], "s2")
    rec = get_by_id(tmp_project, r1["id"])
    assert rec["request"] == "first"
    assert rec["changes"][0]["description"] == "alpha"


def test_consec_unsatisfied_counting(tmp_project):
    r1 = record(tmp_project, "r1", [], "s1")
    r2 = record(tmp_project, "r2", [], "s2")
    r3 = record(tmp_project, "r3", [], "s3")

    assert consec_unsatisfied(tmp_project) == 0
    update_feedback(tmp_project, r1["id"], "不满意", "a")
    assert consec_unsatisfied(tmp_project) == 1
    update_feedback(tmp_project, r2["id"], "不满意", "b")
    assert consec_unsatisfied(tmp_project) == 2
    update_feedback(tmp_project, r3["id"], "不满意", "c")
    assert consec_unsatisfied(tmp_project) == 3

    update_feedback(tmp_project, r2["id"], "满意", "")
    assert consec_unsatisfied(tmp_project) == 1


def test_total_count(tmp_project):
    assert total_count(tmp_project) == 0
    for i in range(3):
        record(tmp_project, f"r{i}", [], f"s{i}")
    assert total_count(tmp_project) == 3


def test_summary(tmp_project):
    r1 = record(tmp_project, "req1", [{"file": "a.tsx", "description": "x"}], "s1")
    r2 = record(tmp_project, "req2", [{"file": "b.tsx", "description": "y"}], "s2")
    update_feedback(tmp_project, r1["id"], "满意", "")
    update_feedback(tmp_project, r2["id"], "不满意", "原因")

    data = summary(tmp_project)
    assert data["total"] == 2
    assert data["satisfied"] == 1
    assert data["unsatisfied"] == 1
    assert data["consecutive_unsatisfied"] == 1
    assert len(data["latest"]) == 2
