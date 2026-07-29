import { flushPromises, mount } from "@vue/test-utils"
import { beforeEach, describe, expect, it, vi } from "vitest"

import { sendChatMessage } from "../src/api/chat.js"
import ChatPanel from "../src/components/ChatPanel.vue"

vi.mock("../src/api/chat.js", () => ({
  sendChatMessage: vi.fn(),
}))

function deferred() {
  let resolve
  let reject
  const promise = new Promise((resolvePromise, rejectPromise) => {
    resolve = resolvePromise
    reject = rejectPromise
  })
  return { promise, reject, resolve }
}

function mountPanel() {
  return mount(ChatPanel)
}

const happyAvatarState = {
  status: "idle",
  expression: "happy",
  action: "wave",
}

const defaultAvatarState = {
  status: "idle",
  expression: "neutral",
  action: "none",
}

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

beforeEach(() => {
  sendChatMessage.mockReset()
})

describe("ChatPanel", () => {
  it("renders an empty welcoming conversation and composer", () => {
    const wrapper = mountPanel()

    expect(wrapper.get('[data-testid="welcome"]').exists()).toBe(true)
    expect(wrapper.findAll('[data-testid="message"]')).toHaveLength(0)
    expect(wrapper.get("textarea").attributes("placeholder")).toContain(
      "Share what is on your mind",
    )
    expect(wrapper.get('button[type="submit"]').attributes()).toHaveProperty(
      "disabled",
    )
    expect(
      wrapper.get('[data-testid="messages-container"]').exists(),
    ).toBe(true)
    expect(wrapper.get('[data-testid="input-area"]').exists()).toBe(true)
  })

  it("binds composer input and ignores whitespace-only messages", async () => {
    const wrapper = mountPanel()
    const textarea = wrapper.get("textarea")

    await textarea.setValue("   ")
    await wrapper.get("form").trigger("submit")

    expect(sendChatMessage).not.toHaveBeenCalled()
    expect(wrapper.findAll('[data-testid="message"]')).toHaveLength(0)

    await textarea.setValue("Hello")
    expect(wrapper.get('button[type="submit"]').attributes("disabled")).toBe(
      undefined,
    )
  })

  it("sends with Enter and leaves Shift+Enter for a newline", async () => {
    sendChatMessage.mockResolvedValue({
      reply: "Hello back",
      conversationId: "conversation-1",
    })
    const wrapper = mountPanel()
    const textarea = wrapper.get("textarea")

    await textarea.setValue("First line")
    await textarea.trigger("keydown", {
      key: "Enter",
      shiftKey: true,
    })
    expect(sendChatMessage).not.toHaveBeenCalled()

    await textarea.setValue("Hello")
    await textarea.trigger("keydown", { key: "Enter" })
    await flushPromises()

    expect(sendChatMessage).toHaveBeenCalledWith({
      userId: "demo-user",
      message: "Hello",
      conversationId: null,
    })
  })

  it("shows the user message immediately and blocks duplicate sends", async () => {
    const request = deferred()
    sendChatMessage.mockReturnValue(request.promise)
    const wrapper = mountPanel()
    const textarea = wrapper.get("textarea")

    await textarea.setValue("Stay with me")
    await wrapper.get("form").trigger("submit")

    const messages = wrapper.findAll('[data-testid="message"]')
    expect(messages).toHaveLength(1)
    expect(messages[0].attributes("data-role")).toBe("user")
    expect(messages[0].text()).toContain("Stay with me")
    expect(textarea.element.value).toBe("")
    expect(textarea.attributes()).toHaveProperty("disabled")
    expect(wrapper.get('button[type="submit"]').attributes()).toHaveProperty(
      "disabled",
    )

    await wrapper.get("form").trigger("submit")
    expect(sendChatMessage).toHaveBeenCalledTimes(1)

    request.resolve({
      reply: "I am here",
      conversationId: "conversation-1",
    })
    await flushPromises()
  })

  it("adds the assistant reply and emits thinking then idle", async () => {
    sendChatMessage.mockResolvedValue({
      reply: "I am right here.",
      conversationId: "conversation-1",
      avatarState: happyAvatarState,
    })
    const wrapper = mountPanel()

    await wrapper.get("textarea").setValue("Hello")
    await wrapper.get("form").trigger("submit")
    await flushPromises()

    const messages = wrapper.findAll('[data-testid="message"]')
    expect(messages).toHaveLength(2)
    expect(messages[1].attributes("data-role")).toBe("assistant")
    expect(messages[1].text()).toContain("I am right here.")
    expect(wrapper.emitted("avatar-state-change")).toEqual([
      ["thinking"],
      [happyAvatarState],
    ])
    expect(wrapper.find('[role="alert"]').exists()).toBe(false)
  })

  it("keeps the user message and shows an error without a fake reply", async () => {
    sendChatMessage.mockRejectedValue(new Error("network failed"))
    const wrapper = mountPanel()

    await wrapper.get("textarea").setValue("Can you hear me?")
    await wrapper.get("form").trigger("submit")
    await flushPromises()

    const messages = wrapper.findAll('[data-testid="message"]')
    expect(messages).toHaveLength(1)
    expect(messages[0].attributes("data-role")).toBe("user")
    expect(wrapper.get('[role="alert"]').text()).toContain(
      "couldn't reach your companion",
    )
    expect(wrapper.emitted("avatar-state-change")).toEqual([
      ["thinking"],
      [defaultAvatarState],
    ])
    expect(wrapper.get("textarea").attributes("disabled")).toBe(undefined)
  })

  it("scrolls to the latest user message immediately after sending", async () => {
    const request = deferred()
    sendChatMessage.mockReturnValue(request.promise)
    const wrapper = mountPanel()
    const writes = trackScrollWrites(wrapper)

    await wrapper.get("textarea").setValue("Stay close")
    await wrapper.get("form").trigger("submit")

    expect(writes).toEqual([640])

    request.resolve({
      reply: "Always",
      conversationId: "conversation-1",
    })
    await flushPromises()
  })

  it("scrolls again when the assistant reply is rendered", async () => {
    sendChatMessage.mockResolvedValue({
      reply: "I am here",
      conversationId: "conversation-1",
    })
    const wrapper = mountPanel()
    const writes = trackScrollWrites(wrapper)

    await wrapper.get("textarea").setValue("Stay close")
    await wrapper.get("form").trigger("submit")
    await flushPromises()

    expect(writes).toEqual([640, 640])
  })

  it("scrolls again when an error is rendered", async () => {
    sendChatMessage.mockRejectedValue(new Error("network failed"))
    const wrapper = mountPanel()
    const writes = trackScrollWrites(wrapper)

    await wrapper.get("textarea").setValue("Stay close")
    await wrapper.get("form").trigger("submit")
    await flushPromises()

    expect(writes).toEqual([640, 640])
  })

  it("reuses the conversation ID returned by the first reply", async () => {
    sendChatMessage
      .mockResolvedValueOnce({
        reply: "First reply",
        conversationId: "conversation-1",
      })
      .mockResolvedValueOnce({
        reply: "Second reply",
        conversationId: "conversation-1",
      })
    const wrapper = mountPanel()

    await wrapper.get("textarea").setValue("First")
    await wrapper.get("form").trigger("submit")
    await flushPromises()
    await wrapper.get("textarea").setValue("Second")
    await wrapper.get("form").trigger("submit")
    await flushPromises()

    expect(sendChatMessage).toHaveBeenNthCalledWith(1, {
      userId: "demo-user",
      message: "First",
      conversationId: null,
    })
    expect(sendChatMessage).toHaveBeenNthCalledWith(2, {
      userId: "demo-user",
      message: "Second",
      conversationId: "conversation-1",
    })
  })
})
