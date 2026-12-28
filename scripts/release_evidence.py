"""Render the C09 review from its evidence ledger. Never issue a release approval."""
import argparse
from collections import Counter
from datetime import date, timedelta
import json
from pathlib import Path
import re

PLAN = Path(__file__).resolve().parents[1] / "docs/plans/2027"
SUMMARY = PLAN / "phase-c-p0.md"
DATA = PLAN / "release-evidence.json"
START, END = "<!-- C09 BEGIN -->", "<!-- C09 END -->"
STATES = ("通过", "失败", "缺证据")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def unique(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "duplicate JSON key")
    return obj


def read():
    return json.loads(DATA.read_text(encoding="utf-8"), object_pairs_hook=unique)


def nonempty(value):
    return isinstance(value, str) and value.strip() and "\n" not in value and "|" not in value


def evaluate(metrics):
    """Context counts never count as passes. A measured failure dominates missing evidence."""
    names, results = set(), set()
    for metric in metrics:
        label, rule = metric["name"], metric["rule"]
        require(nonempty(label) and label not in names, "empty or repeated metric")
        names.add(label)
        n, d = metric["numerator"], metric["denominator"]
        if rule == "missing":
            require(n is None and d is None and nonempty(metric.get("reason")), "missing measure needs a reason")
            results.add("缺证据")
            continue
        require(type(n) is int and type(d) is int and 0 <= n <= d and d > 0, "invalid ratio")
        require(rule in ("zero", "all", "observe") and "reason" not in metric, "invalid measure")
        if rule != "observe":
            results.add("通过" if n == (0 if rule == "zero" else d) else "失败")
    require(results, "observations alone cannot satisfy a gate")
    return "失败" if "失败" in results else "缺证据" if "缺证据" in results else "通过"


def validate(data):
    current = date.fromisoformat(data["review_date"])
    require(current + timedelta(days=30) == date.fromisoformat(data["next_review"]), "review interval")
    require(nonempty(data["candidate"]), "missing candidate")
    gates, sources = data["gates"], data["sources"]
    require([g["id"] for g in gates] == list(range(1, 13)), "expected gates 01 to 12 in order")
    for key, source in sources.items():
        require(re.fullmatch(r"[A-Z][A-Za-z0-9]*", key) and nonempty(source["label"]), "source identifier")
        require(re.fullmatch(r"https://github\.com/tuxbuddy/[\w-]+/blob/[0-9a-f]{40}/[\w/.-]+",
                             source["url"]) and ".." not in source["url"], "pin the report to a commit")
    used = set()
    for g in gates:
        require(type(g["id"]) is int and all(nonempty(g[k]) for k in
                ("title", "version", "environment", "rerun", "finding", "next")), "incomplete gate")
        require(re.fullmatch(r"[\w-]+#[1-9]\d*", g["owner"]), "owner and issue required")
        refs = g["sources"]
        require(isinstance(refs, list) and refs and len(set(refs)) == len(refs) and
                set(refs) <= sources.keys(), "missing or repeated reference")
        used.update(refs)
        require(g["status"] == evaluate(g["metrics"]), f"gate {g['id']} does not match measurements")
    require(used == sources.keys() and {"A03", "A10", "B03", "B06", "C01", "C02"} <= used,
            "incomplete review sources")
    totals = Counter(g["status"] for g in gates)
    expected = "待组织评审" if totals["通过"] == 12 else "暂缓发布"
    require(data["decision"] == expected, "invalid release decision")
    return totals


def render(data):
    totals = validate(data)
    counts = "，".join(f"{totals[state]} 项{state}" for state in STATES)
    rows = [START, "", f"**{data['review_date']} UTC · v1.0 {data['decision']}。** "
            f"{counts}。本次参照组合为 `{data['candidate']}`。下次复盘计划为 {data['next_review']} UTC。",
            "", "| 门槛 | 本轮判定 | 责任仓与原议题 | 固定证据 |", "| --- | --- | --- | --- |"]
    details = []
    for g in data["gates"]:
        title = f"{g['id']:02d}　{g['title']}"
        repo, number = g["owner"].split("#")
        link = f"[{g['owner']}](https://github.com/tuxbuddy/{repo}/issues/{number})"
        refs = " · ".join(f"[{key}]({data['sources'][key]['url']})" for key in g["sources"])
        rows.append(f"| [{title}](#gate-{g['id']:02d}) | **{g['status']}** | {link} | {refs} |")
        details.extend([f'<a id="gate-{g["id"]:02d}"></a>', "", f"### {title} · {g['status']}", "",
                        f"{g['version']}。{g['environment']}。", ""])
        for metric in g["metrics"]:
            if metric["rule"] == "missing":
                result = "未测。" + metric["reason"]
            else:
                result = f"{metric['numerator']:,}/{metric['denominator']:,}"
            details.append(f"- {metric['name']}　{result}")
        primary = data["sources"][g["sources"][0]]
        details.extend(["", g["finding"], "", f"**下一步**　{g['next']}", "",
                        f"在[{primary['label']}]({primary['url']})所在仓库对应提交复核　`{g['rerun']}`", ""])
    return "\n".join(rows + ["", "## 逐项复核", ""] + details + [END])


def replace(original, data):
    require(original.count(START) == original.count(END) == 1 and original.index(START) < original.index(END),
            "missing or duplicate review section")
    return original.split(START)[0] + render(data) + original.split(END)[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="update only the generated section")
    args = parser.parse_args()
    current = SUMMARY.read_text(encoding="utf-8")
    updated = replace(current, read())
    if args.write:
        SUMMARY.write_text(updated, encoding="utf-8")
    else:
        require(updated == current, "run python3 scripts/release_evidence.py --write and review the diff")
    print("C09 review and 12 evidence records agree")


if __name__ == "__main__":
    main()
