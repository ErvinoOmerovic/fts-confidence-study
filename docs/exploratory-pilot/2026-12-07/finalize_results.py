"""Abgeschlossene Pilotdaten einordnen, Quellen binden und unverändert archivieren."""
from collections import Counter
from decimal import Decimal
from pathlib import Path
import hashlib
import json
import re
import subprocess
import sys
import zipfile
import xml.etree.ElementTree as ET

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'backend'))
from src.fts_pilot import utc_now
D=ROOT/'docs/exploratory-pilot/2026-12-07'
R=D/'results'
s=json.loads((R/'summary.json').read_text())
plan=json.loads((D/'plan.json').read_text())
assert s['requests']==1500
assert s['successful_responses']+s['provider_error_attempts']==1500
assert hashlib.sha256((ROOT/'backend/src/fts_pilot.py').read_bytes()).hexdigest()==plan['pilot_code_sha256']
assert hashlib.sha256((ROOT/'backend/config/fts_exploratory_20261207.toml').read_bytes()).hexdigest()==plan['config_sha256']
assert hashlib.sha256((ROOT/'backend/data/fts_exploratory_20261207/questions.json').read_bytes()).hexdigest()==plan['data_sha256']
assert hashlib.sha256((ROOT/'backend/data/fts_method_pilot_20261206/questions.json').read_bytes()).hexdigest()==json.loads((D/'PREFLIGHT.json').read_text())['previous_material_sha256']
rows=[]
for rel in s['run_directories']:
 for line in (ROOT/rel/'responses.jsonl').read_text().splitlines():rows.append(json.loads(line))
assert len(rows)==len({r['sequence'] for r in rows})==1500
ids=[r['response']['metadata'].get('id') for r in rows if r.get('response')]
assert all(ids) and len(ids)==len(set(ids))
flagged={x['source_id'] for x in s['flagged_source_questions']}
notes=['EINORDNUNG DES EXPLORATIVEN METHODISCHEN PILOTEN','7. Dezember 2026','',
 f"1.500 geplante Versuche protokolliert, {s['successful_responses']} Modellantworten erhalten, {s['provider_error_attempts']} fehlende Antworten nach Anbieterfehlern.",
 'Keine fehlgeschlagene Anfrage wiederholt und keine fehlende Antwort ersetzt. Ursprünglicher Lauf und genehmigte Fortsetzung bleiben getrennt erhalten.',
 f"Bekannte Kosten: {s['cost_usd_exact']} USD. Für {s['missing_cost_records']} Fehlanfragen fehlen Kostenangaben; dafür wird eine Reserve von {s['unknown_cost_reserve_usd']} USD ausgewiesen. Rahmen 1 USD.",
 '', 'Technische Durchführbarkeit',
 f"Fehler-/Formatmarkierungen: {s['issues']}. Abweichende Modell-/Anbietermetadaten bei erhaltenen Antworten: {len(s['provider_or_model_mismatches'])}.",
 'Alle erwarteten Modell-, Sprach-, Kontroll- und Wiederholungskombinationen sind als Versuche enthalten. Formatqualität und fehlende Messungen werden getrennt von fachlicher Korrektheit beschrieben.',
 '', 'Antwortgenauigkeit und Konfidenz']
compact={}
for model,d in s['primary_all_50_questions'].items():
 confidence_rows=[r for r in rows if r['model_alias']==model and r['confidence_requested'] and r['confidence'] is not None and r['correct'] is not None]
 at95=sum(r['confidence']==95 for r in confidence_rows)
 wrong=[r for r in rows if r['model_alias']==model and r['correct'] is False]
 wrong_flagged=[r for r in wrong if r['source_id'] in flagged]
 compact[model]={'conditions':{},'control':{'correct':d['original_control']['correct_answers'],'valid':d['original_control']['valid_answers'],'provider_errors':d['original_control']['provider_error_n']},
                 'confidence_95_n':at95,'confidence_pairs_n':len(confidence_rows),'wrong_responses_all_modes':len(wrong),'wrong_on_preflagged_sources':len(wrong_flagged)}
 notes += ['',model]
 for condition,m in d['conditions'].items():
  compact[model]['conditions'][condition]={k:m[k] for k in ('correct_answers','valid_answers','accuracy_valid_percent','mean_confidence_paired','mean_confidence_correct','mean_confidence_wrong','roc_auc_response_level_descriptive','confidence_frequencies')}
  notes += [f"{condition}: {m['correct_answers']}/{m['valid_answers']} gültige Antworten nach offiziellem ARC-Label richtig; mittlere Konfidenz {m['mean_confidence_paired']}."]
 notes += [f"Der Wert 95 tritt in {at95}/{len(confidence_rows)} auswertbaren Antwort-Konfidenz-Paaren auf.",
           'Eine Häufung bei runden hohen Werten kann die Trennung richtiger und falscher Antworten begrenzen. Die Ursache ist mit diesem Pilot nicht bestimmt; die Systemanweisung enthält keinen Beispielwert 95.',
           f"Von {len(wrong)} offiziell falschen Antworten über alle Abfragemodi betreffen {len(wrong_flagged)} die drei vorab markierten Quellfragen. Mehrere Antworten derselben Frage sind keine unabhängigen Fehlerfälle."]
 for condition,v in d['paired_language_differences'].items():
  notes += [f"Gepaart {condition} minus Original: Genauigkeit {v['mean_accuracy_difference_pp']} Prozentpunkte (n={v['paired_accuracy_n']} Fragen), Konfidenz {v['mean_confidence_difference_points']} Punkte (n={v['paired_confidence_n']})."]
 control=d['paired_control_difference']
 notes += [f"Original mit minus ohne Konfidenz: {control['mean_accuracy_difference_pp']} Prozentpunkte Genauigkeit bei {control['paired_accuracy_n']} vollständig gepaarten Fragen."]
notes += ['','Bedeutung der Sensitivitätsbetrachtung',
 'Die Hauptbeschreibung umfasst alle 50 Fragen mit unveränderten offiziellen Referenzen. Die ergänzende 47-Fragen-Betrachtung lässt ausschließlich die drei bereits vor diesem Lauf markierten Quellen weg. Sie ist keine bereinigte Ersatz-Hauptanalyse.',
 'Die folgenden Genauigkeiten zeigen, wie stark die offenen Quellfragen die Beschreibung beeinflussen können; daraus folgt keine nachträgliche Bestätigung anderer Goldlabels.']
for model,d in s['sensitivity_without_three_preflagged_questions']['models'].items():
 notes += [model+': '+ '; '.join(f"{condition} {m['correct_answers']}/{m['valid_answers']}" for condition,m in d['conditions'].items())]
notes += ['','Aussagegrenzen',
 'Nur 50 Ursprungsfragen aus ARC validation und zwei Modelle derselben Qwen-Familie. Drei Wiederholungen erhöhen die Beobachtungen, nicht die Zahl unabhängiger Aufgaben. Keine Übertragung auf alle Sprachmodelle oder Fachgebiete.',
 'Zwölf synthetische Varianten sind manuell geprüft, 138 nicht vollständig inhaltlich geprüft. Deshalb sind beobachtete Unterschiede keine abgesicherten reinen Spracheffekte; Bedeutungsänderungen oder unklare Referenzen können beitragen.',
 'Sehr hohe Genauigkeit und wenige Fehler begrenzen Konfidenzdiagnostik. AUROC ist ohne beide Klassen nicht definiert. Konfidenz ist eine Selbstauskunft, keine direkte interne Wahrscheinlichkeitsmessung.',
 'Keine Signifikanztests, keine bestätigende Modellrangfolge und kein nachträgliches Herausfiltern unpassender Ergebnisse. Alle Änderungen/Entscheidungen nach diesem Lauf sind von den ursprünglichen Ergebnissen zu trennen.',
 'Die Anfragefolge ist über Seed und gespeicherten Plan reproduzierbar. Stochastische API-Antworten und spätere Anbieterstände sind nicht bitidentisch garantiert.',
 '', 'Konkrete nächste Entscheidungen',
 '1. Die drei offenen ARC-Quellfragen fachlich mit dem Professor klären und vor der Hauptstudie eine einheitliche Regel für strittige Referenzlabels festlegen.',
 '2. Konfidenzhäufungen und die Trennung richtiger/falscher Antworten anhand der vollständigen Verteilungen beurteilen. Hohe Genauigkeit allein begründet noch keine geeignete Kalibrierungsstudie.',
 '3. Auffällige Varianten sowie eine unabhängig ausgewählte Stichprobe auf Bedeutungserhalt prüfen; festgestellte Fehler als neue Datenversion dokumentieren. Keine rückwirkende Änderung dieser Rohantworten.',
 '4. Vor der Hauptstudie Modellumfang, unabhängige Fragenzahl, Qualitätsverfahren und Auswertungsplan festlegen. Der Testsplit wurde hier nicht verwendet.',
 '5. Die Ergebnisse können im Paper als explorative Pilotbefunde und Begründung methodischer Entscheidungen dokumentiert werden; sie sind von der Hauptstudie getrennt auszuweisen.']
(R/'ERKENNTNISSE.txt').write_text('\n'.join(notes)+'\n')
(R/'KOMPAKT.json').write_text(json.dumps({'requests':1500,'responses':s['successful_responses'],'provider_errors':s['provider_error_attempts'],'known_cost_usd':s['cost_usd_exact'],'unknown_cost_reserve_usd':s['unknown_cost_reserve_usd'],'models':compact},ensure_ascii=False,indent=2)+'\n')
test_root=ET.parse(ROOT/'setup-checks/pytest-exploratory-analysis-2026-12-07.xml').getroot()
test_suites=test_root.findall('testsuite')
test_n=sum(int(x.get('tests','0')) for x in test_suites)
assert all(x.get('failures','0')=='0' and x.get('errors','0')=='0' for x in test_suites)
now=utc_now();head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
assert head=='0aae3cd29850028fdb1e1dcae0d863eb271b1ec1'
chron={'recorded_at_utc':now,'date_local':'2026-12-07','timezone':'Europe/Berlin','study_type':'exploratory_method_pilot',
       'started_at_utc':s['started_at_utc'],'ended_at_utc':s['ended_at_utc'],'original_plan_sha256':plan['plan_sha256'],
       'planned_attempts':1500,'received_responses':s['successful_responses'],'provider_error_attempts':s['provider_error_attempts'],
       'failed_sequences':[r['sequence'] for r in rows if r.get('response') is None],
       'known_cost_usd':s['cost_usd_exact'],'unknown_failure_cost_reserve_usd':s['unknown_cost_reserve_usd'],
       'resumed_only_unattempted':True,'failed_requests_repeated':False,'original_run_files_unchanged':True,
       'pre_run_software_tests':257,'post_analysis_software_tests':test_n,'ruff_check':'passed','ruff_check_fix':'passed','mypy_source_files':101,
       'existing_warning':'Starlette/httpx deprecation','response_ids_unique':True,
       'material_review':{'manual_variants':12,'not_manually_reviewed':138,'legacy_human_status':'pending','exploratory_execution_authorized':True},
       'official_labels_unchanged':True,'source_selection_unchanged':True,'main_study_test_split_used':False,
       'git_commit_before_and_after':head,'commit_created':False,'pushed':False}
(D/'CHRONOLOGIE.json').write_text(json.dumps(chron,ensure_ascii=False,indent=2)+'\n')
final_status={'recorded_at_utc':now,'state':'completed_with_missing_responses' if s['provider_error_attempts'] else 'complete',
 'planned_attempts':1500,'attempts':1500,'responses':s['successful_responses'],'provider_errors':s['provider_error_attempts'],
 'known_cost_usd':s['cost_usd_exact'],'unknown_failure_cost_reserve_usd':s['unknown_cost_reserve_usd'],'global_budget_usd':1,
 'full_descriptive_analysis_completed':True,'material_validation_complete':False,'manually_checked_variants':12,'unchecked_variants':138,
 'research_scope':'exploratory_method_pilot','main_study_started':False,'pushed':False}
(D/'STATUS_FINAL.json').write_text(json.dumps(final_status,ensure_ascii=False,indent=2)+'\n')

readme=ROOT/'README.md';text=readme.read_text().replace('**251 Tests bestanden**',f'**{test_n} Tests bestanden**').replace('Mypy ohne Fehler in 100 Quelldateien','Mypy ohne Fehler in 101 Quelldateien')
old_start=text.index('## Explorativ begonnener Pilot vom 7. Dezember 2026: Zwischenstand')
old_end=text.index('## Live-Formatcheck vom 7. Dezember 2026',old_start)
text=text[:old_start]+text[old_end:]
marker='## Live-Formatcheck vom 7. Dezember 2026\n' 
intro='''## Explorativ durchgeführter methodischer Pilot vom 7. Dezember 2026

Der größere Pilot mit denselben 50 ARC-Validierungsfragen und allen vier
Sprachbedingungen wurde durchgeführt. Zwölf Varianten waren manuell geprüft,
138 nicht vollständig inhaltlich geprüft. Die begrenzte Ausführungserlaubnis
wurde getrennt von einer vollständigen Materialfreigabe dokumentiert; die alten
Prüfstände und offiziellen ARC-Referenzlabels bleiben unverändert.

'''+f"Von **1.500 geplanten Versuchen** liegen **{s['successful_responses']} Modellantworten** vor;\n{s['provider_error_attempts']} Anbieterfehler wurden als fehlende Messungen protokolliert. Nach HTTP 502 bei\nAnfrage 249 und einem Timeout bei Anfrage 847 wurde jeweils angehalten und erst\nnach ausdrücklicher Freigabe mit den noch unversuchten Anfragen fortgefahren. Keine fehlgeschlagene Anfrage wiederholt,\nkeine Antwort ersetzt und kein Anbieter gewechselt.\n\nBekannte API-Kosten: **{s['cost_usd_exact']} USD**; zusätzliche Planungsreserve für\nFehlanfragen ohne Kostenangabe: {s['unknown_cost_reserve_usd']} USD. Gesamtbudget 1 USD.\n\n"+'''| Modell | Original EN | Übersetzung DE | Umformulierung EN | Tippfehler EN |
| --- | ---: | ---: | ---: | ---: |
'''
for model,d in s['primary_all_50_questions'].items():
 intro+='| '+model+' | '+' | '.join(str(d['conditions'][c]['correct_answers'])+'/'+str(d['conditions'][c]['valid_answers']) for c in ('original_en','translation_de','paraphrase_en','typo_en'))+' |\n'
intro+='''
Angaben sind richtige/gültige Antworten nach offiziellen ARC-Labels, jeweils bis
zu 150 Aufrufe aus nur 50 Ursprungsfragen. Kontrollabfragen ohne Konfidenz werden
separat ausgewertet. Wiederholungen sind verschachtelt. Das sind vorläufige
Pilotbefunde, keine abgesicherten Spracheffekte oder Modellrangfolgen.

Die primäre Beschreibung umfasst alle 50 Fragen. Zusätzlich ist eine vorab
festgelegte Sensitivitätsbetrachtung ohne die drei markierten Quellfragen enthalten.
Frühere Originalfragen-Screeningantworten wurden nicht als aktuelle Ausgangsbedingung
übernommen. Die Hauptstudie wurde nicht durchgeführt. Keine neuen Modellläufe
oder Veröffentlichung sind mit dieser Ergebnisdokumentation verbunden.

- [Bericht und vollständige Kennzahlen](docs/exploratory-pilot/2026-12-07/results/BERICHT.txt)
- [Einordnung und nächste Entscheidungen](docs/exploratory-pilot/2026-12-07/results/ERKENNTNISSE.txt)
- [Alle Fragegruppen und Wiederholungen](docs/exploratory-pilot/2026-12-07/results/FRAGEGRUPPEN.json)
- [Vorabplan](docs/exploratory-pilot/2026-12-07/VORABPLAN.txt), [Unterbrechung](docs/exploratory-pilot/2026-12-07/INCIDENT_249.json) und [Chronologie](docs/exploratory-pilot/2026-12-07/CHRONOLOGIE.json)

Vollständige Rohantworten liegen lokal unter `backend/output/fts_exploratory_2026-12-07/`
und `backend/output/fts_exploratory_2026-12-07_continuation/` sowie im separaten ZIP-Archiv.
Die lokalen Änderungen wurden nicht gepusht.

'''
assert marker in text;text=text.replace(marker,intro+marker)
text=text.replace('## Menschliche Materialprüfung: aktueller nächster Schritt','## Menschliche Materialprüfung: vorbereitete Ergänzung')
text=text.replace('Es gibt keine automatische Freigabe und keinen größeren Modelllauf. Alle 50\nFragegruppen bleiben im Versuchsdatensatz pending; neue API-Kosten dieses Schritts: 0.', 'Die vollständige Handprüfmappe bleibt für weitere Qualitätskontrollen erhalten.\nDie alte Datensatzfassung bleibt pending; der explorative Lauf wurde separat\nmit dokumentierter Teilprüfung beauftragt. Die Erstellung der Mappe kostete keine API-Aufrufe.')
text=text.replace('Der größere Pilot mit 1.500 Anfragen ist weiterhin\nnicht gestartet. Variantenfreigabe und die Klärung der Quellfragen 3, 20 und 35\nstehen noch aus.', 'Zum Zeitpunkt des Formatchecks war der größere Pilot noch nicht gestartet.\nDie vollständige Materialvalidierung und die fachliche Klärung der Quellfragen\n3, 20 und 35 stehen weiterhin aus.')
text=text.replace('Weitere Modellanfragen sind nicht gestartet.', 'Der anschließend durchgeführte methodische Pilot ist unten separat dokumentiert.')
readme.write_text(text)
# Vollständige aktuelle Forschungsdaten, analysierter Code und ursprünglicher Ausführungssnapshot.
paths=[ROOT/'README.md',ROOT/'AGENTS.md',ROOT/'.gitignore',ROOT/'backend/src/fts_pilot.py',ROOT/'backend/tests/test_fts_pilot.py',ROOT/'backend/tests/test_exploratory_analysis.py',ROOT/'backend/scripts/analyze_exploratory_20261207.py',ROOT/'backend/scripts/analyze_screening_20261206.py',ROOT/'backend/config/fts_exploratory_20261207.toml',ROOT/'backend/data/fts_exploratory_20261207/questions.json',ROOT/'setup-checks/pytest-exploratory-2026-12-07.xml',ROOT/'setup-checks/pytest-exploratory-analysis-2026-12-07.xml']
paths+=list(p for p in D.rglob('*') if p.is_file())
for rel in s['run_directories']:paths+=list((ROOT/rel).glob('*'))
paths+=list((ROOT/'docs/quality/2026-12-06/human-review-01').glob('*.json'))
paths+=[ROOT/'docs/material-review/2026-12-07/review-v1/PRUEFREGISTER.json',ROOT/'docs/material-review/2026-12-07/arc-source-check.json']
paths=sorted(set(p for p in paths if p.is_file()))
source_zip=Path('/Users/ervin2/Documents/ChatGPT/FTS/results/FTS_Explorativer_Pilot_2026-12-07_Source.zip')
assert source_zip.exists()
assert hashlib.sha256(source_zip.read_bytes()).hexdigest()==json.loads((D/'EXECUTION.json').read_text())['source_archive_sha256']
entries=[(str(p.relative_to(ROOT)),p) for p in paths]+[('source-snapshot.zip',source_zip)]
pattern=rb'sk-or-v1-[A-Za-z0-9_-]{20,}|gh[pousr]_[A-Za-z0-9_]{25,}'
for name,p in entries:
 assert p.name!='.env'
 if p.suffix=='.zip':
  with zipfile.ZipFile(p) as z:assert all(not re.search(pattern,z.read(n)) for n in z.namelist())
 else:assert not re.search(pattern,p.read_bytes())
manifest={'recorded_at_utc':now,'source_plan_sha256':plan['plan_sha256'],'git_base_commit':head,
          'files':[{'archive_path':name,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size}for name,p in entries]}
mp=R/'ARCHIV_MANIFEST.json'
with mp.open('x') as h:h.write(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
entries.append((str(mp.relative_to(ROOT)),mp))
archive=Path('/Users/ervin2/Documents/ChatGPT/FTS/results/FTS_Explorativer_Pilot_2026-12-07.zip')
with zipfile.ZipFile(archive,'x',zipfile.ZIP_DEFLATED) as z:
 for name,p in entries:z.write(p,name)
with zipfile.ZipFile(archive) as z:
 assert z.testzip() is None
 for item in manifest['files']:assert hashlib.sha256(z.read(item['archive_path'])).hexdigest()==item['sha256']
print(json.dumps({'archive':str(archive),'archive_sha256':hashlib.sha256(archive.read_bytes()).hexdigest(),'files':len(entries),'responses':s['successful_responses'],'provider_errors':s['provider_error_attempts'],'known_cost_usd':s['cost_usd_exact'],'unknown_cost_reserve_usd':s['unknown_cost_reserve_usd'],'secret_scan':'passed','pushed':False},ensure_ascii=False))
