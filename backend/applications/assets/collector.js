/* Apply4Me field scanner. Used by the headless browser and the autofill bookmarklet.
 * window.__A4M.collect() -> [{key, name, label, type, required, options}]
 * window.__A4M.fill({key: value}) -> {filled: [...], skipped: [...]}
 * window.__A4M.advance() -> "submit" | "next" | null (clicks the button it found)
 */
(function () {
  if (window.__A4M) return;
  var SKIP = { hidden: 1, submit: 1, button: 1, image: 1, reset: 1, search: 1, password: 1 };
  var refs = {};

  function clean(t) { return (t || "").replace(/\s+/g, " ").replace(/[*:]+\s*$/, "").trim(); }
  function visible(el) {
    if (!el) return false;
    var style = window.getComputedStyle(el);
    if (style.display === "none" || style.visibility === "hidden") return false;
    if (el.type === "radio" || el.type === "checkbox" || el.type === "file") return true; // often visually hidden
    return el.getClientRects().length > 0;
  }
  function textOf(id) { var n = id && document.getElementById(id.split(" ")[0]); return n ? clean(n.innerText || n.textContent) : ""; }

  function ownLabel(el) {
    if (el.id) {
      var l = document.querySelector('label[for="' + CSS.escape(el.id) + '"]');
      if (l && clean(l.innerText)) return clean(l.innerText);
    }
    var wrap = el.closest("label");
    if (wrap && clean(wrap.innerText)) return clean(wrap.innerText);
    return clean(el.getAttribute("aria-label")) || textOf(el.getAttribute("aria-labelledby")) ||
      clean(el.getAttribute("placeholder")) || clean(el.getAttribute("title"));
  }

  function questionText(el, exclude) {
    var group = el.closest('fieldset,[role="radiogroup"],[role="group"],[role="listitem"],[data-automation-id="questionItem"]');
    if (group) {
      var legend = group.querySelector("legend");
      if (legend && clean(legend.innerText)) return clean(legend.innerText);
      var lab = clean(group.getAttribute("aria-label")) || textOf(group.getAttribute("aria-labelledby"));
      if (lab) return lab;
      var heading = group.querySelector('[role="heading"],[data-automation-id="questionTitle"],h1,h2,h3,h4,h5,h6');
      if (heading && clean(heading.innerText)) return clean(heading.innerText);
    }
    var node = el.parentElement;
    for (var depth = 0; node && depth < 6; depth++, node = node.parentElement) {
      var lines = (node.innerText || "").split("\n").map(clean).filter(function (s) {
        return s && s.length < 250 && exclude.indexOf(s) === -1;
      });
      if (lines.length) return lines[0];
    }
    return clean(el.name || "").replace(/[_-]+/g, " ");
  }

  function isRequired(el) {
    return el.required || el.getAttribute("aria-required") === "true" ||
      !!(el.closest('[aria-required="true"]'));
  }

  function collect() {
    refs = {};
    var fields = [], groups = {}, n = 0;
    var nodes = document.querySelectorAll('input, select, textarea, [role="radio"], [role="checkbox"]');
    Array.prototype.forEach.call(nodes, function (el) {
      var tag = el.tagName.toLowerCase();
      var role = el.getAttribute("role");
      var type = tag === "input" ? (el.type || "text").toLowerCase() : (role || tag);
      if (SKIP[type] || el.disabled || !visible(el)) return;
      if (role && tag === "input") type = el.type;  // real input with a role attribute

      if (type === "radio" || type === "checkbox") {
        var container = el.closest('[role="radiogroup"],[role="group"],fieldset,[data-automation-id="questionItem"]');
        var gname = el.name || (container ? "grp" + Array.prototype.indexOf.call(document.querySelectorAll('[role="radiogroup"],[role="group"],fieldset,[data-automation-id="questionItem"]'), container) : "");
        var optLabel = ownLabel(el) || clean(el.getAttribute("data-value")) || clean(el.value);
        var siblings = gname ? document.querySelectorAll(el.name ? 'input[name="' + CSS.escape(el.name) + '"]' : "[data-a4m-none]") : [];
        var single = type === "checkbox" && !container && siblings.length <= 1;
        if (single) {
          var key1 = "a4m-" + (n++);
          refs[key1] = [el];
          fields.push({ key: key1, name: el.name || key1, label: optLabel || questionText(el, []), type: "checkbox",
            required: isRequired(el), options: [{ value: "on", label: optLabel }] });
          return;
        }
        var g = groups[type + ":" + gname];
        if (!g) {
          var gkey = "a4m-" + (n++);
          g = { key: gkey, name: el.name || gkey, label: "", type: type === "radio" ? "radio" : "checkbox_group",
                required: false, options: [], _first: el, _labels: [] };
          groups[type + ":" + gname] = g;
          refs[gkey] = [];
          fields.push(g);
        }
        refs[g.key].push(el);
        g.options.push({ value: String(g.options.length), label: optLabel });
        g._labels.push(optLabel);
        g.required = g.required || isRequired(el);
        return;
      }

      var key = "a4m-" + (n++);
      refs[key] = [el];
      var f = { key: key, name: el.name || key, label: ownLabel(el) || questionText(el, []),
                type: tag === "select" ? "select" : tag === "textarea" ? "textarea" : type,
                required: isRequired(el), placeholder: el.getAttribute("placeholder") || "",
                html_id: el.id || "" };
      if (tag === "select") {
        f.options = Array.prototype.filter.call(el.options, function (o) { return !o.disabled; })
          .map(function (o) { return { value: o.value, label: clean(o.text) }; });
        f.multiple = el.multiple;
      }
      fields.push(f);
    });
    fields.forEach(function (f) {
      if (f._first) { f.label = questionText(f._first, f._labels); delete f._first; delete f._labels; }
    });
    return fields;
  }

  function setNative(el, value) {
    var proto = el.tagName === "TEXTAREA" ? HTMLTextAreaElement.prototype :
      el.tagName === "SELECT" ? HTMLSelectElement.prototype : HTMLInputElement.prototype;
    var setter = Object.getOwnPropertyDescriptor(proto, "value").set;
    el.focus();
    setter.call(el, value);
    el.dispatchEvent(new Event("input", { bubbles: true }));
    el.dispatchEvent(new Event("change", { bubbles: true }));
    el.dispatchEvent(new Event("blur", { bubbles: true }));
  }
  function isChecked(el) { return el.checked === true || el.getAttribute("aria-checked") === "true"; }

  function fill(values) {
    var filled = [], skipped = [];
    Object.keys(values).forEach(function (key) {
      var els = refs[key], value = values[key];
      if (!els || !els.length || value === null || value === undefined || value === "") { skipped.push(key); return; }
      var el = els[0], type = (el.type || el.getAttribute("role") || "").toLowerCase();
      try {
        if (els.length > 1 || type === "radio" || (type === "checkbox" && Array.isArray(value))) {
          var wanted = (Array.isArray(value) ? value : [value]).map(String);
          els.forEach(function (opt, i) {
            var want = wanted.indexOf(String(i)) !== -1;
            if (want !== isChecked(opt) && (want || type !== "radio")) opt.click();
          });
        } else if (type === "checkbox") {
          if (!!value !== isChecked(el)) el.click();
        } else if (type === "file") {
          skipped.push(key); return;  // browsers forbid scripts from choosing files
        } else {
          setNative(el, String(value));
        }
        filled.push(key);
      } catch (e) { skipped.push(key); }
    });
    return { filled: filled, skipped: skipped };
  }

  var SUBMIT_RE = /^(submit|send|register|register now|rsvp|apply|apply now|confirm|complete|finish|request to join|join|join event|get tickets?|reserve|book|sign up|one-click rsvp|done)\b/i;
  var NEXT_RE = /^(next|continue|weiter|suivant)\b/i;

  function buttons() {
    return Array.prototype.filter.call(
      document.querySelectorAll('button, input[type="submit"], [role="button"], a[role="button"]'), visible);
  }
  function label(b) { return clean(b.innerText || b.value || b.getAttribute("aria-label") || ""); }

  function advance(dryRun) {
    var list = buttons(), next = null, submit = null;
    list.forEach(function (b) {
      var t = label(b);
      if (!submit && SUBMIT_RE.test(t)) submit = b;
      if (!next && NEXT_RE.test(t)) next = b;
    });
    if (!submit && !next) submit = list.filter(function (b) { return b.type === "submit"; })[0] || null;
    var target = next || submit;
    if (!target) return null;
    if (!dryRun) target.click();
    return target === next ? "next" : "submit";
  }

  function fileInputs() {
    return Object.keys(refs).filter(function (k) { return refs[k][0] && refs[k][0].type === "file"; });
  }

  window.__A4M = { collect: collect, fill: fill, advance: advance, refs: function () { return refs; }, fileInputs: fileInputs };
})();
