/* Character rig v3 for Amir's First Year: editorial 2D, human proportions (~7 heads), jointed limbs.
   Local space: feet at (0,0), y up negative, standing height ~620. Every joint is its own <g> with a known pivot
   (in the parent's user space) so GSAP can rotate it with svgOrigin. view: "front" | "34" (three-quarter, faces +x).
   Use flip:true in make() to face the other way. */
(function () {
  const NS = "http://www.w3.org/2000/svg";
  const T = window.TOKENS = {
    ink: "#0E1F33", gold: "#F2B134", paper: "#F5F6F3", warm: "#FBF6EC", slate: "#4A5868", slateLt: "#929FAE",
    ivory: "#EDE8DC", wood: "#966C4D", woodDk: "#6E4E37", skin: "#E3B48D", skinSh: "#C8916A", skinLn: "#A8714F",
    hair: "#221A17", grey: "#C3C6CC", blueDan: "#3D73A3", rose: "#A85F6C", mute: "#C7CDD4"
  };
  function el(tag, attrs, parent) {
    const e = document.createElementNS(NS, tag);
    for (const k in attrs) e.setAttribute(k, attrs[k]);
    if (parent) parent.appendChild(e);
    return e;
  }
  function g(parent, id, cls) { const e = el("g", id ? { id } : {}, parent); if (cls) e.setAttribute("class", cls); return e; }
  const P = (d, fill, p, extra) => el("path", Object.assign({ d, fill }, extra || {}), p);

  const LOOK = {
    amir:    { top: T.ink, topSh: "#08131F", apron: T.paper, trousers: "#2B3240", hair: T.hair, rolled: true, badge: true, hairStyle: "side" },
    hana:    { top: "#5D6D82", topSh: "#46546A", apron: "#E7E1D4", trousers: "#2B3240", hair: T.hair, rolled: true, hairStyle: "bun", female: true },
    daniel:  { top: T.blueDan, topSh: "#2F5B83", trousers: "#2B3B55", hair: "#E7C35A", hairStyle: "cap", young: true },
    kak_ros: { top: T.rose, topSh: "#8A4A56", trousers: "#3A2E33", hairStyle: "scarf", scarf: "#C38591", female: true, apron: "#EFE7DA" },
    mr_lim:  { top: "#F1EEE8", topSh: "#D5D0C6", trousers: "#3A3D44", hair: T.grey, hairStyle: "receding", glasses: true, collar: true, older: true, vest: "#5E626B" },
    cust:    { flat: true, top: T.slateLt, topSh: "#7E8B9A", trousers: "#7E8B9A", hair: "#7E8B9A", hairStyle: "none" }
  };

  /* ---- limbs ---- */
  function hand(p, x, y, skin, flat) {           // wrist at (x,y); palm hangs below, thumb toward +x
    const h = g(p);
    const ln = flat ? "none" : T.skinLn;
    P(`M${x - 15},${y - 2} C${x - 19},${y + 14} ${x - 17},${y + 30} ${x - 9},${y + 36} L${x + 11},${y + 36} C${x + 18},${y + 28} ${x + 18},${y + 12} ${x + 14},${y - 2} Z`, skin, h, { stroke: ln, "stroke-width": 1.5 });
    const thumb = P(`M${x + 12},${y + 6} C${x + 24},${y + 10} ${x + 28},${y + 22} ${x + 22},${y + 28} C${x + 18},${y + 26} ${x + 15},${y + 18} ${x + 11},${y + 16} Z`, skin, h, { stroke: ln, "stroke-width": 1.5 });
    const f = g(h);
    [-11, -4, 3, 10].forEach((dx, i) => el("rect", { x: x + dx - 3.5, y: y + 30, width: 7, height: 15 + (i === 1 || i === 2 ? 4 : 0), rx: 3.5, fill: skin, stroke: ln, "stroke-width": 1.2 }, f));
    return { h, fingers: f, thumb };
  }
  function arm(parent, side, L, skin) {
    const sx = side * 58, sy = -528, a = { side };
    a.pivot = `${sx} ${sy}`; a.forePivot = `${sx} ${sy + 122}`; a.handPivot = `${sx} ${sy + 236}`;
    a.upper = g(parent);
    P(`M${sx - 21},${sy - 4} C${sx - 23},${sy + 40} ${sx - 19},${sy + 92} ${sx - 15},${sy + 126} L${sx + 15},${sy + 126} C${sx + 19},${sy + 92} ${sx + 23},${sy + 40} ${sx + 21},${sy - 4} Z`, L.top, a.upper);
    P(`M${sx + 6},${sy + 10} C${sx + 12},${sy + 50} ${sx + 12},${sy + 90} ${sx + 10},${sy + 122} L${sx + 15},${sy + 122} C${sx + 19},${sy + 90} ${sx + 21},${sy + 40} ${sx + 19},${sy + 2} Z`, L.topSh, a.upper, { opacity: 0.8 });
    a.fore = g(a.upper);
    const fc = L.rolled ? skin : L.top;
    P(`M${sx - 15},${sy + 118} C${sx - 16},${sy + 160} ${sx - 13},${sy + 205} ${sx - 11},${sy + 238} L${sx + 11},${sy + 238} C${sx + 13},${sy + 205} ${sx + 16},${sy + 160} ${sx + 15},${sy + 118} Z`, fc, a.fore,
      L.flat ? {} : { stroke: L.rolled ? T.skinLn : "none", "stroke-width": 1.5 });
    if (L.rolled) el("rect", { x: sx - 18, y: sy + 112, width: 36, height: 20, rx: 8, fill: L.top }, a.fore);
    a.wrist = g(a.fore);
    const hh = hand(a.wrist, sx, sy + 236, skin, L.flat);
    a.hand = a.wrist; a.fingers = hh.fingers; a.thumb = hh.thumb;
    return a;
  }
  function leg(parent, side, L) {
    const hx = side * 30, hy = -300, l = { side };
    l.pivot = `${hx} ${hy}`; l.kneePivot = `${hx} ${hy + 150}`;
    l.thigh = g(parent);
    P(`M${hx - 27},${hy} L${hx + 27},${hy} L${hx + 21},${hy + 156} L${hx - 21},${hy + 156} Z`, L.trousers, l.thigh);
    l.shin = g(l.thigh);
    P(`M${hx - 21},${hy + 146} L${hx + 21},${hy + 146} L${hx + 17},${hy + 290} L${hx - 17},${hy + 290} Z`, L.trousers, l.shin);
    P(`M${hx - 20},${hy + 284} L${hx + 22},${hy + 284} C${hx + 46},${hy + 286} ${hx + 50},${hy + 300} ${hx + 44},${hy + 302} L${hx - 22},${hy + 302} Z`, "#1B1F26", l.shin);
    return l;
  }

  /* ---- head ---- */
  function head(parent, L, skin, view) {
    const H = { g: g(parent) }, f = view === "34" ? 12 : 0, cx = 0, cy = -612;
    el("path", { d: `M-15,-560 L15,-560 L17,-532 L-17,-532 Z`, fill: L.flat ? skin : T.skinSh }, H.g);   // neck
    if (L.hairStyle === "scarf") P(`M-62,-616 C-66,-690 66,-694 64,-616 L60,-552 C34,-530 -36,-530 -60,-552 Z`, L.scarf, H.g);
    if (L.hairStyle === "bun") el("ellipse", { cx: -14 - f, cy: -690, rx: 26, ry: 22, fill: L.hair }, H.g);
    // skull + jaw
    P(`M${cx - 48},${cy - 18} C${cx - 50},${cy - 66} ${cx + 50},${cy - 70} ${cx + 50},${cy - 18} C${cx + 52},${cy + 18} ${cx + 40},${cy + 46} ${cx + 4 + f * 0.4},${cy + 56} C${cx - 26},${cy + 50} ${cx - 50},${cy + 22} ${cx - 48},${cy - 18} Z`, skin, H.g,
      L.flat ? {} : { stroke: T.skinLn, "stroke-width": 1.5 });
    if (!L.flat) P(`M${cx + 30},${cy - 40} C${cx + 50},${cy - 10} ${cx + 44},${cy + 34} ${cx + 4},${cy + 56} C${cx + 34},${cy + 36} ${cx + 40},${cy} ${cx + 30},${cy - 40} Z`, T.skinSh, H.g, { opacity: 0.45 });
    // ear (far side hidden in 3/4)
    el("ellipse", { cx: view === "34" ? cx - 44 : cx + 47, cy: cy - 2, rx: 9, ry: 15, fill: L.flat ? skin : T.skinSh }, H.g);
    if (view !== "34" && !L.flat) el("ellipse", { cx: cx - 47, cy: cy - 2, rx: 9, ry: 15, fill: T.skinSh }, H.g);
    // hair
    const hs = L.hairStyle;
    if (hs === "side") P(`M${cx - 50},${cy - 14} C${cx - 58},${cy - 74} ${cx + 30},${cy - 92} ${cx + 52},${cy - 36} C${cx + 54},${cy - 22} ${cx + 50},${cy - 14} ${cx + 48},${cy - 10} C${cx + 30},${cy - 40} ${cx},${cy - 48} ${cx - 22},${cy - 40} C${cx - 34},${cy - 34} ${cx - 42},${cy - 20} ${cx - 50},${cy - 14} Z`, L.hair, H.g);
    if (hs === "bun") P(`M${cx - 50},${cy - 4} C${cx - 58},${cy - 74} ${cx + 48},${cy - 84} ${cx + 52},${cy - 20} C${cx + 30},${cy - 46} ${cx - 10},${cy - 50} ${cx - 36},${cy - 26} C${cx - 42},${cy - 16} ${cx - 46},${cy - 8} ${cx - 50},${cy - 4} Z`, L.hair, H.g);
    if (hs === "receding") P(`M${cx - 50},${cy - 6} C${cx - 54},${cy - 56} ${cx - 30},${cy - 64} ${cx - 18},${cy - 60} C${cx - 34},${cy - 40} ${cx - 42},${cy - 24} ${cx - 46},${cy - 4} Z M${cx + 50},${cy - 6} C${cx + 54},${cy - 56} ${cx + 32},${cy - 64} ${cx + 20},${cy - 60} C${cx + 36},${cy - 40} ${cx + 44},${cy - 24} ${cx + 47},${cy - 4} Z`, L.hair, H.g);
    if (hs === "cap") {
      P(`M${cx - 52},${cy - 14} C${cx - 54},${cy - 84} ${cx + 52},${cy - 84} ${cx + 52},${cy - 14} Z`, T.gold, H.g);
      P(`M${cx + 20},${cy - 22} L${cx + 96},${cy - 18} C${cx + 100},${cy - 12} ${cx + 96},${cy - 6} ${cx + 88},${cy - 6} L${cx + 20},${cy - 10} Z`, "#D9A52E", H.g);
      P(`M${cx - 50},${cy - 12} C${cx - 52},${cy + 4} ${cx - 44},${cy + 10} ${cx - 38},${cy + 4} C${cx - 40},${cy - 4} ${cx - 42},${cy - 10} ${cx - 44},${cy - 14} Z`, L.hair, H.g);
    }
    if (L.flat) return H;
    // face (shifted toward the facing side in 3/4)
    H.face = g(H.g);
    const ex = [-19 + f, 19 + f * 1.2];
    H.brows = g(H.face);
    H.browL = P(`M${ex[0] - 14},${cy - 26} C${ex[0] - 6},${cy - 32} ${ex[0] + 6},${cy - 32} ${ex[0] + 13},${cy - 28}`, "none", H.brows, { stroke: L.older ? "#8C8F95" : "#2E211C", "stroke-width": 5, "stroke-linecap": "round" });
    H.browR = P(`M${ex[1] - 13},${cy - 28} C${ex[1] - 6},${cy - 32} ${ex[1] + 6},${cy - 32} ${ex[1] + 14},${cy - 26}`, "none", H.brows, { stroke: L.older ? "#8C8F95" : "#2E211C", "stroke-width": 5, "stroke-linecap": "round" });
    H.eyes = g(H.face); H.eyesPivot = `${f} ${cy - 10}`;
    H.pupils = g(H.eyes);
    ex.forEach(x => {
      el("ellipse", { cx: x, cy: cy - 10, rx: 6.5, ry: 7.5, fill: T.ink }, H.pupils);
      el("circle", { cx: x + 2, cy: cy - 13, r: 1.8, fill: "#fff", opacity: 0.8 }, H.pupils);
    });
    ex.forEach(x => P(`M${x - 11},${cy - 17} C${x - 5},${cy - 22} ${x + 5},${cy - 22} ${x + 11},${cy - 17}`, "none", H.eyes, { stroke: T.skinLn, "stroke-width": 2.5, "stroke-linecap": "round" }));
    // nose
    P(view === "34" ? `M${8 + f},${cy - 6} C${16 + f},${cy + 10} ${18 + f},${cy + 14} ${8 + f},${cy + 18}` : `M${2},${cy - 4} C${-4},${cy + 10} ${-4},${cy + 14} ${6},${cy + 16}`, "none", H.face, { stroke: T.skinLn, "stroke-width": 2.5, "stroke-linecap": "round" });
    if (L.older) { P(`M${-34 + f},${cy + 6} C${-30 + f},${cy + 20} ${-24 + f},${cy + 30} ${-16 + f},${cy + 36}`, "none", H.face, { stroke: T.skinLn, "stroke-width": 2, opacity: 0.6 });
      P(`M${34 + f},${cy + 6} C${30 + f},${cy + 20} ${24 + f},${cy + 30} ${16 + f},${cy + 36}`, "none", H.face, { stroke: T.skinLn, "stroke-width": 2, opacity: 0.6 }); }
    if (L.glasses) { ex.forEach(x => el("rect", { x: x - 15, y: cy - 24, width: 30, height: 24, rx: 9, fill: "none", stroke: "#2A2F38", "stroke-width": 3 }, H.face));
      P(`M${ex[0] + 15},${cy - 14} L${ex[1] - 15},${cy - 14}`, "none", H.face, { stroke: "#2A2F38", "stroke-width": 3 }); }
    const mx = 2 + f, my = cy + 32, ms = { stroke: "#6E3F33", "stroke-width": 4, fill: "none", "stroke-linecap": "round" };
    H.mouth = {
      n: P(`M${mx - 12},${my} Q${mx},${my + 3} ${mx + 12},${my}`, "none", H.face, ms),
      smile: P(`M${mx - 15},${my - 3} Q${mx},${my + 12} ${mx + 15},${my - 3}`, "none", H.face, Object.assign({ opacity: 0 }, ms)),
      worry: P(`M${mx - 12},${my + 4} Q${mx},${my - 4} ${mx + 12},${my + 4}`, "none", H.face, Object.assign({ opacity: 0 }, ms)),
      firm: P(`M${mx - 13},${my + 1} L${mx + 13},${my + 1}`, "none", H.face, Object.assign({ opacity: 0 }, ms)),
      open: P(`M${mx - 11},${my - 3} Q${mx},${my - 6} ${mx + 11},${my - 3} Q${mx + 9},${my + 11} ${mx},${my + 12} Q${mx - 9},${my + 11} ${mx - 11},${my - 3} Z`, "#6E3F33", H.face, { opacity: 0 })
    };
    H.mouthPivot = `${mx} ${my}`;
    return H;
  }

  /* make(parent, who, {x, y, s, flip, view}) */
  function make(parent, who, o) {
    o = Object.assign({ x: 0, y: 0, s: 1, flip: false, view: "34" }, o || {});
    const L = LOOK[who], skin = L.flat ? L.top : T.skin;
    const wrap = g(parent, null, "rig rig-" + who), body = g(wrap);
    body.setAttribute("transform", `translate(${o.x} ${o.y}) scale(${o.flip ? -o.s : o.s} ${o.s})`);
    const r = { who, root: wrap, body, s: o.s, x: o.x, y: o.y, flip: o.flip, view: o.view };
    el("ellipse", { cx: 6, cy: 4, rx: 110, ry: 14, fill: "#0E1F33", opacity: 0.12 }, body);
    r.legB = leg(body, -1, L); r.legF = leg(body, 1, L);
    r.torso = g(body); r.torsoPivot = "0 -300";
    r.armB = arm(r.torso, -1, L, skin);
    // torso: shoulders -> waist -> hips
    P("M-70,-540 C-80,-520 -78,-430 -64,-370 C-60,-340 -62,-318 -60,-296 L60,-296 C62,-318 60,-340 64,-370 C78,-430 80,-520 70,-540 C40,-556 -40,-556 -70,-540 Z", L.top, r.torso);
    if (!L.flat) {
      P("M30,-548 C58,-540 76,-520 74,-470 C70,-420 62,-380 60,-296 L36,-296 C40,-380 46,-440 30,-548 Z", L.topSh, r.torso, { opacity: 0.85 });
      P("M-30,-420 C-20,-410 -6,-406 6,-410 M-36,-360 C-22,-350 -4,-348 10,-354", "none", r.torso, { stroke: "#000", "stroke-width": 2.5, opacity: 0.12, "stroke-linecap": "round" });
    }
    if (L.vest) P("M-62,-520 C-66,-440 -62,-360 -58,-300 L58,-300 C62,-360 66,-440 62,-520 L22,-540 L0,-470 L-22,-540 Z", L.vest, r.torso);
    if (L.collar) P("M-26,-548 L0,-506 L26,-548 L14,-552 L0,-528 L-14,-552 Z", "#FFFFFF", r.torso, { stroke: "#C9C4BA", "stroke-width": 1.5 });
    if (L.apron) {
      P("M-50,-500 L50,-500 C54,-440 58,-360 60,-280 L-60,-280 C-58,-360 -54,-440 -50,-500 Z", L.apron, r.torso);
      P("M-40,-500 C-36,-520 -30,-536 -22,-548 M40,-500 C36,-520 30,-536 22,-548", "none", r.torso, { stroke: L.apron, "stroke-width": 6 });
      P("M-46,-372 L46,-372", "none", r.torso, { stroke: "#000", "stroke-width": 2, opacity: 0.1 });
      el("rect", { x: -34, y: -364, width: 68, height: 40, rx: 6, fill: "#000", opacity: 0.05 }, r.torso);
    }
    if (L.badge) el("rect", { x: 14, y: -476, width: 24, height: 15, rx: 3, fill: T.gold }, r.torso);
    const Hd = head(r.torso, L, skin, o.view);
    r.head = Hd.g; r.headPivot = "0 -548";
    Object.assign(r, { face: Hd.face, brows: Hd.brows, browL: Hd.browL, browR: Hd.browR, eyes: Hd.eyes, eyesPivot: Hd.eyesPivot, pupils: Hd.pupils, mouth: Hd.mouth, mouthPivot: Hd.mouthPivot });
    r.armF = arm(r.torso, 1, L, skin);
    return r;
  }

  /* ---- deterministic animation helpers ---- */
  const pivot = (tl, target, origin) => target && tl.set(target, { svgOrigin: origin }, 0);
  function prep(tl, r) {
    pivot(tl, r.torso, r.torsoPivot); pivot(tl, r.head, r.headPivot);
    [r.armB, r.armF].forEach(a => { pivot(tl, a.upper, a.pivot); pivot(tl, a.fore, a.forePivot); pivot(tl, a.wrist, a.handPivot); pivot(tl, a.fingers, a.handPivot); });
    [r.legB, r.legF].forEach(l => { pivot(tl, l.thigh, l.pivot); pivot(tl, l.shin, l.kneePivot); });
    if (r.eyes) pivot(tl, r.eyes, r.eyesPivot);
    if (r.brows) pivot(tl, r.brows, r.eyesPivot);
  }
  /* pose an arm: shoulder, elbow, wrist angles (deg). Negative swings the arm toward +x (the facing side). */
  function armTo(tl, a, sh, el_, wr, t, d, ease) {
    if (!d) { tl.set(a.upper, { rotation: sh }, t); tl.set(a.fore, { rotation: el_ }, t); tl.set(a.wrist, { rotation: wr || 0 }, t); return; }
    const o = { duration: d, ease: ease || "power2.inOut" };
    tl.to(a.upper, Object.assign({ rotation: sh }, o), t);
    tl.to(a.fore, Object.assign({ rotation: el_ }, o), t + 0.04);      // overlapping action: forearm trails
    tl.to(a.wrist, Object.assign({ rotation: wr || 0 }, o), t + 0.08); // wrist trails more
  }
  function breathe(tl, r, t0, t1, amp) {
    amp = amp || 0.01;
    for (let t = t0; t < t1; t += 3.6) {
      tl.to(r.torso, { scaleY: 1 + amp, duration: 1.6, ease: "sine.inOut" }, t);
      tl.to(r.torso, { scaleY: 1, duration: 2.0, ease: "sine.inOut" }, t + 1.6);
    }
  }
  function blinks(tl, r, times) {
    if (!r.eyes) return;
    times.forEach(t => { tl.to(r.eyes, { scaleY: 0.08, duration: 0.06, ease: "power1.in" }, t); tl.to(r.eyes, { scaleY: 1, duration: 0.1, ease: "power1.out" }, t + 0.07); });
  }
  function mood(tl, r, m, t) { if (r.mouth) ["n", "smile", "worry", "firm"].forEach(k => tl.set(r.mouth[k], { opacity: k === m ? 1 : 0 }, t)); }
  function brow(tl, r, lift, t, d) {        // lift > 0 raises (emphasis), < 0 lowers (concern)
    if (r.brows) tl.to(r.brows, { y: -lift, duration: d || 0.25, ease: "power2.out" }, t);
  }
  function talk(tl, r, t0, dur, base) {
    if (!r.mouth) return;
    const keep = base || "n";
    for (let t = t0, i = 0; t < t0 + dur - 0.08; t += 0.1, i++) {
      const open = (i % 4) !== 3;
      tl.set(r.mouth.open, { opacity: open ? 1 : 0, scaleY: open ? 0.45 + 0.55 * ((i * 7) % 5) / 4 : 1, svgOrigin: r.mouthPivot }, t);
      tl.set(r.mouth[keep], { opacity: open ? 0 : 1 }, t);
    }
    tl.set(r.mouth.open, { opacity: 0 }, t0 + dur); tl.set(r.mouth[keep], { opacity: 1 }, t0 + dur);
  }
  function look(tl, r, dx, t, d, dy) { if (r.pupils) tl.to(r.pupils, { x: dx, y: dy || 0, duration: d || 0.25, ease: "power2.out" }, t); }
  function nod(tl, r, t, amt) { tl.to(r.head, { rotation: amt || 5, duration: 0.18, ease: "power2.out" }, t); tl.to(r.head, { rotation: 0, duration: 0.3, ease: "power2.inOut" }, t + 0.18); }
  /* walk: move wrapper by dx (screen px) with alternating leg swing + bob; ends planted */
  function walk(tl, r, t0, t1, dx) {
    const step = 0.42, n = Math.max(1, Math.round((t1 - t0) / step));
    tl.to(r.root, { x: `+=${dx}`, duration: t1 - t0, ease: "power1.inOut" }, t0);
    for (let i = 0; i < n; i++) {
      const t = t0 + i * step, a = i % 2 ? r.legF : r.legB, b = i % 2 ? r.legB : r.legF;
      tl.to(a.thigh, { rotation: -16, duration: step / 2, ease: "sine.inOut" }, t); tl.to(a.shin, { rotation: 18, duration: step / 2, ease: "sine.inOut" }, t);
      tl.to(b.thigh, { rotation: 12, duration: step / 2, ease: "sine.inOut" }, t); tl.to(b.shin, { rotation: 0, duration: step / 2 }, t);
      tl.to(r.torso, { y: -6, duration: step / 2, ease: "sine.out" }, t); tl.to(r.torso, { y: 0, duration: step / 2, ease: "sine.in" }, t + step / 2);
      [r.armF, r.armB].forEach((ar, k) => tl.to(ar.upper, { rotation: (i + k) % 2 ? 10 : -10, duration: step, ease: "sine.inOut" }, t));
    }
    [r.legF, r.legB].forEach(l => { tl.to(l.thigh, { rotation: 0, duration: 0.2 }, t1 - 0.05); tl.to(l.shin, { rotation: 0, duration: 0.2 }, t1 - 0.05); });
    [r.armF, r.armB].forEach(ar => tl.to(ar.upper, { rotation: 0, duration: 0.3 }, t1 - 0.05));
  }

  window.Rig = { el, g, make, prep, armTo, breathe, blinks, mood, brow, talk, look, nod, walk, NS };
})();
