<script setup>
defineProps({
  session: {
    type: Object,
    required: true,
  },
  outputError: {
    type: String,
    default: '',
  },
})
</script>

<template>
  <section
    class="voice-session-status"
    :class="`voice-session-status--${session.status}`"
    :data-voice-session-status="session.status"
    aria-live="polite"
  >
    <span class="voice-session-status__state">{{ session.status }}</span>
    <p
      v-if="session.text"
      class="voice-session-status__text"
      data-testid="voice-transcription"
    >
      {{ session.text }}
    </p>
    <p
      v-if="session.error"
      class="voice-session-status__error"
      data-testid="voice-error"
    >
      {{ session.error }}
    </p>
    <p
      v-if="outputError"
      class="voice-session-status__error"
      data-testid="voice-output-error"
    >
      {{ outputError }}
    </p>
  </section>
</template>

<style scoped>
.voice-session-status {
  position: absolute;
  right: 8px;
  bottom: 42px;
  left: 8px;
  z-index: 5;
  max-height: 72px;
  padding: 5px 7px;
  overflow: auto;
  border-radius: 8px;
  background: rgb(20 24 32 / 72%);
  color: #fff;
  font-size: 10px;
  line-height: 1.35;
  overflow-wrap: anywhere;
  -webkit-app-region: no-drag;
}

.voice-session-status__state {
  opacity: 0.7;
  text-transform: uppercase;
}

.voice-session-status__text,
.voice-session-status__error {
  margin: 2px 0 0;
}

.voice-session-status__error {
  color: #ffd2d2;
}
</style>

