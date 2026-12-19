# FaceForge Asset Browser

Der Tab **Assets** durchsucht die in den Einstellungen eingetragenen PES-Face-Ordner. Beim ersten Öffnen und bei geänderten Ordnern wird die Liste aktualisiert. **Aktualisieren** prüft die Dateistände erneut. **Cache neu aufbauen** erzwingt eine erneute Prüfung und entfernt gespeicherte Vorschaubilder.

- **Gesichter** zeigt die gefundenen Ordner mit Spieler-ID, FPK-Modellen, Dateien und Prüfhinweisen. Mehrere Ordner mit derselben Spieler-ID bleiben auswählbar und werden markiert.
- **Frisuren** zeigt native Hair-Modelle und erkennbare Bald-Varianten. Typ, Bart und Haarfarbe nutzen vorhandene PES-Spendermerkmale, soweit sie ermittelt werden können. Farbe und Frisurentyp sind Schätzungen. Bei ungültigen oder unklassifizierten Spendern bleibt die Übernahme gegebenenfalls gesperrt.
- Suche und Filter wirken auf die gesamte Bibliothek. Mit den Pfeilen wechselst du zwischen Seiten. Die Vorschau zeigt eine gerenderte Modellansicht.
- Der Stern speichert einen Favoriten. Über das Kategorienfeld kannst du einem Eintrag einen eigenen Namen für den Kategoriefilter geben. Leeres Speichern entfernt die Zuordnung.
- **Als Basisgesicht verwenden** oder **Als Haarspender verwenden** übernimmt die Auswahl in die bestehenden Felder der Fotoansicht. Die gewohnte Erstellung, der Editor und der Export folgen danach. Die Übernahme aktualisiert „Zuletzt verwendet“.

Favoriten, Kategorien und Verlauf liegen in `Data/asset-library.json`. Der nach Dateistand aktualisierte Index und die PNG-Vorschauen liegen in `cache/asset-library`. Ein neuer Scan liest die Bibliothek. Die PES-Quelldateien werden dabei nicht verändert.
