# LOBE

### Your Personal Chess Teacher

**Learn chess. Understand chess. Become a better chess player.**

From the creators of [LobbyChess.com](https://lobbychess.com).

---

## 1. Vision

LOBE is a personalized, interactive chess teacher designed to help players develop genuine chess understanding rather than simply memorize moves or follow engine recommendations.

LOBE combines the analytical power of Stockfish with contextual explanations, interactive lessons, adaptive practice and a persistent understanding of each player's chess journey.

The objective is not merely to tell players which move is best.

The objective is to teach them **why**.

LOBE should be approachable enough for someone learning their first checkmate and intellectually engaging enough for an experienced player preparing against a sophisticated opening repertoire.

## 2. Educational Philosophy

LOBE is built around seven fundamental principles:

1. **Play to learn.** Chess understanding develops through meaningful interaction with the board.
2. **Explain the why.** Every important correction should have an understandable chess justification.
3. **Learn from your own mistakes.** A player's previous games provide uniquely relevant educational material.
4. **Practice with purpose.** Training should respond to demonstrated strengths and weaknesses.
5. **Understand rather than memorize.** Opening knowledge must extend beyond rehearsed sequences.
6. **Reward genuine achievement.** Progress should reflect understanding, accuracy, retention and independent application.
7. **Make learning enjoyable.** Personality, encouragement, discovery and curiosity are central to the experience.

## 3. The LOBE Learning Cycle

LOBE is designed around a continuous educational cycle:

**Play → Understand → Practice → Reinforce → Apply → Measure**

Every game creates an opportunity to learn.

Every mistake creates a potential personalized lesson.

Every completed lesson contributes to a more informed understanding of the student.

## 4. Core Product Capabilities

The following capabilities are planned for the standalone application, drawing substantially from existing LobbyChess functionality.

### Play with LOBE

- Multiple playing and instructional difficulty levels.
- Live contextual move commentary.
- Optional hints and consequence demonstrations.
- Opening-enhanced and standard engine play.
- Adjustable instructional assistance.
- Friendly reactions and personalized interaction.
- Full post-game analysis.

### Interactive Game Review

- Objective move classifications.
- Great and Brilliant move recognition.
- Opening, middlegame and endgame accuracy.
- Identification of turning points.
- Visual explanations of tactical consequences.
- Watch and Try First learning modes.
- Alternative move exploration.

### Instant Replays

A personalized collection of positions from the student's previous games.

- Revisit important mistakes.
- Discover stronger alternatives.
- Receive immediate feedback.
- Reinforce previously learned concepts.
- Measure corrective performance over time.

### Personalized Tactical Training

- Rated and unrated puzzles.
- Difficulty and theme selection.
- Identification of tactical strengths and weaknesses.
- Interactive explanations.
- Personalized practice recommendations.

### Openings Explorer

An interactive opening research environment supported by tournament game data.

- Opening trees and variations.
- Popular continuations.
- Game results and statistical comparisons.
- Engine evaluations.
- Opening repertoire development.
- Regular tournament data updates.

### Openings Trainer

An active learning environment for opening preparation.

- Learn, Drill and Fix modes.
- Independent White and Black training.
- Variable opponent continuations.
- First-attempt accuracy.
- Response-time analysis.
- Star-based achievements.
- Targeted reinforcement of incorrect and slow responses.

Future research will investigate mastery beyond established theory, including unfamiliar deviations, strategic understanding and independent play against strong opposition.

### Endgame Academy

A structured environment for developing endgame understanding.

- Fundamental checkmates.
- Pawn endings.
- Minor-piece endings.
- Rook endings.
- Queen endings.
- Material-specific practice.
- Structured courses and assessments.
- Interactive demonstrations.

### My Chess Journey

The persistent educational record at the heart of LOBE.

- Skill Rating and individual Game Ratings.
- Historical performance graphs.
- Phase-specific accuracy trends.
- Tactical strengths and weaknesses.
- Opening achievements.
- Endgame progress.
- Personalized learning recommendations.
- Previously completed lessons and corrective exercises.

LOBE should remember what the student has learned and provide a meaningful starting point for every new session.

## 5. The LOBE Intelligence Framework

LOBE's educational intelligence is intended to combine several complementary systems.

| Intelligence layer | Responsibility |
|---|---|
| Analytical intelligence | Position evaluation and candidate move analysis |
| Tactical intelligence | Recognition of tactical mechanisms |
| Strategic intelligence | Recognition and explanation of positional concepts |
| Educational intelligence | Lesson construction and instructional feedback |
| Student intelligence | Understanding individual performance and learning needs |
| Adaptive intelligence | Selection of appropriate challenges and reinforcement |
| Social intelligence | Encouragement, personality and enjoyable interaction |

These layers describe the intended architecture and research direction. Individual capabilities require implementation and validation.

## 6. Explainable Chess Intelligence

LOBE should distinguish between:

- How objectively strong a move is.
- What chess mechanism makes it effective.
- How difficult the concept is for the student.
- Whether the student understands and can reproduce the underlying idea.

Exceptional moves should be supported by demonstrable chess evidence.

Future instructional capabilities may include:

- Why is this sacrifice sound?
- What happens if the opponent accepts the sacrifice?
- Why does only one move preserve the draw?
- Why is underpromotion necessary?
- What makes this quiet positional move powerful?
- Which strategic threat does this move prevent?

Engine evaluations establish analytical evidence. Educational explanations must communicate the chess mechanism.

## 7. Product Ecosystem

LOBE belongs to a complementary family of chess projects.

### LobbyChess

The established chess community, competitive platform and educational environment.

Repository: `walterniemi/lobbychess`

### LobbyChess: The Game

An independent experimental environment for chess scoring, engine research and validation of new analytical methods.

Repository: `walterniemi/lobbychess-the-game`

### LOBE

The standalone, personalized chess teaching application.

Repository: `walterniemi/LOBE`

Experimental discoveries may graduate from LobbyChess: The Game into LobbyChess and LOBE following appropriate validation and approval.

## 8. Technical Philosophy

LOBE will prioritize reuse of proven LobbyChess technology wherever practical.

The initial architectural direction is to investigate:

- Reuse of existing JavaScript educational components.
- Reuse of responsive HTML and CSS interfaces.
- Shared Python and FastAPI backend services.
- Shared or interoperable PostgreSQL infrastructure.
- Stockfish integration.
- Platform-specific mobile functionality.
- Secure account and entitlement management.

Capacitor is a candidate for the initial iOS application architecture. The final technology selection will follow source-code assessment and device testing.

Avoid unnecessary rewrites, duplicated chess logic and premature architectural complexity.

## 9. Mobile-First Experience

LOBE should feel like a deliberately designed mobile application rather than a website placed inside an application container.

Design priorities:

- Beautiful and responsive chessboards.
- Intuitive touch interaction.
- Minimal navigation friction.
- Readable instructional explanations.
- Smooth transitions.
- Accessible controls.
- Reliable session restoration.
- Appropriate audio and haptic feedback.
- Consistent performance across supported devices.

The initial commercial target is iOS, with potential Android expansion.

## 10. Commercial Philosophy

LOBE should provide substantial standalone educational value without requiring an active multiplayer community.

Potential commercial models include:

- One-time purchase.
- Subscription-supported continuing services.
- A hybrid model combining permanent features with regularly updated content.

Pricing, feature entitlements and operating economics will be determined through research and product testing.

The objective is to deliver exceptional educational value at a reasonable price.

## 11. Development Roadmap

### Phase 0 — Foundation

- Establish the product vision.
- Assess reusable LobbyChess components.
- Define the initial application scope.
- Evaluate mobile application technologies.

### Phase 1 — Play with LOBE

- Interactive chessboard.
- Engine integration.
- Difficulty selection.
- Live teaching.
- Game completion and review.

### Phase 2 — The Personal Teacher

- Instant Replays.
- Personalized Profile.
- Persistent learning history.
- Adaptive recommendations.

### Phase 3 — The Chess Academy

- Tactical training.
- Openings Explorer.
- Openings Trainer.
- Endgame Academy.
- Structured lessons.

### Phase 4 — Commercial Readiness

- Device testing.
- Authentication.
- Purchase and subscription infrastructure.
- Security and privacy assessment.
- Software licensing review.
- App Store preparation.

### Phase 5 — Continuing Intelligence

- Advanced strategic explanations.
- Improved sacrifice recognition.
- Opening mastery assessment.
- Long-term retention measurement.
- Personalized curriculum development.

## 12. Development Governance

- The project owner retains final authority over architecture, implementation, product direction and commercial decisions.
- AI collaborators may investigate, critique and propose improvements within explicitly authorized boundaries.
- No repository modifications, commits, deployments or configuration changes without explicit authorization.
- Protect the production LobbyChess platform and its members.
- Validate experimental algorithms before production integration.
- Distinguish demonstrated capabilities from proposed capabilities.
- Document consequential engineering decisions.
- Respect computational budgets and software licensing obligations.

## 13. Measuring Success

LOBE's success should ultimately be measured through:

- Educational accuracy.
- Student comprehension.
- Retention of learned concepts.
- Independent application of knowledge.
- Player satisfaction.
- Long-term engagement.
- Mobile usability.
- Commercial sustainability.

Activity alone does not establish improvement.

LOBE should help players become measurably more capable, confident and independent chess thinkers.

---

## Repository Map

| Path | Contents |
| --- | --- |
| `app/`, `shared/`, `scripts/`, `tests/` | The LOBE teaching application: browser front end, shared board and teaching logic, local development scripts and unit tests. |
| `docs/` | Product and architecture documentation. Research programme documents are in `docs/research/`; agent and audit reports are in `docs/reports/`. See the [documentation index](docs/README.md). |
| `engines/` | OCTET experimental engine registry: design records pinned to Stockfish 19. |
| `research/engine/` | Engine research laboratory: experiment specifications, patches, runners, benchmarks, case files and run records. |
| `CHARTER.md`, `DECISIONS.md`, `ROADMAP.md` | Project charter, decision log and roadmap. |
| `CLAUDE.md` | Working rules for AI collaborators. |
| `THIRD_PARTY.md` | Third-party components and licences. |

## Engine Research

Alongside the teaching application, LOBE runs an engine research programme. It tests small, mathematically motivated changes to Stockfish search against an unmodified Stockfish opponent, using paired, colour-reversed openings. No strength gain is claimed until it has been independently confirmed.

- Research programme: [`docs/research/`](docs/research/)
- Reports and audits: [`docs/reports/`](docs/reports/)
- Experiments and tooling: [`research/engine/`](research/engine/)
- Work in progress lives on `research/*` branches until it is reviewed and merged.

---

## Project Status

**Phase 0 — Product definition and architectural planning**

LOBE is a new standalone application project, building upon the existing LobbyChess ecosystem.

Technical implementation, commercial configuration and application distribution are pending.

---

**LOBE — Your Personal Chess Teacher.**

*Play with curiosity. Learn with purpose.*
