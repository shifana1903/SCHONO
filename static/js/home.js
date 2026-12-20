/* ==========================================================================
   SCHONO – Home / Landing Page Interactions
   ========================================================================== */

(function () {
  "use strict";

  document.addEventListener("DOMContentLoaded", function () {
    const navbar = document.getElementById("homeNavbar");
    if (navbar) {
      const onScroll = function () {
        navbar.classList.toggle("scrolled", window.scrollY > 24);
      };
      onScroll();
      window.addEventListener("scroll", onScroll, { passive: true });
    }

    // Close mobile navbar after clicking an in-page link
    const navCollapse = document.getElementById("homeNavMenu");
    if (navCollapse && window.bootstrap) {
      navCollapse.querySelectorAll("a.nav-link").forEach(function (link) {
        link.addEventListener("click", function () {
          if (navCollapse.classList.contains("show")) {
            const instance = window.bootstrap.Collapse.getInstance(navCollapse);
            if (instance) instance.hide();
          }
        });
      });
    }

    // Subtle scroll reveal using IntersectionObserver
    const revealEls = document.querySelectorAll(".reveal");
    if (!revealEls.length) return;
    if ("IntersectionObserver" in window) {
      const observer = new IntersectionObserver(
        function (entries) {
          entries.forEach(function (entry) {
            if (entry.isIntersecting) {
              entry.target.classList.add("visible");
              observer.unobserve(entry.target);
            }
          });
        },
        { threshold: 0.12, rootMargin: "0px 0px -30px 0px" }
      );
      revealEls.forEach(function (el) { observer.observe(el); });
    } else {
      revealEls.forEach(function (el) { el.classList.add("visible"); });
    }
  });
})();
