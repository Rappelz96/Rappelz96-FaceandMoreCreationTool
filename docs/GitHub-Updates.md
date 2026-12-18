# FaceForge-Updates ab Version 0.48

## Update aus dem Download-Ordner installieren

1. **Einstellungen → FaceForge-Updates → Update aus ZIP installieren** öffnen.
2. Die heruntergeladene Datei **Rappelz96-FaceForge-v…-Update.zip** auswählen. Windows öffnet den im Benutzerprofil registrierten Download-Ordner, auch wenn dieser verschoben wurde.
3. Alte und neue Version, Paketgröße, Kompatibilität und gegebenenfalls Release-Hinweise prüfen. Die Installation bestätigen.
4. FaceForge speichert das aktive Projekt und schließt sein Fenster. Der Update-Helfer sichert die Installation, tauscht die Programmdateien aus und startet FaceForge erneut.

Die Download-Datei bleibt erhalten. Während des Prüfens, Downloads und der Sicherung kann die Vorbereitung abgebrochen werden. Ein begonnener Dateiaustausch wird zu Ende geführt oder rückgängig gemacht.

Über **Nach Updates suchen** kann FaceForge ein neues veröffentlichtes GitHub-Release finden. **Update herunterladen** lädt dessen passendes Update-ZIP und öffnet dieselbe Vorschau und Bestätigung wie bei manueller Auswahl. Stabile Veröffentlichungen sind bei neu eingerichteten Installationen die Voreinstellung. Die bisherige Benutzereinstellung für Vorabversionen bleibt erhalten. Ist am Release kein passendes Update-ZIP hinterlegt, steht die GitHub-Release-Seite weiterhin zur Verfügung.

## Backup und Wiederherstellung

Vor der Installation wird in **.faceforge-update/backups/** eine Sicherung mit einem Manifest und SHA-256-geprüften Dateien erstellt. Sie umfasst ersetzte Programmdateien, Konfiguration samt Spielpfaden, Projekte, Profile, persönliche Assets und weitere geschützte Verzeichnisse. In den Einstellungen registrierte externe Projekt- und Ausgabeordner werden ebenfalls gesichert. Installierte Runtime, Cache und heruntergeladene Pakete verbleiben an ihrem Platz. Externe Spielordner werden über ihre Einstellungen referenziert.

Bei einem Fehler nach Beginn des Dateiaustauschs stellt der Helfer die vorherigen Programmdateien und Einstellungen wieder her. Ein Transaktionsmarker erlaubt dieselbe Wiederherstellung beim nächsten Start nach einem abrupten Abbruch. Sicherungen und technische Details stehen im **Update-Verlauf** beziehungsweise in **.faceforge-update/history.jsonl**.

**Backup wiederherstellen** zeigt die Sicherungsordner. Die Sicherung wird vor der Bestätigung geprüft. Vor dem Wiederherstellen erstellt FaceForge eine weitere Sicherung des gegenwärtigen Stands. Die gewählte Sicherung kann Dateien und Einstellungen innerhalb der Installation zurücksetzen. Aus weiterhin konfigurierten externen Projekt- und Ausgabeordnern werden bei einer Wiederherstellung nur fehlende Dateien ergänzt.

## Release-Paket erstellen

Im Repository mit der Projekt-Runtime ausführen.

```powershell
.\runtime\python.exe -I -X utf8 tools\install_update.py --build 'Rappelz96-FaceForge-v0.48-Update.zip' --minimum 0.44b0 --notes CHANGELOG.md
```

Der Packager übernimmt die zulässigen Programmdateien und erzeugt **faceforge/update-package.json**. Das Manifest enthält Produktkennung, Formatversion, Plattform, Mindestversion der Ausgangsinstallation, Python-Anforderung, Zielversion, Release-Hinweise, Migrationen und SHA-256-Werte der Dateien. Der Inhalt wird mit dem Manifest abgeglichen. Der App-Versionswert in **FaceForge.pyw** muss dem Manifest entsprechen. Format 1 unterstützt die Windows-Runtime ab Python 3.12.

Ein Paket für einen direkten Versionssprung enthält die vollständigen Programmquellen. Die Installation lädt keine Zwischenversionen. Der Helfer wendet die erforderlichen Migrationen in Versionsreihenfolge an. Zusätzliche Konfigurationsmigrationen können im Paket als deklarative Schritte mit **id**, **at**, **defaults** und **rename** angegeben werden. Fehlende Einstellungen werden ergänzt und existierende Zielwerte bleiben erhalten. Zusätzliche Schritte können beim Paketbau mit **--migrations** aus einer JSON-Datei angegeben werden.

Das Asset beim stabilen GitHub-Release unter einem Namen mit **-Update.zip** veröffentlichen. Die Version des Release-Tags muss zur Paketversion passen. Falls GitHub einen SHA-256-Wert des Assets bereitstellt, wird außerdem das heruntergeladene Gesamtarchiv gegen diesen Wert geprüft. Die Dateiprüfsummen im Manifest erkennen beschädigte Inhalte. Das Manifest ist kein digitaler Herausgebernachweis. Manuell ausgewählte ZIPs sollten aus der offiziellen Release-Quelle stammen.

## Einstieg von einer älteren Installation

Eine bereits ausgelieferte Version ohne ZIP-Schaltfläche kann die neue Oberfläche erst nach der Aktualisierung anzeigen. Das 0.48-Archiv verwendet ein Wurzelverzeichnis, das auch mit dem vorhandenen **update.bat**-Installer kompatibel ist. Installationen mit diesem Installer können 0.48 direkt erreichen. Für einen Altstand ohne ZIP-Dialog **FaceForge-Update-Starter.exe** öffnen, die **FaceForge.pyw** der vorhandenen, geschlossenen Installation wählen und anschließend das Update-ZIP auswählen. Der Starter verwendet die vorhandene Runtime und denselben Prüfer und Installer wie der neue ZIP-Dialog. Ab 0.48 erfolgen folgende Updates über den ZIP-Dialog.

## Entwicklung und Tests

| Datei | Aufgabe |
| --- | --- |
| faceforge/updates.py | GitHub-Releaseauswahl, Download und Windows Known Folder |
| faceforge/update_ui.py | Auswahl, Validierung im Hintergrund, Bestätigung und Übergabe |
| faceforge/update_installer.py | Format, Paketbau, Datenpfade, Backup, Transaktion und Migration |
| tools/install_update.py | Separater Prozess mit Fortschrittsanzeige, kontrolliertem Warten und Neustart |
| tools/UpdateBootstrap.cs und tools/build_update_bootstrap.ps1 | Windows-Starter für vorhandene Installationen ohne ZIP-Dialog |
| faceforge/update_messages.json | Texte für alle 27 Sprachen |
| tests/test_updates.py | Paket-, Kompatibilitäts-, Sicherheits- und Wiederherstellungsfälle |

```powershell
.\runtime\python.exe -m unittest discover -s tests -v
```
