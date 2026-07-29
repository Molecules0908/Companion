import { afterEach, describe, expect, it, vi } from "vitest"

import {
  createChatClient,
  sendChatMessage,
} from "../src/api/chat.js"

afterEach(() => {
  vi.unstubAllGlobals()
})

describe("chat API", () => {
  it("posts the demo user message through the default Vite proxy", async () => {
    const fetchMock = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({
        reply: "Hello back",
        conversation_id: "conversation-1",
        avatar_state: {
          status: "idle",
          expression: "happy",
          action: "wave",
        },
      }),
    })
    vi.stubGlobal("fetch", fetchMock)

    const result = await sendChatMessage({
      userId: "demo-user",
      message: "Hello",
      conversationId: null,
    })

    expect(result).toEqual({
      reply: "Hello back",
      conversationId: "conversation-1",
      avatarState: {
        status: "idle",
        expression: "happy",
        action: "wave",
      },
    })
    expect(fetchMock).toHaveBeenCalledWith("/api/chat", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        user_id: "demo-user",
        message: "Hello",
        conversation_id: null,
      }),
    })
  })

  it("supports an overridden API base URL", async () => {
    const fetchMock = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({
        reply: "Configured",
        conversation_id: "conversation-existing",
      }),
    })
    const client = createChatClient({
      baseUrl: "https://companion.example/api/",
      fetchImpl: fetchMock,
    })

    await client({
      userId: "demo-user",
      message: "Hello",
      conversationId: "conversation-existing",
    })

    expect(fetchMock.mock.calls[0][0]).toBe(
      "https://companion.example/api/chat",
    )
  })

  it("throws a readable error for non-success responses", async () => {
    const fetchMock = vi.fn().mockResolvedValue({
      ok: false,
      status: 503,
    })
    const client = createChatClient({ fetchImpl: fetchMock })

    await expect(
      client({
        userId: "demo-user",
        message: "Hello",
        conversationId: null,
      }),
    ).rejects.toThrow("Chat request failed (503)")
  })

  it("propagates fetch and response parsing errors", async () => {
    const error = new TypeError("network failed")
    const client = createChatClient({
      fetchImpl: vi.fn().mockRejectedValue(error),
    })

    await expect(
      client({
        userId: "demo-user",
        message: "Hello",
        conversationId: null,
      }),
    ).rejects.toBe(error)
  })
})
