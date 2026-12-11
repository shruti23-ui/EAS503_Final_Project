// Highlights the navigation link for the section currently in view.
(function () {
  function init() {
    var links = Array.prototype.slice.call(document.querySelectorAll(".nav-links a"));
    var sections = links.map(function (link) {
      return document.querySelector(link.getAttribute("href"));
    });
    if (!links.length || sections.indexOf(null) !== -1) {
      return false;
    }

    var observer = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (!entry.isIntersecting) {
          return;
        }
        links.forEach(function (link) {
          link.classList.toggle("active", link.getAttribute("href") === "#" + entry.target.id);
        });
      });
    }, { rootMargin: "-35% 0px -60% 0px" });

    sections.forEach(function (section) {
      observer.observe(section);
    });
    return true;
  }

  var timer = setInterval(function () {
    if (init()) {
      clearInterval(timer);
    }
  }, 250);
})();
