# FTS – QUALITÄTSPRÜFUNG, STAND 6. DEZEMBER 2026

> Historischer Stand; ursprüngliche Fassung: [ANLEITUNG.txt](https://github.com/ErvinoOmerovic/fts-confidence-study/blob/ed76c4f9e7d97fcc847ec60f0e31f127b5e38312/docs/quality/2026-12-06/ANLEITUNG.txt). Spätere Entscheidungen ersetzen diesen historischen Stand nicht rückwirkend.

Was jetzt zu tun ist
1. preparation-v1/BLINDPRUEFUNG.html im Browser öffnen.
2. Die 24 Vergleichspaare unabhängig bewerten. Noch keine KI-Urteile oder
   case-key.json ansehen. Urteil auswählen: Bedeutung erhalten, verändert oder
   unklar. Auffällige Textstellen in das Notizfeld schreiben.
3. Namen eintragen und die unabhängige Bewertung bestätigen. Mit
   „Bewertungen herunterladen“ die JSON-Datei speichern. Es gibt keine
   automatische Speicherung. Die heruntergeladene Datei zur Auswertung übergeben.

Es geht um dieselbe Aufgabenbedeutung, Negationen, Zahlen/Einheiten,
Antwortpositionen und unbeabsichtigte Lösungshinweise. Die richtige Antwort muss
nicht gelöst werden. Ein lesbarer Tippfehler kann unauffällig sein. Eine Variante
muss nicht dieselbe Wortwahl oder dasselbe spätere Antwortverhalten erzeugen.
Fachlich strittige Originalfragen getrennt notieren; deren Quelllabel jetzt nicht
ändern. Bei Unsicherheit „Unklar“ und den Grund angeben.

Die 24 Fälle dienen zunächst der Erprobung des KI-Prüfers. Sie sind eine Mischung
aus zwölf zufällig ausgewählten echten Varianten und zwölf künstlichen Kontrollen.
Die künstlichen Fälle gehen nicht in das Experiment ein. Die Erwartungen an sie
werden anschließend gegen die unabhängige Handbewertung geprüft.

Was anschließend vorgesehen ist
Nach dokumentierter Zustimmung den Live-Schalter der Qualitätskonfiguration
aktivieren und zunächst die 24 KI-Prüfanfragen ausführen. Die Handbewertungen
müssen vollständig vorliegen, bevor ein API-Client geöffnet wird. Der vorläufige
Prüfer ist GPT-4.1 mini über den festen OpenAI-Endpunkt von OpenRouter.
Heute wurde er nicht live aufgerufen.

Erst wenn der Validierungsbericht die vorab festgelegten Startkriterien erfüllt,
kann die KI-Prüfung aller 150 echten Varianten erfolgen. Danach sind alle
auffälligen oder unklaren Fälle, die markierten Quellfragen und eine zufällige
20-Prozent-Stichprobe der übrigen unauffälligen Varianten menschlich zu prüfen.
Bei entdeckten wichtigen Fehlern Prüfregel oder Kontrollumfang erweitern;
Änderungen mit Grund und neuer Fassung dokumentieren. Es gibt keine automatische
Freigabe, Umschreibung von Fragen oder Korrektur von Lösungen.

Das ersetzt für den größeren Pilot die bisherige pauschale Empfehlung, zunächst
alle Varianten ausschließlich manuell zu prüfen. Der kurze Acht-Anfragen-
Formatcheck der experimentellen Qwen-Modelle bleibt ein eigener späterer Schritt:
Die technische Eignung des KI-Prüfers beweist nicht die Formatkonformität der
Modelle im eigentlichen Experiment.

Kosten und Zustand
Qualitätskontrolle: 24 + 150 = 174 geplante KI-Anfragen, Reserve zusammen
0,4888704 USD, Kostenrahmen 0,50 USD für eine vollständige Durchführung beider
Stufen. Zusätzlicher Rahmen zum separat geplanten Experiment, keine exakte
Kostenprognose. Keine automatische Wiederholung. Echte neue Anfragen heute: 0.
Keine neuen API-Kosten, kein Commit und kein Push. Bestehende Daten unverändert.

Dateien
preparation-v1/BLINDPRUEFUNG.html       – unabhängige Handbewertung
preparation-v1/human-blind-review.json – leere Vorlage, keine echten Bewertungen
preparation-v1/calibration-plan.json  – vollständige 24 Prüfanfragen
preparation-v1/screening-plan.json    – vollständige 150 Prüfanfragen
preparation-v1/case-key.json          – Zuordnung und Kontrolllabels; erst nach
                                       Abschluss der blinden Handprüfung ansehen
METHODIK.txt                         – Kriterien und wissenschaftliche Grenzen
STATUS.json, ARCHIV_MANIFEST.json    – tatsächliche Prüfungen und Prüfsummen

<!-- TXT-SHA256: 97a6fedaa51446617c27990e5e54dbd0a681ea6879e21fb07307a76b169551e7 -->
