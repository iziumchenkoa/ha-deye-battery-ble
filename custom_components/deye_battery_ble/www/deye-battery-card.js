/* Deye Battery Card: the battery and all of its cells. Part of Deye Battery BLE. */

const TEXT = {
  en: {
    name: "Deye Battery Card",
    description: "Charge, power and the voltage of every cell of a Deye battery.",
    title: "Deye Battery",
    charging: "Charging",
    discharging: "Discharging",
    idle: "Idle",
    offline: "No connection",
    missing: "No Deye battery found. Add the Deye Battery BLE integration first.",
    cells: "Cells",
    unit: "Voltage, V",
    cell: "Cell",
    delta: "Difference",
    mv: "mV",
    w: "W",
    v: "V",
    voltage: "Voltage",
    temperature: "Temp.",
    soh: "Health",
    cycles: "Cycles",
    device: "Battery",
    label: "Name",
    animation: "Animate while charging and discharging",
  },
  uk: {
    name: "Картка батареї Deye",
    description: "Заряд, потужність і напруга кожної комірки батареї Deye.",
    title: "Батарея Deye",
    charging: "Заряджається",
    discharging: "Розряджається",
    idle: "Очікує",
    offline: "Немає зв'язку",
    missing: "Батарею Deye не знайдено. Спершу додайте інтеграцію Deye Battery BLE.",
    cells: "Комірки",
    unit: "Напруга, В",
    cell: "Комірка",
    delta: "Різниця",
    mv: "мВ",
    w: "Вт",
    v: "В",
    voltage: "Напруга",
    temperature: "Темп.",
    soh: "Стан",
    cycles: "Цикли",
    device: "Батарея",
    label: "Назва",
    animation: "Анімація під час заряджання й розряджання",
  },
};

const DOMAIN = "deye_battery_ble";
const IDLE_WATTS = 20;
// Difference between the cells, in millivolts, from which the badge changes colour.
const DELTA_WARNING = 50;
const DELTA_ALERT = 150;
// One animation cycle in seconds: the more power, the faster it moves.
const pace = (watts) => (watts < 1000 ? 2.4 : watts < 3000 ? 1.6 : 1);
const SCALE = { mV: 0.001, µV: 1e-6, kV: 1000, kW: 1000, MW: 1e6, mW: 0.001 };

const text = (hass) =>
  (hass?.locale?.language || hass?.language || "en").startsWith("uk") ? TEXT.uk : TEXT.en;
const escape = (value) =>
  String(value).replace(/[&<>"']/g, (char) => `&#${char.charCodeAt(0)};`);

const STYLE = `
  :host {
    --good: #2e7d32; --good-bg: #dff0e0; --good-ink: #1f6b25;
    --high: #1565c0; --high-bg: #dceafa; --high-ink: #0f559f;
    --low: #b84a00; --low-bg: #fde8d8; --low-ink: #9c3f00;
    --alert-bg: #fbdcdc; --alert-ink: #a31515;
    --off-bg: #e6e9eb; --off-ink: #50575d;
    --wall: #dfeaf0; --tile: #d0dfe7; --floor: #a87448; --edge: #8a5c36;
    --metal: #8d979f; --unit: #f4f6f7; --side: #c9d0d6; --shade: #b4c6d0;
    display: block;
  }
  :host([dark]) {
    --good-bg: #1f3a22; --good-ink: #8fd694;
    --high-bg: #1a324d; --high-ink: #9cc8fa;
    --low-bg: #472a17; --low-ink: #ffb486;
    --alert-bg: #4d1d1d; --alert-ink: #ffaaa5;
    --off-bg: #33383b; --off-ink: #b4bbc0;
    --wall: #26343c; --tile: #2f4049; --floor: #5e432d; --edge: #48331f;
    --metal: #7c868e; --unit: #d3d8dc; --side: #a5adb4; --shade: #1b272d;
  }
  ha-card {
    overflow: hidden; color: var(--primary-text-color);
    font-variant-numeric: tabular-nums; container-type: inline-size;
  }
  button {
    font: inherit; color: inherit; background: none; border: 0; margin: 0; padding: 0;
    text-align: inherit; cursor: pointer; border-radius: 6px; min-width: 0;
  }
  button:focus-visible { outline: 2px solid var(--primary-color); outline-offset: 2px; }
  .scene {
    position: relative; height: 112px; background:
      linear-gradient(var(--edge) 3px, var(--floor) 3px) bottom / 100% 14px no-repeat,
      linear-gradient(var(--tile) 1px, transparent 1px) 0 0 / 38px 26px,
      linear-gradient(90deg, var(--tile) 1px, transparent 1px) 0 0 / 38px 26px, var(--wall);
  }
  .scene > svg { position: absolute; right: 0; top: 0; width: 120px; height: 112px; }
  .head { position: absolute; inset: 0 110px 14px 14px; display: flex; gap: 12px; align-items: center; }
  .icon {
    position: relative; flex: none; width: 44px; height: 44px; border-radius: 50%; display: grid; place-items: center;
    background: var(--ha-card-background, var(--card-background-color, #fff)); color: var(--state-ink);
  }
  .title { min-width: 0; display: flex; flex-direction: column; gap: 4px; align-items: flex-start; }
  h2 {
    margin: 0; max-width: 100%; font-size: 18px; line-height: 22px; font-weight: 500;
    overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
  }
  .chip {
    display: inline-flex; align-items: center; height: 26px; padding: 0 8px; border-radius: 13px;
    font-size: 13px; font-weight: 500; white-space: nowrap;
  }
  .good { --bg: var(--good-bg); --ink: var(--good-ink); }
  .high { --bg: var(--high-bg); --ink: var(--high-ink); }
  .low { --bg: var(--low-bg); --ink: var(--low-ink); }
  .alert { --bg: var(--alert-bg); --ink: var(--alert-ink); }
  .off { --bg: var(--off-bg); --ink: var(--off-ink); }
  .chip, .cell span { background: var(--bg); color: var(--ink); }
  .body { display: flex; flex-direction: column; gap: 14px; padding: 14px; }
  .row { display: flex; justify-content: space-between; align-items: baseline; gap: 8px; }
  .soc { font-size: 34px; line-height: 38px; }
  .soc small { font-size: 16px; }
  .power { font-size: 15px; font-weight: 500; }
  .muted, small { color: var(--secondary-text-color); }
  .bar { height: 5px; border-radius: 3px; background: var(--off-bg); margin-top: 6px; overflow: hidden; }
  .bar > div { height: 100%; border-radius: 3px; background: var(--good); overflow: hidden; }
  .label { font-size: 13px; margin-bottom: 8px; }
  .label b { font-weight: 500; }
  .cells { display: grid; grid-template-columns: repeat(8, minmax(0, 1fr)); gap: 8px 5px; }
  .cell { position: relative; display: flex; flex-direction: column; align-items: center; text-align: center; }
  .cell::before { content: ""; width: 14px; height: 4px; border-radius: 2px 2px 0 0; background: var(--metal); }
  .cell span { display: block; width: 100%; box-sizing: border-box; border-radius: 6px; padding: 5px 0; font-size: 12px; line-height: 15px; }
  .cell b { display: block; font-size: 12px; line-height: 17px; font-weight: 600; }
  .chips { display: flex; flex-wrap: wrap; gap: 6px; }
  .chips button { border-radius: 13px; }
  .facts {
    display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 8px;
    border-top: 1px solid var(--divider-color); padding-top: 12px;
  }
  .facts span { display: block; font-size: 12px; color: var(--secondary-text-color); }
  .facts b { font-size: 15px; font-weight: 500; white-space: nowrap; }
  .empty { padding: 16px; }
  /* Movement. --t keeps the phase when new values redraw the card, --i is the cell. */
  .flow, .shine, .pulse { display: none; }
  .wave { fill: rgba(255, 255, 255, 0.65); opacity: 0; }
  .moving { --step: calc(var(--pace) / 16); --start: calc(var(--t) * -1ms); }
  .charging { --glow: #5fd06a; --way: normal; }
  .discharging { --glow: #58a8ff; --way: reverse; }
  .moving .flow {
    display: block; stroke: var(--glow); animation: flow calc(var(--pace) / 2) linear var(--start) infinite var(--way);
  }
  .moving .shine {
    display: block; width: 40%; height: 100%;
    background: linear-gradient(90deg, transparent, rgba(255, 255, 255, 0.75), transparent);
    animation: shine var(--pace) linear var(--start) infinite var(--way);
  }
  .moving .pulse {
    display: block; position: absolute; inset: 0; border-radius: 50%; border: 2px solid var(--glow);
    animation: pulse var(--pace) ease-out var(--start) infinite;
  }
  .moving .wave, .moving .cell::after {
    animation: wave var(--pace) linear calc(var(--start) + var(--i) * var(--step)) infinite var(--way);
  }
  .moving.discharging .wave, .moving.discharging .cell::after {
    animation-delay: calc(var(--start) - var(--i) * var(--step));
  }
  .moving .cell::after {
    content: ""; position: absolute; top: 0; width: 14px; height: 4px;
    border-radius: 2px 2px 0 0; background: var(--glow); opacity: 0;
  }
  @keyframes flow { to { stroke-dashoffset: -14; } }
  @keyframes shine { from { transform: translateX(-100%); } to { transform: translateX(250%); } }
  @keyframes pulse { from { transform: scale(1); opacity: 0.9; } 80%, to { transform: scale(1.35); opacity: 0; } }
  @keyframes wave { 0% { opacity: 1; } 45%, 90% { opacity: 0; } 100% { opacity: 1; } }
  @media (prefers-reduced-motion: reduce) {
    .moving .flow, .moving .shine, .moving .pulse, .moving .wave, .moving .cell::after { display: none; animation: none; }
  }
  @container (min-width: 380px) {
    .cell b { font-size: 13px; }
  }
  @container (max-width: 320px) {
    .cells { grid-template-columns: repeat(4, minmax(0, 1fr)); }
    .facts { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  }
`;

// Home Assistant replaces customElements and HTMLElement while it starts. A card defined
// earlier is unknown to the dashboard, so wait for the app itself first.
await customElements.whenDefined("home-assistant");

class DeyeBatteryCard extends HTMLElement {
  static getStubConfig() {
    return {};
  }

  static getConfigForm() {
    const words = text(document.querySelector("home-assistant")?.hass);
    return {
      schema: [
        { name: "device_id", selector: { device: { integration: DOMAIN } } },
        { name: "name", selector: { text: {} } },
        { name: "animation", default: true, selector: { boolean: {} } },
      ],
      computeLabel: (field) =>
        ({ name: words.label, device_id: words.device, animation: words.animation })[field.name],
    };
  }

  setConfig(config) {
    this._config = config || {};
    this._shown = undefined;
    this._ids = undefined;
    if (this._hass) this.hass = this._hass;
  }

  getCardSize() {
    return 8;
  }

  getGridOptions() {
    return { columns: 12, min_columns: 6, rows: "auto" };
  }

  set hass(hass) {
    this._hass = hass;
    if (!this._config) return;
    if (!this._ids || this._registry !== hass.entities) this._findEntities();
    const used = Object.values(this._ids).map((id) => hass.states[id]);
    const look = [hass.themes?.darkMode, hass.locale, hass.language];
    const shown = [...look, ...used];
    if (this._shown?.length === shown.length && shown.every((x, i) => x === this._shown[i])) return;
    this._shown = shown;
    this._render();
  }

  /** Map sensor keys to entity ids. Works after renames and in any language. */
  _findEntities() {
    const { entities, devices } = this._hass;
    this._registry = entities;
    const ours = Object.values(entities || {}).filter((entry) => entry.platform === DOMAIN);
    const device =
      this._config.device_id || ours.find((entry) => devices?.[entry.device_id])?.device_id;
    this._device = device;
    const ids = {};
    const cells = [];
    for (const entry of ours) {
      if (entry.device_id !== device) continue;
      if (entry.translation_key === "cell") cells.push(entry.entity_id);
      else ids[entry.translation_key] = entry.entity_id;
    }
    this._ids = { ...ids, ...this._cells };
    const key = cells.sort().join();
    if (!cells.length || key === this._cellKey) return;
    this._cellKey = key;
    this._loadCells(cells, key);
  }

  /** All cells share a translation key, so their numbers come from the unique ids. */
  async _loadCells(ids, key) {
    try {
      const found = await this._hass.callWS({
        type: "config/entity_registry/get_entries",
        entity_ids: ids,
      });
      if (key !== this._cellKey) return;
      this._cells = {};
      for (const entry of Object.values(found)) {
        const match = /_(cell_\d+)$/.exec(entry?.unique_id || "");
        if (match) this._cells[match[1]] = entry.entity_id;
      }
      this._ids = undefined;
      this.hass = this._hass;
    } catch (err) {
      // Try again with the next registry update.
      this._cellKey = undefined;
      console.warn("deye-battery-card: cannot read the cell list", err);
    }
  }

  /** Value in volts, watts, or the sensor's own unit. */
  _value(key) {
    const state = this._hass.states[this._ids[key]];
    const value = state ? parseFloat(state.state) : NaN;
    return value * (SCALE[state?.attributes.unit_of_measurement] ?? 1);
  }

  _format(value, digits, sign = false) {
    if (!Number.isFinite(value)) return "—";
    return new Intl.NumberFormat(this._hass.locale?.language || this._hass.language, {
      minimumFractionDigits: digits,
      maximumFractionDigits: digits,
      useGrouping: false,
      signDisplay: sign ? "exceptZero" : "auto",
    }).format(value);
  }

  /** A button that opens the history of a sensor. */
  _button(key, cls, label, content, style = "") {
    const id = this._ids[key];
    if (!id) return `<div class="${cls}">${content}</div>`;
    const aria = label ? ` aria-label="${escape(label)}"` : "";
    return `<button type="button" class="${cls}" data-id="${escape(id)}"${aria}${style && ` style="${style}"`}>${content}</button>`;
  }

  _render() {
    if (!this.shadowRoot) {
      this.attachShadow({ mode: "open" }).addEventListener("click", (event) => {
        const entityId = event.target.closest("[data-id]")?.dataset.id;
        if (!entityId) return;
        this.dispatchEvent(
          new CustomEvent("hass-more-info", { bubbles: true, composed: true, detail: { entityId } })
        );
      });
    }
    const words = text(this._hass);
    this.toggleAttribute("dark", Boolean(this._hass.themes?.darkMode));
    const focused = this.shadowRoot.activeElement?.dataset.id;
    const content = this._device ? this._content(words) : `<div class="empty">${words.missing}</div>`;
    this.shadowRoot.innerHTML = `<style>${STYLE}</style><ha-card>${content}</ha-card>`;
    if (focused) this.shadowRoot.querySelector(`[data-id="${CSS.escape(focused)}"]`)?.focus();
  }

  _content(words) {
    const soc = this._value("soc");
    const power = this._value("power");
    const online = Number.isFinite(power);
    let state = "idle";
    if (!online) state = "offline";
    else if (power > IDLE_WATTS) state = "charging";
    else if (power < -IDLE_WATTS) state = "discharging";
    const tone = { charging: "good", discharging: "high", idle: "off", offline: "off" }[state];

    const keys = Object.keys(this._ids).filter((key) => key.startsWith("cell_") && /\d$/.test(key)).sort();
    const volts = keys.map((key) => this._value(key));
    const known = volts.filter(Number.isFinite);
    const max = Math.max(...known);
    const min = Math.min(...known);
    const differ = known.length > 1 && max > min;
    const high = differ ? volts.indexOf(max) : -1;
    const low = differ ? volts.indexOf(min) : -1;
    const delta = known.length ? Math.round((max - min) * 1000) : NaN;
    const tones = volts.map((value, i) => {
      if (!Number.isFinite(value)) return "off";
      return i === high ? "high" : i === low ? "low" : "good";
    });
    const number = (i) => Number(keys[i].slice(5));

    const cells = keys.map((key, i) => {
      const full = this._format(volts[i], 3);
      const label = `${words.cell} ${number(i)}: ${full} ${words.v}`;
      return this._button(key, `cell ${tones[i]}`, label, `<span>${number(i)}<b>${full}</b></span>`, `--i: ${i}`);
    });
    const badge = (i, cls, mark) =>
      this._button(keys[i], "", "", `<span class="chip ${cls}">${mark} №${number(i)} · ${this._format(volts[i], 3)}</span>`);
    const deltaTone = delta >= DELTA_ALERT ? "alert" : delta >= DELTA_WARNING ? "low" : "good";

    const cold = this._value("cell_temperature_min");
    const warm = this._value("cell_temperature_max");
    const degrees = Number.isFinite(cold) && Number.isFinite(warm)
      ? `${this._format(cold, 0)}${cold === warm ? "" : `–${this._format(warm, 0)}`}°`
      : "—";
    const unit = (value, suffix) => (value === "—" ? value : `${value} ${suffix}`);
    const fact = (key, label, value) =>
      this._button(key, "", "", `<span>${label}</span><b>${value}</b>`);
    const percent = Number.isFinite(soc) ? Math.min(100, Math.max(0, soc)) : 0;

    const moves = (state === "charging" || state === "discharging") && this._config.animation !== false;
    const motion = moves
      ? `class="moving ${state}" style="--pace: ${pace(Math.abs(power))}s; --t: ${Math.round(performance.now())}"`
      : "";

    return `<div ${motion}>
      <div class="scene">
        ${this._scene(tones, this._format(soc, 0))}
        <div class="head">
          <div class="icon ${tone}" style="color: var(--ink)">
            <span class="pulse"></span>
            <svg aria-hidden="true" width="24" height="24" viewBox="0 0 24 24" fill="currentColor"><path d="M13 2 4 14h6l-1 8 9-12h-6z"/></svg>
          </div>
          <div class="title">
            <h2>${escape(this._config.name || words.title)}</h2>
            <span class="chip ${tone}">${words[state]}</span>
          </div>
        </div>
      </div>
      <div class="body">
        <div>
          <div class="row">
            ${this._button("soc", "soc", "", `${this._format(soc, 0)}<small> %</small>`)}
            ${this._button("power", "power", "", unit(this._format(power, 0, true), words.w))}
          </div>
          <div class="bar"><div style="width: ${percent}%"><div class="shine"></div></div></div>
        </div>
        <div>
          <div class="row label"><b>${words.cells}</b><span class="muted">${words.unit}</span></div>
          <div class="cells">${cells.join("")}</div>
        </div>
        <div class="chips">
          ${differ ? badge(high, "high", "▲") + badge(low, "low", "▼") : ""}
          ${known.length ? this._button("cell_voltage_delta", "", "", `<span class="chip ${deltaTone}">${words.delta} ${delta} ${words.mv}</span>`) : ""}
        </div>
        <div class="facts">
          ${fact("voltage", words.voltage, unit(this._format(this._value("voltage"), 1), words.v))}
          ${fact("cell_temperature_max", words.temperature, degrees)}
          ${fact("soh", words.soh, unit(this._format(this._value("soh"), 0), "%"))}
          ${fact("cycles", words.cycles, this._format(this._value("cycles"), 0))}
        </div>
      </div>
    </div>`;
  }

  _scene(tones, soc) {
    const colour = { good: "--good", high: "--high", low: "--low", off: "--metal" };
    const bars = tones.map((tone, i) => {
      const box = `x="${307 + (i % 8) * 6}" y="${48 + Math.floor(i / 8) * 20}" width="4" height="15" rx="1"`;
      const light = `<rect class="wave" ${box} style="--i: ${i}"/>`;
      return `<rect ${box} style="fill: var(${colour[tone]})"/>${light}`;
    });
    const screen = soc === "—" ? "--" : `${soc}%`;
    return `<svg aria-hidden="true" viewBox="268 0 120 112">
      <path d="M300 34h-22V0" fill="none" style="stroke: var(--metal)" stroke-width="4"/>
      <path class="flow" d="M278 0V34H300" fill="none" stroke-width="5" stroke-linecap="round" stroke-dasharray="0.1 13.9"/>
      <path d="M318 98h66l4 4h-74z" style="fill: var(--edge)"/><rect x="368" y="14" width="8" height="84" style="fill: var(--shade)"/>
      <rect x="298" y="10" width="72" height="88" rx="6" style="fill: var(--unit)"/>
      <path d="M362 10h2a6 6 0 0 1 6 6v76a6 6 0 0 1-6 6h-2z" style="fill: var(--side)"/>
      <rect x="306" y="18" width="48" height="20" rx="3" fill="#22292e"/>
      <text x="330" y="33" text-anchor="middle" font-size="14" font-weight="700" fill="#8fe39a">${screen}</text>
      ${bars.join("")}
      <rect x="304" y="98" width="10" height="4" fill="#3b4247"/><rect x="350" y="98" width="10" height="4" fill="#3b4247"/>
    </svg>`;
  }
}

if (!customElements.get("deye-battery-card")) {
  customElements.define("deye-battery-card", DeyeBatteryCard);
  const words = navigator.language?.startsWith("uk") ? TEXT.uk : TEXT.en;
  window.customCards = window.customCards || [];
  window.customCards.push({
    type: "deye-battery-card",
    name: words.name,
    description: words.description,
    preview: true,
    documentationURL: "https://github.com/iziumchenkoa/ha-deye-battery-ble",
  });
}
