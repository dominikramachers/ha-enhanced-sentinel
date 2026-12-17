/* Enhanced Sentinel: Konfig-Panel (Seitenleiste, nur Admins). Wird von der Integration geladen.
 * Türen und Fenster mit Zeitleiste, Sensoren und Rollen, Authenticator-Einträge mit QR-Code, feste PIN, Protokoll.
 * Zeiten und Tracker stellst du in den Integrationseinstellungen ein.
 */
(() => {
  if (customElements.get("enhanced-sentinel-panel")) return;

  /* ---------- QR-Code (Byte-Modus, Fehlerkorrektur L, Version 1 bis 12) ---------- */
  const QR = (() => {
    const ECC = [0, 7, 10, 15, 20, 26, 18, 20, 24, 30, 18, 20, 24];
    const BLK = [0, 1, 1, 1, 1, 1, 2, 2, 2, 2, 4, 4, 4];
    const ALN = [[], [], [6, 18], [6, 22], [6, 26], [6, 30], [6, 34], [6, 22, 38], [6, 24, 42], [6, 26, 46], [6, 28, 50], [6, 30, 54], [6, 32, 58]];
    const EXP = [], LOG = [];
    let gx = 1;
    for (let i = 0; i < 255; i++) { EXP[i] = gx; LOG[gx] = i; gx <<= 1; if (gx & 256) gx ^= 0x11d; }
    for (let i = 255; i < 512; i++) EXP[i] = EXP[i - 255];
    const mul = (a, b) => (a && b ? EXP[LOG[a] + LOG[b]] : 0);
    const genPoly = (deg) => {
      let g = [1];
      for (let i = 0; i < deg; i++) {
        const n = new Array(g.length + 1).fill(0);
        for (let j = 0; j < g.length; j++) { n[j] ^= g[j]; n[j + 1] ^= mul(g[j], EXP[i]); }
        g = n;
      }
      return g;
    };
    const remainder = (data, g) => {
      const d = g.length - 1, r = new Array(d).fill(0);
      for (const b of data) {
        const f = b ^ r.shift();
        r.push(0);
        for (let i = 0; i < d; i++) r[i] ^= mul(g[i + 1], f);
      }
      return r;
    };
    const rawModules = (v) => {
      let r = (16 * v + 128) * v + 64;
      if (v >= 2) { const a = Math.floor(v / 7) + 2; r -= (25 * a - 10) * a - 55; if (v >= 7) r -= 36; }
      return r;
    };
    const dataCw = (v) => Math.floor(rawModules(v) / 8) - ECC[v] * BLK[v];

    function build(text) {
      const bytes = Array.from(new TextEncoder().encode(text));
      let v = 1;
      for (; v <= 12; v++) { if (4 + (v < 10 ? 8 : 16) + 8 * bytes.length <= dataCw(v) * 8) break; }
      if (v > 12) return null;
      const bits = [];
      const put = (val, n) => { for (let i = n - 1; i >= 0; i--) bits.push((val >>> i) & 1); };
      put(4, 4); put(bytes.length, v < 10 ? 8 : 16); bytes.forEach((b) => put(b, 8));
      const cap = dataCw(v) * 8;
      put(0, Math.min(4, cap - bits.length));
      while (bits.length % 8) bits.push(0);
      const data = [];
      for (let i = 0; i < bits.length; i += 8) { let b = 0; for (let j = 0; j < 8; j++) b = (b << 1) | bits[i + j]; data.push(b); }
      for (let p = 0xec; data.length < dataCw(v); p ^= 0xec ^ 0x11) data.push(p);

      const nb = BLK[v], el = ECC[v], rc = Math.floor(rawModules(v) / 8), ns = nb - (rc % nb), sl = Math.floor(rc / nb);
      const g = genPoly(el), blocks = [];
      for (let i = 0, k = 0; i < nb; i++) {
        const dl = sl - el + (i < ns ? 0 : 1);
        const d = data.slice(k, k + dl); k += dl;
        const e = remainder(d, g);
        if (i < ns) d.push(0);
        blocks.push(d.concat(e));
      }
      const out = [];
      for (let i = 0; i < blocks[0].length; i++) blocks.forEach((b, j) => { if (i !== sl - el || j >= ns) out.push(b[i]); });

      const n = v * 4 + 17;
      const M = Array.from({ length: n }, () => new Array(n).fill(false));
      const F = Array.from({ length: n }, () => new Array(n).fill(false));
      const set = (x, y, d) => { M[y][x] = d; F[y][x] = true; };
      for (let i = 0; i < n; i++) { set(6, i, i % 2 === 0); set(i, 6, i % 2 === 0); }
      const finder = (cx, cy) => {
        for (let dy = -4; dy <= 4; dy++) for (let dx = -4; dx <= 4; dx++) {
          const xx = cx + dx, yy = cy + dy;
          if (xx >= 0 && xx < n && yy >= 0 && yy < n) { const dist = Math.max(Math.abs(dx), Math.abs(dy)); set(xx, yy, dist !== 2 && dist !== 4); }
        }
      };
      finder(3, 3); finder(n - 4, 3); finder(3, n - 4);
      const al = ALN[v], last = al.length - 1;
      for (let i = 0; i < al.length; i++) for (let j = 0; j < al.length; j++) {
        if ((i === 0 && j === 0) || (i === 0 && j === last) || (i === last && j === 0)) continue;
        for (let dy = -2; dy <= 2; dy++) for (let dx = -2; dx <= 2; dx++) set(al[i] + dx, al[j] + dy, Math.max(Math.abs(dx), Math.abs(dy)) !== 1);
      }
      const fmt = (mask) => {
        const d = (1 << 3) | mask;
        let r = d;
        for (let i = 0; i < 10; i++) r = (r << 1) ^ ((r >>> 9) * 0x537);
        const b = ((d << 10) | r) ^ 0x5412;
        const bit = (i) => ((b >>> i) & 1) !== 0;
        for (let i = 0; i <= 5; i++) set(8, i, bit(i));
        set(8, 7, bit(6)); set(8, 8, bit(7)); set(7, 8, bit(8));
        for (let i = 9; i < 15; i++) set(14 - i, 8, bit(i));
        for (let i = 0; i < 8; i++) set(n - 1 - i, 8, bit(i));
        for (let i = 8; i < 15; i++) set(8, n - 15 + i, bit(i));
        set(8, n - 8, true);
      };
      fmt(0);
      if (v >= 7) {
        let r = v;
        for (let i = 0; i < 12; i++) r = (r << 1) ^ ((r >>> 11) * 0x1f25);
        const b = (v << 12) | r;
        for (let i = 0; i < 18; i++) { const c = ((b >>> i) & 1) !== 0, a = n - 11 + (i % 3), bb = Math.floor(i / 3); set(a, bb, c); set(bb, a, c); }
      }
      let idx = 0;
      const total = out.length * 8;
      for (let right = n - 1; right >= 1; right -= 2) {
        if (right === 6) right = 5;
        for (let vert = 0; vert < n; vert++) for (let j = 0; j < 2; j++) {
          const x = right - j, up = ((right + 1) & 2) === 0, y = up ? n - 1 - vert : vert;
          if (!F[y][x] && idx < total) { M[y][x] = ((out[idx >>> 3] >>> (7 - (idx & 7))) & 1) !== 0; idx++; }
        }
      }
      const MF = [
        (x, y) => (x + y) % 2 === 0, (x, y) => y % 2 === 0, (x, y) => x % 3 === 0, (x, y) => (x + y) % 3 === 0,
        (x, y) => (Math.floor(x / 3) + Math.floor(y / 2)) % 2 === 0, (x, y) => ((x * y) % 2) + ((x * y) % 3) === 0,
        (x, y) => (((x * y) % 2) + ((x * y) % 3)) % 2 === 0, (x, y) => ((((x + y) % 2) + ((x * y) % 3)) % 2) === 0,
      ];
      const apply = (m) => { for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) if (!F[y][x] && MF[m](x, y)) M[y][x] = !M[y][x]; };
      const penalty = () => {
        let p = 0;
        for (let t = 0; t < 2; t++) for (let a = 0; a < n; a++) {
          let run = 1;
          for (let b = 1; b < n; b++) {
            const c = t ? M[b][a] : M[a][b], pr = t ? M[b - 1][a] : M[a][b - 1];
            if (c === pr) run++; else { if (run >= 5) p += run - 2; run = 1; }
          }
          if (run >= 5) p += run - 2;
        }
        for (let y = 0; y < n - 1; y++) for (let x = 0; x < n - 1; x++) { const c = M[y][x]; if (c === M[y][x + 1] && c === M[y + 1][x] && c === M[y + 1][x + 1]) p += 3; }
        let dark = 0;
        M.forEach((r) => r.forEach((c) => { if (c) dark++; }));
        return p + Math.floor(Math.abs(dark * 20 - n * n * 10) / (n * n)) * 10;
      };
      let best = 0, bestP = Infinity;
      for (let m = 0; m < 8; m++) { apply(m); fmt(m); const p = penalty(); if (p < bestP) { bestP = p; best = m; } apply(m); }
      apply(best); fmt(best);
      return { n, M };
    }

    return (text) => {
      const q = build(text);
      if (!q) return null;
      let d = "";
      for (let y = 0; y < q.n; y++) for (let x = 0; x < q.n; x++) if (q.M[y][x]) d += `M${x} ${y}h1v1h-1z`;
      return `<svg viewBox="-4 -4 ${q.n + 8} ${q.n + 8}" shape-rendering="crispEdges" xmlns="http://www.w3.org/2000/svg"><rect x="-4" y="-4" width="${q.n + 8}" height="${q.n + 8}" fill="#fff"/><path d="${d}" fill="#000"/></svg>`;
    };
  })();

  /* ---------- Panel ---------- */
  const E = (s) => String(s == null ? "" : s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const STATE = { disarmed: ["Unscharf", "m"], arming: ["Wird scharf geschaltet", "a"], armed_away: ["Scharf", "g"], pending: ["Vorwarnung", "a"], triggered: ["ALARM ausgelöst", "r"] };
  const ROLES = [["entry", "Eingang (mit Verzögerung)"], ["instant", "Sofort"], ["notify", "Nur Meldung"], ["ignore", "Ignorieren"]];
  const LOGCOL = { triggered: "r", code_locked: "r", pending: "a", code_failed: "a", arm_blocked: "a", arming: "a", armed: "g", disarmed: "g", code_added: "g", sensor_open: "a" };
  const RANGES = [[6, "Letzte 6 Stunden"], [24, "Letzte 24 Stunden"], [168, "Letzte 7 Tage"], [720, "Letzte 30 Tage"]];
  const KIND = { window: "Fenster", door: "Tür", garage_door: "Garagentor", opening: "Öffnung" };
  const KINDSEL = [["auto", "Art: automatisch"], ["window", "Fenster"], ["door", "Tür"], ["garage_door", "Garagentor"], ["opening", "Öffnung"]];
  const fmtTime = (t) => { try { return new Date(t).toLocaleString("de-DE", { day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit", second: "2-digit" }); } catch (e) { return t; } };
  const secText = (s) => (s % 60 === 0 && s >= 60 ? `${s / 60} min` : `${s} s`);

  const CSS = `
:host{display:block;min-height:100%;background:var(--primary-background-color,#0b0b0e);color:var(--primary-text-color,#f4f4f6);font-family:system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
*{box-sizing:border-box}
.top{display:flex;align-items:center;gap:8px;height:56px;padding:0 12px;background:var(--app-header-background-color,#131316);color:var(--app-header-text-color,#f4f4f6);border-bottom:1px solid rgba(255,255,255,.08)}
.ttl{font-size:20px;font-weight:600}
.pg{max-width:880px;margin:0 auto;padding:16px;display:grid;gap:16px}
.card{background:var(--card-background-color,#131316);border:1px solid rgba(255,255,255,.08);border-radius:22px;padding:18px 20px}
.h{font-size:18px;font-weight:700;margin:0 0 4px}
.sub{font-size:13px;color:var(--secondary-text-color,#8e8e98);margin-bottom:12px;line-height:1.4}
.mu{color:var(--secondary-text-color,#8e8e98)}
.hd{display:flex;align-items:center;gap:12px;flex-wrap:wrap}
.hd .grow{flex:1;min-width:160px}
.dot{width:12px;height:12px;border-radius:50%;background:#8e8e98;flex:none}
.dot.g{background:#4ade80}.dot.a{background:#f5b942}.dot.r{background:#fb7185}
.t{font-size:20px;font-weight:700}
.s{font-size:13px;color:var(--secondary-text-color,#8e8e98);margin-top:2px}
.warn{margin-top:12px;padding:10px 14px;border-radius:14px;background:rgba(245,185,66,.12);color:#f5b942;font-size:13px}
.msg{padding:10px 14px;border-radius:14px;background:rgba(255,255,255,.08);font-size:14px}
.err{color:#fb7185;font-size:14px}
.btn{border:1px solid rgba(255,255,255,.12);background:rgba(255,255,255,.06);color:inherit;border-radius:12px;padding:10px 16px;font-size:14px;font-weight:600;cursor:pointer;font-family:inherit}
.btn.p{background:#f5b942;color:#1a1304;border-color:transparent}
.btn.d{color:#fb7185}
.btn:disabled{opacity:.45;cursor:default}
input,select{background:rgba(255,255,255,.06);color:inherit;border:1px solid rgba(255,255,255,.12);border-radius:10px;padding:9px 12px;font-size:14px;font-family:inherit;min-width:0}
option{background:#1c1c21;color:#f4f4f6}
select{appearance:none;-webkit-appearance:none;padding-right:44px;background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%23c4c4cc' stroke-width='2.5' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='m6 9 6 6 6-6'/%3E%3C/svg%3E");background-repeat:no-repeat;background-position:right 16px center;background-size:14px}
.row{display:flex;align-items:center;gap:10px;flex-wrap:wrap;padding:12px 0;border-top:1px solid rgba(255,255,255,.07)}
.row:first-of-type{border-top:0}
.row .grow{flex:1;min-width:150px}
.n{font-size:15px;font-weight:600}
.id{font-size:12px;color:var(--secondary-text-color,#8e8e98);word-break:break-all}
.chip{font-size:12px;font-weight:600;padding:3px 10px;border-radius:999px;background:rgba(255,255,255,.08)}
.chip.on{background:rgba(245,185,66,.18);color:#f5b942}
.dl{width:90px}
.person{margin-top:14px;padding-top:12px;border-top:1px solid rgba(255,255,255,.07)}
.person:first-of-type{border-top:0;margin-top:0;padding-top:0}
.pn{font-size:15px;font-weight:700;margin-bottom:6px}
.add{display:flex;gap:8px;flex-wrap:wrap;margin-top:8px}
.add input{flex:1;min-width:160px}
.setup{margin-top:12px;padding:16px;border-radius:18px;background:rgba(255,255,255,.04);display:grid;gap:12px;justify-items:center;text-align:center}
.qr{width:220px;height:220px;border-radius:12px;overflow:hidden;background:#fff}
.qr svg{width:100%;height:100%;display:block}
.sec{font-family:ui-monospace,Menlo,Consolas,monospace;font-size:15px;letter-spacing:.06em;word-break:break-all}
.pin{font-size:34px;font-weight:700;letter-spacing:.2em;text-align:center;padding:10px 0}
.lg{display:flex;gap:10px;padding:8px 0;border-top:1px solid rgba(255,255,255,.07);font-size:14px;align-items:baseline}
.lg:first-of-type{border-top:0}
.lg .tm{flex:none;width:118px;font-size:12px;color:var(--secondary-text-color,#8e8e98)}
.lg .tx{flex:1}
.lg.r .tx{color:#fb7185;font-weight:600}.lg.a .tx{color:#f5b942}.lg.g .tx{color:#4ade80}
.tlh{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap;margin-bottom:6px}
.tlr{display:grid;grid-template-columns:minmax(110px,180px) 1fr;gap:14px;align-items:center;padding:10px 0;border-top:1px solid rgba(255,255,255,.07)}
.tlr.first{border-top:0}
.tlr .n{display:flex;align-items:center;gap:8px;flex-wrap:wrap}
.tla{font-size:12px;color:var(--secondary-text-color,#8e8e98);margin-top:2px}
.trk{position:relative;height:16px;border-radius:8px;background:rgba(255,255,255,.07);overflow:hidden}
.seg{position:absolute;top:0;bottom:0;background:#f5b942;border-radius:8px;min-width:4px}
.ax{display:grid;grid-template-columns:minmax(110px,180px) 1fr;gap:14px;margin-top:4px}
.axl{display:flex;justify-content:space-between;font-size:11px;color:var(--secondary-text-color,#8e8e98)}
@media (max-width:560px){.tlr,.ax{grid-template-columns:1fr;gap:6px}.ax>:first-child{display:none}}
`;

  class EnhancedSentinelPanel extends HTMLElement {
    constructor() {
      super();
      this._root = this.attachShadow({ mode: "open" });
      this._d = null; this._c = null; this._h = null; this._hours = 24; this._setup = null; this._msg = ""; this._pinShown = null; this._err = null;
      this._root.addEventListener("click", (e) => this._click(e));
      this._root.addEventListener("change", (e) => this._change(e));
      this._root.addEventListener("focusout", () => setTimeout(() => { if (this._dirty) this._render(); }, 150));
    }

    set hass(h) {
      const first = !this._hass;
      this._hass = h;
      if (first) { this._subscribe(); this._load(); }
      const mb = this._root.querySelector("ha-menu-button");
      if (mb) mb.hass = h;
    }
    set narrow(v) { this._narrow = v; const mb = this._root.querySelector("ha-menu-button"); if (mb) mb.narrow = v; }
    set panel(v) { this._panel = v; }
    set route(v) { this._route = v; }

    connectedCallback() {
      if (this._hass && !this._unsub && !this._subbing) { this._subscribe(); this._load(); }
    }
    disconnectedCallback() {
      if (this._unsub) { try { this._unsub(); } catch (e) { /* ignore */ } this._unsub = null; }
      this._subbing = false;
    }

    _subscribe() {
      this._subbing = true;
      this._hass.connection.subscribeEvents(() => this._load(), "enhanced_sentinel_event")
        .then((u) => { if (this._subbing) this._unsub = u; else u(); })
        .catch(() => { this._subbing = false; });
    }

    async _load() {
      try {
        const [d, c, h] = await Promise.all([
          this._hass.callWS({ type: "enhanced_sentinel/overview" }),
          this._hass.callWS({ type: "enhanced_sentinel/codes" }),
          this._hass.callWS({ type: "enhanced_sentinel/history", hours: this._hours }),
        ]);
        this._d = d; this._c = c; this._h = h; this._err = null;
      } catch (e) {
        this._err = (e && e.message) || "Enhanced Sentinel ist nicht eingerichtet";
      }
      this._render();
    }

    async _ws(msg) {
      try { return await this._hass.callWS(msg); } catch (e) { this._msg = (e && e.message) || String(e); this._render(true); return null; }
    }

    _render(force) {
      const ae = this._root.activeElement;
      if (!force && ae && /INPUT|SELECT/.test(ae.tagName)) { this._dirty = true; return; }
      this._dirty = false;
      const d = this._d, c = this._c;
      let h = `<style>${CSS}</style><div class="top"><ha-menu-button></ha-menu-button><div class="ttl">Enhanced Sentinel</div></div><div class="pg">`;
      if (this._err) h += `<div class="card"><div class="err">${E(this._err)}</div></div>`;
      if (this._msg) h += `<div class="msg">${E(this._msg)}</div>`;
      if (d && c) h += this._status(d, c) + this._timeline() + this._sensors(d) + this._codes(c) + this._log(d);
      h += "</div>";
      this._root.innerHTML = h;
      const mb = this._root.querySelector("ha-menu-button");
      if (mb) { mb.hass = this._hass; mb.narrow = this._narrow; }
    }

    _status(d, c) {
      const [label, col] = STATE[d.state] || [d.state, "m"];
      const list = (a) => (a && a.length ? a.map(E).join(", ") : "niemand");
      return `<div class="card"><div class="hd"><span class="dot ${col}"></span><div class="grow"><div class="t">${E(label)}</div><div class="s">Zuhause: ${list(d.presence.home)} · Unterwegs: ${list(d.presence.away)}${d.presence.unknown.length ? " · Unklar: " + list(d.presence.unknown) : ""}</div></div><button class="btn" data-a="settings">Einstellungen</button></div>`
        + `<div class="s" style="margin-top:10px">Eingangsverzögerung ${secText(d.settings.entry_delay)} · Ausgangsverzögerung ${secText(d.settings.exit_delay)} · Karenzzeit ${secText(d.settings.arm_grace)} · Automatisch scharf: ${d.settings.auto_arm ? "an" : "aus"}</div>`
        + (c.has_any ? "" : `<div class="warn">Noch kein Code eingerichtet. Die Anlage lässt sich erst scharf schalten, wenn ein Authenticator-Eintrag oder die feste PIN existiert.</div>`)
        + `</div>`;
    }

    _timeline() {
      const h = this._h;
      if (!h) return "";
      const hrs = h.hours || this._hours;
      const span = hrs * 3600e3, now = Date.now(), t0 = now - span;
      const short = (t) => new Date(t).toLocaleString("de-DE", hrs <= 24 ? { hour: "2-digit", minute: "2-digit" } : { day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit" });
      const rows = (h.openings || []).map((o, i) => {
        const evs = (h.history || []).filter((x) => x.e === o.entity_id).map((x) => ({ t: Date.parse(x.t), s: x.s })).sort((a, b) => a.t - b.t);
        const segs = [];
        let from = evs.length ? (evs[0].s === "closed" ? t0 : null) : (o.open ? t0 : null);
        for (const ev of evs) {
          if (ev.s === "open") { if (from == null) from = ev.t; }
          else if (from != null) { segs.push([from, ev.t]); from = null; }
        }
        if (from != null) segs.push([from, now]);
        const bars = segs.map(([a, b]) => {
          const l = Math.max(0, ((a - t0) / span) * 100), w = Math.min(100 - l, Math.max(0.6, ((b - a) / span) * 100));
          return `<span class="seg" style="left:${l}%;width:${w}%" title="${E(short(Math.max(a, t0)))} bis ${b >= now - 1000 ? "jetzt" : E(short(b))}"></span>`;
        }).join("");
        const sub = [KIND[o.kind] || "Öffnung", o.area].filter(Boolean).join(" · ");
        return `<div class="tlr${i === 0 ? " first" : ""}"><div><div class="n">${E(o.name)}</div><div class="tla">${E(sub)}</div></div><div class="trk">${bars}</div></div>`;
      }).join("");
      const opts = RANGES.map((r) => `<option value="${r[0]}"${r[0] === hrs ? " selected" : ""}>${r[1]}</option>`).join("");
      const axis = rows ? `<div class="ax"><div></div><div class="axl"><span>${E(short(t0))}</span><span>${E(short(t0 + span / 2))}</span><span>jetzt</span></div></div>` : "";
      const n = (h.openings || []).filter((o) => o.open).length;
      return `<div class="card"><div class="tlh"><div><div class="h">Türen &amp; Fenster</div><div class="sub" style="margin-bottom:0">${n ? `${n} gerade offen.` : "Alles geschlossen."} Die Balken zeigen, wann ein Sensor offen war.</div></div><select id="hrs">${opts}</select></div>${rows || '<div class="mu">Noch keine Sensoren erkannt.</div>'}${axis}</div>`;
    }

    _sensors(d) {
      const info = {};
      ((this._h && this._h.openings) || []).forEach((o) => { info[o.entity_id] = o; });
      const rows = d.sensors.map((s) => {
        const o = info[s.entity_id];
        const kindName = KIND[s.kind] || (o && KIND[o.kind]) || "";
        const sub = (o || s.kind) ? [kindName || "Öffnung", o && o.area].filter(Boolean).join(" · ") : "";
        const ks = s.kind_set || "auto";
        return `<div class="row srow" data-e="${E(s.entity_id)}"><div class="grow"><div class="n">${E(s.name)}</div>${sub ? `<div class="tla">${E(sub)}</div>` : ""}<div class="id">${E(s.entity_id)}</div></div>`
        + `<span class="chip ${s.state === "on" ? "on" : ""}">${s.state === "on" ? "offen" : s.state === "off" ? "zu" : "nicht erreichbar"}</span>`
        + `<select data-f="kind" title="Art des Sensors (automatisch = Geräteklasse aus Home Assistant)">${KINDSEL.map((k) => `<option value="${k[0]}"${k[0] === ks ? " selected" : ""}>${k[1]}</option>`).join("")}</select>`
        + `<select data-f="role">${ROLES.map((r) => `<option value="${r[0]}"${r[0] === s.role ? " selected" : ""}>${r[1]}</option>`).join("")}</select>`
        + `<input class="dl" data-f="delay" type="number" min="0" max="3600" placeholder="${d.settings.entry_delay} s" value="${s.delay == null ? "" : s.delay}" title="Eingangsverzögerung in Sekunden (leer = Standard)"${s.role === "entry" ? "" : " disabled"}></div>`;
      }).join("");
      const opts = d.candidates.map((b) => `<option value="${E(b.entity_id)}">${E(b.name)} (${E(b.entity_id)})</option>`).join("");
      return `<div class="card"><div class="h">Sensoren</div><div class="sub">Türen, Fenster und Öffnungen werden automatisch erkannt. Die Art (Fenster, Tür …) stellst du hier ein, falls der Sensor sie nicht selbst meldet. Die Verzögerung gilt nur für „Eingang“; leer lässt den Standard.</div>${rows || '<div class="mu">Noch keine Sensoren erkannt.</div>'}`
        + `<div class="add"><select id="addsel" style="flex:1;min-width:200px"><option value="">Weiteren Sensor hinzufügen …</option>${opts}</select><button class="btn" data-a="add-sensor">Hinzufügen</button></div></div>`;
    }

    _codes(c) {
      const s = this._setup;
      const persons = c.persons.map((p) => {
        const entries = c.entries.filter((e) => e.person === p.entity_id).map((e) => `<div class="row"><div class="grow"><div class="n">${E(e.label)}</div></div><span class="chip ${e.confirmed ? "" : "on"}">${e.confirmed ? "aktiv" : "nicht bestätigt"}</span><button class="btn d" data-a="totp-del" data-id="${E(e.id)}">Entfernen</button></div>`).join("");
        let setup = "";
        if (s && s.person === p.entity_id) {
          const svg = QR(s.uri);
          const sec = String(s.secret).replace(/(.{4})/g, "$1 ").trim();
          setup = `<div class="setup"><div class="n">${E(s.label)} einrichten</div>${svg ? `<div class="qr">${svg}</div>` : ""}<div class="s">${svg ? "QR-Code in der Authenticator-App scannen." : "Schlüssel manuell in der App eingeben."} Alternativ den Schlüssel eintippen:</div><div class="sec">${E(sec)}</div><a class="s" style="color:#f5b942" href="${E(s.uri)}">Auf diesem Handy in der App öffnen</a>`
            + `<div class="add" style="justify-content:center"><input id="cfcode" inputmode="numeric" maxlength="6" placeholder="6-stelliger Code aus der App" style="flex:none;width:230px"><button class="btn p" data-a="totp-confirm">Bestätigen</button><button class="btn" data-a="totp-cancel">Abbrechen</button></div></div>`;
        }
        return `<div class="person"><div class="pn">${E(p.name)}</div>${entries || '<div class="mu" style="font-size:13px">Noch kein Authenticator-Eintrag.</div>'}`
          + `<div class="add"><input data-l="${E(p.entity_id)}" placeholder="Name der App, z. B. Google Authenticator"><button class="btn" data-a="totp-add" data-p="${E(p.entity_id)}">Eintrag hinzufügen</button></div>${setup}</div>`;
      }).join("");
      const pin = `<div class="person"><div class="pn">Feste PIN <span class="chip ${c.pin_enabled ? "" : ""}" style="margin-left:6px">${c.pin_enabled ? "aktiv" : "aus"}</span></div><div class="s">Als Notlösung, z. B. wenn das Handy leer ist. Schwächer als ein Authenticator, weil man sie beobachten kann. Gespeichert wird nur ein Hash.</div>`
        + (this._pinShown ? `<div class="pin">${E(this._pinShown)}</div><div class="s" style="text-align:center">Diese PIN wird nur jetzt angezeigt. Bitte notieren.</div><div class="add" style="justify-content:center"><button class="btn" data-a="pin-hide">Ausblenden</button></div>` : "")
        + `<div class="add"><button class="btn p" data-a="pin-gen">${c.pin_enabled ? "Neue PIN erzeugen" : "PIN erzeugen"}</button><input id="pinval" inputmode="numeric" maxlength="8" placeholder="Eigene PIN (4 bis 8 Ziffern)" style="flex:none;width:210px"><button class="btn" data-a="pin-set">Setzen</button>${c.pin_enabled ? '<button class="btn d" data-a="pin-off">Deaktivieren</button>' : ""}</div></div>`;
      return `<div class="card"><div class="h">Codes</div><div class="sub">Pro Person (mit Handy) beliebig viele Authenticator-Einträge, jeder mit eigenem QR-Code. Neue Einträge gelten erst nach Bestätigung mit einem Code aus der App.</div>${persons || '<div class="mu">Keine Person mit Handy gefunden.</div>'}${pin}</div>`;
    }

    _log(d) {
      const rows = d.log.map((l) => `<div class="lg ${LOGCOL[l.type] || ""}"><span class="tm">${E(fmtTime(l.time))}</span><span class="tx">${E(l.text)}</span></div>`).join("");
      return `<div class="card"><div class="h">Protokoll</div><div class="sub">Die letzten ${d.log.length} Ereignisse, neueste zuerst.</div>${rows || '<div class="mu">Noch keine Ereignisse.</div>'}</div>`;
    }

    async _change(e) {
      if (e.target.id === "hrs") {
        this._hours = parseInt(e.target.value, 10) || 24;
        await this._load();
        this._render(true);
        return;
      }
      const row = e.target.closest(".srow");
      if (!row) return;
      const role = row.querySelector('[data-f="role"]').value;
      const dv = row.querySelector('[data-f="delay"]').value.trim();
      const kv = row.querySelector('[data-f="kind"]').value;
      const delay = role === "entry" && dv !== "" ? Math.max(0, Math.min(3600, parseInt(dv, 10) || 0)) : null;
      this._msg = "";
      await this._ws({ type: "enhanced_sentinel/set_sensor", entity_id: row.dataset.e, role, delay, kind: kv === "auto" ? null : kv });
      this._load();
    }

    async _click(e) {
      const b = e.target.closest("[data-a]");
      if (!b) return;
      const a = b.dataset.a, r = this._root;
      this._msg = "";
      if (a === "settings") {
        history.pushState(null, "", "/config/integrations/integration/enhanced_sentinel");
        window.dispatchEvent(new CustomEvent("location-changed", { detail: { replace: false } }));
      } else if (a === "add-sensor") {
        const v = r.getElementById ? r.getElementById("addsel").value : r.querySelector("#addsel").value;
        if (!v) return;
        await this._ws({ type: "enhanced_sentinel/set_sensor", entity_id: v, role: "entry", delay: null });
        this._load();
      } else if (a === "totp-add") {
        const inp = r.querySelector(`[data-l="${b.dataset.p}"]`);
        const res = await this._ws({ type: "enhanced_sentinel/totp_create", person: b.dataset.p, label: (inp && inp.value.trim()) || "Authenticator" });
        if (res) { this._setup = { ...res, person: b.dataset.p }; await this._load(); this._render(true); }
      } else if (a === "totp-confirm") {
        const code = (r.querySelector("#cfcode").value || "").trim();
        const res = await this._ws({ type: "enhanced_sentinel/totp_confirm", entry_id: this._setup.id, code });
        if (res && res.ok) { this._setup = null; this._msg = "Authenticator eingerichtet."; await this._load(); this._render(true); }
        else if (res) { this._msg = "Der Code stimmt nicht. Bitte den aktuellen Code aus der App eingeben (Uhrzeit des Handys prüfen)."; this._render(true); }
      } else if (a === "totp-cancel") {
        const id = this._setup && this._setup.id;
        this._setup = null;
        if (id) await this._ws({ type: "enhanced_sentinel/totp_delete", entry_id: id });
        await this._load(); this._render(true);
      } else if (a === "totp-del") {
        if (!confirm("Diesen Authenticator-Eintrag wirklich entfernen?")) return;
        await this._ws({ type: "enhanced_sentinel/totp_delete", entry_id: b.dataset.id });
        if (this._setup && this._setup.id === b.dataset.id) this._setup = null;
        await this._load(); this._render(true);
      } else if (a === "pin-gen") {
        const res = await this._ws({ type: "enhanced_sentinel/pin_set" });
        if (res) { this._pinShown = res.pin; await this._load(); this._render(true); }
      } else if (a === "pin-set") {
        const v = (r.querySelector("#pinval").value || "").trim();
        const res = await this._ws({ type: "enhanced_sentinel/pin_set", pin: v });
        if (res) { this._pinShown = null; this._msg = "Feste PIN gesetzt."; await this._load(); this._render(true); }
      } else if (a === "pin-off") {
        await this._ws({ type: "enhanced_sentinel/pin_disable" });
        this._pinShown = null;
        await this._load(); this._render(true);
      } else if (a === "pin-hide") {
        this._pinShown = null; this._render(true);
      }
    }
  }

  customElements.define("enhanced-sentinel-panel", EnhancedSentinelPanel);
})();
