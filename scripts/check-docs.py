#!/usr/bin/env python3
"""组织仓文档一致性门禁（GOVERNANCE §6 文档核对 / §2.1 能力表镜像要求）。

检查项：
  1. 相对链接可达 —— 所有 .md 里的相对链接目标文件必须存在（跳过外链与锚点）；
  2. ADR / RFC 状态一致 —— 文件头「- 状态：X」必须与各自 README 目录表一致，且双向无遗漏；
  3. 能力表镜像 —— GOVERNANCE §2.1 与 ARCHITECTURE §4 的数据行必须逐行相同。

任何一项失败即退出码 1（CI 判红）。不检查外链可达性（网络不稳会造成假红）。
"""

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BT = chr(96)          # 反引号，避免本文件自身出现难以转义的字符
FENCE = BT * 3
errors = []


def md_files():
    return sorted(p for p in ROOT.rglob("*.md") if ".git" not in p.parts)


def strip_fences(text):
    """去掉围栏代码块，避免把示例里的路径当链接校验。"""
    out = []
    in_fence = False
    for line in text.splitlines():
        if line.lstrip().startswith(FENCE):
            in_fence = not in_fence
            continue
        if not in_fence:
            out.append(line)
    return "\n".join(out)


def check_links():
    pattern = re.compile(r"\]\(([^)\s]+)\)")
    for path in md_files():
        text = strip_fences(path.read_text(encoding="utf-8"))
        for target in pattern.findall(text):
            if target.startswith(("http://", "https://", "mailto:", "#")):
                continue
            target = target.strip("<>")
            pure = target.split("#", 1)[0]
            if not pure:
                continue
            if pure.startswith("/"):
                resolved = ROOT / pure.lstrip("/")
            else:
                resolved = path.parent / pure
            if not resolved.exists():
                shown = resolved.relative_to(ROOT) if resolved.is_relative_to(ROOT) else resolved
                errors.append(f"{path.relative_to(ROOT)}: 相对链接不可达 -> {target}（解析为 {shown}）")


def status_of(text):
    """取文件头「- 状态：」的第一个词（去掉加粗与补充说明）。"""
    for line in text.splitlines()[:12]:
        m = re.match(r"-\s*状态：(.+)", line)
        if m:
            value = m.group(1).replace("*", "").strip()
            return re.split(r"[（(\s]", value, maxsplit=1)[0].strip()
    return None


STATUSES = ("Draft", "Review", "Accepted", "Rejected", "Implemented", "Proposed", "Superseded")


def readme_status_rows(readme, kind):
    """读 README 目录表，返回 {编号: 状态}。

    状态列按状态词典定位（各目录表的列数与顺序不统一，不能假定是最后一列）。
    """
    rows = {}
    for line in readme.read_text(encoding="utf-8").splitlines():
        if not line.startswith("|") or kind + "-" not in line:
            continue
        cells = [c.strip().replace("*", "") for c in line.strip().strip("|").split("|")]
        if len(cells) < 3:
            continue
        m = re.search(kind + r"-(\d+)", cells[0])
        if not m:
            continue
        status = next((c.split("（")[0].strip() for c in cells if c.split("（")[0].strip() in STATUSES), None)
        if status is None:
            errors.append(f"{readme.relative_to(ROOT)}: {kind} 目录行缺状态列 -> {line[:60]}")
            continue
        rows[f"{kind}-{m.group(1)}"] = status
    return rows


def check_statuses():
    pairs = [
        (ROOT / "docs/ADRs", "ADR", ROOT / "docs/ADRs/README.md"),
        (ROOT / "docs/RFCs", "RFC", ROOT / "docs/RFCs/README.md"),
    ]
    for directory, kind, readme in pairs:
        if not readme.exists():
            errors.append(f"{readme.relative_to(ROOT)}: 目录表缺失")
            continue
        declared = readme_status_rows(readme, kind)
        for path in sorted(directory.glob(f"{kind}-*.md")):
            parts = path.stem.split("-")
            code = f"{parts[0]}-{parts[1]}"
            actual = status_of(path.read_text(encoding="utf-8"))
            if actual is None:
                errors.append(f"{path.relative_to(ROOT)}: 缺少「- 状态：」行")
                continue
            if code not in declared:
                errors.append(f"{path.relative_to(ROOT)}: 未登记在 {readme.relative_to(ROOT)} 目录表")
            elif declared[code] != actual:
                errors.append(f"{path.relative_to(ROOT)}: 状态不一致 —— 文件={actual} 目录表={declared[code]}")
        for code in declared:
            if not list(directory.glob(f"{code}-*.md")):
                errors.append(f"{readme.relative_to(ROOT)}: 目录表里的 {code} 没有对应文件")


def table_rows(path, section_num):
    """取指定编号章节（如 "2.1" / "4"）下第一张表的数据行（去掉表头与分隔行）。

    章节编号按标题第一个词比对，容忍 "## 4." 与 "### 2.1" 两种写法。
    """
    lines = path.read_text(encoding="utf-8").splitlines()
    in_section = False
    table = []
    for line in lines:
        if line.startswith("#"):
            first = line.lstrip("#").strip().split(" ")[0].rstrip(".")
            in_section = first == section_num
            continue
        if not in_section:
            continue
        if line.startswith("|"):
            table.append(line.strip())
        elif table:
            break
    if len(table) < 3:
        return []
    rows = table[1:]
    return [r for r in rows if not re.fullmatch(r"\|[\s:\-|]+\|", r)]


def check_mirror_tables():
    gov = table_rows(ROOT / "docs/GOVERNANCE.md", "2.1")
    arch = table_rows(ROOT / "docs/ARCHITECTURE.md", "4")
    if not gov:
        errors.append("docs/GOVERNANCE.md: 未取到 §2.1 能力表（结构变了？）")
        return
    if not arch:
        errors.append("docs/ARCHITECTURE.md: 未取到 §4 边界表（结构变了？）")
        return
    if gov != arch:
        errors.append("能力表镜像不一致（GOVERNANCE §2.1 vs ARCHITECTURE §4，逐行须相同）：")
        for i in range(max(len(gov), len(arch))):
            left = gov[i] if i < len(gov) else "<缺行>"
            right = arch[i] if i < len(arch) else "<缺行>"
            if left != right:
                errors.append(f"  第 {i + 1} 行")
                errors.append(f"    GOVERNANCE:   {left}")
                errors.append(f"    ARCHITECTURE: {right}")


def main():
    check_links()
    check_statuses()
    check_mirror_tables()
    if errors:
        print(f"文档一致性门禁：{len(errors)} 处问题")
        for err in errors:
            print(f"  - {err}")
        return 1
    print("文档一致性门禁：相对链接、ADR/RFC 状态、能力表镜像 全部通过")
    return 0


if __name__ == "__main__":
    sys.exit(main())
