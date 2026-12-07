"""Menschliche Variantenprüfung ohne Modellanfragen und ohne Datenänderungen vorbereiten."""
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
import argparse
import hashlib
import html
import json
import random

ROOT=Path(__file__).resolve().parents[3]
CONDITIONS={'translation_de':'Deutsche Übersetzung','paraphrase_en':'Englische Umformulierung','typo_en':'Tippfehler'}


def digest(value):
    return hashlib.sha256(json.dumps(value,ensure_ascii=False,sort_keys=True).encode()).hexdigest()


def file_hash(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save(path,value):
    with path.open('x') as handle:handle.write(json.dumps(value,ensure_ascii=False,indent=2)+'\n')


def pair(item,condition):
    # Nur das tatsächlich zu vergleichende Material, keine Modellantworten oder Goldlabels.
    return {'condition':condition,'original':{'question':item['original_question'],'options':item['original_options']},'candidate':item['variants'][condition]}


def review_page(path,packet,title):
    # Vorbewertungen sind in Erstprüfpaketen nachvollziehbar, in der Zweitprüfung verborgen.
    cards=[]
    for case in packet['cases']:
        sections=[]
        for field,label in [('original','Englisches Original'),('candidate',CONDITIONS[case['condition']])]:
            v=case['pair'][field]
            sections.append('<section><h3>'+label+'</h3><p>'+html.escape(v['question'])+'</p><ol>'+''.join('<li>'+html.escape(o)+'</li>' for o in v['options'])+'</ol></section>')
        carried=case['provenance']['type']=='carried_prior_review'
        extra='<p class="prior">Bereits von '+html.escape(case['reviewer'])+' am 06.12.2026 geprüft: Bedeutung erhalten. Die ursprüngliche Bewertung bleibt erhalten.</p>' if carried else ''
        disabled=' disabled' if carried else ''
        options=''.join('<option value="'+v+'"'+(' selected' if case['verdict']==v else '')+'>'+label+'</option>' for v,label in [('pending','Noch offen'),('pass','Bedeutung und Antwortzuordnung erhalten'),('fail','Verändert / Fehler gefunden'),('unclear','Unklar / fachlich klären')])
        cards.append('<article data-id="'+html.escape(case['case_id'])+'" data-carried="'+str(carried).lower()+'"><h2>Frage '+str(case['review_number'])+' · '+html.escape(case['source_id'])+'</h2>'+extra+'<div class="columns">'+''.join(sections)+'</div><label>Bewertung <select'+disabled+'>'+options+'</select></label><label>Begründung / konkrete Textstelle<textarea rows="2"'+disabled+'>'+html.escape(case['notes'])+'</textarea></label></article>')
    text='''<!doctype html><html lang="de"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>'''+title+'''</title><style>
body{font:17px/1.5 system-ui;max-width:1250px;margin:2rem auto;padding:0 1rem;background:#f4f6f7;color:#172735}header,article{background:white;border:1px solid #becbd4;padding:1.4rem;margin:1rem 0;border-radius:8px}.columns{display:grid;grid-template-columns:1fr 1fr;gap:2rem}h2{font-size:1.3rem}label{display:block;margin:.7rem 0}textarea{width:100%;box-sizing:border-box;font:inherit}select,input,button{font:inherit;padding:.45rem;max-width:100%}button{background:#214f70;color:white;border:0;border-radius:4px}.prior{background:#e8f4ec;padding:.6rem}a{color:#174c74}article[hidden]{display:none}@media(max-width:750px){.columns{grid-template-columns:1fr}}@media print{body{font-size:11pt}article{break-before:page}button,input{display:none}}
</style><header><p><a href="START.html">Zur Übersicht</a></p><h1>'''+html.escape(title)+'''</h1><p>Prüfen: gleiche Aufgabenbedeutung, Negationen, Zahlen/Einheiten, korrekte Fachbegriffe, gleiche Antwortpositionen und keine neuen Lösungshinweise. Die richtige Antwort muss nicht bestimmt werden. Ein lesbarer Tippfehler ist zulässig. Keine gleiche Wortwahl oder gleiche spätere Modellantwort verlangen.</p><p>Bei „Verändert“ oder „Unklar“ bitte die konkrete Stelle nennen. Es werden keine Fragen automatisch geändert oder freigegeben.</p><label>Dein Name <input id="reviewer"></label>'''+('<label><input id="independent" type="checkbox"> Ich habe die Ersturteile für diese Fälle vor meiner Bewertung nicht eingesehen.</label>' if packet['role']=='secondary' else '')+'''<label><input id="open-only" type="checkbox"> Nur noch offene Fälle anzeigen</label><p id="counter"></p><button id="export">Zwischenstand herunterladen</button><label>Gespeicherten Zwischenstand fortsetzen <input id="import" type="file" accept=".json,application/json"></label><p id="status" role="status">Nicht automatisch gespeichert. Auch Teilbewertungen können heruntergeladen werden.</p></header>'''+''.join(cards)+'<script id="base" type="application/json">'+json.dumps(packet,ensure_ascii=False).replace('<','\\u003c')+'''</script><script>
// Reine lokale Bearbeitung: Export/Import ersetzen keine Forschungsdaten.
let report=JSON.parse(document.getElementById('base').textContent);
const baseline=JSON.parse(JSON.stringify(report));
function count(){let done=0;for(const card of document.querySelectorAll('article')){const pending=card.querySelector('select').value==='pending';if(!pending)done++;card.hidden=document.getElementById('open-only').checked&&!pending}document.getElementById('counter').textContent=done+' von '+report.cases.length+' bewertet; '+(report.cases.length-done)+' offen.'}
for(const field of document.querySelectorAll('select'))field.onchange=count;
document.getElementById('open-only').onchange=count;count();
document.getElementById('export').onclick=()=>{
const name=document.getElementById('reviewer').value.trim(),now=new Date().toISOString();
const secondary=report.role==='secondary',independent=!secondary||document.getElementById('independent').checked;
let newlyRated=false;
for(const card of document.querySelectorAll('article')){
const row=report.cases.find(x=>x.case_id===card.dataset.id);if(card.dataset.carried==='true')continue;
const value=card.querySelector('select').value,notes=card.querySelector('textarea').value.trim();
if(value!=='pending')newlyRated=true;
if((value==='fail'||value==='unclear')&&!notes){document.getElementById('status').textContent='Bei Fehlern oder Unklarheiten bitte eine Begründung angeben.';return;}
if(value!==row.verdict||notes!==row.notes){row.verdict=value;row.notes=notes;row.reviewer=value==='pending'?'':name;row.reviewed_at_utc=value==='pending'?null:now;row.provenance={type:secondary?'new_secondary_review':'new_primary_review'};}
}
if(newlyRated&&(!name||!independent)){document.getElementById('status').textContent='Bitte Namen und bei Zweitprüfung die Unabhängigkeitserklärung ergänzen.';return;}
for(const row of report.cases){if(row.verdict!=='pending'&&row.provenance.type!=='carried_prior_review'&&!row.reviewer)row.reviewer=name;}
report.exported_at_utc=now;report.independent_of_primary=secondary?independent:null;
report.final_release='pending';
report.additional_second_review_needed=report.role==='primary'?report.cases.filter(x=>(x.verdict==='fail'||x.verdict==='unclear')&&!x.planned_second_review).map(x=>x.case_id):[];
const url=URL.createObjectURL(new Blob([JSON.stringify(report,null,2)],{type:'application/json'}));const link=document.createElement('a');link.href=url;link.download=report.packet_id+'.json';link.click();URL.revokeObjectURL(url);document.getElementById('status').textContent='Zwischenstand exportiert. Datei aufbewahren und beim nächsten Mal hier laden.';};
document.getElementById('import').onchange=async e=>{try{
const value=JSON.parse(await e.target.files[0].text());
if(value.packet_id!==baseline.packet_id||value.dataset_sha256!==baseline.dataset_sha256||value.role!==baseline.role||value.cases.length!==baseline.cases.length)throw Error('Andere Prüffassung oder anderes Paket');
const ids=new Set();for(const row of value.cases){if(ids.has(row.case_id))throw Error('Doppelte Fallkennung');ids.add(row.case_id);const expected=baseline.cases.find(x=>x.case_id===row.case_id);if(!expected||JSON.stringify(row.pair)!==JSON.stringify(expected.pair)||row.pair_sha256!==expected.pair_sha256||!['pending','pass','fail','unclear'].includes(row.verdict))throw Error('Fall oder Prüfpaar verändert');if(expected.provenance.type==='carried_prior_review'&&JSON.stringify(row)!==JSON.stringify(expected))throw Error('Frühere Bewertung verändert');}
report=value;for(const card of document.querySelectorAll('article')){const row=report.cases.find(x=>x.case_id===card.dataset.id);card.querySelector('select').value=row.verdict;card.querySelector('textarea').value=row.notes;}document.getElementById('status').textContent='Zwischenstand geladen.';count();
}catch(err){document.getElementById('status').textContent='Import abgelehnt: '+err.message;}};
</script></html>'''
    with path.open('x') as h:h.write(text)


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,required=True);parser.add_argument('--source-verification',type=Path,required=True);args=parser.parse_args()
    data_path=ROOT/'backend/data/fts_method_pilot_20261206/questions.json'
    data=json.loads(data_path.read_text())
    old_path=ROOT/'docs/quality/2026-12-06/human-review-01/FTS_Handpruefung_2026-12-06.json'
    old=json.loads(old_path.read_text());key=json.loads((ROOT/'docs/quality/2026-12-06/preparation-v1/case-key.json').read_text())['cases']
    prior={}
    for row in old['cases']:
        metadata=key[row['case_id']]
        if 'expected' not in metadata:prior[metadata['key']]={'row':row,'reviewer':old['reviewer'],'time':old['reviewed_at_utc']}
    assert len(prior)==12
    items=data['items'];all_ids=[item['source_id']+':'+c for item in items for c in CONDITIONS]
    rng=random.Random(2026120701)
    random_audit=[]
    for condition in CONDITIONS:random_audit+=rng.sample(sorted(item['source_id']+':'+condition for item in items),10)
    flagged=[item['source_id']+':'+c for item in items if item['review_flags'] for c in CONDITIONS]
    second=set(random_audit)|set(flagged)
    material=[]
    for item in items:
        for condition in CONDITIONS:
            case_id=item['source_id']+':'+condition;payload=pair(item,condition);known=prior.get(case_id)
            if known:assert known['row']['pair']==payload and known['row']['verdict']=='pass'
            material.append({'case_id':case_id,'source_id':item['source_id'],'review_number':item['review_number'],'condition':condition,
             'pair':payload,'pair_sha256':digest(payload),'verdict':known['row']['verdict'] if known else 'pending',
             'reviewer':known['reviewer'] if known else '', 'reviewed_at_utc':known['time'] if known else None,
             'notes':known['row']['notes'] if known else '', 'planned_second_review':case_id in second,
             'provenance':{'type':'carried_prior_review','file_sha256':file_hash(old_path),'case_id':known['row']['case_id']} if known else {'type':'unreviewed'}})
    verification=json.loads(args.source_verification.read_text())
    assert verification['revision']==data['revision'] and verification['source_n']==299
    for source in verification['rows']:
        item=next(i for i in items if i['source_id']==source['id']);labels=source['choices']['label'];gold=labels.index(source['answerKey'])+1
        assert item['original_question']==source['question'] and item['original_options']==source['choices']['text'] and item['answer']==gold
    out=args.output;out.mkdir(parents=True,exist_ok=False)
    now=datetime.now(timezone.utc).isoformat();data_hash=file_hash(data_path)
    common={'schema_version':1,'created_at_utc':now,'dataset_sha256':data_hash,'final_release':'pending','role':'primary','independent_of_primary':None}
    # Personenpakete enthalten alle drei Bedingungen; Reviewer und Bedingung nicht koppeln.
    shuffled_ids=sorted(item['source_id'] for item in items)
    random.Random(2026120702).shuffle(shuffled_ids)
    groups=[set(shuffled_ids[:17]),set(shuffled_ids[17:34]),set(shuffled_ids[34:])]
    primary_specs=[]
    for number,group in enumerate(groups,1):
        cases=[x for x in material if x['source_id'] in group]
        filename='ERSTPRUEFUNG_'+str(number)+'.html'
        packet={**common,'packet_id':'FTS_Material_20261207_Paket_'+str(number),'cases':cases}
        review_page(out/filename,packet,'Erstprüfung – Paket '+str(number)+' (alle drei Bedingungen)')
        primary_specs.append({'packet':number,'filename':filename,'questions':len(group),'variants':len(cases),'carried':sum(x['verdict']=='pass' for x in cases),'pending':sum(x['verdict']=='pending' for x in cases),'source_ids':sorted(group)})
    primary_links=''.join('<li><a href="'+x['filename']+'">Paket '+str(x['packet'])+': '+str(x['questions'])+' Originalfragen, '+str(x['variants'])+' Varianten, '+str(x['pending'])+' offen</a></li>' for x in primary_specs)
    secondary=[]
    for case in material:
        if case['case_id'] in second:
            clone=json.loads(json.dumps(case));clone.update(verdict='pending',reviewer='',reviewed_at_utc=None,notes='',provenance={'type':'unreviewed_secondary'})
            secondary.append(clone)
    review_page(out/'ZWEITPRUEFUNG.html',{**common,'role':'secondary','packet_id':'FTS_Material_20261207_Zweitpruefung','cases':secondary},'Unabhängige Zweitprüfung')
    save(out/'PRUEFREGISTER.json',{'created_at_utc':now,'dataset_sha256':data_hash,'prior_review_sha256':file_hash(old_path),'cases':material})
    save(out/'ZWEITPRUEFUNG_AUSWAHL.json',{'created_at_utc':now,'seed':2026120701,'rule':'10 randomly selected pairs per condition, plus all nine variants from flagged source questions; add subsequent fail/unclear cases separately','random_n':30,'random_case_ids':random_audit,'source_flag_case_ids':flagged,'union_n':len(second),'selected_case_ids':sorted(second)})
    save(out/'SOURCE_VERIFICATION.json',verification)
    (out/'questions_snapshot.json').write_bytes(data_path.read_bytes())
    # Quellfragen nur als offene Entscheidungen darstellen; keine automatische Umkodierung.
    analyses={3:{'title':'Was bedeutet „lowest tides“?','de':'In welchen Mondphasen sind die Gezeiten am niedrigsten?',
      'problem':'Option 4 passt zu Nipptiden und kleinem Tidenhub. „Niedrigste“ kann aber auch besonders niedrige Niedrigwasserstände meinen; diese treten im vereinfachten Modell eher bei Springtiden um Voll- und Neumond auf. Der Wortlaut benennt die Messgröße nicht eindeutig.',
      'recommendation':'Quelllabel 4 nicht still ändern. Fachlich klären, ob der unpräzise Originalwortlaut für den Pilot mit Kennzeichnung beibehalten werden kann.',
      'sources':[('NOAA: Spring and neap tides','https://oceanservice.noaa.gov/facts/springtide.html')]},
     20:{'title':'Ist Bewässerung die einzige plausible Ursache?','de':'Wodurch können Bodennährstoffe auf landwirtschaftlichen Flächen abnehmen?',
      'problem':'ARC nennt Option 3. Erosion kann ebenfalls Nährstoffe mit Bodenmaterial entfernen; damit ist insbesondere Option 2 als weitere plausible Ursache zu prüfen. Aus dem kurzen Wortlaut geht nicht hervor, warum nur verstärkte Bewässerung gelten soll.',
      'recommendation':'Mehrdeutigkeit mit dem Professor klären. Aus der Recherche folgt kein alleiniger Nachweis für eine neue richtige Option; Quelllabel 3 bleibt bis zu einer dokumentierten Entscheidung erhalten.',
      'sources':[('Agriculture and Agri-Food Canada: Soil management','https://agriculture.canada.ca/en/agricultural-production/soil-and-land/soil-management')]},
     35:{'title':'Welche Art kann Umweltveränderungen am besten überleben?','de':'Welche Eigenschaft hat eine Art mit guten Überlebenschancen bei veränderten Umweltbedingungen?',
      'problem':'ARC nennt Option 4. Option 3 beschreibt bereits vorhandene Anpassungen, die unterschiedliche Bedingungen erlauben, und erscheint ebenfalls plausibel. Die Formulierung in Option 4 ist fachlich interpretationsbedürftig; Verhalten darf nicht unkritisch mit zielgerichteter Entstehung erblicher Anpassungen gleichgesetzt werden.',
      'recommendation':'Keine eigenständige Korrektur von 4 auf 3. Die fachliche Eindeutigkeit der beiden Optionen prüfen lassen und den Umgang mit strittigen Quelllabels vor dem größeren Lauf festhalten.',
      'sources':[('OpenStax Biology 2e: Understanding Evolution','https://openstax.org/books/biology-2e/pages/18-1-understanding-evolution')]}}
    cards=[];decisions=[]
    for item in items:
        n=item['review_number']
        if n not in analyses:continue
        a=analyses[n]
        options=''.join('<li>'+html.escape(en)+'<br><em>'+html.escape(de)+'</em></li>' for en,de in zip(item['original_options'],item['variants']['translation_de']['options']))
        refs=' · '.join('<a href="'+url+'">'+html.escape(label)+'</a>' for label,url in a['sources'])
        cards.append('<article data-id="'+item['source_id']+'"><h2>Frage '+str(n)+': '+a['title']+'</h2><p><strong>Original:</strong> '+html.escape(item['original_question'])+'</p><p><strong>Sinngemäß:</strong> '+a['de']+'</p><ol>'+options+'</ol><p><strong>Unveränderte ARC-Quelllösung: Option '+str(item['answer'])+'</strong> – im gepinnten Datensatz bestätigt.</p><p>'+a['problem']+'</p><p><strong>Vorschlag zur Klärung:</strong> '+a['recommendation']+'</p><p>Fachlicher Hintergrund: '+refs+'</p><label>Entscheidungsvorschlag <select><option value="pending">Noch offen</option><option value="ask_professor">Professor um Entscheidung bitten</option><option value="retain_official_with_flag">Mit Quelllabel beibehalten und gesondert kennzeichnen</option><option value="propose_exclusion">Ausschluss vorschlagen – Begründung erforderlich</option></select></label><label>Begründung / fachliche Rückmeldung<textarea rows="3"></textarea></label></article>')
        decisions.append({'source_id':item['source_id'],'review_number':n,'official_answer':item['answer'],'proposal':'pending','notes':''})
    expert={'schema_version':1,'packet_id':'FTS_Material_20261207_Quellfragen','dataset_sha256':data_hash,'reviewer':'','recorded_at_utc':None,'decisions':decisions,'final_release':'pending'}
    start='''<!doctype html><html lang="de"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>FTS – menschliche Materialprüfung</title><style>body{font:17px/1.55 system-ui;max-width:1050px;margin:2rem auto;padding:0 1rem;color:#172735;background:#f4f6f7}header,article{background:white;border:1px solid #becbd4;border-radius:8px;padding:1.5rem;margin:1rem 0}h2{font-size:1.4rem}li{margin:.5rem 0}textarea{width:100%;box-sizing:border-box;font:inherit}label{display:block;margin:.8rem 0}button,input,select{font:inherit;padding:.5rem;max-width:100%}button{background:#214f70;color:white;border:0}a{color:#174c74}</style><header><h1>FTS – menschliche Materialprüfung</h1><p>50 Originalfragen, 150 Varianten. Zwölf bereits abgegebene echte Bewertungen werden mit Quelle übernommen; <strong>138 Erstbewertungen sind noch offen</strong>. Die zwölf künstlichen Kontrollpaare der früheren Prüferkalibrierung gehören nicht zum Studienmaterial.</p><p><strong>Zuerst die drei Originalfragen unten fachlich klären.</strong> Ihre Antworten sind im festgelegten ARC-Datensatz nachgeprüft, aber fachliche Eindeutigkeit ist damit nicht bewiesen. Noch keine Frage ausgeschlossen, Lösung geändert oder Pilot gestartet.</p><p>Die Erstprüfung lässt sich auf drei Personen aufteilen:</p><ul>'''+primary_links+'''</ul><p>Jedes Paket enthält alle drei Bedingungen. Dadurch hängt eine Bedingung nicht ausschließlich von der prüfenden Person ab. Bereits von Ervin bewertete Fälle bleiben mit Herkunft gekennzeichnet.</p><p><a href="ZWEITPRUEFUNG.html">Separate Zweitprüfung: '''+str(len(second))+''' vorab ausgewählte Paare</a>. Dafür eine jeweils andere Person einsetzen und Ersturteile vorher nicht zeigen. Zusätzlich gehen später alle neu gemeldeten Fehler/Unklarheiten in die Zweitprüfung.</p><p>Zwischenstände lassen sich in jedem Prüfpaket herunterladen und wieder laden. Dateien können anschließend zusammengeführt werden; keine Freigabe erfolgt automatisch. Neue KI-Kosten: 0. Kein Push.</p></header>'''+''.join(cards)+'<footer><label>Name für die Vorschläge <input id="reviewer"></label><button id="export">Vorschläge zu den drei Quellfragen herunterladen</button><p id="status"></p></footer><script id="base" type="application/json">'+json.dumps(expert,ensure_ascii=False).replace('<','\\u003c')+'''</script><script>
// Vorschläge separat sichern; weder Quelllabel noch Versuchsdaten werden verändert.
document.getElementById('export').onclick=()=>{const out=JSON.parse(document.getElementById('base').textContent);out.reviewer=document.getElementById('reviewer').value.trim();out.recorded_at_utc=new Date().toISOString();for(const card of document.querySelectorAll('article')){const row=out.decisions.find(x=>x.source_id===card.dataset.id);row.proposal=card.querySelector('select').value;row.notes=card.querySelector('textarea').value.trim();if(row.proposal!=='pending'&&!row.notes){document.getElementById('status').textContent='Bitte Vorschläge begründen, damit die Entscheidung nachvollziehbar bleibt.';return}}if(!out.reviewer){document.getElementById('status').textContent='Bitte Namen angeben.';return}const url=URL.createObjectURL(new Blob([JSON.stringify(out,null,2)],{type:'application/json'}));const link=document.createElement('a');link.href=url;link.download=out.packet_id+'.json';link.click();URL.revokeObjectURL(url);document.getElementById('status').textContent='Vorschläge exportiert; keine Daten geändert.'};</script></html>'''
    with (out/'START.html').open('x') as h:h.write(start)
    save(out/'QUELLFRAGEN_ENTSCHEIDUNGEN.json',expert)
    status={'recorded_at_utc':now,'dataset_sha256':data_hash,'state':'manual_material_review_prepared_not_completed','original_questions':50,'variants':150,'carried_prior_reviews':12,'new_primary_reviews_pending':138,'primary_packet_seed':2026120702,'primary_packets':primary_specs,'prior_by_condition':dict(Counter(c['condition'] for c in material if c['verdict']=='pass')),'secondary_random_n':30,'secondary_with_source_flags_n':len(second),'source_labels_verified':3,'source_labels_changed':0,'variants_changed':0,'actual_new_api_requests':0,'pushed':False}
    save(out/'STATUS.json',status)
    print(json.dumps(status,ensure_ascii=False))


if __name__=='__main__':main()
