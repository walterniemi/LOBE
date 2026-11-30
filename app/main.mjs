import { LEVELS, MODULES } from "../shared/contracts.mjs";
import { createMockLobeService } from "./services/mock-lobe.mjs";

const service = createMockLobeService();
const nav = document.querySelector("#navigation");
const main = document.querySelector("#content");
let active = "play";
const initial = [
  "♜♞♝♛♚♝♞♜", "♟♟♟♟♟♟♟♟", "........", "........",
  "........", "........", "♙♙♙♙♙♙♙♙", "♖♘♗♕♔♗♘♖",
];
function makeBoard() {
  const board = document.createElement("div");
  board.className = "board";
  board.setAttribute("role", "img");
  board.setAttribute("aria-label", "Chess starting position, visual preview only. White at the bottom.");
  initial.forEach((rank, row) => Array.from(rank).forEach((piece, col) => {
    const square = document.createElement("span");
    square.className = "square " + ((row + col) % 2 ? "dark" : "light") + (row >= 6 ? " white-piece" : "");
    square.textContent = piece === "." ? "" : piece + (piece === "♟" ? "\uFE0E" : "");
    square.setAttribute("aria-hidden", "true");
    board.append(square);
  }));
  return board;
}
function show(id, moveFocus = false) {
  const area = MODULES.find(m => m.id === id);
  if (!area) return;
  active = id;
  nav.querySelectorAll("button").forEach(button => {
    if (button.dataset.area === active) button.setAttribute("aria-current", "page");
    else button.removeAttribute("aria-current");
  });
  main.replaceChildren();
  const heading = document.createElement("h1");
  heading.textContent = area.id === "play" ? "Play with LOBE" : area.label;
  const summary = document.createElement("p");
  summary.className = "muted";
  summary.textContent = area.summary;
  main.append(heading, summary);
  if (id === "play") {
    const grid = document.createElement("div");
    grid.className = "play-grid";
    grid.append(makeBoard());
    const form = document.createElement("form");
    form.innerHTML = '<label for="level">Choose a level</label><select id="level" name="level"></select><label class="check"><input type="checkbox" name="assistance" checked> Teaching assistance</label><button class="primary" type="submit">Preview session</button><p class="muted">Board and settings preview only. Engine play is not connected.</p><p id="session-status" role="status" aria-live="polite"></p>';
    for (const level of LEVELS) {
      const option = document.createElement("option");
      option.value = level.id;
      option.textContent = level.label;
      form.elements.level.append(option);
    }
    form.addEventListener("submit", async event => {
      event.preventDefault();
      const status = form.querySelector("#session-status");
      try {
        const result = await service.createSession({ level: form.elements.level.value, assistance: form.elements.assistance.checked });
        const label = LEVELS.find(x => x.id === result.settings.level).label;
        status.textContent = "Preview configured: " + label + ", assistance " + (result.settings.assistance ? "on." : "off.") + " No game has started.";
      } catch (error) {
        status.textContent = error.message;
      }
    });
    grid.append(form);
    main.append(grid);
  } else {
    const pending = document.createElement("p");
    pending.className = "muted";
    pending.textContent = "Planned module. No learning history, results or ratings are fabricated in this preview.";
    main.append(pending);
  }
  if (moveFocus) main.focus();
}
for (const area of MODULES) {
  const button = document.createElement("button");
  button.type = "button";
  button.dataset.area = area.id;
  button.textContent = area.label;
  button.addEventListener("click", () => show(area.id, true));
  nav.append(button);
}
show(active);
