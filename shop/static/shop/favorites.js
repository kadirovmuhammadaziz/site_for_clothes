// Sevimlilar: yurakcha bosilganda sahifa qayta yuklanmaydi (JS bo'lmasa oddiy forma ishlaydi).
(function () {
  var badges = document.querySelectorAll("[data-fav-count]");

  function setBadge(count) {
    badges.forEach(function (b) {
      b.textContent = count;
      b.hidden = !count;
    });
  }

  document.addEventListener("submit", function (e) {
    var form = e.target.closest("[data-fav-form]");
    if (!form || !window.fetch) return;
    e.preventDefault();
    var btn = form.querySelector(".fav-btn");
    fetch(form.action, {
      method: "POST",
      body: new FormData(form),
      headers: { "X-Requested-With": "XMLHttpRequest", Accept: "application/json" },
      credentials: "same-origin",
    })
      .then(function (r) {
        if (!r.ok) throw new Error("fail");
        return r.json();
      })
      .then(function (data) {
        btn.setAttribute("aria-pressed", data.active ? "true" : "false");
        setBadge(data.count);
        // Sevimlilar sahifasida olib tashlangan kartani yo'qotamiz
        var card = form.closest(".card");
        if (!data.active && card && document.querySelector("[data-favorites-page]")) {
          card.remove();
        }
      })
      .catch(function () {
        form.submit(); // zaxira: oddiy yuborish
      });
  });
})();
