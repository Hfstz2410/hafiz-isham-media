/* Ep 1 "Hands Itching" scene modules (v3). builder(layer, cue, tl) draws a scene and adds its shots to the
   master timeline at absolute times. Every move has a story job; nothing loops on its own. */
(function () {
  const { el, g } = Rig, T = TOKENS;
  const E = window.EPISODE = {};
  const MOTION = { reveal: "power3.out", camera: "sine.inOut", move: "power2.inOut", cut: "power3.inOut" };

  function shot(tl, cam, t, px, py, k, fx, fy, dur, ease) {
    if (!cam.__p) { cam.__p = { x: 0, y: 0, k: 1 }; (window.CAMS = window.CAMS || []).push(cam); }
    const v = { x: (fx ?? 540) - px * k, y: (fy ?? 960) - py * k, k };
    if (!dur) tl.set(cam.__p, v, t); else tl.to(cam.__p, Object.assign(v, { duration: dur, ease: ease || MOTION.camera }), t);
  }
  function txt(p, x, y, s, o) {
    o = Object.assign({ size: 40, fill: T.paper, font: "Manrope", weight: 700, anchor: "start", ls: 0 }, o);
    const e = el("text", { x, y, "font-family": o.font, "font-weight": o.weight, "font-size": o.size, fill: o.fill, "text-anchor": o.anchor, "letter-spacing": o.ls }, p);
    e.textContent = s; return e;
  }
  function softGroup(p, f) { const s = g(p); s.setAttribute("filter", `url(#${f || "soft"})`); return s; }
  function queueBacks(p, list) {     // foreground customers, seen from behind (soft = depth)
    const q = softGroup(p);
    list.forEach(([x, y, s, c]) => {
      el("ellipse", { cx: x, cy: y, rx: 58 * s, ry: 66 * s, fill: c }, q);
      el("path", { d: `M${x - 150 * s},${y + 520 * s} C${x - 150 * s},${y + 150 * s} ${x - 90 * s},${y + 84 * s} ${x},${y + 84 * s} C${x + 90 * s},${y + 84 * s} ${x + 150 * s},${y + 150 * s} ${x + 150 * s},${y + 520 * s} Z`, fill: c }, q);
    });
    return q;
  }

  /* ================= HOOK ================= */
  E.hook = (layer, cue, tl) => {
    (window.SERIES_DARK = window.SERIES_DARK || []).push([cue.start, cue.end]);
    const t0 = cue.start, P = cue.phrases, cam = g(layer), S = Sets.bar(cam);
    const amir = Rig.make(S.mid, "amir", { x: 420, y: 1520, s: 1.25 });
    const hana = Rig.make(S.mid, "hana", { x: 1150, y: 1530, s: 1.2, flip: true });
    [amir, hana].forEach(r => Rig.prep(tl, r));
    queueBacks(S.front, [[-120, 1440, 1.25, "#95A1AE"], [60, 1500, 1.35, "#8794A3"], [300, 1600, 1.55, "#7A8796"], [560, 1660, 1.5, "#8C99A7"]]);
    // tickets on the rail: 4 already there, 8 print in -> 12
    const tk = [];
    for (let i = 0; i < 12; i++) { const t = Sets.ticket(S.tickets, 104 + i * 44, 700, i + 1, ((i * 37) % 11) - 5); tk.push(t); if (i >= 4) tl.set(t, { autoAlpha: 0 }, 0); }
    // order counter (coordinated graphic): label + number that counts with each new ticket
    const ctr = g(S.back); el("rect", { x: 150, y: 820, width: 240, height: 150, rx: 14, fill: T.ink, opacity: 0.92 }, ctr);
    txt(ctr, 178, 868, "ORDERS", { size: 26, ls: "0.16em", fill: "#AEB8C4", weight: 800 });
    const nums = []; for (let n = 4; n <= 12; n++) { const e = txt(ctr, 176, 952, String(n), { font: "Sora", weight: 800, size: 78, fill: n === 12 ? T.gold : T.paper }); nums.push(e); tl.set(e, { autoAlpha: n === 4 ? 1 : 0 }, 0); }
    // starting poses: Amir's front hand hovers over the portafilter handle
    Rig.armTo(tl, amir.armF, -31, -12, -8, 0); Rig.armTo(tl, amir.armB, 6, 4, 0, 0);
    Rig.mood(tl, amir, "worry", 0); Rig.brow(tl, amir, -3, 0, 0.01); Rig.look(tl, amir, 5, 0, 0.01, 3);
    Rig.armTo(tl, hana.armF, -38, -52, -10, 0); Rig.armTo(tl, hana.armB, -15, -30, 0, 0);
    Rig.breathe(tl, amir, t0, cue.end); Rig.breathe(tl, hana, t0 + 0.9, cue.end);
    Rig.blinks(tl, hana, [t0 + 2.3]); Rig.blinks(tl, amir, [t0 + 1.2]);
    tl.to(S.machine.steam.children, { strokeDashoffset: -240, duration: cue.end - t0, ease: "none" }, t0);
    for (let t = t0, i = 0; t < cue.end; t += 0.16, i++) tl.to(S.machine.needle, { rotation: i % 2 ? 4 : -3, svgOrigin: "770 1020", duration: 0.16, ease: "sine.inOut" }, t);

    const tB = P[1].start + 0.3, tC = P[2].start - 0.1, reach = P[2].start + 0.3, stop = P[2].end - 0.45;
    // itch: finger flicks + tiny wrist tremor while hovering (fixed grid)
    for (let t = t0 + 0.15, i = 0; t < reach - 0.3; t += 0.1, i++) {
      tl.to(amir.armF.fingers, { rotation: i % 2 ? 7 : -5, duration: 0.08, ease: "sine.inOut" }, t);
      tl.to(amir.armF.wrist, { rotation: -8 + (i % 3) * 2, duration: 0.1, ease: "sine.inOut" }, t);
    }
    // Shot A: extreme close-up, hand over the handle
    shot(tl, cam, t0, 660, 1100, 2.3, 540, 820);
    shot(tl, cam, t0 + 0.01, 660, 1100, 2.5, 540, 820, tB - t0, MOTION.camera);
    // Shot B: medium, rail fills while Hana works; customers in the foreground
    shot(tl, cam, tB, 650, 960, 0.96, 540, 960);
    shot(tl, cam, tB + 0.01, 650, 960, 1.0, 540, 960, tC - tB, MOTION.camera);
    const per = (tC - tB - 0.35) / 8;
    for (let i = 4; i < 12; i++) {
      const at = tB + 0.1 + (i - 4) * per;
      tl.fromTo(tk[i], { y: -36, autoAlpha: 0 }, { y: 0, autoAlpha: 1, duration: 0.24, ease: MOTION.reveal, immediateRender: false }, at);
      tl.set(nums[i - 4], { autoAlpha: 0 }, at); tl.set(nums[i - 3], { autoAlpha: 1 }, at);
      tl.fromTo(S.printer.paper, { y: 30 }, { y: 0, duration: 0.2, ease: MOTION.reveal, immediateRender: false }, at - 0.05);
    }
    tl.fromTo(nums[8], { scale: 1.25, svgOrigin: "220 930" }, { scale: 1, duration: 0.3, ease: MOTION.reveal, immediateRender: false }, tB + 0.1 + 7 * per);
    Rig.look(tl, hana, 6, P[1].end - 0.4); Rig.brow(tl, hana, 3, P[1].end - 0.35); Rig.mood(tl, hana, "worry", P[1].end - 0.3);
    // Shot C: closer on Amir; eyes flick to the queue, anticipation, reach, hesitation hold
    shot(tl, cam, tC, 470, 880, 1.45, 520, 820);
    shot(tl, cam, tC + 0.01, 470, 880, 1.62, 520, 820, cue.end - tC - 0.15, "sine.in");
    Rig.look(tl, amir, -6, tC + 0.05, 0.15, 2); Rig.look(tl, amir, 6, reach - 0.25, 0.15, 3);
    Rig.armTo(tl, amir.armF, -22, -24, -4, reach - 0.28, 0.22, "power2.in");        // anticipation: draw back
    Rig.armTo(tl, amir.armF, -34, -2, -8, reach, 0.36, "power3.out");               // reach
    tl.to(amir.torso, { rotation: -3, duration: 0.36, ease: "power3.out" }, reach);
    Rig.armTo(tl, amir.armF, -27, -14, 6, stop, 0.2, "power2.out");                  // stops short, hesitates
    tl.to(amir.armF.fingers, { scaleY: 0.55, duration: 0.15 }, stop);
    tl.to(amir.torso, { rotation: -1, duration: 0.4, ease: MOTION.move }, stop);
    Rig.blinks(tl, amir, [stop + 0.12]); Rig.brow(tl, amir, -5, stop);
  };

  /* ================= RECAP (Monday flashback) ================= */
  E.recap = (layer, cue, tl) => {
    (window.SERIES_DARK = window.SERIES_DARK || []).push([cue.start, cue.end]);
    const t0 = cue.start, P = cue.phrases, cam = g(layer), S = Sets.seating(cam);
    const amir = Rig.make(S.mid, "amir", { x: 300, y: 1640, s: 1.3 });
    const lim = Rig.make(S.mid, "mr_lim", { x: 1260, y: 1660, s: 1.38, flip: true });
    [amir, lim].forEach(r => Rig.prep(tl, r));
    Rig.mood(tl, amir, "worry", 0); Rig.look(tl, amir, 6, 0, 0.01); Rig.look(tl, lim, 5, 0, 0.01);
    Rig.armTo(tl, amir.armB, 4, 6, 0, 0); Rig.armTo(tl, amir.armF, -4, -6, 0, 0);
    Rig.armTo(tl, lim.armB, 4, 10, 0, 0); Rig.armTo(tl, lim.armF, -2, -8, 0, 0);
    Rig.mood(tl, lim, "firm", 0);
    // over-the-shoulder depth layer: Amir himself, big and soft in the foreground
    const otsLayer = softGroup(S.front, "softer");
    const ots = Rig.make(otsLayer, "amir", { x: 250, y: 2520, s: 2.4 });
    tl.set(otsLayer, { autoAlpha: 0 }, 0);
    // flashback grade: brief flash, warm tint, light vignette, MONDAY marker
    tl.set("#flash", { opacity: 0 }, 0); tl.set("#tint", { opacity: 0 }, 0); tl.set("#vignette", { opacity: 0 }, 0);
    tl.fromTo("#flash", { opacity: 0.85 }, { opacity: 0, duration: 0.4, ease: "power2.out", immediateRender: false }, t0);
    tl.set("#tint", { opacity: 0.18 }, t0); tl.set("#vignette", { opacity: 1 }, t0);
    tl.set("#tint", { opacity: 0 }, cue.end); tl.set("#vignette", { opacity: 0 }, cue.end);
    const mark = g(layer);
    txt(mark, 540, 340, "MONDAY", { font: "Sora", weight: 800, size: 46, ls: "0.22em", anchor: "middle", fill: T.ink });
    el("rect", { x: 470, y: 362, width: 140, height: 3, fill: T.gold }, mark);
    tl.fromTo(mark, { y: 14, autoAlpha: 0 }, { y: 0, autoAlpha: 1, duration: 0.45, ease: MOTION.reveal, immediateRender: false }, t0 + 0.2);
    tl.set(mark, { autoAlpha: 0 }, 0);
    Rig.breathe(tl, amir, t0, cue.end); Rig.breathe(tl, lim, t0 + 1.2, cue.end, 0.008);
    Rig.blinks(tl, amir, [t0 + 1.5]); Rig.blinks(tl, lim, [P[1].start - 0.35, P[2].start + 0.9]);

    // Shot D: two-shot; Mr. Lim walks in and plants himself
    const tE = P[1].start - 0.15, walkEnd = t0 + 2.0;
    shot(tl, cam, t0, 760, 1150, 0.86, 540, 1010);
    shot(tl, cam, t0 + 0.01, 760, 1150, 0.92, 540, 1010, tE - t0, MOTION.camera);
    Rig.walk(tl, lim, t0 + 0.15, walkEnd, -500);
    Rig.look(tl, amir, 5, walkEnd - 0.4); Rig.nod(tl, lim, walkEnd + 0.1, -3);
    // Shot E: over-the-shoulder, Mr. Lim at medium size
    tl.set(otsLayer, { autoAlpha: 1 }, tE); tl.set(amir.root, { autoAlpha: 0 }, tE);
    shot(tl, cam, tE, 760, 1040, 1.3, 650, 900);
    Rig.talk(tl, lim, P[1].start, P[1].end - P[1].start, "firm");
    Rig.armTo(tl, lim.armF, -16, -48, -10, P[1].start + 0.1, 0.45, MOTION.move);     // hand comes up, explaining
    // Shot F: medium close-up on the statement, slow push in
    const tF = P[2].start - 0.12, lead = P[2].words.find(w => w[0].toLowerCase().startsWith("leader"));
    tl.set(otsLayer, { autoAlpha: 0 }, tF);
    shot(tl, cam, tF, 760, 860, 1.75, 560, 820);
    shot(tl, cam, tF + 0.01, 760, 860, 1.98, 560, 820, P[2].end - tF + 0.2, MOTION.camera);
    Rig.talk(tl, lim, P[2].start, P[2].end - P[2].start, "firm");
    Rig.armTo(tl, lim.armF, -34, -70, -20, lead[1] - 0.25, 0.4, MOTION.reveal);      // open palm on "leader"
    Rig.brow(tl, lim, 6, lead[1] - 0.1); tl.to(lim.head, { rotation: -4, duration: 0.3, ease: MOTION.move }, lead[1] - 0.1);
    Rig.brow(tl, lim, 0, P[2].end + 0.2, 0.4); Rig.mood(tl, lim, "n", P[2].end + 0.2);
    // Shot G: Amir's reaction in the pause
    const tG = P[2].end + 0.22;
    tl.set(amir.root, { autoAlpha: 1 }, tG); tl.set(lim.root, { autoAlpha: 0 }, tG);
    shot(tl, cam, tG, 300, 870, 2.0, 540, 840);
    shot(tl, cam, tG + 0.01, 300, 870, 2.1, 540, 840, cue.end - tG, MOTION.camera);
    tl.to(amir.pupils, { y: 6, duration: 0.3 }, tG + 0.15); Rig.blinks(tl, amir, [tG + 0.25]);
    tl.to(amir.head, { rotation: 3, duration: 0.35, ease: MOTION.move }, tG + 0.2); Rig.brow(tl, amir, -4, tG + 0.2);
  };

  /* ================= HANDOVER (delegation) ================= */
  E.handover = (layer, cue, tl) => {
    (window.SERIES_DARK = window.SERIES_DARK || []).push([cue.start, cue.end]);
    const t0 = cue.start, P = cue.phrases, cam = g(layer), S = Sets.bar(cam);
    tl.set(S.machine.g, { x: 330 }, 0);
    const amir = Rig.make(S.mid, "amir", { x: 470, y: 1520, s: 1.22 });
    const hana = Rig.make(S.mid, "hana", { x: 860, y: 1530, s: 1.18, flip: true });
    [amir, hana].forEach(r => Rig.prep(tl, r));
    const tA = Sets.ticket(amir.armF.fingers, 58, -280, 7, -12);
    const tH = Sets.ticket(hana.armF.fingers, 58, -280, 7, -12); tl.set(tH, { autoAlpha: 0 }, 0);
    Rig.armTo(tl, hana.armB, -30, -50, 0, 0); Rig.armTo(tl, hana.armF, -4, -6, 0, 0);
    Rig.armTo(tl, amir.armF, -6, -10, 0, 0);
    Rig.look(tl, hana, 2, 0, 0.01); Rig.look(tl, amir, 6, 0, 0.01);
    Rig.breathe(tl, amir, t0, cue.end); Rig.breathe(tl, hana, t0 + 0.8, cue.end);
    shot(tl, cam, t0, 680, 900, 1.12, 540, 900);
    shot(tl, cam, t0 + 0.01, 680, 900, 1.22, 540, 900, cue.end - t0, MOTION.camera);
    const say1 = P[1] ? P[1].start : t0 + 1.5, say2 = P[2] ? P[2].start : t0 + 3;
    // Amir turns to Hana and offers the ticket (shoulder -> elbow -> wrist)
    Rig.armTo(tl, amir.armF, -64, -30, -14, say1 - 0.35, 0.5, MOTION.move);
    Rig.talk(tl, amir, say1, (P[1] ? P[1].end : say1 + 1.2) - say1, "smile");
    // Hana looks up from the machine, makes eye contact, takes it
    Rig.look(tl, hana, 7, say1 - 0.1); Rig.brow(tl, hana, 4, say1); tl.to(hana.head, { rotation: 4, duration: 0.3 }, say1);
    Rig.armTo(tl, hana.armF, -58, -36, -14, say1 + 0.5, 0.45, MOTION.move);
    tl.set(tA, { autoAlpha: 0 }, say1 + 0.95); tl.set(tH, { autoAlpha: 1 }, say1 + 0.95);
    Rig.armTo(tl, amir.armF, -10, -40, 0, say1 + 1.0, 0.45, MOTION.move);
    Rig.armTo(tl, hana.armF, -30, -70, -10, say1 + 1.05, 0.45, MOTION.move);
    Rig.mood(tl, hana, "smile", say1 + 1.2); Rig.nod(tl, hana, say1 + 1.3, -5);
    Rig.talk(tl, amir, say2, (P[2] ? P[2].end : say2 + 2) - say2, "smile");
    Rig.armTo(tl, amir.armB, -40, -60, 0, say2 + 0.2, 0.45, MOTION.move);           // points along the order rail
  };

  /* ================= QUOTE (editorial revelation) ================= */
  E.quote = (layer, cue, tl) => {
    const t0 = cue.start, P = cue.phrases;
    el("rect", { width: 1080, height: 1920, fill: T.ink }, layer);
    el("rect", { width: 1080, height: 1920, filter: "url(#paper)" }, layer);
    // attribution first (metadata level)
    const att = g(layer);
    txt(att, 84, 420, "JACK WELCH", { font: "Sora", weight: 800, size: 40, ls: "0.14em", fill: T.gold });
    txt(att, 84, 470, "Former CEO, General Electric · Winning (2005), with Suzy Welch", { size: 28, weight: 600, fill: "#AEB8C4" });
    el("rect", { x: 84, y: 500, width: 80, height: 3, fill: T.gold }, att);
    tl.fromTo(att, { y: 16, autoAlpha: 0 }, { y: 0, autoAlpha: 1, duration: 0.5, ease: "power3.out", immediateRender: false }, t0 + 0.3);
    tl.set(att, { autoAlpha: 0 }, 0);
    // phrases in a typographic hierarchy, each revealed through a mask on its own spoken cue
    const lines = [
      { s: "When you become a leader,", y: 640, size: 58, font: "Manrope", w: 700, fill: T.warm, at: P[1] },
      { s: "success is all about", y: 720, size: 58, font: "Manrope", w: 700, fill: T.warm, at: P[2] },
      { s: "GROWING", y: 900, size: 150, font: "Sora", w: 800, fill: T.paper, at: P[3] },
      { s: "OTHERS.", y: 1050, size: 150, font: "Sora", w: 800, fill: T.gold, at: P[3], d: 0.18 }
    ];
    const defs = document.querySelector("#stage defs");
    lines.forEach((L, i) => {
      const id = "qclip" + i, cp = el("clipPath", { id }, defs);
      const r = el("rect", { x: 84, y: L.y - L.size, width: 0, height: L.size * 1.3 }, cp);
      const t = txt(layer, 84, L.y, L.s, { font: L.font, weight: L.w, size: L.size, fill: L.fill, ls: L.font === "Sora" ? "-0.01em" : 0 });
      t.setAttribute("clip-path", `url(#${id})`);
      const at = (L.at ? L.at.start : t0 + 2 + i) + (L.d || 0) - 0.05;
      tl.set(r, { attr: { width: 0 } }, 0);
      tl.to(r, { attr: { width: 960 }, duration: L.font === "Sora" ? 0.6 : 0.7, ease: "power3.out" }, at);
      tl.fromTo(t, { y: 10 }, { y: 0, duration: 0.6, ease: "power3.out", immediateRender: false }, at);
    });
    // staircase = the brand mark as a place people climb
    const st = g(layer), base = 1780;
    const steps = [[150, base - 160, 780, 160, "#3A4A60"], [330, base - 300, 600, 140, "#4A5D78"], [510, base - 440, 420, 140, "#5D7391"]];
    steps.forEach(([x, y, w, h, c], i) => { const b = el("rect", { x, y, width: w, height: h, rx: 8, fill: c }, st);
      tl.fromTo(b, { y: 40, autoAlpha: 0 }, { y: 0, autoAlpha: 1, duration: 0.5, ease: "power3.out", immediateRender: false }, t0 + 0.5 + i * 0.1); tl.set(b, { autoAlpha: 0 }, 0); });
    const dot = el("circle", { cx: 880, cy: base - 500, r: 30, fill: T.gold }, st);
    tl.set(dot, { autoAlpha: 0 }, 0);
    const am = Rig.make(st, "amir", { x: 240, y: base - 160, s: 0.44 });
    const dan = Rig.make(st, "daniel", { x: 410, y: base - 160, s: 0.4 });
    const han = Rig.make(st, "hana", { x: 580, y: base - 300, s: 0.4 });
    [am, dan, han].forEach(r => { Rig.prep(tl, r); tl.set(r.root, { autoAlpha: 0 }, 0); tl.set(r.root, { autoAlpha: 1 }, t0 + 0.9); });
    Rig.mood(tl, am, "smile", 0); Rig.mood(tl, dan, "n", 0); Rig.mood(tl, han, "n", 0);
    // after "growing others": Amir lifts a hand toward them, Daniel and Hana each climb one step, gold dot appears
    const go = P[3] ? P[3].end : t0 + 9;
    Rig.armTo(tl, am.armF, -120, -20, 0, go - 0.6, 0.5, MOTION.move);
    tl.to(dan.root, { x: 210, y: -140, duration: 0.7, ease: MOTION.move }, go - 0.3);
    tl.to(han.root, { x: 220, y: -140, duration: 0.7, ease: MOTION.move }, go - 0.1);
    Rig.mood(tl, dan, "smile", go + 0.3); Rig.mood(tl, han, "smile", go + 0.5);
    tl.fromTo(dot, { scale: 0.6, autoAlpha: 0, svgOrigin: `880 ${base - 500}` }, { scale: 1, autoAlpha: 1, duration: 0.45, ease: "power3.out", immediateRender: false }, go + 0.4);
    tl.set("#series", { autoAlpha: 0 }, t0); tl.set("#series", { autoAlpha: 1 }, cue.end);
  };

  /* ================= OUTRO ================= */
  E.outro = (layer, cue, tl) => {
    const t0 = cue.start;
    el("rect", { width: 1080, height: 1920, fill: T.ink }, layer);
    el("rect", { width: 1080, height: 1920, filter: "url(#paper)" }, layer);
    tl.set("#series", { autoAlpha: 1 }, 0); tl.set("#series", { autoAlpha: 0 }, t0);
    // signature: steps build bottom-up, then the gold circle settles on top (no bounce)
    const logo = g(layer), cx = 540;
    [[760, 300, "#4A5868"], [690, 220, "#5A6B82"], [620, 140, "#6E7F96"]].forEach(([y, w, c], i) => {
      const clip = el("clipPath", { id: "oc" + i }, document.querySelector("#stage defs"));
      const r = el("rect", { x: cx - w / 2, y: y + 56, width: w, height: 0 }, clip);
      const b = el("rect", { x: cx - w / 2, y, width: w, height: 56, rx: 8, fill: c, "clip-path": `url(#oc${i})` }, logo);
      tl.set(r, { attr: { y: y + 56, height: 0 } }, 0);
      tl.to(r, { attr: { y, height: 56 }, duration: 0.38, ease: "power3.out" }, t0 + 0.15 + i * 0.12);
    });
    const dot = el("circle", { cx, cy: 570, r: 30, fill: T.gold }, logo);
    tl.fromTo(dot, { y: -24, autoAlpha: 0 }, { y: 0, autoAlpha: 1, duration: 0.5, ease: "power3.out", immediateRender: false }, t0 + 0.6);
    tl.set(dot, { autoAlpha: 0 }, 0);
    const a = txt(layer, cx, 980, "FOLLOW THE SERIES", { font: "Sora", weight: 800, size: 78, anchor: "middle", ls: "0.02em" });
    const b = txt(layer, cx, 1062, "Get the ebook — link in bio", { size: 44, weight: 700, anchor: "middle", fill: T.gold });
    const c = txt(layer, cx, 1130, "@hafiz.isham", { size: 30, weight: 600, anchor: "middle", fill: "#AEB8C4" });
    [a, b, c].forEach((e, i) => { tl.set(e, { autoAlpha: 0 }, 0); tl.fromTo(e, { y: 14, autoAlpha: 0 }, { y: 0, autoAlpha: 1, duration: 0.45, ease: "power3.out", immediateRender: false }, t0 + 0.85 + i * 0.1); });
  };
})();
