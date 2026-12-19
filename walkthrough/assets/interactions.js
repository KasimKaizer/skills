"use strict";
(() => {
  const all = (selector, root = document) => Array.from(root.querySelectorAll(selector));
  const byId = id => document.getElementById(id);
  const nodes = all('button[data-lines]');
  const lines = all('.line[data-nodes]:not([data-nodes=""])');
  const ids = el => el.dataset.nodes.split(" ");
  let selection = null;
  const stageLinks = new Map();
  for (const line of lines) {
    const source = line.closest(".source");
    if (stageLinks.has(source)) continue;
    const link = document.createElement("a");
    link.textContent = "Show stage";
    source.firstElementChild.append(link);
    stageLinks.set(source, link);
  }

  function highlight() {
    const active = new Set(all(".step:not([hidden])").flatMap(ids));
    for (const node of nodes) {
      node.classList.toggle("executing", active.has(node.id));
      node.classList.toggle("inspecting", node.id === selection);
      node.setAttribute("aria-pressed", String(node.id === selection));
    }
    for (const [source, link] of stageLinks) {
      if (selection && byId(selection).dataset.lines.startsWith(source.id + ":")) {
        link.href = "#" + selection;
        link.title = byId(selection).textContent;
      } else {
        link.removeAttribute("href");
        link.removeAttribute("title");
      }
    }
    for (const line of lines) {
      line.classList.toggle("executing", ids(line).some(id => active.has(id)));
      line.classList.toggle("inspecting", ids(line).includes(selection));
    }
  }

  function inspect(id) {
    selection = id === selection ? null : id;
    highlight();
  }

  for (const node of nodes) node.onclick = event => {
    const line = lines.find(el => ids(el).includes(node.id));
    const bounds = line.getBoundingClientRect();
    const jump = event.isTrusted && selection !== node.id &&
      (!bounds.height || bounds.top < header.offsetHeight || bounds.bottom > innerHeight);
    if (jump) enter("#" + line.closest(".source").id);
    inspect(node.id);
    if (jump) reveal(line, "center");
  };
  for (const line of lines) {
    line.tabIndex = 0;
    line.setAttribute("role", "button");
    line.title = "Inspect: " + ids(line).map(id => byId(id).textContent).join(", ");
    line.onclick = () => {
      const targets = ids(line);
      inspect(targets[targets.indexOf(selection) + 1] || selection);
    };
    line.onkeydown = e => {
      if (e.key === " " || e.key === "Enter") {
        e.preventDefault();
        line.click();
      }
    };
  }

  for (const trace of all(".trace")) {
    const steps = all(".step", trace);
    const controls = trace.querySelector(".controls");
    const [prev, next, reset] = all("button", controls);
    controls.hidden = false;
    let current = 0;
    function show(i) {
      if (i < 0 || i >= steps.length) return;
      current = i;
      steps.forEach((step, index) => step.hidden = index !== current);
      prev.setAttribute("aria-disabled", String(i === 0));
      next.setAttribute("aria-disabled", String(i === steps.length - 1));
      highlight();
    }
    prev.onclick = () => show(current - 1);
    next.onclick = () => show(current + 1);
    reset.onclick = () => show(0);
    show(0);
  }
  highlight();

  for (const quiz of all(".quiz")) {
    const choices = all("button", quiz);
    const feedback = all("p", quiz);
    const retry = document.createElement("button");
    retry.textContent = "Retry";
    quiz.append(retry);
    function choose(index) {
      choices.forEach((button, i) => {
        button.setAttribute("aria-pressed", String(index === i));
        feedback[i].hidden = index !== i;
      });
      retry.hidden = index === -1;
    }
    choices.forEach((button, i) => {
      button.onclick = () => choose(i);
      feedback[i].setAttribute("role", "status");
    });
    retry.onclick = () => {
      choose(-1);
      choices[0].focus();
    };
    choose(-1);
  }

  const header = document.querySelector("header");
  const menu = header.querySelector("details");
  const back = header.querySelector("button");
  const links = all("nav a", header);
  const sections = links.map(a => byId(a.hash.slice(1)));
  const wide = matchMedia("(min-width: 1240px)");
  function layout() {
    menu.classList.toggle("rail", wide.matches);
    menu.open = wide.matches;
  }
  wide.addEventListener("change", layout);
  layout();
  for (const section of sections) {
    const heading = section.querySelector("h2");
    const anchor = document.createElement("a");
    anchor.href = "#" + section.id;
    anchor.textContent = "#";
    anchor.className = "permalink";
    anchor.setAttribute("aria-label", "Link to " + heading.textContent);
    heading.append(anchor);
  }
  let current = -1;
  function orient() {
    let index = 0;
    for (let i = 1; i < sections.length; ++i) {
      if (sections[i].getBoundingClientRect().top <= header.offsetHeight + 40) index = i;
    }
    if (scrollY && scrollY + innerHeight >= document.documentElement.scrollHeight - 1)
      index = sections.length - 1;
    if (current === index) return;
    current = index;
    links.forEach((a, i) => a.setAttribute("aria-current", i === index ? "location" : "false"));
    if (wide.matches) links[index].scrollIntoView({block:"nearest"});
    const locationLabel = sections[index].classList.contains("opening")
      ? "Overview" : links[index].textContent;
    header.querySelector(".location").textContent = locationLabel;
    for (const [el, i] of [[".earlier", index - 1], [".later", index + 1]]) {
      const arrow = header.querySelector(el);
      arrow.hidden = !links[i];
      if (links[i]) arrow.href = links[i].hash;
    }
  }
  addEventListener("scroll", orient, {passive: true});
  addEventListener("resize", orient);
  orient();

  // Browser history selects a reading context. Live execution and answers
  // belong to the lesson, not to a particular visit.
  history.scrollRestoration = "manual";
  const visits = new Map();
  let visit = 0, serial = 0;
  history.replaceState({visit}, "");
  function remember() {
    const focus = document.activeElement;
    // Preserve the on-screen reading position if a resize or disclosure
    // changes the height above the link while the reader is away.
    const rect = focus.getBoundingClientRect();
    const anchor = focus.closest("main") && rect.height &&
      rect.bottom > header.offsetHeight && rect.top < innerHeight ? focus : null;
    visits.set(visit, {y: scrollY, selection, focus, anchor, top: rect.top});
  }
  function enter(hash) {
    remember();
    visit = ++serial;
    history.pushState({visit}, "", hash);
    back.hidden = false;
  }
  function reveal(target, block = "start") {
    for (let el = target.parentElement; el; el = el.parentElement) {
      if (el.tagName === "DETAILS") el.open = true;
    }
    if (!target.hasAttribute("tabindex") && target.tabIndex < 0) target.tabIndex = -1;
    target.focus({preventScroll:true});
    target.scrollIntoView({block, inline:"nearest"});
  }
  back.onclick = () => history.back();
  document.addEventListener("click", event => {
    const a = event.target.closest('a[href^="#"]');
    if (!wide.matches && (!menu.contains(event.target) || a)) menu.open = false;
    if (!a || event.button || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    const target = byId(a.hash.slice(1));
    if (!target) return;
    event.preventDefault();
    enter(a.hash);
    reveal(target);
    orient();
  });
  document.addEventListener("keydown", event => {
    if (event.key === "Escape" && menu.open && !wide.matches) {
      menu.open = false;
      menu.querySelector("summary").focus();
    }
  });
  addEventListener("popstate", event => {
    remember();
    visit = event.state?.visit ?? ++serial;
    const saved = visits.get(visit);
    back.hidden = !visit;
    menu.open = wide.matches;
    if (saved) {
      selection = saved.selection && byId(saved.selection) ? saved.selection : null;
      highlight();
      saved.focus?.focus({preventScroll:true});
      const rect = saved.anchor?.getBoundingClientRect();
      scrollTo(0, rect?.height ? scrollY + rect.top - saved.top : saved.y);
    } else {
      const target = byId(location.hash.slice(1));
      if (target) reveal(target);
    }
    orient();
  });

  // Sandboxed srcdoc has an opaque origin. Accept only a bounded height from
  // this document's own frame window, never markup or navigation commands.
  const frames = all("iframe[sandbox]");
  if (frames.length) addEventListener("message", event => {
    const height = event.data?.walkthroughHeight;
    if (event.origin !== "null" || !Number.isSafeInteger(height) || height < 1) return;
    const frame = frames.find(el => el.contentWindow === event.source);
    if (frame) frame.style.height = Math.min(height, 4096) + "px";
  });
  for (const frame of frames) {
    const request = () => frame.contentWindow.postMessage("measure", "*");
    frame.addEventListener("load", request);
    request();
  }
})();
