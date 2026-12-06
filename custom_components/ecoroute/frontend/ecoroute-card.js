/* EcoRoute-Karte für Home Assistant: Tank, Reichweite, Fahrt, Navigation und Preise auf einen Blick.
 *
 * Wird von der Integration automatisch geladen. Im Dashboard: Karte hinzufügen → „EcoRoute“ oder per YAML
 *   type: custom:ecoroute-card
 * Optional: device (Geräte-ID, wenn mehrere Fahrzeuge), name, show_trip, show_navigation, show_prices (je true/false).
 */
const LABELS = {
  de: {
    lpg: "LPG", petrol: "Benzin", range: "Reichweite", total: "Gesamtreichweite", odometer: "Kilometerstand",
    trip: "Aktuelle Fahrt", last: "Letzte Fahrt", nav: "Navigation", eta: "Ankunft", rest: "noch", cost: "Kosten",
    prices: "Preise", driving: "Fährt", engine: "Motor läuft", parked: "Steht", offline: "App nicht erreichbar",
    unknown: "Keine Daten", ago: "zuletzt", noEntities: "Keine EcoRoute-Entitäten gefunden. Ist die Integration eingerichtet?",
    liters: "l", consumption: "l/100 km", obd: "OBD",
  },
  en: {
    lpg: "LPG", petrol: "Petrol", range: "Range", total: "Total range", odometer: "Odometer",
    trip: "Current trip", last: "Last trip", nav: "Navigation", eta: "Arrival", rest: "left", cost: "Cost",
    prices: "Prices", driving: "Driving", engine: "Engine on", parked: "Parked", offline: "App offline",
    unknown: "No data", ago: "updated", noEntities: "No EcoRoute entities found. Is the integration set up?",
    liters: "l", consumption: "l/100 km", obd: "OBD",
  },
};

const CIRC = 2 * Math.PI * 42;

class EcoRouteCard extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._signature = "";
  }

  static getStubConfig() { return {}; }

  setConfig(config) {
    this._config = { show_trip: true, show_navigation: true, show_prices: true, ...config };
    this._signature = "";
    if (this._hass) this._render();
  }

  getCardSize() { return 6; }

  getGridOptions() { return { columns: 12, rows: "auto", min_columns: 6 }; }

  set hass(hass) {
    this._hass = hass;
    const found = this._find();
    const sig = found ? Object.values(found.map).map((id) => {
      const s = hass.states[id];
      return s ? `${s.state}|${s.last_updated}` : "-";
    }).join(";") + hass.language : "none";
    if (sig === this._signature) return;
    this._signature = sig;
    this._found = found;
    this._render();
  }

  /* Entitäten über die Registrierung finden (Plattform + Übersetzungsschlüssel), nicht über feste IDs. */
  _find() {
    const hass = this._hass;
    if (!hass || !hass.entities) return null;
    const devices = {};
    for (const reg of Object.values(hass.entities)) {
      if (reg.platform !== "ecoroute" || !reg.translation_key) continue;
      const dev = reg.device_id || "none";
      (devices[dev] = devices[dev] || {})[reg.translation_key] = reg.entity_id;
    }
    const ids = Object.keys(devices);
    if (!ids.length) return null;
    const device = this._config && this._config.device && devices[this._config.device] ? this._config.device : ids[0];
    const name = (hass.devices && hass.devices[device] && (hass.devices[device].name_by_user || hass.devices[device].name)) || "EcoRoute";
    return { map: devices[device], name };
  }

  _t(key) {
    const lang = ((this._hass && this._hass.language) || "en").slice(0, 2);
    return (LABELS[lang] || LABELS.en)[key];
  }

  _state(key) {
    const id = this._found && this._found.map[key];
    const s = id && this._hass.states[id];
    return s && s.state !== "unknown" && s.state !== "unavailable" ? s : null;
  }

  _num(key) {
    const s = this._state(key);
    const v = s ? parseFloat(s.state) : NaN;
    return Number.isFinite(v) ? v : null;
  }

  _on(key) { const s = this._state(key); return s ? s.state === "on" : null; }

  _fmt(value, digits = 0) {
    if (value === null || value === undefined) return "–";
    return new Intl.NumberFormat((this._hass && this._hass.language) || "en", {
      minimumFractionDigits: digits, maximumFractionDigits: digits,
    }).format(value);
  }

  _time(iso) {
    if (!iso) return "–";
    const d = new Date(iso);
    return Number.isNaN(d.getTime()) ? "–" : new Intl.DateTimeFormat((this._hass && this._hass.language) || "en", {
      hour: "2-digit", minute: "2-digit",
    }).format(d);
  }

  _ago(iso) {
    if (!iso) return "";
    const diff = (new Date(iso).getTime() - Date.now()) / 1000;
    const rtf = new Intl.RelativeTimeFormat((this._hass && this._hass.language) || "en", { numeric: "auto" });
    if (Math.abs(diff) < 3600) return rtf.format(Math.round(diff / 60), "minute");
    if (Math.abs(diff) < 86400) return rtf.format(Math.round(diff / 3600), "hour");
    return rtf.format(Math.round(diff / 86400), "day");
  }

  _color(pct) {
    if (pct === null) return "var(--disabled-text-color, #9e9e9e)";
    if (pct < 15) return "var(--error-color, #db4437)";
    if (pct < 30) return "var(--warning-color, #ffa600)";
    return "var(--success-color, #43a047)";
  }

  _gauge(label, pct, liters, range, key) {
    const shown = pct === null ? 0 : Math.max(0, Math.min(100, pct));
    const dash = (shown / 100) * CIRC;
    return `
      <button class="gauge" data-key="${key}" aria-label="${label}">
        <svg viewBox="0 0 100 100" role="img">
          <circle class="track" cx="50" cy="50" r="42" />
          <circle class="bar" cx="50" cy="50" r="42" stroke="${this._color(pct)}"
                  stroke-dasharray="${dash.toFixed(1)} ${CIRC.toFixed(1)}" transform="rotate(-90 50 50)" />
          <text x="50" y="52" class="pct">${pct === null ? "–" : this._fmt(pct)}<tspan class="unit">%</tspan></text>
          <text x="50" y="68" class="lbl">${label}</text>
        </svg>
        <div class="sub">${liters === null ? "–" : this._fmt(liters, 1) + " " + this._t("liters")}</div>
        <div class="sub dim">${range === null ? "" : this._fmt(range) + " km"}</div>
      </button>`;
  }

  _status() {
    const online = this._on("app_online");
    const speed = this._num("speed");
    if (online === false) return { text: this._t("offline"), cls: "off" };
    if (this._on("moving")) return { text: `${this._t("driving")}${speed !== null ? " · " + this._fmt(speed) + " km/h" : ""}`, cls: "go" };
    if (this._on("engine_running")) return { text: this._t("engine"), cls: "on" };
    if (this._state("last_update") || this._on("obd_connected") !== null) return { text: this._t("parked"), cls: "idle" };
    return { text: this._t("unknown"), cls: "off" };
  }

  _render() {
    if (!this._config) return;
    const root = this.shadowRoot;
    if (!this._found) {
      root.innerHTML = `${this._style()}<ha-card><div class="empty">${this._t("noEntities")}</div></ha-card>`;
      return;
    }
    const lpgPct = this._num("lpg_level_percent");
    const petrolPct = this._num("petrol_level_percent");
    const total = this._num("total_range");
    const status = this._status();
    const last = this._state("last_update");
    const nav = this._config.show_navigation && this._on("navigation_active");

    const trip = this._config.show_trip ? `
      <div class="grid">
        ${this._stat(this._t("odometer"), this._fmt(this._num("odometer")) + " km", "odometer")}
        ${this._stat(this._t("trip"), this._tripText("trip_distance", "trip_consumption"), "trip_distance")}
        ${this._stat(this._t("last"), this._tripText("last_trip_distance", "last_trip_consumption"), "last_trip_distance")}
      </div>` : "";

    const navigation = nav ? `
      <div class="nav" data-key="destination">
        <div class="nav-title">${this._t("nav")}</div>
        <div class="nav-dest">${this._state("destination") ? this._state("destination").state : "–"}</div>
        <div class="nav-line">
          <span>${this._t("eta")} <b>${this._time(this._state("arrival_time") && this._state("arrival_time").state)}</b></span>
          <span>${this._t("rest")} <b>${this._fmt(this._num("remaining_distance"), 1)} km</b></span>
          <span>${this._t("cost")} <b>${this._num("remaining_cost") === null ? "–" : this._fmt(this._num("remaining_cost"), 2) + " €"}</b></span>
        </div>
      </div>` : "";

    const prices = this._config.show_prices ? `
      <div class="prices">
        <span>${this._t("lpg")} <b>${this._fmt(this._num("price_lpg"), 3)}</b></span>
        <span>${this._t("petrol")} <b>${this._fmt(this._num("price_petrol"), 3)}</b></span>
        <span class="dim">€/l</span>
      </div>` : "";

    root.innerHTML = `${this._style()}
      <ha-card>
        <div class="head">
          <ha-icon icon="mdi:car-side"></ha-icon>
          <div class="title">${this._config.name || this._found.name}</div>
          <div class="chip ${status.cls}">${status.text}</div>
        </div>
        <div class="gauges">
          ${this._gauge(this._t("lpg"), lpgPct, this._num("lpg_level"), this._num("lpg_range"), "lpg_level")}
          <div class="total" data-key="total_range">
            <div class="big">${this._fmt(total)}<span class="unit"> km</span></div>
            <div class="sub dim">${this._t("total")}</div>
          </div>
          ${this._gauge(this._t("petrol"), petrolPct, this._num("petrol_level"), this._num("petrol_range"), "petrol_level")}
        </div>
        ${navigation}
        ${trip}
        ${prices}
        <div class="foot">${last ? this._t("ago") + " " + this._ago(last.state) : ""}</div>
      </ha-card>`;

    root.querySelectorAll("[data-key]").forEach((el) => {
      el.addEventListener("click", () => {
        const id = this._found.map[el.dataset.key];
        if (id) this.dispatchEvent(new CustomEvent("hass-more-info", { detail: { entityId: id }, bubbles: true, composed: true }));
      });
    });
  }

  _tripText(distKey, consKey) {
    const d = this._num(distKey), c = this._num(consKey);
    if (d === null) return "–";
    return `${this._fmt(d, 1)} km` + (c === null ? "" : ` · ${this._fmt(c, 1)} l`);
  }

  _stat(label, value, key) {
    return `<button class="stat" data-key="${key}"><div class="sub dim">${label}</div><div class="val">${value}</div></button>`;
  }

  _style() {
    return `<style>
      :host { display: block; }
      ha-card { padding: 16px; overflow: hidden; }
      button { font: inherit; color: inherit; background: none; border: 0; padding: 0; cursor: pointer; text-align: center; }
      .head { display: flex; align-items: center; gap: 10px; margin-bottom: 8px; }
      .head ha-icon { color: var(--primary-color); --mdc-icon-size: 28px; }
      .title { flex: 1; font-size: 1.15em; font-weight: 600; color: var(--primary-text-color); }
      .chip { font-size: .8em; padding: 3px 10px; border-radius: 999px; background: var(--secondary-background-color); color: var(--secondary-text-color); white-space: nowrap; }
      .chip.go { background: color-mix(in srgb, var(--success-color, #43a047) 22%, transparent); color: var(--success-color, #43a047); }
      .chip.on { background: color-mix(in srgb, var(--primary-color) 22%, transparent); color: var(--primary-color); }
      .chip.off { background: color-mix(in srgb, var(--error-color, #db4437) 18%, transparent); color: var(--error-color, #db4437); }
      .gauges { display: grid; grid-template-columns: 1fr auto 1fr; align-items: center; gap: 8px; margin: 6px 0 4px; }
      .gauge svg { width: 100%; max-width: 130px; display: block; margin: 0 auto; }
      .track { fill: none; stroke: var(--divider-color, rgba(127,127,127,.3)); stroke-width: 9; }
      .bar { fill: none; stroke-width: 9; stroke-linecap: round; transition: stroke-dasharray .6s ease, stroke .3s; }
      .pct { text-anchor: middle; font-size: 22px; font-weight: 700; fill: var(--primary-text-color); }
      .pct .unit { font-size: 11px; font-weight: 500; fill: var(--secondary-text-color); }
      .lbl { text-anchor: middle; font-size: 9.5px; fill: var(--secondary-text-color); letter-spacing: .04em; text-transform: uppercase; }
      .sub { font-size: .85em; color: var(--primary-text-color); margin-top: 2px; }
      .dim { color: var(--secondary-text-color); }
      .total { text-align: center; cursor: pointer; padding: 0 4px; }
      .big { font-size: 1.9em; font-weight: 700; line-height: 1; color: var(--primary-text-color); }
      .big .unit { font-size: .45em; font-weight: 500; color: var(--secondary-text-color); }
      .nav { margin-top: 10px; padding: 10px 12px; border-radius: 12px; cursor: pointer;
             background: color-mix(in srgb, var(--primary-color) 12%, transparent); }
      .nav-title { font-size: .72em; text-transform: uppercase; letter-spacing: .06em; color: var(--primary-color); }
      .nav-dest { font-size: 1.05em; font-weight: 600; margin: 2px 0 4px; color: var(--primary-text-color); }
      .nav-line { display: flex; justify-content: space-between; gap: 8px; flex-wrap: wrap; font-size: .85em; color: var(--secondary-text-color); }
      .nav-line b { color: var(--primary-text-color); }
      .grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; margin-top: 12px; }
      .stat { padding: 8px 4px; border-radius: 10px; background: var(--secondary-background-color); }
      .stat .val { font-size: .92em; font-weight: 600; margin-top: 2px; color: var(--primary-text-color); }
      .prices { display: flex; gap: 16px; justify-content: center; margin-top: 12px; font-size: .85em; color: var(--secondary-text-color); }
      .prices b { color: var(--primary-text-color); }
      .foot { margin-top: 8px; text-align: right; font-size: .72em; color: var(--secondary-text-color); }
      .empty { padding: 8px; color: var(--secondary-text-color); }
    </style>`;
  }
}

/* Die Integration lädt dieses Skript früh, noch vor dem Start der Oberfläche. Home Assistant ersetzt dabei sein
 * Elementregister; was vorher definiert wurde, ginge verloren („Custom element doesn't exist“).
 * Darum erst definieren, wenn die Oberfläche (`home-assistant`) steht. */
const define = () => {
  if (!customElements.get("ecoroute-card")) customElements.define("ecoroute-card", EcoRouteCard);
};
if (customElements.get("home-assistant")) define();
else customElements.whenDefined("home-assistant").then(define);
window.customCards = window.customCards || [];
if (!window.customCards.some((c) => c.type === "ecoroute-card")) {
  window.customCards.push({
    type: "ecoroute-card",
    name: "EcoRoute",
    description: "Tank, Reichweite, Fahrt, Navigation und Preise deines Fahrzeugs aus der EcoRoute-App.",
    preview: false,
  });
}
