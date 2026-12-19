# FaceForge 0.50 Beta 1 – Handbuch / User guide

## Bestandsanalyse und Architektur

FaceForge verwendet weiterhin Python 3.12 und Tkinter/ttk. Die vorhandenen PES-Parser, Foto-/Landmark-Pipeline, FLAME-Anbindung, Blender- und Spieleexporte, Projektarchive und Update-Transaktionen bilden die Grundlage. Die bisherigen drei Themes und 27 Sprachdateien wurden beibehalten, neue Bedienelemente verwenden Übersetzungsschlüssel. Die Kernoberfläche greift auf ein gemeinsames Tk-Style-Modul zu. Native Fensterrundungen werden auf Windows mit DWM versucht, sofern die Plattform das unterstützt. Das alte v0.49.2-Installationsverzeichnis ist unabhängig von dieser Entwicklung.

### Assets, Haar und Bart

Im Assets-Tab zwischen Faces, Haaren und Bärten wählen. Suche, Kategorien, Farbfilter, Favoriten und Spenderübernahme bleiben verfügbar. Der Farbvergleich erzeugt zwei Vorschauen aus dem Original und einer virtuellen Farbänderung; ein gespeichertes Preset kann bei der Spenderübernahme angewendet werden. Eine separate Bartfarbe kann nur für unabhängig referenzierte Barttexturen verwendet werden. Bei gemeinsam genutzten Haar-/Barttexturen ist die Farbe gekoppelt. Eine Haar-/Bartkombination aus verschiedenen Mesh-Spendern wird nur über bereits bestehende kompatible Spendervarianten ermöglicht; beliebige getrennte Mesh-Mischungen erfordern weitere PES-spezifische Arbeit.

### Face-Packs

In **Assets → Face-Pack-Verwaltung** werden konfigurierte Bibliotheken rekursiv erkannt. Markiere Pack-Knoten oder einzelne Faces in der Tabelle, wähle alle, nur neue oder die manuelle Auswahl. Der Einstieg ist ursprünglich nur lesend: Game-Files werden nicht kopiert und nicht überschrieben; der Asset-Index und Importstatus werden in Data und cache gespeichert. Bei veränderten Dateisignaturen wird der Eintrag erneut geprüft. Inhaltsdubletten werden durch Dateistruktur/Größen vorgefiltert und anschließend SHA-256-geprüft. Ein importierter Bestand kann schrittweise ergänzt werden. Nach einem Import kann der Qualitätsbericht im Hintergrund geprüft und abgebrochen werden.

Die Einstellungen speichern Erkennung, Start-/Editor-Prüfung, automatische Übernahme, Bestätigung, Standardmodus, Überspringen bekannter Faces, Dubletten und Benachrichtigung.

### Qualitätsbericht und Reparatur

Der Bericht enthält OK, WARNING, ERROR und INFO, geprüfte Faces/Assets, Fehlerzahl, Dateipfade und Lösungsvorschläge. Native FPK/FMDL, lokale FTEX/DDS, Miniface im bekannten Exportlayout und Spendermerkmale werden geprüft. Optional werden Bild- bzw. Render-Landmarks für Augen-, Nasen-, Mund-, Symmetrie- und Gesichtsproportionen ausgegeben. Diese Werte dienen der Sichtprüfung und sind keine biometrische Bewertung. Ein Doppelklick öffnet den Dateiordner; JSON-Bericht kann gespeichert werden. Die einzige automatische Dateireparatur erstellt nach Bestätigung eine fehlende lokale FTEX aus einem byteidentischen FPK-Spender und eindeutiger Texturquelle. Vorhandene Dateien werden nie ersetzt. Änderungen werden in `Data/repair-history.jsonl` protokolliert. Ambivalente oder beschädigte Zuordnungen bleiben zur manuellen Prüfung offen.

### Leistung und Ressourcenmonitor

Unter **Einstellungen → Leistung und Hardware** kann Automatic, CPU oder GPU gewählt werden. OpenCV-OpenCL verwendet die vorhandene GPU bei geeignetem Bildfilter. Automatic misst CPU/GPU bei einer repräsentativen Bildgröße und merkt sich die schnellere, pixelidentische Variante. Bei fehlender GPU, Fehlschlag oder Energiesparmodus funktioniert der CPU-Pfad weiter. ONNX prüft verfügbare GPU-Provider, die bestehende CPU-Runtime wird weiterhin unterstützt. Der native PES-Rasterizer bleibt CPU-basiert. Keine neue Bibliothek ist nötig.

CPU-Threads begrenzen OpenCV und ONNX sowie die parallele Asset-Indexierung. Größere Bibliotheken nutzen maximal vier gleichzeitig geprüfte Donoren, damit RAM nicht unnötig vervielfacht wird. Das RAM-Limit unter den vorhandenen Einstellungen reicht jetzt bis 16 GB als Obergrenze für Haar-Nächste-Nachbarn-Berechnungen; es reserviert keinen RAM. Der tatsächliche Aufwand bleibt durch freien physischen RAM und Chunkgröße begrenzt. Vorschau-PNGs im Cache werden anhand des eingestellten Größenlimits aufgeräumt. Die optionale Systemgrafik zeigt die letzten 90 Sekunden CPU-, GPU- und RAM-Auslastung. NVIDIA-Telemetrie wird nur bei aktiviertem Monitor periodisch über ein verfügbares nvidia-smi abgefragt; ohne kompatible Telemetrie wird kein erfundener GPU-Wert angezeigt.

### Smart Update

Das bekannte Update-ZIP bleibt kompatibel. Ein Dry-Run zeigt neue, geänderte und unveränderte Programmdateien sowie geschützte Verzeichnisse. SHA-256-Prüfung, sichere Pfade, ZIP-Inventar, gesonderter Benutzerbereich und Journal bleiben erhalten. Unbekannte vorhandene Dateien dürfen bei abweichendem Hash nicht ersetzt werden. Normale Updates sichern und installieren nur betroffene Programmdateien. Einstellungen werden nur für notwendige ältere Settings-Migrationen gesichert; historische Vollbackups bleiben explizit nutzbar.

Optional: Releases können zusätzlich ein `-Update-Manifest.json` veröffentlichen, dessen GitHub SHA-256 geprüft wird. Der Downloader holt nur fehlende/geänderte Dateien aus dem Release-Tag, prüft jede Datei und baut lokal ein normales, erneut überprüftes Update-ZIP. Das Release-ZIP wird weiterhin für Offline- und ältere Installationen angeboten.

## Tests und Messungen

- Basis v0.49.2: 46 Regressionstests bestanden.
- Reale konfigurierte Bibliothek: 27.664 erkannte Faces in 14 Roots, 1 fehlende FPK, Metadateninventar 33,8 Sekunden. Die komplette visuelle Analyse sämtlicher Dateien wurde nicht ausgeführt.
- Native Probe 1410: Haare und Bart erkannt (Haarfarbe 59/49/41, Bartfarbe 57/48/41); realer Quality Report 10 OK, 0 WARNING, 0 ERROR, 15 INFO, texturnativer Vergleich mit sichtbarer Änderung in der Vorschau.
- Hardware: Intel Core i7-13620H, 16 logische Threads, NVIDIA RTX 4070 Laptop GPU, OpenCL meldet 8 GiB. ONNX-Runtime meldet CPU und Azure, keinen lokalen CUDA-/DirectML-Provider.
- Medianfilter 2048×2048 RGB, acht wiederholte OpenCV-Läufe: CPU 3,29 ms, OpenCL 5,61 ms, bisheriger Pillow-Filter einmal 886,34 ms. Ergebnisse pixelidentisch. Die Messung gilt für den einzelnen Filter, nicht für die Gesamterstellung.

## Bekannte Einschränkungen

Eine vollständige reale Mehrfoto-Stapel- und In-Game-Prüfung steht weiterhin aus. Die native Mesh-Verträglichkeit ist von den bereitgestellten Spielassets abhängig. Die Prüfung umfasst keine verbindliche Bewertung von Gesichtsattraktivität oder Identität. Die CPU-/GPU-Auswahl beschleunigt vorhandene geeignete Bildoperationen; rechenintensive native 3D-Operationen bleiben CPU-basiert. Benutzeroberflächentexte sind in allen 27 Ressourcen enthalten; längere neue Hinweise verwenden in mehreren Locales die englische Rückfallfassung. Ein Hardware-Monitor ist optional und zeigt Systemwerte, keine garantierte GPU-Auslastung jedes individuellen Kernels.
