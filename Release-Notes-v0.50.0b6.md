# FaceForge v0.50.0b6 – Beta 6

## Wichtige Fehlerkorrekturen
- Beim Speichern der Einstellungen bleiben Größe und Position des aktuell geöffneten Haupt- oder Editorfensters erhalten.
- Bildverbesserung: RGB-Bilder ohne Alphakanal können auch beim Vergrößern verarbeitet werden. RGBA-, LA- und Palettenbilder behalten die Transparenz.
- Face Pack Manager: OK-Schaltfläche neben Abbrechen. Sie ist während laufender Hintergrundaufgaben deaktiviert und schließt anschließend ohne erneute Indexierung.

## Native PES-Augenparameter
- Neuer Augen-Editor im 3D Workspace für Augapfelgröße, horizontale/vertikale Ausrichtung und Position von rechtem und linkem Auge.
- Es werden nur die verifizierten Augenfelder in `face_diff.bin` (FACE Version 5) geändert. Andere Bytes und Modellinhalte bleiben erhalten.
- Vor dem Speichern wird `face.fpk` mit Zeitstempel im Ordner `FaceForge-backups` gesichert.

## Hinweise
- Die eigentliche Augapfel-Geometrie wird vom Spiel bereitgestellt. Sie wird von der FaceForge-3D-Vorschau derzeit nicht gerendert.
- Größe, Sitz, Schattierung und optisches Ergebnis müssen im Zielspiel geprüft werden. Dies ist ein Beta-Release und keine Aussage über bereits erfolgte In-Game-Abnahme.
- Bestehende Windows-Beta-5-Installationen können das Update-ZIP über **Einstellungen → FaceForge-Updates → Update aus ZIP installieren** einspielen.
- Für eine Neuinstallation steht das vollständige Windows-Paket als separater Download bereit.
