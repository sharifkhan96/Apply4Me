/* Runs on the event page after collector.js. CONFIG = {api, key}. */
var A4M = window.__A4M;
function toast(html, tone) {
  var old = document.getElementById("a4m-toast");
  if (old) old.remove();
  var box = document.createElement("div");
  box.id = "a4m-toast";
  box.setAttribute("style", [
    "position:fixed", "z-index:2147483647", "right:20px", "bottom:20px", "max-width:340px",
    "padding:16px 18px", "border-radius:18px", "font:500 14px/1.45 -apple-system,Inter,Segoe UI,sans-serif",
    "color:#fff", "box-shadow:0 20px 50px -12px rgba(20,10,60,.45)",
    "background:" + (tone === "error" ? "linear-gradient(135deg,#e5484d,#b4232a)"
      : "linear-gradient(135deg,#6e56cf 0%,#d6409f 100%)"),
  ].join(";"));
  box.innerHTML = '<div style="font-weight:700;margin-bottom:4px;letter-spacing:-.01em">Apply4Me</div>' + html +
    '<div style="margin-top:10px;font-size:12px;opacity:.8;cursor:pointer" onclick="this.parentNode.remove()">Dismiss</div>';
  document.body.appendChild(box);
}
function mark(key, color) {
  var els = (A4M.refs()[key] || []);
  els.forEach(function (el) {
    var target = el.type === "radio" || el.type === "checkbox" ? (el.closest("label") || el.parentElement) : el;
    if (target && target.style) { target.style.outline = "2px solid " + color; target.style.outlineOffset = "2px"; target.style.borderRadius = "6px"; }
  });
}
var fields = A4M.collect();
if (!fields.length) {
  toast("No form fields on this page yet. Open the registration form first, then click the bookmarklet again.", "error");
} else {
  toast("Filling " + fields.length + " fields…");
  fetch(CONFIG.api + "/api/autofill/map/", {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-Autofill-Key": CONFIG.key },
    body: JSON.stringify({ url: location.href, title: document.title, fields: fields }),
  }).then(function (r) { return r.json().then(function (j) { return { ok: r.ok, body: j }; }); })
    .then(function (res) {
      if (!res.ok) { toast(res.body.detail || "Something went wrong.", "error"); return; }
      var result = A4M.fill(res.body.values);
      result.filled.forEach(function (k) { mark(k, "#30a46c"); });
      res.body.missing.forEach(function (m) { mark(m.key, "#f5a524"); });
      res.body.files.forEach(function (k) { mark(k, "#3e63dd"); });
      var parts = ["<b>" + result.filled.length + "</b> fields filled"];
      if (res.body.missing.length) parts.push("<b>" + res.body.missing.length + "</b> need you (orange)");
      if (res.body.files.length) parts.push("attach your CV (blue)");
      toast((res.body.name ? "Hey " + res.body.name + "! " : "") + parts.join(" · ") +
        ".<br>Check everything, then press the site's submit button.");
    })
    .catch(function () {
      toast("Couldn't reach Apply4Me at " + CONFIG.api + ". Is it running? Some sites also block this.", "error");
    });
}
