// Behaviour that CSS and Python cannot do. This file only decides what is on screen;
// all data, figures and page content come from Python.
// The current state is written on <body> as data-... attributes, and style.css reacts to them:
//   data-section = intro | map | compare | predict | about
//   data-panel   = closed | half | full
//   data-sidebar = closed | open
//   data-years   = shown | away   (the year buttons of the open panel)

const state = document.body.dataset;
let hovered = null;             // key of the country under the pointer, e.g. "UK", or null
let chosen = null;              // key of the country that was chosen in the sidebar and glows, or null
let pointer = { x: 0, y: 0 };   // where the pointer is now
let pressedAt = { x: 0, y: 0 }; // where the mouse button went down, to tell a click from a drag
let clickedPart = null;         // id of the panel part whose button was clicked, until the next wheel, key or press
let zoomGoal = 1;               // the map size that the running zoom movement ends at
let zoomTimer = null;           // set while a zoom movement is running

// Show one section and hide the others. "fast" is for shorter transitions.
function setSection(name, fast = false) {
  setPanel("closed");
  state.section = name;
  state.fast = fast;
  // Tell screen readers which button belongs to the visible section
  document.querySelectorAll("[data-goto]").forEach((button) => {
    if (button.dataset.goto === name) button.setAttribute("aria-current", "page");
    else button.removeAttribute("aria-current");
  });
}

// Set the country panel to closed, half or full. The charts are needed only when it is full.
function setPanel(size) {
  state.panel = size;
  if (size === "full") want("show-charts", true);
  else document.getElementById("panel-scroll")?.scrollTo(0, 0);
  if (size === "closed") forgetCharts();
  showYears();
}

// The year buttons show at the top of the open panel, until half of the yearly chart is scrolled away.
// Then the buttons of the parts take over.
function showYears() {
  const box = document.getElementById("panel-scroll");
  const card = document.querySelector("#panel-summary .card");
  const atTop = !box || !card || box.scrollTop <= 0;
  state.years = atTop || box.scrollTop <= card.offsetTop + card.offsetHeight / 2 ? "shown" : "away";
  if (box) markPart();
}

// Tell Python to make the charts (show-charts) or the accident map (show-map), or to remove them.
const wanted = {};
function want(store, value) {
  // Send only changes, because every message makes Python work
  if (Boolean(wanted[store]) === value) return;
  wanted[store] = value;
  window.dash_clientside.set_props(store, { data: value });
}

// The charts in the open panel are no longer needed.
function forgetCharts() {
  want("show-charts", false);
  want("show-map", false);
}

// Scroll the open panel to one of its parts.
function goToPart(id) {
  clickedPart = id;
  document.getElementById("panel-scroll").scrollTo(0, document.getElementById(id).offsetTop);
  markPart();
}

// Mark the button of the part on screen, and load the accident map when it is near.
function markPart() {
  const box = document.getElementById("panel-scroll");
  const buttons = [...document.querySelectorAll("[data-part]")];
  const top = (button) => document.getElementById(button.dataset.part).offsetTop - box.scrollTop;
  // The part on screen is the last one that has passed the middle, or the first one if none has;
  // at the end of the page it is the last part. A clicked part comes before this rule
  const atEnd = box.scrollTop + box.clientHeight >= box.scrollHeight - 2;
  const onScreen = atEnd ? buttons.at(-1)
    : buttons.findLast((button) => top(button) < box.clientHeight / 2) ?? buttons[0];
  const current = clickedPart ?? onScreen.dataset.part;
  // While the year buttons show, no part is marked
  buttons.forEach((button) => {
    button.setAttribute("aria-current", state.years === "away" && button.dataset.part === current);
  });
  // "Near" means at most one screen below the visible area. Right after opening, the other charts
  // are still missing and every part looks near, so wait for the first scroll
  if (state.panel === "full" && box.scrollTop > 0 && top(buttons.at(-1)) < 2 * box.clientHeight) want("show-map", true);
}

// Open the sidebar if it is closed, close it if it is open.
function toggleSidebar() {
  state.sidebar = state.sidebar === "open" ? "closed" : "open";
}

// Show a country's data. set_props hands the key to Python, which fills the panel.
function openCountry(key) {
  if (state.panel !== "full") forgetCharts();
  window.dash_clientside.set_props("country", { data: key });
  if (state.panel === "closed") setPanel("half");
  // Move the keyboard focus into the panel, so Tab continues there
  document.getElementById("panel").focus({ preventScroll: true });
}

// A click on a country in the sidebar. The first one goes to the map and makes the country glow;
// a second one, while it is still chosen, opens its data.
function chooseCountry(key) {
  const second = key === chosen;
  endChoice();
  if (second) return openCountry(key);
  setSection("map", true);
  chosen = key;
  markCountry(key, "glow");
}

// No country is chosen any more, and none glows.
function endChoice() {
  chosen = null;
  markCountry(null, "glow");
}

// Give one country on the map a CSS class and take it away from the others (key null = from all).
function markCountry(key, className) {
  document.querySelectorAll("#world-map .choropleth").forEach((group) => {
    // Plotly keeps the trace, with the name we gave it in Python, on each group of shapes
    const name = group.__data__?.[0]?.trace?.name;
    group.classList.toggle(className, key !== null && name === key);
    if (name) group.style.setProperty("--glow", `var(--${name.toLowerCase()})`);
  });
}

// Put the map bubble above the pointer, or below it when there is no room under the top bar.
function placeMapBubble() {
  const bubble = document.getElementById("map-bubble");
  const topBar = document.querySelector(".top-bar").offsetHeight;
  // 8px is the smallest distance to the edge of the window, 24px the space for the arrow
  const edge = bubble.offsetWidth / 2 + 8;
  const x = Math.min(window.innerWidth - edge, Math.max(edge, pointer.x));
  bubble.classList.toggle("below", pointer.y - bubble.offsetHeight - 24 < topBar);
  bubble.style.left = `${x}px`;
  bubble.style.top = `${pointer.y}px`;
  bubble.style.setProperty("--arrow", `${pointer.x - x}px`);
}

// Zoom the world map in (factor above 1) or out, between 1 and 8 times its normal size.
// CSS first stretches the drawn picture smoothly; when no more calls come, Plotly draws it once in the new size.
function zoomMap(factor) {
  const plot = document.querySelector("#world-map .js-plotly-plot");
  const picture = plot.querySelector(".main-svg");
  const drawn = plot._fullLayout.geo.projection.scale;
  // During a running movement, continue from its goal, so quick clicks add up
  zoomGoal = Math.min(8, Math.max(1, (zoomTimer ? zoomGoal : drawn) * factor));
  picture.classList.add("zooming");
  picture.style.transform = `scale(${zoomGoal / drawn})`;
  clearTimeout(zoomTimer);
  zoomTimer = setTimeout(() => {
    zoomTimer = null;
    picture.classList.remove("zooming");
    picture.style.transform = "";
    window.Plotly.relayout(plot, { "geo.projection.scale": zoomGoal });
  }, 300);
}

// Dash calls this when the pointer moves onto or off a country (see app.py).
window.dash_clientside = window.dash_clientside || {};
window.dash_clientside.ui = {
  hoverCountry(hoverData) {
    hovered = hoverData?.points?.[0]?.customdata?.[0] ?? null;
    markCountry(hovered, "hovered");
    document.body.classList.toggle("on-country", hovered !== null);
    if (hovered === null) return;
    // Show the name of this country in the bubble and hide the other three
    document.querySelectorAll("#map-bubble [data-name]").forEach((name) => {
      name.hidden = name.dataset.name !== hovered;
    });
    placeMapBubble();
  },
};

// All clicks. We listen on the whole document, because Dash adds the page after this file has run.
// "true" at the end means that we see the event before Plotly, which stops clicks on the map.
document.addEventListener("click", (event) => {
  // The clicked element, or the nearest one around it, that fits the selector
  const find = (selector) => event.target.closest(selector);

  const choice = find("[data-choose]");
  if (choice) {
    if (choice.getAttribute("aria-disabled") !== "true") chooseCountry(choice.dataset.choose);
    return;
  }
  if (find("#sidebar-toggle")) return toggleSidebar();
  // Any other click ends the choice and its glow
  endChoice();

  if (find("[data-goto]")) setSection(find("[data-goto]").dataset.goto);
  else if (find("[data-open]")) openCountry(find("[data-open]").dataset.open);
  else if (find("[data-zoom]")) zoomMap(Number(find("[data-zoom]").dataset.zoom));
  else if (find("[data-part]")) goToPart(find("[data-part]").dataset.part);
  else if (find("#panel-close")) setPanel("closed");
  else if (find("#panel-handle")) setPanel(state.panel === "full" ? "half" : "full");
  else if (find("#world-map")) {
    // Moving more than 5 pixels between press and release means that the map was dragged
    const moved = Math.hypot(event.clientX - pressedAt.x, event.clientY - pressedAt.y);
    if (moved > 5) return;
    if (hovered) openCountry(hovered);
    else setPanel("closed");
  }
}, true);

// Remember where a press starts, also before Plotly.
document.addEventListener("mousedown", (event) => {
  pressedAt = { x: event.clientX, y: event.clientY };
}, true);

// The map bubble follows the pointer.
document.addEventListener("mousemove", (event) => {
  pointer = { x: event.clientX, y: event.clientY };
  if (hovered) placeMapBubble();
}, true);

// Scrolling inside the panel ("true", because scroll events do not reach the document otherwise).
document.addEventListener("scroll", (event) => {
  if (event.target.id === "panel-scroll") showYears();
}, true);

// When the user scrolls or presses something, the last clicked part no longer counts.
["wheel", "keydown", "mousedown"].forEach((type) => {
  document.addEventListener(type, () => { clickedPart = null; }, { capture: true, passive: true });
});

// Esc closes the panel.
document.addEventListener("keydown", (event) => {
  if (event.key === "Escape") setPanel("closed");
});

// The app starts at the intro, with the sidebar and the panel closed
state.sidebar = "closed";
setSection("intro");
