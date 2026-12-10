/* Reusable cafe sets for Amir's First Year (v3). Frame is 1080x1920; sets run x -400..1480 so cameras can pan.
   Depth order: back wall -> props -> characters (mid) -> counter -> foreground (soft). */
(function () {
  const { el, g } = Rig, T = TOKENS;
  const P = (d, fill, p, x) => el("path", Object.assign({ d, fill }, x || {}), p);

  function lamp(p, x, y, glow) {
    el("line", { x1: x, y1: -260, x2: x, y2: y, stroke: "#2A2A2A", "stroke-width": 3 }, p);
    P(`M${x - 44},${y + 48} C${x - 40},${y + 6} ${x - 18},${y - 6} ${x},${y - 6} C${x + 18},${y - 6} ${x + 40},${y + 6} ${x + 44},${y + 48} Z`, T.ink, p);
    el("ellipse", { cx: x, cy: y + 48, rx: 20, ry: 7, fill: "#FFE3A6" }, p);
    if (glow !== false) el("ellipse", { cx: x, cy: y + 280, rx: 280, ry: 280, fill: "url(#lamp)", opacity: 0.5 }, p);
  }
  function shelfRow(p, x0, x1, y) {
    el("rect", { x: x0, y, width: x1 - x0, height: 14, rx: 3, fill: T.woodDk }, p);
    el("rect", { x: x0, y: y + 14, width: x1 - x0, height: 8, fill: "#000", opacity: 0.06 }, p);
    for (let x = x0 + 26, i = 0; x < x1 - 60; x += 70, i++) {
      const h = 56 + (i * 37 % 44), c = ["#C9B79C", "#8A6E55", "#DCD3C3", "#A98F74", "#B9A38A"][i % 5];
      if (i % 4 === 3) { el("rect", { x, y: y - 34, width: 54, height: 34, rx: 4, fill: "#E3DACB" }, p); el("rect", { x: x + 4, y: y - 46, width: 46, height: 14, rx: 3, fill: "#D4C8B5" }, p); continue; }
      el("rect", { x, y: y - h, width: 48, height: h, rx: i % 3 ? 9 : 22, fill: c }, p);
      el("rect", { x: x + 8, y: y - h + 16, width: 32, height: 18, rx: 3, fill: "#F5EFE4", opacity: 0.8 }, p);
      if (i % 3 === 0) el("rect", { x: x + 8, y: y - h - 12, width: 32, height: 14, rx: 4, fill: T.woodDk }, p);
    }
  }
  function plant(p, x, y, s) {
    s = s || 1;
    el("path", { d: `M${x - 34 * s},${y} L${x + 34 * s},${y} L${x + 26 * s},${y + 60 * s} L${x - 26 * s},${y + 60 * s} Z`, fill: "#C98E62" }, p);
    [[-40, -90, -20], [0, -120, 0], [36, -96, 18], [-18, -70, -40], [22, -64, 36]].forEach(([dx, dy, r]) =>
      el("ellipse", { cx: x + dx * s, cy: y + dy * s * 0.6, rx: 18 * s, ry: 46 * s, fill: "#5E7E5A", transform: `rotate(${r} ${x + dx * s} ${y + dy * s * 0.6})` }, p));
  }
  function cup(p, x, y, s, fill) {
    s = s || 1;
    P(`M${x - 24 * s},${y - 58 * s} L${x + 24 * s},${y - 58 * s} L${x + 18 * s},${y} L${x - 18 * s},${y} Z`, fill || T.paper, p, { stroke: "#C9CDD3", "stroke-width": 2 });
    el("rect", { x: x - 27 * s, y: y - 66 * s, width: 54 * s, height: 10 * s, rx: 4, fill: T.slate }, p);
    el("rect", { x: x - 20 * s, y: y - 40 * s, width: 40 * s, height: 16 * s, fill: "#D7C3A6", opacity: 0.7 }, p);
  }
  function wall(p, warm) {
    el("rect", { x: -400, y: -400, width: 1880, height: 3000, fill: warm ? "#EFE6D6" : T.ivory }, p);
    for (let x = -400; x < 1480; x += 110) el("rect", { x, y: -400, width: 3, height: 3000, fill: "#000", opacity: 0.03 }, p);
    el("rect", { x: -400, y: -400, width: 1880, height: 3000, filter: "url(#paper)" }, p);
  }

  /* espresso machine: chrome body, gauge, two group heads, portafilters, drip tray, cups on top, wand */
  function machine(p, x, y) {        // x = centre, y = counter top
    const M = { g: g(p) }, m = M.g;
    for (let i = 0; i < 4; i++) cup(m, x - 120 + i * 80, y - 322, 0.62, "#F1EDE6");
    el("rect", { x: x - 230, y: y - 318, width: 460, height: 20, rx: 6, fill: "#5A6472" }, m);
    el("rect", { x: x - 220, y: y - 300, width: 440, height: 300, rx: 22, fill: "url(#chrome)", filter: "url(#shadow)" }, m);
    el("rect", { x: x - 220, y: y - 300, width: 440, height: 300, rx: 22, fill: "none", stroke: "#5E6876", "stroke-width": 2 }, m);
    el("rect", { x: x - 196, y: y - 276, width: 392, height: 92, rx: 12, fill: "#3E4753" }, m);
    el("rect", { x: x - 196, y: y - 276, width: 392, height: 18, rx: 9, fill: "#FFFFFF", opacity: 0.12 }, m);
    // gauge
    el("circle", { cx: x, cy: y - 230, r: 34, fill: "#F6F3EC", stroke: "#2B313B", "stroke-width": 5 }, m);
    for (let k = 0; k < 9; k++) { const a = (-210 + k * 30) * Math.PI / 180; el("line", { x1: x + 24 * Math.cos(a), y1: y - 230 + 24 * Math.sin(a), x2: x + 29 * Math.cos(a), y2: y - 230 + 29 * Math.sin(a), stroke: "#2B313B", "stroke-width": 2 }, m); }
    M.needle = el("line", { x1: x, y1: y - 230, x2: x + 18, y2: y - 248, stroke: "#C0392B", "stroke-width": 3.5, "stroke-linecap": "round" }, m);
    el("circle", { cx: x - 140, cy: y - 230, r: 12, fill: T.gold }, m); el("circle", { cx: x + 140, cy: y - 230, r: 12, fill: "#9AA4B2" }, m);
    // highlight streak
    el("rect", { x: x - 150, y: y - 170, width: 14, height: 150, rx: 7, fill: "#FFFFFF", opacity: 0.35 }, m);
    // group heads + portafilters
    for (const gx of [x - 110, x + 110]) {
      el("rect", { x: gx - 46, y: y - 168, width: 92, height: 44, rx: 10, fill: "#38404B" }, m);
      el("rect", { x: gx - 36, y: y - 124, width: 72, height: 20, rx: 6, fill: "#2A3039" }, m);
    }
    M.handle = g(m);   // left portafilter handle (the one Amir wants)
    el("rect", { x: x - 146, y: y - 116, width: 186, height: 26, rx: 13, fill: "#1C2027" }, M.handle);
    el("rect", { x: x - 30, y: y - 112, width: 60, height: 8, rx: 4, fill: "#3A414C" }, M.handle);
    el("rect", { x: x + 74, y: y - 116, width: 150, height: 26, rx: 13, fill: "#1C2027" }, m);
    // wand + drip tray
    P(`M${x + 200},${y - 150} C${x + 230},${y - 120} ${x + 226},${y - 70} ${x + 214},${y - 40}`, "none", m, { stroke: "#9AA4B2", "stroke-width": 9, "stroke-linecap": "round" });
    el("rect", { x: x - 200, y: y - 34, width: 400, height: 30, rx: 6, fill: "#2B313B" }, m);
    for (let i = 0; i < 16; i++) el("rect", { x: x - 186 + i * 24, y: y - 28, width: 12, height: 18, rx: 2, fill: "#4A535F" }, m);
    cup(m, x + 110, y - 36, 0.72);
    M.steam = g(m);
    for (let i = 0; i < 3; i++) M.steam.appendChild(Object.assign(el("path", { d: `M${x + 100 + i * 12},${y - 92} q-12,-26 0,-52 q12,-26 0,-52`, stroke: "#FFFFFF", "stroke-width": 5, fill: "none", opacity: 0.55, "stroke-linecap": "round", "stroke-dasharray": "40 200" }), {}));
    return M;
  }

  function printer(p, x, y) {        // ticket printer on the counter (y = counter top)
    const R = { g: g(p) };
    el("rect", { x: x - 60, y: y - 70, width: 120, height: 70, rx: 12, fill: "#2B313B", filter: "url(#shadow)" }, R.g);
    el("rect", { x: x - 44, y: y - 78, width: 88, height: 12, rx: 4, fill: "#1B1F26" }, R.g);
    el("circle", { cx: x + 38, cy: y - 26, r: 5, fill: "#4ADE80" }, R.g);
    R.paper = g(R.g);
    el("rect", { x: x - 34, y: y - 180, width: 68, height: 110, fill: "#FFFDF7", stroke: "#D8D2C4", "stroke-width": 2 }, R.paper);
    for (let i = 0; i < 4; i++) el("rect", { x: x - 24, y: y - 166 + i * 18, width: 30 + (i * 13 % 20), height: 6, rx: 3, fill: T.slateLt }, R.paper);
    return R;
  }

  /* Bar set. Characters in S.mid stand with feet ~1520 (counter top 1250 hides their legs). */
  function bar(parent) {
    const S = { root: g(parent) };
    S.back = g(S.root); wall(S.back);
    el("rect", { x: 70, y: 250, width: 420, height: 300, rx: 16, fill: "#22303F", filter: "url(#shadow)" }, S.back);
    el("text", { x: 110, y: 300, "font-family": "Sora", "font-weight": 800, "font-size": 30, fill: "#E9E2D3" }, S.back).textContent = "MENU";
    for (let i = 0; i < 5; i++) { el("rect", { x: 110, y: 330 + i * 40, width: 170 + (i * 53 % 110), height: 10, rx: 5, fill: "#C9D1DA", opacity: 0.45 }, S.back);
      el("rect", { x: 410, y: 330 + i * 40, width: 44, height: 10, rx: 5, fill: T.gold, opacity: 0.7 }, S.back); }
    shelfRow(S.back, 600, 1080, 430); shelfRow(S.back, 600, 1080, 610);
    plant(S.back, 1180, 560, 0.9);
    lamp(S.back, 320, 110); lamp(S.back, 860, 70);
    // order rail with tickets (on the back wall, above the pass)
    S.rail = g(S.back);
    el("rect", { x: 70, y: 690, width: 560, height: 14, rx: 7, fill: "url(#chromeV)" }, S.rail);
    S.tickets = g(S.rail);
    S.backCounter = g(S.root);
    el("rect", { x: -400, y: 1010, width: 1880, height: 24, fill: "url(#woodTop)" }, S.backCounter);
    S.machine = machine(S.root, 770, 1250);
    S.mid = g(S.root);
    S.counter = g(S.root);
    el("rect", { x: -400, y: 1250, width: 1880, height: 40, rx: 6, fill: "url(#woodTop)" }, S.counter);
    el("rect", { x: -400, y: 1286, width: 1880, height: 1300, fill: T.wood }, S.counter);
    for (let x = -380; x < 1480; x += 190) el("rect", { x, y: 1316, width: 162, height: 1200, rx: 10, fill: "#000", opacity: 0.06 }, S.counter);
    el("rect", { x: -400, y: 1286, width: 1880, height: 10, fill: "#000", opacity: 0.12 }, S.counter);
    S.printer = printer(S.counter, 250, 1252);
    // counter-top props that break up the brown band
    cup(S.counter, 430, 1252, 0.75); cup(S.counter, 490, 1252, 0.75);
    el("rect", { x: 60, y: 1196, width: 90, height: 56, rx: 8, fill: "#D9CFBF" }, S.counter);
    el("rect", { x: 72, y: 1186, width: 66, height: 14, rx: 4, fill: "#F5EFE4" }, S.counter);
    S.front = g(S.root);
    return S;
  }

  function ticket(p, x, y, n, rot) {
    const t = g(p);
    el("rect", { x: x - 34, y, width: 68, height: 100, rx: 3, fill: "#FFFDF7", stroke: "#D8D2C4", "stroke-width": 2 }, t);
    el("rect", { x: x - 22, y: y + 18, width: 44, height: 6, rx: 3, fill: T.slateLt }, t);
    el("rect", { x: x - 22, y: y + 32, width: 30, height: 6, rx: 3, fill: T.slateLt }, t);
    el("rect", { x: x - 22, y: y + 46, width: 38, height: 6, rx: 3, fill: T.slateLt }, t);
    el("text", { x: x - 22, y: y + 88, "font-family": "Sora", "font-weight": 800, "font-size": 22, fill: T.ink }, t).textContent = "#" + n;
    t.setAttribute("transform", `rotate(${rot || 0} ${x} ${y})`);
    return t;
  }

  /* Seating area (Monday flashback): smaller window, framed prints, plant, tables. Floor y=1560. */
  function seating(parent) {
    const S = { root: g(parent) };
    S.back = g(S.root); wall(S.back, true);
    el("rect", { x: 700, y: 360, width: 330, height: 440, rx: 12, fill: "#DCE6EC" }, S.back);
    el("rect", { x: 700, y: 360, width: 330, height: 440, rx: 12, fill: "none", stroke: T.woodDk, "stroke-width": 14 }, S.back);
    el("line", { x1: 865, y1: 360, x2: 865, y2: 800, stroke: T.woodDk, "stroke-width": 10 }, S.back);
    P("M700,800 L1030,800 L1150,1560 L560,1560 Z", "#FFF6DD", S.back, { opacity: 0.28 });
    for (const [x, y, w, h] of [[120, 420, 150, 190], [300, 470, 110, 140]]) {
      el("rect", { x, y, width: w, height: h, rx: 6, fill: "#F7F1E6", stroke: T.woodDk, "stroke-width": 8 }, S.back);
      el("rect", { x: x + 18, y: y + 18, width: w - 36, height: h - 36, fill: ["#C9A27E", "#8FA3B5"][x > 200 ? 1 : 0], opacity: 0.6 }, S.back);
    }
    plant(S.back, 560, 1210, 1.1);
    lamp(S.back, 300, 90);
    el("rect", { x: -400, y: 1300, width: 1880, height: 1300, fill: "#CDBFA6" }, S.back);
    el("rect", { x: -400, y: 1300, width: 1880, height: 8, fill: "#000", opacity: 0.08 }, S.back);
    S.tables = g(S.root);
    for (const [x, y] of [[140, 1350], [960, 1400]]) {
      el("ellipse", { cx: x, cy: y, rx: 150, ry: 34, fill: "#8A6446" }, S.tables);
      el("rect", { x: x - 12, y, width: 24, height: 200, fill: "#6E4E37" }, S.tables);
      cup(S.tables, x - 50, y - 6, 0.7); cup(S.tables, x + 46, y - 4, 0.7);
      el("ellipse", { cx: x + 4, cy: y - 8, rx: 34, ry: 9, fill: "#E9E3D6" }, S.tables);
    }
    S.mid = g(S.root); S.front = g(S.root);
    return S;
  }

  window.Sets = { bar, seating, ticket, cup, lamp, plant, machine, printer };
})();
