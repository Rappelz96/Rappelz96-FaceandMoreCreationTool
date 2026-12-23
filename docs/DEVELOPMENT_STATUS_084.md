# 0.84.0 – Spielerzuordnung und eigene Frisur

Status: IMPLEMENTED, TESTED (Unit-Tests, echte Player.bin, 4 echte Builds, Fensterlauf). IN-GAME NOT VERIFIED.

## Ausgangslage
0.83.1 hatte keine Frisurenzuordnung nach Name/ID: Die Frisur wurde nur nach Aussehen gewählt, der eigene Kopf
des Spielers war bei der Basis ausgeschlossen. Entscheidung des Nutzers: Spielerzuordnung verbessern UND eigene
Facepack-Frisur übernehmen.

## Messung (Player.bin mit 73.823 Spielern, 2.500 künstlich erzeugte Dateinamen, Startwert 84)
| Dateiname | n | 0.83.1 richtig / falsch | 0.84.0 richtig / falsch |
|---|---|---|---|
| ID_Name | 300 | 300 / 0 | 300 / 0 |
| Vorname_Nachname | 300 | 275 / 0 | 276 / 0 |
| Nachname_Vorname | 300 | 275 / 0 | 276 / 0 |
| zusammengeschrieben | 300 | 0 / 0 | 276 / 0 |
| Initiale + Nachname | 300 | 204 / 0 | 224 / 0 |
| Name + "face HD 2024" | 300 | 0 / 300 | 276 / 1 |
| ue statt ü | 150 | 0 / 0 | 146 / 0 |
| Sonderbuchstaben | 150 | 45 / 2 | 144 / 0 |
| Tippfehler | 100 | 5 / 0 | 19 / 0 (70 weitere angeboten) |
| nur Nachname | 300 | 136 / 0 | 136 / 0 (150 weitere angeboten) |
| Summe | 2500 | 1240 / 302 | 2073 / 1 |

Die Dateinamen sind aus der Spielerliste abgeleitet, nicht vom Nutzer gesammelt.
Zeit je Foto: 83 ms -> 2,0 ms; Nachschlagetabellen 0,6 s und ca. 60 MB, nach dem Hinzufügen wieder frei.

## Teile
faceforge/player_match.py (neu), FaceForge.pyw (Anzeige, Speicher, Option), tools/photo2face.py (--own-hair),
tests/test_player_match.py.
