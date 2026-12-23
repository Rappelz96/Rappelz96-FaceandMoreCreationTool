# Stand 0.76 – Augenfarbe (Zweig feature/0.76-eye-colour)

Status: im Spiel getestet und verworfen (siehe unten). Kein Programmcode geändert.

## Befund

- Der Augapfel kommt vom Spiel; `face.fpk` enthält keine Augapfel-Netze.
- Viele installierte Faces legen Augentexturen in ihren Ordner: `eye_sclera_bsm.ftex` (mit Iris), `eye.ftex`, `eye_bsm.ftex`. Die Modelle verweisen meist nicht darauf. Ob das Spiel sie per Dateiname lädt: IN-GAME NOT VERIFIED.
- Iris im Foto (`measures.iris_lab`): blond blaugrau; foto1, foto2, foto3, bonga dunkelbraun; marek (Irisradius 4,5 px) und martin (3,5 px) zu klein für eine Aussage.

## Spieltest

`..\Spieltest-Augenfarbe` (außerhalb des Repos, LIES-MICH.txt dort): Variante 1 = Sclera blau, eye grün, eye_bsm rot; 2–4 einzeln.

## Danach

- Lädt das Spiel eine Textur: eigene, selbst erzeugte Augentextur (`eyeballs.texture`) in wenigen Farbklassen; keine fremden Texturen ausliefern. Unter etwa 5 px Irisradius nichts ändern. Vorschau (`Scene.iris`) auf dieselbe Farbe setzen.
- Lädt es keine: Augenfarbe ist eine Spielerdaten-Einstellung; nichts in PES-Formate erfinden.

## Ergebnis Variante 1 (Screenshot des Nutzers, 2026-12-23)

IM SPIEL GESEHEN: blauer Ring um eine dunkle Irismitte; kein Grün, kein Rot. Schluss (noch zu bestätigen): `eye_sclera_bsm` wird geladen, die Irismitte zeichnet das Spiel selbst darüber. Variante 5 (Farbzonen, nur Sclera) klärt, welche Bereiche sichtbar sind.

## Ergebnis Variante 5 (Screenshot, 2026-12-23)

IM SPIEL GESEHEN: nur die äußere Zone (Radius 0,17–0,25 der Texturbreite) klar sichtbar. Die inneren Zonen überdeckt das Spiel mit einer dunklen Iris; sie scheinen nur schwach durch (Pixelmessung: Mitte bei Variante 5 wärmer/olivfarben gegenüber Variante 1). Vermutung, nicht geprüft: die dunkle Iris folgt der Augenfarbe aus den Spielerdaten (hier dunkelbraun).
Variante 6: selbst erzeugte Textur, blaugrau, zur Beurteilung der Natürlichkeit.

## Ergebnis Variante 6 (3 Screenshots, 2026-12-23)

IM SPIEL GESEHEN: natürlich, Augenweiß normal; der blaugraue Ring ist nah kaum erkennbar, auf normale Entfernung gar nicht. Variante 7: gleiche Textur mit deutlich hellerer Iris (noch nicht eingespielt).

## Ergebnis Variante 7 (3 Screenshots, 2026-12-23)

IM SPIEL GESEHEN (kein nahes Frontbild): kein Blau erkennbar. Fehler in der Testtextur 6/7: ab Radius 0,215 dunkler Irisrand, also genau in der sichtbaren Zone. Variante 8: helle Farbe bis 0,244, nur schmaler Rand (noch nicht eingespielt).

## Ergebnis Variante 8 (5 Screenshots, 2026-12-23) – Entscheidung

IM SPIEL GESEHEN (nahes Frontbild): nur ein sehr schmaler, blass blauer Saum am Irisrand, ohne Vergrößerung praktisch nicht erkennbar. Natürliche Farben über `eye_sclera_bsm` bringen damit keinen sichtbaren Nutzen. Vorgabe "nur aktivieren, wenn messbar und sichtbar": die Augenfarbe wird NICHT ins Face eingebaut. Nicht geprüft: ob die Augenfarbe aus den Spielerdaten die dunkle Irismitte steuert.

## 0.76.0: Facepack-Scan (Punkt 1 der Zusatzanforderungen)

IMPLEMENTED / TESTED (385+ Tests, Signaturvergleich 29.197 Faces identisch, 32 s → 9 s). IN-GAME NOT VERIFIED.

Ist-Zustand zuvor: Bibliotheksindex war schon persistent; die Pack-Verwaltung prüfte bei jedem Öffnen alle Ordner.

Offen (PLANNED), in dieser Reihenfolge: 2 Hardware-Presets (performance.py vorhanden), 3 Vollbild/3D-Workspace, 4 einheitlicher Fortschritt (eta.py, Fortschrittsbalken vorhanden), 5 Fenstergrößen/Dialoge (ui_style.apply_window_size vorhanden). Kleinere Reste bei 1: save_inventory liest den Cache (bei 29.000 Faces 57 MB) noch im UI-Thread.
