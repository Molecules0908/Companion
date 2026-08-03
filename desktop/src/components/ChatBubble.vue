<script setup>
defineProps({
  message: {
    type: String,
    default: '',
  },
  messageSource: {
    type: String,
    default: 'instant',
    validator: (value) => ['instant', 'typing'].includes(value),
  },
})

defineEmits(['close'])
</script>

<template>
  <aside
    v-show="message !== ''"
    class="chat-bubble"
    data-testid="chat-bubble"
    :data-message-source="messageSource"
    aria-live="polite"
  >
    {{ message }}
    <button
      type="button"
      class="chat-bubble__close chat-bubble__close--interactive"
      data-testid="close-chat-bubble"
      aria-label="Close message"
      @click="$emit('close')"
    />
  </aside>
</template>
