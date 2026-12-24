#!/usr/bin/env python3
# SPDX-License-Identifier: LicenseRef-RRSAL-1.0
"""Generate schema and offline form from the same versioned catalog."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parents[1]
FORM = REPO / "docs/real-devices"
FORM.mkdir(parents=True, exist_ok=True)
catalog = json.loads((ROOT/'cases.json').read_text(encoding='utf-8'))


def obj(props):
    return {'type':'object', 'additionalProperties':False, 'properties':props, 'required':list(props)}


txt={'type':'string','maxLength':4000}
stamp={'type':'string','format':'date-time'}
manual=obj({'id':{'enum':[c['id'] for c in catalog['cases']]},
            'status':{'enum':['not_run','pass','fail','blocked','not_applicable']},
            'observed_at':{'anyOf':[stamp,{'type':'null'}]},'observation':txt,
            'evidence':{'type':'array','maxItems':20,'items':{'type':'string','pattern':'^[A-Za-z0-9][A-Za-z0-9_.-]{0,99}$'}}})
manual['allOf']=[
    {'if':{'properties':{'status':{'const':'not_run'}}},'then':{'properties':{'observed_at':{'type':'null'},'observation':{'const':''},'evidence':{'maxItems':0}}},
     'else':{'properties':{'observed_at':stamp,'observation':{'type':'string','minLength':1}}}},
    {'if':{'properties':{'status':{'const':'not_applicable'}}},'then':{'properties':{'id':{'const':'ime_unsupported'},'observation':{'const':'spec016:no-system-ime'}}}},
    {'if':{'properties':{'id':{'const':'ime_unsupported'}}},'then':{'properties':{'status':{'enum':['not_run','fail','blocked','not_applicable']}}}}
]
schema=obj({
 'schema':{'const':'uukrul-real-devices/1'},'kit_version':{'const':'1.0.0'},'run_id':{'type':'string','format':'uuid'},
 'created_at':stamp,'source_commit':{'type':'string','pattern':'^[a-f0-9]{40}$'},
 'platform':{'enum':['windows','macos','android']},
 'build':obj({'label':txt,'sha256':{'type':'string','pattern':'^([a-f0-9]{64})?$'},'data_mode':{'enum':['public','local_with_data']}}),
 'device':obj({'kind':{'enum':['unknown','physical','wine','emulator','vm']},**{k:txt for k in ['model','os_version','arch','ime','notes']}}),
 'tester':obj({'alias':txt,'physical_attested':{'type':'boolean'}}),
 'automatic':{'type':'array','maxItems':4,'items':obj({'id':{'enum':['artifact_sha256','native_host','adb_device','android_package']},'status':{'enum':['pass','fail','blocked']},'observed_at':stamp,'detail':{'type':'string','minLength':1,'maxLength':4000}})},
 'manual':{'type':'array','items':manual}
})
schema.update({'$schema':'https://json-schema.org/draft/2020-12/schema',
               'title':'Uukrul human device receipt (not a device certification)',
               '$comment':'CLI additionally checks duplicate IDs, whitespace observations, physical attestation, and automatic digest consistency.'})
schema['allOf']=[]
for p in ['windows','macos','android']:
    ids=[c['id'] for c in catalog['cases'] if p in c['platforms']]
    schema['allOf'].append({'if':{'properties':{'platform':{'const':p}}},
        'then':{'properties':{'manual':{'minItems':len(ids),'maxItems':len(ids),'items':{'properties':{'id':{'enum':ids}}},
        'allOf':[{'contains':{'properties':{'id':{'const':x}},'required':['id']},'minContains':1,'maxContains':1} for x in ids]}}}})
(ROOT/'receipt.schema.json').write_text(json.dumps(schema,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
template=(ROOT/'form.template.html').read_text(encoding='utf-8')
(FORM/'player-form.html').write_text(template.replace('__CATALOG__',json.dumps(catalog,ensure_ascii=False).replace('<','\\u003c')),encoding='utf-8')
