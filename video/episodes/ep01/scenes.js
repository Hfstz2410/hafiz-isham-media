/* Ep 1 "Hands Itching" scene modules. Each builder(layer, cue, tl) draws its set and adds its shots to the
   master timeline at absolute times (cue.start ... cue.end). Only story-driven motion; no idle randomness. */
(function () {
  const { el, g } = Rig, T = TOKENS;
  const E = window.EPISODE = {};

  /* camera: frame world point (px,py) at screen (fx,fy) with zoom k. dur 0 = hard cut. */
  function shot(tl, cam, t, px, py, k, fx, fy, dur, ease) {
    if (!cam.__p) { cam.__p = { x: 0, y: 0, k: 1 }; (window.CAMS = window.CAMS || []).push(cam); }
    const v = { x: (fx ?? 540) - px * k, y: (fy ?? 960) - py * k, k };
    if (!dur) tl.set(cam.__p, v, t); else tl.to(cam.__p, Object.assign(v, { duration: dur, ease: ease || "sine.inOut" }), t);
  }
  function text(p, x, y, s, size, fill, family, weight, anchor, style) {
    const e = el("text", { x, y, "font-family": family || "Archivo", "font-weight": weight || 800, "font-size": size, fill,
      "text-anchor": anchor || "middle", "font-style": style || "normal" }, p);
    e.textContent = s; return e;
  }
  function pill(p, x, y, s, bg, fg, size) {
    const grp = g(p), w = s.length * size * 0.62 + 56;
    el("rect", { x: x - w / 2, y, width: w, height: size + 34, rx: (size + 34) / 2, fill: bg }, grp);
    text(grp, x, y + size + 6, s, size, fg); return grp;
  }
  const arm = (tl, a, up, fore, t, d, ease) => {
    tl.to(a.upper, { rotation: up, duration: d || 0.35, ease: ease || "power3.out" }, t);
    tl.to(a.fore, { rotation: fore, duration: d || 0.35, ease: ease || "power3.out" }, t);
  };

  /* ---------------- HOOK ---------------- */
  E.hook = (layer, cue, tl) => {
    const t0 = cue.start, P = cue.phrases, cam = g(layer), S = Sets.bar(cam);
    const amir = Rig.make(S.mid, "amir", { x: 470, y: 1470, s: 1.12 });
    const hana = Rig.make(S.mid, "hana", { x: 1110, y: 1480, s: 1.05, flip: true });
    [amir, hana].forEach(r => Rig.prep(tl, r));
    // queue: big soft customer backs in the foreground
    for (const [x, s] of [[60, 1.5], [250, 1.35]]) {
      const c = g(S.front); c.setAttribute("filter", "url(#soft)");
      el("ellipse", { cx: x, cy: 1500, rx: 64 * s, ry: 72 * s, fill: "#7E8B9A" }, c);
      el("path", { d: `M${x - 150 * s},1920 C${x - 150 * s},1640 ${x - 90 * s},1580 ${x},1580 C${x + 90 * s},1580 ${x + 150 * s},1640 ${x + 150 * s},1920 Z`, fill: "#8C99A8" }, c);
    }
    // tickets: 4 on the rail at start, 8 more print in during the medium shot -> 12
    const tk = [];
    for (let i = 0; i < 12; i++) {
      const tt = Sets.ticket(S.tickets, 110 + i * 40, 698, i + 1, ((i * 37) % 11) - 5);
      tk.push(tt); if (i >= 4) tl.set(tt, { autoAlpha: 0 }, 0);
    }
    const badge = pill(S.back, 340, 820, "12 ORDERS", T.gold, T.ink, 34); tl.set(badge, { autoAlpha: 0 }, 0);
    // starting poses
    tl.set(amir.armF.upper, { rotation: -70 }, 0); tl.set(amir.armF.fore, { rotation: -30 }, 0);
    tl.set(amir.armB.upper, { rotation: 8 }, 0);
    Rig.mood(tl, amir, "worry", 0); Rig.look(tl, amir, 6, 0, 0.01);
    tl.set(hana.armF.upper, { rotation: -45 }, 0); tl.set(hana.armF.fore, { rotation: -60 }, 0);
    Rig.breathe(tl, amir, t0, cue.end); Rig.breathe(tl, hana, t0 + 0.8, cue.end);
    Rig.blinks(tl, amir, [t0 + 1.1, t0 + 3.7]); Rig.blinks(tl, hana, [t0 + 2.2]);
    // itch: fingers flick on a fixed grid while hovering (stops when he reaches)
    const reach = P[2].start + 0.25;
    for (let t = t0 + 0.2, i = 0; t < reach; t += 0.09, i++)
      tl.to(amir.armF.fingers, { rotation: i % 2 ? 10 : -6, svgOrigin: amir.armF.handPivot, duration: 0.07, ease: "sine.inOut" }, t);
    tl.to(S.steam, { y: -30, autoAlpha: 0.2, duration: 2.4, ease: "sine.inOut", repeat: 1, yoyo: true }, t0);

    // Shot A: extreme close-up on the hovering hand
    const tA = t0, tB = P[1].start + 0.35, tC = P[2].start - 0.08;
    shot(tl, cam, tA, 760, 1110, 2.5, 540, 820);
    shot(tl, cam, tA + 0.01, 760, 1110, 2.7, 540, 820, tB - tA - 0.01, "sine.inOut");
    // Shot B: medium two-shot, the rail fills up, Hana clocks it
    shot(tl, cam, tB, 640, 980, 0.86, 540, 900);
    shot(tl, cam, tB + 0.01, 640, 980, 0.9, 540, 900, tC - tB, "sine.inOut");
    const per = (tC - tB - 0.5) / 8;
    for (let i = 4; i < 12; i++) tl.fromTo(tk[i], { y: -40, autoAlpha: 0 }, { y: 0, autoAlpha: 1, duration: 0.22, ease: "power3.out" }, tB + 0.15 + (i - 4) * per);
    tl.fromTo(badge, { scale: 0.85, autoAlpha: 0, svgOrigin: "340 840" }, { scale: 1, autoAlpha: 1, duration: 0.3, ease: "back.out(2)" }, tC - 0.45);
    Rig.look(tl, hana, 7, P[1].end - 0.2); Rig.mood(tl, hana, "worry", P[1].end - 0.1);
    // Shot C: push in on Amir; anticipation, reach, stop short
    shot(tl, cam, tC, 600, 1010, 1.35, 520, 980);
    shot(tl, cam, tC + 0.01, 600, 1010, 1.55, 520, 980, cue.end - tC - 0.2, "sine.in");
    arm(tl, amir.armF, -52, -10, reach - 0.25, 0.22, "power2.in");          // pull back
    arm(tl, amir.armF, -84, -20, reach, 0.38, "power3.out");                  // reach
    tl.to(amir.torso, { rotation: 4, duration: 0.38, ease: "power3.out" }, reach);
    const stop = P[2].end - 0.35;
    arm(tl, amir.armF, -78, -26, stop, 0.18, "power2.out");                   // stops short
    tl.to(amir.armF.fingers, { scaleY: 0.6, svgOrigin: amir.armF.handPivot, duration: 0.15 }, stop);
    Rig.look(tl, amir, 2, stop); Rig.blinks(tl, amir, [stop + 0.1]);
  };

  /* ---------------- RECAP (Monday flashback) ---------------- */
  E.recap = (layer, cue, tl) => {
    const t0 = cue.start, P = cue.phrases, cam = g(layer), S = Sets.seating(cam);
    const amir = Rig.make(S.mid, "amir", { x: 340, y: 1580, s: 1.1 });
    const lim = Rig.make(S.mid, "mr_lim", { x: 1250, y: 1600, s: 1.14, flip: true });
    [amir, lim].forEach(r => Rig.prep(tl, r));
    Rig.mood(tl, amir, "worry", 0); Rig.look(tl, amir, 7, 0, 0.01); Rig.look(tl, lim, 6, 0, 0.01);
    tl.set(amir.armB.upper, { rotation: 6 }, 0); tl.set(amir.armF.upper, { rotation: -6 }, 0);
    // over-the-shoulder foreground: Amir's shoulder and head, soft
    const ots = g(S.front); ots.setAttribute("filter", "url(#soft)");
    el("path", { d: "M80,1920 C80,1560 180,1420 380,1400 C520,1390 600,1500 620,1920 Z", fill: T.ink }, ots);
    el("ellipse", { cx: 360, cy: 1210, rx: 150, ry: 170, fill: T.skinSh }, ots);
    el("path", { d: "M210,1200 C200,1020 520,1000 520,1180 C430,1100 300,1110 210,1200 Z", fill: T.hair }, ots);
    tl.set(ots, { autoAlpha: 0 }, 0);
    // flashback look: flash, warm tint, vignette, MONDAY stamp
    tl.set("#flash", { opacity: 0 }, 0);
    tl.fromTo("#flash", { opacity: 0.9 }, { opacity: 0, duration: 0.35, ease: "power2.out", immediateRender: false }, t0);
    tl.set("#tint", { opacity: 0 }, 0); tl.set("#vignette", { opacity: 0 }, 0);
    tl.set("#tint", { opacity: 0.32 }, t0); tl.set("#vignette", { opacity: 1 }, t0);
    tl.set("#tint", { opacity: 0 }, cue.end); tl.set("#vignette", { opacity: 0 }, cue.end);
    const stamp = pill(layer, 540, 210, "MONDAY", T.slate, T.paper, 44);
    tl.fromTo(stamp, { scale: 1.4, autoAlpha: 0, svgOrigin: "540 250" }, { scale: 1, autoAlpha: 1, duration: 0.3, ease: "power3.out" }, t0 + 0.15);
    Rig.breathe(tl, amir, t0, cue.end); Rig.breathe(tl, lim, t0 + 1, cue.end, 0.01);
    Rig.blinks(tl, amir, [t0 + 1.4, P[2].end + 0.2]); Rig.blinks(tl, lim, [P[1].start - 0.3]);

    // Shot D: two-shot, Mr. Lim walks in and stops (anticipation + settle)
    const tE = P[1].start - 0.12, walkEnd = t0 + 1.9;
    shot(tl, cam, t0, 700, 1180, 0.82, 540, 1000);
    shot(tl, cam, t0 + 0.01, 700, 1180, 0.88, 540, 1000, tE - t0, "sine.inOut");
    tl.to(lim.root, { x: 790 - 1250, duration: walkEnd - t0 - 0.2, ease: "power2.out" }, t0 + 0.2);
    for (let t = t0 + 0.2, i = 0; t < walkEnd - 0.3; t += 0.22, i++) tl.to(lim.root, { y: i % 2 ? 0 : -10, duration: 0.11, ease: "sine.inOut" }, t);
    tl.to(lim.root, { y: 0, duration: 0.15 }, walkEnd - 0.25);
    Rig.look(tl, amir, 4, walkEnd - 0.4); Rig.look(tl, amir, 0, P[0].end - 0.2);
    // Shot E: over-the-shoulder on Mr. Lim
    tl.set(ots, { autoAlpha: 1 }, tE); tl.set(amir.root, { autoAlpha: 0 }, tE);
    shot(tl, cam, tE, 790, 1010, 1.5, 690, 900);
    shot(tl, cam, tE + 0.01, 790, 1010, 1.6, 690, 900, P[2].end - tE, "sine.inOut");
    Rig.talk(tl, lim, P[1].start, P[1].end - P[1].start);
    Rig.talk(tl, lim, P[2].start, P[2].end - P[2].start);
    const lead = P[2].end - 0.55;   // open-palm gesture on "leader"
    arm(tl, lim.armF, -38, -70, lead - 0.15, 0.4, "power3.out");
    tl.to(lim.head, { rotation: -4, duration: 0.3, ease: "power2.out" }, lead);
    tl.set(ots, { autoAlpha: 0 }, P[2].end + 0.12); tl.set(amir.root, { autoAlpha: 1 }, P[2].end + 0.12);
    // Shot F: Amir's reaction close-up in the pause
    shot(tl, cam, P[2].end + 0.12, 340, 1070, 2.1, 540, 880);
    shot(tl, cam, P[2].end + 0.13, 340, 1070, 2.2, 540, 880, cue.end - P[2].end, "sine.inOut");
    tl.to(amir.pupils, { y: 6, duration: 0.3 }, P[2].end + 0.3);
    Rig.mood(tl, amir, "n", P[2].end + 0.45);
  };

  /* ---------------- HANDOVER (cafe dialogue) ---------------- */
  E.handover = (layer, cue, tl) => {
    const t0 = cue.start, P = cue.phrases, cam = g(layer), S = Sets.bar(cam);
    const amir = Rig.make(S.mid, "amir", { x: 520, y: 1470, s: 1.12 });
    const hana = Rig.make(S.mid, "hana", { x: 930, y: 1480, s: 1.06, flip: true });
    [amir, hana].forEach(r => Rig.prep(tl, r));
    tl.set(S.machine, { x: 260 }, 0);
    const tick = Sets.ticket(amir.armF.hand, 470 * 0 + 66, -348 + 230, 7, 8);
    tl.set(amir.armF.upper, { rotation: 0 }, 0);
    tl.set(hana.armB.upper, { rotation: 40 }, 0); tl.set(hana.armB.fore, { rotation: 50 }, 0);
    Rig.look(tl, hana, 7, 0, 0.01); Rig.look(tl, amir, 6, 0, 0.01);
    shot(tl, cam, t0, 720, 1000, 0.95, 540, 940);
    shot(tl, cam, t0 + 0.01, 720, 1000, 1.05, 540, 940, cue.end - t0, "sine.inOut");
    const a1 = P[1] ? P[1].start : t0 + 1;
    arm(tl, amir.armF, -62, -30, a1 - 0.3, 0.45, "power3.out");
    Rig.mood(tl, amir, "smile", a1 + 0.4); Rig.mood(tl, hana, "smile", a1 + 0.9);
    if (P[1]) Rig.talk(tl, amir, P[1].start, P[1].end - P[1].start, "smile");
    if (P[2]) Rig.talk(tl, amir, P[2].start, P[2].end - P[2].start, "smile");
    Rig.breathe(tl, amir, t0, cue.end); Rig.breathe(tl, hana, t0 + 1, cue.end);
  };

  /* ---------------- QUOTE (editorial card) ---------------- */
  E.quote = (layer, cue, tl) => {
    const t0 = cue.start, P = cue.phrases;
    el("rect", { width: 1080, height: 1920, fill: T.ink }, layer);
    const head = g(layer);
    text(head, 540, 330, "JACK WELCH", 54, T.gold);
    text(head, 540, 392, "Former CEO, General Electric", 36, "#AEB8C4", "Inter", 400);
    tl.fromTo(head, { y: 20, autoAlpha: 0 }, { y: 0, autoAlpha: 1, duration: 0.5, ease: "power3.out" }, t0 + 0.2);
    const q1 = g(layer), q2 = g(layer);
    text(q1, 540, 610, "“When you become", 86, T.paper, "Gelasio", 500, "middle", "italic");
    text(q1, 540, 715, "a leader,", 86, T.paper, "Gelasio", 500, "middle", "italic");
    text(q2, 540, 860, "success is all about", 86, T.paper, "Gelasio", 500, "middle", "italic");
    text(q2, 540, 975, "growing others.”", 96, T.gold, "Gelasio", 600, "middle", "italic");
    const ul = el("rect", { x: 240, y: 1000, width: 600, height: 8, rx: 4, fill: T.gold }, q2);
    text(layer, 540, 1090, "Jack Welch with Suzy Welch, Winning (2005)", 32, "#AEB8C4", "Inter", 400);
    const at1 = P[1] ? P[1].start : t0 + 3, at2 = P[2] ? P[2].start : t0 + 5;
    tl.fromTo(q1, { y: 24, autoAlpha: 0 }, { y: 0, autoAlpha: 1, duration: 0.5, ease: "power3.out" }, at1 - 0.1);
    tl.fromTo(q2, { y: 24, autoAlpha: 0 }, { y: 0, autoAlpha: 1, duration: 0.5, ease: "power3.out" }, at2 - 0.1);
    tl.fromTo(ul, { scaleX: 0, svgOrigin: "240 1004" }, { scaleX: 1, duration: 0.6, ease: "power3.inOut" }, (P[2] ? P[2].end : t0 + 7) - 0.7);
    // staircase: the brand mark as a place people climb
    const st = g(layer);
    const steps = [[110, 1690, 860, 230, "#3A4A60"], [330, 1520, 640, 170, "#4A5D78"], [550, 1350, 420, 170, "#5D7391"]];
    steps.forEach(([x, y, w, h, c]) => el("rect", { x, y, width: w, height: h, rx: 10, fill: c }, st));
    el("circle", { cx: 900, cy: 1290, r: 30, fill: T.gold }, st);
    const dan = Rig.make(st, "daniel", { x: 470, y: 1520, s: 0.36 });
    const han = Rig.make(st, "hana", { x: 700, y: 1350, s: 0.36 });
    const am = Rig.make(st, "amir", { x: 250, y: 1690, s: 0.38 });
    [dan, han, am].forEach(r => Rig.prep(tl, r));
    tl.set(am.armF.upper, { rotation: -140 }, 0); tl.set(am.armF.fore, { rotation: -10 }, 0);
    Rig.mood(tl, han, "smile", 0); Rig.mood(tl, dan, "smile", 0); Rig.mood(tl, am, "smile", 0);
    tl.fromTo(st, { y: 60, autoAlpha: 0 }, { y: 0, autoAlpha: 1, duration: 0.7, ease: "power3.out" }, t0 + 0.4);
    tl.fromTo(han.root, { y: 0 }, { y: -8, duration: 0.6, ease: "sine.inOut", repeat: 3, yoyo: true }, at2);
  };

  /* ---------------- OUTRO ---------------- */
  E.outro = (layer, cue, tl) => {
    const t0 = cue.start;
    el("rect", { width: 1080, height: 1920, fill: T.ink }, layer);
    const blocks = [[540, 760, 300, "#4A5868"], [540, 690, 220, "#56677E"], [540, 620, 140, "#6A7B92"]];
    blocks.forEach(([x, y, w, c], i) => {
      const b = el("rect", { x: x - w / 2, y, width: w, height: 56, rx: 8, fill: c }, layer);
      tl.fromTo(b, { y: 40, autoAlpha: 0 }, { y: 0, autoAlpha: 1, duration: 0.4, ease: "power3.out" }, t0 + 0.1 + i * 0.12);
    });
    const dot = el("circle", { cx: 540, cy: 560, r: 30, fill: T.gold }, layer);
    tl.fromTo(dot, { y: -120, autoAlpha: 0 }, { y: 0, autoAlpha: 1, duration: 0.5, ease: "bounce.out" }, t0 + 0.5);
    const txt = g(layer);
    text(txt, 540, 960, `Follow for Ep ${CUES.episode + 1}`, 76, T.paper);
    text(txt, 540, 1060, "Ebook: LINK IN BIO", 64, T.gold);
    text(txt, 540, 1140, "@hafiz.isham", 44, "#AEB8C4", "Inter", 400);
    tl.fromTo(txt, { y: 20, autoAlpha: 0 }, { y: 0, autoAlpha: 1, duration: 0.5, ease: "power3.out" }, t0 + 0.8);
  };
})();
