# v0.32.1 Companion Web Demo UX Polish Design

## Goal

Keep the Companion demo fixed to the browser viewport while allowing only the
chat message history to scroll. The message composer must remain visible as the
conversation grows, without changing the existing warm desktop-companion visual
direction or chat behavior.

## Scope

This change is limited to `frontend/`. It does not modify the backend, Chat API,
Agent, Memory, Runtime, avatar behavior, or status-card behavior.

## Layout Design

The application height chain is:

```text
viewport
  -> app-shell
    -> companion-space
      -> chat-panel
        -> messages-container
        -> input-area
```

`app-shell` uses `height: 100vh` as a compatibility fallback followed by
`height: 100dvh`, and hides outer overflow. Every constrained layout element in
the chain uses `min-height: 0` so its children may shrink instead of forcing the
document to grow.

On desktop, `companion-space` keeps the existing two-column layout. On mobile it
keeps a single-column layout: the Companion presentation area takes its content
height, while the chat panel receives the remaining viewport space. Existing
mobile `min-height` rules that force document growth are removed or replaced by
viewport-constrained sizing.

## ChatPanel Structure

`ChatPanel` becomes a vertical flex container:

```text
chat-panel
  messages-container
  error/status region
  input-area
```

The message container uses:

- `flex: 1`
- `min-height: 0`
- `overflow-y: auto`

The input area remains the final flex item and therefore stays at the bottom of
the panel. It does not use `position: fixed` or `position: sticky`.

Existing semantics remain unchanged:

- Enter sends.
- Shift+Enter inserts a newline.
- Blank messages do not send.
- Pending requests disable duplicate sends.
- Avatar state changes from `idle` to `thinking` and back.
- User messages are rendered immediately.
- Successful replies append an assistant message.
- Failures show a readable error and do not fabricate an assistant reply.

## Automatic Scrolling

The component obtains the message container through a Vue template `ref`.
Scrolling is performed by one focused helper:

```text
await nextTick()
if the element exists:
    element.scrollTop = element.scrollHeight
```

The helper runs after:

- the user message is appended;
- the assistant reply is appended;
- the error state is rendered.

Scrolling is immediate. The implementation does not use smooth scrolling,
`ResizeObserver`, third-party scrolling libraries, or direct operations on a
missing DOM node.

## Testing Strategy

Tests use Vitest, Vue Test Utils, and jsdom.

Component tests verify:

- the message container exists;
- the input area remains present;
- sending a user message scrolls the message container to its `scrollHeight`;
- receiving an assistant reply scrolls again;
- rendering an error scrolls again;
- all existing keyboard, pending, API, error, and avatar-state behavior remains.

Layout regression tests inspect the shipped stylesheet and verify:

- the application has `100vh` and `100dvh` viewport constraints;
- the application prevents outer scrolling;
- the height chain contains the necessary `min-height: 0` constraints;
- the messages container owns vertical scrolling;
- the input area is a non-shrinking flex item;
- obsolete mobile minimum heights do not reintroduce document growth.

Because jsdom does not perform browser layout, the “page does not grow” behavior
is verified through these explicit CSS invariants rather than unreliable
geometry assertions.

## Verification

Run:

```text
npm test -- --run
npm run build
```

The complete existing frontend test suite must remain green, and the production
Vite build must succeed.

## Non-Goals

This stage does not add:

- smooth or animated scrolling;
- request concurrency or queues;
- streaming responses;
- retries;
- sticky or fixed composers;
- backend CORS changes;
- backend or API changes.
