// Qidiruv: yozish paytida pastda kategoriya va mahsulot takliflari chiqadi.
(function () {
  var form = document.querySelector("form.search");
  if (!form || !form.dataset.suggestUrl || !window.fetch) return;
  var input = form.querySelector("input[name=q]");
  var box = form.querySelector(".search-box");
  var cat = form.querySelector("select[name=cat]");
  if (!input || !box) return;

  var panel = document.createElement("div");
  panel.className = "sg";
  panel.id = "sg-panel";
  panel.setAttribute("role", "listbox");
  box.appendChild(panel);
  input.setAttribute("role", "combobox");
  input.setAttribute("aria-expanded", "false");
  input.setAttribute("aria-controls", "sg-panel");
  input.setAttribute("aria-autocomplete", "list");

  var timer = null, controller = null, links = [], active = -1;

  function el(tag, cls, text) {
    var n = document.createElement(tag);
    if (cls) n.className = cls;
    if (text != null) n.textContent = text;
    return n;
  }
  function hide() {
    panel.classList.remove("show");
    input.setAttribute("aria-expanded", "false");
    input.removeAttribute("aria-activedescendant");
    active = -1;
  }
  function highlight(i) {
    links.forEach(function (a, k) { a.classList.toggle("hl", k === i); a.setAttribute("aria-selected", k === i ? "true" : "false"); });
    active = i;
    if (i >= 0) { input.setAttribute("aria-activedescendant", links[i].id); links[i].scrollIntoView({ block: "nearest" }); }
    else input.removeAttribute("aria-activedescendant");
  }
  function link(href, cls) {
    var a = el("a", cls);
    a.href = href;
    a.id = "sg-" + links.length;
    a.setAttribute("role", "option");
    links.push(a);
    return a;
  }
  function render(data) {
    panel.textContent = "";
    links = [];
    var any = false;
    if (data.categories.length) {
      var row = el("div", "sg-cats");
      data.categories.forEach(function (c) {
        var a = link(c.url, "sg-cat");
        a.appendChild(el("span", null, c.title));
        row.appendChild(a);
      });
      panel.appendChild(row);
      any = true;
    }
    data.products.forEach(function (p) {
      var a = link(p.url, "sg-item");
      var thumb = el("span", "sg-thumb");
      if (p.image) { var img = el("img"); img.src = p.image; img.alt = ""; img.loading = "lazy"; thumb.appendChild(img); }
      else thumb.textContent = "A";
      var info = el("span", "sg-info");
      info.appendChild(el("span", "sg-title", p.title));
      info.appendChild(el("span", "sg-price", p.price));
      a.appendChild(thumb);
      a.appendChild(info);
      panel.appendChild(a);
      any = true;
    });
    if (!any) {
      panel.appendChild(el("div", "sg-empty", form.dataset.noResults || "—"));
    }
    panel.classList.add("show");
    input.setAttribute("aria-expanded", "true");
    active = -1;
  }
  function fetchSuggest() {
    var q = input.value.trim();
    if (!q) { hide(); return; }
    if (controller) controller.abort();
    controller = window.AbortController ? new AbortController() : null;
    var url = form.dataset.suggestUrl + "?q=" + encodeURIComponent(q) + (cat && cat.value ? "&cat=" + encodeURIComponent(cat.value) : "");
    fetch(url, { headers: { "Accept": "application/json" }, signal: controller ? controller.signal : undefined })
      .then(function (r) { return r.ok ? r.json() : null; })
      .then(function (data) { if (data && input.value.trim() === q) render(data); })
      .catch(function () { /* so'rov bekor qilingan yoki tarmoq xatosi: jim */ });
  }

  input.addEventListener("input", function () {
    clearTimeout(timer);
    timer = setTimeout(fetchSuggest, 180);
  });
  input.addEventListener("focus", function () { if (input.value.trim() && !panel.classList.contains("show")) fetchSuggest(); });
  input.addEventListener("keydown", function (e) {
    if (!panel.classList.contains("show")) return;
    if (e.key === "ArrowDown") { e.preventDefault(); highlight(links.length ? (active + 1) % links.length : -1); }
    else if (e.key === "ArrowUp") { e.preventDefault(); highlight(links.length ? (active <= 0 ? links.length - 1 : active - 1) : -1); }
    else if (e.key === "Enter" && active >= 0) { e.preventDefault(); links[active].click(); }
    else if (e.key === "Escape") { hide(); }
  });
  document.addEventListener("click", function (e) { if (!box.contains(e.target)) hide(); });
  form.addEventListener("submit", hide);
})();
