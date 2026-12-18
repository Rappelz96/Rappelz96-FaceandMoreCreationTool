# GitHub-Updates für FaceForge

Unter **Einstellungen → GitHub Updates** wird das öffentliche Repository als Benutzername/Repository oder als vollständiger GitHub-Link eingetragen. Voreingestellt ist **Rappelz96/Rappelz96-FaceandMoreCreationTool**.

**Beim Start nach Updates suchen** ist standardmäßig aktiviert. Die Anfrage läuft im Hintergrund. Über **Jetzt prüfen** kann die Prüfung auch manuell gestartet werden. **Beta-Versionen einbeziehen** ist für diese Beta-Version ebenfalls aktiviert und lässt sich ausschalten.

## Neue Version veröffentlichen

1. Das öffentliche Repository anlegen.
2. Auf GitHub unter **Releases → Draft a new release** ein Release erstellen.
3. Einen Versions-Tag vergeben, beispielsweise **v0.44-beta** oder **v0.44.0**.
4. Das fertige, entpackbare Windows-Paket als ZIP-Datei zum Release hinzufügen.
5. Für Beta-Versionen die Option **Pre-release** setzen und das Release veröffentlichen.

In jeder ausgelieferten Programmversion muss die Konstante **VERSION** in FaceForge.pyw zur veröffentlichten Version passen. Die aktuell installierte Version meldet sich als **0.44 beta**.

Die Prüfung vergleicht Versionsnummern und berücksichtigt ausschließlich veröffentlichte Releases. Ein Commit oder ein Tag ohne veröffentlichtes Release löst keine Update-Meldung aus.

Bei einer neueren Version bietet FaceForge an, die GitHub-Release-Seite im Browser zu öffnen. Dort kann das ZIP heruntergeladen werden. Download, Entpacken und Austausch der Installation erfolgen manuell.

Bei einer privaten oder noch nicht vorhandenen Repository-Adresse erscheint eine verständliche Meldung. Netzwerkprobleme und API-Limits verhindern den Programmstart nicht. Der automatische Startcheck protokolliert Probleme im Log. Der manuelle Check zeigt sie zusätzlich im Dialog.

Alle Update-Dialoge und Schaltertexte sind in den 27 vorhandenen Sprachen hinterlegt.
