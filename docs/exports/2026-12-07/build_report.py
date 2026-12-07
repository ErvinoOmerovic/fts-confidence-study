"""Erstellt eine lesbare Word-Fassung aus den unveränderten Pilotresultaten.

Es werden ausschließlich lokale Ergebnisdateien gelesen. Das Skript versendet
keine Modellanfragen und verändert weder Messwerte noch ursprüngliche Berichte.
"""

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def number(value, digits=2, sign=False):
    return format(value, f'+.{digits}f' if sign else f'.{digits}f').replace('.', ',')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--results', type=Path, default=Path(__file__).resolve().parent.parent / 'results')
    parser.add_argument('--output', type=Path, default=Path(__file__).resolve().parent)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    source = args.results.resolve()
    compact = json.loads((source / 'KOMPAKT.json').read_text())
    summary = json.loads((source / 'summary.json').read_text())
    primary = summary['primary_all_50_questions']
    sensitivity = summary['sensitivity_without_three_preflagged_questions']['models']
    model_ids = ['qwen-30b-instruct', 'qwen-235b-instruct']
    names = {'qwen-30b-instruct': 'Qwen3 30B', 'qwen-235b-instruct': 'Qwen3 235B'}
    conditions = {
        'original_en': 'Original (EN)',
        'translation_de': 'Übersetzung (DE)',
        'paraphrase_en': 'Umformulierung (EN)',
        'typo_en': 'Tippfehler (EN)',
    }

    # Zentrale Angaben vor der Darstellung gegen die ausführliche Auswertung prüfen.
    assert compact['requests'] == summary['requests'] == 1500
    assert compact['responses'] == summary['successful_responses'] == 1498
    assert compact['known_cost_usd'] == summary['cost_usd_exact']
    for model in model_ids:
        for condition in conditions:
            for key, value in compact['models'][model]['conditions'][condition].items():
                assert primary[model]['conditions'][condition][key] == value, (model, condition, key)

    doc = Document()
    section = doc.sections[0]
    section.page_width = Inches(8.5)
    section.page_height = Inches(11)
    section.top_margin = section.bottom_margin = Inches(1)
    section.left_margin = section.right_margin = Inches(1)
    section.header_distance = section.footer_distance = Inches(0.45)

    # Native Word-Formatvorlagen erhalten die Bearbeitbarkeit und Navigation.
    for style_name in ['Normal', 'Title', 'Subtitle', 'Heading 1', 'Heading 2', 'Caption', 'Header', 'Footer', 'List Number']:
        style = doc.styles[style_name]
        style.font.name = 'Times New Roman'
        style.font.color.rgb = RGBColor.from_string('000000')
        rpr = style.element.get_or_add_rPr()
        fonts = rpr.find(qn('w:rFonts'))
        if fonts is not None:
            for attribute in list(fonts.attrib):
                if 'Theme' in attribute:
                    del fonts.attrib[attribute]
        style.paragraph_format.line_spacing = 1.1
        style.paragraph_format.space_after = Pt(6)
    doc.styles['Normal'].font.size = Pt(12)
    doc.styles['Title'].font.size = Pt(19)
    doc.styles['Title'].paragraph_format.space_after = Pt(6)
    for border in doc.styles['Title'].element.xpath('./w:pPr/w:pBdr/w:bottom'):
        border.set(qn('w:val'), 'nil')
    doc.styles['Subtitle'].font.size = Pt(12)
    doc.styles['Subtitle'].font.italic = False
    doc.styles['Heading 1'].font.size = Pt(15)
    doc.styles['Heading 1'].paragraph_format.space_before = Pt(12)
    doc.styles['Heading 1'].paragraph_format.keep_with_next = True
    doc.styles['Heading 2'].font.size = Pt(12)
    doc.styles['Heading 2'].font.bold = True
    for s in ['Header', 'Footer', 'Caption']:
        doc.styles[s].font.size = Pt(10)

    header = section.header.paragraphs[0]
    header.text = 'FTS-Forschungsprojekt'
    footer = section.footer.paragraphs[0]
    footer.text = 'Explorativer Pilot vom 07.12.2026'
    tab = OxmlElement('w:ptab')
    for k, v in [('alignment', 'right'), ('relativeTo', 'margin'), ('leader', 'none')]:
        tab.set(qn('w:' + k), v)
    footer.add_run()._r.append(tab)
    footer.add_run('Seite ')
    field = OxmlElement('w:fldSimple')
    field.set(qn('w:instr'), 'PAGE')
    footer._p.append(field)

    def p(text, bold_start=None, small=False):
        paragraph = doc.add_paragraph()
        if bold_start:
            paragraph.add_run(bold_start).bold = True
            paragraph.add_run(text)
        else:
            paragraph.add_run(text)
        if small:
            for run in paragraph.runs:
                run.font.size = Pt(10.5)
        return paragraph

    def h(text):
        return doc.add_heading(text, level=1)

    def page(text):
        heading = h(text)
        heading.paragraph_format.page_break_before = True
        heading.paragraph_format.space_before = Pt(0)

    def table(headers, rows, widths, numeric=()):
        t = doc.add_table(rows=1, cols=len(headers))
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        t.autofit = False
        for column, width in zip(t.columns, widths):
            column.width = Inches(width)
        for i, label in enumerate(headers):
            t.rows[0].cells[i].text = label
        for row in rows:
            cells = t.add_row().cells
            for i, value in enumerate(row):
                cells[i].text = str(value)
        props = t._tbl.tblPr
        borders = OxmlElement('w:tblBorders')
        for edge in ['top', 'left', 'bottom', 'right', 'insideH', 'insideV']:
            element = OxmlElement('w:' + edge)
            for k, v in [('val', 'single'), ('sz', '4'), ('color', 'D9D9D9')]:
                element.set(qn('w:' + k), v)
            borders.append(element)
        props.append(borders)
        margin = OxmlElement('w:tblCellMar')
        for edge, value in [('top', 65), ('bottom', 65), ('left', 90), ('right', 90)]:
            item = OxmlElement('w:' + edge)
            item.set(qn('w:w'), str(value))
            item.set(qn('w:type'), 'dxa')
            margin.append(item)
        props.append(margin)
        repeat = OxmlElement('w:tblHeader')
        t.rows[0]._tr.get_or_add_trPr().append(repeat)
        for row_i, row in enumerate(t.rows):
            keep = OxmlElement('w:cantSplit')
            row._tr.get_or_add_trPr().append(keep)
            for col_i, cell in enumerate(row.cells):
                cell.width = Inches(widths[col_i])
                cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
                if row_i == 0 or row_i % 2 == 0:
                    shading = OxmlElement('w:shd')
                    shading.set(qn('w:fill'), 'E7E6E6' if row_i == 0 else 'F7F7F7')
                    cell._tc.get_or_add_tcPr().append(shading)
                for paragraph in cell.paragraphs:
                    paragraph.paragraph_format.line_spacing = 1.0
                    paragraph.paragraph_format.space_after = Pt(0)
                    paragraph.paragraph_format.keep_with_next = row_i == 0
                    if col_i in numeric:
                        paragraph.alignment = WD_ALIGN_PARAGRAPH.RIGHT
                    for run in paragraph.runs:
                        run.font.name = 'Times New Roman'
                        run.font.size = Pt(10.5)
                        run.bold = row_i == 0
        gap = doc.add_paragraph()
        gap.paragraph_format.line_spacing = Pt(2)
        gap.paragraph_format.space_after = Pt(3)
        return t

    # Seite 1: Ergebnis und Versuchsaufbau zuerst, damit die Einordnung sofort klar ist.
    doc.add_paragraph('FTS: Pilotbericht', style='Title')
    doc.add_paragraph('Ergebnisse und methodische Einordnung vom 7. Dezember 2026', style='Subtitle')
    p('Der Pilot bestätigt die technische Durchführbarkeit: 1.498 von 1.500 geplanten Anfragen lieferten auswertbare Modellantworten. Alle erhaltenen Antworten erfüllten das vorgesehene Ausgabeformat. Die bekannten API-Kosten betragen rund 0,03 USD.')
    p('Wissenschaftlich liefert der Lauf vorläufige Hinweise zur Konfidenzhäufung und zu Unterschieden zwischen Sprachvarianten. Vor einer Hauptstudie sind insbesondere Bedeutungsäquivalenz, strittige Referenzlösungen und die Eignung der Modelle für die Konfidenzanalyse zu klären.')
    h('Versuchsaufbau')
    p('50 zufällig ausgewählte Fragen aus ARC-Challenge (Validierungssplit), zwei Qwen3-Modelle und jeweils drei Wiederholungen. Dieselben Ursprungsfragen werden in allen Bedingungen verwendet.')
    table(['Bedingung', 'Veränderung gegenüber dem Original'], [
        ['Original (EN)', 'Englische Originalfrage und Originaloptionen'],
        ['Übersetzung (DE)', 'Frage und Antwortoptionen auf Deutsch'],
        ['Umformulierung (EN)', 'Englische Frage umformuliert; Optionen unverändert'],
        ['Tippfehler (EN)', 'Eine benachbarte Buchstabenvertauschung in der Frage'],
        ['Kontrolle', 'Englisches Original ohne Konfidenzanforderung'],
    ], [1.65, 4.85])
    p('Die vier Sprachbedingungen umfassen 1.200 Anfragen mit numerischer Konfidenz von 0 bis 100. Hinzu kommen 300 Kontrollanfragen. Die englische Systemanweisung bleibt innerhalb der vier Sprachbedingungen gleich; jede Anfrage beginnt mit frischem Kontext.', small=True)
    h('Technischer Abschluss')
    table(['Prüfpunkt', 'Ergebnis'], [
        ['Geplante / protokollierte Anfragen', '1.500 / 1.500'],
        ['Auswertbare Antworten / fehlende Antworten', '1.498 / 2'],
        ['Formatfehler bei erhaltenen Antworten', '0'],
        ['Bekannte Kosten laut API', '0,02930105 USD'],
    ], [4.1, 2.4], numeric=[1])
    p('Für die zwei fehlgeschlagenen Anfragen liegen keine Kostenangaben vor. Die separate Planungsreserve von 0,001256 USD ist keine gemessene Gebühr. Der vorgesehene Kostenrahmen betrug 1 USD.', small=True)
    p('Einordnung: explorativ, ohne Signifikanztests. Der Plan lag vor diesem Lauf vor, bei bereits bekannten früheren Screeningdaten; es besteht keine externe Präregistrierung.', small=True)

    # Seite 2: Genauigkeit und gepaarte Vergleiche mit ihren tatsächlichen Nennern.
    page('Antwortgenauigkeit nach Bedingung')
    p('„Richtig“ bedeutet Übereinstimmung mit der unveränderten offiziellen ARC-Referenz. Die mittlere Konfidenz ist die numerische Selbstauskunft des Modells auf der Skala 0 bis 100.')
    rows = []
    for model in model_ids:
        for key, label in conditions.items():
            c = compact['models'][model]['conditions'][key]
            rows.append([names[model], label, f"{c['correct_answers']}/{c['valid_answers']}", number(c['accuracy_valid_percent']) + ' %', number(c['mean_confidence_paired'])])
    table(['Modell', 'Bedingung', 'Richtig / gültig', 'Genauigkeit', 'Ø Konfidenz'], rows, [1.08, 1.75, 1.12, 1.24, 1.31], numeric=[2, 3, 4])
    p('Je Zelle wurden 150 Anfragen geplant. Bei Qwen3 30B fehlt eine Tippfehlerantwort; deshalb beträgt dort der Nenner 149. Diese Tabelle umfasst alle 50 Ursprungsfragen.', small=True)
    h('Vergleich derselben Fragen')
    p('Differenzen sind jeweils Variante minus englisches Original. Zuerst werden die drei gültigen Wiederholungen je Frage gemittelt. Nur Fragen mit vollständigen Wiederholungen auf beiden Seiten gehen in den Vergleich ein.', small=True)
    rows = []
    for model in model_ids:
        for key in ['translation_de', 'paraphrase_en', 'typo_en']:
            pair = primary[model]['paired_language_differences'][key]
            rows.append([names[model], conditions[key], number(pair['mean_accuracy_difference_pp'], sign=True), number(pair['mean_confidence_difference_points'], sign=True), pair['paired_accuracy_n']])
    table(['Modell', 'Variante', 'Δ Genauigkeit¹', 'Δ Konfidenz²', 'Fragen'], rows, [1.08, 1.75, 1.35, 1.32, 1.0], numeric=[2, 3, 4])
    p('¹ Prozentpunkte. ² Punkte auf der Skala 0 bis 100. Wiederholungen sind innerhalb einer Frage verschachtelt und keine zusätzlichen unabhängigen Aufgaben.', small=True)
    h('Kontrolle ohne Konfidenz')
    table(['Modell', 'Richtig / gültig', 'Gepaarte Differenz³', 'Fragen'], [
        [names[m], f"{compact['models'][m]['control']['correct']}/{compact['models'][m]['control']['valid']}", number(primary[m]['paired_control_difference']['mean_accuracy_difference_pp'], sign=True) + ' Pp.', primary[m]['paired_control_difference']['paired_accuracy_n']]
        for m in model_ids
    ], [1.4, 1.5, 2.5, 1.1], numeric=[1, 2, 3])
    p('³ Original mit minus ohne Konfidenzanforderung. Eine Kontrollantwort bei Qwen3 30B fehlt. Die beobachteten Unterschiede belegen bei dieser Stichprobe keinen allgemeinen Effekt der Konfidenzabfrage.', small=True)

    # Seite 3: Konfidenz nicht mit einer direkt gemessenen internen Wahrscheinlichkeit verwechseln.
    page('Was die Konfidenzwerte aussagen')
    p('Qwen3 30B nennt in 565 von 599 auswertbaren Antwort-Konfidenz-Paaren den Wert 95 (94,3 %); die übrigen Angaben lauten 98. Alle 48 nach ARC-Referenz falschen Antworten in den vier Konfidenzbedingungen erhalten ebenfalls den Wert 95.')
    p('Bei der deutschen Übersetzung sinkt die Genauigkeit von 93,33 % auf 88,00 %, während die mittlere Konfidenz nahezu gleich bleibt (95,18 gegenüber 95,12). Der Rückgang konzentriert sich auf drei Ursprungsfragen. Deren deutsche Varianten sind noch nicht manuell geprüft. Eine Ursache ist damit nicht nachgewiesen.')
    p('Qwen3 235B verwendet Werte zwischen 85 und 100; 390 von 600 Angaben lauten 95 (65,0 %). Bei falschen Antworten ist die mittlere Konfidenz in jeder Bedingung niedriger als bei richtigen. Die geringe Fehlerzahl begrenzt die Aussagekraft.')
    h('Was bedeutet die häufige Angabe von 95?')
    p('Kalibrierung fragt, ob beispielsweise mit 95 angegebene Antworten tatsächlich ungefähr zu 95 % richtig sind. Trennschärfe fragt dagegen, ob falsche Antworten niedrigere Konfidenz erhalten als richtige. Eine fast konstante Angabe kann im Mittel passen und dennoch bei einzelnen Fragen kaum zwischen richtig und falsch unterscheiden.')
    p('Für Qwen3 30B ist diese Unterscheidung im vorliegenden Material besonders wichtig: Das Modell äußert kaum unterschiedliche Konfidenzen. Der Pilot bestimmt nicht, weshalb es diese Werte bevorzugt. In der Systemanweisung steht kein Konfidenzbeispiel mit dem Wert 95.')
    h('Ergänzende Kennzahlen zur Konfidenz')
    rows = []
    for model in model_ids:
        for key, label in conditions.items():
            c = primary[model]['conditions'][key]
            rows.append([names[model], label, number(c['mean_confidence_wrong']), number(c['roc_auc_response_level_descriptive'], 3), number(c['binary_brier_selected_answer_correctness'], 4)])
    table(['Modell', 'Bedingung', 'Ø bei falsch', 'AUROC', 'Brier'], rows, [1.08, 1.75, 1.35, 1.1, 1.22], numeric=[2, 3, 4])
    p('AUROC beschreibt die Trennung richtiger und falscher Antworten durch die Konfidenz; 0,5 entspricht keiner Trennung, 1 einer vollständigen Trennung. Der binäre Brier-Score beschreibt den quadratischen Fehler der Konfidenz für die Korrektheit der gewählten Antwort; kleinere Werte sind günstiger. Er verwendet keine vollständige Verteilung über alle Optionen.', small=True)
    p('Diese Kennzahlen sind nur beschreibend auf Antwortebene. Wiederholungen derselben Frage sind abhängig; wenige Fehler und offene Referenzfragen erschweren belastbare Vergleiche.', small=True)

    # Seite 4: Grenzen und Folgeschritte zusammen betrachten, ohne Daten nachträglich zu filtern.
    page('Offene Qualitätsfragen und nächste Schritte')
    p('Von 150 erzeugten Varianten wurden zwölf manuell geprüft; 138 sind nicht vollständig inhaltlich geprüft. Eine automatische Prüfung durch ein weiteres Modell wurde nicht durchgeführt. Der Pilot ist deshalb explorativ und keine vollständig materialvalidierte Hauptstudie.')
    h('Drei bereits vor dem Lauf markierte Quellfragen')
    table(['Nr.', 'ARC-Kennung', 'Offene fachliche Frage'], [
        ['3', 'Mercury_7171938', 'Gezeiten: niedrigster Wasserstand oder kleinster Tidenhub?'],
        ['20', 'Mercury_7044100', 'Nährstoffverlust im Boden: mehrere Optionen plausibel?'],
        ['35', 'Mercury_7144795', 'Anpassung von Arten: Formulierung und Referenzlösung eindeutig?'],
    ], [0.45, 1.85, 4.2])
    p('Die Quelltexte und offiziellen Antwortlabels bleiben unverändert. Die Hinweise sind keine bestätigten Fehler der ARC-Referenz. Über alle Abfragemodi entfallen bei Qwen3 30B 30 von 57 und bei Qwen3 235B 29 von 42 offiziell falschen Antworten auf diese drei Quellen.', small=True)
    h('Ergänzende Betrachtung mit 47 Fragen')
    p('Nur zur Sensitivitätsprüfung werden die drei markierten Quellen zusätzlich ausgenommen. Die primäre Auswertung mit allen 50 Fragen bleibt maßgeblich; die folgende Tabelle ist keine bereinigte Ersatzanalyse.', small=True)
    rows = []
    for key, label in conditions.items():
        values = []
        for model in model_ids:
            c = sensitivity[model]['conditions'][key]
            values.append(f"{number(c['accuracy_valid_percent'])} % ({c['correct_answers']}/{c['valid_answers']})")
        rows.append([label] + values)
    table(['Bedingung', 'Qwen3 30B', 'Qwen3 235B'], rows, [2.0, 2.25, 2.25], numeric=[1, 2])
    p('Besonders bei Qwen3 235B verbleiben dann sehr wenige Fehler. Hohe Genauigkeit allein garantiert daher keine geeignete Datenbasis für eine Untersuchung von Fehlkonfidenz.', small=True)
    h('Vor der Hauptstudie festlegen')
    steps = [
        'Auffällige Übersetzungen gezielt prüfen und zusätzlich eine unabhängig ausgewählte Stichprobe auf Bedeutungserhalt kontrollieren. Korrekturen als neue Datenversion dokumentieren.',
        'Die drei offenen Quellfragen fachlich klären und eine einheitliche Regel für strittige Referenzlösungen festlegen.',
        'Modellumfang, unabhängige Fragenzahl, Materialkontrolle und Analyseplan anhand der Pilotgrenzen abstimmen. Der ARC-Testsplit bleibt für die Hauptstudie unberührt.',
        'Den Pilot im Paper getrennt als explorative Untersuchung ausweisen. Keine bestätigten Spracheffekte oder allgemeine Modellrangfolge aus diesen 50 Fragen ableiten.',
    ]
    for text in steps:
        doc.add_paragraph(text, style='List Number')

    # Seite 5: Kompakte Verweise führen von der Lesefassung zur vollständigen Dokumentation.
    page('Dokumentation und Reproduktion')
    p('Alle Prompts, Antworten, Konfidenzen, Einstellungen, Zeitstempel und Fehler sind in den ursprünglichen Laufdateien gespeichert. Diese Lesefassung verändert keine Forschungsdaten.')
    h('Modelle und Einstellungen')
    p('Qwen3 30B: qwen/qwen3-30b-a3b-instruct-2507, Anbieterroute siliconflow/fp8. Qwen3 235B: qwen/qwen3-235b-a22b-2507, Anbieterroute deepinfra/fp8.', small=True)
    table(['Einstellung', 'Wert'], [
        ['Datensatz', 'ARC-Challenge, validation, 50 Ursprungsfragen'],
        ['Temperatur / top_p', '0,7 / 1,0'],
        ['Maximale Ausgabetoken / Zeitlimit', '128 / 60 Sekunden'],
        ['Wiederholungen / Reihenfolgeseed', '3 je Kombination / 20261206'],
        ['Ausgabe', 'JSON mit answer und confidence; Kontrolle nur answer'],
        ['Automatische Wiederholung / Anbieterwechsel', '0 / deaktiviert'],
    ], [3.1, 3.4])
    p('Datensatzrevision: 210d026faf9955653af8916fad021475a3f00453. Beide untersuchten Modelle gehören derselben Modellfamilie an. Der Reihenfolgeseed fixiert den Anfrageplan; identische spätere API-Antworten sind bei stochastischer Generierung nicht garantiert.', small=True)
    h('Durchführung und Fehlerbehandlung')
    p('Durchführung am 07.12.2026 von 09:47:32 bis 10:33:17 Uhr (Europe/Berlin; UTC+1). Anfrage 249 endete mit HTTP 502, Anfrage 847 mit einer Zeitüberschreitung. Nach dokumentierter Freigabe wurden jeweils nur noch unversuchte Anfragen fortgesetzt. Fehlende Antworten wurden weder erneut angefragt noch ersetzt.', small=True)
    p('API-Verbrauch: 238.410 Eingabe- und 18.208 Ausgabetoken; bei allen 1.498 Antworten stimmen Modell- und Anbieterkennungen. Die dokumentierte Offline-Reproduktion ergab unveränderte Ergebnistabellen und Berichte.', small=True)
    h('Wo die vollständigen Unterlagen liegen')
    p('Im PRISM-Projekt unter docs/exploratory-pilot/2026-12-07/. Die folgenden Pfade beziehen sich auf diesen Ordner.', small=True)
    table(['Datei / Ordner', 'Inhalt'], [
        ['results/summary.json und KOMPAKT.json', 'Vollständige bzw. kompakte Kennzahlen'],
        ['results/EINZELERGEBNISSE.tsv', 'Alle 1.500 protokollierten Versuche'],
        ['results/FRAGEGRUPPEN.json', 'Fragen, Varianten, Referenzen und Antworten'],
        ['VORABPLAN.txt und plan.json', 'Festgelegtes Vorgehen und vollständiger Anfrageplan'],
        ['CHRONOLOGIE.json und REPRODUKTION.txt', 'Ablauf, Fortsetzungen und Anleitung zur Auswertung'],
        ['results/REPRODUKTIONSPRUEFUNG.json', 'Nachweis der erneuten Offline-Auswertung'],
    ], [3.15, 3.35])
    # Dokumenteigenschaften enthalten eine sachliche Projektzuordnung.
    doc.core_properties.title = 'FTS: Pilotbericht vom 7. Dezember 2026'
    doc.core_properties.subject = 'Explorativer methodischer Pilot: Antwortgenauigkeit und numerische Konfidenz'
    doc.core_properties.author = 'FTS'
    doc.core_properties.keywords = 'FTS, ARC-Challenge, Pilot, Konfidenz, Qwen3'
    doc.core_properties.comments = ''
    doc.core_properties.created = datetime(2026, 12, 7, tzinfo=timezone.utc)
    doc.core_properties.modified = datetime.now(timezone.utc)
    output = args.output / 'FTS_Pilotbericht_2026-12-07.docx'
    doc.save(output)
    # Prüfsummen trennen die neue Darstellung nachvollziehbar von ihren Datenquellen.
    manifest = {
        'created_at_utc': datetime.now(timezone.utc).isoformat(),
        'purpose': 'Lesefassung der bestehenden Pilotberichte; keine neuen API-Anfragen oder Datenänderungen.',
        'source_directory': str(source),
        'source_sha256': {name: sha256(source / name) for name in ['KOMPAKT.json', 'summary.json', 'BERICHT.txt', 'ERKENNTNISSE.txt']},
        'plan_sha256': summary['plan_sha256'],
        'run_directories': summary['run_directories'],
        'generator_sha256': sha256(Path(__file__)),
        'docx_sha256': sha256(output),
        'numeric_consistency_checks': 'KOMPAKT.json und summary.json: alle dargestellten gemeinsamen Bedingungskennzahlen identisch.',
        'original_data_changed': False,
        'api_requests_sent': 0,
    }
    (args.output / 'LESFASSUNG_MANIFEST.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n')
    print(output)


if __name__ == '__main__':
    main()
