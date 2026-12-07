"""Freigegebene Fortsetzung ohne Wiederholung bereits versuchter Anfragen."""
from decimal import Decimal
from pathlib import Path
import hashlib
import json
import sys

ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'backend'))
from dotenv import load_dotenv
from src import fts_pilot as p

D=ROOT/'docs/exploratory-pilot/2026-12-07'
C=D/'continuation-2-proposal'
original=json.loads((D/'plan.json').read_text())
proposal=json.loads((C/'plan.json').read_text())
rows=[]
for rel in proposal['previous_run_directories']:
    rows.extend(json.loads(line) for line in (ROOT/rel/'responses.jsonl').read_text().splitlines())
assert len(rows)==847 and rows[-1]['sequence']==847
assert proposal['source_plan_sha256']==original['plan_sha256']
assert proposal['jobs']==original['jobs'][847:]
assert json.loads((C/'APPROVAL.json').read_text())['approved'] is True
config=ROOT/'backend/config/fts_exploratory_20261207.toml'
assert p.build_plan(ROOT/'backend/data/fts_exploratory_20261207/questions.json',config)==original
if '--live' not in sys.argv:
    print('Vorschau: ausschließlich unversuchte Anfragen 848–1500; keine Anfrage gesendet.')
    raise SystemExit(0)
output=ROOT/'backend/output/fts_exploratory_2026-12-07_continuation2'
output.mkdir(exist_ok=False)
record={'started_at_utc':p.utc_now(),'state':'running','source_plan_sha256':original['plan_sha256'],
        'run_directories':proposal['previous_run_directories'].copy(),'attempts':847,'known_cost_usd':0.0,
        'global_budget_usd':1,'failed_sequences':[249,847],'repeat_failed_requests':False,
        'continuation_code_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
load_dotenv(ROOT/'backend/.env')
consecutive_errors=1
try:
    while len(rows)<1500:
        known=sum((Decimal(str(r['cost_usd'])) for r in rows if r.get('cost_usd') is not None),Decimal(0))
        reserve=sum((Decimal(str(r['cost_reserve_usd'])) for r in rows if r.get('cost_usd') is None),Decimal(0))
        expected=list(range(1,len(rows)+1))
        assert [r['sequence'] for r in rows]==expected,'Lücke oder Duplikat vor Fortsetzung'
        jobs=original['jobs'][len(rows):]
        budget=Decimal(1)-known-reserve
        assert sum(Decimal(str(j['cost_reserve_usd'])) for j in jobs)<=budget
        segment={**original,'jobs':jobs,'request_count':len(jobs),'budget_usd':float(budget),
                 'cost_reserve_usd':float(sum(Decimal(str(j['cost_reserve_usd'])) for j in jobs)),
                 'source_plan_sha256':original['plan_sha256'],'continuation_policy':proposal['continuation_policy']}
        segment.pop('plan_sha256');segment['plan_sha256']=p.fingerprint(segment)
        record.update(next_sequence=jobs[0]['sequence'],known_cost_usd=float(known),unknown_cost_reserve_usd=float(reserve))
        p._save_json(C/'EXECUTION.json',record)
        run=p.execute_plan(segment,config,output)
        state=json.loads((run/'run.json').read_text())
        received=[json.loads(line) for line in (run/'responses.jsonl').read_text().splitlines()]
        assert received and [r['sequence'] for r in received]==[j['sequence'] for j in jobs[:len(received)]]
        rows.extend(received);record['run_directories'].append(str(run.relative_to(ROOT)))
        record['attempts']=len(rows)
        failures=[r for r in rows if r.get('response') is None]
        record['failed_sequences']=[r['sequence'] for r in failures]
        known=sum((Decimal(str(r['cost_usd'])) for r in rows if r.get('cost_usd') is not None),Decimal(0))
        reserve=sum((Decimal(str(r['cost_reserve_usd'])) for r in rows if r.get('cost_usd') is None),Decimal(0))
        record.update(known_cost_usd=float(known),unknown_cost_reserve_usd=float(reserve))
        assert known+reserve<=1
        if state['status']=='complete':
            record['state']='complete_with_missing_responses' if failures else 'complete'
            break
        last=received[-1]
        body=(last.get('error') or {}).get('body') or {}
        error_type=(last.get('error') or {}).get('type')
        http_code=body.get('code') if isinstance(body,dict) else None
        transient=state['status']=='stopped_provider_error' and (error_type in {'APITimeoutError','APIConnectionError','InternalServerError'} or isinstance(http_code,int) and 500<=http_code<=599)
        if not transient:
            record['state']=state['status'];break
        consecutive_errors=consecutive_errors+1 if len(received)==1 else 1
        if consecutive_errors>=3 or len(failures)>=10:
            record['state']='stopped_repeated_transient_errors';break
        if len(rows)==1500:
            record['state']='complete_with_missing_responses';break
        p._save_json(C/'EXECUTION.json',record)
except Exception as exc:
    record.update(state='continuation_exception',error={'type':type(exc).__name__,'message':str(exc)})
finally:
    if record['state']=='running':record['state']='interrupted'
    record['ended_at_utc']=p.utc_now()
    record['successful_responses']=sum(r.get('response') is not None for r in rows)
    p._save_json(C/'EXECUTION.json',record)
print(json.dumps({k:record[k] for k in ('state','attempts','successful_responses','failed_sequences','known_cost_usd')},ensure_ascii=False),flush=True)
