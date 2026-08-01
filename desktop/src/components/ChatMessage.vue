<script setup>
defineProps({
  message: {
    type: Object,
    required: true,
  },
})
</script>

<template>
  <article
    class="chat-message"
    :class="`chat-message--${message.role}`"
    :data-message-role="message.role"
  >
    <p class="chat-message__content">{{ message.content }}</p>
  </article>
</template>
