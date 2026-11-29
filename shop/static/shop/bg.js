// Orqa fon: sekin suzib yuradigan yumaloq, rang-barang doiralar.
(function () {
  if (window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;

  var COLORS = ["#e9c4a8", "#c9d6c0", "#b9cde0", "#f0d3cb", "#dcc9e6", "#f2e2b3", "#e8b4a0", "#bfe0d6"];
  var count = window.innerWidth < 640 ? 6 : 10;

  var layer = document.createElement("div");
  layer.className = "bg-bubbles";
  layer.setAttribute("aria-hidden", "true");
  document.body.insertBefore(layer, document.body.firstChild);

  function rand(min, max) { return min + Math.random() * (max - min); }

  var w = window.innerWidth, h = window.innerHeight;
  var bubbles = [];
  for (var i = 0; i < count; i++) {
    var el = document.createElement("span");
    el.className = "bubble";
    var size = rand(90, 300);
    el.style.width = el.style.height = size + "px";
    el.style.background = COLORS[i % COLORS.length];
    el.style.opacity = rand(0.28, 0.5).toFixed(2);
    layer.appendChild(el);
    bubbles.push({
      el: el, size: size,
      x: rand(0, w - size), y: rand(0, h - size),
      vx: rand(-0.25, 0.25) || 0.1, vy: rand(-0.25, 0.25) || 0.1,
      phase: rand(0, Math.PI * 2), speed: rand(0.0004, 0.0012)
    });
  }

  window.addEventListener("resize", function () { w = window.innerWidth; h = window.innerHeight; });

  var last = performance.now(), running = true;
  function frame(now) {
    if (!running) return;
    var dt = Math.min(now - last, 50) / 16.7; // kadrlar tezligidan mustaqil
    last = now;
    for (var i = 0; i < bubbles.length; i++) {
      var b = bubbles[i];
      b.x += b.vx * dt; b.y += b.vy * dt;
      if (b.x < -b.size * 0.3 || b.x > w - b.size * 0.7) b.vx = -b.vx;
      if (b.y < -b.size * 0.3 || b.y > h - b.size * 0.7) b.vy = -b.vy;
      var s = 1 + Math.sin(now * b.speed + b.phase) * 0.08;
      b.el.style.transform = "translate3d(" + b.x.toFixed(1) + "px," + b.y.toFixed(1) + "px,0) scale(" + s.toFixed(3) + ")";
    }
    requestAnimationFrame(frame);
  }
  requestAnimationFrame(frame);

  // Sahifa ko'rinmay qolsa, animatsiya to'xtaydi (batareyani tejaydi).
  document.addEventListener("visibilitychange", function () {
    running = !document.hidden;
    if (running) { last = performance.now(); requestAnimationFrame(frame); }
  });
})();
