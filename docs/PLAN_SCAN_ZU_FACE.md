# Plan: Weg „3D-Scan → PES-Face“ (nur Plan, noch kein Code)

Stand: nach v0.69.2 + Ergänzungen. Status der Funktion: PLANNED.

## Ziel
Aus einem 3D-Kopfscan (OBJ/PLY, optional mit Textur) einen PES-Face-Ordner erzeugen, dessen Haut-Mesh die Form des Scans trägt. Es entsteht ein neuer Face-Ordner, kein Original wird verändert.

## Belegte Grundlagen (geprüft, nicht angenommen)
- **MeshMonk** (Apache-2.0, PyPI `meshmonk` 0.3.0): legt eine Vorlage per starrer, dann nichtstarrer Registrierung auf eine Zieloberfläche (`meshmonk.pyramid_register(floating, target)` → `aligned_vertices`). Windows-Wheel für Python 3.12 (`cp312-abi3-win_amd64`) vorhanden. Quelle: PyPI-Seite.
- **AutoFaceMonker** (MIT) zeigt denselben Ablauf mit MediaPipe-Landmarken für die Ausrichtung (Procrustes). Es verlangt einen 3D-Scan als Ziel, ein Foto genügt nicht.
- **Eigene Bausteine**: das Haut-Mesh `MESH_face_high_2` (ca. 1788 Punkte, UV-Layout bei allen Köpfen gleich: `shape_model.reorder`), `reshape.apply_field` (Verschiebung aller Modelle/Knochen/Normalen eines Face), `phototex` (Textur aus Foto), `delivery`/`export_check` (Ausgabe, Prüfung), Face-Ordner nur über Kopie (`texture_studio`-Muster).

## Arbeitspakete
| # | Paket | Module | Aufwand | Abhängigkeit | Risiko | Test |
|---|---|---|---|---|---|---|
| S1 | Scan laden (OBJ/PLY), Einheiten/Skalierung und Lage prüfen, Löcher/Rauschen melden | neu `scan_io.py` (trimesh nur optional) | klein | – | Scan-Einheiten (mm/m) | Unit-Tests mit Würfel/Kugel, echte Scans |
| S2 | Starre Ausrichtung Vorlage→Scan (Landmarken aus gerendertem Scan via MediaPipe, sonst manuelle 5 Punkte) | neu `scan_align.py`, `landmarks` | mittel | S1 | Landmarken auf Scans ohne Textur unzuverlässig | Abstandsmessung nach Ausrichtung |
| S3 | Nichtstarre Registrierung (MeshMonk) der Vorlage = Haut-Mesh des gewählten Basis-Face auf den Scan | neu `scan_register.py`; Paket `meshmonk` optional in eigener Umgebung | mittel | S2 | Native Abhängigkeit, Größe, Windows-Build | Restabstand Vorlage↔Scan (mm), Netzqualität (Dreiecksflächen) |
| S4 | Ergebnis als Verschiebungsfeld auf das Face anwenden (Augen/Mund/Ohren folgen über `apply_field`, Hals bleibt am Körper) | `reshape` (nur nutzen), neu `scan_apply.py` | mittel | S3 | Grenzbereich Hals/Haaransatz, Mund-Innenseite | Nachprüfung `inspect_face_folder`, Sichtprüfung 3D |
| S5 | Textur: aus Scan-Textur (UV) oder Foto-Projektion, sonst Basis-Textur behalten | `phototex`, `skintone` | gross | S4 | Nähte, Licht im Scan | Vergleich Textur vor/nach |
| S6 | Oberfläche: Fenster „Scan importieren“, Vorschau Scan gegen Ergebnis, Prüfung vor dem Schreiben, nur in neue Kopie | neu `scan_ui.py`, `export_check` | mittel | S1–S4 | – | Fenster mit echten Daten durchklicken |
| S7 | Tutorial/Tour 27 Sprachen, Doku, Testbericht | `docs/tutorial` | klein | S6 | – | `test_tutorial` |

## Vorbedingungen / offene Fragen an dich
1. Hast du 3D-Scans (OBJ/PLY) zum Testen? Ohne echte Scans kann ich nur mit künstlichen Formen prüfen (z. B. ein verformter Spenderkopf als „Scan“), das belegt die Mathematik, aber nicht die Praxis.
2. Soll `meshmonk` als optionale Zusatzinstallation laufen (nur wenn der Scan-Weg benutzt wird, wie `moderngl`)? Das hält die Basis-Installation klein und das Update kompatibel.
3. Textur zunächst nur aus Foto/Basis (S5 später)?

## Risiken
- Scans haben selten dieselbe Lage/Einheit wie PES-Köpfe; ohne gute Ausrichtung scheitert die Registrierung.
- Haare, Ohren, Hals im Scan stören; die Vorlage deckt nur die Gesichtshaut ab, das Ziel muss auf den Gesichtsbereich beschnitten werden (macht AutoFaceMonker dokumentiert genauso).
- Neue native Abhängigkeit: eigene Umgebung/optionales Paket, Kompat-Check der älteren Updater beachten (neue Dateien sind unkritisch, geänderte Bestandsdateien nicht).
- Im Spiel nicht geprüft: jede erzeugte Form braucht einen Spieltest, nur auf dein Wort.

## Nicht Teil dieses Plans
Foto → Kopf (bleibt wie heute), Mimik aus Scans, Haare aus Scans.
