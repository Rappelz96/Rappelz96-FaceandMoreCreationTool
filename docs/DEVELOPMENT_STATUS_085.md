# 0.85.0 – Team-Batch und Kamera-Reiter

Status: IMPLEMENTED, TESTED. IN-GAME NOT VERIFIED. Bericht: ANALYSE_084.md.

Probelauf: 4 Fotos, 2 Unterordner: 3 Gesichter in Team-Ordner gebaut, 1 mehrdeutiges nicht; zweiter Lauf
überspringt die 3. Kamera: Tasten, Regler und Ansicht im echten Fenster gleich. Die 3D-Zeichenlogik ist
unverändert; die Regler werden nur bei Änderungen und sichtbarem Reiter nachgeführt (nicht separat gemessen).

Foto und Licht: im echten Fenster geprüft (Foto deckt sich mit dem Kopf, folgt dem Zoom, freigestellte Fotos ohne
Kasten). Ausgeschaltet wird nichts geladen oder berechnet.

Teile: team_batch.py, team_batch_ui.py, camera_panel.py, viewport_photo.py (neu); FaceForge.pyw, workspace.py.
