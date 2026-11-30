import { LEVELS, MODULES } from "../shared/contracts.mjs";
import { mountPractice, mountOpeningPreview, savedLesson } from "./board-lab.mjs";
import { createMockLobeService } from "./services/mock-lobe.mjs";

const service = createMockLobeService();
const nav = document.querySelector("#navigation");
const main = document.querySelector("#content");
let active = "play", openSaved = false;
let settings = { level: "novice", assistance: true };
const icons = {
  play: '<path d="M5 3l13 13M3 5l13 13M14 17l3-3 4 4-3 3zM3 3l4 1-3 3z"/>',
  review: '<path d="M4 20V4m0 16h16M7 15l4-5 4 3 5-7"/>',
  replays: '<path d="M3 11a9 9 0 1 1 2 7M3 4v7h7m2-4v6l4 2"/>',
  tactics: '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="5"/><circle cx="12" cy="12" r="1"/>',
  openings: '<path d="M7 5v14m0-7h6a4 4 0 0 0 4-4V5"/><circle cx="7" cy="3" r="2"/><circle cx="17" cy="3" r="2"/><circle cx="7" cy="21" r="2"/>',
  endgames: '<path d="M3 9l9-5 9 5-9 5zM7 12v5c3 3 7 3 10 0v-5m4-3v7"/>',
  journey: '<circle cx="12" cy="7" r="4"/><path d="M4 21v-2a8 8 0 0 1 16 0v2"/>',
};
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
  heading.textContent = id === "play" ? "Play with LOBE" : area.label;
  if (id === "play") heading.className = "sr-only";
  main.append(heading);
  if (id === "play") {
    const practice = document.createElement("section");
    main.append(practice);
    mountPractice(practice,{lesson:openSaved});
    openSaved = false;
    const form = document.createElement("form");
    form.className = "settings";
    form.innerHTML = '<div class="setting-row"><label for="level">LOBE level</label><select id="level" name="level"></select></div><label class="check"><span>Teaching assistance</span><input type="checkbox" name="assistance"></label><button class="primary" type="submit">Preview session</button><p id="session-status" role="status" aria-live="polite"></p>';
    for (const level of LEVELS) {
      const option = document.createElement("option");
      option.value = level.id;
      option.textContent = level.label;
      form.elements.level.append(option);
    }
    form.elements.level.value = settings.level;
    form.elements.assistance.checked = settings.assistance;
    form.addEventListener("change", () => {
      settings = { level: form.elements.level.value, assistance: form.elements.assistance.checked };
      form.querySelector("#session-status").textContent = "";
    });
    form.addEventListener("submit", async event => {
      event.preventDefault();
      const status = form.querySelector("#session-status");
      try {
        const result = await service.createSession({ level: form.elements.level.value, assistance: form.elements.assistance.checked });
        const label = LEVELS.find(x => x.id === result.settings.level).label;
        status.textContent = "Preview configured: " + label + ", assistance " + (result.settings.assistance ? "on." : "off.") + " No game has started.";
      } catch (error) { status.textContent = error.message; }
    });
    const note = document.createElement("p");
    note.className = "preview-note";
    note.textContent = "Development preview · Local legal play and one guided exercise. Learner engine strength is not connected.";
    main.append(form, note);
  } else if (id === "openings") {
    const explorer = document.createElement("section");
    main.append(explorer);
    mountOpeningPreview(explorer);
  } else if (id === "replays") {
    const info = document.createElement("p");
    info.textContent = savedLesson() ? "One locally saved practice exercise." : "No saved exercise yet. Try the lesson in Play and save the mistake.";
    main.append(info);
    if (savedLesson()) {
      const replay = document.createElement("button");
      replay.type = "button";
      replay.textContent = "Revisit: knight and pawn";
      replay.className = "primary";
      replay.addEventListener("click",()=>{openSaved=true;show("play",true);});
      main.append(replay);
    }
  } else {
    const summary = document.createElement("p");
    summary.className = "muted";
    summary.textContent = area.summary;
    const pending = document.createElement("p");
    pending.className = "muted";
    pending.textContent = "Planned module. No learning history, results or ratings are fabricated in this preview.";
    main.append(summary, pending);
  }
  if (moveFocus) main.focus();
}
for (const area of MODULES) {
  const button = document.createElement("button");
  button.type = "button";
  button.dataset.area = area.id;
  button.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true">' + icons[area.id] + '</svg>';
  const label = document.createElement("span");
  label.textContent = area.label;
  button.append(label);
  button.addEventListener("click", () => show(area.id, true));
  nav.append(button);
}
show(active);
