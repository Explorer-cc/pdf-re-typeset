#!/usr/bin/env python3
"""Create an honest pending ledger; validate declared coverage, not visual truth."""
import argparse
import hashlib
import json
import sys
from datetime import datetime
from pathlib import Path

import pymupdf

KINDS = {"heading", "prose", "footnote", "formula", "table", "numeric", "example",
         "exercise", "code", "figure", "caption", "reference", "bibliography", "index"}
DEFAULT_ROUNDS = [("结构、文字与数据", [1, 2, 3, 4]),
                  ("重算、代码、插图、一致性与引用", [5, 6, 7, 8, 9]),
                  ("最终全页视觉", [10])]


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def stamp(value):
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    require(dt.tzinfo is not None, "时间戳必须包含时区")
    return dt


def resolve(base, value):
    require(isinstance(value, str) and bool(value.strip()), "路径不能为空")
    path = Path(value)
    return path if path.is_absolute() else base / path


def evidence(base, value):
    path = resolve(base, value)
    require(path.is_file() and path.stat().st_size > 0, f"证据文件不存在或为空: {path}")


def names(value, where):
    require(isinstance(value, list) and value and
            all(isinstance(x, str) and x.strip() for x in value), f"{where}: 作者身份不能为空")
    require(len(set(value)) == len(value), f"{where}: 作者身份重复")
    return set(value)


def initialize(args):
    source = Path(args.pdf).resolve()
    require(source.is_file(), f"源文件不存在: {source}")
    with pymupdf.open(source) as doc:
        require(doc.is_pdf and not doc.needs_pass and doc.page_count > 0, "需要可读取的非空 PDF")
        count = doc.page_count
    data = {
        "schema": 3,
        "source": {"path": str(source), "sha256": digest(source), "page_count": count},
        "sample_approval": None,
        "pages": [{"physical": n, "printed": None, "view_report": None, "authors": []}
                  for n in range(1, count + 1)],
        "elements": [],
        "inventory_confirmed": False,
        "output": None,
        "issues": [],
        "rounds": [{"number": n, "title": title, "domains": domains, "status": "pending",
                    "started_at": None, "completed_at": None, "checks": [],
                    "not_applicable": None, "output_sha256": None}
                   for n, (title, domains) in enumerate(DEFAULT_ROUNDS, 1)],
    }
    out = Path(args.out).resolve()
    require(out != source, "不能覆盖源 PDF")
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("x", encoding="utf-8") as stream:
        json.dump(data, stream, ensure_ascii=False, indent=2)
        stream.write("\n")
    print(f"已建立待执行台账: {out}; 源页 {count}; 未标记任何页面已读或校正通过")


def validate(args):
    ledger = Path(args.ledger).resolve()
    base = ledger.parent
    data = json.loads(ledger.read_text(encoding="utf-8"))
    require(data.get("schema") in (1, 2, 3), "不支持的台账版本")
    source = data["source"]
    source_path = resolve(base, source["path"])
    require(digest(source_path) == source["sha256"], "母本已改变，必须重建页码及审查基线")
    with pymupdf.open(source_path) as doc:
        require(doc.is_pdf and not doc.needs_pass, "母本必须是可读取 PDF")
        count = doc.page_count
    require(count == source["page_count"], "源页数与台账不符")
    require(data.get("inventory_confirmed") is True, "尚未完成逐页结构盘点")
    evidence(base, data["sample_approval"])

    authors = {}
    pages = data["pages"]
    require(len(pages) == count and {p["physical"] for p in pages} == set(range(1, count + 1)),
            "源页台账存在漏页、重页或越界")
    for page in pages:
        require(type(page["physical"]) is int, "物理页必须为整数")
        uid = f"page:{page['physical']}"
        authors[uid] = names(page["authors"], uid)
        evidence(base, page["view_report"])
    page_units = set(authors)
    all_authors = set().union(*authors.values())
    elements = {}
    for item in data["elements"]:
        uid = item["id"]
        require(isinstance(uid, str) and uid and ":" not in uid and uid not in elements,
                f"元素 ID 必须唯一、非空且不含冒号: {uid}")
        require(item["kind"] in KINDS, f"未知元素类型: {item['kind']}")
        ps = item["source_pages"]
        require(isinstance(ps, list) and ps and len(ps) == len(set(ps)) and
                all(type(p) is int and 1 <= p <= count for p in ps), f"{uid}: 源页范围错误")
        require(isinstance(item["target"], str) and item["target"].strip(), f"{uid}: 缺少源码定位")
        authors[uid] = names(item["authors"], uid)
        all_authors.update(authors[uid])
        elements[uid] = item

    rounds = data["rounds"]
    require(isinstance(rounds, list) and rounds, "校正轮次不能为空")
    require([r["number"] for r in rounds] == list(range(1, len(rounds) + 1)), "轮号必须从1连续递增")
    domains = [d for r in rounds for d in r["domains"]]
    require(all(r["domains"] for r in rounds) and all(type(d) is int for d in domains)
            and domains == sorted(domains) and set(domains) == set(range(1, 11)),
            "十项职责必须按1–10顺序覆盖；可合并或增加相邻复读轮，但不可漏项或乱序")
    default_domains = ([[n] for n in range(1, 11)] if data["schema"] == 1
                       else [group for _, group in DEFAULT_ROUNDS])
    if [r["domains"] for r in rounds] != default_domains:
        evidence(base, data.get("round_plan_approval"))
    wanted = len(rounds) if args.final else args.round
    require(wanted is not None and 1 <= wanted <= len(rounds), "指定有效的 --round 或 --final")
    # Validate the global frontier even when only checking an early round.
    previous_end = None
    frontier_open = False
    for r in rounds:
        require(r["status"] in {"pending", "in_progress", "passed"}, "未知轮次状态")
        if r["status"] == "pending":
            require(r["started_at"] is None and r["completed_at"] is None and not r["checks"],
                    f"R{r['number']}: 待开始轮不得预填执行时间或检查记录")
            frontier_open = True
            continue
        require(not frontier_open, f"R{r['number']}: 前轮未结束，禁止启动后轮")
        begin = stamp(r["started_at"])
        require(previous_end is None or begin >= previous_end, f"R{r['number']}: 与前轮时间重叠")
        if r["status"] == "in_progress":
            require(r["completed_at"] is None, "进行中轮不应有完成时间")
            frontier_open = True
        else:
            end = stamp(r["completed_at"])
            require(end >= begin, "完成时间早于开始时间")
            previous_end = end

    output_units = set()
    actual_output_hash = None
    if any(10 in r["domains"] for r in rounds[:wanted]):
        out = data["output"]
        require(isinstance(out, dict), "缺少最终 PDF 记录")
        outpath = resolve(base, out["path"])
        require(outpath.resolve() != source_path.resolve(), "成品不能是母本文件")
        actual_output_hash = digest(outpath)
        require(actual_output_hash == out["sha256"], "成品 PDF 已改变，重新执行最终全页视觉验收")
        with pymupdf.open(outpath) as doc:
            require(doc.is_pdf and not doc.needs_pass and doc.page_count > 0, "成品必须为可读非空 PDF")
            require(doc.page_count == out["page_count"], "成品页数与台账不符")
            output_units = {f"output:{p}" for p in range(1, doc.page_count + 1)}
        for uid in output_units:
            authors[uid] = all_authors

    def kinds(*selected):
        return {uid for uid, item in elements.items() if item["kind"] in selected}

    scope = {
        1: page_units | set(elements),
        2: page_units | kinds("prose", "heading", "footnote", "caption", "bibliography", "index"),
        3: kinds("formula"),
        4: kinds("table", "numeric"),
        5: kinds("example", "exercise"),
        6: kinds("code"),
        7: kinds("figure"),
        8: page_units | set(elements),
        9: page_units | kinds("heading", "formula", "table", "figure", "example", "exercise", "reference", "footnote"),
        10: output_units,
    }
    for r in rounds[:wanted]:
        num = r["number"]
        require(r["status"] == "passed", f"R{num}: 尚未记录完成")
        expected = set().union(*(scope[d] for d in r["domains"]))
        checks = r["checks"]
        actual = [c["unit"] for c in checks]
        require(len(actual) == len(set(actual)), f"R{num}: 重复检查记录不能充数")
        require(set(actual) == expected,
                f"R{num}: 覆盖不符; 缺少={sorted(expected-set(actual))}; 多余={sorted(set(actual)-expected)}")
        if not expected:
            na = r["not_applicable"]
            require(isinstance(na, dict) and na.get("reason"), f"R{num}: 无适用对象需说明理由")
            require(na.get("reviewer") and na["reviewer"] not in all_authors,
                    f"R{num}: 不适用结论须独立确认")
            evidence(base, na["evidence"])
        else:
            require(r["not_applicable"] is None, f"R{num}: 存在对象，不能标不适用")
        for check in checks:
            uid = check["unit"]
            if data["schema"] == 3:
                duties = check.get("domains")
                required = {d for d in r["domains"] if uid in scope[d]}
                require(isinstance(duties, list) and all(type(d) is int for d in duties),
                        f"R{num}/{uid}: domains 须列出已完成的职责编号，应为 {sorted(required)}")
                listed = set(duties)
                require(len(listed) == len(duties), f"R{num}/{uid}: 职责编号重复")
                require(listed == required,
                        f"R{num}/{uid}: 职责不符; 缺少={sorted(required-listed)}; 多余={sorted(listed-required)}")
            reviewer = check["reviewer"]
            require(isinstance(reviewer, str) and reviewer.strip() and reviewer not in authors[uid],
                    f"R{num}/{uid}: 校对者必须独立于该内容作者")
            require(check["result"] == "pass", f"R{num}/{uid}: 存在未通过项目")
            evidence(base, check["evidence"])
        if 10 in r["domains"]:
            require(r["output_sha256"] == actual_output_hash, "终审记录不对应当前 PDF")
        print(f"R{num}: 声明覆盖 {len(expected)}/{len(expected)}，身份和证据路径检查通过")

    for issue in data["issues"]:
        require(type(issue["found_round"]) is int and 1 <= issue["found_round"] <= len(rounds),
                "问题必须关联有效发现轮次")
        if issue["found_round"] <= wanted:
            require(issue["status"] == "resolved", f"未解决问题: {issue['id']}")
            require(issue["reviewer"] and issue["reviewer"] != issue["fixer"],
                    f"{issue['id']}: 修复须独立复验")
            evidence(base, issue["evidence"])
            units = issue.get("revalidated_units")
            require(isinstance(units, list) and units
                    and all(isinstance(uid, str) and uid.strip() for uid in units),
                    f"{issue['id']}: 复验对象必须为非空 ID 列表")
            require(len(units) == len(set(units)),
                    f"{issue['id']}: 复验对象重复")
            require(set(units) <= page_units | set(elements) | output_units,
                    f"{issue['id']}: 复验对象包含未知 ID")
    print("记录关卡通过；本工具不证明视觉识别、裁切准确性或计算结论真实正确。")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    init = sub.add_parser("init", help="建立全部待执行的逐页台账")
    init.add_argument("pdf")
    init.add_argument("--out", required=True)
    init.set_defaults(run=initialize)
    check = sub.add_parser("check", help="检查已填写的真实审校记录")
    check.add_argument("ledger")
    group = check.add_mutually_exclusive_group(required=True)
    group.add_argument("--round", type=int)
    group.add_argument("--final", action="store_true")
    check.set_defaults(run=validate)
    args = parser.parse_args()
    try:
        args.run(args)
    except (ValueError, KeyError, TypeError, OSError, RuntimeError, AttributeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
