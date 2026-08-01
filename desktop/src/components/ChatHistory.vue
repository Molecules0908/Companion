<script setup>
import { nextTick, onMounted, ref, watch } from 'vue'

import ChatMessage from './ChatMessage.vue'

const props = defineProps({
  messages: {
    type: Array,
    default: () => [],
  },
})

const historyElement = ref(null)

const scrollToLatest = async () => {
  await nextTick()

  if (historyElement.value !== null) {
    historyElement.value.scrollTop = historyElement.value.scrollHeight
  }
}

watch(
  () => props.messages.length,
  scrollToLatest,
)

onMounted(scrollToLatest)
</script>

<template>
  <section
    ref="historyElement"
    class="chat-history chat-history--interactive"
    data-testid="chat-history"
    aria-label="Conversation history"
  >
    <p
      v-if="messages.length === 0"
      class="chat-history__empty"
      data-testid="chat-history-empty"
    >
      Start a conversation
    </p>
    <ChatMessage
      v-for="message in messages"
      :key="message.id"
      :message="message"
    />
  </section>
</template>
