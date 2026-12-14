/* Enhanced Sentinel: Code-Popup und Karte. Wird von der Integration automatisch geladen.
 * Aufruf aus beliebigem Dashboard/Kiosk:  window.enhancedSentinel.openKeypad()
 * Farben per CSS-Variablen anpassbar (Standard = Kiosk-Design):
 * --es-bg --es-card --es-key --es-key-h --es-line --es-text --es-muted --es-accent --es-red --es-green
 * Popup-Größe wie Kiosk-Größe S: 480 x 540 px.
 */
(() => {
  if (window.enhancedSentinel) return;
  const DEFAULT_ENTITY = "alarm_control_panel.enhanced_sentinel";
  const MIN = 4, MAX = 8, HOLD_MS = 600;
  const getHass = () => document.querySelector("home-assistant")?.hass;

  const findEntity = (hass, id) => {
    if (!hass) return null;
    if (id && hass.states[id]) return hass.states[id];
    if (hass.states[DEFAULT_ENTITY]) return hass.states[DEFAULT_ENTITY];
    return Object.values(hass.states).find((s) =>
      s.entity_id.startsWith("alarm_control_panel.") && "code_set" in s.attributes && "presence" in s.attributes) || null;
  };
  const visibleFor = (hass, st) => !(st && st.attributes.admin_only && hass && hass.user && !hass.user.is_admin);

  // Dritter Wert = Farbklasse des Statuspunkts (p = Warnung, al = Alarm)
  const LABEL = {
    disarmed: ["Alarmanlage unscharf", "Bereit zum Scharfschalten", ""],
    arming: ["Wird scharf geschaltet", "Ausgangsverzögerung läuft", "p"],
    armed_away: ["Alarmanlage entschärfen", "Scharf", ""],
    pending: ["Tür offen – Vorwarnung", "Eingangsverzögerung läuft", "p"],
    triggered: ["ALARM ausgelöst", "Nur per Code entschärfbar", "al"],
  };
  const friendly = (hass, id) => (id && hass.states[id]?.attributes.friendly_name) || id || "";
  const describe = (hass, st) => {
    const a = st.attributes, [title, sub, cls] = LABEL[st.state] || [st.state, "", ""];
    let s = sub;
    if ((st.state === "pending" || st.state === "triggered") && a.trigger_sensor)
      s = `${friendly(hass, a.trigger_sensor)} · ${sub}`;
    return { title, sub: s, cls };
  };
  const secondsLeft = (st) => {
    const d = st.attributes.deadline;
    if (!d || (st.state !== "pending" && st.state !== "arming")) return null;
    return Math.max(0, Math.ceil((new Date(d).getTime() - Date.now()) / 1000));
  };

  const CSS = `
:host{all:initial}
*{box-sizing:border-box;-webkit-tap-highlight-color:transparent}
.wrap{--bg:var(--es-bg,rgba(0,0,0,.66));--card:var(--es-card,#131316);--key:var(--es-key,#1b1b20);--keyh:var(--es-key-h,#26262c);--line:var(--es-line,rgba(255,255,255,.07));--tx:var(--es-text,#ececf0);--mu:var(--es-muted,#7c7c88);--amb:var(--es-accent,#f5b942);--red:var(--es-red,#fb7185);--grn:var(--es-green,#4ade80);
 position:fixed;inset:0;z-index:2147483000;background:var(--bg);backdrop-filter:blur(6px);-webkit-backdrop-filter:blur(6px);display:flex;align-items:center;justify-content:center;padding:14px;font-family:Inter,Roboto,system-ui,-apple-system,"Segoe UI",sans-serif;font-size:14px;color:var(--tx)}
.sheet{width:min(480px,94vw);height:min(540px,92vh);max-width:100%;max-height:100%;display:flex;flex-direction:column;overflow:hidden;background:var(--card);border:1px solid var(--line);border-radius:26px;box-shadow:0 30px 80px rgba(0,0,0,.7)}
.sheet.al{border-color:var(--red)}
.hd{display:flex;align-items:center;gap:12px;margin-bottom:14px}
.sheet .hd{padding:18px 20px 8px;margin:0;flex:none}
.dot{width:10px;height:10px;min-width:10px;border-radius:50%;background:var(--grn);flex:none}
.dot.p{background:var(--amb)}.dot.d{background:var(--mu)}
.dot.al{background:var(--red);animation:pulse 1.4s ease-out infinite}
@keyframes pulse{0%{box-shadow:0 0 0 0 rgba(251,113,133,.55)}100%{box-shadow:0 0 0 10px rgba(251,113,133,0)}}
.hd>.tt{flex:1;min-width:0}
.hd h2{margin:0;font-size:18px;font-weight:700}
.hd p{margin:2px 0 0;font-size:13px;font-weight:500;color:var(--mu)}
.sheet .hd h2{font-weight:600}
.sheet .hd p{font-size:12px;font-weight:400}
.sheet.al .hd h2{color:var(--red)}
.x{width:44px;height:44px;border-radius:50%;border:0;background:var(--key);color:var(--tx);font-size:20px;cursor:pointer;flex:none}
.sheet .x{width:36px;height:36px;background:rgba(255,255,255,.07);color:#cfcfd8;font-size:15px}
.bd{padding:10px 20px 20px;overflow:auto;min-height:0;flex:1;display:flex;flex-direction:column;justify-content:center}
.cd{display:none;text-align:center;font-size:12px;font-weight:700;letter-spacing:.1em;text-transform:uppercase;color:var(--mu);margin-bottom:8px}
.cd b{display:block;font-size:46px;letter-spacing:0;color:var(--tx);line-height:1.1;margin-top:2px}
.show-cd .cd{display:block}
.disp{height:52px;flex:none;border-radius:14px;background:var(--key);border:1px solid var(--line);display:flex;align-items:center;justify-content:center;gap:14px;margin-bottom:8px;transition:border-color .2s}
.disp i{width:13px;height:13px;border-radius:50%;background:var(--tx);animation:pop .12s}
.disp .ph{color:var(--mu);font-size:14px}
.disp.err{border-color:var(--red);animation:sh .35s}
@keyframes pop{from{transform:scale(.4)}to{transform:scale(1)}}
@keyframes sh{20%,60%{transform:translateX(-8px)}40%,80%{transform:translateX(8px)}}
.msg{min-height:18px;text-align:center;font-size:13px;color:var(--red);margin:0 0 6px}
.pad{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;flex:none}
.pad button{height:58px;border-radius:16px;border:0;background:var(--key);color:var(--tx);font:600 26px Inter,Roboto,system-ui;cursor:pointer;transition:background .1s,transform .08s;user-select:none;touch-action:manipulation}
.pad button:active{background:var(--keyh);transform:scale(.96)}
.pad .fn{color:var(--mu);display:flex;align-items:center;justify-content:center}
.pad .fn svg{width:28px;height:28px;pointer-events:none}
.pad .fn.hold{background:var(--keyh);color:var(--red)}
.pad .go,.big{background:var(--amb);color:#1a1204;font-size:15px;font-weight:600}
.pad .go:disabled{opacity:.35}
.big{width:100%;height:56px;border:0;border-radius:14px;cursor:pointer;font:600 15px Inter,Roboto,system-ui;color:#1a1204}
.ok{display:none;text-align:center;padding:20px 0}
.ok svg{width:64px;height:64px}.ok p{margin:10px 0 0;font-size:18px;font-weight:600}
.done .pad,.done .disp,.done .msg,.done .cd,.done .big{display:none}.done .ok{display:block}
@media(max-height:600px){.pad button{height:46px;font-size:22px}.disp{height:44px}.cd b{font-size:36px}}`;

  const DEL_SVG = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M21 5H9l-6 7 6 7h12a1 1 0 0 0 1-1V6a1 1 0 0 0-1-1z"/><path d="M16 9.5l-5 5M11 9.5l5 5"/></svg>';
  const OK_SVG = '<svg viewBox="0 0 64 64" fill="none" stroke="#4ade80" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"><circle cx="32" cy="32" r="28"/><path d="M20 33l8 8 17-18"/></svg>';

  let popup = null, dismissed = {}, entityId = null;

  function openKeypad(opts = {}) {
    if (popup) return;
    entityId = opts.entity || entityId;
    const host = document.createElement("div");
    const root = host.attachShadow({ mode: "open" });
    root.innerHTML = `<style>${CSS}</style><div class="wrap"><div class="sheet">
      <div class="hd"><div class="tt"><h2></h2><p></p></div><button class="x" aria-label="Schließen">✕</button></div>
      <div class="bd">
        <div class="cd">Alarm in<b>0</b></div>
        <div class="arm"><button class="big">Scharf schalten</button></div>
        <div class="disp"></div><div class="msg"></div><div class="pad"></div>
        <div class="ok">${OK_SVG}<p>Entschärft</p></div>
      </div></div></div>`;
    const $ = (s) => root.querySelector(s);
    const sheet = $(".sheet"), disp = $(".disp"), msg = $(".msg"), pad = $(".pad"), armBox = $(".arm");
    let code = "", busy = false, held = false, hp = null, closing = false;

    ["1","2","3","4","5","6","7","8","9","del","0","go"].forEach((k) => {
      const b = document.createElement("button");
      b.dataset.k = k;
      if (k === "del") { b.className = "fn"; b.innerHTML = DEL_SVG; b.setAttribute("aria-label", "Löschen (lange drücken: alles löschen)"); }
      else if (k === "go") { b.className = "go"; b.textContent = "Senden"; b.disabled = true; }
      else b.textContent = k;
      pad.appendChild(b);
    });
    const del = pad.querySelector('[data-k="del"]'), go = pad.querySelector('[data-k="go"]');

    const renderCode = () => {
      disp.innerHTML = code ? code.split("").map(() => "<i></i>").join("") : '<span class="ph">Code eingeben</span>';
      go.disabled = code.length < MIN || busy;
    };
    const close = (byUser) => {
      if (closing) return; closing = true;
      if (byUser) { const st = findEntity(getHass(), entityId); if (st) dismissed[st.state] = true; }
      clearInterval(tick); document.removeEventListener("keydown", onKey, true);
      host.remove(); popup = null;
    };

    const send = async () => {
      if (busy || code.length < MIN) return;
      busy = true; go.disabled = true; msg.textContent = "";
      try {
        const res = await getHass().callWS({ type: "enhanced_sentinel/disarm", code });
        if (res.ok) { sheet.classList.add("done"); setTimeout(() => close(false), 1300); busy = false; return; }
        msg.textContent = res.locked ? `Gesperrt · noch ${res.locked} s`
          : `Code falsch${res.remaining != null ? ` · noch ${res.remaining} Versuche` : ""}`;
      } catch (e) { msg.textContent = "Fehler: " + (e.message || "keine Verbindung"); }
      disp.classList.add("err"); code = "";
      setTimeout(() => { disp.classList.remove("err"); busy = false; renderCode(); }, 400);
    };

    const hs = () => { held = false; del.classList.add("hold");
      hp = setTimeout(() => { held = true; code = ""; renderCode(); del.classList.remove("hold"); navigator.vibrate?.(30); }, HOLD_MS); };
    const he = () => { clearTimeout(hp); del.classList.remove("hold"); };
    del.addEventListener("pointerdown", hs);
    ["pointerup", "pointerleave", "pointercancel"].forEach((n) => del.addEventListener(n, he));
    del.addEventListener("contextmenu", (e) => e.preventDefault());

    pad.onclick = (e) => {
      const b = e.target.closest("button"), k = b?.dataset.k;
      if (!k || busy) return;
      if (k === "del") { if (held) { held = false; return; } code = code.slice(0, -1); }
      else if (k === "go") return send();
      else if (code.length < MAX) code += k;
      msg.textContent = ""; renderCode();
    };
    const onKey = (e) => {
      if (busy || sheet.classList.contains("done")) return;
      if (/^\d$/.test(e.key) && code.length < MAX) { code += e.key; renderCode(); e.preventDefault(); }
      else if (e.key === "Backspace") { code = code.slice(0, -1); renderCode(); e.preventDefault(); }
      else if (e.key === "Enter") { send(); e.preventDefault(); }
      else if (e.key === "Escape") close(true);
    };
    document.addEventListener("keydown", onKey, true);
    $(".x").onclick = () => close(true);
    $(".wrap").addEventListener("pointerdown", (e) => { if (e.target.classList.contains("wrap")) close(true); });

    armBox.querySelector("button").onclick = async () => {
      msg.textContent = "";
      try {
        const r = await getHass().callWS({ type: "enhanced_sentinel/arm" });
        if (!r.ok) msg.textContent = "Scharfschalten nicht möglich: " + (r.error || "unbekannt");
      } catch (e) { msg.textContent = "Fehler: " + (e.message || "keine Verbindung"); }
    };

    const update = () => {
      const hass = getHass(), st = findEntity(hass, entityId);
      if (!st) return;
      const d = describe(hass, st);
      $("h2").textContent = d.title; $(".hd p").textContent = d.sub;
      sheet.classList.toggle("al", st.state === "triggered");
      const left = secondsLeft(st);
      sheet.classList.toggle("show-cd", left !== null);
      if (left !== null) $(".cd b").textContent = left;
      const dis = st.state === "disarmed";
      armBox.style.display = dis ? "block" : "none";
      [disp, msg, pad].forEach((n) => (n.style.display = dis ? "none" : ""));
    };
    const tick = setInterval(update, 500);
    document.body.appendChild(host);
    popup = { close };
    renderCode(); update();
  }

  // Automatisch öffnen bei Vorwarnung/Alarm (einmal je Zustand, nach Schließen nicht erneut)
  setInterval(() => {
    const hass = getHass(), st = findEntity(hass, entityId);
    if (!st) return;
    if (st.state !== "pending" && st.state !== "triggered") { dismissed = {}; return; }
    if (!popup && !dismissed[st.state] && visibleFor(hass, st)) openKeypad();
  }, 1000);

  // Lovelace-Karte
  class EnhancedSentinelCard extends HTMLElement {
    setConfig(config) { this._config = config || {}; this._build(); }
    set hass(hass) { this._hass = hass; this._render(); }
    getCardSize() { return 2; }
    static getStubConfig() { return { entity: DEFAULT_ENTITY }; }
    _build() {
      if (!this.shadowRoot) this.attachShadow({ mode: "open" });
      this.shadowRoot.innerHTML = `<style>${CSS.replace(/\.wrap\{/, ".wrapx{")}
        :host{display:block}
        .c{--card:var(--es-card,#131316);--key:var(--es-key,#1c1c21);--line:var(--es-line,rgba(255,255,255,.08));--tx:var(--es-text,#f4f4f6);--mu:var(--es-muted,#8e8e98);--amb:var(--es-accent,#f5b942);--red:var(--es-red,#fb7185);--grn:var(--es-green,#4ade80);
          background:var(--card);border:1px solid var(--line);border-radius:22px;padding:16px 18px;color:var(--tx);font-family:system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;cursor:pointer}
        .c .hd{margin-bottom:0}.c .big{height:48px;margin-top:14px;font-size:15px}
        .c.al{border-color:var(--red)}.c.al h2{color:var(--red)}</style><div class="c"><div class="hd"><span class="dot"></span><div class="tt"><h2></h2><p></p></div></div><button class="big"></button></div>`;
      const c = this.shadowRoot.querySelector(".c");
      c.onclick = (e) => { if (!e.target.closest("button")) openKeypad({ entity: this._config.entity }); };
      this.shadowRoot.querySelector(".big").onclick = async () => {
        const st = findEntity(this._hass, this._config.entity);
        if (st?.state === "disarmed") { try { await this._hass.callWS({ type: "enhanced_sentinel/arm" }); } catch (e) { /* Meldung im Popup */ } }
        else openKeypad({ entity: this._config.entity });
      };
    }
    _render() {
      const hass = this._hass, root = this.shadowRoot;
      if (!hass || !root) return;
      const st = findEntity(hass, this._config.entity), c = root.querySelector(".c");
      if (!st || !visibleFor(hass, st)) { c.style.display = "none"; return; }
      c.style.display = "";
      const d = describe(hass, st), left = secondsLeft(st);
      root.querySelector("h2").textContent = this._config.name || d.title;
      root.querySelector(".hd p").textContent = left !== null ? `${d.sub} · ${left} s` : d.sub;
      root.querySelector(".dot").className = "dot " + (st.state === "disarmed" ? "d" : d.cls);
      c.classList.toggle("al", st.state === "triggered");
      root.querySelector(".big").textContent = st.state === "disarmed" ? "Scharf schalten" : "Entschärfen";
    }
  }
  if (!customElements.get("enhanced-sentinel-card")) customElements.define("enhanced-sentinel-card", EnhancedSentinelCard);
  window.customCards = window.customCards || [];
  window.customCards.push({ type: "enhanced-sentinel-card", name: "Enhanced Sentinel", description: "Alarmanlage mit Code-Popup" });

  window.enhancedSentinel = { openKeypad, close: () => popup?.close(false) };
})();
