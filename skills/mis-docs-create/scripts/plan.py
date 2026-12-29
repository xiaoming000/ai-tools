#!/usr/bin/env python3
import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

import yaml

STAGES = {"pending", "evidence_ready", "drafted", "validated", "blocked"}
ACTIVE_STAGES = {"pending", "evidence_ready", "drafted"}


def now():
    return datetime.now().astimezone().isoformat(timespec="seconds")


def load_yaml(path):
    with path.open("r", encoding="utf-8") as handle:
        return yaml.safe_load(handle) or {}


def dump_yaml(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    with temporary.open("w", encoding="utf-8", newline="\n") as handle:
        yaml.safe_dump(data, handle, allow_unicode=True, sort_keys=False, width=120)
    temporary.replace(path)


def plan_path(root, plan_id):
    return root / "_meta" / "create-plans" / plan_id / "plan.yaml"


def load_plan(root, plan_id):
    path = plan_path(root, plan_id)
    if not path.is_file():
        raise ValueError(f"计划不存在: {path}")
    return load_yaml(path)


def save_plan(root, plan):
    plan["updated_at"] = now()
    dump_yaml(plan_path(root, plan["plan_id"]), plan)


def counts(plan):
    result = {stage: 0 for stage in sorted(STAGES)}
    for item in plan["items"]:
        result[item["stage"]] = result.get(item["stage"], 0) + 1
    return result


def ready_items(plan):
    completed = {item["doc_id"] for item in plan["items"] if item["stage"] == "validated"}
    return [
        item for item in plan["items"]
        if item["stage"] in ACTIVE_STAGES and set(item.get("depends_on", [])).issubset(completed)
    ]


def check_baseline(plan, code_commit):
    if code_commit and code_commit != plan["code_commit"]:
        raise ValueError(
            f"代码基线不一致：计划={plan['code_commit']}，当前={code_commit}。"
            "先复用原基线，或显式执行 rebaseline；不得静默混用代码版本。"
        )


def command_init(args):
    root = Path(args.root).resolve()
    path = plan_path(root, args.plan_id)
    if path.exists():
        raise ValueError(f"计划已存在: {path}")
    raw = load_yaml(Path(args.items).resolve())
    items = raw.get("items") if isinstance(raw, dict) else raw
    if not isinstance(items, list) or not items:
        raise ValueError("任务文件必须包含非空 items 列表")
    normalized = []
    seen = set()
    for index, source in enumerate(items):
        missing = [key for key in ("doc_id", "title", "doc_type", "document") if not source.get(key)]
        if missing:
            raise ValueError(f"第 {index + 1} 项缺少字段: {', '.join(missing)}")
        doc_id = source["doc_id"]
        if doc_id in seen:
            raise ValueError(f"doc_id 重复: {doc_id}")
        seen.add(doc_id)
        normalized.append({
            "doc_id": doc_id,
            "title": source["title"],
            "doc_type": source["doc_type"],
            "menu_id": source.get("menu_id"),
            "menu_path": source.get("menu_path"),
            "document": source["document"],
            "nav_file": source.get("nav_file"),
            "parent_id": source.get("parent_id"),
            "attach_existing": source.get("attach_existing", False),
            "priority": source.get("priority", 100),
            "depends_on": source.get("depends_on", []),
            "stage": "pending",
            "resume_stage": None,
            "evidence_pack": source.get(
                "evidence_pack", f"_meta/create-plans/{args.plan_id}/evidence/{doc_id}.md"
            ),
            "source_fingerprint": None,
            "attempts": 0,
            "last_error": None,
            "updated_at": now(),
        })
    known_ids = {item["doc_id"] for item in normalized}
    for item in normalized:
        unknown = set(item["depends_on"]) - known_ids
        if unknown:
            raise ValueError(f"{item['doc_id']} 依赖未知文档: {', '.join(sorted(unknown))}")
    plan = {
        "version": 1,
        "plan_id": args.plan_id,
        "title": args.title,
        "code_ref": args.code_ref,
        "code_commit": args.code_commit,
        "baseline_history": [],
        "created_at": now(),
        "updated_at": now(),
        "items": normalized,
    }
    save_plan(root, plan)
    print(json.dumps({"plan": str(path), "items": len(normalized), "counts": counts(plan)}, ensure_ascii=False, indent=2))


def command_status(args):
    root = Path(args.root).resolve()
    plan = load_plan(root, args.plan_id)
    blocked = [
        {"doc_id": item["doc_id"], "last_error": item["last_error"]}
        for item in plan["items"] if item["stage"] == "blocked"
    ]
    print(json.dumps({
        "plan_id": plan["plan_id"],
        "title": plan["title"],
        "code_ref": plan["code_ref"],
        "code_commit": plan["code_commit"],
        "counts": counts(plan),
        "ready": [item["doc_id"] for item in ready_items(plan)],
        "blocked": blocked,
    }, ensure_ascii=False, indent=2))


def command_next(args):
    root = Path(args.root).resolve()
    plan = load_plan(root, args.plan_id)
    check_baseline(plan, args.code_commit)
    candidates = ready_items(plan)
    if not candidates:
        print(json.dumps({"item": None, "counts": counts(plan)}, ensure_ascii=False, indent=2))
        return
    item = sorted(candidates, key=lambda value: (value["priority"], plan["items"].index(value)))[0]
    print(json.dumps({"item": item, "counts": counts(plan)}, ensure_ascii=False, indent=2))


def find_item(plan, doc_id):
    for item in plan["items"]:
        if item["doc_id"] == doc_id:
            return item
    raise ValueError(f"计划中没有文档: {doc_id}")


def command_set_stage(args):
    root = Path(args.root).resolve()
    plan = load_plan(root, args.plan_id)
    item = find_item(plan, args.doc_id)
    if args.stage == "blocked" and not args.error:
        raise ValueError("标记 blocked 时必须提供 --error")
    if args.stage == "evidence_ready" and not args.fingerprint:
        raise ValueError("标记 evidence_ready 时必须提供 --fingerprint")
    if args.stage == "evidence_ready" and not (root / item["evidence_pack"]).is_file():
        raise ValueError(f"证据包不存在: {root / item['evidence_pack']}")
    if args.stage in {"drafted", "validated"} and not (root / item["document"]).is_file():
        raise ValueError(f"文档不存在: {root / item['document']}")
    if args.stage == "validated" and not (root / item["evidence_pack"]).is_file():
        raise ValueError(f"证据包不存在: {root / item['evidence_pack']}")
    if args.stage == "blocked":
        item["resume_stage"] = item["stage"] if item["stage"] != "blocked" else item.get("resume_stage")
        item["attempts"] += 1
        item["last_error"] = args.error
    else:
        item["resume_stage"] = None
        item["last_error"] = None
        if args.fingerprint:
            item["source_fingerprint"] = args.fingerprint
    item["stage"] = args.stage
    item["updated_at"] = now()
    save_plan(root, plan)
    print(json.dumps({"doc_id": args.doc_id, "stage": item["stage"], "counts": counts(plan)}, ensure_ascii=False, indent=2))


def command_retry(args):
    root = Path(args.root).resolve()
    plan = load_plan(root, args.plan_id)
    item = find_item(plan, args.doc_id)
    if item["stage"] != "blocked":
        raise ValueError(f"仅 blocked 项可以重试，当前状态: {item['stage']}")
    item["stage"] = item.get("resume_stage") or "pending"
    item["resume_stage"] = None
    item["last_error"] = None
    item["updated_at"] = now()
    save_plan(root, plan)
    print(json.dumps({"doc_id": args.doc_id, "stage": item["stage"]}, ensure_ascii=False, indent=2))


def command_rebaseline(args):
    root = Path(args.root).resolve()
    plan = load_plan(root, args.plan_id)
    if args.code_commit == plan["code_commit"]:
        raise ValueError("新代码基线与当前计划相同")
    plan["baseline_history"].append({
        "code_ref": plan["code_ref"],
        "code_commit": plan["code_commit"],
        "replaced_at": now(),
    })
    reset = []
    for item in plan["items"]:
        if item["stage"] != "validated":
            item["stage"] = "pending"
            item["resume_stage"] = None
            item["last_error"] = None
            item["source_fingerprint"] = None
            item["updated_at"] = now()
            reset.append(item["doc_id"])
    plan["code_ref"] = args.code_ref
    plan["code_commit"] = args.code_commit
    save_plan(root, plan)
    print(json.dumps({
        "code_ref": plan["code_ref"],
        "code_commit": plan["code_commit"],
        "reset_to_pending": reset,
        "validated_unchanged": [item["doc_id"] for item in plan["items"] if item["stage"] == "validated"],
    }, ensure_ascii=False, indent=2))


def main():
    parser = argparse.ArgumentParser(description="管理 MIS 项目文档创建计划和断点续做状态")
    subparsers = parser.add_subparsers(dest="command", required=True)
    commands = {}
    for name in ("init", "status", "next", "set-stage", "retry", "rebaseline"):
        subparser = subparsers.add_parser(name)
        subparser.add_argument("--root", required=True, help="hwmis-doc/项目文档 路径")
        subparser.add_argument("--plan-id", required=True)
        commands[name] = subparser
    commands["init"].add_argument("--title", required=True)
    commands["init"].add_argument("--code-ref", required=True)
    commands["init"].add_argument("--code-commit", required=True)
    commands["init"].add_argument("--items", required=True, help="包含 items 的 YAML 文件")
    commands["next"].add_argument("--code-commit")
    stage_parser = commands["set-stage"]
    stage_parser.add_argument("--doc-id", required=True)
    stage_parser.add_argument("--stage", choices=sorted(STAGES), required=True)
    stage_parser.add_argument("--error")
    stage_parser.add_argument("--fingerprint")
    commands["retry"].add_argument("--doc-id", required=True)
    commands["rebaseline"].add_argument("--code-ref", required=True)
    commands["rebaseline"].add_argument("--code-commit", required=True)
    args = parser.parse_args()
    handlers = {
        "init": command_init,
        "status": command_status,
        "next": command_next,
        "set-stage": command_set_stage,
        "retry": command_retry,
        "rebaseline": command_rebaseline,
    }
    try:
        handlers[args.command](args)
    except (ValueError, OSError, yaml.YAMLError) as error:
        print(f"错误: {error}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
