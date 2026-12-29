#!/usr/bin/env python3
import argparse
import re
import sys
from pathlib import Path

import yaml

FRONT_MATTER = re.compile(r"\A---\s*\n(.*?)\n---\s*(?:\n|\Z)", re.DOTALL)


def load_yaml(path, default):
    if not path.exists():
        return default
    with path.open("r", encoding="utf-8") as handle:
        return yaml.safe_load(handle) or default


def metadata(path):
    match = FRONT_MATTER.match(path.read_text(encoding="utf-8"))
    if not match:
        raise ValueError(f"文档缺少 YAML Front Matter: {path}")
    data = yaml.safe_load(match.group(1))
    if not isinstance(data, dict):
        raise ValueError(f"Front Matter 格式无效: {path}")
    return data


def safe_path(root, value):
    path = (root / value).resolve()
    try:
        path.relative_to(root.resolve())
    except ValueError as error:
        raise ValueError(f"路径超出项目文档目录: {value}") from error
    return path


def relative(path, root):
    return path.resolve().relative_to(root.resolve()).as_posix()


def iter_nodes(nodes):
    for node in nodes:
        yield node
        yield from iter_nodes(node.get("children", []))


def dump_to_temp(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    with temporary.open("w", encoding="utf-8", newline="\n") as handle:
        yaml.safe_dump(data, handle, allow_unicode=True, sort_keys=False, width=120)
    return temporary


def main():
    parser = argparse.ArgumentParser(description="登记新文档的局部导航节点和代码来源映射")
    parser.add_argument("--root", required=True, help="hwmis-doc/项目文档 路径")
    parser.add_argument("--doc", required=True, help="相对项目文档根目录的 Markdown 路径")
    parser.add_argument("--nav-file", required=True, help="相对项目文档根目录的导航片段路径，不能是根入口")
    parser.add_argument("--node-id", help="导航节点 ID，默认读取文档 menu_id")
    parser.add_argument("--parent-id", help="父节点 ID；省略时追加到片段 children 根部")
    parser.add_argument("--attach-existing", action="store_true", help="将概览文档挂载到已有的同名分组节点，不新增节点")
    parser.add_argument("--order", type=int, help="同级顺序，默认取当前最大值 + 10")
    parser.add_argument("--code-path", action="append", default=[])
    parser.add_argument("--symbol", action="append", default=[])
    parser.add_argument("--requirement-path", action="append", default=[])
    parser.add_argument("--related-doc", action="append", default=[])
    args = parser.parse_args()
    try:
        root = Path(args.root).resolve()
        document = safe_path(root, args.doc)
        nav_path = safe_path(root, args.nav_file)
        if nav_path == root / "_meta" / "navigation.yaml":
            raise ValueError("根导航只能登记一级分区，本脚本只写入局部导航片段")
        meta = metadata(document)
        doc_id = meta.get("doc_id")
        title = meta.get("title")
        node_id = args.node_id or meta.get("menu_id")
        if not doc_id or not title or not node_id:
            raise ValueError("doc_id、title 和导航节点 ID 均不能为空")
        nav = load_yaml(nav_path, {"children": []})
        if "children" not in nav or not isinstance(nav["children"], list):
            raise ValueError(f"导航片段必须包含 children 列表: {nav_path}")
        children = nav["children"]
        existing_node = None
        for node in iter_nodes(children):
            if node.get("doc_id") == doc_id:
                raise ValueError(f"文档已登记到当前导航片段: {doc_id}")
            if node.get("id") == node_id:
                if not args.attach_existing:
                    raise ValueError(f"导航节点已存在: {node_id}")
                existing_node = node
        if args.attach_existing:
            if existing_node is None:
                raise ValueError(f"找不到可挂载的已有导航节点: {node_id}")
            if existing_node.get("doc_id"):
                raise ValueError(f"导航节点已挂载其他文档: {node_id} -> {existing_node['doc_id']}")
            existing_node["doc_id"] = doc_id
        else:
            if args.parent_id:
                parents = [node for node in iter_nodes(children) if node.get("id") == args.parent_id]
                if not parents:
                    raise ValueError(f"当前导航片段找不到父节点: {args.parent_id}")
                parent = parents[0]
                if parent.get("ref"):
                    raise ValueError(f"父节点已使用 ref，不能同时追加 children: {args.parent_id}")
                children = parent.setdefault("children", [])
            order = args.order
            if order is None:
                orders = [node.get("order", 0) for node in children if isinstance(node.get("order", 0), int)]
                order = max(orders, default=0) + 10
            children.append({"id": node_id, "title": title, "order": order, "doc_id": doc_id})

        sources_path = root / "_meta" / "doc-sources.yaml"
        sources = load_yaml(sources_path, {"documents": {}})
        if "documents" not in sources or not isinstance(sources["documents"], dict):
            raise ValueError("doc-sources.yaml 必须包含 documents 映射")
        if doc_id in sources["documents"]:
            raise ValueError(f"代码来源映射已存在: {doc_id}")
        sources["documents"][doc_id] = {
            "document": relative(document, root),
            "code_paths": sorted(set(args.code_path)),
            "symbols": sorted(set(args.symbol)),
            "requirement_paths": sorted(set(args.requirement_path)),
            "related_docs": sorted(set(args.related_doc)),
        }
        nav_temp = dump_to_temp(nav_path, nav)
        sources_temp = dump_to_temp(sources_path, sources)
        nav_temp.replace(nav_path)
        sources_temp.replace(sources_path)
        print(f"已登记导航: {relative(nav_path, root)} -> {node_id}")
        print(f"已登记来源: {relative(sources_path, root)} -> {doc_id}")
    except (ValueError, OSError, yaml.YAMLError) as error:
        print(f"错误: {error}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
