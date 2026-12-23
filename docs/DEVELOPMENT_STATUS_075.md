# Stand 0.75 – Cleanup, UI, Updates, Performance

Zweig `feature/0.75-cleanup`, Ausgangsstand `main` 6009a3a (v0.74.0), 383 Tests OK. Die Augenfarbe ist zurückgestellt.

## Verbindliche Vorgaben (gelten dauerhaft)

Reihenfolge: Bestandsaufnahme → Doppeltes finden → zusammenlegen → Veraltetes entfernen → Hauptfenster → 12-h-Update-Check → Performance → Regressionstests → erst dann neue Funktionen.

- Keine Funktion geht verloren; entfernt wird nur nach Liste und Bestätigung.
- Hauptfenster: bei Vollbild ohne Scrollen, verkleinert vertikal und horizontal scrollbar, nichts abgeschnitten. Neue Funktionen in vorhandene Module statt neuer Menüeinträge.
- Update-Check: asynchron, höchstens alle 12 h (letzter erfolgreicher Check gespeichert), dezenter Hinweis, nie ohne Zustimmung installieren, offline normal starten.
- Performance: messbar, große Ressourcen erst bei Bedarf, keine neuen Frameworks, keine Qualitätseinbußen.
- Aufwandsstufe niedrig, bei Komplexem mittel.

## Messung (Kopie ohne Nutzerdaten, 1920×1080, 100 %, Listen leer)

| Fenster | Ergebnis |
|---|---|
| maximiert (de, en, ru) | keine Seite scrollt |
| 1600×900 und 1536×800 (entspricht etwa 125 % Skalierung) | Start, Editor, Export scrollen vertikal |
| 1024×700 | vertikal und horizontal scrollbar (außer 3D) |

Benötigte Höhe: Start 927, Export 886, Editor 848–885, Einstellungen 748, Assets 735.
Start bis Fenster 1,8–2,8 s, Arbeitsspeicher 219 MB.

Beim Start geladen, obwohl noch nicht gebraucht:
- `numpy`: `check_worker` in FaceForge.pyw importiert `photocheck` sofort.
- `cv2`, `onnxruntime`: die Hardware-Erkennung der Einstellungsseite läuft beim Start.
- Einzeln gemessen: numpy 12 MB, cv2 22 MB, onnxruntime 37 MB.

## Update-Check (vorhanden, wird erweitert)

Vorhanden: Prüfung 1,5 s nach Start im Hintergrund, Versionsvergleich, keine Installation ohne Zustimmung, offline unschädlich.
Fehlt: 12-h-Abstand, gespeicherter Zeitpunkt und gespeichertes Ergebnis, sichtbarer Hinweis außerhalb der Einstellungen.

## Umgesetzt (A, B, C freigegeben; als 0.75.0 zur Veröffentlichung freigegeben)

Die Messung und der Update-Check oben beschreiben den Stand vorher.

- A: untere Seitenknöpfe auf Start, „Zum Export“, „Aktualisieren“ (Assets), „Credits“ und „Hilfe“ unter Einstellungen/Programm entfernt.
- B: nur noch das Game Center; es übernimmt Sider-Ziel, Überspringen nicht gebauter Faces und den `sider.ini`-Eintrag. Die Zusatzsicherung nach `_FaceForge_Sicherung` ersetzt das Journal mit Rückgängig; vorhandene Sicherungen bleiben.
- C: `clip_embed.py` und sechs Funktionen samt Tests entfernt. **Nicht** entfernt: `hair_embed.rerank`, `shape_model.uv_key` (Updater 0.70–0.74 lehnen geänderte Fassungen dieser Dateien ab).
- Hauptfenster: unter 930 px Seitenhöhe dichtes Layout. Bei 1536×800 scrollt keine Seite (de; vorher Start, Editor, Export). Editor hat dort praktisch keine Reserve.
- Update-Check: höchstens alle 12 h, nur erfolgreiche Prüfungen zählen, Hinweis unten rechts auch nach Neustart.
- Performance: Arbeitsspeicher nach Start 219 → 67 MB; Startzeit unverändert (ca. 1,5 s); CPU im Leerlauf unverändert 0,5 % eines Kerns.
- Tutorial Kap. 22 in 27 Sprachen; 382 Tests OK; Update von 28 Ständen (0.44 beta bis 0.74.0) auf ein Testpaket OK.

## Offen

- Vor dem Release: Version, Tag v0.74.0 in `.github/compat.ps1`, CHANGELOG, Release-Notes, Kettentest.
- Nicht geprüft: im Spiel, echter Sider-Ordner, andere Skalierungen und Grafikkarten, VRAM, Speicherfreigabe nach Schließen, lange Sitzungen.
- Bestehend: in „Zuletzt bearbeitete Faces“ wird „Noch nichts vorhanden“ abgeschnitten.
