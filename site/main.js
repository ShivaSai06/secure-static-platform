// Marks the navigation link for the section being read. The page works
// fully without this script.
(function () {
  "use strict";

  var links = Array.from(document.querySelectorAll('nav a[href^="#"]'));
  if (!links.length || !("IntersectionObserver" in window)) return;

  var observer = new IntersectionObserver(function (entries) {
    entries.forEach(function (entry) {
      if (!entry.isIntersecting) return;
      links.forEach(function (link) {
        if (link.hash === "#" + entry.target.id) {
          link.setAttribute("aria-current", "true");
        } else {
          link.removeAttribute("aria-current");
        }
      });
    });
  }, { rootMargin: "-30% 0px -60% 0px" });

  links.forEach(function (link) {
    var section = document.getElementById(link.hash.slice(1));
    if (section) observer.observe(section);
  });
})();
