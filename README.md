# EcoRoute für Home Assistant

Nimmt die Daten der iPhone-App **EcoRoute** entgegen und zeigt sie schön an: Tank (LPG und Benzin), Reichweite, Fahrzeugwerte per
OBD-Adapter, Fahrten mit Verbrauch, laufende Navigation und Kraftstoffpreise. Dazu eine Dashboard-Karte, Ereignisse für
Automatisierungen und ein Gerät mit allen Sensoren.

- Kein Token, keine Cloud: Die App schickt ihre Daten an einen Webhook, den die Integration einrichtet. Die Adresse zeigt Home
  Assistant einmal bei der Einrichtung; sie ist wie ein Passwort.
- Stand: Version 1.0.0, getestet gegen Home Assistant 2026.10.1 (30 automatische Tests, dazu ein Lauf mit der App im Simulator).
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
| Ereignisse | `event`-Entität: Fahrt beendet, Navigation gestartet/beendet, Getankt (ab 4 l mehr im Tank) |
| Standort | `device_tracker`, nur wenn du in der App „Standort senden“ einschaltest |
| Diagnose | Fahrzeug, OBD-Adapter, App-Version, letzte Nachricht, App erreichbar |

Weitere OBD-Messpunkte (Motorlast, Luftmasse, Rohwerte des Bordcomputers …) erscheinen als **zunächst ausgeschaltete**
Diagnosesensoren; sie lassen sich in den Entitäten einschalten.

Unbekannte Werte stehen auf „unbekannt“, nie auf 0. Nach einem Neustart von Home Assistant bleibt der letzte Wert stehen.
Die Reichweiten sind Schätzungen aus Tankinhalt und Verbrauchsmodell der App.

## Karte

Die Integration lädt die Karte selbst, es ist keine Ressource einzutragen. Dashboard bearbeiten → Karte hinzufügen → **EcoRoute**,
oder per YAML:

```yaml
type: custom:ecoroute-card
# optional:
# name: Mein Auto
# device: <Geräte-ID>      # nur bei mehreren Fahrzeugen
# show_trip: true
# show_navigation: true
# show_prices: true
```

Die Karte zeigt zwei Tank-Ringe (rot unter 15 %, gelb unter 30 %), die Gesamtreichweite, Status (fährt, Motor läuft, steht, App
nicht erreichbar), die laufende Navigation, Kilometerstand, Fahrten und Preise. Ein Tipp auf einen Bereich öffnet die Entität.
Sie findet die Entitäten über die Registrierung, nicht über feste IDs.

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
