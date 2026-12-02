(function () {
  // animated mesh background
  const cvs = document.getElementById("meshCanvas");
  if (cvs) {
    const ctx = cvs.getContext("2d");
    let W, H;
    const resize = () => { W = cvs.width = innerWidth; H = cvs.height = innerHeight; };
    resize(); addEventListener("resize", resize);
    const pts = [
      {ax:.65,ay:.25,rx:.3,ry:.2,fx:.00028,fy:.00016,px:0,py:1,r:620,c:"rgba(180,120,20,"},
      {ax:.2,ay:.65,rx:.22,ry:.28,fx:.00018,fy:.00026,px:2.4,py:0,r:540,c:"rgba(155,100,15,"},
      {ax:.5,ay:.1,rx:.28,ry:.2,fx:.00022,fy:.00014,px:1,py:2,r:580,c:"rgba(50,65,20,"},
      {ax:.88,ay:.78,rx:.2,ry:.22,fx:.00013,fy:.00031,px:.5,py:.8,r:500,c:"rgba(44,58,18,"},
      {ax:.08,ay:.18,rx:.18,ry:.22,fx:.00025,fy:.0002,px:3,py:1.5,r:460,c:"rgba(20,24,12,"},
      {ax:.55,ay:.88,rx:.24,ry:.18,fx:.00017,fy:.00023,px:1.8,py:2.7,r:490,c:"rgba(28,32,16,"}
    ];
    const mesh = (t) => {
      ctx.fillStyle = "#1a1d0f"; ctx.fillRect(0, 0, W, H);
      pts.forEach(p => {
        const x = W * (p.ax + p.rx * Math.sin(p.fx * t + p.px));
        const y = H * (p.ay + p.ry * Math.cos(p.fy * t + p.py));
        const g = ctx.createRadialGradient(x, y, 0, x, y, p.r);
        g.addColorStop(0, p.c + "0.36)"); g.addColorStop(.5, p.c + "0.11)"); g.addColorStop(1, p.c + "0)");
        ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);
      });
      const v = ctx.createRadialGradient(W/2, H/2, H*.12, W/2, H/2, H*.88);
      v.addColorStop(0, "rgba(0,0,0,0)"); v.addColorStop(1, "rgba(0,0,0,.5)");
      ctx.fillStyle = v; ctx.fillRect(0, 0, W, H);
    };
    let t0 = null;
    const loop = (ts) => { if (!t0) t0 = ts; mesh(ts - t0); requestAnimationFrame(loop); };
    requestAnimationFrame(loop);
  }

  // glow that follows the mouse
  const glow = document.getElementById("glow");
  if (glow) addEventListener("mousemove", e => {
    glow.style.left = e.clientX + "px"; glow.style.top = e.clientY + "px";
  });

  // cards slide in one after another
  document.querySelectorAll(".card").forEach((c, i) => { c.style.animationDelay = (i * 0.1) + "s"; });

  // 3D tilt on cards that have the "tilt" class
  document.querySelectorAll(".tilt").forEach(card => {
    card.addEventListener("mouseenter", () => card.style.transition = "transform .12s ease, box-shadow .12s ease");
    card.addEventListener("mousemove", e => {
      const r = card.getBoundingClientRect();
      const dx = (e.clientX - r.left - r.width / 2) / (r.width / 2);
      const dy = (e.clientY - r.top - r.height / 2) / (r.height / 2);
      card.style.transform = `perspective(800px) rotateY(${dx*7}deg) rotateX(${-dy*7}deg) translateY(-6px) scale(1.02)`;
      card.style.boxShadow = `${-dx*12}px ${-dy*12}px 40px rgba(217,164,65,.18), 0 20px 50px rgba(0,0,0,.4)`;
    });
    card.addEventListener("mouseleave", () => {
      card.style.transition = "transform .5s cubic-bezier(.34,1.56,.64,1), box-shadow .4s ease";
      card.style.transform = "perspective(800px) rotateY(0) rotateX(0) translateY(0) scale(1)";
      card.style.boxShadow = "0 8px 32px rgba(0,0,0,.35)";
    });
  });

  // floating gold dots
  for (let i = 0; i < 10; i++) {
    const p = document.createElement("div"); p.className = "particle";
    const sz = 2 + Math.random() * 4;
    Object.assign(p.style, {
      width: sz + "px", height: sz + "px", left: Math.random() * 100 + "vw",
      top: (65 + Math.random() * 35) + "vh",
      animationDuration: (9 + Math.random() * 14) + "s", animationDelay: Math.random() * 10 + "s"
    });
    document.body.appendChild(p);
  }
})();