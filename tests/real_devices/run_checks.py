#!/usr/bin/env python3
# SPDX-License-Identifier: LicenseRef-RRSAL-1.0
"""Run toolkit checks, retain actual stdout/exit codes; never runs the game."""
import datetime as dt
import hashlib
import importlib.metadata
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'workplace/real-devices/validation'
OUT.mkdir(parents=True,exist_ok=True)


def run(name, args, cwd=ROOT):
    p=subprocess.run(args,cwd=cwd,text=True,capture_output=True,timeout=60)
    (OUT/(name+'.log')).write_text(p.stdout+p.stderr,encoding='utf-8')
    return {'name':name,'command':args,'exit_code':p.returncode,'log':name+'.log'}


results=[]
results.append(run('unit-tests',[sys.executable,'-m','unittest','discover','-s','tests/real_devices','-v']))
results.append(run('form-logic',['node','tests/real_devices/test_form_logic.cjs']))
results.append(run('mac-shell-syntax',['sh','-n','tools/real_devices/macos.command']))
results.append(run('android-shell-syntax',['sh','-n','tools/real_devices/android.sh']))
results.append(run('browser-test-syntax',['node','--check','tests/real_devices/test_form.cjs']))

# Each mutant is a temporary copy. Original code and tests remain unchanged.
source=(ROOT/'tools/real_devices/acceptance.py').read_text(encoding='utf-8')
mutations=[
 ('missing-case-guard',"if seen != set(defs):","if False:",'test_missing_case'),
 ('android-ime-false-pass',"if c['id'] == 'ime_unsupported' and c['status'] == 'pass':","if False:",'test_android_ime_cannot_pass'),
 ('auto-blocked-ignored',"if any(a['status'] == 'blocked' for a in r['automatic']):","if False:",'test_blocked_auto_prevents_complete'),
]
mutants=[]
for name,old,new,test in mutations:
    assert source.count(old)==1, name
    with tempfile.TemporaryDirectory(prefix='mutant-', dir=OUT) as tmp:
        dest=Path(tmp)/'kit'
        for relative in ['tools/real_devices','tests/real_devices']:
            shutil.copytree(ROOT/relative,dest/relative,ignore=shutil.ignore_patterns('__pycache__'))
        (dest/'tools/real_devices/acceptance.py').write_text(source.replace(old,new),encoding='utf-8')
        r=run('mutation-'+name,[sys.executable,'-m','unittest','discover','-s','tests/real_devices','-p','test_acceptance.py','-k',test,'-v'],dest)
        log=(OUT/r['log']).read_text(encoding='utf-8')
        r['expected_failure_observed']=r['exit_code']!=0 and 'FAIL:' in log and 'AssertionError' in log and 'Ran 1 test' in log
        mutants.append(r)

hashes={p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest()
        for folder in ['tools/real_devices','tests/real_devices'] for p in sorted((ROOT/folder).rglob('*'))
        if p.is_file() and '__pycache__' not in p.parts}
report={'schema':'uukrul-toolkit-validation/1','recorded_at':dt.datetime.now(dt.timezone.utc).isoformat(),
        'game_tests_run':0,'environment':{'python':sys.version.split()[0],'jsonschema':importlib.metadata.version('jsonschema'),'node':subprocess.check_output(['node','--version'],text=True).strip(),'host':'Linux'},
        'scope':'Standalone toolkit tests on Linux host; not original project Docker/TDD, not game/device acceptance',
        'checks':results,'mutations':mutants,'source_sha256':hashes,
        'not_executed':['Windows native / PowerShell','macOS native','Android real device / ADB','Original package/test.sh','Original package/test_android.sh','Original tools/tdd.sh verify all',
                        'Browser UI test: Chromium executable unavailable in this environment; only JS syntax and collection logic checked'],
        'passed':all(r['exit_code']==0 for r in results) and all(r['expected_failure_observed'] for r in mutants)}
(OUT/'toolkit-tests.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'toolkit_checks_passed':report['passed'],'checks':len(results),'mutations_detected':sum(r['expected_failure_observed'] for r in mutants),'game_tests_run':0}))
sys.exit(0 if report['passed'] else 1)
