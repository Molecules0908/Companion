# v0.32.1 Companion Web Demo UX Polish Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Keep the Companion page fixed to the viewport while making the chat history independently scrollable and automatically positioning it at the newest content.

**Architecture:** Constrain the complete CSS height chain from `app-shell` to `chat-panel`, then use a vertical flex layout inside `ChatPanel`. A template ref and one `nextTick`-based helper own immediate scroll-to-bottom behavior after user, assistant, and error updates.

**Tech Stack:** Vue 3 Composition API, native CSS, Vitest, Vue Test Utils, jsdom, Vite

---

## File Structure

- Modify `frontend/src/components/ChatPanel.vue`: introduce the message-container ref, safe immediate scroll helper, and semantic input-area wrapper.
- Modify `frontend/src/style.css`: establish the viewport height chain, internal message scrolling, fixed flex input area, and responsive constraints.
- Modify `frontend/tests/ChatPanel.spec.js`: specify structural and automatic-scroll behavior.
- Create `frontend/tests/Layout.spec.js`: lock down the CSS invariants that prevent document growth.

### Task 1: Specify ChatPanel structure and automatic scrolling

**Files:**
- Modify: `frontend/tests/ChatPanel.spec.js`
- Test: `frontend/tests/ChatPanel.spec.js`

- [ ] **Step 1: Write failing structure tests**

Add assertions to the initial-render test:

```js
expect(wrapper.get('[data-testid="messages-container"]').exists()).toBe(true)
expect(wrapper.get('[data-testid="input-area"]').exists()).toBe(true)
```

These assertions define stable component boundaries without coupling tests to
the exact visual markup inside either region.

- [ ] **Step 2: Run the structure test and verify RED**

Run:

```powershell
npm test -- --run tests/ChatPanel.spec.js
```

Expected: FAIL because `messages-container` and `input-area` test IDs do not yet
exist.

- [ ] **Step 3: Add a reusable scroll test helper**

Add:

```js
function makeScrollable(wrapper) {
  const container = wrapper.get('[data-testid="messages-container"]').element
  Object.defineProperty(container, "scrollHeight", {
    configurable: true,
    value: 640,
  })
  container.scrollTop = 0
  return container
}
```

- [ ] **Step 4: Write the failing user-message scroll test**

Add a test using a pending request:

```js
it("scrolls to the newest user message", async () => {
  const request = deferred()
  sendChatMessage.mockReturnValue(request.promise)
  const wrapper = mountPanel()
  const container = makeScrollable(wrapper)

  await wrapper.get("textarea").setValue("Stay close")
  await wrapper.get("form").trigger("submit")

  expect(container.scrollTop).toBe(container.scrollHeight)
  request.resolve("Always")
  await flushPromises()
})
```

- [ ] **Step 5: Run the user-scroll test and verify RED**

Run:

```powershell
npm test -- --run tests/ChatPanel.spec.js
```

Expected: FAIL with `scrollTop` remaining `0`.

- [ ] **Step 6: Write failing assistant and error scroll tests**

Use a setter spy so each later content update is observable:

```js
function trackScrollWrites(wrapper) {
  const container = wrapper.get('[data-testid="messages-container"]').element
  const writes = []
  Object.defineProperty(container, "scrollHeight", {
    configurable: true,
    value: 640,
  })
  Object.defineProperty(container, "scrollTop", {
    configurable: true,
    get: () => writes.at(-1) ?? 0,
    set: (value) => writes.push(value),
  })
  return writes
}
```

Add one successful request test that expects two writes of `640`, and one
failed request test that expects two writes of `640`: once for the user message
and once for the assistant reply or rendered error.

- [ ] **Step 7: Run the scrolling tests and verify RED**

Run:

```powershell
npm test -- --run tests/ChatPanel.spec.js
```

Expected: all new scrolling assertions fail because the component does not yet
write `scrollTop`.

- [ ] **Step 8: Commit the RED tests**

```powershell
git add frontend/tests/ChatPanel.spec.js
git commit -m "test: specify chat panel scrolling"
```

### Task 2: Implement ChatPanel internal scrolling

**Files:**
- Modify: `frontend/src/components/ChatPanel.vue`
- Test: `frontend/tests/ChatPanel.spec.js`

- [ ] **Step 1: Add the Composition API scroll helper**

Update the Vue import and component state:

```js
import { computed, nextTick, ref } from "vue"

const messageContainer = ref(null)

async function scrollToLatestMessage() {
  await nextTick()
  const container = messageContainer.value
  if (container !== null) {
    container.scrollTop = container.scrollHeight
  }
}
```

- [ ] **Step 2: Scroll after each visible content update**

After appending the user message, call:

```js
await scrollToLatestMessage()
```

After appending the assistant response, call it again. In the `catch` branch,
call it after assigning the error message. Do not place the second scroll call
in `finally`, because `finally` does not itself add visible conversation
content.

- [ ] **Step 3: Add stable message and input boundaries**

Bind the message container:

```vue
<div
  ref="messageContainer"
  class="chat-panel__messages"
  data-testid="messages-container"
  aria-live="polite"
  aria-relevant="additions"
>
```

Wrap the composer and hint:

```vue
<div class="chat-panel__input-area" data-testid="input-area">
  <form class="composer" @submit.prevent="submitMessage">
    <!-- existing composer contents remain unchanged -->
  </form>
  <p class="chat-panel__hint">
    Enter to send · Shift + Enter for a new line
  </p>
</div>
```

- [ ] **Step 4: Run ChatPanel tests and verify GREEN**

Run:

```powershell
npm test -- --run tests/ChatPanel.spec.js
```

Expected: all ChatPanel tests PASS, including existing keyboard, pending, API,
avatar-state, and error tests.

- [ ] **Step 5: Commit the implementation**

```powershell
git add frontend/src/components/ChatPanel.vue frontend/tests/ChatPanel.spec.js
git commit -m "feat: keep chat focused on latest message"
```

### Task 3: Lock the page to the viewport

**Files:**
- Create: `frontend/tests/Layout.spec.js`
- Modify: `frontend/src/style.css`
- Test: `frontend/tests/Layout.spec.js`

- [ ] **Step 1: Write failing stylesheet invariant tests**

Create a test that reads `src/style.css` and normalizes whitespace:

```js
import { readFileSync } from "node:fs"
import { fileURLToPath } from "node:url"
import { describe, expect, it } from "vitest"

const stylesheet = readFileSync(
  fileURLToPath(new URL("../src/style.css", import.meta.url)),
  "utf8",
).replace(/\s+/g, " ")

describe("viewport chat layout", () => {
  it("locks the application height to the viewport", () => {
    expect(stylesheet).toMatch(
      /\.app-shell\s*\{[^}]*height:\s*100vh;[^}]*height:\s*100dvh;[^}]*overflow:\s*hidden;/,
    )
  })

  it("keeps the message history as the scrolling owner", () => {
    expect(stylesheet).toMatch(
      /\.chat-panel__messages\s*\{[^}]*flex:\s*1;[^}]*min-height:\s*0;[^}]*overflow-y:\s*auto;/,
    )
    expect(stylesheet).toMatch(
      /\.chat-panel__input-area\s*\{[^}]*flex:\s*0 0 auto;/,
    )
  })

  it("does not force mobile chat minimum heights", () => {
    expect(stylesheet).not.toMatch(/\.chat-panel\s*\{[^}]*min-height:\s*(620|560)px;/)
  })
})
```

- [ ] **Step 2: Run the layout tests and verify RED**

Run:

```powershell
npm test -- --run tests/Layout.spec.js
```

Expected: FAIL because `.app-shell` still uses `min-height`, `.chat-panel` is
grid-based, `.chat-panel__input-area` is absent, and mobile minimum heights
remain.

- [ ] **Step 3: Implement the viewport height chain**

Update the page root:

```css
html,
body,
#app {
  min-width: 320px;
  height: 100%;
  margin: 0;
  overflow: hidden;
}

.app-shell {
  display: grid;
  grid-template-rows: auto minmax(0, 1fr) auto;
  height: 100vh;
  height: 100dvh;
  min-height: 0;
  overflow: hidden;
}
```

Keep the existing padding, positioning, isolation, and visual properties.

- [ ] **Step 4: Constrain the layout descendants**

Update the existing selectors:

```css
.companion-space {
  min-height: 0;
}

.chat-region {
  min-width: 0;
  min-height: 0;
  overflow: hidden;
}

.chat-panel {
  display: flex;
  flex-direction: column;
  min-height: 0;
  height: 100%;
}

.chat-panel__messages {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
}

.chat-panel__input-area {
  flex: 0 0 auto;
}
```

Preserve all existing colors, spacing, borders, shadows, and typography.

- [ ] **Step 5: Constrain responsive layouts**

At the mobile breakpoint, use a two-row grid inside `companion-space`, with the
Companion presentation row sized to content and the ChatPanel row receiving the
remaining height:

```css
.companion-space {
  grid-template-columns: 1fr;
  grid-template-rows: auto minmax(0, 1fr);
}
```

Remove the `620px` and `560px` ChatPanel minimum heights. Apply compact,
viewport-safe sizing to the existing Companion avatar and presentation spacing
without changing the component order or visual identity.

- [ ] **Step 6: Run layout and component tests and verify GREEN**

Run:

```powershell
npm test -- --run tests/Layout.spec.js tests/ChatPanel.spec.js tests/App.spec.js
```

Expected: all selected tests PASS.

- [ ] **Step 7: Commit the viewport layout**

```powershell
git add frontend/src/style.css frontend/tests/Layout.spec.js
git commit -m "fix: constrain chat layout to viewport"
```

### Task 4: Full frontend verification

**Files:**
- Verify: `frontend/`

- [ ] **Step 1: Run the complete component and API test suite**

Run:

```powershell
npm test -- --run
```

Expected: all frontend test files and tests PASS with no failures.

- [ ] **Step 2: Build the production bundle**

Run:

```powershell
npm run build
```

Expected: Vite completes successfully and emits the production bundle under
`frontend/dist/`.

- [ ] **Step 3: Check the frontend-only boundary**

Run from the repository root:

```powershell
git status --short
git diff --check
```

Expected: v0.32.1 implementation changes are restricted to the planned
`frontend/` files and documentation; pre-existing backend changes remain
untouched.

- [ ] **Step 4: Record verification evidence**

Report the exact test count, build result, changed frontend files, and the
viewport/internal-scroll behavior implemented.
