import { validateSessionRequest } from "../../shared/contracts.mjs";

// Preview only. No Stockfish, database, authentication or network requests.
export function createMockLobeService() {
  return {
    async createSession(input) {
      const settings = validateSessionRequest(input);
      return { kind: "preview", status: "not_started", settings };
    },
  };
}
