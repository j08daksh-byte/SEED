// MILO // Interactive Eldritch Lightning & Sovereign Particle Field (60fps, zero pointer blocking)

(function initDoomFx() {
  const canvas = document.getElementById("doomFxCanvas");
  if (!canvas) return;
  const ctx = canvas.getContext("2d");
  if (!ctx) return;

  let w = 0;
  let h = 0;
  const dpr = Math.min(window.devicePixelRatio || 1, 2);

  function resize() {
    w = window.innerWidth;
    h = window.innerHeight;
    canvas.width = Math.floor(w * dpr);
    canvas.height = Math.floor(h * dpr);
    canvas.style.width = w + "px";
    canvas.style.height = h + "px";
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  }
  resize();
  window.addEventListener("resize", resize);

  // Subtle ambient Latverian embers
  const embers = Array.from({ length: w < 520 ? 12 : 24 }, () => ({
    x: Math.random() * w,
    y: Math.random() * h,
    r: 0.7 + Math.random() * 1.4,
    vy: 0.16 + Math.random() * 0.34,
    vx: (Math.random() - 0.5) * 0.18,
    phase: Math.random() * Math.PI * 2,
    gold: Math.random() < 0.34
  }));

  const bolts = [];
  const ripples = [];
  let lastX = null;
  let lastY = null;
  let lastBoltTs = 0;

  function spawnLightning(x1, y1, x2, y2, intense = false) {
    const segs = intense ? 8 : 6;
    const pts = [{ x: x1, y: y1 }];
    const dx = x2 - x1;
    const dy = y2 - y1;
    const spread = Math.min(22, Math.hypot(dx, dy) * 0.34 + (intense ? 10 : 4));
    for (let i = 1; i < segs; i++) {
      const t = i / segs;
      pts.push({
        x: x1 + dx * t + (Math.random() - 0.5) * spread,
        y: y1 + dy * t + (Math.random() - 0.5) * spread
      });
    }
    pts.push({ x: x2, y: y2 });
    bolts.push({
      pts,
      life: 1.0,
      decay: intense ? 0.036 : 0.058,
      gold: Math.random() < 0.32,
      width: intense ? 1.85 : 1.3
    });
  }

  function pulseAt(x, y) {
    ripples.push({ x, y, r: 6, maxR: 72, life: 1.0, rot: Math.random() * Math.PI });
    for (let i = 0; i < 6; i++) {
      const ang = (Math.PI * 2 * i) / 6 + Math.random() * 0.65;
      const dist = 42 + Math.random() * 54;
      spawnLightning(x, y, x + Math.cos(ang) * dist, y + Math.sin(ang) * dist, true);
    }
  }

  window.doomFxPulse = pulseAt;

  window.addEventListener("pointermove", (e) => {
    const now = performance.now();
    if (lastX !== null && now - lastBoltTs > 28) {
      const dist = Math.hypot(e.clientX - lastX, e.clientY - lastY);
      if (dist > 6 && dist < 140) {
        const jx = e.clientX + (Math.random() - 0.5) * 26;
        const jy = e.clientY + (Math.random() - 0.5) * 26;
        spawnLightning(lastX, lastY, jx, jy, false);
        lastBoltTs = now;
      }
    }
    lastX = e.clientX;
    lastY = e.clientY;
  }, { passive: true });

  window.addEventListener("pointerdown", (e) => {
    pulseAt(e.clientX, e.clientY);
  }, { passive: true });

  function frame() {
    ctx.clearRect(0, 0, w, h);

    // 1. Ambient rising embers
    for (const p of embers) {
      p.phase += 0.02;
      p.y -= p.vy;
      p.x += p.vx + Math.sin(p.phase) * 0.12;
      if (p.y < -10) { p.y = h + 10; p.x = Math.random() * w; }
      if (p.x < -10) p.x = w + 10;
      if (p.x > w + 10) p.x = -10;
      ctx.beginPath();
      ctx.arc(p.x, p.y, p.r, 0, Math.PI * 2);
      ctx.fillStyle = p.gold
        ? "rgba(226, 194, 136, 0.24)"
        : "rgba(24, 184, 122, 0.26)";
      ctx.fill();
    }

    // 2. Eldritch cursor/click lightning filaments
    for (let i = bolts.length - 1; i >= 0; i--) {
      const b = bolts[i];
      b.life -= b.decay;
      if (b.life <= 0) { bolts.splice(i, 1); continue; }
      ctx.beginPath();
      ctx.moveTo(b.pts[0].x, b.pts[0].y);
      for (let k = 1; k < b.pts.length; k++) ctx.lineTo(b.pts[k].x, b.pts[k].y);
      ctx.strokeStyle = b.gold
        ? `rgba(232, 200, 140, ${(b.life * 0.78).toFixed(3)})`
        : `rgba(34, 230, 152, ${(b.life * 0.82).toFixed(3)})`;
      ctx.lineWidth = b.width;
      ctx.shadowBlur = 13;
      ctx.shadowColor = b.gold ? "rgba(232,200,140,0.65)" : "rgba(24,225,148,0.72)";
      ctx.stroke();
      ctx.shadowBlur = 0;
    }

    // 3. Expanding Hexagram / Segmented Seal Ripples on Click
    for (let i = ripples.length - 1; i >= 0; i--) {
      const rp = ripples[i];
      rp.r += (rp.maxR - rp.r) * 0.14;
      rp.life -= 0.045;
      rp.rot += 0.03;
      if (rp.life <= 0) { ripples.splice(i, 1); continue; }
      ctx.save();
      ctx.translate(rp.x, rp.y);
      ctx.rotate(rp.rot);
      ctx.strokeStyle = `rgba(24, 184, 122, ${(rp.life * 0.42).toFixed(3)})`;
      ctx.lineWidth = 1;
      ctx.setLineDash([7, 5]);
      ctx.beginPath();
      ctx.arc(0, 0, rp.r, 0, Math.PI * 2);
      ctx.stroke();
      ctx.setLineDash([]);
      ctx.strokeStyle = `rgba(201, 166, 107, ${(rp.life * 0.34).toFixed(3)})`;
      ctx.beginPath();
      for (let v = 0; v < 6; v++) {
        const a = (Math.PI * 2 * v) / 6;
        const px = Math.cos(a) * (rp.r * 0.72);
        const py = Math.sin(a) * (rp.r * 0.72);
        if (v === 0) ctx.moveTo(px, py);
        else ctx.lineTo(px, py);
      }
      ctx.closePath();
      ctx.stroke();
      ctx.restore();
    }

    requestAnimationFrame(frame);
  }

  requestAnimationFrame(frame);
})();
