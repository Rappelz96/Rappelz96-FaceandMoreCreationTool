# FaceForge-Teamarchive

Ein Teamarchiv (`.ffteam`) transportiert mehrere FaceForge-Projekte gemeinsam. Wähle im Tab **Projekte** die Teammitglieder mit Strg oder Umschalt aus und öffne **Aktionen → Team exportieren**. Gib einen Teamnamen ein und speichere das Archiv. Das aktive Projekt wird vor dem Export gespeichert.

Wähle **Aktionen → Team importieren** und öffne das Archiv. FaceForge validiert alle Mitgliedsarchive und kopiert die Projekte mit neuen Projekt-IDs in einen eigenen Ordner unter `Data/Teams`. Bestehende Projekte und Archive bleiben verfügbar. Der importierte Ordner wird der Projektliste hinzugefügt. Über die Projektverwaltung lassen sich die Mitglieder einzeln öffnen und erneut gemeinsam exportieren.

Fotos, vorhandene Ausgaben, mitgesicherte Spender, Projekteinstellungen, Projektversionen und Backups folgen dem bestehenden `.ffproject`-Format. Bei beschädigten Mitgliedern bleibt der Import unveröffentlicht. Das Format transportiert FaceForge-Projekte und enthält keine native PES-Teamdatenbank, Spielerkader oder Spielkonfiguration. PES-Faces einer Gruppe können wie bisher über die normale Ausgabe in das native Face-Ordnerlayout exportiert werden.
