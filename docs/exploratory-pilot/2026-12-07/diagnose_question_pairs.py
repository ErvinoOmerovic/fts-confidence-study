"""Nachträgliche Prüfliste aller beobachteten Antwortänderungen, ohne Datenausschluss."""
from pathlib import Path
import json
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parents[3]
R=ROOT/'docs/exploratory-pilot/2026-12-07/results'
s=json.loads((R/'summary.json').read_text())
items={i['source_id']:i for i in json.loads((R/'FRAGEGRUPPEN.json').read_text())}
entries=[]
for model,data in s['primary_all_50_questions'].items():
 for condition,result in data['paired_language_differences'].items():
  for paired in result['per_question']:
   delta=paired['accuracy_difference_pp']
   if delta is None or delta==0:continue
   item=items[paired['source_id']]
   entries.append({'model_alias':model,'condition':condition,'source_id':paired['source_id'],'review_number':item['review_number'],
      'accuracy_difference_pp':delta,'direction':'higher' if delta>0 else 'lower',
      'original_question':item['original_question'],'original_options':item['original_options'],'variant':item['variants'][condition],
      'official_reference_answer':item['official_answer'],'original_answers':paired['baseline_answers'],'variant_answers':paired['changed_answers'],
      'variant_material_review':item['variant_review'][condition],'source_review_flags':item['review_flags'],
      'interpretation':'Post-run diagnostic selection, not independent material validation or evidence of cause. No exclusion or correction applied.'})
report={'recorded_at_utc':datetime.now(timezone.utc).isoformat(),'selection':'All model-condition-question pairs with a nonzero paired accuracy difference; both directions included.',
        'based_on':'Fixed primary all-50 analysis','entries':entries,'independent_review_completed':False,'dataset_changed':False}
with (R/'AUFFAELLIGE_FRAGEPAARE.json').open('x') as h:h.write(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
lines=['DIAGNOSTISCHE PRÜFLISTE NACH DEM PILOTEN','',
 'Alle gepaarten Frage-Bedingungs-Kombinationen mit höherer oder niedrigerer Genauigkeit sind enthalten. Auswahl erst nach dem Lauf anhand der Ergebnisse; keine unabhängige Bestätigung oder Ursache festgestellt. Keine Frage ausgeschlossen oder geändert.','',
 'Besonders sichtbar beim kleineren Modell: Die zusätzlichen offiziell falschen Antworten in der deutschen Bedingung verteilen sich auf drei Ursprungsfragen, nicht acht unabhängige Fälle. Die Übersetzungen dieser drei Fälle sind noch nicht unabhängig vollständig geprüft.']
for e in entries:
 lines += ['',f"{e['model_alias']} · {e['condition']} · Frage {e['review_number']} ({e['source_id']})",f"Originalantworten: {e['original_answers']}; Variantenantworten: {e['variant_answers']}; Differenz der Fragegenauigkeit: {e['accuracy_difference_pp']:.2f} Prozentpunkte.",
           'Aufgabe: '+e['original_question'],'Variante: '+e['variant']['question'],
           'Materialprüfung: '+e['variant_material_review']['status']]
lines += ['','Nächste Verwendung: Diese Fälle fachlich und sprachlich prüfen, ohne die aktuellen Rohantworten oder Ergebnisse nachträglich umzuschreiben. Eine unabhängige Stichprobe unauffälliger Fälle ergänzt die gezielte Diagnose. Aus einer strukturierten Antwort ohne Begründung lässt sich die Ursache eines Modellwechsels nicht direkt ableiten.']
with (R/'PRUEFHINWEISE_NACH_PILOT.txt').open('x') as h:h.write('\n'.join(lines)+'\n')
print(json.dumps({'diagnostic_pairs':len(entries),'directions':{v:sum(e['direction']==v for e in entries) for v in ('higher','lower')},'dataset_changed':False}))
