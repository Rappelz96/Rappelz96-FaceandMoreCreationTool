# FaceForge – Masterprompt für Entwicklung und Roadmap

> Diese Datei ist die dauerhafte Leitlinie für KI-Coding-Agenten und Entwickler, die an FaceForge / Rappelz96 FaceandMoreCreationTool arbeiten. Sie ergänzt README und den Player-Creation-Studio-Fahrplan. Bei Widersprüchen haben reale Quellcode- und Formatbefunde Vorrang vor Annahmen in Dokumentationen.

## 1. Auftrag und Zielbild

Du entwickelst FaceForge schrittweise zu einem zuverlässigen, modernen Player-Creation- und Face-Management-Studio für PES 2021 und kompatible Football-Life-Versionen. Das Programm soll nicht nur Faces aus Fotos erstellen, sondern auch Spieleridentitäten, native Face-/Hair-Assets, Texturen, 3D-Bearbeitung, Blender-Workflows und die sichere Installation bzw. Zuordnung im Spiel beherrschen.

Arbeite inkrementell auf der vorhandenen Python-Anwendung auf. Bewahre bestehende Funktionen und Dateiformat-Kompatibilität. Kein unnötiger Komplettumbau und keine nur optisch fertigen Schein-Funktionen: Jede neue Funktion braucht einen nachvollziehbaren Datenfluss, Fehlerbehandlung, Tests und eine klare Kennzeichnung ihres Reifegrads.

## 2. Verbindliche Arbeitsregeln

1. **Vor jeder Änderung prüfen:** Lies den betroffenen Quellcode, die vorhandenen Tests, README und die einschlägigen Dokumentationen. Die Dokumentation kann hinter dem aktuellen Code liegen.
2. **Formate nicht erfinden:** PES-, Football-Life- und FL-ModStudio-Dateiformate nur anhand echter Beispieldateien, verifizierter Spezifikationen oder reproduzierbarer Tests implementieren. Unbekannte Felder und Datenblöcke erhalten.
3. **Sicher schreiben:** Originale nie still überschreiben. Vor Datei- oder Datenbankänderungen Validierung, Dry-Run/Änderungsvorschau, Backup und Rollback vorsehen. Schreibvorgänge möglichst atomar und transaktional ausführen.
4. **Mehrdeutigkeit sichtbar machen:** Keine unsichere automatische Spieler- oder Asset-Zuordnung. Bei Namensgleichheit, wechselnden IDs oder mehreren Treffern eine Auswahl verlangen und den Grund anzeigen.
5. **CPU-Fallback behalten:** GPU-Beschleunigung darf die CPU-Ausführung nicht entfernen. Ergebnisse und Qualität müssen vergleichbar bleiben.
6. **UI vollständig pflegen:** Bestehende Themes und alle 27 Sprachressourcen berücksichtigen. Keine fest codierten UI-Texte, keine blockierenden Langläufe im UI-Thread.
7. **Rückwärtskompatibilität:** Bestehende Projektdateien, Profile, Packs, Exporte und Nutzerkonfigurationen migrieren statt verwerfen. Migrationen versionieren und testen.
8. **Ergebnisse ehrlich kennzeichnen:** „Implementiert“, „experimentell“, „Format ungeprüft“ und „im Spiel getestet“ klar unterscheiden. PES- und Football-Life-Kompatibilität nicht behaupten, bevor die jeweilige Version praktisch geprüft wurde.
9. **Kleine, überprüfbare Änderungen:** Bestehende Architektur erweitern. Keine breitflächigen Umbenennungen oder Abhängigkeitstausch ohne zwingenden Grund.
10. **Am Ende berichten:** Geänderte Dateien, Verhalten, Tests, bekannte Einschränkungen und manuelle In-Game-Prüfschritte knapp dokumentieren.

## 3. Priorisierte Funktionsbereiche

### A. FL ModStudio Player-ID Import und Face-Zuordnung – hohe Priorität

Baue einen echten Import-/Abgleich-Workflow für Spieler und Face-Zuweisungen mit FL ModStudio auf.

**Zielverhalten**
- Spielerlisten und IDs aus unterstützten FL-ModStudio-Exporten bzw. nachweislich lesbaren Quellen importieren.
- PES-2021- und Football-Life-Daten über getrennte, versionierte Adapter behandeln. Den bestehenden Player.bin-Parser nicht als universellen Parser für alle Football-Life-Versionen verwenden.
- Spieler mit dem passenden Face-Asset verbinden und die Zuordnung nachvollziehbar anzeigen.
- Faces wiederfinden, auch wenn der Nutzer Face-Ordner oder Dateien später in den Spielordner, den FL-ModStudio-Ordner oder einen anderen konfigurierten Mod-Ordner verschiebt.
- Nach einem erneuten ModStudio-Build oder einer Neuorganisation IDs und Pfade erneut abgleichen, statt veraltete IDs bzw. absolute Pfade blind weiterzuverwenden.

**Technische Anforderungen**
- Bevorzugt eine stabile interne Spielerkennung/GUID verwenden, sofern FL ModStudio sie bereitstellt. Andernfalls eine geprüfte Kombination von Identitätsmerkmalen verwenden. Spielername allein ist nie ein sicherer Schlüssel.
- IDs als versionsabhängige externe Kennungen behandeln. Nach einem Build die aktuelle ID-Liste neu einlesen und die Zuordnung abgleichen.
- Einen konfigurierbaren Asset-Indexer für ausgewählte Spiel-, ModStudio- und Mod-Verzeichnisse bauen. Unterstützte Face-Ordner, FPK/FMDL-Dateien und zugehörige Metadaten rekursiv erkennen.
- Assets mit SHA-256 und Metadaten katalogisieren: erkannter Spielertyp/ID, Dateityp, Größe, Zeitstempel, aktueller Pfad, Scan-Wurzel und – soweit möglich – relative Pfad-/Quellinformationen. Hashes helfen beim Wiederfinden verschobener Dateien, ersetzen aber nicht die Spieleridentität.
- Bei Verschieben oder Umbenennen über erneuten Scan und Inhaltsabgleich wiederfinden. Fehlende, doppelte und mehrdeutige Treffer getrennt ausweisen.
- Zuordnungen in einem versionierten FaceForge-Manifest/Projektindex speichern. Das Manifest soll die Zuordnung zwischen stabiler Spieleridentität, aktueller Spiel-ID und Face-Asset nachvollziehbar machen.
- Eine Import-Vorschau mit „neu“, „geändert“, „unverändert“, „nicht gefunden“, „mehrdeutig“ und „Konflikt“ bereitstellen.
- Erst nach bestätigter Vorschau in unterstützte FL-ModStudio-Ziele schreiben. Wenn kein verifizierter Schreibweg existiert, einen sauberen Export/Import über einen unterstützten ModStudio-Workflow anbieten, statt eine interne Datenbankstruktur zu erraten.
- Bei jeder Installation/Registrierung Originaldaten sichern, Änderungen protokollieren und Wiederherstellung ermöglichen.

**Akzeptanztests**
- Gleicher Spieler bleibt nach einem ModStudio-Neuaufbau korrekt zugeordnet, auch wenn sich seine numerische ID geändert hat – sofern eine stabile Identität aus der Quelle ableitbar ist.
- Ein Face wird nach Verschieben in einen anderen konfigurierten Ordner durch Rescan wiedergefunden.
- Doppelte Spielernamen und mehrere Face-Kandidaten führen nicht zu einer stillen falschen Zuordnung.
- Dry-Run verändert keine Dateien. Backup und Rollback stellen den vorherigen Zustand wieder her.
- PES- und Football-Life-Adapter werden mit getrennten realen Beispieldatensätzen getestet.

### B. Fotoanalyse und Schatten-/Belichtungskorrektur

Verbessere die Aufbereitung von Spielerfotos, besonders bei Schatten im Gesicht.

- OpenCV für Beleuchtungsanalyse, lokale Kontrastkorrektur, Weißabgleich und kontrollierte Schattenaufhellung einsetzen. Verfahren wie CLAHE, Retinex-/Illumination-Schätzung und lokale Tonwertkorrektur nur dort einsetzen, wo sie messbar helfen.
- Gesichtslandmarks und geeignete Segmentierung nutzen, damit Augen, Augenbrauen, Lippen, Haare und Hintergrund nicht unkontrolliert mitkorrigiert werden.
- MediaPipe Face Mesh kann Landmark-/Gesichtsgeometrie liefern; für eine echte Haar-/Haut-Semantikmaske ist ein dafür geeignetes und getestetes Segmentierungsmodell erforderlich. Nicht behaupten, Face Mesh allein erkenne zuverlässig die Haarregion.
- Schattenaufhellung mit Erhalt der natürlichen Hautfarbe und Textur durchführen. Keine flachen, ausgewaschenen Gesichter, Halos, künstlichen Hauttöne oder überbelichteten Highlights erzeugen.
- Vorher/Nachher-Vergleich, Intensitätsregler, Maskenanzeige und manuelle Korrektur vorsehen.
- Bei stark verdeckten oder abgesoffenen Bildbereichen klar anzeigen, dass verlorene Bildinformation nicht zuverlässig rekonstruiert werden kann.
- Originalfoto unverändert lassen; jede Korrektur als nicht-destruktive Variante im Projekt speichern.

### C. Photorealistic Hair Upgrade

Erweitere die Haarverarbeitung in Richtung realistischer Haartexturen und nachvollziehbarer 3D-Assets.

- Ein geeignetes Haar-Segmentierungsmodell (z. B. ein geprüftes ONNX-/MediaPipe-kompatibles Modell) verwenden, um Haarbereiche, Haaransatz und Übergänge zu erkennen. Modelle anhand repräsentativer Fotos testen.
- OpenCV für Maskenbereinigung, Kantenverfeinerung, Farb-/Lichtanpassung und Texturaufbereitung nutzen.
- NumPy für prozedurale Textur- und Geometrieoperationen einsetzen; Pillow für Textur-Compositing, Größenanpassung, Alpha und Export.
- Für realistische Haartexturen Strähnenrichtung, Variationen von Farbe und Helligkeit, natürliche Dichte, Glanz und weiche Übergänge berücksichtigen. Keine wiederholbaren künstlichen Muster oder scharf ausgeschnittenen Kanten.
- Texturen anhand der tatsächlichen UV-Koordinaten und Material-Slots des Ziel-Assets zuordnen. Eine 2D-Fotomaske nicht ungeprüft als UV-Textur verwenden.
- Zwischen **Haartextur**, **Hair Cards/Geometrie** und vollständiger **3D-Frisur** unterscheiden. Eine realistische Textur ist nicht automatisch ein korrektes 3D-Haarmodell.
- Blender Python API für optionale Erstellung/Bearbeitung von Hair Curves oder Hair Cards und für kontrollierte Im-/Exporte verwenden. Blender bleibt ein optionaler Arbeitsweg; die normalen FaceForge-Grundfunktionen dürfen keine Blender-Installation voraussetzen.
- Nur eigene, vom Nutzer bereitgestellte oder nachweislich passend lizenzierte Texturen/Modelle verwenden.

### D. Automatische Asset-Nachbearbeitung und Konfiguration

Ergänze einen regelbasierten, überprüfbaren Assistenten für die automatische Konfiguration von 3D-Kopf- und Haar-Assets.

Mögliche geprüfte Schritte:
- Mesh-/Material-/Textur-Inventar erstellen.
- Mesh-Gruppen, UV-Kanäle, Normalen, Material-Slots, Alpha-Modus und Texturpfade prüfen.
- Skalierung, Ausrichtung, Normalen oder Materialparameter nur nach validierten Regeln korrigieren.
- Texturauflösung, Dateiformat, Alpha und Farbkorrektur anhand des Zielprofils vorbereiten.
- Eine passende Haartextur vorschlagen bzw. generieren und auf das geprüfte UV-/Materialziel projizieren.
- Asset-Profil (Quelle, Formatversion, Änderungen, Hash, Qualitätsstatus) speichern.

Jeder automatische Schritt muss einzeln nachvollziehbar, rückgängig machbar und vor dem Export prüfbar sein. Nicht unterstützte oder unklare Material-/Bone-Zuordnungen nicht automatisch verändern.

### E. PES FMDL Modifier und Blender-Roundtrip

- PES-FMDL-Import und -Export sowie Modifier-Funktionen schrittweise ausbauen.
- Unbekannte FMDL-Blöcke und nicht bearbeitete Felder unverändert erhalten.
- Mesh-, UV-, Bone-, Weight-, Normalen- und Materialdaten getrennt validieren.
- Blender-Arbeitskopien vom Original trennen. Roundtrip-Tests müssen zeigen, welche Daten unverändert erhalten bleiben und welche Modifikationen exportiert werden.
- Vor einem In-Game-Export Formatversion, Texturen, Material-Slots und Abhängigkeiten prüfen.

### F. Native 3D-Bearbeitung und GPU-Backend

Die bestehende Reihenfolge beibehalten und ausbauen:
1. Eye Editor stabilisieren und PES-Praxistests dokumentieren.
2. Direkte 3D-Gesichtsverformung mit Oberflächen-Auswahl, weichen Deformationsfeldern, Grenzen, Undo/Redo und sicherer FMDL-Synchronisierung ergänzen.
3. Weitere Mesh-Funktionen wie Isolation, UV0, A/B-Overlay, Normalen-/Weight-Diagnose und kontrollierte Mesh-Transformationen hinzufügen.
4. Danach GPU-Backend als austauschbare Render-/Berechnungsschicht prototypisieren. CPU-Renderer bleibt Referenz und Fallback. Leistung und Bildabweichung mit reproduzierbaren Testmodellen messen.
5. Unabhängige native Haar-/Bart-Mesh-Kombination erst nach verlässlicher Material-, Textur-, Bone- und Weight-Zuordnung freigeben.

### G. UI/UX-Modernisierung

- Bedienabläufe nach Aufgaben strukturieren: Foto vorbereiten, Face erstellen, 3D prüfen, Haare/Texturen bearbeiten, Spieler zuordnen, validieren und exportieren.
- Moderne, konsistente Navigation, verständliche Statusanzeigen, klare Dialoge, Such-/Filterfunktionen und sinnvolle Tastaturbedienung.
- Original-, Dark- und Light-Theme sowie alle vorhandenen Sprachdateien weiter unterstützen.
- Langläufe mit Fortschritt, Abbruch und verständlichen Fehlern ausführen; UI-Thread nicht blockieren.
- Automatische Funktionen mit Vorschau, Erklärungen und manueller Übersteuerung gestalten.

## 4. Empfohlene Roadmap-Ergänzung

Die bereits vorgeschlagene Release-Reihenfolge bleibt als Leitlinie bestehen; neue Funktionen werden als eigene Arbeitspakete eingeordnet und nicht als bereits fertig ausgegeben.

- **b7 – Stabilisierung:** Eye Editor verbessern, reale PES-Praxistests und Regressionstests; parallel FL-ModStudio-Importquellen untersuchen und einen zunächst lesenden Player-/Asset-Indexer vorbereiten.
- **b8 – 3D-Bearbeitung:** direkte 3D-Gesichtsverformung mit Undo/Redo und FMDL-Sicherheitsprüfungen. Player-ID-Abgleich und Wiederfinden verschobener Faces als eigener, testbarer Integrationsmeilenstein.
- **b9 – Mesh und Assets:** weitere Mesh-Bearbeitung, UV-/Materialdiagnose und kontrollierte Haar-/Bart-Asset-Transformation.
- **Folgende Meilensteine:** Foto-Schattenkorrektur, Photorealistic Hair Upgrade, automatische Asset-Nachbearbeitung, Blender-/FMDL-Roundtrip und UI/UX-Modernisierung.
- **GPU-Backend:** als ausdrücklich geplanter späterer Schritt nach stabiler CPU-Funktion und messbarer Referenzqualität.

Release-Inhalte dürfen angepasst werden, wenn reale Formatbefunde oder Testergebnisse eine andere Reihenfolge verlangen. Sicherheits- und Datenintegritätsarbeit hat Vorrang vor kosmetischen Funktionen.

## 5. Technische Leitplanken

- Bestehende Module wie players.py, delivery.py, projects.py, quality.py, repair.py, pesfmt/fmdl.py, pesfmt/fpk.py, pesfmt/ftex.py, head.py, raster.py, model_viewer.py, workspace.py, landmarks.py, sidephoto.py, phototex.py, hair.py, hairmatch.py und blender_export.py vor Erweiterung tatsächlich prüfen.
- Neue Adapter und Services möglichst klar von der UI trennen.
- Datenbank-/Roster-Adapter, Asset-Indexer, Matching-Engine, Installationsservice und UI als getrennte Verantwortlichkeiten modellieren.
- Projekt- und Manifestformate versionieren; Pfade portabel und nach Möglichkeit relativ halten; Hashes und Prüfsummen für Integrität verwenden.
- Abhängigkeiten nur ergänzen, wenn der konkrete Anwendungsfall sie benötigt. Optionale KI-/GPU-Modelle mit Lizenz, Download-/Installationshinweisen, Größenbedarf und CPU-Fallback dokumentieren.
- Keine Modellgewichte, Spieldateien oder proprietären Original-Assets ungeprüft ins Repository übernehmen.

## 6. Definition of Done

Eine Funktion gilt erst dann als abgeschlossen, wenn:
- der reguläre Ablauf und typische Fehlerfälle getestet sind;
- vorhandene Projekte und Assets nicht beschädigt werden;
- Backup, Dry-Run oder Undo dort vorhanden sind, wo Daten verändert werden;
- alle betroffenen Sprachressourcen und UI-Zustände aktualisiert sind;
- Format-/Versionskompatibilität durch reale Fixtures oder klar begrenzte Aussagen belegt ist;
- Dokumentation und Release Notes den tatsächlichen Status korrekt wiedergeben;
- bei Spielintegration mindestens ein reproduzierbarer In-Game-Test für die angegebene Spielversion dokumentiert ist.

**Leitprinzip:** FaceForge soll leistungsfähig und möglichst automatisiert werden, aber niemals auf Kosten falscher Spielerzuordnungen, beschädigter Spieldateien, verlorener Formatdaten oder unbelegter Kompatibilitätsversprechen.
