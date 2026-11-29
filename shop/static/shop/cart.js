// Savat: son faqat "−" / "+" tugmalari bilan o'zgaradi va forma o'zi yuboriladi.
(function () {
  document.querySelectorAll("form.qty").forEach(function (form) {
    var input = form.querySelector("input[name=quantity]");
    var minus = form.querySelector("[data-step='-1']");
    var plus = form.querySelector("[data-step='1']");
    if (!input || !minus || !plus) return;
    var timer = null;

    // Sonni qo'lda yozib bo'lmaydi: faqat "−" va "+" orqali o'zgaradi.
    input.readOnly = true;
    input.tabIndex = -1;

    function clamp(n) {
      var min = parseInt(input.min, 10) || 1, max = parseInt(input.max, 10) || 99;
      return Math.min(max, Math.max(min, isNaN(n) ? min : n));
    }
    function sync() {
      var n = clamp(parseInt(input.value, 10));
      input.value = n;
      minus.disabled = n <= parseInt(input.min, 10);
      plus.disabled = n >= parseInt(input.max, 10);
    }
    function queueSubmit() {
      // Ketma-ket bosishlar bitta so'rovga birlashadi.
      clearTimeout(timer);
      timer = setTimeout(function () { form.submit(); }, 450);
    }
    [minus, plus].forEach(function (btn) {
      btn.addEventListener("click", function () {
        input.value = clamp(parseInt(input.value, 10) + parseInt(btn.dataset.step, 10));
        sync();
        queueSubmit();
      });
    });
  });
})();
