// Asks each project what it is running right now. The page is complete without
// this script; it only fills in the live column.
(function () {
  "use strict";

  function show(id, tone, state, detail) {
    var cell = document.getElementById(id);
    if (!cell) return;
    var label = cell.querySelector(".state");
    label.className = "state " + tone;
    label.textContent = state;
    cell.querySelector(".build").textContent = detail;
  }

  function read(url) {
    return fetch(url, { cache: "no-store", signal: AbortSignal.timeout(8000) }).then(function (response) {
      if (!response.ok) throw new Error(response.status);
      return response.json();
    });
  }

  read("/version.json").then(function (site) {
    show("live-static", "ok", "Serving", "commit " + site.commit.slice(0, 7));
  }).catch(function () {
    show("live-static", "turn", "Unknown", "version file not readable here");
  });

  read("https://app.ju25.uk/api/info").then(function (app) {
    show("live-app", "ok", "Running", "version " + app.version + ", commit " + app.commit.slice(0, 7));
  }).catch(function () {
    show("live-app", "turn", "Not answering", "it may be stopped between demonstrations");
  });
})();
