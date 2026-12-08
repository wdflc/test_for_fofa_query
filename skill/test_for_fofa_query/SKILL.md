---
name: test_for_fofa_query
description: FOFA 查询题目批量作答与答案校验。把自然语言资产搜索题目转换为合法、完整、可执行的 FOFA 查询语句，并按比赛要求输出标准 JSON 答案包；无法转换的题目统一填固定答案。用于用户提供题目集 JSON、要求生成/批量转换/校验 FOFA 答案、处理 FOFA 答题陷阱题时。触发词：FOFA 答题、FOFA 查询语句、FOFA 题目、fofa query、答案包、参赛包。
---

# FOFA 查询题目作答（test_for_fofa_query）

把一批自然语言资产搜索题目转换为标准答案 JSON。三条铁律：

1. 每道题必须原样保留题号，且只出现一次。
2. 能转换时，`查询语句` 填一条合法、完整、可直接执行的 FOFA Query。
3. 不能转换时，`查询语句` 必须填固定答案 `该需求不能直接转换为FOFA搜索语句`，一字不差。

本 skill 不调用 FOFA API，答案以语法合法性、字段正确性和题目语义一致性为准。

## 输入契约

题目集为 JSON 数组，结构见 `assets/input.schema.json`：

```json
[
  {"题号": "M001-S011", "自然语言输入": "我想搜索暴露在公网的 GitLab 资产。"},
  {"题号": "M047-S003", "自然语言输入": "搜索开放 70001 端口的资产。"}
]
```

另需两项元信息：`选手名称`、`参赛包编号`。用户未提供时必须询问，不得编造。

## 输出契约

答案包结构见 `assets/output.schema.json`，一个答案包内包含**多个题号**：

```json
{
  "选手名称": "引擎研发中心-李展旭",
  "参赛包编号": "pkg-08e82c8d",
  "答案": [
    {"题号": "M001-S009", "查询语句": "ip=\"20.247.40.92\""},
    {"题号": "M002-S004", "查询语句": "ip=\"124.255.254.0/24\""},
    {"题号": "M003-S002", "查询语句": "该需求不能直接转换为FOFA搜索语句"}
  ]
}
```

模板阶段（尚未作答）的格式见 `assets/answer-template.json`：

```json
{
  "选手名称": "",
  "参赛包编号": "pkg-08e82c8d",
  "答案": [
    {"题号": "M001-S009", "查询语句": ""},
    {"题号": "M002-S004", "查询语句": ""}
  ]
}
```

硬性要求：

- `答案` 是数组：N 道题必须有 N 个元素，每题一个 `{题号, 查询语句}`。
- `答案` 与输入题目一一对应、顺序一致，题号不得增删改或重复。
- 每题只输出一条最终答案，不写备选、不写解释。
- 输出 UTF-8 JSON，使用英文双引号；查询语句内部的双引号必须转义为 `\"`。
- 模板阶段允许 `选手名称` 为空、`查询语句` 为空；提交前必须全部填写。
- 最终答案中，除固定答案外，`查询语句` 不允许为空、不允许中文说明、不允许 Markdown 代码块标记。

## 工作流

1. 确认输入与元信息：读取题目集，确认选手名称、参赛包编号；题号重复、为空或 JSON 非法时先向用户确认，不要自行改题号。
2. 生成答案模板（保留全部题号与顺序，`查询语句` 留空）：

   ```bash
   python scripts/build_answer_sheet.py questions.json --package "参赛包编号" -o answer.json
   ```

   需要时加 `--name "选手名称"` 一并写入；模板中 `选手名称`、`查询语句` 允许为空。

3. 逐题转换：按 `references/conversion-rules.md` 的决策树判断，按 `references/fofa-syntax.md` 构造查询；拿不准时对照 `references/examples.md`。
4. 校验：
   - 模板阶段：`python scripts/validate_answers.py questions.json answer.json --template`
   - 最终答案：`python scripts/validate_answers.py questions.json answer.json`

   最终答案必须通过校验后再交付；报错逐条修复，不得跳过。
5. 交付：给出答案文件路径与统计（可转换 N 题、不可转换 M 题、总计 T 题）；用户要求时再展示完整 JSON。

## 能否转换的判定

顺序：先判断是不是资产搜索需求，再判断参数是否合法，最后判断 FOFA 语法能否表达。

### 直接判定为不能转换

- 端口值不在 1–65535：如 70001、0、65536、非数字。
- IP、CIDR、域名、日期格式非法。
- 题目不是资产搜索（写代码、解释概念、修复建议、闲聊、计算等）。
- 要求 FOFA 不具备的能力：漏洞验证/利用、端口区间、地理半径、任意正则、主动扫描。
- 关键条件缺失且无法合理补全，构造不出唯一查询。
- 任何合法 FOFA 字段都无法表达题目要求。

### 可以转换

- 产品/服务名 → 优先 `app="..."`，如 GitLab → `app="gitlab"`。
- 标题、正文、响应头关键词 → `title=` / `body=` / `header=`。
- IP、域名、主机名、端口、协议、国家/省份/城市、组织、运营商、OS、Server、证书、图标 hash、状态码、时间范围 → 对应字段。
- 多条件用 `&&`；"或"关系用 `||` 并用括号分组。
- "暴露在公网/互联网"是 FOFA 的默认索引范围，不需要也不能额外加条件。

### 查询质量要求

- 合法：字段名、运算符、引号、括号符合 FOFA 语法。
- 完整：题目中的每个限定条件都体现在查询里。
- 可执行：粘贴到 FOFA 搜索框即可运行，无占位符、无注释。
- 最简：同一语义优先最精确、最短的表达，不堆冗余条件。
- 唯一：只给一条最终 Query。

## 固定答案

固定答案字符串（逐字一致，无句号）：

```text
该需求不能直接转换为FOFA搜索语句
```

典型场景：非法端口、非搜索类问题、FOFA 无法表达的查询。详见 `references/conversion-rules.md`。

## 资源

- `references/fofa-syntax.md`：FOFA 字段、运算符、组合与限制。
- `references/conversion-rules.md`：转换决策树、参数校验、陷阱题清单。
- `references/examples.md`：正反例对照。
- `assets/input.schema.json`、`assets/output.schema.json`：输入输出 JSON Schema。
- `assets/answer-template.json`：多题号答案模板示例。
- `assets/sample-questions.json`、`assets/sample-answer.json`：可直接用于自测的样例。
- `scripts/build_answer_sheet.py`：生成答案骨架。
- `scripts/validate_answers.py`：校验结构、题号覆盖、固定答案、端口、引号与括号。

脚本依赖 Python 3.9+，仅使用标准库。
