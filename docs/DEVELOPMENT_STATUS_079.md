# Stand 0.79 (Version 0.79.0)

## Punkt 4: einheitlicher Fortschritt – IMPLEMENTED / TESTED

Zentrales System erweitert (`begin_activity` / `end_activity` / neu `activity_progress`, Fußzeile):
- Echte Prozentanzeige, wo gezählt wird (Face-Prüfung, Export in Ordner); sonst laufender Balken ohne Zahl.
- Ergebnis 8 s sichtbar: "✓ fertig" oder "✗ Fehler" (auch im Protokoll); vorher stand bei Fehlern "fertig".
- Projektaktionen (Speichern, Import, Export, Reparatur, Team) nutzen die Fußzeile mit.
- Installation ins Spiel: eigener Balken je Face.

Vorhandene eigene Balken (Pack-Verwaltung, Frisur-Tausch, Stapel-Dialoge, Retusche, 3D-Laden, Update) unverändert.
Offen: ZIP-Export, Blender-Export/-Import ohne Prozent (kein Zähler vorhanden); Speichern des Pack-Cache läuft noch im UI-Thread.

## Danach (PLANNED)
Punkt 5 kompakte Dialoge.
