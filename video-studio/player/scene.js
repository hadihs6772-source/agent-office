// PixiJS player: renders one shot of the plan, one frame at a time.
// Every frame is a pure function of time t, so a re-render gives the same video.
// render.mjs calls window.setupShot(plan, index) and then window.renderFrame(t) for each frame.
(() => {
  const ORANGE = 0xff7a45;
  const RED = 0xd7263d;
  const FONT = '"JetBrains Mono", "DejaVu Sans Mono", monospace';

  let app, W, H, shot, plan, world, overlay, update;

  const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
  const lerp = (a, b, k) => a + (b - a) * k;
  const ease = (k) => (k < 0.5 ? 2 * k * k : 1 - Math.pow(-2 * k + 2, 2) / 2);
  const easeOutBack = (k) => 1 + 2.70158 * Math.pow(k - 1, 3) + 1.70158 * Math.pow(k - 1, 2);

  function rng(seed) {
    return () => {
      seed |= 0; seed = (seed + 0x6d2b79f5) | 0;
      let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }

  async function tex(name) {
    const t = await PIXI.Assets.load(`/art/${name}.png`);
    t.source.scaleMode = 'nearest';
    return t;
  }

  function text(str, size, fill, extra = {}) {
    return new PIXI.Text({
      text: str,
      style: { fontFamily: FONT, fontWeight: '800', fontSize: size, fill,
               stroke: { color: 0x000000, width: Math.round(size / 6), join: 'round' }, ...extra },
    });
  }

  // ---------- scenes ----------

  // Pan/zoom over one layer. camera: [x, y, zoom], x/y are 0..1 of the texture.
  async function scenePan(t0) {
    const t = await tex(shot.layer);
    const s = new PIXI.Sprite(t);
    world.addChild(s);
    const cover = Math.max(W / t.width, H / t.height);
    const cam = shot.camera || { from: [0.5, 0.5, 1], to: [0.5, 0.5, 1.3] };
    return (time) => {
      const k = ease(clamp(time / shot.duration, 0, 1));
      const fx = lerp(cam.from[0], cam.to[0], k);
      const fy = lerp(cam.from[1], cam.to[1], k);
      const scale = cover * lerp(cam.from[2], cam.to[2], k);
      s.scale.set(scale);
      s.x = clamp(W / 2 - fx * t.width * scale, W - t.width * scale, 0);
      s.y = clamp(H / 2 - fy * t.height * scale, H - t.height * scale, 0);
    };
  }

  // Title card: slow zoom on the layer plus a big title.
  async function sceneTitle() {
    const pan = await scenePan();
    const dim = new PIXI.Graphics().rect(0, 0, W, H).fill({ color: 0x000000, alpha: 0.35 });
    world.addChild(dim);
    const title = text(plan.title.toUpperCase(), 64, 0xffffff,
      { wordWrap: true, wordWrapWidth: W - 120, align: 'center', lineHeight: 76 });
    title.anchor.set(0.5);
    title.position.set(W / 2, H * 0.4);
    world.addChild(title);
    return (time) => {
      pan(time);
      const k = clamp(time / 0.5, 0, 1);
      title.scale.set(lerp(0.6, 1, easeOutBack(k)));
      title.alpha = k;
    };
  }

  // Particles over a layer: a horizontal stream (blood vessel) or cells rising (marrow).
  async function sceneFlow() {
    const bgTex = await tex(shot.layer);
    const bg = new PIXI.Sprite(bgTex);
    const cover = Math.max(W / bgTex.width, H / bgTex.height);
    bg.scale.set(cover);
    bg.x = (W - bgTex.width * cover) / 2;
    bg.y = (H - bgTex.height * cover) / 2;
    world.addChild(bg);
    const rbc = await tex('rbc');
    const wbc = await tex('wbc');
    const rand = rng(shot.id * 9973);
    const stream = shot.layer === 'vessel';
    const top = bg.y + (60 / bgTex.height) * bgTex.height * cover;
    const bottom = bg.y + (154 / bgTex.height) * bgTex.height * cover;
    const parts = [];
    for (let i = 0; i < (shot.particles || 20); i++) {
      const p = new PIXI.Sprite(stream && rand() > 0.12 ? rbc : (rand() > 0.5 ? rbc : wbc));
      p.anchor.set(0.5);
      p.scale.set(cover * (0.9 + rand() * 0.6));
      world.addChild(p);
      parts.push({ p, x0: rand(), y0: rand(), speed: 0.15 + rand() * 0.25,
                   phase: rand() * 6.28, spin: (rand() - 0.5) * 2 });
    }
    return (time) => {
      for (const q of parts) {
        if (stream) {
          const span = W + 120;
          q.p.x = ((q.x0 * span + time * q.speed * 900) % span) - 60;
          q.p.y = lerp(top + 40, bottom - 40, q.y0) + Math.sin(time * 3 + q.phase) * 14;
        } else {
          const life = (q.y0 + time * q.speed * 0.5) % 1;  // 0 = just made, 1 = gone
          q.p.x = q.x0 * W + Math.sin(time * 2 + q.phase) * 20;
          q.p.y = H * 0.85 - life * H * 0.75;
          q.p.alpha = Math.min(1, life * 6) * Math.min(1, (1 - life) * 4);
        }
        q.p.rotation = Math.round((time * q.spin) / (Math.PI / 4)) * (Math.PI / 4); // stepped, pixel-feel
      }
    };
  }

  // Cross-section: every layer slides in as a band, top to bottom.
  async function sceneStack() {
    const names = shot.layers || ['skin', 'fat', 'muscle', 'bone'];
    const bandH = H / names.length;
    const bands = [];
    for (let i = 0; i < names.length; i++) {
      const t = await tex(names[i]);
      const band = new PIXI.Container();
      const ts = new PIXI.TilingSprite({ texture: t, width: W, height: Math.ceil(bandH) + 1 });
      ts.tileScale.set(6);
      band.addChild(ts);
      band.addChild(new PIXI.Graphics().rect(0, 0, W, 6).fill(0x000000));
      const chip = labelChip(names[i] === 'vessel' ? 'blood' : names[i], 34);
      chip.position.set(30, 26);
      band.addChild(chip);
      band.y = i * bandH;
      world.addChild(band);
      bands.push(band);
    }
    const step = Math.min(0.6, (shot.duration * 0.6) / names.length);
    return (time) => {
      bands.forEach((b, i) => {
        const k = clamp((time - i * step) / 0.45, 0, 1);
        b.x = lerp(W, 0, easeOutBack(k));
      });
    };
  }

  // ---------- overlay ----------

  function labelChip(str, size) {
    const c = new PIXI.Container();
    const label = new PIXI.Text({ text: str, style: { fontFamily: FONT, fontWeight: '800',
      fontStyle: 'italic', fontSize: size, fill: 0xffffff } });
    const pad = size * 0.35;
    c.addChild(new PIXI.Graphics().rect(0, 0, label.width + pad * 2, label.height + pad).fill(RED));
    label.position.set(pad, pad / 2);
    c.addChild(label);
    return c;
  }

  function buildOverlay() {
    // progress dots: one per shot
    const n = plan.shots.length;
    const dots = new PIXI.Graphics();
    const gap = 54, r = 14, x0 = W / 2 - ((n - 1) * gap) / 2;
    dots.moveTo(x0, 70).lineTo(x0 + (n - 1) * gap, 70).stroke({ color: 0x555555, width: 3 });
    plan.shots.forEach((s, i) => {
      const done = i < shot.index;
      const now = i === shot.index;
      dots.roundRect(x0 + i * gap - r, 70 - r, r * 2, r * 2, 6)
        .fill(now ? ORANGE : done ? 0xffffff : 0x1b1b1b)
        .stroke({ color: now ? ORANGE : 0x888888, width: 2 });
    });
    overlay.addChild(dots);

    const chip = labelChip(`${String(shot.id).padStart(2, '0')} ${shot.label}`, 40);
    chip.pivot.set(chip.width / 2, chip.height / 2);
    chip.position.set(W / 2, 170);
    overlay.addChild(chip);

    // captions: pages of up to 3 words, the spoken word in orange
    const pages = [];
    for (let i = 0; i < shot.words.length; i += 3) pages.push(shot.words.slice(i, i + 3));
    const capY = H * 0.78;
    let built = -1, items = [];
    const cap = new PIXI.Container();
    overlay.addChild(cap);

    const fade = new PIXI.Graphics().rect(0, 0, W, H).fill(0x000000);
    overlay.addChild(fade);

    return (time) => {
      const kc = clamp(time / 0.35, 0, 1);
      chip.scale.set(lerp(0.5, 1, easeOutBack(kc)));
      chip.alpha = kc;
      fade.alpha = 1 - clamp(time / 0.15, 0, 1);

      let pi = pages.findIndex((p) => time < p[p.length - 1].end);
      if (pi < 0) pi = pages.length - 1;
      if (pi !== built) {
        cap.removeChildren().forEach((c) => c.destroy());
        items = pages[pi].map((w) => {
          const tx = text(w.text, 58, 0xffffff);
          tx.anchor.set(0.5);
          cap.addChild(tx);
          return { tx, w };
        });
        const space = 20;
        const total = items.reduce((a, it) => a + it.tx.width, 0) + space * (items.length - 1);
        let x = -total / 2;
        for (const it of items) {
          it.tx.position.set(x + it.tx.width / 2, 0);
          x += it.tx.width + space;
        }
        cap.position.set(W / 2, capY);
        cap.scale.set(Math.min(1, (W - 90) / total));  // long words: shrink to fit the frame
        built = pi;
      }
      for (const it of items) {
        const active = time >= it.w.start && time < it.w.end;
        it.tx.style.fill = active ? ORANGE : 0xffffff;
        it.tx.scale.set(active ? 1.12 : 1);
        it.tx.alpha = time >= it.w.start - 0.05 ? 1 : 0.55;
      }
    };
  }

  // ---------- API for render.mjs ----------

  window.setupShot = async (fullPlan, index) => {
    plan = fullPlan;
    shot = { ...plan.shots[index], index };
    W = plan.width; H = plan.height;
    if (!app) {
      app = new PIXI.Application();
      await app.init({ width: W, height: H, background: 0x0d0d0d, antialias: false,
                       preserveDrawingBuffer: true, preference: 'webgl' });
      app.ticker.stop();
      document.body.appendChild(app.canvas);
    }
    app.stage.removeChildren().forEach((c) => c.destroy({ children: true }));
    world = new PIXI.Container();
    overlay = new PIXI.Container();
    app.stage.addChild(world, overlay);
    const scenes = { pan: scenePan, title: sceneTitle, flow: sceneFlow, stack: sceneStack };
    if (!scenes[shot.scene]) throw new Error(`unknown scene "${shot.scene}" in shot ${shot.id}`);
    const sceneUpdate = await scenes[shot.scene]();
    const overlayUpdate = buildOverlay();
    update = (time) => { sceneUpdate(time); overlayUpdate(time); };
    return true;
  };

  window.renderFrame = (time) => {
    update(time);
    app.renderer.render(app.stage);
    return app.canvas.toDataURL('image/jpeg', 0.92);
  };

  window.playerReady = true;
})();
