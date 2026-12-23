# SPDX-License-Identifier: LicenseRef-RRSAL-1.0
"""判定測試輸出並追加收據。由 tools/tdd.sh 在容器內呼叫。"""
import datetime
import hashlib
import json
import os
import re
import sys
from pathlib import Path

WORK = Path("/work")
LOG = WORK / "tdd.jsonl"


def outcome(case, text, batch=False):
    """回傳 pass、fail 或 invalid。略過、零測試、編譯或匯入錯誤都是 invalid。"""
    exits = re.findall(r"^EXIT:(\d+)$", text, re.M)
    if len(exits) != 1:
        return "invalid"
    code = int(exits[0])
    if case.startswith("go:"):
        name = re.escape(case.rsplit(":", 1)[1])
        done = re.findall(rf"^--- (PASS|FAIL|SKIP): {name} ", text, re.M)
        if len(done) != 1 or "panic:" in text:
            return "invalid"
        if batch and done[0] == "PASS" and code in (0, 1):
            return "pass"  # 同一批裡別的案例失敗，不算在這一案
        return {("PASS", 0): "pass", ("FAIL", 1): "fail"}.get((done[0], code), "invalid")
    name = re.escape(case[3:])
    if not re.search(rf"^\w+ \({name}[.)].* \.\.\. ", text, re.M):
        return "invalid"  # 這個案例沒有跑到
    ran = re.search(r"^Ran (\d+) tests? in", text, re.M)
    if not ran or int(ran[1]) == 0 or "skipped=" in text or "errors=" in text:
        return "invalid"
    if code == 0 and re.search(r"^OK$", text, re.M):
        return "pass"
    if code == 1 and re.search(r"^FAILED \(failures=\d+\)$", text, re.M):
        return "fail"
    return "invalid"


def test_digest(case):
    if case.startswith("go:"):
        base = WORK / "dosgolem" / case[3:].rsplit(":", 1)[0]
        paths = sorted(base.glob("*_test.go"))
    else:
        paths = [Path("/tools/tests") / (case[3:].split(".")[0] + ".py")]
    h = hashlib.sha256()
    for p in paths:
        h.update(p.name.encode() + b"\0" + p.read_bytes())
    return h.hexdigest()


PRODUCT = {
    "go": (WORK / "dosgolem", ("apps/uukrul", "session", "xlate", "internal"), ".go"),
    "py": (Path("/tools"), (".",), ".py"),
}
_product = {}


def product_digest(case):
    """案例所測的程式的雜湊（不含測試檔）。改過程式之後，舊收據就不能證明現在這一版。"""
    kind = case.split(":", 1)[0]
    if kind not in _product:
        base, dirs, suffix = PRODUCT[kind]
        h = hashlib.sha256()
        for p in sorted(p for d in dirs for p in (base / d).rglob("*" + suffix)):
            if not p.name.endswith("_test.go") and p.parent.name not in ("tests", "testdata"):
                h.update(str(p.relative_to(base)).encode() + b"\0" + p.read_bytes())
        _product[kind] = h.hexdigest()
    return _product[kind]


def history():
    if not LOG.exists():
        return []
    return [json.loads(s) for s in LOG.read_text("utf-8").splitlines() if s.strip()]


def latest(rows):
    return {r["case"]: r for r in rows}


def append(**row):
    row["product"] = product_digest(row["case"])
    row["at"] = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
    with LOG.open("a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(row["phase"], row["case"], row["work"])


def suite(case, rows):
    return ([] if case == "all" else [case]) + [c for c, r in latest(rows).items() if c != case and r["phase"] != "red"]


def blocked(cases, last, digest, reason):
    """回報不能直接重跑的原因，可以重跑時回空字串。"""
    red = [c for c in cases if c not in last or last[c]["phase"] == "red"]
    if red:
        return "要先綠：" + "、".join(red)
    stale = [c for c in cases if last[c]["tests"] != digest(c)]
    if stale and not reason:
        return "測試檔在上次收據之後變更過，斷言沒變時附上理由重跑：" + "、".join(stale)
    return ""


def verify(case, rows, reason=""):
    """整套只跑一次。case 為 all 時，每個案例各記一筆。"""
    cases, last = suite(case, rows), latest(rows)
    if why := blocked(cases, last, test_digest, reason):
        sys.exit(why)
    bad = []
    for i, group in enumerate(batches(cases)):
        text = (WORK / f"tdd/verify-{i}.txt").read_text("utf-8", "replace")
        bad += [c for c in group if outcome(c, text, True) != "pass"]
    if bad or not cases:
        sys.exit("未通過：" + "、".join(bad))
    for c in cases if case == "all" else [case]:
        now, old = test_digest(c), last[c]["tests"]
        extra = {"retest": reason, "old_tests": old} if now != old else {}
        append(phase="verify", case=c, work=last[c]["work"], tests=now, reran=[x for x in cases if x != c], **extra)


FLOW, FLOW_BATCH = "go:./apps/uukrul/play:", 5  # 流程測試每案都要開機，一批太多會逾時
MAX_BATCH = 40


def batches(cases):
    """同一個 Go 套件的案例合成一批，Python 案例合成一批，只編譯、啟動一次。"""
    groups = {}
    for c in cases:
        groups.setdefault(c.rsplit(":", 1)[0] if c.startswith("go:") else "py", []).append(c)
    out = []
    for g in groups.values():
        limit = FLOW_BATCH if g[0].startswith(FLOW) else MAX_BATCH if g[0].startswith("go:") else len(g)
        parts = -(-len(g) // limit)
        out += [g[i::parts] for i in range(parts)]
    return sorted(out, key=len, reverse=True)


def self_test():
    py = "test_x (m.C.test_x) ... ok\nRan 1 test in 0.1s\n\n"
    assert outcome("py:m", py + "FAILED (failures=1)\nEXIT:1\n") == "fail"
    assert outcome("py:m", py + "OK\nEXIT:0\n") == "pass"
    assert outcome("py:m", py + "FAILED (errors=1)\nEXIT:1\n") == "invalid"
    assert outcome("py:m", py + "FAILED (failures=1, errors=1)\nEXIT:1\n") == "invalid"
    assert outcome("py:m", py + "OK (skipped=1)\nEXIT:0\n") == "invalid"
    assert outcome("py:m", "Ran 0 tests in 0.0s\n\nOK\nEXIT:0\n") == "invalid"
    assert outcome("py:m.C", py + "OK\nEXIT:0\n") == "pass"
    assert outcome("py:m.D", py + "OK\nEXIT:0\n") == "invalid"
    two = "--- PASS: TestA (0.0s)\n--- FAIL: TestB (0.0s)\nEXIT:1\n"
    assert outcome("go:./p:TestA", two, True) == "pass" and outcome("go:./p:TestB", two, True) == "fail"
    assert outcome("go:./p:TestA", two) == "invalid" and outcome("go:./p:TestC", two, True) == "invalid"
    assert batches(["go:./p:A", "py:m", "go:./q:C", "go:./p:B", "py:n"]) == [
        ["go:./p:A", "go:./p:B"], ["py:m", "py:n"], ["go:./q:C"]]
    many = [f"{FLOW}T{i}" for i in range(13)]
    assert sorted(sum(batches(many), [])) == sorted(many) and [len(b) for b in batches(many)] == [5, 4, 4]
    assert [len(b) for b in batches([f"go:./p:T{i}" for i in range(13)])] == [13]
    assert outcome("go:./p:TestA", "--- FAIL: TestA (0.0s)\nEXIT:1\n") == "fail"
    assert outcome("go:./p:TestA", "--- PASS: TestA (0.0s)\nEXIT:0\n") == "pass"
    assert outcome("go:./p:TestA", "--- SKIP: TestA (0.0s)\nEXIT:0\n") == "invalid"
    assert outcome("go:./p:TestA", "ok p 0.1s [no tests to run]\nEXIT:0\n") == "invalid"
    assert outcome("go:./p:TestA", "[build failed]\nEXIT:1\n") == "invalid"
    assert product_digest("py:m") == product_digest("py:n") and len(product_digest("go:./p:A")) == 64
    last = {"a": {"phase": "green", "tests": "1"}, "b": {"phase": "red", "tests": "1"}}
    assert blocked(["a"], last, lambda c: "1", "") == "" and "b" in blocked(["a", "b"], last, lambda c: "1", "理由")
    assert "a" in blocked(["a"], last, lambda c: "2", "") and blocked(["a"], last, lambda c: "2", "理由") == ""
    print("判定自測通過")


def main():
    phase, *args = sys.argv[1:]
    rows = history()
    if phase == "self-test":
        return self_test()
    if phase == "status":
        for c, r in latest(rows).items():
            stale = "" if test_digest(c) == r["tests"] else " 測試檔已變更"
            if r.get("product") != product_digest(c):
                stale += " 程式已變更"
            print(r["phase"], c, r["work"] + stale)
        return
    case = args[0]
    if phase == "suite":
        if why := blocked(suite(case, rows), latest(rows), test_digest, "".join(args[1:])):
            sys.exit(why)  # 跑之前先擋，不要跑完才發現
        return print("\n".join(" ".join(g) for g in batches(suite(case, rows))))
    if phase == "verify":
        return verify(case, rows, "".join(args[1:]))
    last = latest(rows).get(case)
    digest = test_digest(case)
    if phase == "red":
        work = args[1] if len(args) > 1 else ""
        text = (WORK / "tdd" / os.environ["RUN"]).read_text("utf-8", "replace")
        if not work:
            sys.exit("red 要給 work-id")
        got = outcome(case, text)
        if got != "fail":
            print(text[-3000:])
            sys.exit(f"不是有效紅燈：{got}")
        return append(phase="red", case=case, work=work, tests=digest)
    if phase == "guard":
        work, proof = (args[1:] + ["", ""])[:2]
        if last or not work or not proof:
            sys.exit("guard 只給沒有收據的案例用，要給 work-id 與突變說明")
        if outcome(case, (WORK / "tdd" / os.environ["RUN"]).read_text("utf-8", "replace")) != "pass":
            sys.exit("案例沒有通過")
        return append(phase="green", case=case, work=work, tests=digest, guard=proof)
    if not last:
        sys.exit("沒有紅燈收據")
    reason = args[1] if phase == "green" and len(args) > 1 else ""
    if last["tests"] != digest and not reason:
        sys.exit("測試檔在上次收據之後變更過：先重跑 red。該案例的斷言沒變時，用 green <case> \"理由\"")
    if phase == "green":
        text = (WORK / "tdd" / os.environ["RUN"]).read_text("utf-8", "replace")
        if outcome(case, text) != "pass":
            print(text[-3000:])
            sys.exit("還沒綠")
        extra = {"retest": reason, "old_tests": last["tests"]} if reason else {}
        return append(phase="green", case=case, work=last["work"], tests=digest, **extra)
    sys.exit("未知階段")


main()
