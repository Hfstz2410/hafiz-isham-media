/* CutRig: image-part character rig (V4). Reads a manifest written by tools/rig/make_manifest.py.
   Same maths as tools/rig/rig.py (the reference renderer):
     world(part) = world(parent) * rotate(pivot_model, rot)   angles in degrees, + = clockwise on screen
   Every part is a flat, z-sorted <g> whose matrix is recomputed by apply(), so draw order is free of the
   hierarchy (far arm can sit behind the torso while being its child).
   GSAP animates plain numbers in rig.state; call CutRig.applyAll() after every timeline seek.
   The V3 drawn rig (rig.js) is untouched. */
(function () {
  const NS = "http://www.w3.org/2000/svg";
  const all = [];
  const warnings = (window.RIG_WARN = window.RIG_WARN || []);

  function mul(A, B) {           // 2x3 affine: A after B
    return [A[0] * B[0] + A[1] * B[3], A[0] * B[1] + A[1] * B[4], A[0] * B[2] + A[1] * B[5] + A[2],
            A[3] * B[0] + A[4] * B[3], A[3] * B[1] + A[4] * B[4], A[3] * B[2] + A[4] * B[5] + A[5]];
  }
  function rotAbout(px, py, deg) {
    const t = deg * Math.PI / 180, c = Math.cos(t), s = Math.sin(t);
    return [c, -s, px - c * px + s * py, s, c, py - s * px - c * py];
  }

  function create(parent, man, base, place) {
    place = Object.assign({ x: 0, y: 0, scale: 1, flip: false }, place || {});
    const root = document.createElementNS(NS, "g");
    root.setAttribute("class", "cutrig " + man.character);
    parent.appendChild(root);
    const byId = {}, state = { _offset_x: 0, _offset_y: 0, _var: {} };
    const parts = man.parts.slice().sort((a, b) => a.z - b.z);
    for (const p of parts) {
      byId[p.id] = p;
      state[p.id] = 0;
      const g = document.createElementNS(NS, "g");
      g.setAttribute("data-part", p.id);
      const imgs = {};
      const addImg = (name, file, origin, size) => {
        const im = document.createElementNS(NS, "image");
        im.setAttribute("href", base + file);
        im.setAttribute("x", origin[0]); im.setAttribute("y", origin[1]);
        im.setAttribute("width", size[0]); im.setAttribute("height", size[1]);
        im.setAttribute("preserveAspectRatio", "none");
        im.style.display = "none";
        g.appendChild(im); imgs[name] = im;
      };
      addImg("__default", p.file, p.origin, p.canvas_size);
      for (const [k, v] of Object.entries(p.variants || {})) {
        if (v.file === p.file) continue;
        addImg(k, v.file, v.origin, v.size);
      }
      p._g = g; p._imgs = imgs; p._shown = null;
      if (p.default_variant) state._var[p.id] = p.default_variant;
      root.appendChild(g);
    }
    const rig = { man, root, state, byId, place,
      set(id, deg) { state[id] = deg; return rig; },
      variant(id, name) { state._var[id] = name; return rig; },
      pose(obj) { for (const [k, v] of Object.entries(obj)) { if (k === "_var") Object.assign(state._var, v); else state[k] = v; } return rig; },
      apply() { apply(rig); return rig; },
      ready() {
        const ims = [...root.querySelectorAll("image")];
        return Promise.all(ims.map(im => im.decode ? im.decode().catch(() => {}) : Promise.resolve()));
      },
    };
    all.push(rig);
    apply(rig);
    return rig;
  }

  function apply(rig) {
    const { state, byId, place } = rig;
    const world = {};
    const P = [place.flip ? -place.scale : place.scale, 0, place.x, 0, place.scale, place.y];   // flip: mirror to face screen-right
    const M = (id) => {
      if (world[id]) return world[id];
      const p = byId[id];
      let ang = +state[id] || 0;
      const [lo, hi] = p.limits;
      if (ang < lo - 1e-6 || ang > hi + 1e-6) {
        warnings.push(`${rig.man.character}.${id} ${ang.toFixed(2)} outside ${lo}..${hi} (clamped)`);
        ang = Math.min(hi, Math.max(lo, ang));
      }
      let R = rotAbout(p.pivot_model[0], p.pivot_model[1], ang);
      const tx = +state[id + "_dx"] || 0, ty = +state[id + "_dy"] || 0;   // small slides (breathing), parent space
      if (tx || ty) R = mul([1, 0, tx, 0, 1, ty], R);
      let m;
      if (p.parent) m = mul(M(p.parent), R);
      else m = mul(mul(P, [1, 0, +state._offset_x || 0, 0, 1, +state._offset_y || 0]), R);
      world[id] = m;
      return m;
    };
    rig.world = world;
    for (const id of Object.keys(byId)) {
      const p = byId[id], m = M(id);
      p._g.setAttribute("transform", `matrix(${m[0]} ${m[3]} ${m[1]} ${m[4]} ${m[2]} ${m[5]})`);
      let v = state._var[id];
      if (!v && (id === "brows" || id === "eyes" || id === "mouth")) v = state._var.face;   // one expression for all three
      if (v && !(p.variants || {})[v]) warnings.push(`${rig.man.character}.${id} has no variant "${v}"`);
      const want = (v && p._imgs[v]) ? v : "__default";   // variants that reuse the default file share its image
      if (p._shown !== want) {
        if (p._shown) p._imgs[p._shown].style.display = "none";
        p._imgs[want].style.display = "";
        p._shown = want;
      }
    }
  }

  window.CutRig = { create, applyAll() { all.forEach(apply); }, all, warnings };
})();
