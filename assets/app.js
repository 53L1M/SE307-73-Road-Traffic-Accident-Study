// Behaviour that CSS and Python cannot do. This file only decides what is on screen;
// all data, figures and page content come from Python.
// The current state is written on <body> as data-... attributes, and style.css reacts to them.

// Show one section and hide the others. "fast" is for shorter transitions.
function setSection(name, fast = false) {
  document.body.dataset.section = name;
  document.body.dataset.fast = fast;
  // Tell screen readers which button belongs to the visible section
  document.querySelectorAll("[data-goto]").forEach((button) => {
    if (button.dataset.goto === name) button.setAttribute("aria-current", "page");
    else button.removeAttribute("aria-current");
  });
}

// A click on any element with data-goto opens that section. We listen on the whole document,
// because Dash adds the buttons to the page after this file has run.
document.addEventListener("click", (event) => {
  const button = event.target.closest("[data-goto]");
  if (button) setSection(button.dataset.goto);
});

// The app starts at the intro
setSection("intro");
