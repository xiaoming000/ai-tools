#!/usr/bin/env python3
import argparse
import hashlib
import json
import sys
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description="计算证据来源文件的内容指纹，用于断点续做时判断缓存是否可复用")
    parser.add_argument("--repo-root", required=True, help="hwmis 代码仓库根目录")
    parser.add_argument("paths", nargs="*", help="相对代码仓库的源文件路径")
    parser.add_argument("--stdin", action="store_true", help="从标准输入逐行读取源文件路径")
    args = parser.parse_args()
    try:
        root = Path(args.repo_root).resolve()
        paths = list(args.paths)
        if args.stdin:
            paths.extend(line.strip() for line in sys.stdin if line.strip())
        paths = sorted(set(paths))
        if not paths:
            raise ValueError("至少提供一个源文件路径")
        files = []
        digest = hashlib.sha256()
        for value in paths:
            path = (root / value).resolve()
            try:
                path.relative_to(root)
            except ValueError as error:
                raise ValueError(f"源文件超出代码仓库: {value}") from error
            if not path.is_file():
                raise ValueError(f"源文件不存在: {value}")
            content = path.read_bytes()
            file_hash = hashlib.sha256(content).hexdigest()
            files.append({"path": value, "sha256": file_hash})
            digest.update(value.encode("utf-8"))
            digest.update(b"\0")
            digest.update(content)
            digest.update(b"\0")
        print(json.dumps({
            "algorithm": "sha256-path-content-v1",
            "fingerprint": digest.hexdigest(),
            "files": files,
        }, ensure_ascii=False, indent=2))
    except (ValueError, OSError) as error:
        print(f"错误: {error}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
