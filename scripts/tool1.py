#!/usr/bin/env python3
"""TVBox 订阅 -> LunaTV 订阅 转换工具。

把 TVBox 订阅列表（[{"api": "...", "name": "..."}, ...]）转换成
LunaTV 订阅格式（{"cache_time": 7200, "api_site": {...}}），并写入输出文件。

作者：DeepSeek、QuanGe
版本：2.0.0

用法：
    python tool1.py                    # 交互模式：粘贴 JSON，输入空行结束
    python tool1.py input.json         # 从文件读取
    python tool1.py input.json -o out.json
    type input.json | python tool1.py  # 从管道读取
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse

DEFAULT_OUTPUT = "tool1.json"
CACHE_TIME = 7200


def convert(raw_data: List[Any]) -> Dict[str, Any]:
    """把 TVBox 订阅列表转换成 LunaTV 订阅结构。"""
    target_data: Dict[str, Any] = {"cache_time": CACHE_TIME, "api_site": {}}

    for item in raw_data:
        if not isinstance(item, dict) or "api" not in item or "name" not in item:
            print(f"⚠️ 警告：跳过了格式不正确的数据项 -> {item}")
            continue

        api_url = item["api"]
        name = item["name"]

        # 提取域名作为 key (例如: cj.rycjapi.com)
        key = urlparse(api_url).netloc
        if not key:
            print(f"⚠️ 警告：无法从 api 中解析出域名，已跳过 -> {item}")
            continue

        target_data["api_site"][key] = {"api": api_url, "name": name}

    return target_data


def read_interactive() -> str:
    """交互式读取：逐行读取用户粘贴的 JSON，遇到空行即结束（不再等 EOF）。"""
    print("请粘贴你的原始 JSON 列表，粘贴完成后另起一行直接回车（空行）结束：")
    lines: List[str] = []
    while True:
        try:
            line = input()
        except EOFError:  # 按 Ctrl+Z / Ctrl+D 也可以结束
            break
        if not line.strip():
            if lines:
                break
            continue
        lines.append(line)
    return "\n".join(lines).strip()


def decode_input(data: bytes) -> str:
    """把读到的字节解码成文本（UTF-8 优先，兼容 Windows 常见的 GBK）。"""
    for encoding in ("utf-8-sig", "gbk"):
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            continue
    return data.decode("utf-8", errors="replace")


def read_input(input_file: Optional[str]) -> str:
    """按优先级读取输入：文件参数 -> 管道 -> 交互输入。"""
    if input_file:
        return decode_input(Path(input_file).read_bytes())
    if sys.stdin is None:
        return ""
    if not sys.stdin.isatty():
        buffer = getattr(sys.stdin, "buffer", None)
        return decode_input(buffer.read()) if buffer is not None else sys.stdin.read()
    return read_interactive()


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="TVBox 订阅 -> LunaTV 订阅 转换工具（输出 tool1.json）。"
    )
    parser.add_argument(
        "input_file",
        nargs="?",
        help="TVBox 订阅 JSON 文件；省略时从标准输入或交互输入读取",
    )
    parser.add_argument(
        "-o",
        "--output",
        default=DEFAULT_OUTPUT,
        help=f"输出文件路径（默认 {DEFAULT_OUTPUT}）",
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

    try:
        raw_string = read_input(args.input_file).strip()
    except OSError as exc:
        print(f"❌ 无法读取输入文件：{exc}")
        return 1

    if not raw_string:
        print("❌ 错误：没有读取到任何输入内容。")
        return 1

    try:
        raw_data = json.loads(raw_string)
    except json.JSONDecodeError as exc:
        print("❌ JSON 解析失败，请检查你输入的内容是否是合法的 JSON 格式。")
        print(f"错误详情: {exc}")
        return 1

    if not isinstance(raw_data, list):
        print("❌ 错误：输入的 JSON 必须是一个列表（Array）格式。")
        return 1

    target_data = convert(raw_data)

    print("\n✅ 转换成功！结果如下：\n")
    formatted_json = json.dumps(target_data, ensure_ascii=False, indent=2)
    print(formatted_json)

    try:
        Path(args.output).write_text(formatted_json, encoding="utf-8")
    except OSError as exc:
        print(f"❌ 写入输出文件失败：{exc}")
        return 1

    print(f"\n💾 数据已成功保存到: {args.output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
