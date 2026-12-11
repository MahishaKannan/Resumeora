/*
  Resumeora Home page script (Phase 2). Runs on the Home page only.
  It does two small jobs:
    1. Scroll reveal: Home sections marked "rz-reveal" slide in
       as they come into view.
    2. Smooth scrolling: "Explore Features" glides down to the features.
  It loads nothing from the internet and sends no data anywhere.
  Without it, every section is simply shown and the link still jumps.
*/
(function () {
  var root = document.documentElement;
  var reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  if (!window.__rzHomeReady) {        // set up once; Streamlit reruns call scan() again
    window.__rzHomeReady = true;

    var observer = ("IntersectionObserver" in window && !reduceMotion)
      ? new IntersectionObserver(function (entries) {
          entries.forEach(function (entry) {
            if (entry.isIntersecting) {
              entry.target.classList.add("rz-in");
              observer.unobserve(entry.target);
            }
          });
        }, { threshold: 0.15 })
      : null;

    window.__rzHomeScan = function () {
      document.querySelectorAll(".rz-reveal:not(.rz-watched)").forEach(function (el) {
        el.classList.add("rz-watched");
        if (observer) { observer.observe(el); } else { el.classList.add("rz-in"); }
      });
    };

    // Streamlit adds page parts after this script runs: watch for them.
    new MutationObserver(function () { window.__rzHomeScan(); })
      .observe(document.body, { childList: true, subtree: true });

    // Smooth scroll for the "Explore Features" link.
    document.addEventListener("click", function (e) {
      var link = e.target.closest && e.target.closest("a.rz-explore");
      if (!link) { return; }
      var target = document.getElementById("rz-features");
      if (!target) { return; }
      e.preventDefault();
      target.scrollIntoView({ behavior: reduceMotion ? "auto" : "smooth", block: "start" });
    });
  }

  root.classList.add("rz-js");        // only now are sections hidden until revealed
  window.__rzHomeScan();
})();
