/** Phone menu and keyboard access to sideways-scrolling blocks. The markup comes from scripts/emit_pages.py. */
(function () {
  const toggle = document.querySelector(".nav-toggle");
  const nav = document.getElementById("site-nav");
  const content = document.querySelector(".content");
  const wide = window.matchMedia("(min-width: 980px)");

  function setOpen(open) {
    document.body.classList.toggle("nav-open", open);
    toggle.setAttribute("aria-expanded", open ? "true" : "false");
    toggle.setAttribute("aria-label", open ? "Close menu" : "Open menu");
    /* The page behind the open menu stays out of the tab order and the accessibility tree. */
    if (content) content.inert = open;
  }

  function isOpen() {
    return document.body.classList.contains("nav-open");
  }

  if (toggle && nav) {
    toggle.addEventListener("click", () => setOpen(!isOpen()));
    nav.addEventListener("click", (ev) => {
      if (isOpen() && ev.target.closest && ev.target.closest("a")) setOpen(false);
    });
    document.addEventListener("keydown", (ev) => {
      if (ev.key === "Escape" && isOpen()) {
        setOpen(false);
        toggle.focus();
      }
    });
    wide.addEventListener("change", () => {
      if (wide.matches && isOpen()) setOpen(false);
    });
    /* A page restored from the back/forward cache must not come back with the menu open. */
    window.addEventListener("pageshow", (ev) => {
      if (ev.persisted && isOpen()) setOpen(false);
    });
  }

  /* Tables and diagrams scroll sideways on narrow screens. Make them focusable only while they overflow. */
  const scrollers = document.querySelectorAll(".table-wrap, pre.diagram");
  function markScrollers() {
    scrollers.forEach((el) => {
      if (el.scrollWidth > el.clientWidth + 1) el.setAttribute("tabindex", "0");
      else el.removeAttribute("tabindex");
    });
  }
  if (scrollers.length) {
    let queued = false;
    const schedule = () => {
      if (queued) return;
      queued = true;
      requestAnimationFrame(() => {
        queued = false;
        markScrollers();
      });
    };
    markScrollers();
    window.addEventListener("resize", schedule);
    if (document.fonts && document.fonts.ready) document.fonts.ready.then(schedule);
  }
})();
