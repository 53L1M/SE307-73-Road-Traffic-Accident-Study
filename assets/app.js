// Behaviour that CSS and Python cannot do. This file only decides what is on screen;
// all data, figures and page content come from Python.
// The current state is written on <body> as data-... attributes, and style.css reacts to them:
//   data-section = intro | map | compare | predict | about
//   data-panel   = closed | half | full
//   data-sidebar = closed | open

const state = document.body.dataset;
let hovered = null;             // key of the country under the pointer, e.g. "UK", or null
let pressedAt = { x: 0, y: 0 }; // where the mouse button went down, to tell a click from a drag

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

// Set the country panel to closed, half or full.
function setPanel(size) {
  state.panel = size;
}

// Open the sidebar if it is closed, close it if it is open.
function toggleSidebar() {
  state.sidebar = state.sidebar === "open" ? "closed" : "open";
}

// Show a country's data. set_props hands the key to Python, which fills the panel.
function openCountry(key) {
  window.dash_clientside.set_props("country", { data: key });
  if (state.panel === "closed") setPanel("half");
  // Move the keyboard focus into the panel, so Tab continues there
  document.getElementById("panel").focus({ preventScroll: true });
}

// A country was chosen in the sidebar: go to the map and make it glow, but do not open its data.
function chooseCountry(key) {
  setSection("map", true);
  markCountry(key, "glow");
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

// Zoom the world map in (factor above 1) or out, between 1 and 8 times its normal size.
function zoomMap(factor) {
  const plot = document.querySelector("#world-map .js-plotly-plot");
  const scale = plot._fullLayout.geo.projection.scale * factor;
  window.Plotly.relayout(plot, { "geo.projection.scale": Math.min(8, Math.max(1, scale)) });
}

// Dash calls this when the pointer moves onto or off a country (see app.py).
window.dash_clientside = window.dash_clientside || {};
window.dash_clientside.ui = {
  hoverCountry(hoverData) {
    hovered = hoverData?.points?.[0]?.customdata?.[0] ?? null;
    markCountry(hovered, "hovered");
    document.body.classList.toggle("on-country", hovered !== null);
  },
};

// All clicks. We listen on the whole document, because Dash adds the page after this file has run.
// "true" at the end means that we see the event before Plotly, which stops clicks on the map.
document.addEventListener("click", (event) => {
  // The clicked element, or the nearest one around it, that fits the selector
  const find = (selector) => event.target.closest(selector);

  const choice = find("[data-choose]");
  if (choice) return chooseCountry(choice.dataset.choose);
  if (find("#sidebar-toggle")) return toggleSidebar();
  // Any other click ends the glow
  markCountry(null, "glow");

  if (find("[data-goto]")) setSection(find("[data-goto]").dataset.goto);
  else if (find("[data-open]")) openCountry(find("[data-open]").dataset.open);
  else if (find("[data-zoom]")) zoomMap(Number(find("[data-zoom]").dataset.zoom));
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

// Esc closes the panel.
document.addEventListener("keydown", (event) => {
  if (event.key === "Escape") setPanel("closed");
});

// The app starts at the intro, with the sidebar and the panel closed
state.sidebar = "closed";
setSection("intro");
