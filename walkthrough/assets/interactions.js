"use strict";
(() => {
  /**
   * @template {Element} T
   * @param {string} selector
   * @param {new () => T} type
   * @param {ParentNode} root
   */
  function all(selector, type, root = document) {
    /** @type {T[]} */
    const matches = [];
    for (const el of root.querySelectorAll(selector)) {
      if (el instanceof type) matches.push(el);
    }
    return matches;
  }
  /** @param {string} id */
  const byId = id => document.getElementById(id);
  const header = document.querySelector("header");
  const menu = header?.querySelector("details");
  const back = header?.querySelector("button");
  if (!header || !menu || !back) return;

  /** @param {HTMLElement} el */
  const ids = el => el.dataset.nodes?.split(" ") ?? [];
  /** @param {string} id */
  const sourceId = id => byId(id)?.dataset.lines?.split(":")[0];
  /** @param {HTMLElement} source */
  const origin = source => source.dataset.origin ?? source.id;

  // A workspace may cite a listing elsewhere in the article. Project only its
  // inert markup, before enhancing it; links still address the original.
  const traces = all("[data-trace]", HTMLElement);
  for (const trace of traces) {
    const workspace = trace.parentElement;
    if (!workspace?.matches(".workspace")) continue;
    const stages = all("button[data-lines]", HTMLButtonElement, workspace).map(node => node.id);
    const referenced = stages.concat(all(".step[data-nodes]", HTMLElement, trace).flatMap(ids)).map(sourceId);
    for (const id of new Set(referenced)) {
      const source = id && byId(id);
      if (!source || source.parentElement === workspace) continue;
      const copy = source.cloneNode(true);
      if (!(copy instanceof HTMLElement)) continue;
      copy.dataset.origin = source.id;
      copy.removeAttribute("id");
      for (const line of all("[id]", HTMLElement, copy)) {
        line.dataset.origin = line.id;
        line.removeAttribute("id");
      }
      trace.before(copy);
    }
  }

  /** @param {HTMLElement} trace @param {string[]} stages */
  function present(trace, stages) {
    const workspace = trace.parentElement;
    if (!workspace?.matches(".workspace")) return;
    const wanted = new Set(stages.map(sourceId));
    for (const source of all(":scope > [data-source]", HTMLElement, workspace)) {
      source.hidden = !wanted.has(origin(source));
      // The hint adds height. Include it before positioning the trace controls.
      const pre = source.querySelector("pre");
      if (!source.hidden && pre) markOverflow(pre);
    }
  }

  /** @param {HTMLElement} el */
  function markOverflow(el) {
    el.toggleAttribute("data-overflow", el.scrollWidth > el.clientWidth + 1);
  }
  const scrollers = all(".source pre, .scroll", HTMLElement);
  if (scrollers.length) {
    const checkOverflow = () => scrollers.forEach(markOverflow);
    const observer = new ResizeObserver(checkOverflow);
    for (const el of scrollers) observer.observe(el);
    addEventListener("resize", checkOverflow);
    document.fonts.addEventListener("loadingdone", checkOverflow);
    checkOverflow();
  }

  const nodes = all("button[data-lines]", HTMLButtonElement);
  for (const node of nodes) node.disabled = false;
  const lines = all('.line[data-nodes]:not([data-nodes=""])', HTMLElement);
  /** @type {string | null} */
  let selection = null;
  /** @type {Map<HTMLElement, HTMLAnchorElement>} */
  const stageLinks = new Map();
  for (const line of lines) {
    const source = line.closest(".source");
    if (!(source instanceof HTMLElement) || !source.firstElementChild || stageLinks.has(source)) continue;
    const link = document.createElement("a");
    link.textContent = "Show stage";
    source.firstElementChild.append(link);
    stageLinks.set(source, link);
  }

  // A link can reveal a second card without changing the live cursor.
  let reference = /** @type {HTMLElement | null} */ (null);
  /** @param {HTMLElement | null} target */
  function showReference(target) {
    if (reference) {
      reference.hidden = true;
      reference.removeAttribute("data-reference");
      select(selection);
    }
    reference = target?.matches(".step[data-nodes][hidden]") ? target : null;
    if (reference) {
      reference.hidden = false;
      reference.setAttribute("data-reference", "");
      const trace = reference.closest("[data-trace]");
      if (trace instanceof HTMLElement) present(trace, ids(reference));
    }
  }

  function highlight() {
    const live = all(".step[data-nodes]:not([hidden],[data-reference])", HTMLElement);
    const active = new Set(live.flatMap(ids));
    const cues = live.map(step => ({
      workspace: step.closest(".workspace"),
      lines: new Set(step.dataset.execute?.split(" ") ?? []),
      sources: new Set(ids(step).map(sourceId))
    }));
    for (const node of nodes) {
      node.classList.toggle("executing", active.has(node.id));
      node.classList.toggle("inspecting", node.id === selection);
      node.setAttribute("aria-pressed", String(node.id === selection));
    }
    const selected = selection ? byId(selection) : null;
    for (const [source, link] of stageLinks) {
      if (selected?.dataset.lines?.startsWith(origin(source) + ":")) {
        link.href = "#" + selected.id;
        link.title = selected.textContent ?? "";
      } else {
        link.removeAttribute("href");
        link.removeAttribute("title");
      }
    }
    for (const source of stageLinks.keys()) {
      const workspace = source.closest(".workspace");
      const relevant = cues.filter(cue => workspace ? cue.workspace === workspace : cue.sources.has(origin(source)));
      // A shared listing outside a workspace has no unambiguous cursor.
      const executed = relevant.length === 1 ? relevant[0].lines : null;
      for (const line of all(".line[data-nodes]", HTMLElement, source))
        line.classList.toggle("executing", executed?.has(origin(line)) ?? false);
    }
    for (const line of lines) {
      line.classList.toggle("inspecting", selection !== null && ids(line).includes(selection));
    }
  }

  /** @param {string | null} id */
  function select(id) {
    selection = id;
    for (const trace of traces) {
      const live = trace.querySelector(".step[data-nodes]:not([hidden],[data-reference])");
      if (!(live instanceof HTMLElement)) continue;
      const inspecting = id && (trace.parentElement?.contains(byId(id)) ||
        all(".step[data-nodes]", HTMLElement, trace).some(step => ids(step).includes(id)));
      present(trace, inspecting && id ? [id] : ids(live));
    }
    highlight();
  }
  /** @param {string | null} id */
  function inspect(id) {
    select(id === selection ? null : id);
  }

  for (const node of nodes) node.onclick = event => {
    const local = node.closest(".workspace");
    const line = lines.find(el => local?.contains(el) && ids(el).includes(node.id))
      ?? lines.find(el => ids(el).includes(node.id));
    const source = line?.closest(".source");
    if (line && source?.id && !line.closest("[hidden]") && event.isTrusted && selection !== node.id) {
      const bounds = line.getBoundingClientRect();
      if (!bounds.height || bounds.top < header.offsetHeight || bounds.bottom > innerHeight) {
        enter("#" + source.id);
        inspect(node.id);
        reveal(line, "center");
        return;
      }
    }
    inspect(node.id);
  };
  for (const line of lines) {
    line.tabIndex = 0;
    line.setAttribute("role", "button");
    const workspace = line.closest(".workspace");
    // Prefer nearby stages, but keep other readers of the same line reachable.
    const targets = ids(line).sort((a, b) =>
      Number(!!workspace?.contains(byId(b))) - Number(!!workspace?.contains(byId(a))));
    line.title = "Inspect: " + targets.map(id => byId(id)?.textContent ?? id).join(", ");
    line.onclick = () => {
      const index = selection === null ? -1 : targets.indexOf(selection);
      // Cycle through stages without toggling off the pane that holds focus.
      select(targets[index + 1] ?? targets[0]);
    };
    line.onkeydown = e => {
      if (e.key === " " || e.key === "Enter") {
        e.preventDefault();
        line.click();
      }
    };
  }

  for (const trace of traces) {
    const steps = all(".step[data-nodes]", HTMLElement, trace);
    const controls = trace.querySelector(".controls");
    if (!(controls instanceof HTMLElement) || !steps.length) continue;
    const [prev, next, reset] = all("button", HTMLButtonElement, controls);
    if (!prev || !next || !reset) continue;
    const hint = trace.querySelector(".trace-hint");
    if (hint) hint.textContent = steps.length > 1
      ? "Next advances the trace. Inspect a stage without advancing."
      : "Select a stage to inspect its source.";
    controls.hidden = false;
    let current = 0;
    /** @param {number} i @param {HTMLButtonElement} [anchor] */
    const show = (i, anchor) => {
      if (i < 0 || i >= steps.length) return;
      // Changing the number of excerpts can reflow the grid without a resize.
      const before = anchor?.getBoundingClientRect();
      if (reference && trace.contains(reference)) showReference(null);
      current = i;
      present(trace, ids(steps[i]));
      steps.forEach((step, index) => step.hidden = index !== current);
      prev.setAttribute("aria-disabled", String(i === 0));
      next.setAttribute("aria-disabled", String(i === steps.length - 1));
      highlight();
      if (anchor && before && before.bottom > header.offsetHeight && before.top < innerHeight) {
        const top = anchor.getBoundingClientRect().top;
        const result = steps[i].querySelector('[data-field="output"] dd')?.getBoundingClientRect();
        // Keep the button in place unless the reader would miss the new result.
        const room = result ? innerHeight - 12 - (result.bottom - top) : before.top;
        const target = Math.max(header.offsetHeight + 8, Math.min(before.top, room));
        scrollBy(0, top - target);
      }
    };
    prev.onclick = () => show(current - 1, prev);
    next.onclick = () => show(current + 1, next);
    reset.onclick = () => show(0, reset);
    show(0);
  }
  highlight();

  for (const quiz of all("[data-quiz]", HTMLElement)) {
    // Enhance the native self-check without duplicating answers or state.
    const choices = all("details", HTMLDetailsElement, quiz).flatMap(details => {
      const summary = details.querySelector("summary");
      const feedback = details.querySelector("p");
      if (!summary || !feedback) return [];
      const button = document.createElement("button");
      button.textContent = summary.textContent;
      details.replaceWith(button, feedback);
      return [{button, feedback}];
    });
    if (!choices.length) continue;
    const retry = document.createElement("button");
    retry.textContent = "Retry";
    quiz.append(retry);
    /** @param {number} index */
    function choose(index) {
      choices.forEach(({button, feedback}, i) => {
        button.setAttribute("aria-pressed", String(index === i));
        feedback.hidden = index !== i;
      });
      retry.hidden = index === -1;
    }
    choices.forEach(({button, feedback}, i) => {
      button.onclick = () => choose(i);
      feedback.setAttribute("role", "status");
    });
    retry.onclick = () => {
      choose(-1);
      choices[0].button.focus();
    };
    choose(-1);
  }

  const chapters = all("nav a", HTMLAnchorElement, header).flatMap(link => {
    const section = byId(link.hash.slice(1));
    return section ? [{link, section}] : [];
  });
  const locationLabel = header.querySelector(".location");
  const arrows = all("a.earlier, a.later", HTMLAnchorElement, header);
  const wide = matchMedia("(min-width: 1240px)");
  const nav = menu.querySelector("nav");
  const followChapter = () => {
    const link = nav?.querySelector('[aria-current="location"]');
    if (!wide.matches || !nav || !link) return;
    const rail = nav.getBoundingClientRect(), item = link.getBoundingClientRect();
    // Scroll only the contents, never the article underneath it.
    if (item.top < rail.top) nav.scrollTop += item.top - rail.top;
    else if (item.bottom > rail.bottom) nav.scrollTop += item.bottom - rail.bottom;
  };
  if (nav) new ResizeObserver(followChapter).observe(nav);
  const layout = () => {
    const focused = menu.contains(document.activeElement);
    menu.classList.toggle("rail", wide.matches);
    menu.open = wide.matches;
    if (focused) {
      const target = wide.matches ? menu.querySelector('a[aria-current="location"]') : menu.querySelector("summary");
      if (target instanceof HTMLElement) target.focus({preventScroll:true});
    }
  };
  wide.addEventListener("change", layout);
  layout();
  for (const {section} of chapters) {
    const heading = section.querySelector("h2");
    if (!heading) continue;
    const anchor = document.createElement("a");
    anchor.href = "#" + section.id;
    anchor.textContent = "#";
    anchor.className = "permalink";
    anchor.setAttribute("aria-label", "Link to " + heading.textContent);
    heading.append(anchor);
  }
  const readingEdge = () => {
    const padding = parseFloat(getComputedStyle(document.documentElement).scrollPaddingTop);
    return Number.isFinite(padding) ? padding : header.offsetHeight;
  };
  // Only follow a control or inspection that was on screen before reflow.
  /** @type {{anchor: HTMLElement, top: number, width: number, height: number} | null} */
  let reflowAnchor = null;
  const trackReflow = () => {
    /** @param {HTMLElement | null} anchor */
    const visible = anchor => {
      const r = anchor?.getBoundingClientRect();
      return anchor && r?.height && r.width && r.top >= header.offsetHeight && r.bottom <= innerHeight &&
        r.right > 0 && r.left < innerWidth ? {anchor, top: r.top, width: innerWidth, height: innerHeight} : null;
    };
    const focus = document.activeElement;
    const control = focus instanceof HTMLElement && focus.tabIndex >= 0 && focus.closest("main") ? focus : null;
    reflowAnchor = visible(control) ?? visible(selection ? byId(selection) : null);
  };
  let current = -1;
  function orient() {
    trackReflow();
    const edge = readingEdge();
    let index = 0;
    for (let i = 1; i < chapters.length; ++i) {
      if (chapters[i].section.getBoundingClientRect().top <= edge + 1) index = i;
    }
    if (scrollY && scrollY + innerHeight >= document.documentElement.scrollHeight - 1)
      index = chapters.length - 1;
    const chapter = chapters[index];
    if (!chapter || current === index) return;
    current = index;
    chapters.forEach(({link}, i) => link.setAttribute("aria-current", i === index ? "location" : "false"));
    followChapter();
    if (locationLabel) locationLabel.textContent = chapter.section.dataset.short ??
      (chapter.section.classList.contains("opening") ? "Overview" : chapter.link.textContent);
    for (const arrow of arrows) {
      const neighbor = chapters[index + (arrow.matches(".earlier") ? -1 : 1)];
      arrow.hidden = !neighbor;
      if (neighbor) arrow.href = neighbor.link.hash;
    }
  }
  addEventListener("scroll", orient, {passive: true});
  document.addEventListener("click", trackReflow);
  document.addEventListener("focusin", trackReflow);
  document.addEventListener("focusout", trackReflow);
  /** @param {number} top @param {number} height */
  const fitTop = (top, height) => Math.max(header.offsetHeight + 8, Math.min(top, innerHeight - height - 8));
  addEventListener("resize", () => {
    if (reflowAnchor && (reflowAnchor.width !== innerWidth || reflowAnchor.height !== innerHeight)) {
      const {anchor, top: oldTop} = reflowAnchor;
      if (anchor === document.activeElement || anchor.id === selection) {
        const r = anchor.getBoundingClientRect();
        const top = fitTop(oldTop, r.height);
        if (r.height && r.top !== top) scrollBy(0, r.top - top);
      }
    }
    orient();
  });
  orient();

  // Browser history selects a reading context. Live execution and answers
  // belong to the lesson, not to a particular visit.
  history.scrollRestoration = "manual";
  /** @typedef {{y: number, selection: string | null, reference: HTMLElement | null, focus: HTMLElement | SVGElement | null, reading: {anchor: Element, top: number} | null}} Visit */
  /** @type {Map<number, Visit>} */
  const visits = new Map();
  let visit = 0, serial = 0;
  history.replaceState({visit}, "");
  function remember() {
    const active = document.activeElement;
    const focus = active instanceof HTMLElement || active instanceof SVGElement ? active : null;
    // Header focus tells us where to resume tabbing, not what we were reading.
    const edge = readingEdge();
    /** @param {Element} el */
    const visible = el => {
      const r = el.getBoundingClientRect();
      return r.height && r.bottom > edge && r.top < innerHeight;
    };
    const anchor = focus?.closest("main") && visible(focus) ? focus :
      all("main > h1, main section > *", Element).find(visible);
    const reading = anchor ? {anchor, top: anchor.getBoundingClientRect().top} : null;
    // A link on a live step may need that step revealed again after advancing.
    const step = focus?.closest(".step[data-nodes]");
    visits.set(visit, {y: scrollY, selection, reference: step instanceof HTMLElement ? step : reference, focus, reading});
  }
  /** @param {string} hash */
  const enter = hash => {
    remember();
    visit = ++serial;
    history.pushState({visit}, "", hash);
    showReference(byId(hash.slice(1)));
    back.hidden = false;
  };
  /** @param {HTMLElement} target @param {ScrollLogicalPosition} block */
  function reveal(target, block = "start") {
    for (let el = target.parentElement; el; el = el.parentElement) {
      if (el instanceof HTMLDetailsElement) el.open = true;
    }
    const listing = target.closest(".source");
    if (listing instanceof HTMLElement) listing.hidden = false;
    if (!target.hasAttribute("tabindex") && target.tabIndex < 0) target.tabIndex = -1;
    target.focus({preventScroll:true});
    target.scrollIntoView({block, inline:"nearest"});
  }
  back.onclick = () => history.back();
  document.addEventListener("click", event => {
    const origin = event.target;
    if (!(origin instanceof Element)) return;
    const a = origin.closest('a[href^="#"]');
    if (!wide.matches && !menu.contains(origin)) menu.open = false;
    if (!(a instanceof HTMLAnchorElement) || event.button || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    const target = byId(a.hash.slice(1));
    if (!target) return;
    event.preventDefault();
    enter(a.hash);
    if (!wide.matches) menu.open = false;
    reveal(target);
    orient();
  });
  document.addEventListener("keydown", event => {
    if (event.key === "Escape" && menu.open && !wide.matches) {
      menu.open = false;
      menu.querySelector("summary")?.focus();
    }
  });
  addEventListener("popstate", event => {
    remember();
    /** @type {unknown} */
    const state = event.state;
    const id = state && typeof state === "object" && "visit" in state ? state.visit : null;
    visit = typeof id === "number" && Number.isSafeInteger(id) && id >= 0 && id <= serial
      ? id : ++serial;
    const saved = visits.get(visit);
    if (saved) select(saved.selection && byId(saved.selection) ? saved.selection : null);
    // Advancing dismisses the reference but leaves its fragment in the URL.
    showReference(saved ? saved.reference : byId(location.hash.slice(1)));
    back.hidden = !visit;
    menu.open = wide.matches;
    if (saved) {
      const focus = !wide.matches && menu.contains(saved.focus) ? menu.querySelector("summary") : saved.focus;
      focus?.focus({preventScroll:true});
      const rect = saved.reading?.anchor.getBoundingClientRect();
      if (saved.reading && rect?.height) {
        const {anchor, top} = saved.reading;
        scrollBy(0, rect.top - (anchor === focus && focus.tabIndex >= 0 ? fitTop(top, rect.height) : top));
      } else scrollTo(0, saved.y);
    } else {
      const target = byId(location.hash.slice(1));
      if (target) reveal(target);
    }
    orient();
  });

  const initial = byId(location.hash.slice(1));
  if (initial?.matches(".step[data-nodes]")) {
    showReference(initial);
    reveal(initial);
  }

  // Sandboxed srcdoc has an opaque origin. Accept only a bounded height from
  // this document's own frame window, never markup or navigation commands.
  const frames = all("iframe[sandbox]", HTMLIFrameElement);
  if (frames.length) addEventListener("message", event => {
    if (event.origin !== "null" || !event.source) return;
    /** @type {unknown} */
    const data = event.data;
    if (!data || typeof data !== "object" || !("walkthroughHeight" in data)) return;
    const height = data.walkthroughHeight;
    if (typeof height !== "number" || !Number.isSafeInteger(height) || height < 1) return;
    const frame = frames.find(el => el.contentWindow === event.source);
    if (frame) {
      const size = Math.min(height, 4096) + "px";
      if (frame.style.height !== size) frame.style.height = size;
    }
  });
  for (const frame of frames) {
    const request = () => frame.contentWindow?.postMessage("measure", "*");
    frame.addEventListener("load", request);
    // A height update also notifies the observer; only remeasure on width changes.
    let width = -1;
    new ResizeObserver(([entry]) => {
      if (entry.contentRect.width === width) return;
      width = entry.contentRect.width;
      request();
    }).observe(frame);
    request();
  }
})();
