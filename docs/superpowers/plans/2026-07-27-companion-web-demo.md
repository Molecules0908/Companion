# Companion Web Demo Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a tested Vue 3/Vite Companion interface that presents the supplied AI pet and exchanges messages with FastAPI `/chat`.

**Architecture:** App owns static Companion configuration and avatar state. Focused presentational components receive props; ChatPanel owns transient chat state and delegates all HTTP work to `api/chat.js`. Vite proxies `/api` during development.

**Tech Stack:** Vue 3, Vite, Vitest, Vue Test Utils, jsdom, native fetch, native CSS.

---

## File Map

- Replace `frontend/.gitkeep` with the Vite application.
- Create `frontend/src/assets/companion_idle.png`: transparent supplied avatar.
- Create `frontend/src/components/CompanionAvatar.vue`.
- Create `frontend/src/components/StatusCard.vue`.
- Create `frontend/src/components/ChatPanel.vue`.
- Create `frontend/src/api/chat.js`.
- Create `frontend/src/App.vue`, `main.js`, and `style.css`.
- Create component/API tests under `frontend/tests`.
- Do not modify any backend file.

### Task 1: Asset and Testable Project Scaffold

**Files:**
- Create `frontend/package.json`
- Create `frontend/index.html`
- Create `frontend/vite.config.js`
- Create `frontend/src/main.js`
- Create `frontend/tests/setup.js`
- Create `frontend/src/assets/companion_idle.png`

- [ ] Copy the supplied source image into a temporary project path.
- [ ] Remove its solid green background with the installed image helper.
- [ ] Verify alpha channel, transparent corners, and preserved robot edges.
- [ ] Create Vue/Vite scripts: `dev`, `build`, `test`.
- [ ] Configure Vitest with jsdom and Vue plugin.
- [ ] Configure `/api` proxy rewrite to FastAPI.
- [ ] Install locked npm dependencies.

### Task 2: CompanionAvatar and StatusCard

**Files:**
- Create `frontend/tests/CompanionAvatar.spec.js`
- Create `frontend/tests/StatusCard.spec.js`
- Create `frontend/src/components/CompanionAvatar.vue`
- Create `frontend/src/components/StatusCard.vue`

- [ ] Write tests for idle source, accessible alt, unknown-state fallback, and supplied status fields.
- [ ] Run tests and verify missing-component RED.
- [ ] Implement asset map plus idle fallback and prop-only status rendering.
- [ ] Run tests and verify GREEN.

### Task 3: Chat API

**Files:**
- Create `frontend/tests/chat.spec.js`
- Create `frontend/src/api/chat.js`

- [ ] Write tests for default `/api/chat`, overridden base URL helper behavior,
  POST headers/body, response parsing, and non-2xx errors.
- [ ] Verify RED.
- [ ] Implement native-fetch wrapper with `demo-user` payload mapping.
- [ ] Verify GREEN.

### Task 4: ChatPanel State Machine

**Files:**
- Create `frontend/tests/ChatPanel.spec.js`
- Create `frontend/src/components/ChatPanel.vue`

- [ ] Write initial-render and controlled input tests.
- [ ] Verify RED, implement minimal markup and state, verify GREEN.
- [ ] Add blank-input, Enter, and Shift+Enter tests.
- [ ] Verify RED, implement keyboard/send behavior, verify GREEN.
- [ ] Add pending, immediate user message, duplicate prevention, success,
  failure, and avatar event tests using a mocked API module.
- [ ] Verify RED, implement async state machine with `try/catch/finally`, verify
  GREEN.

### Task 5: App Composition and Visual System

**Files:**
- Create `frontend/tests/App.spec.js`
- Create `frontend/src/App.vue`
- Create `frontend/src/style.css`

- [ ] Write App tests for centralized config rendering and avatar-state event
  response.
- [ ] Verify RED.
- [ ] Compose two-column semantic layout and pass configuration by props.
- [ ] Implement cream/mint/orange design tokens, responsive one-column
  breakpoint, message bubbles, focus states, and reduced-motion handling.
- [ ] Verify App and all component tests GREEN.

### Task 6: Verification

- [ ] Run `npm test -- --run`.
- [ ] Run `npm run build`.
- [ ] Inspect built output and source for direct component fetch calls.
- [ ] Run `git diff --check`.
- [ ] Confirm no backend file changed during v0.32.
- [ ] Report asset path, test/build evidence, dev commands, architecture, and
  backend boundary.

