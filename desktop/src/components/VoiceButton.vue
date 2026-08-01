<script setup>
import { computed } from 'vue'

const props = defineProps({
  disabled: {
    type: Boolean,
    default: false,
  },
  state: {
    type: String,
    default: 'idle',
    validator: (value) => ['idle', 'recording', 'processing'].includes(value),
  },
  serverStatus: {
    type: String,
    default: 'ready',
    validator: (value) => ['starting', 'ready', 'offline', 'error'].includes(value),
  },
})

defineEmits(['activate'])

const label = computed(() => ({
  idle: 'Start voice input',
  recording: 'Stop voice input',
  processing: 'Processing voice input',
})[props.state])
const serverLabel = computed(() => ({
  starting: 'Voice server starting',
  offline: 'Voice server offline',
  error: 'Voice server error',
})[props.serverStatus])
const effectiveLabel = computed(() => (
  props.state === 'recording' ? label.value : (serverLabel.value ?? label.value)
))
const unavailable = computed(() => (
  props.serverStatus !== 'ready' && props.state !== 'recording'
))
</script>

<template>
  <button
    type="button"
    class="voice-button voice-button--interactive"
    :class="`voice-button--${state}`"
    data-testid="voice-button"
    :data-voice-state="state"
    :data-voice-server-status="serverStatus"
    :disabled="disabled || unavailable"
    :aria-label="effectiveLabel"
    @click="$emit('activate')"
  >
    {{ unavailable ? serverStatus : (state === 'recording' ? 'Stop' : 'Mic') }}
  </button>
</template>

<style scoped>
.voice-button {
  min-width: 32px;
  height: 28px;
  padding: 0 6px;
  border: 1px solid rgb(255 255 255 / 45%);
  border-radius: 14px;
  background: rgb(255 255 255 / 72%);
  cursor: pointer;
  font-size: 10px;
}

.voice-button--interactive {
  -webkit-app-region: no-drag;
}

.voice-button:disabled {
  cursor: default;
  opacity: 0.55;
}
</style>
