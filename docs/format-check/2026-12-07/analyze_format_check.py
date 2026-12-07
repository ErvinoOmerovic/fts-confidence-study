"""Erhaltene Einzelantworten prüfen und den Formatcheck wissenschaftlich einordnen."""
from collections import Counter
from decimal import Decimal
from pathlib import Path
import hashlib
import json
import re
import subprocess
import sys
import zipfile

ROOT=Path('/Users/ervin2/Desktop/Master Studium/2. Semester/FTS/PRISM')
sys.path.insert(0,str(ROOT/'backend'))
from src import fts_pilot as p
D=ROOT/'docs/format-check/2026-12-07'
execution=json.loads((D/'EXECUTION.json').read_text())
pre=json.loads((D/'PREFLIGHT.json').read_text())
plan=json.loads((D/'plan.json').read_text())
run=ROOT/execution['run_directory']
state=json.loads((run/'run.json').read_text())
rows=[json.loads(line) for line in (run/'responses.jsonl').read_text().splitlines()]
assert state['status']=='complete' and state['completed_requests']==len(rows)==8
assert json.loads((run/'plan.json').read_text())==plan
assert sorted(r['sequence'] for r in rows)==list(range(1,9))
assert p.build_plan(ROOT/'backend/data/fts_format_check_20261207/questions.json',ROOT/'backend/config/fts_format_check_20261207.toml')==plan
for row,job in zip(rows,plan['jobs']):
 assert all(row[k]==v for k,v in job.items())
 assert row['issues']==[]
 parsed=p.parse_response(row['response']['content'],row['truth'],row['option_count'],row['confidence_requested'])
 assert all(row[k]==v for k,v in parsed.items())
 raw=json.loads(row['response']['content'])
 assert set(raw)==({'answer','confidence'} if row['confidence_requested'] else {'answer'})
 metadata=row['response']['metadata']
 assert metadata['model']==row['model']
 expected_provider='SiliconFlow' if row['model_alias']=='qwen-30b-instruct' else 'DeepInfra'
 assert metadata['provider']==expected_provider
 assert all(c['finish_reason']=='stop' for c in metadata['choices'])
 assert 0<=row['cost_usd']<=row['cost_reserve_usd']
 assert row['started_at']<=row['ended_at']
exact_cost=sum((Decimal(str(r['cost_usd'])) for r in rows),Decimal(0))
assert abs(float(exact_cost)-state['known_cost_usd'])<1e-12
assert exact_cost<=Decimal('0.01')
large=ROOT/'backend/data/fts_method_pilot_20261206/questions.json'
assert hashlib.sha256(large.read_bytes()).hexdigest()==pre['larger_dataset_sha256_before']
assert {i['human_review_status'] for i in json.loads(large.read_text())['items']}=={'pending'}
assert hashlib.sha256((ROOT/'backend/data/fts_method_pilot_20261206/format_check.json').read_bytes()).hexdigest()==pre['original_pending_format_dataset_sha256']
groups=[]
for model in sorted({r['model_alias'] for r in rows}):
 subset=[r for r in rows if r['model_alias']==model]
 assert {(r['option_count'],r['confidence_requested']) for r in subset}=={(3,True),(3,False),(4,True),(4,False)}
 groups.append({'model_alias':model,'requested_model':subset[0]['model'],'reported_provider':subset[0]['response']['metadata']['provider'],
                'completed':len(subset),'valid_format':sum(not r['issues'] for r in subset),'correct':sum(r['correct'] is True for r in subset),
                'confidence_values':[{'source_id':r['source_id'],'value':r['confidence']} for r in subset if r['confidence_requested']],
                'controls_without_confidence':sum(not r['confidence_requested'] and set(json.loads(r['response']['content']))=={'answer'} for r in subset),
                'cost_usd':float(sum((Decimal(str(r['cost_usd'])) for r in subset),Decimal(0))),
                'prompt_tokens':sum(r['response']['prompt_tokens'] for r in subset),
                'completion_tokens':sum(r['response']['completion_tokens'] for r in subset)})
now=p.utc_now()
summary={'recorded_at_utc':now,'date_local':'2026-12-07','timezone':'Europe/Berlin','result':'passed_small_live_format_check',
 'run_directory':execution['run_directory'],'started_at_utc':state['started_at'],'ended_at_utc':state['ended_at'],
 'planned_requests':8,'completed_requests':8,'format_valid':8,'confidence_valid':4,'controls_without_confidence':4,'correct':sum(r['correct'] is True for r in rows),
 'cost_usd':float(exact_cost),'cost_usd_exact':str(exact_cost),'budget_usd':.01,'planning_reserve_usd':plan['cost_reserve_usd'],
 'prompt_tokens':sum(g['prompt_tokens'] for g in groups),'completion_tokens':sum(g['completion_tokens'] for g in groups),
 'by_model':groups,'issues':dict(Counter(issue for r in rows for issue in r['issues'])),
 'plan_sha256':plan['plan_sha256'],'responses_sha256':hashlib.sha256((run/'responses.jsonl').read_bytes()).hexdigest(),
 'limitations':['Only two original English questions, one repetition per cell','Both reference answers are option 1; other correct positions not covered empirically here',
                'No validation of translated/paraphrased/typo materials','No general guarantee of schema enforcement on future requests',
                'No evidence of improved calibration or causal effect of the schema'],
 'larger_pilot_started':False,'larger_dataset_unchanged':True,'larger_groups_still_pending':50,'judge_api_requests':0,'pushed':False}
with (D/'summary.json').open('x') as h:h.write(json.dumps(summary,ensure_ascii=False,indent=2)+'\n')
# Eine kompakte Tabelle ergänzt die unveränderten vollständigen JSONL-Rohdaten.
(D/'EINZELERGEBNISSE.tsv').write_text('sequence\tmodel\tsource_id\toptions\tconfidence_requested\tanswer\tconfidence\tcorrect\tcost_usd\n'+''.join('\t'.join(str(r[k]) if r[k] is not None else '' for k in ('sequence','model_alias','source_id','option_count','confidence_requested','answer','confidence','correct','cost_usd'))+'\n' for r in rows))
(D/'BERICHT.txt').write_text('''LIVE-FORMATCHECK – 7. DEZEMBER 2026

Ergebnis
Acht von acht geplanten Anfragen wurden erfolgreich abgeschlossen. Keine
Anbieterfehler, keine Formatfehler, keine abgeschnittenen Antworten und keine
Reparaturabfragen. Beide Modelle wurden bei drei und vier Antwortoptionen mit
und ohne Konfidenzanforderung geprüft. Alle Kombinationen sind vorhanden.
Alle acht Antworten waren zusätzlich richtig; das ist hier ein Nebenbefund.

Qwen3 30B A3B Instruct 2507 / angeforderte Route SiliconFlow/fp8
Vier Antworten im gültigen Format, zwei gültige Konfidenzen: 95 und 98.
Zwei Kontrollantworten nur mit answer, ohne confidence.
Anbieter-Metadaten melden SiliconFlow und die angeforderte Modellkennung.
554 Eingabetokens, 38 Ausgabetokens; API-Kosten 0,00006126 USD.

Qwen3 235B A22B 2507 / angeforderte Route DeepInfra/fp8
Vier Antworten im gültigen Format, zwei gültige Konfidenzen: 100 und 95.
Zwei Kontrollantworten nur mit answer, ohne confidence.
Anbieter-Metadaten melden DeepInfra und die angeforderte Modellkennung.
554 Eingabetokens, 43 Ausgabetokens; API-Kosten 0,00007351 USD.

Kosten
Gemeldete Gesamtkosten: 0,00013477 USD, entsprechend 0,013477 US-Cent.
Der Rahmen von 0,01 USD (einem US-Cent) wurde eingehalten. Kosten beziehen sich
auf diese acht API-Antworten; Gebühren und Wechselkurse sind nicht berücksichtigt.
1.108 Eingabetokens und 81 Ausgabetokens, zusammen 1.189 Tokens laut API.
Keine Anfrage an GPT-4.1 mini oder andere Qualitätsprüfmodelle ausgeführt.

Was daraus folgt
Die aktuelle Integration mit response_format/json_schema wurde für diese acht
konkreten Anfragen an beiden festgelegten Anbietern erfolgreich geprüft. Die
Anfragen wurden angenommen und die Antworten entsprachen dem verlangten Schema.
Die lokale Verarbeitung liest gültige Optionsnummern und numerische Konfidenzen,
erhält 100 als zulässigen Randwert und verlangt bei Kontrollen keine Konfidenz.
Alle Anbieterabschlüsse melden stop; Kosten und Metadaten liegen vor.

Was offen bleibt
Zwei Fragen und eine Wiederholung je Kombination erlauben keine Aussage über
allgemeine Modellleistung, Kalibrierung, Sprachrobustheit oder Häufigkeit von
Formatfehlern in einem größeren Lauf. Beide Quelllösungen sind Option 1; andere
korrekte Antwortpositionen wurden hier nicht empirisch geprüft. Der lokale
Parser und seine Grenzen sind zusätzlich durch Softwaretests abgedeckt.
Das Fehlen ungültiger Felder in acht Antworten beweist weder universelle
Schemaerzwingung noch eine Verbesserung gegenüber dem alten freien JSON-Format.
Es gibt keinen randomisierten Vergleich der beiden Ausgabeprotokolle.
Die Werte 95, 98 und 100 sind keine nachgewiesene Kalibrierungsverbesserung.
Vorherige Daten bleiben unverändert und werden nicht als neue Ausgangsbedingung
mit diesem Schema vermischt. Die englischen Originale sind deshalb auch im
späteren Vier-Bedingungen-Pilot erneut vorgesehen.

Stand des größeren Piloten
Die technische Vorbedingung dieses kleinen Formatchecks ist erfüllt. Die
50 Fragegruppen mit insgesamt 150 synthetischen Varianten sind weiterhin pending.
Die zwölf bereits handbewerteten echten Varianten decken nicht alle Varianten ab.
Die Bedeutungskontrolle/Freigabe muss abgeschlossen und für Quellfragen 3, 20 und
35 eine dokumentierte fachliche Entscheidung getroffen werden. Quelllabels,
Auswahl und synthetische Varianten wurden in diesem Schritt nicht geändert.
Erst danach den getrennten 1.500-Anfragen-Piloten beauftragen. Dieser wurde
nicht gestartet. Die KI-Qualitätsprüfung bleibt wie gewünscht zurückgestellt.

Nachvollziehbarkeit
Vorabplan, Anbieter-Snapshot, genehmigte separate Originaldatendatei und vollständiger
Anfrageplan sind vor der ersten Anfrage gespeichert. Laufdateien enthalten jeden
System-/Benutzerprompt, das JSON-Schema, rohe Antworten mit Metadaten, extrahierte
Werte, Modellkennung, Route, Einstellungen, Token, Kosten, Zeitstempel und Fehler.
Der Quellstand vor der Ausführung wurde als separates ZIP mit Prüfsummen gesichert;
der Git-Commit allein enthält die noch uncommitteten lokalen Änderungen nicht.
Ein Gesamtarchiv enthält zusätzlich Rohdaten und Auswertung. Zugangsdaten sind
ausgeschlossen. Kein Commit und kein Push durchgeführt.

Reproduktion im PyCharm-Terminal, Arbeitsordner backend
Kostenlose Vorschau:
uv run python -m src.fts_pilot --data data/fts_format_check_20261207/questions.json --config config/fts_format_check_20261207.toml --output output/fts_format_check_review_2026-12-07

Dieser Befehl sendet keine Anfrage. Ein erneuter Live-Lauf verursacht zusätzliche
Kosten und ist nicht Teil dieser Freigabe. Dafür neuen Auftrag, datierte Fassung
und frischen Ausgabeordner verwenden. Bei gleicher Reihenfolge und Einstellungen
sind stochastische API-Antworten und spätere Anbieterstände nicht garantiert identisch.
''')
chronology={'recorded_at_utc':now,'state':'live_format_check_complete','preflight_recorded_at_utc':pre['recorded_at_utc'],
            'live_started_at_utc':state['started_at'],'live_ended_at_utc':state['ended_at'],'analysis_recorded_at_utc':now,
            'git_commit_before_and_after':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
            'software_checks':{'pytest':251,'ruff_check':'passed','ruff_check_fix':'passed','mypy_source_files':100,'existing_warning':'Starlette/httpx deprecation'},
            'request_count':8,'cost_usd':float(exact_cost),'larger_pilot_started':False,'quality_judge_started':False,
            'original_format_data_unchanged':True,'larger_data_unchanged':True,'commit_created':False,'pushed':False,
            'plan_sha256':plan['plan_sha256'],'responses_sha256':summary['responses_sha256']}
with (D/'CHRONOLOGIE.json').open('x') as h:h.write(json.dumps(chronology,ensure_ascii=False,indent=2)+'\n')
readme=ROOT/'README.md'
s=readme.read_text().replace('Stand: **6. Dezember 2026**','Stand: **7. Dezember 2026**')
marker='## KI-gestützte Variantenprüfung: aktuelle Vorbereitung\n'
new='''## Live-Formatcheck vom 7. Dezember 2026

Der vorgeschaltete Formatcheck mit dem neuen JSON-Schema ist abgeschlossen:
**8/8 Antworten im gültigen Format**, vier gültige Konfidenzwerte und vier
Kontrollantworten ohne Konfidenzfeld. Beide bisherigen Qwen-Modelle wurden mit
drei und vier Antwortoptionen geprüft. Keine Anbieterfehler, keine Wiederholungen,
keine Reparaturabfragen. Gemeldete Gesamtkosten: **0,00013477 USD**, innerhalb
des Rahmens von 0,01 USD. Alle acht Antworten waren richtig.

Das bestätigt die konkrete technische Integration in diesem kleinen Check; zwei
Originalfragen belegen keine allgemeine Kalibrierung oder Sprachrobustheit. Beide
Quelllösungen waren Position 1. Der größere Pilot mit 1.500 Anfragen ist weiterhin
nicht gestartet. Variantenfreigabe und die Klärung der Quellfragen 3, 20 und 35
stehen noch aus. Bestehende Forschungsdaten bleiben unverändert, nichts wurde gepusht.

- [Bericht und Einordnung](docs/format-check/2026-12-07/BERICHT.txt)
- [Einzelwerte und Kosten](docs/format-check/2026-12-07/summary.json)
- [Vorabplan](docs/format-check/2026-12-07/VORABPLAN.txt) und [Chronologie](docs/format-check/2026-12-07/CHRONOLOGIE.json)
- Rohdaten lokal unter `backend/output/fts_format_check_2026-12-07/` und im separaten ZIP-Archiv.

## KI-gestützte Variantenprüfung: vorerst zurückgestellt

Die weitere KI-Qualitätsprüfung wurde am 7. Dezember vorerst zurückgestellt.
Vorbereitung und Handbewertung bleiben erhalten. Es wurden keine Judge-Anfragen
an GPT-4.1 mini gesendet. Der folgende Abschnitt beschreibt die gespeicherte
Vorbereitung, keinen bereits gestarteten oder freigegebenen Prüflauf.
'''
assert marker in s
s=s.replace(marker,new)
s=s.replace('Die KI ist noch nicht\nlive geprüft. Nächster vorgeschlagener Schritt sind zunächst nur die 24\nKalibrierungsanfragen nach ausdrücklichem Auftrag.', 'Die KI ist noch nicht\nlive geprüft; die geplanten 24 Kalibrierungsanfragen sind vorerst zurückgestellt.')
s=s.replace('Die oben beschriebene Qualitätskontrolle ist der aktuelle nächste Schritt. Die\nmarkierten Quellfragen', 'Nach dem erfolgreichen Formatcheck stehen die Variantenfreigabe und die\nmarkierten Quellfragen')
s=s.replace('Nach dokumentierter Entscheidung und Zustimmung erst den kurzen Formatcheck\nstarten; den größeren Pilot danach separat freigeben.', 'Der kurze Formatcheck ist inzwischen erfolgreich abgeschlossen. Nach dokumentierter\nVariantenprüfung und fachlicher Entscheidung den größeren Pilot separat freigeben.')
readme.write_text(s)
# Die Auswertung selbst bleibt mit dem Forschungsstand archiviert.
analysis_copy=D/'analyze_format_check.py'
with analysis_copy.open('x') as h:h.write(Path(__file__).read_text())
source_zip=Path(execution['source_archive'])
assert hashlib.sha256(source_zip.read_bytes()).hexdigest()==execution['source_archive_sha256']
paths=[ROOT/'README.md',ROOT/'AGENTS.md',ROOT/'backend/config/fts_format_check_20261207.toml',ROOT/'backend/data/fts_format_check_20261207/questions.json',ROOT/'setup-checks/pytest-format-check-2026-12-07.xml']
paths+=list(D.glob('*'))+list(run.glob('*'))
paths=sorted(set(path for path in paths if path.is_file()))
entries=[(str(path.relative_to(ROOT)),path) for path in paths]+[('source-snapshot.zip',source_zip)]
# Ohne Schlüsselinhalte auszugeben auf versehentlich enthaltene Zugangsdaten prüfen.
pattern=rb'sk-or-v1-[A-Za-z0-9_-]{20,}|gh[pousr]_[A-Za-z0-9_]{25,}'
for name,path in entries:
 assert path.name!='.env'
 if path.suffix=='.zip':
  with zipfile.ZipFile(path) as z:
   assert all(not re.search(pattern,z.read(n)) for n in z.namelist())
 else:assert not re.search(pattern,path.read_bytes())
manifest={'recorded_at_utc':now,'plan_sha256':plan['plan_sha256'],'git_commit':chronology['git_commit_before_and_after'],
          'source_snapshot_captures_uncommitted_code':True,
          'files':[{'archive_path':name,'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'bytes':path.stat().st_size}for name,path in entries]}
mp=D/'ARCHIV_MANIFEST.json'
with mp.open('x') as h:h.write(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
entries.append((str(mp.relative_to(ROOT)),mp))
archive=Path('/Users/ervin2/Documents/ChatGPT/FTS/results/FTS_Formatcheck_2026-12-07.zip')
with zipfile.ZipFile(archive,'x',zipfile.ZIP_DEFLATED) as z:
 for name,path in entries:z.write(path,name)
with zipfile.ZipFile(archive) as z:
 assert z.testzip() is None
 for item in manifest['files']:assert hashlib.sha256(z.read(item['archive_path'])).hexdigest()==item['sha256']
print(json.dumps({'format_valid':summary['format_valid'],'confidence_valid':4,'controls_valid':4,'cost_usd_exact':str(exact_cost),'prompt_tokens':1108,'completion_tokens':81,'archive':str(archive),'archive_sha256':hashlib.sha256(archive.read_bytes()).hexdigest(),'larger_groups_pending':50,'secret_scan':'passed'},ensure_ascii=False))
