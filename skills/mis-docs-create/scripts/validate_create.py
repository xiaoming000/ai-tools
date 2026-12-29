#!/usr/bin/env python3
import argparse
import re
import sys
from collections import defaultdict
from pathlib import Path

import yaml

FRONT_MATTER = re.compile(r"\A---\s*\n(.*?)\n---\s*(?:\n|\Z)", re.DOTALL)
DOC_ID = re.compile(r"^[a-z0-9]+(?:[.-][a-z0-9]+)*$")
COMMIT = re.compile(r"^[0-9a-fA-F]{40}$")
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
LINK = re.compile(r"!?\[[^\]]*\]\(([^)]+)\)")
STATUSES = {"draft", "active", "stale", "archived"}
DOC_TYPES = {"menu_overview", "menu_feature", "common_module", "topic", "technical_index", "management"}
MENU_TYPES = {"menu_overview", "menu_feature"}


def front_matter(path):
    match = FRONT_MATTER.match(path.read_text(encoding="utf-8"))
    if not match:
        raise ValueError("缺少 YAML Front Matter")
    data = yaml.safe_load(match.group(1))
    if not isinstance(data, dict):
        raise ValueError("YAML Front Matter 必须是对象")
    return data


def safe_path(root, value):
    path = (root / value).resolve()
    try:
        path.relative_to(root.resolve())
    except ValueError as error:
        raise ValueError(f"路径超出项目文档目录: {value}") from error
    return path


class NavigationValidator:
    def __init__(self, root):
        self.root = root
        self.errors = []
        self.nodes = defaultdict(list)
        self.cache = {}
        self.documents = defaultdict(list)

    def load(self, path):
        if path not in self.cache:
            with path.open("r", encoding="utf-8") as handle:
                self.cache[path] = yaml.safe_load(handle) or {}
        return self.cache[path]

    def validate(self):
        entry = self.root / "_meta" / "navigation.yaml"
        if not entry.is_file():
            self.errors.append(f"根导航不存在: {entry}")
            return
        try:
            data = self.load(entry)
            sections = data.get("sections")
            if not isinstance(sections, list):
                self.errors.append("根导航必须包含 sections 列表")
                return
            for node in sections:
                self.walk_node(node, 0, [], entry, True, [entry])
        except (OSError, yaml.YAMLError) as error:
            self.errors.append(f"读取根导航失败: {error}")

    def walk_node(self, node, depth, prefix, source, is_root, stack):
        if not isinstance(node, dict):
            self.errors.append(f"导航节点必须是对象: {source}")
            return
        node_id = node.get("id")
        title = node.get("title")
        order = node.get("order")
        if not node_id or not title or not isinstance(order, int):
            self.errors.append(f"导航节点缺少 id/title/order 或 order 非数字: {source}: {node}")
            return
        doc_id = node.get("doc_id")
        current_prefix = prefix if is_root else prefix + [str(title)]
        self.nodes[node_id].append({"doc_id": doc_id, "source": source, "menu_path": " / ".join(current_prefix)})
        if doc_id:
            self.documents[doc_id].append(node_id)
        if is_root:
            if "children" in node:
                self.errors.append(f"根入口不得内嵌完整菜单: {node_id}")
            if not node.get("ref"):
                self.errors.append(f"根分区必须配置 ref: {node_id}")
        elif depth > 3:
            self.errors.append(f"导航片段超过三级: {source}: {node_id}")
        children = node.get("children")
        reference = node.get("ref")
        if children is not None and reference is not None:
            self.errors.append(f"节点不能同时配置 children 和 ref: {node_id}")
            return
        if children is not None:
            if not isinstance(children, list):
                self.errors.append(f"children 必须是列表: {node_id}")
                return
            for child in children:
                self.walk_node(child, depth + 1, current_prefix, source, False, stack)
            return
        if reference is not None:
            try:
                target = safe_path(self.root, reference)
            except ValueError as error:
                self.errors.append(str(error))
                return
            if target in stack:
                self.errors.append(f"导航 ref 循环引用: {' -> '.join(path.name for path in stack + [target])}")
                return
            if not target.is_file():
                self.errors.append(f"导航 ref 目标不存在: {node_id} -> {reference}")
                return
            try:
                fragment = self.load(target)
                fragment_children = fragment.get("children")
                if not isinstance(fragment_children, list):
                    self.errors.append(f"导航片段必须包含 children 列表: {target}")
                    return
                for child in fragment_children:
                    self.walk_node(child, 1, current_prefix, target, False, stack + [target])
            except (OSError, yaml.YAMLError) as error:
                self.errors.append(f"读取导航片段失败: {target}: {error}")


def validate_document(root, repo_root, document):
    errors = []
    warnings = []
    try:
        meta = front_matter(document)
    except (ValueError, OSError, yaml.YAMLError) as error:
        return [f"{document}: {error}"], warnings, {}
    required = ("doc_id", "doc_type", "title", "status", "owners", "updated_by", "updated_at", "verified_at")
    for key in required:
        if key not in meta or meta[key] in (None, ""):
            errors.append(f"元数据缺少 {key}")
    doc_id = meta.get("doc_id", "")
    if doc_id and not DOC_ID.match(doc_id):
        errors.append(f"doc_id 只能包含小写 ASCII 字母、数字、点和连字符: {doc_id}")
    if meta.get("doc_type") not in DOC_TYPES:
        errors.append(f"doc_type 无效: {meta.get('doc_type')}")
    if meta.get("status") not in STATUSES:
        errors.append(f"status 无效: {meta.get('status')}")
    for key in ("updated_at", "verified_at"):
        value = str(meta.get(key, ""))
        if value and not DATE.match(value):
            errors.append(f"{key} 必须使用 YYYY-MM-DD")
    if meta.get("doc_type") != "management":
        if not meta.get("code_ref"):
            errors.append("非管理文档缺少 code_ref")
        if not COMMIT.match(str(meta.get("code_commit", ""))):
            errors.append("非管理文档 code_commit 必须是完整 40 位 SHA")
    if meta.get("doc_type") in MENU_TYPES:
        if not meta.get("menu_id"):
            errors.append("菜单文档缺少 menu_id")
        if not meta.get("menu_path"):
            errors.append("菜单文档缺少 menu_path")
    owners = meta.get("owners")
    if owners is not None and not isinstance(owners, dict):
        errors.append("owners 必须包含 product/developer 映射")
    if not meta.get("change_refs"):
        warnings.append("change_refs 为空；创建草案可以暂空，正式发布前应能追溯来源")

    seen_ids = defaultdict(list)
    for path in root.rglob("*.md"):
        if any(part in {"_meta", ".git", "dist", "_site"} for part in path.parts):
            continue
        try:
            other = front_matter(path)
        except (ValueError, OSError, yaml.YAMLError):
            continue
        if other.get("doc_id"):
            seen_ids[other["doc_id"]].append(path)
    if doc_id and len(seen_ids[doc_id]) > 1:
        errors.append(f"doc_id 重复: {', '.join(str(path) for path in seen_ids[doc_id])}")

    navigation = NavigationValidator(root)
    navigation.validate()
    errors.extend(navigation.errors)
    for node_id, occurrences in navigation.nodes.items():
        if len(occurrences) > 1:
            errors.append(f"导航节点 id 重复: {node_id}")
    if doc_id and not navigation.documents.get(doc_id):
        errors.append(f"文档未登记到任何导航节点: {doc_id}")
    menu_id = meta.get("menu_id")
    if menu_id:
        matching = [item for item in navigation.nodes.get(menu_id, []) if item["doc_id"] == doc_id]
        if not matching:
            errors.append(f"menu_id 与 doc_id 未在同一导航节点: {menu_id} / {doc_id}")
        elif meta.get("menu_path") and matching[0]["menu_path"] != meta["menu_path"]:
            errors.append(f"menu_path 与导航树不一致: {meta['menu_path']} != {matching[0]['menu_path']}")

    sources_path = root / "_meta" / "doc-sources.yaml"
    try:
        with sources_path.open("r", encoding="utf-8") as handle:
            sources = yaml.safe_load(handle) or {}
        mapping = sources.get("documents", {}).get(doc_id)
        if not mapping:
            errors.append(f"doc-sources.yaml 未登记: {doc_id}")
        else:
            expected = document.resolve().relative_to(root.resolve()).as_posix()
            if mapping.get("document") != expected:
                errors.append(f"来源映射路径不一致: {mapping.get('document')} != {expected}")
            for code_path in mapping.get("code_paths", []):
                if not (repo_root / code_path).exists():
                    errors.append(f"代码来源不存在: {code_path}")
            for requirement in mapping.get("requirement_paths", []):
                if not (root.parent / requirement).exists():
                    errors.append(f"需求来源不存在: {requirement}")
            if not mapping.get("code_paths") and not mapping.get("symbols"):
                warnings.append("未登记代码路径或符号；若内容涉及系统行为，应补充来源")
    except FileNotFoundError:
        errors.append(f"代码来源映射不存在: {sources_path}")
    except (OSError, yaml.YAMLError) as error:
        errors.append(f"读取代码来源映射失败: {error}")

    text = document.read_text(encoding="utf-8")
    for raw_target in LINK.findall(text):
        target = raw_target.strip().strip("<>").split("#", 1)[0]
        if not target or re.match(r"^[a-z]+:", target, re.IGNORECASE):
            continue
        linked = (document.parent / target).resolve()
        try:
            linked.relative_to(root.resolve())
        except ValueError:
            warnings.append(f"链接指向项目文档目录之外，请人工确认: {raw_target}")
            continue
        if linked.is_dir():
            linked = linked / "README.md"
        if not linked.exists():
            errors.append(f"内链或资源不存在: {raw_target}")
    return errors, warnings, meta


def main():
    parser = argparse.ArgumentParser(description="校验 MIS 新建项目文档及其导航、来源映射和链接")
    parser.add_argument("--root", required=True, help="hwmis-doc/项目文档 路径")
    parser.add_argument("--repo-root", required=True, help="hwmis 代码仓库根目录")
    parser.add_argument("--doc", required=True, help="相对项目文档根目录的 Markdown 路径")
    args = parser.parse_args()
    try:
        root = Path(args.root).resolve()
        document = (root / args.doc).resolve()
        document.relative_to(root)
        if not document.is_file():
            raise ValueError(f"文档不存在: {document}")
        errors, warnings, _ = validate_document(root, Path(args.repo_root).resolve(), document)
        for warning in warnings:
            print(f"警告: {warning}")
        for error in errors:
            print(f"错误: {error}")
        if errors:
            sys.exit(1)
        print(f"校验通过: {args.doc}")
    except (ValueError, OSError) as error:
        print(f"错误: {error}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
