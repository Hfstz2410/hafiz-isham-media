/* Character rig + shared drawing kit for Amir's First Year.
   Every part is a separate SVG group so GSAP can animate it with svgOrigin pivots.
   Local space: feet at (0,0), y up is negative, standing height ~560 units. */
(function () {
  const NS = "http://www.w3.org/2000/svg";
  const T = window.TOKENS = {
    ink: "#0E1F33", gold: "#F2B134", paper: "#F5F6F3", slate: "#4A5868", slateLt: "#929FAE",
    ivory: "#EDE8DC", wood: "#966C4D", woodDk: "#6E4E37", skin: "#E2B48C", skinSh: "#C9966E",
    hair: "#231C1A", grey: "#B9BCC2", blueDan: "#3F78A8", rose: "#A85F6C", mute: "#C7CDD4"
  };
  function el(tag, attrs, parent) {
    const e = document.createElementNS(NS, tag);
    for (const k in attrs) e.setAttribute(k, attrs[k]);
    if (parent) parent.appendChild(e);
    return e;
  }
  function g(parent, id, cls) { const e = el("g", id ? { id } : {}, parent); if (cls) e.setAttribute("class", cls); return e; }

  const LOOK = {
    amir:   { body: T.ink, apron: T.paper, hair: T.hair, legs: "#2A3340", badge: true },
    hana:   { body: "#5B6B80", apron: "#E6E1D6", hair: T.hair, legs: "#2A3340", bun: true },
    daniel: { body: T.blueDan, hair: "#E7C35A", legs: "#2B3B55", cap: true },
    kak_ros:{ body: T.rose, legs: "#3A2E33", scarf: "#B9737F" },
    mr_lim: { body: "#7C7F86", hair: T.grey, legs: "#3A3D44", glasses: true, collar: true },
    cust:   { body: T.slateLt, legs: "#7E8B9A", hair: "#7E8B9A", flat: true }
  };

  /* make(parent, who, {x, y, s, flip}) -> rig object with part references and pivots (in local units). */
  function make(parent, who, o) {
    o = Object.assign({ x: 0, y: 0, s: 1, flip: false }, o || {});
    const L = LOOK[who], skin = L.flat ? L.body : T.skin;
    // wrapper = screen-space offsets for GSAP (x/y relative to the placed spot); body = placed + scaled + flipped
    const wrap = g(parent, null, "rig rig-" + who);
    const root = g(wrap);
    root.setAttribute("transform", `translate(${o.x} ${o.y}) scale(${o.flip ? -o.s : o.s} ${o.s})`);
    const r = { who, root: wrap, body: root, s: o.s, x: o.x, y: o.y, flip: o.flip };
    el("ellipse", { cx: 0, cy: 4, rx: 120, ry: 16, fill: "#000", opacity: 0.12 }, root);
    // legs
    r.legs = g(root);
    el("rect", { x: -52, y: -150, width: 42, height: 150, rx: 18, fill: L.legs }, r.legs);
    el("rect", { x: 10, y: -150, width: 42, height: 150, rx: 18, fill: L.legs }, r.legs);
    el("rect", { x: -60, y: -14, width: 56, height: 18, rx: 9, fill: "#1B1F26" }, r.legs);
    el("rect", { x: 6, y: -14, width: 56, height: 18, rx: 9, fill: "#1B1F26" }, r.legs);
    // torso (pivot at hips 0,-140)
    r.torso = g(root); r.torsoPivot = "0 -140";
    el("path", { d: "M-78,-150 C-86,-260 -80,-340 -46,-372 L46,-372 C80,-340 86,-260 78,-150 Z", fill: L.body }, r.torso);
    if (L.apron) {
      el("path", { d: "M-52,-322 L52,-322 L60,-156 L-60,-156 Z", fill: L.apron }, r.torso);
      el("path", { d: "M-40,-322 L-20,-366 M40,-322 L20,-366", stroke: L.apron, "stroke-width": 8, fill: "none" }, r.torso);
      el("rect", { x: -40, y: -240, width: 80, height: 34, rx: 6, fill: "#000", opacity: 0.05 }, r.torso);
    }
    if (L.badge) el("rect", { x: 14, y: -300, width: 28, height: 18, rx: 3, fill: T.gold }, r.torso);
    if (L.collar) el("path", { d: "M-30,-372 L0,-340 L30,-372", stroke: T.paper, "stroke-width": 10, fill: "none" }, r.torso);
    // arms: pivots at shoulders (+-70,-350), elbow 110 below shoulder
    function arm(side) {
      const sx = side * 66, sy = -348;
      const a = { pivot: `${sx} ${sy}` };
      a.upper = g(r.torso);
      el("rect", { x: sx - 17, y: sy - 6, width: 34, height: 118, rx: 17, fill: L.body }, a.upper);
      a.fore = g(a.upper); a.forePivot = `${sx} ${sy + 104}`;
      el("rect", { x: sx - 15, y: sy + 96, width: 30, height: 104, rx: 15, fill: L.body }, a.fore);
      a.hand = g(a.fore); a.handPivot = `${sx} ${sy + 200}`;
      el("circle", { cx: sx, cy: sy + 206, r: 22, fill: skin }, a.hand);
      a.fingers = g(a.hand);
      for (let i = -1; i <= 1; i++) el("rect", { x: sx + i * 11 - 5, y: sy + 216, width: 10, height: 22, rx: 5, fill: skin }, a.fingers);
      return a;
    }
    r.armB = arm(-1); r.armF = arm(1);   // B = back arm (left of screen), F = front arm
    // head (pivot at neck 0,-372)
    r.head = g(r.torso); r.headPivot = "0 -372";
    el("rect", { x: -16, y: -400, width: 32, height: 34, fill: skin }, r.head);
    if (L.scarf) el("path", { d: "M-78,-470 C-80,-560 80,-560 78,-470 L70,-390 C40,-370 -40,-370 -70,-390 Z", fill: L.scarf }, r.head);
    el("ellipse", { cx: 0, cy: -462, rx: 62, ry: 70, fill: skin }, r.head);
    el("ellipse", { cx: 60, cy: -460, rx: 10, ry: 16, fill: L.flat ? skin : T.skinSh }, r.head);
    if (L.bun) { el("circle", { cx: -10, cy: -548, r: 28, fill: L.hair }, r.head); }
    if (L.hair && !L.cap && !L.scarf) el("path", { d: "M-64,-470 C-70,-540 60,-556 66,-478 C40,-500 -20,-510 -64,-470 Z", fill: L.hair }, r.head);
    if (L.cap) {
      el("path", { d: "M-66,-470 C-66,-548 66,-548 66,-470 Z", fill: T.gold }, r.head);
      el("rect", { x: 20, y: -482, width: 82, height: 16, rx: 8, fill: "#D9A52E" }, r.head);
      el("path", { d: "M-62,-466 C-56,-446 -40,-440 -30,-446", stroke: L.hair, "stroke-width": 10, fill: "none" }, r.head);
    }
    if (!L.flat) {
      r.face = g(r.head);
      r.brows = g(r.face);
      el("path", { d: "M-34,-490 L-12,-494", stroke: "#3A2B25", "stroke-width": 6, "stroke-linecap": "round" }, r.brows);
      el("path", { d: "M14,-494 L36,-490", stroke: "#3A2B25", "stroke-width": 6, "stroke-linecap": "round" }, r.brows);
      r.eyes = g(r.face); r.eyesPivot = "0 -468";
      r.pupils = g(r.eyes);
      el("ellipse", { cx: -22, cy: -468, rx: 7, ry: 9, fill: T.ink }, r.pupils);
      el("ellipse", { cx: 26, cy: -468, rx: 7, ry: 9, fill: T.ink }, r.pupils);
      if (L.glasses) {
        el("circle", { cx: -22, cy: -466, r: 18, fill: "none", stroke: T.ink, "stroke-width": 4 }, r.face);
        el("circle", { cx: 26, cy: -466, r: 18, fill: "none", stroke: T.ink, "stroke-width": 4 }, r.face);
        el("path", { d: "M-4,-468 L8,-468", stroke: T.ink, "stroke-width": 4 }, r.face);
      }
      r.mouth = {};
      r.mouth.n = el("path", { d: "M-14,-430 Q2,-426 18,-430", stroke: "#5A3A2E", "stroke-width": 6, fill: "none", "stroke-linecap": "round" }, r.face);
      r.mouth.smile = el("path", { d: "M-18,-434 Q2,-416 22,-434", stroke: "#5A3A2E", "stroke-width": 6, fill: "none", "stroke-linecap": "round", opacity: 0 }, r.face);
      r.mouth.worry = el("path", { d: "M-14,-424 Q2,-434 18,-424", stroke: "#5A3A2E", "stroke-width": 6, fill: "none", "stroke-linecap": "round", opacity: 0 }, r.face);
      r.mouth.open = el("ellipse", { cx: 2, cy: -428, rx: 11, ry: 8, fill: "#5A3A2E", opacity: 0 }, r.face);
    }
    return r;
  }

  /* ---- deterministic animation helpers (all add to a GSAP timeline at absolute times) ---- */
  const pivot = (tl, target, origin) => tl.set(target, { svgOrigin: origin }, 0);
  function prep(tl, r) {
    pivot(tl, r.torso, r.torsoPivot); pivot(tl, r.head, r.headPivot);
    [r.armB, r.armF].forEach(a => { pivot(tl, a.upper, a.pivot); pivot(tl, a.fore, a.forePivot); pivot(tl, a.hand, a.handPivot); });
    if (r.eyes) pivot(tl, r.eyes, r.eyesPivot);
  }
  function breathe(tl, r, t0, t1, amp) {  // 3.6 s breath cycle: torso + head bob
    amp = amp || 0.012;
    for (let t = t0; t < t1; t += 3.6) {
      tl.to(r.torso, { scaleY: 1 + amp, duration: 1.6, ease: "sine.inOut" }, t);
      tl.to(r.torso, { scaleY: 1, duration: 2.0, ease: "sine.inOut" }, t + 1.6);
    }
  }
  function blinks(tl, r, times) {
    if (!r.eyes) return;
    times.forEach(t => { tl.to(r.eyes, { scaleY: 0.1, duration: 0.06, ease: "power1.in" }, t); tl.to(r.eyes, { scaleY: 1, duration: 0.09, ease: "power1.out" }, t + 0.07); });
  }
  function mood(tl, r, m, t) {
    if (!r.mouth) return;
    ["n", "smile", "worry"].forEach(k => tl.set(r.mouth[k], { opacity: k === m ? 1 : 0 }, t));
  }
  /* talk: open/close the mouth on a fixed 0.11 s grid for the phrase duration (deterministic) */
  function talk(tl, r, t0, dur, base) {
    if (!r.mouth) return;
    const keep = base || "n";
    for (let t = t0, i = 0; t < t0 + dur - 0.08; t += 0.11, i++) {
      const open = (i % 3) !== 2;
      tl.set(r.mouth.open, { opacity: open ? 1 : 0, scaleY: open ? (0.6 + 0.4 * ((i * 7) % 5) / 4) : 1, svgOrigin: "2 -428" }, t);
      tl.set(r.mouth[keep], { opacity: open ? 0 : 1 }, t);
    }
    tl.set(r.mouth.open, { opacity: 0 }, t0 + dur); tl.set(r.mouth[keep], { opacity: 1 }, t0 + dur);
  }
  function look(tl, r, dx, t, d) { if (r.pupils) tl.to(r.pupils, { x: dx, duration: d || 0.25, ease: "power2.out" }, t); }

  window.Rig = { el, g, make, prep, breathe, blinks, mood, talk, look, NS };
})();
