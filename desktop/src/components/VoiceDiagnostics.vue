<script setup>
defineProps({
  diagnostics: {
    type: Object,
    required: true,
  },
})
</script>

<template>
  <aside
    class="voice-diagnostics voice-diagnostics--interactive"
    :data-voice-diagnostics-status="diagnostics.status"
    aria-label="Voice diagnostics"
  >
    <span>{{ diagnostics.status }} · {{ diagnostics.restartCount }}</span>
    <span
      v-if="diagnostics.lastError"
      data-testid="voice-diagnostics-error"
      class="voice-diagnostics__error"
    >
      {{ diagnostics.lastError }}
    </span>
  </aside>
</template>

<style scoped>
.voice-diagnostics {
  position: absolute;
  top: 38px;
  right: 10px;
  z-index: 5;
  display: grid;
  max-width: 150px;
  gap: 2px;
  padding: 4px 7px;
  border-radius: 8px;
  color: #45666a;
  background: rgb(255 252 243 / 76%);
  font: 600 9px/1.25 system-ui, sans-serif;
  overflow-wrap: anywhere;
}

.voice-diagnostics--interactive {
  -webkit-app-region: no-drag;
}

.voice-diagnostics__error {
  color: #8b4d42;
}
</style>
