#!/usr/bin/env python3
# SPDX-License-Identifier: LicenseRef-RRSAL-1.0
"""Read-only preflight and human observation receipts. Python 3.10+, no dependencies."""
import argparse
import copy
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import platform as host
import re
import subprocess
import sys
import uuid

ROOT = Path(__file__).resolve().parent
CATALOG = json.loads((ROOT / 'cases.json').read_text(encoding='utf-8'))
VERSION = '1.0.0'
BASE = 'ae6e234e4eeed5f402b839a79db6f723a1c5ab55'
APP = 'io.github.wicanr2.uukrulcht.app'
PLATFORMS = ('windows', 'macos', 'android')
STATES = ('not_run', 'pass', 'fail', 'blocked', 'not_applicable')
AUTO_IDS = {'artifact_sha256', 'native_host', 'adb_device', 'android_package'}


def now():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds')


def sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for block in iter(lambda: f.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def applicable(p):
    return [c for c in CATALOG['cases'] if p in c['platforms']]


def blank(p, label='', digest='', mode='public', commit=BASE):
    return {
        'schema': 'uukrul-real-devices/1', 'kit_version': VERSION,
        'run_id': str(uuid.uuid4()), 'created_at': now(), 'source_commit': commit,
        'platform': p, 'build': {'label': label, 'sha256': digest, 'data_mode': mode},
        'device': {'kind': 'unknown', 'model': '', 'os_version': '', 'arch': '', 'ime': '', 'notes': ''},
        'tester': {'alias': '', 'physical_attested': False}, 'automatic': [],
        'manual': [{'id': c['id'], 'status': 'not_run', 'observed_at': None,
                    'observation': '', 'evidence': []} for c in applicable(p)],
    }


def exact(obj, keys, where):
    if not isinstance(obj, dict) or set(obj) != set(keys.split()):
        raise ValueError(f'{where}: missing or unknown fields')


def string(s, where, nonempty=False):
    if not isinstance(s, str) or len(s) > 4000 or (nonempty and not s.strip()):
        raise ValueError(f'{where}: expected text' + (' (nonempty)' if nonempty else ''))


def timestamp(s):
    string(s, 'timestamp', True)
    try:
        t = dt.datetime.fromisoformat(s.replace('Z', '+00:00'))
    except ValueError:
        raise ValueError('invalid timestamp') from None
    if t.tzinfo is None:
        raise ValueError('timestamp requires timezone')


def validate(r):
    exact(r, 'schema kit_version run_id created_at source_commit platform build device tester automatic manual', 'receipt')
    if r['schema'] != 'uukrul-real-devices/1' or r['kit_version'] != VERSION:
        raise ValueError('unknown schema/kit version')
    uuid.UUID(r['run_id'])
    timestamp(r['created_at'])
    if not isinstance(r['source_commit'], str) or not re.fullmatch(r'[0-9a-f]{40}', r['source_commit']):
        raise ValueError('source_commit must be a full lowercase commit SHA')
    if r['platform'] not in PLATFORMS:
        raise ValueError('invalid platform')
    exact(r['build'], 'label sha256 data_mode', 'build')
    string(r['build']['label'], 'build label')
    h = r['build']['sha256']
    if not isinstance(h, str) or (h and not re.fullmatch(r'[0-9a-f]{64}', h)):
        raise ValueError('invalid package SHA256')
    if r['build']['data_mode'] not in ('public', 'local_with_data'):
        raise ValueError('invalid data_mode')
    exact(r['device'], 'kind model os_version arch ime notes', 'device')
    if r['device']['kind'] not in ('unknown', 'physical', 'wine', 'emulator', 'vm'):
        raise ValueError('invalid device kind')
    for k, v in r['device'].items():
        string(v, 'device.' + k)
    exact(r['tester'], 'alias physical_attested', 'tester')
    string(r['tester']['alias'], 'tester.alias')
    if type(r['tester']['physical_attested']) is not bool:
        raise ValueError('physical_attested must be boolean')
    if r['tester']['physical_attested']:
        if r['device']['kind'] != 'physical':
            raise ValueError('physical attestation contradicts device kind')
        for k in ('model', 'os_version', 'arch'):
            string(r['device'][k], k, True)
        string(r['tester']['alias'], 'tester alias', True)
    if not isinstance(r['automatic'], list):
        raise ValueError('automatic must be a list')
    seen = set()
    for a in r['automatic']:
        exact(a, 'id status observed_at detail', 'automatic check')
        if a['id'] not in AUTO_IDS or a['id'] in seen or a['status'] not in ('pass', 'fail', 'blocked'):
            raise ValueError('invalid/duplicate automatic check')
        seen.add(a['id'])
        timestamp(a['observed_at'])
        string(a['detail'], 'automatic.detail', True)
        if a['id'] == 'artifact_sha256' and a['status'] == 'pass' and a['detail'] != h:
            raise ValueError('artifact digest disagrees with receipt')
    if not isinstance(r['manual'], list):
        raise ValueError('manual must be a list')
    defs = {c['id']: c for c in applicable(r['platform'])}
    seen = set()
    for c in r['manual']:
        exact(c, 'id status observed_at observation evidence', 'manual case')
        if c['id'] not in defs or c['id'] in seen or c['status'] not in STATES:
            raise ValueError('invalid/duplicate manual case')
        seen.add(c['id'])
        string(c['observation'], 'observation')
        if not isinstance(c['evidence'], list) or len(c['evidence']) > 20:
            raise ValueError('evidence must be a list of local evidence labels')
        for e in c['evidence']:
            if not isinstance(e, str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,99}', e):
                raise ValueError('evidence: use neutral labels, not paths/URLs/files')
        if c['status'] == 'not_run':
            if c['observed_at'] is not None or c['observation'] or c['evidence']:
                raise ValueError('not_run cannot contain observations')
        else:
            timestamp(c['observed_at'])
            string(c['observation'], 'observation', True)
            if c['status'] == 'not_applicable' and c['observation'] != defs[c['id']].get('allowed_na'):
                raise ValueError('N/A only permitted for documented Android IME limitation')
            if c['id'] == 'ime_unsupported' and c['status'] == 'pass':
                raise ValueError('Android IME limitation must not be marked pass')
    if seen != set(defs):
        raise ValueError('receipt omits required case records')
    return r


def verdict(r):
    validate(r)
    required = {c['id'] for c in applicable(r['platform']) if c['required']
                and r['build']['data_mode'] in c.get('required_for_modes', ['public', 'local_with_data'])}
    cases = [c for c in r['manual'] if c['id'] in required]
    if any(c['status'] == 'fail' for c in r['manual']):
        return 'failed'
    if any(a['status'] == 'fail' for a in r['automatic']):
        return 'failed'
    if r['device']['kind'] != 'physical' or not r['tester']['physical_attested']:
        return 'incomplete'
    if not r['build']['sha256'] or not r['build']['label']:
        return 'incomplete'
    if r['platform'] != 'android' and not r['device']['ime'].strip():
        return 'incomplete'
    if any(a['status'] == 'blocked' for a in r['automatic']):
        return 'blocked'
    if any(c['status'] == 'blocked' for c in cases):
        return 'blocked'
    if any(c['status'] == 'not_run' for c in cases):
        return 'incomplete'
    # A filled offline form may have no automatic checks. It remains human-reported.
    # Never convert this result into project approval or automatic verification.
    return 'human_report_complete_with_limitations' if any(c['status'] == 'not_applicable' for c in cases) else 'human_report_complete'


def read(path):
    # Reject duplicate JSON keys (including nested ones).
    def unique(pairs):
        d = {}
        for k, v in pairs:
            if k in d:
                raise ValueError('duplicate JSON key: ' + k)
            d[k] = v
        return d
    return validate(json.loads(Path(path).read_text(encoding='utf-8-sig'), object_pairs_hook=unique))


def write(path, r):
    validate(r)
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open('x', encoding='utf-8', newline='\n') as f:
        json.dump(r, f, ensure_ascii=False, indent=2)
        f.write('\n')


def auto(r, name, status, detail):
    r['automatic'] = [a for a in r['automatic'] if a['id'] != name]
    r['automatic'].append({'id': name, 'status': status, 'observed_at': now(), 'detail': detail})


def command(argv):
    try:
        p = subprocess.run(argv, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=15, check=False)
        return p.returncode, p.stdout.strip()
    except (OSError, subprocess.TimeoutExpired):
        return 125, ''


def preflight(r, package, serial=None):
    r = copy.deepcopy(r)
    h = sha(package)
    if r['build']['sha256'] and r['build']['sha256'] != h:
        raise ValueError('package changed: start a new receipt; do not reuse observations')
    r['build']['sha256'] = h
    if not r['build']['label']:
        r['build']['label'] = Path(package).name
    auto(r, 'artifact_sha256', 'pass', h)
    if r['platform'] in ('windows', 'macos'):
        expected = {'windows': 'Windows', 'macos': 'Darwin'}[r['platform']]
        wine = bool(os.getenv('WINEPREFIX') or os.getenv('WINELOADERNOEXEC'))
        ok = host.system() == expected and not wine
        auto(r, 'native_host', 'pass' if ok else 'blocked',
             f'host={host.system()}; arch={host.machine()}; OS match only; physical hardware requires human attestation')
        if not ok:
            r['tester']['physical_attested'] = False
        # Do not overwrite human target metadata with controller metadata on mismatch.
        if ok:
            r['device']['os_version'] = host.platform(aliased=True)
            r['device']['arch'] = host.machine()
        return r
    if not serial or serial.startswith('-') or not re.fullmatch(r'[A-Za-z0-9_.:-]+', serial):
        raise ValueError('Android requires explicit valid --serial; never pick the first device')
    prefix = ['adb', '-s', serial]
    rc, state = command(prefix + ['get-state'])
    if rc or state != 'device':
        auto(r, 'adb_device', 'blocked', 'Selected device unavailable/offline/unauthorized; serial not retained')
        return r
    values = {}
    for key in ('ro.kernel.qemu', 'ro.product.model', 'ro.build.version.release', 'ro.product.cpu.abi'):
        rc, value = command(prefix + ['shell', 'getprop', key])
        if rc:
            auto(r, 'adb_device', 'blocked', 'getprop failed; no device classification')
            return r
        values[key] = value
    emulator = serial.startswith('emulator-') or values['ro.kernel.qemu'] == '1'
    if emulator:
        r['device']['kind'] = 'emulator'
        r['tester']['physical_attested'] = False
    r['device']['model'] = values['ro.product.model']
    r['device']['os_version'] = 'Android ' + values['ro.build.version.release']
    r['device']['arch'] = values['ro.product.cpu.abi']
    auto(r, 'adb_device', 'blocked' if emulator else 'pass',
         'Emulator detected' if emulator else 'ADB connected; no emulator flag; physical hardware still requires human attestation')
    rc, dump = command(prefix + ['shell', 'dumpsys', 'package', APP])
    version = re.search(r'\bversionName=([^\s]+)', dump)
    code = re.search(r'\bversionCode=(\d+)', dump)
    ok = not rc and bool(version) and bool(code)
    auto(r, 'android_package', 'pass' if ok else 'blocked',
         f'{APP}; versionName={version[1]}; versionCode={code[1]}; installed APK hash NOT compared'
         if ok else 'Package/version not observable; nothing installed or changed')
    return r


def record(r, case, status, observation, evidence):
    r = copy.deepcopy(r)
    selected = next((c for c in r['manual'] if c['id'] == case), None)
    if selected is None:
        raise ValueError('case not applicable to this platform')
    selected.update(status=status, observed_at=now(), observation=observation, evidence=evidence)
    validate(r)
    return r


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest='cmd', required=True)
    q = sub.add_parser('init')
    q.add_argument('--platform', required=True, choices=PLATFORMS)
    q.add_argument('--label', default='')
    q.add_argument('--sha256', default='')
    q.add_argument('--source-commit', default=BASE)
    q.add_argument('--data-mode', choices=('public', 'local_with_data'), default='public')
    q.add_argument('--out', required=True)
    q = sub.add_parser('preflight')
    q.add_argument('receipt'); q.add_argument('--package', required=True)
    q.add_argument('--serial'); q.add_argument('--out', required=True)
    q = sub.add_parser('attest')
    q.add_argument('receipt'); q.add_argument('--kind', choices=('physical','wine','emulator','vm'), required=True)
    for name in ('model', 'os-version', 'arch', 'tester'):
        q.add_argument('--' + name, required=True)
    q.add_argument('--ime', default=''); q.add_argument('--notes', default='')
    q.add_argument('--physical-attested', action='store_true'); q.add_argument('--out', required=True)
    q = sub.add_parser('record')
    q.add_argument('receipt'); q.add_argument('--case', required=True)
    q.add_argument('--status', choices=STATES[1:], required=True)
    q.add_argument('--observation', required=True); q.add_argument('--evidence', action='append', default=[])
    q.add_argument('--out', required=True)
    q = sub.add_parser('validate')
    q.add_argument('receipt'); q.add_argument('--package')
    q = sub.add_parser('summary')
    q.add_argument('receipts', nargs='+')
    q = sub.add_parser('cases')
    q.add_argument('--platform', choices=PLATFORMS, required=True)
    a = p.parse_args(argv)
    try:
        if a.cmd == 'init':
            write(a.out, blank(a.platform, a.label, a.sha256, a.data_mode, a.source_commit))
        elif a.cmd == 'cases':
            print(json.dumps(applicable(a.platform), ensure_ascii=False, indent=2))
        elif a.cmd == 'summary':
            rows = []
            for path in a.receipts:
                r = read(path)
                rows.append({'run_id': r['run_id'], 'platform': r['platform'], 'device': r['device'],
                             'build': r['build'], 'result': verdict(r),
                             'manual_counts': {s: sum(c['status'] == s for c in r['manual']) for s in STATES},
                             'automatic': r['automatic']})
            print(json.dumps({'project_status': 'P1/open; maintainer review required', 'runs': rows}, ensure_ascii=False, indent=2))
        else:
            r = read(a.receipt)
            if a.cmd == 'preflight':
                write(a.out, preflight(r, a.package, a.serial))
            elif a.cmd == 'attest':
                r['device'] = dict(kind=a.kind, model=a.model, os_version=a.os_version, arch=a.arch, ime=a.ime, notes=a.notes)
                r['tester'] = dict(alias=a.tester, physical_attested=a.physical_attested)
                write(a.out, r)
            elif a.cmd == 'record':
                write(a.out, record(r, a.case, a.status, a.observation, a.evidence))
            elif a.cmd == 'validate':
                if a.package and r['build']['sha256'] != sha(a.package):
                    raise ValueError('package digest mismatch')
                print(json.dumps({'valid': True, 'result': verdict(r), 'note': 'structural validation is not device approval'}, ensure_ascii=False))
        return 0
    except (ValueError, OSError, KeyError, TypeError) as e:
        print('ERROR: ' + str(e), file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
