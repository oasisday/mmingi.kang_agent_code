"""ID 검사 공통 로직: notes/FEATURE_MAP.md의 기능 · 테스트 ID가 형식 · 중복 · 테스트 주석과 맞는지 본다.

규칙은 CLAUDE.md 「이름 규칙」(고유 ID)이다. 테스트 칸이 빈 행(아직 테스트를 만들기 전인 기능)은 건너뛴다.
문제 1의 테스트(test_1_*.py)는 베이스라인에 고정돼 주석에 ID가 없으므로, 거기서는 ID가 있을 때만 맞는지 본다.
"""

import re
from pathlib import Path

APP = Path(__file__).resolve().parents[2]
MAP = APP / "notes" / "FEATURE_MAP.md"

DOMAINS = ("CATALOG", "PRICING", "PICKUP", "COMMON")
TYPES = ("FUNC", "REG", "INT", "PERF")
F_ID = re.compile(rf"F-({'|'.join(DOMAINS)})-(\d{{3}})")
T_ID = re.compile(rf"T-({'|'.join(DOMAINS)})-(\d{{3}})-({'|'.join(TYPES)})-(\d{{3}})")
TEST_REF = re.compile(r"(T-[A-Z]+-\d+-[A-Z]+-\d+)\s*→\s*(\w+)")
STRICT_FILES = ("test_2_", "test_3_")  # 이 이름의 테스트 파일은 주석에 ID가 있어야 한다


def feature_rows():
    """「## 기능」 표의 행 목록: [{"id", "title", "tests": [(테스트 ID, 테스트 이름)]}]. 「공용 코드」 표는 읽지 않는다."""
    rows, inside = [], False
    for line in MAP.read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            inside = line[3:].strip() == "기능"
            continue
        if inside and line.startswith("| F-"):
            cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
            rows.append({"id": cells[0], "title": cells[1], "tests": TEST_REF.findall(cells[3])})
    return rows


def tests_files():
    return sorted(APP.glob("*/tests/test_*.py"))


def find_test(name):
    """테스트 함수 이름 → [(파일, 바로 위 주석)]. 같은 이름이 둘 이상이면 모호하다."""
    found = []
    for path in tests_files():
        lines = path.read_text(encoding="utf-8").splitlines()
        for i, line in enumerate(lines):
            if re.match(rf"\s*def {re.escape(name)}\(", line):
                above = lines[i - 1].strip() if i else ""
                found.append((path, above if above.startswith("#") else ""))
    return found


def comment_ids(root):
    """root 폴더 아래 strict 테스트 파일의 주석에 있는 (T-ID, 테스트 이름) 목록."""
    pairs = []
    for path in sorted(root.glob("test_*.py")):
        if not path.name.startswith(STRICT_FILES):
            continue
        lines = path.read_text(encoding="utf-8").splitlines()
        for i, line in enumerate(lines):
            m = re.match(r"\s*def (test_\w+)\(", line)
            if m and i and lines[i - 1].strip().startswith("#"):
                for tid in re.findall(r"T-[A-Z]+-\d+-[A-Z]+-\d+", lines[i - 1]):
                    pairs.append((tid, m.group(1), path))
    return pairs


def problems_in_format(rows):
    out = []
    for row in rows:
        fm = F_ID.fullmatch(row["id"])
        if not fm:
            out.append(f"기능 ID 형식이 틀림: {row['id']}")
            continue
        for tid, _ in row["tests"]:
            tm = T_ID.fullmatch(tid)
            if not tm:
                out.append(f"테스트 ID 형식이 틀림: {tid}")
            elif (tm.group(1), tm.group(2)) != fm.groups():
                out.append(f"{tid}의 기능 번호가 {row['id']}와 다름")
    return out


def problems_in_uniqueness(rows):
    out, seen_f, seen_t = [], set(), set()
    for row in rows:
        if row["id"] in seen_f:
            out.append(f"기능 ID 중복: {row['id']}")
        seen_f.add(row["id"])
        for tid, _ in row["tests"]:
            if tid in seen_t:
                out.append(f"테스트 ID 중복: {tid}")
            seen_t.add(tid)
    return out


def problems_in_consistency(rows, tests_root):
    """매핑 ↔ 테스트 주석: 테스트가 있는지 · 주석의 ID가 매핑과 같은지 · 주석에만 있는 ID가 없는지."""
    out, mapped = [], {}
    for row in rows:
        for tid, name in row["tests"]:
            mapped[tid] = name
            found = [(p, c) for p, c in find_test(name) if p.parent == tests_root]
            if not found:
                out.append(f"{tid}: 테스트 {name}()을 {tests_root.relative_to(APP)}에서 찾지 못함")
                continue
            if len(found) > 1:
                out.append(f"{tid}: 테스트 이름 {name}()이 둘 이상")
                continue
            path, comment = found[0]
            ids = re.findall(r"T-[A-Z]+-\d+-[A-Z]+-\d+", comment)
            if path.name.startswith(STRICT_FILES):
                if tid not in ids or row["id"] not in comment:
                    out.append(f"{tid}: {path.name}의 {name}() 위 주석에 {row['id']} · {tid}가 없음")
            elif ids and tid not in ids:
                out.append(f"{tid}: {path.name}의 {name}() 위 주석의 ID({', '.join(ids)})가 다름")
    for tid, name, path in comment_ids(tests_root):
        if mapped.get(tid) != name:
            out.append(f"{path.name}의 {name}() 주석의 {tid}가 매핑에 없거나 다른 테스트를 가리킴")
    return out
