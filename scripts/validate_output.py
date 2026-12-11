#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""校验 methods-experiments-writer 输出 JSON 的契约与步骤格式。

用法: python validate_output.py <输出文件.json>
退出码: 0 = 通过（可能含 WARN）; 1 = 校验失败或文件不可读。
仅使用标准库，可离线运行。本脚本检查结构，不替代逐字来源和语义核查。
"""
import json
import re
import sys

REQUIRED_TOP = [
    "case_id", "methods_section", "experiments_section",
    "parameter_table", "gaps", "status", "uncertainties",
]
PARAM_FIELDS = ["parameter_name", "value", "unit", "applies_to", "source"]
GAP_FIELDS = ["missing_item", "impact", "suggested_question"]
UNCERTAINTY_FIELDS = ["item", "detail", "resolution"]
STATUS_OK = ["完成", "部分完成", "无法完成"]
NO_SOURCE_MARK = "[无来源"
STEP_RE = re.compile(
    r"步骤\s*S(\d+)\s*[：:](.*?)(?=步骤\s*S\d+\s*[：:]|\Z)", re.S
)
SOURCE_EVIDENCE_RE = re.compile(r"\|\s*原文\s*=\s*\"([^\"]+)\"\s*$")


def _utf8_stdout():
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass


def main():
    _utf8_stdout()
    if len(sys.argv) != 2:
        print("用法: python validate_output.py <输出文件.json>")
        return 1
    try:
        with open(sys.argv[1], "r", encoding="utf-8-sig") as f:
            data = json.load(f)
    except Exception as exc:
        print("FAIL: 无法读取或解析 JSON: %s" % exc)
        return 1

    errors, warnings = [], []
    if not isinstance(data, dict):
        print("FAIL: 顶层必须是 JSON 对象")
        return 1
    for key in REQUIRED_TOP:
        if key not in data:
            errors.append("缺少顶层字段: %s" % key)
    if errors:
        for message in errors:
            print("FAIL: " + message)
        return 1

    if not isinstance(data["case_id"], str) or not data["case_id"].strip():
        errors.append("case_id 必须是非空字符串")
    if data["status"] not in STATUS_OK:
        errors.append("status 必须是: %s（当前: %r）" % ("/".join(STATUS_OK), data["status"]))
    for section in ("methods_section", "experiments_section"):
        if not isinstance(data[section], str) or not data[section].strip():
            errors.append("%s 必须是非空字符串" % section)

    # gaps 与参数缺口相互定位。
    gaps = data["gaps"]
    if not isinstance(gaps, list):
        errors.append("gaps 必须是数组")
        gaps = []
    gap_items = []
    for index, gap in enumerate(gaps):
        if not isinstance(gap, dict):
            errors.append("gaps[%d] 必须是对象" % index)
            continue
        for key in GAP_FIELDS:
            if not isinstance(gap.get(key), str) or not gap[key].strip():
                errors.append("gaps[%d].%s 缺失或为空" % (index, key))
        gap_items.append(str(gap.get("missing_item", "")))

    # 参数表字段、来源逐字摘录与空值缺口。
    table = data["parameter_table"]
    if not isinstance(table, list):
        errors.append("parameter_table 必须是数组")
        table = []
    if not table:
        warnings.append("parameter_table 为空：若材料确无参数，应在 gaps 中说明原因")
    for index, row in enumerate(table):
        if not isinstance(row, dict):
            errors.append("parameter_table[%d] 必须是对象" % index)
            continue
        for key in PARAM_FIELDS:
            if key not in row:
                errors.append("parameter_table[%d].%s 缺失" % (index, key))
        name = str(row.get("parameter_name", "")).strip()
        if not name:
            errors.append("parameter_table[%d].parameter_name 不能为空" % index)
        for key in ("unit", "applies_to"):
            if not isinstance(row.get(key), str) or not row[key].strip():
                errors.append("parameter_table[%d] (%s): %s 不能为空" % (index, name, key))
        value = row.get("value")
        source_raw = row.get("source", "")
        source = "" if source_raw is None else str(source_raw).strip()
        has_value = (
            value is not None
            and str(value).strip() != ""
            and NO_SOURCE_MARK not in str(value)
        )
        if has_value:
            if not source or source.lower() == "none":
                errors.append("parameter_table[%d] (%s): 有值但 source 为空或 none" % (index, name))
            else:
                if ":" not in source and "：" not in source:
                    errors.append("parameter_table[%d] (%s): source 缺少文件:位置" % (index, name))
                evidence = SOURCE_EVIDENCE_RE.search(source)
                if not evidence or not evidence.group(1).strip():
                    errors.append(
                        "parameter_table[%d] (%s): source 末尾须为 | 原文=\"非空逐字短摘录\"" % (index, name)
                    )
        else:
            if source.lower() != "none":
                errors.append("parameter_table[%d] (%s): 无值参数 source 必须为 none" % (index, name))
            if name and not any(name in item or item in name for item in gap_items):
                errors.append("parameter_table[%d] (%s): 无来源参数未在 gaps 中登记" % (index, name))

    # 冲突与不确定项必须说明处置。
    uncertainties = data["uncertainties"]
    if not isinstance(uncertainties, list):
        errors.append("uncertainties 必须是数组")
        uncertainties = []
    for index, item in enumerate(uncertainties):
        if not isinstance(item, dict):
            errors.append("uncertainties[%d] 必须是对象" % index)
            continue
        for key in UNCERTAINTY_FIELDS:
            if not isinstance(item.get(key), str) or not item[key].strip():
                errors.append("uncertainties[%d].%s 缺失或为空" % (index, key))

    # 每个步骤检查输入、操作、输出、判断条件和来源。
    methods = data.get("methods_section", "")
    if isinstance(methods, str) and data.get("status") != "无法完成":
        steps = STEP_RE.findall(methods)
        if not steps:
            errors.append("methods_section 未发现‘步骤S#：…’格式的步骤")
        seen = set()
        for step_id, body in steps:
            if step_id in seen:
                errors.append("步骤S%s 重复" % step_id)
            seen.add(step_id)
            for field, pattern in (
                ("输入", r"输入\s*(?:为|[：:])"),
                ("操作", r"操作\s*(?:为|[：:])"),
                ("输出", r"输出\s*(?:为|[：:])"),
                ("判断条件", r"判断条件\s*(?:为|[：:])"),
                ("来源", r"[（(]\s*来源\s*[：:]"),
            ):
                if not re.search(pattern, body):
                    errors.append("步骤S%s 缺少%s字段" % (step_id, field))

    full_text = str(data.get("methods_section", "")) + str(data.get("experiments_section", ""))
    if NO_SOURCE_MARK in full_text and not gaps:
        errors.append("正文含 [无来源...] 标记但 gaps 为空")
    if data.get("status") == "完成" and gaps:
        warnings.append("status 为‘完成’但 gaps 非空：请确认缺口均不阻塞复现")

    for warning in warnings:
        print("WARN: " + warning)
    if errors:
        for message in errors:
            print("FAIL: " + message)
        print("校验未通过：%d 处错误" % len(errors))
        print("提示：来源语义、限定词及参数覆盖仍须按 references 清单人工回读。")
        return 1
    print("PASS: 契约、参数来源格式和步骤字段校验通过")
    print("提示：仍须人工核对原文，脚本不能识别漏写、错引或记录状态混淆。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
