// Qidiruvdagi kategoriya tanlovi: brauzerning oddiy ro'yxati o'rniga chiroyli ro'yxat.
// JavaScript ishlamasa, oddiy <select> o'z holicha qoladi.
(function () {
  var select = document.querySelector(".search select");
  if (!select) return;

  var form = select.form;
  var wrap = document.createElement("div");
  wrap.className = "dd";

  var btn = document.createElement("button");
  btn.type = "button";
  btn.className = "dd-btn";
  btn.setAttribute("aria-haspopup", "listbox");
  btn.setAttribute("aria-expanded", "false");
  btn.setAttribute("aria-label", select.getAttribute("aria-label") || "");

  var list = document.createElement("ul");
  list.className = "dd-list";
  list.setAttribute("role", "listbox");
  list.tabIndex = -1;

  var items = [];
  Array.prototype.forEach.call(select.options, function (opt, i) {
    var li = document.createElement("li");
    li.setAttribute("role", "option");
    li.textContent = opt.textContent;
    li.dataset.value = opt.value;
    li.dataset.index = i;
    list.appendChild(li);
    items.push(li);
  });

  var active = select.selectedIndex < 0 ? 0 : select.selectedIndex;

  function render() {
    btn.textContent = select.options[select.selectedIndex].textContent;
    items.forEach(function (li, i) {
      li.setAttribute("aria-selected", i === select.selectedIndex ? "true" : "false");
      li.classList.toggle("hl", i === active);
    });
  }
  function open() {
    active = select.selectedIndex;
    render();
    wrap.classList.add("open");
    btn.setAttribute("aria-expanded", "true");
    list.focus({ preventScroll: true });
  }
  function close(focusBtn) {
    wrap.classList.remove("open");
    btn.setAttribute("aria-expanded", "false");
    if (focusBtn) btn.focus();
  }
  function choose(i) {
    var changed = i !== select.selectedIndex;
    select.selectedIndex = i;
    render();
    close(true);
    if (changed && form) form.submit(); // kategoriya tanlansa, natija darhol chiqadi
  }

  btn.addEventListener("click", function () {
    wrap.classList.contains("open") ? close(false) : open();
  });
  btn.addEventListener("keydown", function (e) {
    if (e.key === "ArrowDown" || e.key === "ArrowUp") { e.preventDefault(); open(); }
  });
  list.addEventListener("click", function (e) {
    var li = e.target.closest("li");
    if (li) choose(parseInt(li.dataset.index, 10));
  });
  list.addEventListener("mousemove", function (e) {
    var li = e.target.closest("li");
    if (li) { active = parseInt(li.dataset.index, 10); render(); }
  });
  list.addEventListener("keydown", function (e) {
    if (e.key === "ArrowDown") { e.preventDefault(); active = Math.min(items.length - 1, active + 1); render(); }
    else if (e.key === "ArrowUp") { e.preventDefault(); active = Math.max(0, active - 1); render(); }
    else if (e.key === "Home") { e.preventDefault(); active = 0; render(); }
    else if (e.key === "End") { e.preventDefault(); active = items.length - 1; render(); }
    else if (e.key === "Enter" || e.key === " ") { e.preventDefault(); choose(active); }
    else if (e.key === "Escape") { e.preventDefault(); close(true); }
    else if (e.key === "Tab") { close(false); }
  });
  document.addEventListener("click", function (e) {
    if (!wrap.contains(e.target)) close(false);
  });

  select.classList.add("dd-native");
  select.tabIndex = -1;
  select.setAttribute("aria-hidden", "true");
  wrap.appendChild(btn);
  wrap.appendChild(list);
  select.parentNode.insertBefore(wrap, select);
  render();
})();
