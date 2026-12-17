# Reisekosten – öffentliche Kartenpakete (separates Repository)
Dieses kleine Projekt enthält ausschließlich die Aufbereitung öffentlicher OSM-Daten und den Katalog. Keine private App, keine Fahrten, keine Nutzerinformationen.

## Einfacher Weg unter Windows
ZIP vollständig entpacken. Für die automatischen Downloads **Kartenserver_einrichten.cmd** starten. GitHub CLI (gh, wie beim iOSBuilder) und Python müssen verfügbar sein. Im offiziellen GitHub-Login ggf. einmal anmelden und eingeben, welche Region gebaut werden soll (BW empfohlen, ALL für alle 16). Das Skript erstellt ausschließlich das separate öffentliche Kartenrepository, lädt nur fest definierte Aufbereitungsskripte hoch und überschreibt keine fremden vorhandenen Dateien. Eine eventuell erforderliche Workflow-Freigabe erfolgt über GitHub CLI. Den Fortschritt in GitHub → Actions prüfen. Erst ein erfolgreicher Lauf veröffentlicht ein Paket, das die App laden kann.

## Bereits heruntergeladene Geofabrik-Datei verwenden
**Karte_erstellen.cmd** starten → vorhandene Originaldatei (*.osm.pbf) auswählen → Zielordner wählen. Die Konvertierung findet ausschließlich auf deinem PC statt; Python und eine passende osmium-Binärdistribution werden benötigt. Bei Bedarf installiert das Skript osmium in einer eigenen virtuellen Python-Umgebung; kein Upload persönlicher Daten. Die fertige Datei (z. B. BW_OSM.sqlite) auf das iPhone in Dateien übertragen und in Reisekosten → Offline-Karten → Fertige SQLite-Karte importieren. Diese Routine benötigt keinen Github-Login. Große Länder können mehrere Minuten dauern und brauchen Platz. Noch nicht auf Windows live geprüft.

## Alternative manuelle GitHub-Einrichtung
1. Auf GitHub unter dem Konto **marbec75** das neue **öffentliche** Repository `reisekosten-karten` mit Standardbranch **main** erstellen. Andere Namen sind möglich; dann die Katalog-URL einmal in der App einstellen.
2. Nur den Inhalt dieses Kartenserver-Ordners hochladen (einschließlich `.github/workflows/publish.yml`, `DataTools`, `catalog.json`, README). Das private iOS-Projekt darf privat bleiben.
3. Actions → „Kartenpakete erstellen und veröffentlichen“ → Run workflow → zuerst BW oder HB zum Test, danach BY oder gewünschte Region, beziehungsweise ALL für alle 16. GitHub Actions muss aktiviert sein und das Workflow-Token die in YAML angeforderten Schreibrechte für Releases/Katalog erhalten.
4. Nach erfolgreichem Lauf ist der Katalog unter `https://raw.githubusercontent.com/marbec75/reisekosten-karten/main/catalog.json` verfügbar; genau diese Adresse ist in der App 0.8.2 als Vorschlag voreingestellt. Keine API-Schlüssel, keine Anmeldung auf dem iPhone. Sind keine Pakete veröffentlicht, zeigt der Download eine nachvollziehbare Meldung statt angeblicher Verfügbarkeit.
5. In der App auf ein Bundesland tippen und Download bestätigen. Die Datenbank wird direkt in den privaten Speicher der App übernommen.

## Updates
Jede veröffentlichte Karte hat eine unveränderliche Datei-URL und SHA-256-Prüfsumme. Der Katalog wird erst nach erfolgreicher Datenbankprüfung und Asset-Veröffentlichung aktualisiert. Andere Bundesländer bleiben im Katalog erhalten, auch wenn ein einzelner Build scheitert. Falls eine Region nicht erfolgreich gebaut/publiziert wurde, erneut nur diese Region starten. Vorherige Releases können später bereinigt werden, wenn sie nicht mehr im Katalog stehen; keine vorhandenen Karten im iPhone löschen. Eine getrennte Karte kann neu erzeugt werden, ohne irgendeine iOS-Kompilierung. ALL verarbeitet maximal zwei Regionen gleichzeitig und kann lange laufen. Aktuelle GitHub-Actions-Nutzungsbedingungen und Limits beachten.

© OpenStreetMap-Mitwirkende, Open Database License (ODbL) 1.0: https://opendatacommons.org/licenses/odbl/1-0/
Quelle: https://download.geofabrik.de/europe/germany.html
Die generierten Datenbanken werden unter ODbL bereitgestellt. Keine Garantie hinsichtlich Vollständigkeit/korrekter Firmennamen der Kartendaten.
