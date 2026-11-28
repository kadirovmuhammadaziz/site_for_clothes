// Mahsulot sahifasi: kichik rasmga bosilganda asosiy rasm almashadi.
(function () {
  var main = document.getElementById("gallery-main");
  var thumbs = document.querySelectorAll("[data-gallery-thumb]");
  if (!main || !thumbs.length) return;
  thumbs.forEach(function (btn) {
    btn.addEventListener("click", function () {
      main.src = btn.dataset.src;
      thumbs.forEach(function (b) {
        b.setAttribute("aria-current", b === btn ? "true" : "false");
      });
    });
  });
})();
