# Änderungen an Dokumentation und Projektablage

## 7. Dezember 2026 – Markdown und Projektübersicht

- Berichte, Einordnungen, Vorabpläne und Anleitungen als Markdown-Lesefassungen ergänzt.
- Den aktuellen Pilotbericht mit Tabellen unmittelbar aus den gespeicherten Kennzahlen dargestellt; die numerische Auswertung bleibt unverändert.
- Haupt-README auf den aktuellen Forschungsstand gekürzt; zentrale Dokumentationsübersicht und aktueller Arbeitsplan ergänzt.
- Frühere allgemeine Status-, Planungs- und ARC-Importtexte im Archiv eingeordnet; Inhalte und vorherige Haupt-README gesichert.
- Optionale Word-/PDF-Fassung mit Erzeugungsskript und Nachweis unter `docs/exports/` zusammengeführt.
- Lokalen Markdown-Export mit Aktualitätsprüfung ergänzt. Die bisherigen TXT-Quellen und datierten Laufunterlagen bleiben erhalten.
- Offensichtliche Betriebssystem- und Python-Prüfcaches entfernt; PyCharm-Einstellungen, Umgebung, Quellcode, Daten und Forschungsarchive erhalten.

Keine Modellanfragen, keine erneute Datenerhebung, keine Änderung offizieller Referenzlabels und kein Push im Rahmen dieser Dokumentationsänderung. Das [Bereinigungsprotokoll](maintenance/2026-12-07/cleanup.json) dokumentiert Verschiebungen und Integritätsprüfung.

## 7. Dezember 2026 – Abschlussprüfung vor der Versionssicherung

- Vollständige Backend-Prüfung erneut ausgeführt: 265 Tests bestanden, Ruff erfolgreich, Mypy ohne Fehler in 101 Quelldateien.
- Die Pilotanalyse ausschließlich aus den gespeicherten Rohdaten wiederholt. Kennzahlen identisch bis auf den neuen Erstellungszeitstempel; Einzelversuche, Fragegruppen und TXT-Bericht byteidentisch.
- Markdown-Lesefassungen, Verweise, erhaltene Forschungsdateien und Git-Ausschlüsse vor der Versionssicherung erneut geprüft.
- Prüfnachweis: [setup-checks/pre-push-2026-12-07.json](../setup-checks/pre-push-2026-12-07.json). Keine neuen Modellanfragen.

Die Git-Formatprüfung berücksichtigt notwendige abschließende Tabulatoren in TSV-Dateien und erhält das archivierte Einmalskript `finalize_results.py` byteidentisch. Die eng begrenzten Ausnahmen stehen in `.gitattributes`; Quell- und Messdaten werden dafür nicht umformatiert.

## 7. Dezember 2026 - Ausschließlich Markdown im aktuellen Dokumentationsstand

- Alle 29 versionierten TXT-Dateien entfernt; Berichte, Vorabpläne und technische Prüflogs liegen als Markdown vor.
- TXT-Originale vor der Entfernung byteidentisch außerhalb des Repositorys archiviert; Herkunft und Prüfsummen im [Migrationsprotokoll](maintenance/2026-12-07/markdown-migration.json) dokumentiert. Die Git-Historie bleibt erhalten.
- Aktuelle Berichtsexporte von TXT-Quellen unabhängig gemacht; Backend-Berichte werden direkt als Markdown geschrieben. Zahlenberechnung, Datensatz, Rohantworten und offizielle Referenzlabels bleiben unverändert.
- Die Meeting-PDF wird außerhalb des Repositorys gespeichert und nicht mit Git veröffentlicht.
