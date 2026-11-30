export const LEVELS = Object.freeze([
  { id: "novice", label: "Novice" },
  { id: "learner", label: "Learner" },
]);
export const MODULES = Object.freeze([
  { id: "play", label: "Play", summary: "Play with LOBE and learn from your decisions." },
  { id: "review", label: "Review", summary: "Understand the important moments in your games." },
  { id: "replays", label: "Replays", summary: "Revisit your own positions and reinforce corrections." },
  { id: "tactics", label: "Tactics", summary: "Practice patterns and discover tactical ideas." },
  { id: "openings", label: "Openings", summary: "Explore, learn, drill and reinforce opening branches." },
  { id: "endgames", label: "Endgames", summary: "Learn how to convert advantages and defend endings." },
  { id: "journey", label: "My Journey", summary: "Understand your progress and choose what to learn next." },
]);
export function validateSessionRequest(input) {
  if (!input || !LEVELS.some(level => level.id === input.level)) {
    throw new TypeError("Choose a supported level.");
  }
  if (typeof input.assistance !== "boolean") {
    throw new TypeError("Teaching assistance must be true or false.");
  }
  return { level: input.level, assistance: input.assistance };
}
