import { readFileSync } from "node:fs"
import { resolve } from "node:path"

import { describe, expect, it } from "vitest"

const stylesheet = readFileSync(
  resolve("src/style.css"),
  "utf8",
).replace(/\s+/g, " ")

describe("viewport chat layout", () => {
  it("locks the application height to the viewport", () => {
    expect(stylesheet).toMatch(
      /\.app-shell \{[^}]*height: 100vh;[^}]*height: 100dvh;[^}]*min-height: 0;[^}]*overflow: hidden;/,
    )
  })

  it("allows every chat layout level to shrink inside the viewport", () => {
    expect(stylesheet).toMatch(/\.companion-space \{[^}]*min-height: 0;/)
    expect(stylesheet).toMatch(/\.chat-region \{[^}]*min-height: 0;/)
    expect(stylesheet).toMatch(/\.chat-panel \{[^}]*min-height: 0;/)
  })

  it("keeps the message history as the scrolling owner", () => {
    expect(stylesheet).toMatch(
      /\.chat-panel__messages \{[^}]*flex: 1;[^}]*min-height: 0;[^}]*overflow-y: auto;/,
    )
    expect(stylesheet).toMatch(
      /\.chat-panel__input-area \{[^}]*flex: 0 0 auto;/,
    )
  })

  it("does not force mobile chat minimum heights", () => {
    expect(stylesheet).not.toMatch(
      /\.chat-panel \{[^}]*min-height: (?:620|560)px;/,
    )
  })
})
