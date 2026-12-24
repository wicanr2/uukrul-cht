# SPDX-License-Identifier: LicenseRef-RRSAL-1.0
import copy
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

BASE = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('acceptance', BASE / 'tools/real_devices/acceptance.py')
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


def complete(platform='windows'):
    r = m.blank(platform, 'synthetic fixture only', 'a'*64)
    r['tester'] = {'alias': 'unit-test-fixture', 'physical_attested': True}
    r['device'].update(kind='physical', model='FAKE', os_version='FAKE', arch='FAKE', ime='FAKE')
    for c in r['manual']:
        if c['id'] == 'ime_unsupported':
            c.update(status='not_applicable', observed_at=m.now(), observation='spec016:no-system-ime')
        else:
            c.update(status='pass', observed_at=m.now(), observation='synthetic observation')
    return r


class ReceiptTests(unittest.TestCase):
    def test_all_templates_incomplete(self):
        for p in m.PLATFORMS:
            self.assertEqual(m.verdict(m.blank(p)), 'incomplete')

    def test_complete_human_not_automatic(self):
        self.assertEqual(m.verdict(complete()), 'human_report_complete')

    def test_android_known_limitation(self):
        self.assertEqual(m.verdict(complete('android')), 'human_report_complete_with_limitations')

    def test_local_with_data_missing_data_is_not_minimum(self):
        r = complete('android'); r['build']['data_mode'] = 'local_with_data'
        next(c for c in r['manual'] if c['id'] == 'missing_data')['status'] = 'blocked'
        self.assertEqual(m.verdict(r), 'human_report_complete_with_limitations')

    def test_public_missing_data_still_required(self):
        r = complete('android')
        next(c for c in r['manual'] if c['id'] == 'missing_data')['status'] = 'blocked'
        self.assertEqual(m.verdict(r), 'blocked')

    def test_automatic_does_not_pass_manual(self):
        r = m.blank('windows')
        m.auto(r, 'native_host', 'pass', 'fixture')
        self.assertEqual(m.verdict(r), 'incomplete')

    def test_no_physical_attestation(self):
        r = complete(); r['tester']['physical_attested'] = False
        self.assertEqual(m.verdict(r), 'incomplete')

    def test_emulator_not_physical(self):
        r = complete('android'); r['device']['kind'] = 'emulator'
        with self.assertRaises(ValueError): m.validate(r)

    def test_missing_digest(self):
        r = complete(); r['build']['sha256'] = ''
        self.assertEqual(m.verdict(r), 'incomplete')

    def test_fail_wins(self):
        r = complete(); r['manual'][0]['status'] = 'fail'
        self.assertEqual(m.verdict(r), 'failed')

    def test_blocked_not_pass(self):
        r = complete(); r['manual'][0]['status'] = 'blocked'
        self.assertEqual(m.verdict(r), 'blocked')

    def test_optional_notrun_does_not_claim_full_spec(self):
        r = complete('android')
        c = next(c for c in r['manual'] if c['id'] == 'snapshot_update')
        c.update(status='not_run', observed_at=None, observation='')
        self.assertEqual(m.verdict(r), 'human_report_complete_with_limitations')

    def test_missing_case(self):
        r = complete(); r['manual'].pop()
        with self.assertRaises(ValueError): m.validate(r)

    def test_duplicate_case(self):
        r = complete(); r['manual'].append(r['manual'][0])
        with self.assertRaises(ValueError): m.validate(r)

    def test_na_not_escape_hatch(self):
        r = complete(); r['manual'][0]['status'] = 'not_applicable'
        with self.assertRaises(ValueError): m.validate(r)

    def test_android_ime_cannot_pass(self):
        r = complete('android')
        next(c for c in r['manual'] if c['id'] == 'ime_unsupported')['status'] = 'pass'
        with self.assertRaises(ValueError): m.validate(r)

    def test_pass_requires_observation(self):
        r = complete(); r['manual'][0]['observation'] = ''
        with self.assertRaises(ValueError): m.validate(r)

    def test_notrun_no_timestamp(self):
        r = m.blank('windows'); r['manual'][0]['observed_at'] = m.now()
        with self.assertRaises(ValueError): m.validate(r)

    def test_timestamp_timezone(self):
        r = complete(); r['created_at'] = '2026-12-24T10:00:00'
        with self.assertRaises(ValueError): m.validate(r)

    def test_unknown_fields_rejected(self):
        r = complete(); r['approved'] = True
        with self.assertRaises(ValueError): m.validate(r)

    def test_evidence_no_full_path(self):
        r = complete(); r['manual'][0]['evidence'] = ['/data/private/HOBBIT.IMG']
        with self.assertRaises(ValueError): m.validate(r)

    def test_duplicate_json_keys(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d)/'r.json'; f.write_text('{"schema":1,"schema":2}')
            with self.assertRaises(ValueError): m.read(f)

    def test_no_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d)/'r.json'; m.write(f, m.blank('macos'))
            with self.assertRaises(FileExistsError): m.write(f, m.blank('macos'))

    def test_record_preserves_original(self):
        r = m.blank('windows')
        s = m.record(r, 'launch', 'blocked', 'No original data', [])
        self.assertEqual(r['manual'][0]['status'], 'not_run')
        self.assertEqual(s['manual'][0]['status'], 'blocked')

    def test_record_wrong_platform(self):
        with self.assertRaises(ValueError): m.record(m.blank('windows'), 'touch_dpad', 'pass', 'x', [])

    def test_auto_hash_must_match(self):
        r = complete(); m.auto(r, 'artifact_sha256', 'pass', 'b'*64)
        with self.assertRaises(ValueError): m.validate(r)

    def test_preflight_hash_no_content(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d)/'fixture.zip'; f.write_bytes(b'FAKE DATA ONLY')
            with patch.object(m.host, 'system', return_value='Linux'):
                r = m.preflight(m.blank('windows'), f)
            self.assertEqual(r['build']['sha256'], m.sha(f))
            self.assertEqual(r['automatic'][1]['status'], 'blocked')
            self.assertNotIn('FAKE DATA ONLY', json.dumps(r))

    def test_changed_package_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d)/'fake'; f.write_bytes(b'new')
            with self.assertRaises(ValueError): m.preflight(complete(), f)

    def test_adb_explicit_serial_required(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d)/'fake.apk'; f.write_bytes(b'fake')
            with self.assertRaises(ValueError): m.preflight(m.blank('android'), f)

    def test_adb_unauthorized_blocked(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d)/'fake.apk'; f.write_bytes(b'fake')
            with patch.object(m, 'command', return_value=(1, '')):
                r = m.preflight(m.blank('android'), f, 'fake-device')
            self.assertEqual(r['automatic'][1]['status'], 'blocked')

    def test_adb_reads_only_and_redacts_serial(self):
        outputs = iter([(0,'device'),(0,'0'),(0,'FAKE Phone'),(0,'15'),(0,'arm64-v8a'),(0,'versionName=1.0.0 versionCode=10000')])
        calls=[]
        def fake(argv): calls.append(argv); return next(outputs)
        with tempfile.TemporaryDirectory() as d:
            f = Path(d)/'fake.apk'; f.write_bytes(b'fake')
            with patch.object(m, 'command', side_effect=fake):
                r = m.preflight(m.blank('android'), f, 'PRIVATE-SERIAL')
            self.assertNotIn('PRIVATE-SERIAL', json.dumps(r))
            self.assertFalse(r['tester']['physical_attested'])
            self.assertEqual(len(calls), 6)
            self.assertTrue(all(c[3] == 'get-state' or c[3:5] in (['shell','getprop'],['shell','dumpsys']) for c in calls))

    def test_adb_emulator_detected(self):
        outputs = iter([(0,'device'),(0,'1'),(0,'FAKE'),(0,'15'),(0,'x86_64'),(0,'versionName=1 versionCode=1')])
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/'fake.apk'; f.write_bytes(b'fake')
            with patch.object(m, 'command', side_effect=lambda _: next(outputs)):
                r=m.preflight(m.blank('android'),f,'emulator-5554')
            self.assertEqual(r['device']['kind'], 'emulator')
            self.assertEqual(r['automatic'][1]['status'], 'blocked')

    def test_blocked_auto_prevents_complete(self):
        r=complete(); m.auto(r,'native_host','blocked','Wrong OS')
        self.assertEqual(m.verdict(r),'blocked')

    def test_schema_all_fixtures(self):
        import jsonschema
        schema=json.loads((BASE/'tools/real_devices/receipt.schema.json').read_text())
        for p in m.PLATFORMS:
            jsonschema.Draft202012Validator(schema, format_checker=jsonschema.FormatChecker()).validate(m.blank(p))
            jsonschema.Draft202012Validator(schema, format_checker=jsonschema.FormatChecker()).validate(complete(p))


if __name__ == '__main__':
    unittest.main()
