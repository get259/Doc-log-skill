---
name: doc-log
description: Immutable operation log with git-backed rollback, auto-escalation on repeated failures, and structured memory injection. Works in any project. Triggered when the user asks to record code changes, revert to a previous state, or after three consecutive unsatisfied modification requests.
---

# Doc-Log — Immutable Operation Log

All rules enforced by executable Python code, not just prompt.

## Architecture

```
doc-log/
├── SKILL.md          # This file
├── __init__.py
├── runtime.py        # CLI entry: init, record, rollback, feedback, summary, inject
├── git_ops.py        # commit / SHA / reset
├── yaml_store.py     # Append-only YAML manager
├── escalation.py     # 3-failure trigger
└── tests/
    └── test_store.py
```

## Commands

```bash
python runtime.py init         /path/to/project
python runtime.py record       /path/to/project "用户请求描述"
python runtime.py feedback     /path/to/project <id> 满意|不满意 "原因"
python runtime.py rollback     /path/to/project <id>
python runtime.py inject       /path/to/project   # → 压缩摘要
python runtime.py summary      /path/to/project   # → JSON 完整摘要
```

## Schema (`.sisyphus/log-NNN.yaml`)

```yaml
- id: 4
  timestamp: "2026-05-26T14:30:00+00:00"
  request: "回退 scroll spy，改为纯点击居中"
  changes:
    - file: "src/components/docs/product-category-nav.tsx"
      description: "ProductCategoryNav — 删除 IntersectionObserver，新增 handleClick（scrollIntoView center + history.pushState）"
  commit: "abc123def456..."
  feedback:
    status: "不满意"
    reason: "要求保留滚轮联动"
```

Rules:
- `changes[].description` — 必须精确到**组件/函数级别**，不是泛泛的"改了某文件"
- `feedback.reason` — 必填，记录用户反馈的**具体原因**，不只是满意/不满意
- `id`, `timestamp`, `request`, `changes`, `commit` — 写完后永不修改
- `feedback` — 唯一可更新字段

## Injection format

`runtime.py inject` 输出：

```
[OPERATION MEMORY] .sisyphus/
#5: products scroll spy → 满意
     src/components/docs/product-category-nav.tsx — 动态阈值 + scroll lock
#4: 回退 scroll spy → 不满意 — 要求保留滚轮联动
     src/components/docs/product-category-nav.tsx — 删除 IntersectionObserver，新增 handleClick
...
Consecutive 不满意: 0  |  Total: 5
```

- 最新 5 条逐条展示（含文件+改动描述）
- 更早记录合并为一行统计
- 注入上下文而非 raw YAML
