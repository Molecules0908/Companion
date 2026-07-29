# v0.32 Companion Web Demo Design

## Goal

Create the first interactive Companion web experience using Vue 3 and Vite.
The page presents an AI pet as a warm companion, lets a demo user send chat
messages to the existing FastAPI `/chat` endpoint, and displays replies.

The experience should feel like a small shared space with an AI companion, not
like a generic model console.

## Visual Direction

The approved direction is a "warm desktop companion pod":

- Cream-white page background.
- Soft mint surfaces and status accents.
- Warm orange primary actions and highlights.
- Rounded cards, restrained shadows, generous spacing, and light technology
  cues.
- No dark glassmorphism, high-saturation game styling, dashboard density, or
  external UI framework.

Desktop uses two columns:

```text
┌────────────────────┬─────────────────────────────────┐
│ Companion portrait │ Conversation                    │
│ Name and presence  │ Messages                        │
│ Personality/status │ Composer                        │
└────────────────────┴─────────────────────────────────┘
```

Mobile uses one column:

```text
Companion portrait/status
Conversation
Composer
```

## Project Structure

Create a standalone Vue 3 + Vite project:

```text
frontend/
  index.html
  package.json
  vite.config.js
  src/
    main.js
    App.vue
    style.css
    api/
      chat.js
    assets/
      companion_idle.png
    components/
      CompanionAvatar.vue
      ChatPanel.vue
      StatusCard.vue
  tests/
    setup.js
    CompanionAvatar.spec.js
    StatusCard.spec.js
    ChatPanel.spec.js
    chat.spec.js
    App.spec.js
```

Vitest, Vue Test Utils, and jsdom provide component tests. The UI uses native
CSS and native `fetch`; axios and component libraries are not introduced.

## Companion Asset

The user-supplied pixel-art robot is the source for
`src/assets/companion_idle.png`. Its solid green background will be removed
locally and verified, preserving the original character rather than
regenerating it.

`CompanionAvatar` imports assets into an internal state map:

```js
const avatarSources = {
  idle: companionIdle,
}
```

It accepts `avatarState` as a prop. Unknown or not-yet-supplied states fall
back to `idle`. This gives `happy`, `thinking`, and `sleep` a stable extension
point without embedding paths in App or chat logic. When future assets are
added, only the asset map changes.

## App State and Data Flow

`App.vue` owns the current Demo configuration:

```js
const companion = {
  name: "Companion",
  personality: "Patient, friendly, and always ready to listen.",
  onlineStatus: "Online",
  companionStatus: "Here with you",
  avatarState: "idle",
}
```

The components do not contain default Companion identity copy.

Data flow:

```text
App configuration
   ├── CompanionAvatar props
   ├── StatusCard props
   └── ChatPanel
          └── avatar-state-change event
                  ↓
              App state
```

`App.vue` updates only `avatarState` in response to ChatPanel events.

## Components

### CompanionAvatar

Responsibilities:

- Accept `avatarState`.
- Resolve the matching asset with idle fallback.
- Render accessible image alt text supplied from the Companion name.
- Expose a stable visual container for future animations.

It does not know chat state, APIs, or Companion business configuration.

### StatusCard

Receives and renders:

- `name`
- `personality`
- `onlineStatus`
- `companionStatus`

It does not define fallback identity copy or fetch data.

### ChatPanel

Owns:

- Local `messages` array with `user` and `assistant` roles.
- Composer text.
- Pending and error state.
- Sending through `sendChatMessage`.

It does not own Companion identity configuration and does not call `fetch`
directly.

Initial UI includes a gentle non-message welcome panel so no fabricated
assistant response is stored before the first request.

## Chat Interaction

Request:

```json
{
  "user_id": "demo-user",
  "message": "<trimmed message>"
}
```

Response:

```json
{
  "reply": "<assistant reply>"
}
```

Rules:

- Blank or whitespace-only messages do nothing.
- Enter sends.
- Shift+Enter inserts a newline.
- Sending immediately appends the user message and clears the composer.
- Only one request may be active.
- While pending, the send button and composer are disabled and ChatPanel emits
  `avatar-state-change` with `"thinking"`.
- Success appends one assistant message.
- Failure preserves the user message, displays a readable inline error, and
  does not create an assistant placeholder.
- Both success and failure emit `"idle"` after completion.
- No queue, retry, streaming, typewriter effect, or concurrent sending is
  implemented.

## API Module

`src/api/chat.js` exposes:

```js
sendChatMessage({ userId, message })
```

The base URL is:

```js
import.meta.env.VITE_API_BASE_URL || "/api"
```

It posts JSON to `${baseUrl}/chat`, verifies `response.ok`, parses JSON, and
returns `data.reply`. On non-2xx responses it throws a readable `Error`.

Components never contain URLs, `fetch`, proxy details, or response parsing.

## Development Proxy

Vite proxies:

```js
"/api" → "http://127.0.0.1:8000"
```

The `/api` prefix is removed, so `/api/chat` reaches FastAPI `/chat`.

No backend CORS middleware or backend architecture changes are required.
Production may provide `VITE_API_BASE_URL` or use a reverse proxy/gateway.

## Test Strategy

### CompanionAvatar

- Renders the idle asset.
- Uses supplied accessible name.
- Unknown states fall back to idle.
- A future-state prop does not leak paths into parent logic.

### StatusCard

- Renders every supplied field.
- Does not substitute hardcoded Companion identity.

### ChatPanel

- Initial render.
- Input binding.
- Enter sends and Shift+Enter does not send.
- Blank input is rejected.
- User message appears before request resolution.
- Pending UI disables duplicate sends.
- Success adds assistant response.
- Failure shows error and adds no assistant message.
- Thinking and idle avatar events are emitted in order.

### API

- Correct URL, POST method, headers, demo user payload, and message.
- Environment base URL behavior.
- Successful reply parsing.
- Non-2xx failure behavior.

### App

- Passes centralized configuration to visual components.
- Applies avatar-state events.
- Responsive structure contains both Companion and chat regions.

## Backend Boundary

No backend file is modified. In particular, v0.32 does not change AgentBrain,
AgentController, Runtime, ChatService, Memory, Conversation, or Companion.

## Explicit Non-Goals

This Demo does not implement authentication, configurable users, persisted
browser history, streaming, retry, voice, vision, avatar animation, multiple
Companions, status APIs, production deployment, or state management libraries.

