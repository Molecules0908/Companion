<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'

import concernedAvatar from '../assets/avatar/concerned.png'
import happyAvatar from '../assets/avatar/happy.png'
import idleAvatar from '../assets/avatar/idle.png'
import thinkingAvatar from '../assets/avatar/thinking.png'


const props = defineProps({
  avatarState: {
    type: Object,
    default: () => ({
      status: 'idle',
      expression: 'neutral',
      action: 'none',
    }),
  },
  emotion: {
    type: String,
    default: 'neutral',
  },
  runtimeStore: {
    type: Object,
    default: null,
  },
})

const runtimeSnapshot = ref(props.runtimeStore?.getSnapshot() ?? null)
let unsubscribeRuntime = null

onMounted(() => {
  if (props.runtimeStore !== null) {
    runtimeSnapshot.value = props.runtimeStore.getSnapshot()
    unsubscribeRuntime = props.runtimeStore.subscribe((snapshot) => {
      runtimeSnapshot.value = snapshot
    })
  }
})

onBeforeUnmount(() => {
  if (unsubscribeRuntime !== null) {
    unsubscribeRuntime()
  }
})

const displayState = computed(() => runtimeSnapshot.value ?? {
  ...props.avatarState,
  emotion: props.emotion,
})

const avatarSources = {
  neutral: idleAvatar,
  happy: happyAvatar,
  thinking: thinkingAvatar,
  concerned: concernedAvatar,
}

const avatarSource = computed(
  () => avatarSources[displayState.value.expression] ?? idleAvatar,
)

const avatarClasses = computed(() => [
  `avatar--${displayState.value.status}`,
  `avatar--${displayState.value.expression}`,
  `avatar--status-${displayState.value.status}`,
  `avatar--emotion-${displayState.value.emotion}`,
  `avatar--action-${displayState.value.action}`,
])
</script>

<template>
  <figure
    class="companion-avatar companion-avatar--draggable"
    :class="avatarClasses"
    :data-avatar-status="displayState.status"
    :data-avatar-expression="displayState.expression"
    :data-avatar-action="displayState.action"
  >
    <img
      :src="avatarSource"
      alt="Companion robot avatar"
      draggable="false"
    />
  </figure>
</template>
