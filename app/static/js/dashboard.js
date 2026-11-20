// Dashboard quick search. Results are rendered with textContent / DOM nodes,
// never innerHTML, so ticket titles cannot inject markup (DOM-XSS safe).
(function () {
  "use strict";
  var input = document.getElementById("apiSearchInput");
  var area = document.getElementById("searchResultsArea");
  var countSpan = document.getElementById("searchResultCount");
  var itemsDiv = document.getElementById("searchItems");
  if (!input || !area) return;

  function clearNode(node) {
    while (node.firstChild) node.removeChild(node.firstChild);
  }

  function render(data) {
    area.style.display = "block";
    clearNode(itemsDiv);
    if (!data.results) {
      countSpan.textContent = data.error ? "Search failed: " + data.error : "Search failed.";
      return;
    }
    countSpan.textContent = "Search returned " + data.count + " result(s) for: “" + data.query + "”";
    data.results.forEach(function (r) {
      var row = document.createElement("div");
      row.className = "search-row";
      var link = document.createElement("a");
      link.href = "/tickets/" + encodeURIComponent(r.id);
      link.className = "search-link";
      link.textContent = "#" + r.id + " - " + r.title;
      var badge = document.createElement("span");
      badge.className = "badge badge-" + String(r.status).toLowerCase().replace(/[^a-z]/g, "");
      badge.style.marginLeft = "0.5rem";
      badge.textContent = r.status;
      row.appendChild(link);
      row.appendChild(badge);
      itemsDiv.appendChild(row);
    });
  }

  function search() {
    var q = input.value.trim();
    if (!q) return;
    fetch("/api/v1/tickets/search?q=" + encodeURIComponent(q), { credentials: "same-origin" })
      .then(function (res) { return res.json(); })
      .then(render)
      .catch(function () { render({ error: "network error" }); });
  }

  function reset() {
    area.style.display = "none";
    input.value = "";
  }

  document.getElementById("apiSearchBtn").addEventListener("click", search);
  document.getElementById("apiSearchClear").addEventListener("click", reset);
  input.addEventListener("keydown", function (e) { if (e.key === "Enter") search(); });
})();
