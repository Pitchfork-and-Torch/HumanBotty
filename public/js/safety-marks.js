/* Phase 1 checklist marks. A mark is a reminder. It does not certify the build. */
(function (root, factory) {
  var api = factory();
  if (typeof module === "object" && module.exports) {
    module.exports = api;
  }
  root.HumanBottyMarks = api;
  if (typeof document !== "undefined" && document.getElementById) {
    var boot = function () {
      api.bind(document);
    };
    if (document.readyState === "loading") {
      document.addEventListener("DOMContentLoaded", boot);
    } else {
      boot();
    }
  }
})(typeof globalThis !== "undefined" ? globalThis : this, function () {
  var KEY = "humanbotty.jonbailey.xyz:safety-v1";
  var IDS = ["estop", "grounds", "caps", "stops", "edges", "strain", "indicator"];

  function normalize(raw) {
    var list = raw;
    if (typeof raw === "string") {
      if (!raw) return [];
      try {
        list = JSON.parse(raw);
      } catch (err) {
        return [];
      }
    }
    if (!Array.isArray(list)) return [];
    var seen = {};
    for (var i = 0; i < list.length; i++) {
      var item = list[i];
      if (typeof item === "string" && IDS.indexOf(item) !== -1) seen[item] = true;
    }
    var out = [];
    for (var j = 0; j < IDS.length; j++) {
      if (seen[IDS[j]]) out.push(IDS[j]);
    }
    return out;
  }

  function toggle(ids, id) {
    var current = normalize(ids);
    if (IDS.indexOf(id) === -1) return current;
    if (current.indexOf(id) !== -1) {
      return current.filter(function (item) {
        return item !== id;
      });
    }
    return normalize(current.concat([id]));
  }

  function label(ids) {
    var n = normalize(ids).length;
    return (
      n +
      " of 7 marked on this device. A mark is a reminder. It does not certify the build."
    );
  }

  function load(storage) {
    try {
      return normalize(storage.getItem(KEY));
    } catch (err) {
      return [];
    }
  }

  function save(storage, ids) {
    try {
      storage.setItem(KEY, JSON.stringify(normalize(ids)));
    } catch (err) {
      /* Private mode or a full disk leaves the last paint on screen. */
    }
  }

  function bind(doc) {
    var list = doc.getElementById("safety-marks");
    var progress = doc.getElementById("safety-progress");
    var clearBtn = doc.getElementById("safety-clear");
    if (!list || !progress) return;
    var view = doc.defaultView;
    var storage = view && view.localStorage;
    if (!storage) return;
    var state = load(storage);

    function paint() {
      var buttons = list.querySelectorAll("button[data-mark]");
      for (var i = 0; i < buttons.length; i++) {
        var btn = buttons[i];
        var on = state.indexOf(btn.getAttribute("data-mark")) !== -1;
        btn.setAttribute("aria-pressed", on ? "true" : "false");
      }
      progress.textContent = label(state);
    }

    list.addEventListener("click", function (ev) {
      var target = ev.target;
      var btn = target && target.closest ? target.closest("button[data-mark]") : null;
      if (!btn || !list.contains(btn)) return;
      state = toggle(state, btn.getAttribute("data-mark"));
      save(storage, state);
      paint();
    });

    if (clearBtn) {
      clearBtn.addEventListener("click", function () {
        state = [];
        save(storage, state);
        paint();
      });
    }

    paint();
  }

  return {
    KEY: KEY,
    IDS: IDS,
    normalize: normalize,
    toggle: toggle,
    label: label,
    load: load,
    save: save,
    bind: bind,
  };
});
