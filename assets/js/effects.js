/*
  Resumeora effects script (Phase 1b).
  It does only three small jobs:
    1. moves the soft light spot to follow the mouse;
    2. on touchscreens, shows the light spot where you tap, then fades it;
    3. pauses the background animation while the browser tab is hidden.
  It loads nothing from the internet and sends no data anywhere.
  If it does not run, the app and all CSS effects still work.
*/
(function () {
  if (window.__rzEffectsReady) { return; }   // Streamlit reruns: set up only once
  window.__rzEffectsReady = true;

  var reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  var finePointer = window.matchMedia("(pointer: fine)").matches;

  function layer() { return document.querySelector(".rz-fx"); }

  // 3. Pause while the tab is hidden, to save battery.
  document.addEventListener("visibilitychange", function () {
    document.documentElement.classList.toggle("rz-paused", document.hidden);
  });

  if (reduceMotion) { return; }  // "reduce motion": no light spot at all

  function place(x, y) {
    var fx = layer();
    if (!fx) { return null; }
    fx.style.setProperty("--rz-x", x + "px");
    fx.style.setProperty("--rz-y", y + "px");
    return fx;
  }

  if (finePointer) {
    // 1. Mouse: follow the cursor, at most once per screen refresh.
    var pending = null;
    window.addEventListener("pointermove", function (e) {
      if (e.pointerType !== "mouse") { return; }
      pending = [e.clientX, e.clientY];
      window.requestAnimationFrame(function () {
        if (!pending) { return; }
        var fx = place(pending[0], pending[1]);
        if (fx) { fx.classList.add("rz-pointer-on"); }
        pending = null;
      });
    }, { passive: true });
    document.addEventListener("mouseleave", function () {
      var fx = layer();
      if (fx) { fx.classList.remove("rz-pointer-on"); }
    });
  } else {
    // 2. Touch: a glow appears where you tap, then fades.
    window.addEventListener("pointerdown", function (e) {
      var fx = place(e.clientX, e.clientY);
      if (!fx) { return; }
      fx.classList.remove("rz-tap");
      void fx.offsetWidth;            // restart the fade animation
      fx.classList.add("rz-tap");
    }, { passive: true });
  }
})();
