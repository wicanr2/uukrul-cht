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


def outcome(case, text):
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
        return {("PASS", 0): "pass", ("FAIL", 1): "fail"}.get((done[0], code), "invalid")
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


def history():
    if not LOG.exists():
        return []
    return [json.loads(s) for s in LOG.read_text("utf-8").splitlines() if s.strip()]


def latest(rows):
    return {r["case"]: r for r in rows}


def append(**row):
    row["at"] = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
    with LOG.open("a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(row["phase"], row["case"], row["work"])


def suite(case, rows):
    return ([] if case == "all" else [case]) + [c for c, r in latest(rows).items() if c != case and r["phase"] != "red"]


def verify(case, rows):
    """整套只跑一次。case 為 all 時，每個案例各記一筆。"""
    cases, last = suite(case, rows), latest(rows)
    for c in cases:
        if c not in last or last[c]["phase"] == "red":
            sys.exit(f"要先綠：{c}")
        if last[c]["tests"] != test_digest(c):
            sys.exit(f"測試檔在上次收據之後變更過：{c}")
    bad = [c for i, c in enumerate(cases)
           if outcome(c, (WORK / f"tdd/verify-{i}.txt").read_text("utf-8", "replace")) != "pass"]
    if bad or not cases:
        sys.exit("未通過：" + "、".join(bad))
    for c in cases if case == "all" else [case]:
        append(phase="verify", case=c, work=last[c]["work"], tests=last[c]["tests"],
               reran=[x for x in cases if x != c])


def self_test():
    py = "Ran 1 test in 0.1s\n\n"
    assert outcome("py:m", py + "FAILED (failures=1)\nEXIT:1\n") == "fail"
    assert outcome("py:m", py + "OK\nEXIT:0\n") == "pass"
    assert outcome("py:m", py + "FAILED (errors=1)\nEXIT:1\n") == "invalid"
    assert outcome("py:m", py + "FAILED (failures=1, errors=1)\nEXIT:1\n") == "invalid"
    assert outcome("py:m", py + "OK (skipped=1)\nEXIT:0\n") == "invalid"
    assert outcome("py:m", "Ran 0 tests in 0.0s\n\nOK\nEXIT:0\n") == "invalid"
    assert outcome("go:./p:TestA", "--- FAIL: TestA (0.0s)\nEXIT:1\n") == "fail"
    assert outcome("go:./p:TestA", "--- PASS: TestA (0.0s)\nEXIT:0\n") == "pass"
    assert outcome("go:./p:TestA", "--- SKIP: TestA (0.0s)\nEXIT:0\n") == "invalid"
    assert outcome("go:./p:TestA", "ok p 0.1s [no tests to run]\nEXIT:0\n") == "invalid"
    assert outcome("go:./p:TestA", "[build failed]\nEXIT:1\n") == "invalid"
    print("判定自測通過")


def main():
    phase, *args = sys.argv[1:]
    rows = history()
    if phase == "self-test":
        return self_test()
    if phase == "status":
        for c, r in latest(rows).items():
            stale = "" if test_digest(c) == r["tests"] else " 測試檔已變更"
            print(r["phase"], c, r["work"] + stale)
        return
    case = args[0]
    if phase == "suite":
        return print("\n".join(suite(case, rows)))
    if phase == "verify":
        return verify(case, rows)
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
