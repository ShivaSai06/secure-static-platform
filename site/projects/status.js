// Asks each project what it is running right now. The page is complete without
// this script; it only fills in the "Right now" panel.
(function () {
  "use strict";

  function show(id, tone, state, detail) {
    var pill = document.getElementById(id);
    var build = document.getElementById(id + "-build");
    if (!pill || !build) return;
    pill.className = "pill " + tone;
    pill.textContent = state;
    build.textContent = detail;
  }

  function read(url) {
    return fetch(url, { cache: "no-store", signal: AbortSignal.timeout(8000) }).then(function (response) {
      if (!response.ok) throw new Error(String(response.status));
      return response.json();
    });
  }

  function shortCommit(value) {
    return typeof value === "string" && /^[0-9a-f]{7,40}$/.test(value) ? value.slice(0, 7) : "unknown";
  }

  var checks = [
    read("/version.json").then(function (site) {
      show("live-static", "ok", "Serving", "commit " + shortCommit(site.commit) + " published from main");
    }).catch(function () {
      show("live-static", "warn", "Unknown", "version file not readable from here");
    }),
    read("https://app.ju25.uk/api/info").then(function (app) {
      show("live-app", "ok", "Running", "version " + String(app.version) + ", commit " + shortCommit(app.commit) + ", " + String(app.runtime));
    }).catch(function () {
      show("live-app", "warn", "Not answering", "it may be stopped between demonstrations; the evidence stays on GitHub");
    }),
  ];

  Promise.all(checks).then(function () {
    var stamp = document.getElementById("live-time");
    if (stamp) stamp.textContent = "Checked by your browser at " + new Date().toISOString().slice(0, 19).replace("T", " ") + " UTC. Badges come from GitHub.";
  });
})();
