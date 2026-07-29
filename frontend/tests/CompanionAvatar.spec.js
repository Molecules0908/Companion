import { mount } from "@vue/test-utils"
import { describe, expect, it } from "vitest"

import companionIdle from "../src/assets/companion_idle.png"
import CompanionAvatar from "../src/components/CompanionAvatar.vue"

describe("CompanionAvatar", () => {
  it("renders the idle companion asset and accessible name", () => {
    const wrapper = mount(CompanionAvatar, {
      props: {
        avatarState: "idle",
        companionName: "Companion",
      },
    })

    const image = wrapper.get("img")
    expect(image.attributes("src")).toBe(companionIdle)
    expect(image.attributes("alt")).toBe("Companion companion avatar")
    expect(wrapper.attributes("data-avatar-status")).toBe("idle")
    expect(wrapper.attributes("data-avatar-lifecycle")).toBe("idle")
    expect(wrapper.attributes("data-avatar-expression")).toBe("neutral")
    expect(wrapper.attributes("data-avatar-action")).toBe("none")
  })

  it("falls back to idle when a future state has no asset yet", () => {
    const wrapper = mount(CompanionAvatar, {
      props: {
        avatarState: "thinking",
        companionName: "Companion",
      },
    })

    expect(wrapper.get("img").attributes("src")).toBe(companionIdle)
    expect(wrapper.attributes("data-avatar-status")).toBe("thinking")
    expect(wrapper.attributes("data-avatar-lifecycle")).toBe("thinking")
  })

  it("exposes the structured backend avatar state", () => {
    const wrapper = mount(CompanionAvatar, {
      props: {
        avatarState: {
          status: "idle",
          expression: "happy",
          action: "wave",
        },
        companionName: "Companion",
      },
    })

    expect(wrapper.get("img").attributes("src")).toBe(companionIdle)
    expect(wrapper.attributes("data-avatar-status")).toBe("idle")
    expect(wrapper.attributes("data-avatar-expression")).toBe("happy")
    expect(wrapper.attributes("data-avatar-action")).toBe("wave")
  })

  it("keeps lifecycle separate from expression and action", () => {
    const wrapper = mount(CompanionAvatar, {
      props: {
        avatarState: {
          lifecycle: "thinking",
          status: "idle",
          expression: "happy",
          action: "wave",
        },
        companionName: "Companion",
      },
    })

    expect(wrapper.attributes("data-avatar-lifecycle")).toBe("thinking")
    expect(wrapper.attributes("data-avatar-status")).toBe("idle")
    expect(wrapper.attributes("data-avatar-expression")).toBe("happy")
    expect(wrapper.attributes("data-avatar-action")).toBe("wave")
    expect(wrapper.get("img").attributes("src")).toBe(companionIdle)
  })
})
