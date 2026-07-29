import { mount } from "@vue/test-utils"
import { describe, expect, it } from "vitest"

import App from "../src/App.vue"
import ChatPanel from "../src/components/ChatPanel.vue"
import CompanionAvatar from "../src/components/CompanionAvatar.vue"
import StatusCard from "../src/components/StatusCard.vue"

describe("App", () => {
  it("renders the centralized companion configuration", () => {
    const wrapper = mount(App)
    const avatar = wrapper.getComponent(CompanionAvatar)
    const status = wrapper.getComponent(StatusCard)

    expect(avatar.props()).toMatchObject({
      avatarState: "idle",
      companionName: "Companion",
    })
    expect(status.props()).toMatchObject({
      name: "Companion",
      personality: "Patient, friendly, and always ready to listen.",
      onlineStatus: "Online",
      companionStatus: "Here with you",
    })
    expect(wrapper.get('[data-testid="companion-region"]').exists()).toBe(true)
    expect(wrapper.get('[data-testid="chat-region"]').exists()).toBe(true)
  })

  it("owns avatar state changes emitted by ChatPanel", async () => {
    const wrapper = mount(App)
    const chat = wrapper.getComponent(ChatPanel)

    chat.vm.$emit("avatar-state-change", "thinking")
    await wrapper.vm.$nextTick()

    expect(
      wrapper.getComponent(CompanionAvatar).props("avatarState"),
    ).toBe("thinking")

    chat.vm.$emit("avatar-state-change", "idle")
    await wrapper.vm.$nextTick()

    expect(
      wrapper.getComponent(CompanionAvatar).props("avatarState"),
    ).toBe("idle")

    const avatarState = {
      status: "idle",
      expression: "happy",
      action: "wave",
    }
    chat.vm.$emit("avatar-state-change", avatarState)
    await wrapper.vm.$nextTick()

    expect(
      wrapper.getComponent(CompanionAvatar).props("avatarState"),
    ).toEqual(avatarState)
  })
})
