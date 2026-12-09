/* Reusable cafe sets for Amir's First Year. Coordinates are in the 1080x1920 frame; sets are wider
   than the frame (x -400..1480) so cameras can pan. Depth: back wall -> props -> characters -> counter -> foreground. */
(function () {
  const { el, g } = Rig, T = TOKENS;

  function lamp(p, x, y) {
    el("line", { x1: x, y1: -40, x2: x, y2: y, stroke: "#2A2A2A", "stroke-width": 3 }, p);
    el("path", { d: `M${x - 46},${y + 44} Q${x},${y - 20} ${x + 46},${y + 44} Z`, fill: T.ink }, p);
    el("ellipse", { cx: x, cy: y + 46, rx: 18, ry: 8, fill: "#FFE3A6" }, p);
    el("ellipse", { cx: x, cy: y + 260, rx: 260, ry: 260, fill: "url(#lamp)", opacity: 0.55 }, p);
  }
  function shelfRow(p, x0, x1, y) {
    el("rect", { x: x0, y, width: x1 - x0, height: 14, rx: 3, fill: T.woodDk }, p);
    for (let x = x0 + 30, i = 0; x < x1 - 60; x += 74, i++) {
      const h = 60 + (i * 37 % 40), c = ["#C9B79C", "#8A6E55", "#DCD3C3", "#A98F74"][i % 4];
      el("rect", { x, y: y - h, width: 52, height: h, rx: i % 3 ? 10 : 24, fill: c }, p);
      if (i % 3 === 0) el("rect", { x: x + 8, y: y - h - 12, width: 36, height: 14, rx: 4, fill: T.woodDk }, p);
    }
  }
  function cup(p, x, y, s) {
    s = s || 1;
    el("path", { d: `M${x - 24 * s},${y - 58 * s} L${x + 24 * s},${y - 58 * s} L${x + 18 * s},${y} L${x - 18 * s},${y} Z`, fill: T.paper, stroke: "#C9CDD3", "stroke-width": 2 }, p);
    el("rect", { x: x - 27 * s, y: y - 66 * s, width: 54 * s, height: 10 * s, rx: 4, fill: T.slate }, p);
  }

  function wall(p, warm) {
    el("rect", { x: -400, y: -200, width: 1880, height: 2700, fill: warm ? "#EFE6D6" : T.ivory }, p);
    for (let x = -400; x < 1480; x += 120) el("rect", { x, y: 0, width: 2, height: 1920, fill: "#000", opacity: 0.035 }, p);
  }

  /* Bar: espresso machine, ticket rail, menu board, shelves. Characters go in `mid` (feet ~1470). */
  function bar(parent) {
    const S = { root: g(parent) };
    S.back = g(S.root); wall(S.back);
    // menu board
    el("rect", { x: 70, y: 250, width: 420, height: 300, rx: 16, fill: "#22303F", filter: "url(#shadow)" }, S.back);
    for (let i = 0; i < 5; i++) el("rect", { x: 110, y: 300 + i * 46, width: 180 + (i * 53 % 120), height: 12, rx: 6, fill: "#C9D1DA", opacity: 0.5 }, S.back);
    for (let i = 0; i < 5; i++) el("rect", { x: 400, y: 300 + i * 46, width: 50, height: 12, rx: 6, fill: T.gold, opacity: 0.7 }, S.back);
    shelfRow(S.back, 600, 1060, 420); shelfRow(S.back, 600, 1060, 600);
    lamp(S.back, 330, 120); lamp(S.back, 860, 90);
    // ticket rail
    S.rail = g(S.back);
    el("rect", { x: 80, y: 690, width: 520, height: 14, rx: 7, fill: "url(#chrome)" }, S.rail);
    S.tickets = g(S.rail);
    // machine (sits on counter top 1250)
    S.machine = g(S.root);
    const M = S.machine;
    el("rect", { x: 560, y: 930, width: 420, height: 320, rx: 26, fill: "url(#chrome)", filter: "url(#shadow)" }, M);
    el("rect", { x: 585, y: 955, width: 370, height: 90, rx: 14, fill: "#4E5866" }, M);
    for (let i = 0; i < 3; i++) el("circle", { cx: 640 + i * 70, cy: 1000, r: 16, fill: i === 1 ? T.gold : "#9AA4B2" }, M);
    for (const x of [650, 880]) {
      el("rect", { x: x - 36, y: 1060, width: 72, height: 44, rx: 10, fill: "#3B4350" }, M);
      el("rect", { x: x - 8, y: 1104, width: 16, height: 30, fill: "#2B313B" }, M);
    }
    S.handle = g(M); // portafilter handle Amir reaches for
    el("rect", { x: 650, y: 1112, width: 150, height: 24, rx: 12, fill: "#1E232B" }, S.handle);
    cup(M, 880, 1236, 0.8);
    S.steam = g(M);
    for (let i = 0; i < 3; i++) el("path", { d: `M${870 + i * 14},1150 q-14,-30 0,-60 q14,-30 0,-60`, stroke: "#FFFFFF", "stroke-width": 6, fill: "none", opacity: 0.5, "stroke-linecap": "round" }, S.steam);
    S.mid = g(S.root);                       // characters
    S.counter = g(S.root);                   // counter in front of characters
    el("rect", { x: -400, y: 1250, width: 1880, height: 34, rx: 6, fill: "#7A563B" }, S.counter);
    el("rect", { x: -400, y: 1284, width: 1880, height: 1200, fill: T.wood }, S.counter);
    for (let x = -360; x < 1480; x += 180) el("rect", { x, y: 1310, width: 150, height: 560, rx: 10, fill: "#000", opacity: 0.06 }, S.counter);
    S.front = g(S.root);                     // foreground, blurred
    return S;
  }

  function ticket(p, x, y, n, rot) {
    const t = g(p);
    el("rect", { x: x - 34, y, width: 68, height: 96, rx: 4, fill: "#FFFDF7", stroke: "#D8D2C4", "stroke-width": 2 }, t);
    el("rect", { x: x - 22, y: y + 18, width: 44, height: 6, rx: 3, fill: T.slateLt }, t);
    el("rect", { x: x - 22, y: y + 34, width: 30, height: 6, rx: 3, fill: T.slateLt }, t);
    el("text", { x: x - 22, y: y + 82, "font-family": "Archivo", "font-weight": 800, "font-size": 22, fill: T.ink }, t).textContent = "#" + n;
    t.setAttribute("transform", `rotate(${rot || 0} ${x} ${y})`);
    return t;
  }

  /* Seating area: tables, cups, window light. Characters stand on floor y=1560. */
  function seating(parent) {
    const S = { root: g(parent) };
    S.back = g(S.root); wall(S.back, true);
    el("rect", { x: 620, y: 260, width: 520, height: 700, rx: 18, fill: "#DCE6EC" }, S.back);
    el("rect", { x: 620, y: 260, width: 520, height: 700, rx: 18, fill: "none", stroke: T.woodDk, "stroke-width": 18 }, S.back);
    el("line", { x1: 880, y1: 260, x2: 880, y2: 960, stroke: T.woodDk, "stroke-width": 12 }, S.back);
    el("path", { d: "M620,960 L1140,960 L1300,1560 L400,1560 Z", fill: "#FFF6DD", opacity: 0.35 }, S.back);
    lamp(S.back, 300, 100);
    el("rect", { x: -400, y: 1300, width: 1880, height: 1200, fill: "#CDBFA6" }, S.back);
    S.tables = g(S.root);
    for (const [x, y] of [[180, 1330], [900, 1380]]) {
      el("ellipse", { cx: x, cy: y, rx: 150, ry: 34, fill: "#8A6446" }, S.tables);
      el("rect", { x: x - 12, y, width: 24, height: 200, fill: "#6E4E37" }, S.tables);
      cup(S.tables, x - 50, y - 6, 0.7); cup(S.tables, x + 46, y - 4, 0.7);
      el("ellipse", { cx: x + 4, cy: y - 8, rx: 34, ry: 9, fill: "#E9E3D6" }, S.tables);
      el("circle", { cx: x + 12, cy: y - 12, r: 6, fill: "#A87B52" }, S.tables);
    }
    S.mid = g(S.root); S.front = g(S.root);
    return S;
  }

  window.Sets = { bar, seating, ticket, cup, lamp };
})();
