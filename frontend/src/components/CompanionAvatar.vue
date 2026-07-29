<script setup>
import { computed } from "vue"

import companionIdle from "../assets/companion_idle.png"

const props = defineProps({
  avatarState: {
    type: [String, Object],
    required: true,
  },
  companionName: {
    type: String,
    required: true,
  },
})

const avatarSources = {
  idle: companionIdle,
}

const normalizedAvatarState = computed(() => {
  if (typeof props.avatarState === "string") {
    return {
      lifecycle: props.avatarState,
      status: props.avatarState,
      expression: "neutral",
      action: "none",
    }
  }
  return {
    lifecycle: (
      props.avatarState?.lifecycle
      ?? props.avatarState?.status
      ?? "idle"
    ),
    status: props.avatarState?.status ?? "idle",
    expression: props.avatarState?.expression ?? "neutral",
    action: props.avatarState?.action ?? "none",
  }
})

const avatarSource = computed(
  () => (
    avatarSources[normalizedAvatarState.value.lifecycle]
    ?? avatarSources.idle
  ),
)
</script>

<template>
  <figure
    class="companion-avatar"
    :data-avatar-lifecycle="normalizedAvatarState.lifecycle"
    :data-avatar-status="normalizedAvatarState.status"
    :data-avatar-expression="normalizedAvatarState.expression"
    :data-avatar-action="normalizedAvatarState.action"
  >
    <div class="companion-avatar__glow" aria-hidden="true"></div>
    <img
      :src="avatarSource"
      :alt="`${companionName} companion avatar`"
    />
  </figure>
</template>
