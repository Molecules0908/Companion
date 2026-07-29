<script setup>
import { computed, nextTick, ref } from "vue"

import { sendChatMessage } from "../api/chat.js"

const emit = defineEmits(["avatar-state-change"])

const messages = ref([])
const composer = ref("")
const isPending = ref(false)
const errorMessage = ref("")
const conversationId = ref(null)
const messageContainer = ref(null)
let nextMessageId = 1

const defaultAvatarState = {
  status: "idle",
  expression: "neutral",
  action: "none",
}

const isSendDisabled = computed(
  () => isPending.value || composer.value.trim() === "",
)

async function scrollToLatestMessage() {
  await nextTick()
  const container = messageContainer.value
  if (container !== null) {
    container.scrollTop = container.scrollHeight
  }
}

async function submitMessage() {
  const message = composer.value.trim()
  if (message === "" || isPending.value) {
    return
  }

  messages.value.push({
    id: nextMessageId++,
    role: "user",
    content: message,
  })
  composer.value = ""
  errorMessage.value = ""
  isPending.value = true
  emit("avatar-state-change", "thinking")
  await scrollToLatestMessage()

  try {
    const result = await sendChatMessage({
      userId: "demo-user",
      message,
      conversationId: conversationId.value,
    })
    conversationId.value = result.conversationId
    messages.value.push({
      id: nextMessageId++,
      role: "assistant",
      content: result.reply,
    })
    emit(
      "avatar-state-change",
      result.avatarState ?? { ...defaultAvatarState },
    )
    await scrollToLatestMessage()
  } catch {
    errorMessage.value = (
      "I couldn't reach your companion. Please try again."
    )
    emit("avatar-state-change", { ...defaultAvatarState })
    await scrollToLatestMessage()
  } finally {
    isPending.value = false
  }
}
</script>

<template>
  <section class="chat-panel" aria-labelledby="conversation-title">
    <header class="chat-panel__header">
      <div>
        <p class="section-kicker">Your shared space</p>
        <h2 id="conversation-title">Conversation</h2>
      </div>
      <span v-if="isPending" class="chat-panel__thinking">
        Thinking
        <span aria-hidden="true">···</span>
      </span>
    </header>

    <div
      ref="messageContainer"
      class="chat-panel__messages"
      data-testid="messages-container"
      aria-live="polite"
      aria-relevant="additions"
    >
      <div
        v-if="messages.length === 0"
        class="chat-panel__welcome"
        data-testid="welcome"
      >
        <span aria-hidden="true">✦</span>
        <p>This is your quiet corner. Share anything that's on your mind.</p>
      </div>

      <article
        v-for="message in messages"
        :key="message.id"
        class="message"
        :class="`message--${message.role}`"
        :data-role="message.role"
        data-testid="message"
      >
        <span class="message__role">
          {{ message.role === "user" ? "You" : "Reply" }}
        </span>
        <p>{{ message.content }}</p>
      </article>

      <p
        v-if="errorMessage"
        class="chat-panel__error"
        role="alert"
      >
        {{ errorMessage }}
      </p>
    </div>

    <div class="chat-panel__input-area" data-testid="input-area">
      <form class="composer" @submit.prevent="submitMessage">
        <label class="sr-only" for="companion-message">
          Message your companion
        </label>
        <textarea
          id="companion-message"
          v-model="composer"
          :disabled="isPending"
          rows="2"
          placeholder="Share what is on your mind..."
          @keydown.enter.exact.prevent="submitMessage"
        ></textarea>
        <button type="submit" :disabled="isSendDisabled">
          <span>{{ isPending ? "Sending" : "Send" }}</span>
          <span aria-hidden="true">↗</span>
        </button>
      </form>
      <p class="chat-panel__hint">
        Enter to send · Shift + Enter for a new line
      </p>
    </div>
  </section>
</template>
