# FTS – PROTOKOLL DER KI-GESTÜTZTEN VARIANTENPRÜFUNG, VERSION 1

> Historischer Stand; ursprüngliche Fassung: [METHODIK.txt](https://github.com/ErvinoOmerovic/fts-confidence-study/blob/ed76c4f9e7d97fcc847ec60f0e31f127b5e38312/docs/quality/2026-12-06/METHODIK.txt). Spätere Entscheidungen ersetzen diesen historischen Stand nicht rückwirkend.

Stand: 6. Dezember 2026. Vor echten Prüfergebnissen dokumentiert; explorative
Folgeplanung nach Kenntnis der früheren Screeningantworten. Keine externe
Präregistrierung und keine bereits nachgewiesene Zuverlässigkeit des Prüfmodells.

Ziel und Datengrundlage
Bedeutungserhalt der 150 neuen Varianten der festgehaltenen 50 ARC-Challenge-
Validierungsfragen prüfen. Gleiche Quellkennungen, Reihenfolge, Fragen, Optionen
und Quelllabels wie zuvor; keine Auswahl anhand beobachteter Modellleistung.
Je 50 deutsche Übersetzungen einschließlich Optionen, englische Umformulierungen
nur der Frage und englische Tippfehlerfragen mit einer Buchstabenvertauschung.
Keine Erweiterung um Zeitdruck. Die Varianten und ihre Freigabestatus werden von
diesem Modul nicht verändert. Hauptstudienfragen aus dem Testsplit bleiben außen vor.

Technische Prüfung
Original gegen gespeicherte Quelle, Optionszahl und nichtleere Texte,
Optionsgleichheit in Umformulierung/Tippfehler, exakt dokumentierte benachbarte
Buchstabenvertauschung und geschützte Negations-/Zahlentokens prüfen. Veränderte
Zahlenschreibweisen werden als Prüfhinweis gespeichert, nicht automatisch als
semantischer Fehler ausgegeben. Ein technischer Erfolg ist keine Bedeutungsprüfung.
Bei den gespeicherten 150 Varianten wurden keine technischen Hinweise gefunden.

Prüfmodell und feste Kriterien
GPT-4.1 mini (openai/gpt-4.1-mini), vorläufig vom Nutzer am 06.12.2026 bestätigt.
Andere Modellfamilie als die untersuchten Qwen-Modelle. Das allein garantiert
keine Unabhängigkeit von Fehlern. Fester OpenAI-Endpunkt, keine Anbieter-Fallbacks,
Temperatur 0, top_p 1, maximal 256 Ausgabetokens, Timeout 60 Sekunden,
keine automatischen Wiederholungen und keine Reparatur von Antworten.
Temperatur 0 ist keine Garantie deterministischer Anbieterantworten.
Striktes JSON-Schema und unabhängige lokale Validierung der Felder:
meaning, negation, quantities, option_mapping, added_hints, jeweils pass/fail/unclear;
dazu eine kurze deutsche Begründung. fail in einem Feld ergibt Gesamturteil fail,
sonst ein unclear-Feld das Urteil unclear, sonst pass. Fehlende, doppelte,
unbekannte oder ungültige Felder ergeben invalid. Abgeschnittene Ausgaben werden
ebenfalls invalid. Keine angeforderte numerische Konfidenz des Prüfers.

Der Prüfer sieht ausschließlich Bedingung, Original und Variante mit Optionen.
Keine Goldlösungen, bisherigen Modellantworten, Konfidenzen, menschlichen Labels,
Kontrollerwartungen oder Quellhinweise im Prüfgespräch. Anweisungen innerhalb der
Fragen sind als Daten zu behandeln. Er soll die Aufgabe nicht lösen oder die Quelle
reparieren. Gleiche Wortwahl, gleiches späteres Antwortverhalten oder gleiche
Schwierigkeit werden nicht verlangt. Schwierigkeitseffekte sind Gegenstand der Studie.
Automatische semantische Ähnlichkeitswerte oder Rückübersetzung sind hier nicht
als Freigabekriterium implementiert: Hohe Ähnlichkeit kann kleine, entscheidende
Bedeutungsfehler verdecken. Eine spätere Ergänzung wäre separat zu validieren.

Validierung vor Screening
Zwölf echte Varianten: je vier pro Bedingung, Zufallsziehung ohne Berücksichtigung
von Antworten mit Seed 2026120601. Die Vergleichseinheit ist das Variantenpaar;
mehrere Paare können dieselbe Ursprungsfrage haben und sind dann nicht unabhängig.
Zwölf künstliche Kontrollen: sechs positive und sechs gezielt fehlerhafte Fälle zu
Verneinung, Zahl, vertauschten Antwortpositionen, neuem Lösungshinweis, veränderter
Vergleichsrichtung und bedeutungsverändernder Buchstabenvertauschung. Keine dieser
künstlichen Fragen geht in die Studien-Stichprobe ein. Feste Texte und Erwartungen
stehen im versionsgebundenen Quellcode und im separaten Kontrollschlüssel.
Die Fälle werden gemischt und erhalten neutrale Fallkennungen. Vorab-Handbewertung
aller 24 Fälle ohne Einsicht in Judge-Urteile oder Kontrolllabels. Name, UTC-Zeit und
Unabhängigkeitserklärung werden gespeichert; nachträglich veränderte Dateien können
nicht mit demselben Lauf als blinde Vorbewertung ausgegeben werden.

Vorab festgelegte konservative Startkriterien für assistiertes Screening:
- alle zwölf KI-Kontrollurteile müssen den erwarteten Labels entsprechen;
- alle zwölf menschlichen Kontrollurteile müssen diese Erwartungen bestätigen;
- mindestens 10 von 12 natürlichen Urteilen stimmen mit der Handbewertung überein;
- keine KI-Freigabe pass für einen vom Menschen mit fail bewerteten natürlichen Fall;
- keine ungültigen KI-Urteile und kein unvollständiger Lauf.
Diese Schwellen sind pragmatische Pilotkriterien, kein statistischer Beweis für
Zuverlässigkeit. Der Bericht weist auch Klassenzahlen und Verwechslungsmatrix aus.
Gibt es keine menschlichen fail-Fälle, ist die Erkennungsleistung für natürliche
Fehler nicht schätzbar; die künstlichen Fehler ersetzen diesen Nachweis nicht.
Abweichungen sind fachlich zu klären. Bei Nichterfüllung keine automatische
Screeningfreigabe; Kriterien nicht nach Kenntnis der Ergebnisse still lockern.
Stattdessen Grund dokumentieren, Methode überarbeiten und separat neu validieren.

Screening und menschliche Kontrolle
Bei erfolgreicher Validierung alle 150 Varianten prüfen. Ein früheres Urteil ist
kein Nachweis, dass eine erneut geprüfte Variante gleich beurteilt wird; die zwölf
natürlichen Kalibrierungspaare werden in dieser Version erneut geprüft, nicht aus
anderen Planfassungen zusammenkopiert. Das verursacht bewusst zwölf Zusatzaufrufe.
Alle fail-, unclear- oder invalid-Urteile, technische Hinweise und Quellhinweise
gehen in die menschliche Klärung. Unabhängig vom Judge bleiben die drei markierten
Originalfragen 3, 20 und 35 klärungsbedürftig. Die neun zugehörigen Varianten
werden daher auf jeden Fall zur menschlichen Kontrolle vorgemerkt.
Aus den restlichen unauffälligen Paaren werden 20 Prozent aufgerundet zufällig
gezogen, sortierte Fallkennungen und Seed 2026120602. Stichprobe ist reproduzierbar.
Bei insgesamt 141 unauffälligen Paaren ohne Quellhinweis wären das 29 Auditfälle.
Das ist eine Umfangsillustration, kein tatsächlich erhobenes Prüfergebnis.
Entdeckte übersehene wichtige Fehler erfordern eine Ausweitung/Überarbeitung der
Prüfung mit dokumentierter Entscheidung; sie dürfen nicht still korrigiert werden.
Das Modul erzeugt eine Prüfliste. Endgültige Freigabe und geänderte Varianten sind
separat mit Person, Datum, Grund und neuer Datenversion zu dokumentieren. Kein
Ausschluss allein wegen hoher/niedriger Genauigkeit oder Konfidenz im Experiment.

Kosten und Abbruchregeln
Reserve unter den Preisgrenzen 0,4 USD/M Eingabetokens und 1,6 USD/M Ausgabetokens:
24 x 0,0028096 = 0,0674304 USD Kalibrierung;
150 x 0,0028096 = 0,42144 USD Screening;
zusammen 0,4888704 USD. Konfigurierter Rahmen für diese beiden Stufen: 0,50 USD.
Basis: je 6.000 Eingabetokens und 256 Ausgabetokens. Eingabe-UTF-8-Bytes plus Schema
und 512 Reservebytes werden gegen diesen konservativen Rahmen geprüft; keine
exakte anbieterspezifische Tokenzählung. Gebühren/Wechselkurse nicht eingeschlossen.
Das ist kein kontoübergreifendes Ausgabelimit. Jeder neu gestartete oder wiederholte
Lauf verursacht potenziell weitere Kosten und braucht einen eigenen Auftrag.
Fehlende/ungültige Kosten, Überschreiten der Einzelreserve oder Anbieterfehler
stoppen die serielle Ausführung. Ein Abbruch kann bereits Kosten verursacht haben;
fehlende Antworten werden nicht automatisch nachgeholt. Bei ungültigem JSON wird
der Fehler protokolliert, nicht repariert oder als pass interpretiert.

Archivierung und Bindung
Pläne enthalten vollständige Prompts, Schema, Auftragsreihenfolge, Modellkennung,
Providerroute, Einstellungen, Preisgrenzen und Planungsreserven. Dateiprüfsummen
binden Daten, Konfiguration, Code und separaten Fall-/Kontrollschlüssel.
Die operative Einstellung live_enabled ist getrennt von wissenschaftlichen
Einstellungen: Ihre spätere Aktivierung erfordert keine neue Handbewertung.
Der vollständige tatsächlich verwendete Konfigurationshash wird im Lauf gespeichert.
Andere Konfigurations- oder Codeänderungen entwerten die Ausführungspläne.
Neue Laufordner enthalten Pläne, Vorab-Handbewertung beziehungsweise Validierungs-
bericht, Rohantworten einschließlich Anbieter-Metadaten und Tokenverbrauch,
Zeitstempel, Laufzeiten, Kosten, Fehler und Fortschrittsstatus. Keine Zugangsdaten
in Prompts oder Protokollen. .env bleibt lokal und von Git ausgeschlossen.

## Reproduktion im PyCharm-Terminal, Arbeitsordner backend

Kostenlose neue Vorbereitung (frischen, noch nicht existierenden Zielordner wählen):

```bash
uv run python -m src.fts_quality prepare --output ../docs/quality/2026-12-06/preparation-reproduction
```

Gleiche Daten und Einstellungen ergeben gleiche Paare und Reihenfolge. Erstellungs-
zeit und dadurch Planhash einer neu erzeugten Fassung unterscheiden sich; die
wissenschaftliche Methodensignatur und Aufträge bleiben gleich. Alte Ordner werden
nicht überschrieben. Archivierte Originalpläne bleiben die Referenz ihrer Läufe.

Spätere Live-Kalibrierung erst nach Auftrag, Handbewertung und live_enabled=true:

```bash
uv run python -m src.fts_quality run --plan ../docs/quality/2026-12-06/preparation-v1/calibration-plan.json --config config/fts_quality_20261206.toml --human-review PFAD_ZUR_AUSGEFUELLTEN_HANDPRUEFUNG.json --output output/fts_quality_calibration --live
```

Auswertung danach, kostenlos:

```bash
uv run python -m src.fts_quality validate --preparation ../docs/quality/2026-12-06/preparation-v1 --run PFAD_ZUM_KALIBRIERUNGSLAUF --human-review PFAD_ZUR_AUSGEFUELLTEN_HANDPRUEFUNG.json --output output/quality-validation.json
```

Screening erst bei acceptable_for_assisted_screening und neuem Auftrag:

```bash
uv run python -m src.fts_quality run --plan ../docs/quality/2026-12-06/preparation-v1/screening-plan.json --config config/fts_quality_20261206.toml --validation output/quality-validation.json --output output/fts_quality_screening --live
```

Prüfliste danach, kostenlos:

```bash
uv run python -m src.fts_quality report --preparation ../docs/quality/2026-12-06/preparation-v1 --run PFAD_ZUM_SCREENINGLAUF --output output/quality-review-queue.json
```

PFAD-Platzhalter ersetzen, Ausgabedateien dürfen noch nicht existieren. Nicht
ungeprüft alte Live-Befehle wiederholen. Keine dieser Live-Stufen wurde heute gestartet.

Literatur und technische Quellen
Zheng et al. (2023), Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena:
https://arxiv.org/abs/2306.05685
Kocmi & Federmann (2023), GEMBA-MQM: Detecting Translation Quality Error Spans:
https://aclanthology.org/2023.wmt-1.64/
OpenRouter Structured Outputs, technische Dokumentation:
https://openrouter.ai/docs/guides/features/structured-outputs
Öffentliche Endpunktmetadaten, am 06.12.2026 eingesehen:
https://openrouter.ai/api/v1/models/openai/gpt-4.1-mini/endpoints
Praktische Eignung dieses konkreten Prüfers für unsere Fälle steht noch aus.

<!-- TXT-SHA256: 3867d5afeae11a79206202b45e7e991bbaa6ebd0fb547479bb539d7c2cd7554b -->
