#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""校验 FOFA 答案包：结构、题号覆盖、固定答案、端口与查询语法。"""

import argparse
import json
import re
import sys
from pathlib import Path

FIXED_ANSWER = "该需求不能直接转换为FOFA搜索语句"

# 只匹配字段位置（行首、&&、||、左括号之后），避免误伤引号内的值
FIELD_PATTERN = re.compile(
    r"(?:^|&&|\|\||\()\s*([A-Za-z_][A-Za-z0-9_.]*)\s*(?:==|!=|=)"
)
PORT_PATTERN = re.compile(
    r'(?:^|&&|\|\||\()\s*port\s*(?:==|=)\s*"([^"]*)"'
)
PORT_TEXT_PATTERNS = (
    re.compile(r"(\d+)\s*号?\s*端口"),
    re.compile(r"端口\s*(?:为|是|：|:)?\s*(\d+)"),
)
PORT_RANGE_PATTERN = re.compile(r"\d+\s*(?:-|~|—|到|至)\s*\d+\s*号?\s*端口")


def load_json(path: Path, label: str):
    try:
        text = path.read_text(encoding="utf-8-sig")
    except FileNotFoundError:
        raise SystemExit(f"{label}文件不存在：{path}")
    try:
        return json.loads(text)
    except json.JSONDecodeError as exc:
        raise SystemExit(f"{label}不是合法 JSON：{exc}")


def validate_structure(answer, template: bool = False) -> list[str]:
    errors = []
    if not isinstance(answer, dict):
        return ["答案包必须是 JSON 对象"]

    for key in ("选手名称", "参赛包编号", "答案"):
        if key not in answer:
            errors.append(f"缺少字段：{key}")
    for key in ("选手名称", "参赛包编号"):
        value = answer.get(key)
        if not isinstance(value, str):
            errors.append(f"{key} 必须是字符串")
        elif not template and not value.strip():
            errors.append(f"{key} 必须是非空字符串")

    extra_keys = set(answer) - {"选手名称", "参赛包编号", "答案"}
    if extra_keys:
        errors.append(f"答案包存在多余字段：{sorted(extra_keys)}")

    answers = answer.get("答案")
    if not isinstance(answers, list) or not answers:
        errors.append("答案 必须是非空数组")
        return errors

    for index, item in enumerate(answers, start=1):
        if not isinstance(item, dict):
            errors.append(f"答案第 {index} 项不是 JSON 对象")
            continue
        extra = set(item) - {"题号", "查询语句"}
        if extra:
            errors.append(f"答案第 {index} 项存在多余字段：{sorted(extra)}")
        question_id = item.get("题号")
        query = item.get("查询语句")
        if not isinstance(question_id, str) or not question_id.strip():
            errors.append(f"答案第 {index} 项缺少有效题号")
        if not isinstance(query, str):
            errors.append(f"答案第 {index} 项 查询语句 必须是字符串")
        elif not template and not query.strip():
            errors.append(f"答案第 {index} 项 查询语句 为空")
    return errors


def validate_coverage(questions, answers) -> list[str]:
    errors = []
    if not isinstance(questions, list) or not questions:
        return ["题目集必须是非空 JSON 数组"]

    expected = []
    for index, item in enumerate(questions, start=1):
        if not isinstance(item, dict):
            errors.append(f"题目第 {index} 项不是 JSON 对象")
            continue
        question_id = item.get("题号")
        if not isinstance(question_id, str) or not question_id.strip():
            errors.append(f"题目第 {index} 项缺少有效题号")
            continue
        expected.append(question_id)

    if len(expected) != len(set(expected)):
        errors.append("题目集中存在重复题号")

    if not isinstance(answers, list):
        return errors

    actual = [item.get("题号") for item in answers if isinstance(item, dict)]
    missing = [qid for qid in expected if qid not in actual]
    extra = [qid for qid in actual if qid not in expected]
    if missing:
        errors.append(f"答案缺少题号：{missing}")
    if extra:
        errors.append(f"答案存在题目集中没有的题号：{extra}")

    duplicated = sorted({qid for qid in actual if actual.count(qid) > 1})
    if duplicated:
        errors.append(f"答案中题号重复：{duplicated}")

    if actual != expected:
        errors.append("答案顺序与题目顺序不一致")

    return errors


def find_illegal_outside_quotes(text: str) -> list[str]:
    """找出引号外的中文字符和中文标点，引号内的中文值视为合法。"""
    found = []
    in_quote = False
    escaped = False
    for char in text:
        if escaped:
            escaped = False
            continue
        if char == "\\":
            escaped = True
            continue
        if char == '"':
            in_quote = not in_quote
            continue
        if not in_quote and ("一" <= char <= "鿿" or char in "，；：。！？、"):
            found.append(char)
    return found


def extract_port_numbers(text: str) -> list[int]:
    numbers = []
    for pattern in PORT_TEXT_PATTERNS:
        numbers.extend(int(value) for value in pattern.findall(text))
    return numbers


def validate_query(question_id: str, query: str) -> list[str]:
    errors = []
    stripped = query.strip()
    if not stripped:
        return errors
    if query != stripped:
        errors.append(f"{question_id}：查询语句首尾不能有空白")
    query = stripped

    if query == FIXED_ANSWER:
        return errors

    if FIXED_ANSWER in query:
        errors.append(f"{question_id}：固定答案必须单独出现，不能附加其他内容")
        return errors

    if query.replace(" ", "") == FIXED_ANSWER.replace(" ", ""):
        errors.append(f"{question_id}：固定答案与标准写法不一致（不能有空格）")
        return errors

    if query.count('"') % 2 != 0:
        errors.append(f"{question_id}：查询语句双引号数量不成对")

    if query.count("(") != query.count(")"):
        errors.append(f"{question_id}：查询语句括号不成对")

    if re.search(r"[“”‘’]", query):
        errors.append(f"{question_id}：查询语句使用了中文引号，必须改为英文双引号")

    illegal_chars = find_illegal_outside_quotes(query)
    if any("一" <= char <= "鿿" for char in illegal_chars):
        errors.append(f"{question_id}：查询语句的字段名/运算符中不能出现中文")
    if any(char in "，；：。！？、" for char in illegal_chars):
        errors.append(f"{question_id}：查询语句包含中文标点")

    if not FIELD_PATTERN.search(query):
        errors.append(f"{question_id}：查询语句中没有识别到任何字段条件")

    for value in PORT_PATTERN.findall(query):
        if not value.isdigit() or not (1 <= int(value) <= 65535):
            errors.append(f"{question_id}：端口值不合法：{value}（必须为 1-65535）")

    if re.search(r"\bTODO\b|待填写|示例查询", query, re.IGNORECASE):
        errors.append(f"{question_id}：查询语句仍包含占位符")

    return errors


def validate_port_semantics(question_id: str, question_text: str, query: str) -> list[str]:
    """交叉校验题目中的端口描述：非法端口或端口区间必须填固定答案。"""
    errors = []
    if query.strip() == FIXED_ANSWER:
        return errors

    if PORT_RANGE_PATTERN.search(question_text):
        errors.append(
            f"{question_id}：题目要求端口区间，FOFA 无法直接表达，应填固定答案"
        )

    for port in extract_port_numbers(question_text):
        if port < 1 or port > 65535:
            errors.append(
                f"{question_id}：题目中的端口 {port} 不合法（必须为 1-65535），应填固定答案"
            )
    return errors


def main() -> None:
    parser = argparse.ArgumentParser(description="校验 FOFA 答案包")
    parser.add_argument("questions", help="题目集 JSON 文件路径")
    parser.add_argument("answers", help="答案 JSON 文件路径")
    parser.add_argument(
        "--template",
        action="store_true",
        help="模板校验：允许选手名称为空、查询语句为空",
    )
    args = parser.parse_args()

    questions = load_json(Path(args.questions), "题目集")
    answer = load_json(Path(args.answers), "答案")

    answers = answer.get("答案") if isinstance(answer, dict) else None
    errors = []
    errors.extend(validate_structure(answer, template=args.template))
    errors.extend(validate_coverage(questions, answers))

    question_map = {}
    if isinstance(questions, list):
        for item in questions:
            if isinstance(item, dict) and isinstance(item.get("题号"), str):
                question_map[item["题号"]] = str(item.get("自然语言输入", ""))

    if isinstance(answers, list):
        for item in answers:
            if not isinstance(item, dict):
                continue
            question_id = item.get("题号")
            query = item.get("查询语句")
            if not isinstance(question_id, str) or not isinstance(query, str):
                continue
            if args.template and not query.strip():
                continue
            errors.extend(validate_query(question_id, query))
            errors.extend(
                validate_port_semantics(question_id, question_map.get(question_id, ""), query)
            )

    if errors:
        print("校验未通过：")
        for message in errors:
            print(f"- {message}")
        sys.exit(1)

    total = len(answers)
    if args.template:
        print(f"模板校验通过：共 {total} 题，题号与输入一一对应")
    else:
        fixed = sum(1 for item in answers if item.get("查询语句", "").strip() == FIXED_ANSWER)
        print(f"校验通过：共 {total} 题（可转换 {total - fixed} 题，固定答案 {fixed} 题）")


if __name__ == "__main__":
    main()
