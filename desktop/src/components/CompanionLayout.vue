<script setup>
import { computed } from 'vue'

const props = defineProps({
  mode: {
    type: String,
    default: 'companion',
    validator: (value) => ['companion', 'chat'].includes(value),
  },
})

const emit = defineEmits(['change-mode'])
const nextMode = computed(
  () => (props.mode === 'companion' ? 'chat' : 'companion'),
)

const requestModeChange = () => {
  emit('change-mode', nextMode.value)
}
</script>

<template>
  <main
    class="desktop-companion companion-layout"
    :class="`companion-layout--${mode}`"
  >
    <slot name="avatar" />
    <div
      v-show="mode === 'chat'"
      class="companion-layout__history"
    >
      <slot name="history" />
    </div>
    <slot name="bubble" />
    <slot name="input" />
    <slot name="controls" />
    <button
      type="button"
      class="mode-toggle mode-toggle--interactive"
      data-testid="mode-toggle"
      :aria-label="mode === 'companion' ? 'Open chat mode' : 'Close chat mode'"
      @click="requestModeChange"
    >
      {{ mode === 'companion' ? '💬' : '×' }}
    </button>
  </main>
</template>
