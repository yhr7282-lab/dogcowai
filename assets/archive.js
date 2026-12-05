/* 날짜별 목록의 공개 제목만 검색한다. 검색어를 저장하거나 전송하지 않는다. */
(function () {
  "use strict";
  var f = document.querySelector("#archive-filter");
  if (!f) return;
  var q = f.elements.namedItem("q"), sec = f.elements.namedItem("section");
  var status = f.querySelector('[role="status"]');
  function norm(s) {
    return s.normalize("NFKC").toLowerCase().replace(/[\u00ad\u200b\u2060]/g, "").replace(/\s+/g, " ").trim();
  }
  var days = Array.from(document.querySelectorAll("main section.day"), function (day) {
    return {el: day, rows: Array.from(day.querySelectorAll("li[data-sec]"), function (el) {
      return {el: el, name: norm(el.querySelector(".t").textContent), section: el.dataset.sec};
    })};
  });
  function filter() {
    var query = norm(q.value), section = sec.value, n = 0;
    var tokens = query ? query.split(" ") : [];
    days.forEach(function (d) {
      var count = 0;
      d.rows.forEach(function (r) {
        var match = (!section || r.section === section) && tokens.every(function (token) { return r.name.includes(token); });
        r.el.hidden = !match;
        if (match) count++;
      });
      d.el.hidden = Boolean(query || section) && count === 0;
      n += count;
    });
    status.textContent = !query && !section ? "" : n ? "기사 " + n + "건" : "조건에 맞는 기사가 없습니다.";
  }
  q.addEventListener("input", function (event) { if (!event.isComposing) filter(); });
  q.addEventListener("compositionend", filter);
  sec.addEventListener("change", filter);
  f.addEventListener("submit", function (event) { event.preventDefault(); filter(); });
  f.addEventListener("reset", function (event) {
    event.preventDefault(); q.value = ""; sec.value = ""; filter(); q.focus();
  });
  f.hidden = false;
})();
