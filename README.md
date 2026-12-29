# EcoRoute für Home Assistant

Nimmt die Daten der iPhone-App **EcoRoute** entgegen und zeigt sie schön an: Tank (LPG und Benzin), Reichweite, Fahrzeugwerte per
OBD-Adapter, Fahrten mit Verbrauch, laufende Navigation und Kraftstoffpreise. Dazu eine Dashboard-Karte, Ereignisse für
Automatisierungen und ein Gerät mit allen Sensoren.

> Die Bilder unten zeigen Testdaten aus einem lokalen Home Assistant, keine echte Fahrt.

- Kein Token, keine Cloud: Die App schickt ihre Daten an einen Webhook, den die Integration einrichtet. Die Adresse zeigt Home
  Assistant einmal bei der Einrichtung; sie ist wie ein Passwort.
- Stand: Version 1.4.0, 37 automatische Tests gegen Home Assistant 2026.10.4. Neu: Fahrtenspeicher; Aussetzer beim Tankstand
  zählen nicht mehr als Tanken.
  **Nicht** getestet: das Zusammenspiel mit einem echten OBD-Adapter und die Hintergrundabgleiche auf einem echten iPhone.

## Installieren

### Mit HACS (empfohlen)

1. HACS → ⋮ → **Benutzerdefinierte Repositories** → Adresse dieses Repositories, Typ **Integration**.
   (Ab Home Assistant 2026.11 heißt der Community-Store „Marktplatz“ und steckt in den Einstellungen; das Vorgehen ist
   dasselbe. Die „Apps“ in Home Assistant, früher Add-ons, sind etwas anderes und für Integrationen nicht der Weg.)
2. **EcoRoute** installieren, Home Assistant neu starten.

### Von Hand

Den Ordner `custom_components/ecoroute` nach `<config>/custom_components/ecoroute` kopieren, Home Assistant neu starten.

## Einrichten

1. Einstellungen → Geräte & Dienste → Integration hinzufügen → **EcoRoute**. Fahrzeugnamen wählen (z. B. „Dacia Bigster“).
2. Home Assistant zeigt eine **Kopplungs-Adresse** und einen Link „In EcoRoute öffnen“.
3. In der App: Einstellungen → Home Assistant → Adresse bei „EcoRoute-Erweiterung“ einfügen und koppeln. Auf dem iPhone
   genügt ein Tipp auf den Link in Home Assistant.
4. Damit die Adresse für die App erreichbar ist, muss in Home Assistant unter Einstellungen → System → Netzwerk die interne oder
   externe Adresse stimmen. Unterwegs braucht die App https von außen (Home Assistant Link, eigene Domain oder VPN).

Die Adresse steht später unter der Integration → **Konfigurieren** wieder. Mehrere Fahrzeuge: Integration mehrfach hinzufügen.

## Entitäten

Alle Entitäten gehören zu einem Gerät (Name = Fahrzeugname). Bei „Dacia Bigster“ heißen sie z. B. `sensor.dacia_bigster_lpg_tankinhalt`.

| Gruppe | Entitäten |
|---|---|
| Tank | LPG und Benzin: Tankinhalt (l), Tank (%), Reichweite (km); Gesamtreichweite; aktueller Kraftstoff |
| Fahrzeug | Geschwindigkeit, Drehzahl, Kühlmitteltemperatur, Bordspannung, Kilometerstand; Motor läuft, Fahrzeug fährt, OBD verbunden |
| Fahrten | aktuelle Fahrt (Strecke, Verbrauch); letzte Fahrt (Strecke, Verbrauch, Kraftstoff, Dauer, Zeitpunkt) |
| Navigation | Navigation aktiv, Ziel, Reststrecke, Ankunft, Restkosten |
| Preise | LPG, Benzin, Diesel (€/l) |
| Ereignisse | `event`-Entität: Fahrt beendet, Navigation gestartet/beendet, Getankt (ab 4 l mehr als zuletzt bekannt; 0 l gilt als unbekannt) |
| Standort | `device_tracker`, nur wenn du in der App „Standort senden“ einschaltest |
| Diagnose | Fahrzeug, OBD-Adapter, App-Version, letzte Nachricht, App erreichbar |

Weitere OBD-Messpunkte (Motorlast, Luftmasse, Rohwerte des Bordcomputers …) erscheinen als **zunächst ausgeschaltete**
Diagnosesensoren; sie lassen sich in den Entitäten einschalten.

Unbekannte Werte stehen auf „unbekannt“, nie auf 0. Nach einem Neustart von Home Assistant bleibt der letzte Wert stehen.
Die Reichweiten sind Schätzungen aus Tankinhalt und Verbrauchsmodell der App.

## Fahrtenspeicher

Jede abgeschlossene Fahrt ab 200 m bleibt dauerhaft gespeichert, unabhängig davon, wie lange Home Assistant seinen Verlauf
aufbewahrt: Ende, Strecke, Verbrauch, Liter, Dauer, Kraftstoff und die Preise zu diesem Zeitpunkt. Die Datei liegt unter
`.storage/ecoroute.trips_<Eintrag>` und bleibt auch beim Entfernen der Integration erhalten. Eigene Karten lesen die Fahrten
über den WebSocket-Befehl `{"type": "ecoroute/trips"}` (je Fahrzeug `name` und `trips`).

## Kacheln

Neun Karten, die sich frei kombinieren lassen. Die Integration lädt sie selbst, es ist keine Ressource einzutragen. Jede Karte hat
einen grafischen Editor (Dashboard bearbeiten → Karte hinzufügen → „EcoRoute …“) und passt sich in der Raster-Ansicht an.

| Karte | Zeigt |
|---|---|
| `custom:ecoroute-card` | Überblick: Tank-Ringe, Gesamtreichweite, Status, Navigation, Fahrten, Preise |
| `custom:ecoroute-tank-card` | LPG und/oder Benzin als Ring oder Balken (`fuel: both/lpg/petrol`, `style: ring/bar`, `warn`, `low`) |
| `custom:ecoroute-range-card` | Gesamtreichweite mit Balken, wie viel auf LPG und Benzin entfällt |
| `custom:ecoroute-status-card` | Tacho mit Farbverlauf, Fahrstatus, Drehzahl, Kühlmittel, Bordspannung (`max_speed`) |
| `custom:ecoroute-trip-card` | aktuelle und letzte Fahrt, Verbrauch eingefärbt gegen `target` (l/100 km), Kilometerstand |
| `custom:ecoroute-navigation-card` | Ankunft, Ziel, Reststrecke, Kosten; **blendet sich ohne Navigation aus** (`always: true` zeigt einen Platzhalter) |
| `custom:ecoroute-prices-card` | LPG-, Benzin-, Dieselpreis, der günstigste markiert, Kosten je 100 km |
| `custom:ecoroute-chart-card` | Verlauf eines Messwerts (`metric`, `hours`, `target`), Standard: Verbrauch der Fahrten |
| `custom:ecoroute-tile` | Einzelwert als Kachel mit Symbol, Farbe nach Grenzwerten und Balken (`metric: speed`, `coolant_temperature`, `odometer`, …) |

Gemeinsame Optionen: `name` (Titel), `device` (Geräte-ID bei mehreren Fahrzeugen). Ein Tipp auf einen Bereich öffnet die Entität.
Die Karten finden ihre Entitäten über die Registrierung (Plattform + Übersetzungsschlüssel), nicht über feste IDs; sie funktionieren
deshalb in jeder Sprache und bei jedem Gerätenamen.

Messwerte für `ecoroute-tile` und `ecoroute-chart-card`: `speed`, `rpm`, `coolant_temperature`, `battery_voltage`, `odometer`,
`lpg_level`, `lpg_level_percent`, `lpg_range`, `petrol_level`, `petrol_level_percent`, `petrol_range`, `total_range`, `trip_distance`,
`trip_consumption`, `last_trip_distance`, `last_trip_consumption`, `last_trip_fuel`, `last_trip_duration`, `price_lpg`, `price_petrol`,
`price_diesel`, `remaining_distance`, `remaining_cost`, `destination`, `running_fuel`.

Fertige Ansichten zum Einfügen: [`dashboards/sections.yaml`](dashboards/sections.yaml) (Raster-Ansicht) und
[`dashboards/mobile-compact.yaml`](dashboards/mobile-compact.yaml) (Handy).

![Raster-Ansicht (Beispiel mit Testdaten)](docs/desktop.jpg)
![Handy, dunkel (Beispiel mit Testdaten)](docs/mobile-dark.jpg)

## Automatisierungen

```yaml
- alias: LPG wird knapp
  triggers:
    - trigger: numeric_state
      entity_id: sensor.dacia_bigster_lpg_tankinhalt
      below: 10
  conditions:
    - condition: state
      entity_id: binary_sensor.dacia_bigster_motor_lauft
      state: "off"
  actions:
    - action: notify.mobile_app_dein_handy
      data:
        title: LPG wird knapp
        message: "Noch {{ states('sensor.dacia_bigster_lpg_tankinhalt') }} l, Reichweite etwa {{ states('sensor.dacia_bigster_lpg_reichweite') | round(0) }} km."

- alias: Fahrtbericht
  triggers:
    - trigger: state
      entity_id: event.dacia_bigster_ereignisse
      attribute: event_type
      to: trip_finished
  actions:
    - action: notify.mobile_app_dein_handy
      data:
        message: >-
          {{ trigger.to_state.attributes.distance_km | round(1) }} km mit
          {{ trigger.to_state.attributes.consumption_l100 | round(1) }} l/100 km.
```

Hinweis: Die Entity-IDs folgen den Entitätsnamen der Oberfläche (deutsch: `motor_lauft`, `fahrzeug_fahrt`); in anderen Sprachen
heißen sie anders. In Einstellungen → Entitäten nachsehen.

## Nachrichtenformat (Schema 1)

Die App sendet bei jedem Abgleich ein JSON mit `POST /api/webhook/<Kennung>`; Felder fehlen, wenn der Wert unbekannt ist:

```json
{
  "schema": 1, "sent_at": "2026-12-06T09:50:00Z", "app": {"version": "1.2 (30)"},
  "vehicle": {"name": "Dacia Bigster"},
  "obd": {"connected": true, "adapter": "IOS-Vlink", "running_fuel": "lpg"},
  "drive": {"speed_kmh": 87, "rpm": 2100, "coolant_c": 90, "voltage": 14.1, "odometer_km": 12345.6, "engine_running": true, "moving": true},
  "tank": {"lpg": {"liters": 31.5, "percent": 63, "range_km": 441.8, "tank_l": 50, "source": "Bus"}, "petrol": {"liters": 31, "percent": 62, "range_km": 456.6, "tank_l": 50}},
  "trip": {"km": 12.4, "l100": 7.9, "last": {"km": 42.1, "l100": 7.6, "liters": 3.2, "minutes": 38, "time": "2026-12-05T17:30:00Z"}},
  "prices": {"lpg": 0.99, "petrol": 1.75, "diesel": 1.65},
  "navigation": {"active": true, "destination": "Zuhause", "remaining_km": 18.3, "arrival": "2026-12-06T10:21:00Z", "remaining_cost": 1.85},
  "location": {"lat": 48.1, "lon": 11.5, "accuracy": 10},
  "extras": [{"id": "engine_load", "name": "Motorlast", "unit": "%", "value": 43.1}]
}
```

Antworten: `200 {"ok": true, "ecoroute": 1, "name": …}`; `422` bei falschem Format (`unsupported_schema`, `invalid_format`);
`400` bei kaputtem JSON. `{"schema": 1, "ping": true}` prüft nur die Kopplung. Unbekannte Webhooks beantwortet Home Assistant bewusst leer.

## Entwickeln und testen

```bash
docker run --rm -v "$PWD":/src -w /src --entrypoint sh ghcr.io/home-assistant/home-assistant:2026.10.1 \
  -c "pip install -q pytest-homeassistant-custom-component && python -m pytest -q"
```

Zum Ausprobieren: Container mit `-v $PWD/custom_components/ecoroute:/config/custom_components/ecoroute:ro` starten. Die Karte liegt in
`custom_components/ecoroute/frontend/ecoroute-card.js`.

Eine Lizenz fehlt noch; vor dem Veröffentlichen eine wählen.
