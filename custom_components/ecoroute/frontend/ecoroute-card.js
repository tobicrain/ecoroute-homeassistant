/* EcoRoute für Home Assistant: eine Familie von Kacheln, die sich frei kombinieren lassen.
 *
 *   ecoroute-card             Überblick: Tank, Reichweite, Navigation, Fahrten, Preise
 *   ecoroute-tank-card        Tankanzeige (LPG, Benzin oder beide; Ring oder Balken)
 *   ecoroute-range-card       Gesamtreichweite mit Aufteilung auf beide Tanks
 *   ecoroute-status-card      Tacho mit Status, Drehzahl, Kühlmittel, Bordspannung
 *   ecoroute-trip-card        aktuelle und letzte Fahrt mit Verbrauch
 *   ecoroute-navigation-card  Ziel, Ankunft, Reststrecke, Kosten (blendet sich ohne Navigation aus)
 *   ecoroute-prices-card      Preise und Kosten je 100 km
 *   ecoroute-chart-card       Verlauf eines Messwerts (Standard: Verbrauch der Fahrten)
 *   ecoroute-tile             Einzelwert als kleine Kachel (metric: speed, odometer, …)
 *
 * Alle Kacheln finden ihre Entitäten über die Registrierung (Plattform + Übersetzungsschlüssel), nicht über feste IDs.
 * Gemeinsame Optionen: device (Geräte-ID bei mehreren Fahrzeugen), name.
 */

const LABELS = {
  de: {
    lpg: "LPG", petrol: "Benzin", diesel: "Diesel", range: "Reichweite", total: "Gesamtreichweite", odometer: "Kilometerstand",
    trip: "Aktuelle Fahrt", last: "Letzte Fahrt", nav: "Navigation", eta: "Ankunft", rest: "Noch", cost: "Kosten",
    prices: "Kraftstoffpreise", driving: "Fährt", engine: "Motor läuft", parked: "Steht", offline: "App nicht erreichbar",
    unknown: "Keine Daten", ago: "zuletzt", noEntities: "Keine EcoRoute-Entitäten gefunden. Ist die Integration eingerichtet?",
    liters: "l", obd: "OBD", rpm: "Drehzahl", coolant: "Kühlmittel", voltage: "Bordspannung", speed: "Tempo",
    consumption: "Verbrauch", distance: "Strecke", fuel: "Kraftstoff", duration: "Dauer", noNav: "Keine Navigation aktiv",
    per100: "pro 100 km", target: "Ziel", noHistory: "Noch kein Verlauf", tank: "Tank", running: "Läuft auf",
    cheapest: "günstigster", of: "von", min: "min", editor: { fuel: "Kraftstoff", style: "Darstellung", device: "Gerät", name: "Name",
      metric: "Messwert", hours: "Zeitraum (Stunden)", max_speed: "Höchste Anzeige (km/h)", target: "Zielverbrauch (l/100 km)",
      show_trip: "Fahrten zeigen", show_navigation: "Navigation zeigen", show_prices: "Preise zeigen", always: "Immer anzeigen",
      min: "Untergrenze", max: "Obergrenze", warn: "Warnung unter", low: "Kritisch unter", both: "Beide", ring: "Ring", bar: "Balken" },
  },
  en: {
    lpg: "LPG", petrol: "Petrol", diesel: "Diesel", range: "Range", total: "Total range", odometer: "Odometer",
    trip: "Current trip", last: "Last trip", nav: "Navigation", eta: "Arrival", rest: "Left", cost: "Cost",
    prices: "Fuel prices", driving: "Driving", engine: "Engine on", parked: "Parked", offline: "App offline",
    unknown: "No data", ago: "updated", noEntities: "No EcoRoute entities found. Is the integration set up?",
    liters: "l", obd: "OBD", rpm: "Engine speed", coolant: "Coolant", voltage: "Battery", speed: "Speed",
    consumption: "Consumption", distance: "Distance", fuel: "Fuel", duration: "Duration", noNav: "No navigation active",
    per100: "per 100 km", target: "Target", noHistory: "No history yet", tank: "Tank", running: "Running on",
    cheapest: "cheapest", of: "of", min: "min", editor: { fuel: "Fuel", style: "Style", device: "Device", name: "Name",
      metric: "Metric", hours: "Period (hours)", max_speed: "Top of scale (km/h)", target: "Target consumption (l/100 km)",
      show_trip: "Show trips", show_navigation: "Show navigation", show_prices: "Show prices", always: "Always show",
      min: "Lower bound", max: "Upper bound", warn: "Warn below", low: "Critical below", both: "Both", ring: "Ring", bar: "Bar" },
  },
};

/* Messwerte für die Einzelkachel: Symbol, Nachkommastellen, Farbregel (low/high = Grenzen, invert = kleiner ist besser). */
const METRICS = {
  speed: { icon: "mdi:speedometer", digits: 0, max: 200 },
  rpm: { icon: "mdi:engine-outline", digits: 0, max: 6000 },
  coolant_temperature: { icon: "mdi:thermometer", digits: 0, warnHigh: 105, max: 120 },
  battery_voltage: { icon: "mdi:car-battery", digits: 1, warnLow: 12.0, max: 15 },
  odometer: { icon: "mdi:counter", digits: 0 },
  lpg_level: { icon: "mdi:gas-cylinder", digits: 1 },
  lpg_level_percent: { icon: "mdi:gas-cylinder", digits: 0, max: 100, warnLow: 30, critLow: 15 },
  lpg_range: { icon: "mdi:map-marker-distance", digits: 0 },
  petrol_level: { icon: "mdi:gas-station", digits: 1 },
  petrol_level_percent: { icon: "mdi:gas-station", digits: 0, max: 100, warnLow: 30, critLow: 15 },
  petrol_range: { icon: "mdi:map-marker-distance", digits: 0 },
  total_range: { icon: "mdi:map-marker-distance", digits: 0 },
  trip_distance: { icon: "mdi:road-variant", digits: 1 },
  trip_consumption: { icon: "mdi:gas-station-outline", digits: 1 },
  last_trip_distance: { icon: "mdi:road-variant", digits: 1 },
  last_trip_consumption: { icon: "mdi:gas-station-outline", digits: 1 },
  last_trip_fuel: { icon: "mdi:water", digits: 2 },
  last_trip_duration: { icon: "mdi:timer-outline", digits: 0 },
  price_lpg: { icon: "mdi:currency-eur", digits: 3 },
  price_petrol: { icon: "mdi:currency-eur", digits: 3 },
  price_diesel: { icon: "mdi:currency-eur", digits: 3 },
  remaining_distance: { icon: "mdi:map-marker-path", digits: 1 },
  remaining_cost: { icon: "mdi:cash", digits: 2 },
  destination: { icon: "mdi:flag-checkered" },
  running_fuel: { icon: "mdi:fuel" },
  vehicle: { icon: "mdi:car" },
  last_update: { icon: "mdi:update" },
};

let uid = 0;
const CIRC = 2 * Math.PI * 42;

const STYLE = `
  :host { display: block; --eco-ok: var(--success-color, #2bb673); --eco-warn: var(--warning-color, #ffa600);
          --eco-bad: var(--error-color, #e5484d); --eco-accent: var(--primary-color);
          --eco-surface: var(--secondary-background-color, rgba(127,127,127,.12)); }
  ha-card { padding: 16px; overflow: hidden; position: relative; height: 100%; box-sizing: border-box;
            background: linear-gradient(160deg, color-mix(in srgb, var(--eco-accent) 7%, var(--card-background-color, #fff)) 0%,
                        var(--card-background-color, #fff) 55%); }
  ha-card.compact { padding: 12px 14px; }
  button { font: inherit; color: inherit; background: none; border: 0; padding: 0; cursor: pointer; text-align: center; }
  .head { display: flex; align-items: center; gap: 10px; margin-bottom: 8px; }
  .head ha-icon { color: var(--eco-accent); --mdc-icon-size: 26px; }
  .title { flex: 1; font-size: 1.05em; font-weight: 600; color: var(--primary-text-color); }
  .chip { font-size: .78em; padding: 3px 10px; border-radius: 999px; background: var(--eco-surface); color: var(--secondary-text-color); white-space: nowrap; }
  .chip.go { background: color-mix(in srgb, var(--eco-ok) 22%, transparent); color: var(--eco-ok); }
  .chip.on { background: color-mix(in srgb, var(--eco-accent) 22%, transparent); color: var(--eco-accent); }
  .chip.off { background: color-mix(in srgb, var(--eco-bad) 18%, transparent); color: var(--eco-bad); }
  .dim { color: var(--secondary-text-color); }
  .sub { font-size: .85em; color: var(--primary-text-color); margin-top: 2px; }
  .lbl { font-size: .72em; text-transform: uppercase; letter-spacing: .06em; color: var(--secondary-text-color); }
  .big { font-size: 2em; font-weight: 700; line-height: 1.05; color: var(--primary-text-color); font-variant-numeric: tabular-nums; }
  .big .unit, .val .unit { font-size: .5em; font-weight: 500; color: var(--secondary-text-color); }
  .val { font-weight: 600; color: var(--primary-text-color); font-variant-numeric: tabular-nums; }
  .row { display: grid; grid-template-columns: repeat(var(--cols, 3), 1fr); gap: 8px; margin-top: 12px; }
  .stat { padding: 8px 4px; border-radius: 12px; background: var(--eco-surface); }
  .stat .val { font-size: .95em; margin-top: 2px; }
  .gauges { display: grid; gap: 8px; align-items: center; justify-items: center; }
  .gauge svg { width: 100%; max-width: 140px; display: block; margin: 0 auto; filter: drop-shadow(0 2px 6px color-mix(in srgb, var(--eco-glow, transparent) 35%, transparent)); }
  .track { fill: none; stroke: var(--divider-color, rgba(127,127,127,.3)); }
  .bar { fill: none; stroke-linecap: round; transition: stroke-dasharray .8s cubic-bezier(.2,.8,.2,1); }
  .pct { text-anchor: middle; font-weight: 700; fill: var(--primary-text-color); font-variant-numeric: tabular-nums; }
  .pct .unit { font-weight: 500; fill: var(--secondary-text-color); }
  .svg-lbl { text-anchor: middle; fill: var(--secondary-text-color); letter-spacing: .05em; text-transform: uppercase; }
  .hbar { height: 12px; border-radius: 999px; background: var(--divider-color, rgba(127,127,127,.25)); overflow: hidden; }
  .hbar > div { height: 100%; border-radius: 999px; transition: width .8s cubic-bezier(.2,.8,.2,1); }
  .split { display: flex; height: 16px; border-radius: 999px; overflow: hidden; gap: 2px; margin: 10px 0 6px; }
  .split > div { transition: flex-grow .8s; min-width: 4px; }
  .legend { display: flex; justify-content: space-between; font-size: .82em; color: var(--secondary-text-color); }
  .legend b { color: var(--primary-text-color); }
  .dot { display: inline-block; width: 9px; height: 9px; border-radius: 50%; margin-right: 5px; vertical-align: baseline; }
  .nav { padding: 10px 12px; border-radius: 14px; background: color-mix(in srgb, var(--eco-accent) 12%, transparent); cursor: pointer; }
  .nav-dest { font-size: 1.15em; font-weight: 600; color: var(--primary-text-color); margin: 2px 0 6px; }
  .nav-line { display: flex; justify-content: space-between; gap: 8px; flex-wrap: wrap; font-size: .85em; color: var(--secondary-text-color); }
  .nav-line b { color: var(--primary-text-color); }
  .foot { margin-top: 8px; text-align: right; font-size: .72em; color: var(--secondary-text-color); }
  .empty { padding: 8px; color: var(--secondary-text-color); }
  .tile { display: flex; align-items: center; gap: 12px; height: 100%; cursor: pointer; }
  .tile .ico { width: 40px; height: 40px; border-radius: 50%; display: grid; place-items: center; flex: none;
               background: color-mix(in srgb, var(--tone, var(--eco-accent)) 20%, transparent); color: var(--tone, var(--eco-accent)); }
  .tile .txt { min-width: 0; text-align: left; }
  .tile .val { font-size: 1.25em; line-height: 1.1; }
  .tile .lbl { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .tile .meter { height: 4px; border-radius: 4px; margin-top: 6px; background: var(--divider-color, rgba(127,127,127,.25)); overflow: hidden; }
  .tile .meter > div { height: 100%; background: var(--tone, var(--eco-accent)); border-radius: 4px; transition: width .8s; }
  .kv { display: flex; justify-content: space-between; align-items: baseline; padding: 6px 0; border-bottom: 1px solid var(--divider-color, rgba(127,127,127,.2)); font-size: .92em; }
  .kv:last-child { border-bottom: 0; }
  .kv span:first-child { color: var(--secondary-text-color); }
  .chart svg { width: 100%; height: 110px; display: block; }
  .chart .axis { font-size: 9px; fill: var(--secondary-text-color); }
  .chart .line { fill: none; stroke: var(--eco-accent); stroke-width: 2; stroke-linejoin: round; stroke-linecap: round; }
  .chart .area { fill: url(#area); opacity: .35; }
  .chart .tgt { stroke: var(--eco-warn); stroke-dasharray: 3 3; stroke-width: 1; }
</style>`.replace("</style>", "");

/* ---------------------------------------------------------------------------------------------------------------- */

class EcoRouteBase extends HTMLElement {
  static get defaults() { return {}; }
  static get editorSchema() { return []; }

  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._signature = "";
  }

  static getStubConfig() { return {}; }

  static getConfigElement() {
    const el = document.createElement("ecoroute-card-editor");
    el._schema = this.editorSchema;
    return el;
  }

  setConfig(config) {
    this._config = { ...this.constructor.defaults, ...config };
    this._signature = "";
    if (this._hass) this._draw();
  }

  getCardSize() { return 3; }

  set hass(hass) {
    this._hass = hass;
    const found = this._find();
    const watched = found ? Object.values(found.map) : [];
    const sig = found ? watched.map((id) => {
      const s = hass.states[id];
      return s ? `${s.state}|${s.last_updated}` : "-";
    }).join(";") + hass.language : "none";
    if (sig === this._signature) return;
    this._signature = sig;
    this._found = found;
    this._draw();
  }

  /* Entitäten über die Registrierung finden. */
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
    const dev = hass.devices && hass.devices[device];
    return { map: devices[device], device, name: (dev && (dev.name_by_user || dev.name)) || "EcoRoute" };
  }

  _lang() { return ((this._hass && this._hass.language) || "en").slice(0, 2); }
  _t(key) { return (LABELS[this._lang()] || LABELS.en)[key]; }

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

  _unit(key) { const s = this._state(key); return (s && s.attributes.unit_of_measurement) || ""; }

  _fmt(value, digits = 0) {
    if (value === null || value === undefined || Number.isNaN(value)) return "–";
    return new Intl.NumberFormat(this._lang(), { minimumFractionDigits: digits, maximumFractionDigits: digits }).format(value);
  }

  _time(iso) {
    if (!iso) return "–";
    const d = new Date(iso);
    return Number.isNaN(d.getTime()) ? "–" : new Intl.DateTimeFormat(this._lang(), { hour: "2-digit", minute: "2-digit" }).format(d);
  }

  _date(iso) {
    if (!iso) return "–";
    const d = new Date(iso);
    return Number.isNaN(d.getTime()) ? "–" : new Intl.DateTimeFormat(this._lang(), { day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit" }).format(d);
  }

  _ago(iso) {
    if (!iso) return "";
    const diff = (new Date(iso).getTime() - Date.now()) / 1000;
    const rtf = new Intl.RelativeTimeFormat(this._lang(), { numeric: "auto" });
    if (Math.abs(diff) < 3600) return rtf.format(Math.round(diff / 60), "minute");
    if (Math.abs(diff) < 86400) return rtf.format(Math.round(diff / 3600), "hour");
    return rtf.format(Math.round(diff / 86400), "day");
  }

  _tone(pct, warn = 30, crit = 15) {
    if (pct === null) return "var(--disabled-text-color, #9e9e9e)";
    if (pct < crit) return "var(--eco-bad)";
    if (pct < warn) return "var(--eco-warn)";
    return "var(--eco-ok)";
  }

  _more(el) {
    const id = this._found && this._found.map[el.dataset.key];
    if (id) this.dispatchEvent(new CustomEvent("hass-more-info", { detail: { entityId: id }, bubbles: true, composed: true }));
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

  /* Ring mit Farbverlauf. */
  _ring(label, pct, centerHtml, key, opts = {}) {
    const id = `g${++uid}`;
    const shown = pct === null ? 0 : Math.max(0, Math.min(100, pct));
    const tone = this._tone(pct, opts.warn, opts.crit);
    const stroke = opts.stroke || 9;
    return `
      <button class="gauge" data-key="${key}" aria-label="${label}" style="--eco-glow:${tone}">
        <svg viewBox="0 0 100 100" role="img">
          <defs><linearGradient id="${id}" x1="0" y1="0" x2="1" y2="1">
            <stop offset="0%" stop-color="${tone}"/><stop offset="100%" stop-color="color-mix(in srgb, ${tone} 55%, white)"/>
          </linearGradient></defs>
          <circle class="track" cx="50" cy="50" r="42" stroke-width="${stroke}" />
          <circle class="bar" cx="50" cy="50" r="42" stroke-width="${stroke}" stroke="url(#${id})"
                  stroke-dasharray="${((shown / 100) * CIRC).toFixed(1)} ${CIRC.toFixed(1)}" transform="rotate(-90 50 50)" />
          ${centerHtml}
          <text x="50" y="69" class="svg-lbl" font-size="9.5">${label}</text>
        </svg>
      </button>`;
  }

  _ringCenter(pct) {
    return `<text x="50" y="53" class="pct" font-size="23">${pct === null ? "–" : this._fmt(pct)}<tspan class="unit" font-size="11">%</tspan></text>`;
  }

  _head(icon, title, chip) {
    return `<div class="head"><ha-icon icon="${icon}"></ha-icon><div class="title">${title}</div>${chip ? `<div class="chip ${chip.cls}">${chip.text}</div>` : ""}</div>`;
  }

  _wrap(inner, cls = "") {
    return `<style>${STYLE}</style><ha-card class="${cls}">${inner}</ha-card>`;
  }

  _bind() {
    this.shadowRoot.querySelectorAll("[data-key]").forEach((el) => el.addEventListener("click", () => this._more(el)));
  }

  _draw() {
    if (!this._config) return;
    if (!this._found) {
      this.shadowRoot.innerHTML = this._wrap(`<div class="empty">${this._t("noEntities")}</div>`);
      return;
    }
    const html = this.render();
    this.style.display = html === null ? "none" : "";
    if (html !== null) {
      this.shadowRoot.innerHTML = html;
      this._bind();
    }
  }

  render() { return ""; }
}

/* ---- Tank -------------------------------------------------------------------------------------------------------- */

class EcoRouteTankCard extends EcoRouteBase {
  static get defaults() { return { fuel: "both", style: "ring" }; }
  static get editorSchema() {
    return [
      { name: "fuel", selector: { select: { options: [{ value: "both", label: "both" }, { value: "lpg", label: "LPG" }, { value: "petrol", label: "Petrol" }] } } },
      { name: "style", selector: { select: { options: [{ value: "ring", label: "ring" }, { value: "bar", label: "bar" }] } } },
      { name: "name", selector: { text: {} } },
      { name: "warn", selector: { number: { min: 5, max: 90, mode: "box" } } },
      { name: "low", selector: { number: { min: 1, max: 50, mode: "box" } } },
    ];
  }
  getCardSize() { return 3; }
  getGridOptions() { return { columns: 12, rows: "auto", min_columns: 6 }; }

  _fuel(fuel) {
    return { fuel, label: this._t(fuel), pct: this._num(`${fuel}_level_percent`), liters: this._num(`${fuel}_level`),
             range: this._num(`${fuel}_range`), key: `${fuel}_level` };
  }

  render() {
    const c = this._config;
    const fuels = (c.fuel === "both" ? ["lpg", "petrol"] : [c.fuel]).map((f) => this._fuel(f));
    const warn = c.warn || 30, crit = c.low || 15;
    const body = c.style === "bar"
      ? fuels.map((f) => `
          <button class="stat" style="display:block;width:100%;margin-top:8px;text-align:left;padding:10px 12px" data-key="${f.key}">
            <div style="display:flex;justify-content:space-between;align-items:baseline">
              <span class="lbl">${f.label}</span>
              <span class="val">${this._fmt(f.pct)}<span class="unit"> %</span> · ${f.liters === null ? "–" : this._fmt(f.liters, 1) + " " + this._t("liters")}</span>
            </div>
            <div class="hbar" style="margin:8px 0 6px"><div style="width:${f.pct === null ? 0 : Math.min(100, f.pct)}%;background:${this._tone(f.pct, warn, crit)}"></div></div>
            <div class="sub dim">${f.range === null ? "" : this._t("range") + " " + this._fmt(f.range) + " km"}</div>
          </button>`).join("")
      : `<div class="gauges" style="grid-template-columns:repeat(${fuels.length},1fr)">${fuels.map((f) => `
          <div>${this._ring(f.label, f.pct, this._ringCenter(f.pct), f.key, { warn, crit })}
            <div class="sub" style="text-align:center">${f.liters === null ? "–" : this._fmt(f.liters, 1) + " " + this._t("liters")}</div>
            <div class="sub dim" style="text-align:center">${f.range === null ? "" : this._fmt(f.range) + " km"}</div></div>`).join("")}</div>`;
    return this._wrap(`${this._head("mdi:gas-station", c.name || this._t("tank"))}${body}`);
  }
}

/* ---- Reichweite -------------------------------------------------------------------------------------------------- */

class EcoRouteRangeCard extends EcoRouteBase {
  static get editorSchema() { return [{ name: "name", selector: { text: {} } }]; }
  getGridOptions() { return { columns: 12, rows: "auto", min_columns: 6 }; }

  render() {
    const lpg = this._num("lpg_range"), petrol = this._num("petrol_range"), total = this._num("total_range");
    const parts = [
      { label: this._t("lpg"), v: lpg, color: "var(--eco-accent)", key: "lpg_range" },
      { label: this._t("petrol"), v: petrol, color: "var(--eco-warn)", key: "petrol_range" },
    ].filter((p) => p.v !== null);
    const sum = parts.reduce((a, p) => a + p.v, 0) || 1;
    return this._wrap(`
      ${this._head("mdi:map-marker-distance", this._config.name || this._t("range"))}
      <div class="big" data-key="total_range" style="cursor:pointer">${this._fmt(total)}<span class="unit"> km</span></div>
      <div class="lbl">${this._t("total")}</div>
      <div class="split">${parts.map((p) => `<div style="flex-grow:${p.v / sum};background:${p.color}"></div>`).join("")}</div>
      <div class="legend">${parts.map((p) => `<span data-key="${p.key}" style="cursor:pointer"><span class="dot" style="background:${p.color}"></span>${p.label} <b>${this._fmt(p.v)} km</b></span>`).join("")}</div>`);
  }
}

/* ---- Status / Tacho ---------------------------------------------------------------------------------------------- */

class EcoRouteStatusCard extends EcoRouteBase {
  static get defaults() { return { max_speed: 200 }; }
  static get editorSchema() {
    return [{ name: "name", selector: { text: {} } }, { name: "max_speed", selector: { number: { min: 100, max: 300, mode: "box" } } }];
  }
  getGridOptions() { return { columns: 12, rows: "auto", min_columns: 6 }; }

  render() {
    const max = this._config.max_speed || 200;
    const speed = this._num("speed");
    const frac = speed === null ? 0 : Math.max(0, Math.min(1, speed / max));
    const arc = 0.75 * CIRC;
    const id = `s${++uid}`;
    const status = this._status();
    const tone = status.cls === "go" ? "var(--eco-ok)" : status.cls === "off" ? "var(--disabled-text-color, #9e9e9e)" : "var(--eco-accent)";
    const rpm = this._num("rpm"), coolant = this._num("coolant_temperature"), volt = this._num("battery_voltage");
    const dots = [
      ["obd_connected", this._t("obd")], ["engine_running", this._t("engine")],
    ].map(([k, l]) => `<span class="dot" style="background:${this._on(k) ? "var(--eco-ok)" : "var(--divider-color, #888)"}"></span><span class="dim" style="margin-right:10px">${l}</span>`).join("");
    return this._wrap(`
      ${this._head("mdi:speedometer", this._config.name || this._found.name, status)}
      <button class="gauge" data-key="speed" style="--eco-glow:${tone};display:block;width:100%">
        <svg viewBox="0 0 100 100" role="img" style="max-width:190px">
          <defs><linearGradient id="${id}" x1="0" y1="1" x2="1" y2="0"><stop offset="0%" stop-color="var(--eco-ok)"/><stop offset="60%" stop-color="var(--eco-accent)"/><stop offset="100%" stop-color="var(--eco-bad)"/></linearGradient></defs>
          <circle class="track" cx="50" cy="50" r="42" stroke-width="8" stroke-dasharray="${arc.toFixed(1)} ${CIRC.toFixed(1)}" transform="rotate(135 50 50)" stroke-linecap="round"/>
          <circle class="bar" cx="50" cy="50" r="42" stroke-width="8" stroke="url(#${id})" stroke-dasharray="${(arc * frac).toFixed(1)} ${CIRC.toFixed(1)}" transform="rotate(135 50 50)"/>
          <text x="50" y="52" class="pct" font-size="26">${speed === null ? "–" : this._fmt(speed)}</text>
          <text x="50" y="65" class="svg-lbl" font-size="9">km/h</text>
        </svg>
      </button>
      <div class="row">
        ${this._mini(this._t("rpm"), rpm === null ? "–" : this._fmt(rpm), "rpm", "rpm")}
        ${this._mini(this._t("coolant"), coolant === null ? "–" : this._fmt(coolant) + " °C", "", "coolant_temperature", coolant !== null && coolant > 105 ? "var(--eco-bad)" : "")}
        ${this._mini(this._t("voltage"), volt === null ? "–" : this._fmt(volt, 1) + " V", "", "battery_voltage", volt !== null && volt < 12 ? "var(--eco-warn)" : "")}
      </div>
      <div class="foot" style="text-align:left">${dots}</div>`);
  }

  _mini(label, value, unit, key, color = "") {
    return `<button class="stat" data-key="${key}"><div class="lbl">${label}</div><div class="val" ${color ? `style="color:${color}"` : ""}>${value}${unit ? `<span class="unit"> ${unit}</span>` : ""}</div></button>`;
  }
}

/* ---- Fahrt ------------------------------------------------------------------------------------------------------- */

class EcoRouteTripCard extends EcoRouteBase {
  static get defaults() { return { target: 8 }; }
  static get editorSchema() {
    return [{ name: "name", selector: { text: {} } }, { name: "target", selector: { number: { min: 3, max: 20, step: 0.5, mode: "box" } } }];
  }
  getGridOptions() { return { columns: 12, rows: "auto", min_columns: 6 }; }

  _cons(v) {
    if (v === null) return "–";
    const t = this._config.target;
    const tone = v <= t ? "var(--eco-ok)" : v <= t * 1.15 ? "var(--eco-warn)" : "var(--eco-bad)";
    return `<span style="color:${tone}">${this._fmt(v, 1)}</span><span class="unit"> l/100</span>`;
  }

  render() {
    const cur = this._num("trip_distance"), curC = this._num("trip_consumption");
    const last = this._num("last_trip_distance"), lastC = this._num("last_trip_consumption");
    const lastF = this._num("last_trip_fuel"), lastD = this._num("last_trip_duration");
    const when = this._state("last_trip_time");
    return this._wrap(`
      ${this._head("mdi:road-variant", this._config.name || this._t("trip"))}
      <div class="row" style="--cols:2;margin-top:4px">
        <button class="stat" data-key="trip_distance"><div class="lbl">${this._t("trip")}</div>
          <div class="big" style="font-size:1.5em">${this._fmt(cur, 1)}<span class="unit"> km</span></div><div class="val">${this._cons(curC)}</div></button>
        <button class="stat" data-key="last_trip_distance"><div class="lbl">${this._t("last")}</div>
          <div class="big" style="font-size:1.5em">${this._fmt(last, 1)}<span class="unit"> km</span></div><div class="val">${this._cons(lastC)}</div></button>
      </div>
      <div style="margin-top:10px">
        <div class="kv"><span>${this._t("odometer")}</span><span class="val">${this._fmt(this._num("odometer"))} km</span></div>
        <div class="kv"><span>${this._t("fuel")} (${this._t("last")})</span><span class="val">${lastF === null ? "–" : this._fmt(lastF, 2) + " l"}</span></div>
        <div class="kv"><span>${this._t("duration")}</span><span class="val">${lastD === null ? "–" : this._fmt(lastD) + " " + this._t("min")}</span></div>
        <div class="kv"><span>${this._t("last")}</span><span class="val">${when ? this._date(when.state) : "–"}</span></div>
      </div>`);
  }
}

/* ---- Navigation -------------------------------------------------------------------------------------------------- */

class EcoRouteNavigationCard extends EcoRouteBase {
  static get defaults() { return { always: false }; }
  static get editorSchema() { return [{ name: "name", selector: { text: {} } }, { name: "always", selector: { boolean: {} } }]; }
  getGridOptions() { return { columns: 12, rows: "auto", min_columns: 6 }; }

  render() {
    const active = this._on("navigation_active");
    if (!active && !this._config.always) return null;
    if (!active) {
      return this._wrap(`${this._head("mdi:navigation-outline", this._config.name || this._t("nav"))}<div class="dim">${this._t("noNav")}</div>`);
    }
    const dest = this._state("destination");
    const cost = this._num("remaining_cost");
    const eta = this._state("arrival_time");
    return this._wrap(`
      ${this._head("mdi:navigation", this._config.name || this._t("nav"))}
      <div class="nav" data-key="destination">
        <div class="lbl">${this._t("eta")}</div>
        <div class="big">${this._time(eta && eta.state)}</div>
        <div class="nav-dest">${dest ? dest.state : "–"}</div>
        <div class="nav-line"><span>${this._t("rest")} <b>${this._fmt(this._num("remaining_distance"), 1)} km</b></span>
          <span>${this._t("cost")} <b>${cost === null ? "–" : this._fmt(cost, 2) + " €"}</b></span></div>
      </div>`);
  }
}

/* ---- Preise ------------------------------------------------------------------------------------------------------ */

class EcoRoutePricesCard extends EcoRouteBase {
  static get editorSchema() { return [{ name: "name", selector: { text: {} } }]; }
  getGridOptions() { return { columns: 12, rows: "auto", min_columns: 6 }; }

  render() {
    const p = [
      { k: "price_lpg", label: this._t("lpg"), v: this._num("price_lpg") },
      { k: "price_petrol", label: this._t("petrol"), v: this._num("price_petrol") },
      { k: "price_diesel", label: this._t("diesel"), v: this._num("price_diesel") },
    ].filter((x) => x.v !== null);
    const cheapest = p.length ? Math.min(...p.map((x) => x.v)) : null;
    const cons = this._num("last_trip_consumption") ?? this._num("trip_consumption");
    const lpg = this._num("price_lpg");
    const per100 = cons !== null && lpg !== null ? cons * lpg : null;
    return this._wrap(`
      ${this._head("mdi:currency-eur", this._config.name || this._t("prices"))}
      <div class="row" style="--cols:${Math.max(1, p.length)};margin-top:4px">
        ${p.map((x) => `<button class="stat" data-key="${x.k}" style="${x.v === cheapest ? "outline:2px solid var(--eco-ok);outline-offset:-2px" : ""}">
          <div class="lbl">${x.label}</div><div class="val" style="font-size:1.15em">${this._fmt(x.v, 3)}<span class="unit"> €/l</span></div>
          ${x.v === cheapest && p.length > 1 ? `<div class="sub" style="color:var(--eco-ok);font-size:.7em">${this._t("cheapest")}</div>` : ""}</button>`).join("")}
      </div>
      ${per100 === null ? "" : `<div class="kv" style="margin-top:10px"><span>${this._t("cost")} ${this._t("per100")} (${this._t("lpg")})</span><span class="val">${this._fmt(per100, 2)} €</span></div>`}`);
  }
}

/* ---- Verlauf ----------------------------------------------------------------------------------------------------- */

class EcoRouteChartCard extends EcoRouteBase {
  static get defaults() { return { metric: "last_trip_consumption", hours: 168 }; }
  static get editorSchema() {
    return [
      { name: "metric", selector: { select: { options: Object.keys(METRICS).filter((k) => !["destination", "running_fuel", "vehicle", "last_update"].includes(k)).map((k) => ({ value: k, label: k })) } } },
      { name: "hours", selector: { number: { min: 1, max: 2160, mode: "box" } } },
      { name: "name", selector: { text: {} } },
      { name: "target", selector: { number: { min: 0, max: 50, step: 0.5, mode: "box" } } },
    ];
  }
  getGridOptions() { return { columns: 12, rows: "auto", min_columns: 6 }; }

  async _load() {
    const id = this._found && this._found.map[this._config.metric];
    if (!id || !this._hass) return;
    const key = `${id}|${this._config.hours}`;
    if (this._loaded === key && Date.now() - this._loadedAt < 60000) return;
    this._loaded = key; this._loadedAt = Date.now();
    const end = new Date(), start = new Date(end.getTime() - this._config.hours * 3600 * 1000);
    try {
      const res = await this._hass.callWS({
        type: "history/history_during_period", start_time: start.toISOString(), end_time: end.toISOString(),
        entity_ids: [id], minimal_response: true, no_attributes: true, significant_changes_only: false,
      });
      const rows = (res[id] || []).map((r) => ({ t: r.lu * 1000, v: parseFloat(r.s) }))
        .filter((r) => Number.isFinite(r.v) && Number.isFinite(r.t));
      this._points = rows;
    } catch (e) { this._points = []; }
    this._draw();
  }

  render() {
    this._load();
    const metric = this._config.metric;
    const unit = this._unit(metric);
    const pts = this._points || [];
    const title = this._config.name || (this._state(metric) && this._state(metric).attributes.friendly_name
      ? this._state(metric).attributes.friendly_name.replace(this._found.name, "").trim() : metric);
    let svg = `<div class="dim" style="padding:20px 0">${this._t("noHistory")}</div>`;
    if (pts.length >= 2) {
      const W = 300, H = 110, pad = 18;
      const t0 = pts[0].t, t1 = pts[pts.length - 1].t || t0 + 1;
      let lo = Math.min(...pts.map((p) => p.v)), hi = Math.max(...pts.map((p) => p.v));
      if (this._config.target) { lo = Math.min(lo, this._config.target); hi = Math.max(hi, this._config.target); }
      if (hi === lo) { hi += 1; lo -= 1; }
      const x = (t) => pad + ((t - t0) / (t1 - t0 || 1)) * (W - pad * 2);
      const y = (v) => H - pad - ((v - lo) / (hi - lo)) * (H - pad * 2);
      let d = `M${x(pts[0].t).toFixed(1)},${y(pts[0].v).toFixed(1)}`;
      for (let i = 1; i < pts.length; i++) d += ` H${x(pts[i].t).toFixed(1)} V${y(pts[i].v).toFixed(1)}`;
      const area = `${d} V${H - pad} H${x(pts[0].t).toFixed(1)} Z`;
      const tgt = this._config.target ? `<line class="tgt" x1="${pad}" x2="${W - pad}" y1="${y(this._config.target).toFixed(1)}" y2="${y(this._config.target).toFixed(1)}"/>` : "";
      svg = `<svg viewBox="0 0 ${W} ${H}" preserveAspectRatio="none">
        <defs><linearGradient id="area" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="var(--eco-accent)"/><stop offset="100%" stop-color="transparent"/></linearGradient></defs>
        ${tgt}<path class="area" d="${area}"/><path class="line" d="${d}"/>
        <text class="axis" x="${pad}" y="10">${this._fmt(hi, 1)}</text><text class="axis" x="${pad}" y="${H - 4}">${this._fmt(lo, 1)} ${unit}</text></svg>`;
    }
    const cur = this._num(metric);
    return this._wrap(`
      ${this._head("mdi:chart-line", title)}
      <div class="big" style="font-size:1.5em" data-key="${metric}">${this._fmt(cur, (METRICS[metric] || {}).digits ?? 1)}<span class="unit"> ${unit}</span></div>
      <div class="chart">${svg}</div>`);
  }
}

/* ---- Einzelkachel ------------------------------------------------------------------------------------------------ */

class EcoRouteTile extends EcoRouteBase {
  static get defaults() { return { metric: "lpg_level_percent" }; }
  static get editorSchema() {
    return [
      { name: "metric", selector: { select: { options: Object.keys(METRICS).map((k) => ({ value: k, label: k })) } } },
      { name: "name", selector: { text: {} } },
      { name: "max", selector: { number: { min: 0, max: 100000, mode: "box" } } },
    ];
  }
  getGridOptions() { return { columns: 6, rows: "auto", min_columns: 3 }; }
  getCardSize() { return 1; }

  render() {
    const key = this._config.metric;
    const m = METRICS[key] || {};
    const s = this._state(key);
    const raw = s ? s.state : null;
    const num = s ? parseFloat(s.state) : NaN;
    const isNum = Number.isFinite(num);
    let tone = "var(--eco-accent)";
    if (isNum && m.critLow !== undefined && num < m.critLow) tone = "var(--eco-bad)";
    else if (isNum && m.warnLow !== undefined && num < m.warnLow) tone = "var(--eco-warn)";
    else if (isNum && m.warnHigh !== undefined && num > m.warnHigh) tone = "var(--eco-bad)";
    else if (isNum && (m.warnLow !== undefined || m.critLow !== undefined)) tone = "var(--eco-ok)";
    const max = this._config.max || m.max;
    const meter = isNum && max ? `<div class="meter"><div style="width:${Math.max(0, Math.min(100, (num / max) * 100))}%"></div></div>` : "";
    const name = this._config.name || (s && s.attributes.friendly_name ? s.attributes.friendly_name.replace(this._found.name, "").trim() : key);
    let value = "–";
    if (raw !== null) {
      value = isNum ? this._fmt(num, m.digits ?? 0) : (key === "running_fuel" ? this._t(raw) : raw);
      const unit = this._unit(key);
      if (isNum && unit) value += `<span class="unit"> ${unit}</span>`;
    }
    return this._wrap(`
      <div class="tile" data-key="${key}" style="--tone:${tone}">
        <div class="ico"><ha-icon icon="${m.icon || "mdi:car"}"></ha-icon></div>
        <div class="txt" style="flex:1"><div class="lbl">${name}</div><div class="val">${value}</div>${meter}</div>
      </div>`, "compact");
  }
}

/* ---- Überblick --------------------------------------------------------------------------------------------------- */

class EcoRouteCard extends EcoRouteBase {
  static get defaults() { return { show_trip: true, show_navigation: true, show_prices: true }; }
  static get editorSchema() {
    return [
      { name: "name", selector: { text: {} } },
      { name: "show_trip", selector: { boolean: {} } },
      { name: "show_navigation", selector: { boolean: {} } },
      { name: "show_prices", selector: { boolean: {} } },
    ];
  }
  getCardSize() { return 6; }
  getGridOptions() { return { columns: 12, rows: "auto", min_columns: 6 }; }

  render() {
    const c = this._config;
    const lpg = this._num("lpg_level_percent"), petrol = this._num("petrol_level_percent");
    const total = this._num("total_range");
    const last = this._state("last_update");
    const nav = c.show_navigation && this._on("navigation_active");
    const stat = (label, value, key) => `<button class="stat" data-key="${key}"><div class="lbl">${label}</div><div class="val">${value}</div></button>`;
    const tripText = (d, k) => {
      const dist = this._num(d), cons = this._num(k);
      return dist === null ? "–" : `${this._fmt(dist, 1)} km` + (cons === null ? "" : ` · ${this._fmt(cons, 1)} l`);
    };
    const eta = this._state("arrival_time");
    const dest = this._state("destination");
    const cost = this._num("remaining_cost");
    return this._wrap(`
      ${this._head("mdi:car-side", c.name || this._found.name, this._status())}
      <div class="gauges" style="grid-template-columns:1fr auto 1fr">
        <div>${this._ring(this._t("lpg"), lpg, this._ringCenter(lpg), "lpg_level")}
          <div class="sub" style="text-align:center">${this._num("lpg_level") === null ? "–" : this._fmt(this._num("lpg_level"), 1) + " l"}</div>
          <div class="sub dim" style="text-align:center">${this._num("lpg_range") === null ? "" : this._fmt(this._num("lpg_range")) + " km"}</div></div>
        <button class="total" data-key="total_range"><div class="big">${this._fmt(total)}<span class="unit"> km</span></div><div class="sub dim">${this._t("total")}</div></button>
        <div>${this._ring(this._t("petrol"), petrol, this._ringCenter(petrol), "petrol_level")}
          <div class="sub" style="text-align:center">${this._num("petrol_level") === null ? "–" : this._fmt(this._num("petrol_level"), 1) + " l"}</div>
          <div class="sub dim" style="text-align:center">${this._num("petrol_range") === null ? "" : this._fmt(this._num("petrol_range")) + " km"}</div></div>
      </div>
      ${nav ? `<div class="nav" data-key="destination" style="margin-top:10px"><div class="lbl">${this._t("nav")}</div>
        <div class="nav-dest">${dest ? dest.state : "–"}</div>
        <div class="nav-line"><span>${this._t("eta")} <b>${this._time(eta && eta.state)}</b></span><span>${this._t("rest")} <b>${this._fmt(this._num("remaining_distance"), 1)} km</b></span>
        <span>${this._t("cost")} <b>${cost === null ? "–" : this._fmt(cost, 2) + " €"}</b></span></div></div>` : ""}
      ${c.show_trip ? `<div class="row">${stat(this._t("odometer"), this._fmt(this._num("odometer")) + " km", "odometer")}
        ${stat(this._t("trip"), tripText("trip_distance", "trip_consumption"), "trip_distance")}
        ${stat(this._t("last"), tripText("last_trip_distance", "last_trip_consumption"), "last_trip_distance")}</div>` : ""}
      ${c.show_prices ? `<div class="row" style="--cols:3;margin-top:10px;font-size:.85em;color:var(--secondary-text-color);display:flex;gap:16px;justify-content:center">
        <span>${this._t("lpg")} <b style="color:var(--primary-text-color)">${this._fmt(this._num("price_lpg"), 3)}</b></span>
        <span>${this._t("petrol")} <b style="color:var(--primary-text-color)">${this._fmt(this._num("price_petrol"), 3)}</b></span><span>€/l</span></div>` : ""}
      <div class="foot">${last ? this._t("ago") + " " + this._ago(last.state) : ""}</div>`);
  }
}

/* ---- Grafischer Editor ------------------------------------------------------------------------------------------- */

class EcoRouteEditor extends HTMLElement {
  setConfig(config) { this._config = config; this._render(); }
  set hass(hass) { this._hass = hass; this._render(); }

  _render() {
    if (!this._config || !this._hass) return;
    if (!this._form) {
      this._form = document.createElement("ha-form");
      this._form.computeLabel = (s) => {
        const lang = ((this._hass && this._hass.language) || "en").slice(0, 2);
        const ed = (LABELS[lang] || LABELS.en).editor;
        return ed[s.name] || s.name;
      };
      this._form.addEventListener("value-changed", (ev) => {
        this._config = ev.detail.value;
        this.dispatchEvent(new CustomEvent("config-changed", { detail: { config: this._config }, bubbles: true, composed: true }));
      });
      this.appendChild(this._form);
    }
    this._form.hass = this._hass;
    this._form.data = this._config;
    this._form.schema = this._schema || [];
  }
}

/* Die Integration lädt dieses Skript früh, noch vor dem Start der Oberfläche. Home Assistant ersetzt dabei sein
 * Elementregister; was vorher definiert wurde, ginge verloren („Custom element doesn't exist“).
 * Darum erst definieren, wenn die Oberfläche (`home-assistant`) steht. */
const CARDS = [
  ["ecoroute-card", EcoRouteCard, "EcoRoute", "Überblick: Tank, Reichweite, Navigation, Fahrten und Preise."],
  ["ecoroute-tank-card", EcoRouteTankCard, "EcoRoute Tank", "Tankanzeige für LPG und Benzin als Ring oder Balken."],
  ["ecoroute-range-card", EcoRouteRangeCard, "EcoRoute Reichweite", "Gesamtreichweite mit Aufteilung auf beide Tanks."],
  ["ecoroute-status-card", EcoRouteStatusCard, "EcoRoute Status", "Tacho mit Fahrstatus, Drehzahl, Kühlmittel und Bordspannung."],
  ["ecoroute-trip-card", EcoRouteTripCard, "EcoRoute Fahrt", "Aktuelle und letzte Fahrt mit Verbrauch."],
  ["ecoroute-navigation-card", EcoRouteNavigationCard, "EcoRoute Navigation", "Ziel, Ankunft, Reststrecke und Kosten; blendet sich ohne Navigation aus."],
  ["ecoroute-prices-card", EcoRoutePricesCard, "EcoRoute Preise", "Kraftstoffpreise und Kosten je 100 km."],
  ["ecoroute-chart-card", EcoRouteChartCard, "EcoRoute Verlauf", "Verlauf eines Messwerts, z. B. Verbrauch der Fahrten."],
  ["ecoroute-tile", EcoRouteTile, "EcoRoute Kachel", "Einzelwert als kleine Kachel."],
];

const define = () => {
  if (!customElements.get("ecoroute-card-editor")) customElements.define("ecoroute-card-editor", EcoRouteEditor);
  for (const [tag, cls] of CARDS) if (!customElements.get(tag)) customElements.define(tag, cls);
};
if (customElements.get("home-assistant")) define();
else customElements.whenDefined("home-assistant").then(define);

window.customCards = window.customCards || [];
for (const [type, , name, description] of CARDS) {
  if (!window.customCards.some((c) => c.type === type)) window.customCards.push({ type, name, description, preview: false });
}
