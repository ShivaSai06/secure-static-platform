// Progressive enhancement for every page. Without this script all content is
// still visible: explorers show every panel, the system map shows every caption.
(function () {
  "use strict";

  // 1. Highlight the navigation or contents link for the section being read.
  function trackSections(selector) {
    var links = Array.from(document.querySelectorAll(selector));
    if (!links.length || !("IntersectionObserver" in window)) return;
    var observer = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (!entry.isIntersecting) return;
        links.forEach(function (link) {
          if (link.hash === "#" + entry.target.id) link.setAttribute("aria-current", "true");
          else link.removeAttribute("aria-current");
        });
      });
    }, { rootMargin: "-30% 0px -60% 0px" });
    links.forEach(function (link) {
      var section = document.getElementById(link.hash.slice(1));
      if (section) observer.observe(section);
    });
  }
  trackSections('.bar nav a[href^="#"]');
  trackSections('.toc a[href^="#"]');

  // 2. Explorers: a list of links to panels becomes an accessible tab set with
  //    previous and next controls. Panels may name a step on a request path.
  Array.from(document.querySelectorAll("[data-explorer]")).forEach(function (root) {
    var list = root.querySelector(".explorer-list");
    var tabs = Array.from(list.querySelectorAll("a[href^='#']"));
    var panels = tabs.map(function (tab) { return document.getElementById(tab.hash.slice(1)); });
    var chips = Array.from(root.querySelectorAll(".path [data-step]"));
    if (!tabs.length || panels.indexOf(null) !== -1) return;

    list.setAttribute("role", "tablist");
    list.setAttribute("aria-orientation", "vertical");
    Array.from(list.children).forEach(function (item) { item.setAttribute("role", "presentation"); });

    function select(index, focus) {
      tabs.forEach(function (tab, i) {
        var on = i === index;
        tab.setAttribute("aria-selected", on ? "true" : "false");
        tab.tabIndex = on ? 0 : -1;
        panels[i].hidden = !on;
      });
      var current = Number(panels[index].getAttribute("data-step"));
      chips.forEach(function (chip) {
        var step = Number(chip.getAttribute("data-step"));
        chip.classList.toggle("on", step === current);
        chip.classList.toggle("done", step < current);
      });
      if (focus) tabs[index].focus();
    }

    tabs.forEach(function (tab, i) {
      tab.setAttribute("role", "tab");
      tab.id = tab.id || panels[i].id + "-tab";
      tab.setAttribute("aria-controls", panels[i].id);
      panels[i].setAttribute("role", "tabpanel");
      panels[i].setAttribute("aria-labelledby", tab.id);
      panels[i].tabIndex = 0;
      tab.addEventListener("click", function (event) {
        event.preventDefault();
        select(i, false);
      });
      tab.addEventListener("keydown", function (event) {
        var next = { ArrowDown: i + 1, ArrowRight: i + 1, ArrowUp: i - 1, ArrowLeft: i - 1, Home: 0, End: tabs.length - 1 }[event.key];
        if (next === undefined) return;
        event.preventDefault();
        select((next + tabs.length) % tabs.length, true);
      });

      var nav = document.createElement("div");
      nav.className = "explorer-nav";
      [["Previous", i - 1], ["Next", i + 1]].forEach(function (pair) {
        var target = pair[1];
        var button = document.createElement("button");
        button.type = "button";
        button.className = "btn ghost";
        if (target < 0 || target >= tabs.length) {
          button.disabled = true;
          button.textContent = pair[0];
        } else {
          button.textContent = pair[0] + ": " + tabs[target].querySelector(".name").textContent;
          button.addEventListener("click", function () { select(target, true); });
        }
        nav.appendChild(button);
      });
      panels[i].appendChild(nav);
    });

    var start = Math.max(0, tabs.findIndex(function (tab) { return tab.hash === location.hash; }));
    select(start, false);
  });

  // 3. System map: choosing a node shows its caption and lights its edges.
  Array.from(document.querySelectorAll("[data-map]")).forEach(function (root) {
    var nodes = Array.from(root.querySelectorAll(".node[data-node]"));
    var details = Array.from(root.querySelectorAll(".map-detail"));
    if (!nodes.length || !details.length) return;

    function show(name) {
      nodes.forEach(function (node) {
        var on = node.getAttribute("data-node") === name;
        node.classList.toggle("on", on);
        node.setAttribute("aria-pressed", on ? "true" : "false");
      });
      Array.from(root.querySelectorAll(".edge[data-for]")).forEach(function (edge) {
        edge.classList.toggle("on", edge.getAttribute("data-for").split(" ").indexOf(name) !== -1);
      });
      details.forEach(function (detail) { detail.hidden = detail.getAttribute("data-detail") !== name; });
    }

    nodes.forEach(function (node) {
      node.setAttribute("tabindex", "0");
      node.setAttribute("role", "button");
      node.addEventListener("click", function () { show(node.getAttribute("data-node")); });
      node.addEventListener("keydown", function (event) {
        if (event.key === "Enter" || event.key === " ") {
          event.preventDefault();
          show(node.getAttribute("data-node"));
        }
      });
    });
    show(nodes[0].getAttribute("data-node"));
  });

  // 4. Live response headers of this very page (same origin, allowed by the policy).
  var headerList = document.getElementById("live-headers");
  if (headerList && window.fetch) {
    var wanted = [
      "strict-transport-security", "content-security-policy", "x-content-type-options",
      "x-frame-options", "referrer-policy", "permissions-policy", "x-cache",
    ];
    fetch(location.pathname, { method: "HEAD", cache: "no-store" }).then(function (response) {
      var lines = wanted.map(function (name) {
        var value = response.headers.get(name);
        return name + ": " + (value === null ? "(not sent here)" : value);
      });
      headerList.textContent = "HTTP " + response.status + "\n" + lines.join("\n");
      var stamp = document.getElementById("live-headers-time");
      if (stamp) stamp.textContent = "Read by your browser at " + new Date().toISOString().slice(0, 19).replace("T", " ") + " UTC.";
    }).catch(function () {
      headerList.textContent = "Your browser could not read the headers.";
    });
  }
})();
