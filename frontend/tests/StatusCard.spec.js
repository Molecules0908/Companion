import { mount } from "@vue/test-utils"
import { describe, expect, it } from "vitest"

import StatusCard from "../src/components/StatusCard.vue"

describe("StatusCard", () => {
  it("renders every supplied companion field", () => {
    const wrapper = mount(StatusCard, {
      props: {
        name: "Nova",
        personality: "Patient and curious.",
        onlineStatus: "Online",
        companionStatus: "Here with you",
      },
    })

    expect(wrapper.get("h1").text()).toBe("Nova")
    expect(wrapper.text()).toContain("Patient and curious.")
    expect(wrapper.text()).toContain("Online")
    expect(wrapper.text()).toContain("Here with you")
  })

  it("does not substitute a hardcoded companion identity", () => {
    const wrapper = mount(StatusCard, {
      props: {
        name: "Orbit",
        personality: "Quiet and thoughtful.",
        onlineStatus: "Resting",
        companionStatus: "Listening nearby",
      },
    })

    expect(wrapper.text()).toContain("Orbit")
    expect(wrapper.text()).toContain("Quiet and thoughtful.")
    expect(wrapper.text()).not.toContain("Patient, friendly")
  })
})
