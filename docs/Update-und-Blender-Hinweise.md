# FaceForge – Render-Schalter, Status und Export

Im Hauptfenster lassen sich **Ergebnis rendern** und **Frisuren rendern** vor dem Start ein- und ausschalten. Die Einstellung wird gespeichert. Beide Schalter sind beim ersten Start dieser Version ausgeschaltet. FLAME 2023 Open und die 3D-Lichtkorrektur sind eingeschaltet, wenn das FLAME-Modell vorhanden ist.

Mit deaktivierten Render-Schaltern erzeugt FaceForge keine Ergebnisbilder oder Frisurenkacheln. Die internen Ansichten zur Landmark-Erkennung bleiben Teil der Kopfform- und Texturberechnung. Nachbearbeitung ist auch ohne Ergebnisbild möglich. Dafür wird das Originalfoto angezeigt.

Nach einem einzelnen erfolgreichen Build bietet ein Dialog die Nachbearbeitung an. Bei einem Fehler steht eine Erklärung in der gewählten Sprache im Log. Der Fehlercode und der Pfad zur vollständigen technischen Protokolldatei bleiben sichtbar. Die Protokolle liegen unter Ausgabe/logs.

Die Auswahl „automatischer Basiskopf“ funktioniert in allen 27 Sprachen. Bereits gespeicherte übersetzte Auswahlwerte werden beim Laden normalisiert.

## Export ohne Sider

**Markierte Faces exportieren …** kopiert fertige Gesichter in einen frei gewählten Ordner. Die unter Einstellungen ausgewählte Struktur gilt auch hier. Bereits vorhandene Spielerordner werden nach Zustimmung mit einem eindeutigen Sicherungsnamen aufbewahrt.

**Als Spielordner-ZIP exportieren …** enthält die Struktur Asset/model/character/face/real/ID sowie vorhandene Minifaces. Dieses ZIP eignet sich für die Weitergabe und als Ausgangspunkt für eine CPK-Erstellung. Wenn das Spiel Faces aus CPK-Archiven lädt, wird zusätzlich ein geeignetes CPK-Werkzeug für den Import benötigt. Ein Kopieren in einen beliebigen Spielordner aktiviert die Gesichter noch nicht automatisch.

## Blender-Arbeitskopie

Zusätzlich zu FaceForge werden benötigt

- **Blender 4.5 oder neuer**
- **PES Face/Hair Modifier** als installiertes und aktiviertes Blender-Add-on
- Die zum gewählten Add-on gehörenden Windows-Hilfsprogramme für FPK- und Texturkonvertierung

1. In FaceForge einen fertigen Spieler markieren und **Blender-Kopie exportieren …** wählen.
2. Das erzeugte ZIP in einen eigenen beschreibbaren Ordner entpacken.
3. In Blender unter **Edit → Preferences → Add-ons → Install from Disk** das Add-on-ZIP installieren und aktivieren.
4. Die 3D-Seitenleiste mit **N** öffnen. Unter **PES Tools** die Datei ID/#Win/face.fpk importieren.
5. Modelle bearbeiten und mit dem Add-on wieder als PES-Dateien exportieren.

Die Arbeitskopie enthält die originale FPK-Datei, einzeln entpackte FMDL-Dateien, vorhandene face_diff.bin-Daten und FTEX-Texturen. Die Anleitung im ZIP erscheint zusätzlich in der gewählten FaceForge-Sprache.

Externe Frisuren benötigen passende UVs, Farb- und Transparenztexturen, PES-Materialien und Knochenzuweisungen. Eine heruntergeladene OBJ- oder FBX-Frisur muss in Blender an den Kopf angepasst werden.

Der Arbeitskopie-Export wurde auf Byte-Gleichheit mit dem FaceForge-Build geprüft. Ein vollständiger Import-/Export-Durchlauf in Blender und ein Test im Spiel stehen aus.
