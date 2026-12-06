#!/usr/bin/env python3
"""自动维护「订阅版本一览」表。

读取 ../sub/ 下的多版本订阅文件（Base58 编码的 JSON），统计每个版本的源数量，
再把「源数量」和「上次更新」两列写回 ../docs/index.md 的订阅版本一览表。

作者：DeepSeek、QuanGe
版本：2.0.0

用法：
    python auto_number.py                # 静默更新 ../docs/index.md
    python auto_number.py --ask          # 逐行询问是否更新日期
    python auto_number.py --dry-run      # 只看结果、不写文件
    python auto_number.py --docs-file ../docs/index.md --sub-dir ../sub
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import sys
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Tuple

import base58

# ================= 配置区 =================
BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_SUB_DIR = BASE_DIR / "sub"
DEFAULT_DOCS_FILE = BASE_DIR / "docs" / "index.md"

# 需要统计的订阅版本（文件名 = 订阅 ID，对应表格「ID」列）
SUB_TARGETS: Tuple[str, ...] = ("sub", "sub_r18", "sub_lite", "sub_all", "sub_best")

# 表格以 "|" 分割后的列下标：| 版本 | ID | R18源 | 影视源 | 源数量 | 上次更新 |
COL_ID = 2
COL_COUNT = 5
COL_DATE = 6
# ==========================================


def decode_source_count(path: Path) -> Optional[int]:
    """解码单个 Base58 订阅文件，返回 api_site 的源数量；失败返回 None。"""
    try:
        encoded = path.read_text(encoding="utf-8").strip()
        if not encoded:
            print(f"⚠️ {path} 为空，跳过。")
            return None
        data = json.loads(base58.b58decode(encoded).decode("utf-8"))
    except Exception as exc:  # noqa: BLE001 - 单个文件失败不应中断整体统计
        print(f"⚠️ 读取 {path} 失败: {exc}")
        return None

    api_site = data.get("api_site")
    if not isinstance(api_site, dict):
        print(f"⚠️ {path} 缺少合法的 api_site 字段，跳过。")
        return None
    return len(api_site)


def collect_counts(sub_dir: Path, targets: Iterable[str]) -> Dict[str, int]:
    """遍历目标版本，返回 {订阅ID: 源数量}；读取失败的版本会被略过。"""
    counts: Dict[str, int] = {}
    for name in targets:
        count = decode_source_count(sub_dir / name)
        if count is None:
            continue
        counts[name] = count
        print(f"✅ {name}: {count} 个源")
    return counts


def normalize_id(cell: str) -> str:
    """去掉表格单元格里的空白与反引号，得到纯 ID（如 `sub` -> sub）。"""
    return cell.strip().strip("`").strip()


def update_row(
    line: str,
    counts: Dict[str, int],
    today: str,
    ask: bool,
) -> Tuple[str, Optional[str]]:
    """尝试更新一行表格。

    返回 (新行内容, 命中到的订阅 ID)；若该行不是目标版本行则原样返回、ID 为 None。
    """
    if not line.lstrip().startswith("|"):
        return line, None

    parts = line.split("|")
    if len(parts) <= COL_DATE:
        return line, None

    row_id = normalize_id(parts[COL_ID])
    if row_id not in counts:
        return line, None

    # 1. 源数量永远自动更新
    parts[COL_COUNT] = f" {counts[row_id]} "

    # 2. 日期：默认静默更新为今天；--ask 时才逐行询问
    old_date = parts[COL_DATE].strip()
    if old_date != today:
        if ask:
            answer = input(
                f"❓ {row_id} 的更新日期为 [{old_date}]，是否改为今天 [{today}]？(y/N): "
            )
            if answer.strip().lower() in ("y", "yes"):
                parts[COL_DATE] = f" {today} "
                print(f"   -> 已更新 {row_id} 的日期。")
            else:
                print(f"   -> 保持 {row_id} 原日期不变。")
        else:
            parts[COL_DATE] = f" {today} "

    return "|".join(parts), row_id


def update_docs(
    docs_file: Path,
    counts: Dict[str, int],
    today: str,
    ask: bool,
    dry_run: bool,
) -> List[str]:
    """把 counts 写回 docs_file 的表格，返回被更新的订阅 ID 列表。"""
    if not docs_file.exists():
        print(f"❌ 找不到目标文件：{docs_file}")
        return []

    # newline="" 保持原有换行符不被改写
    with open(docs_file, "r", encoding="utf-8", newline="") as f:
        lines = f.readlines()

    new_lines: List[str] = []
    updated: List[str] = []
    for line in lines:
        new_line, row_id = update_row(line, counts, today, ask)
        if row_id is not None:
            updated.append(row_id)
        new_lines.append(new_line)

    if not updated:
        print(f"⚠️ {docs_file} 中未找到可更新的版本行（期望 ID: {', '.join(counts)}）。")
        return []

    if dry_run:
        print("🧪 预览模式：以下为将要写入的结果（未落盘）\n" + "-" * 40)
        for line in new_lines:
            if line.lstrip().startswith("|"):
                print(line.rstrip("\n"))
        print("-" * 40)
        return updated

    with open(docs_file, "w", encoding="utf-8", newline="") as f:
        f.writelines(new_lines)
    print(f"💾 已更新 {docs_file}：{', '.join(updated)}")
    return updated


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="统计 ../sub 下各订阅版本的源数量，并更新 ../docs/index.md 的版本表。"
    )
    parser.add_argument(
        "--docs-file",
        type=Path,
        default=DEFAULT_DOCS_FILE,
        help=f"要更新的 Markdown 文件（默认 {DEFAULT_DOCS_FILE}）",
    )
    parser.add_argument(
        "--sub-dir",
        type=Path,
        default=DEFAULT_SUB_DIR,
        help=f"订阅文件所在目录（默认 {DEFAULT_SUB_DIR}）",
    )
    parser.add_argument(
        "--ask",
        action="store_true",
        help="逐行询问是否把日期改为今天（默认静默更新为今天）",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="只打印将写入的表格，不修改文件",
    )
    return parser


def main(argv: Optional[List[str]] = None) -> int:
    # Windows 控制台默认 GBK，输出 emoji 会报 UnicodeEncodeError，这里统一转 UTF-8
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except Exception:  # noqa: BLE001 - 非 TextIOWrapper 时忽略
            pass

    args = build_parser().parse_args(argv)

    counts = collect_counts(args.sub_dir, SUB_TARGETS)
    if not counts:
        print("❌ 没有成功读取任何源，退出。")
        return 1

    today = _dt.datetime.now().strftime("%y.%m.%d")
    updated = update_docs(args.docs_file, counts, today, args.ask, args.dry_run)
    if not updated:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
