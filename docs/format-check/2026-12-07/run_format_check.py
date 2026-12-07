"""Protokollierten Formatcheck einmal ausführen, ohne frühere Daten zu überschreiben."""
from pathlib import Path
import hashlib
import json
import sys
import zipfile
import xml.etree.ElementTree as ET

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'backend'))
from dotenv import load_dotenv
from src import fts_pilot as p

D=ROOT/'docs/format-check/2026-12-07'
config=ROOT/'backend/config/fts_format_check_20261207.toml'
data=ROOT/'backend/data/fts_format_check_20261207/questions.json'
plan=p.build_plan(data,config)
assert plan==json.loads((D/'plan.json').read_text()),'Plan wurde nach Vorabprüfung verändert'
assert plan['request_count']==8 and plan['budget_usd']==.01
assert all(j['human_review_status']=='approved' and j['condition']=='original_en' for j in plan['jobs'])
if '--live' not in sys.argv:
    print('Vorschau: acht geplante Anfragen; ohne --live wird nichts gesendet.')
    raise SystemExit(0)
# Erfolgreiche lokale Prüfungen müssen vor der echten Ausführung vorliegen.
report=ET.parse(ROOT/'setup-checks/pytest-format-check-2026-12-07.xml').getroot()
suites=report.findall('testsuite')
assert sum(int(s.get('tests','0')) for s in suites)==251
assert all(int(s.get('failures','0'))==0 and int(s.get('errors','0'))==0 for s in suites)
output=ROOT/'backend/output/fts_format_check_2026-12-07'
# Die exklusive Anlage verhindert versehentliche Wiederholung desselben Auftrags.
output.mkdir(exist_ok=False)
source_archive=Path('/Users/ervin2/Documents/ChatGPT/FTS/results/FTS_Formatcheck_2026-12-07_Source.zip')
files=sorted((ROOT/'backend/src').rglob('*.py'))+[ROOT/'backend/pyproject.toml',ROOT/'backend/uv.lock',config,data,Path(__file__)]
manifest=[]
with zipfile.ZipFile(source_archive,'x',zipfile.ZIP_DEFLATED) as z:
    for path in files:
        name=str(path.relative_to(ROOT)) if path.is_relative_to(ROOT) else 'run_format_check.py'
        raw=path.read_bytes()
        z.writestr(name,raw)
        manifest.append({'path':name,'sha256':hashlib.sha256(raw).hexdigest()})
    z.writestr('SOURCE_MANIFEST.json',json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
record={'started_at_utc':p.utc_now(),'state':'authorized_start','planned_requests':8,'budget_usd':.01,
        'source_archive':str(source_archive),'source_archive_sha256':hashlib.sha256(source_archive.read_bytes()).hexdigest(),
        'plan_sha256':plan['plan_sha256'],'paid_requests_completed':None}
# Zugangsdaten erst laden, nachdem Plan und Softwareprüfungen erfolgreich waren.
load_dotenv(ROOT/'backend/.env')
p._save_json(D/'EXECUTION.json',record)
try:
    run=p.execute_plan(plan,config,output)
except Exception as exc:
    record.update(state='execution_exception',ended_at_utc=p.utc_now(),error={'type':type(exc).__name__,'message':str(exc)})
    p._save_json(D/'EXECUTION.json',record)
    print(json.dumps({'state':'execution_exception','type':type(exc).__name__,'details':'See redacted EXECUTION.json'}))
    raise SystemExit(1)
else:
    status=json.loads((run/'run.json').read_text())
    record.update(state=status['status'],ended_at_utc=p.utc_now(),run_directory=str(run.relative_to(ROOT)),
                  paid_requests_completed=status['completed_requests'],known_cost_usd=status['known_cost_usd'])
    p._save_json(D/'EXECUTION.json',record)
    print(json.dumps({k:record[k] for k in ('state','run_directory','paid_requests_completed','known_cost_usd')},ensure_ascii=False),flush=True)
