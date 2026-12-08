#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从题目集生成 FOFA 答案骨架，保留全部题号与顺序。"""

import argparse
import json
from pathlib import Path


def load_questions(path: Path) -> list[dict]:
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except FileNotFoundError:
        raise SystemExit(f"题目集文件不存在：{path}")
    except json.JSONDecodeError as exc:
        raise SystemExit(f"题目集不是合法 JSON：{exc}")

    if not isinstance(data, list) or not data:
        raise SystemExit("题目集必须是非空 JSON 数组")

    questions = []
    seen = set()
    for index, item in enumerate(data, start=1):
        if not isinstance(item, dict):
            raise SystemExit(f"第 {index} 项不是 JSON 对象")
        question_id = item.get("题号")
        text = item.get("自然语言输入")
        if not isinstance(question_id, str) or not question_id.strip():
            raise SystemExit(f"第 {index} 项缺少有效题号")
        if question_id in seen:
            raise SystemExit(f"题号重复：{question_id}")
        if not isinstance(text, str) or not text.strip():
            raise SystemExit(f"题号 {question_id} 的 自然语言输入 为空")
        seen.add(question_id)
        questions.append({"题号": question_id, "自然语言输入": text})
    return questions


def main() -> None:
    parser = argparse.ArgumentParser(description="从题目集生成 FOFA 答案模板")
    parser.add_argument("questions", help="题目集 JSON 文件路径")
    parser.add_argument("--name", default="", help="选手名称（模板阶段可留空）")
    parser.add_argument("--package", default="", help="参赛包编号（模板阶段可留空）")
    parser.add_argument("-o", "--output", required=True, help="输出答案 JSON 路径")
    args = parser.parse_args()

    questions = load_questions(Path(args.questions))
    answer = {
        "选手名称": args.name,
        "参赛包编号": args.package,
        "答案": [{"题号": item["题号"], "查询语句": ""} for item in questions],
    }

    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(answer, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"已生成答案模板：{output}（共 {len(questions)} 题）")


if __name__ == "__main__":
    main()
