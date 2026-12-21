"use strict";
// Only enhance when the reader is running the parent page's controls too.
(() => {
  const measure = () => parent.postMessage({
    walkthroughHeight: Math.ceil(document.body.getBoundingClientRect().height)
  }, "*");
  const observer = new ResizeObserver(measure);
  addEventListener("message", event => {
    if (event.source !== parent || event.data !== "measure") return;
    document.getElementById("wt-static")?.remove();
    observer.observe(document.body);
    measure();
  });
})();
