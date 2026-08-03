<script setup>
const props = defineProps({
  modelValue: {
    type: String,
    default: '',
  },
  disabled: {
    type: Boolean,
    default: false,
  },
})

const emit = defineEmits(['update:modelValue', 'send'])

const updateMessage = (event) => {
  emit('update:modelValue', event.target.value)
}

const submit = () => {
  const message = props.modelValue.trim()
  if (props.disabled || message === '') {
    return
  }

  emit('send', message)
}

const handleKeydown = (event) => {
  if (event.key === 'Enter' && !event.shiftKey) {
    event.preventDefault()
    submit()
  }
}
</script>

<template>
  <form
    class="chat-input chat-input--interactive"
    data-testid="chat-input"
    @submit.prevent="submit"
  >
    <textarea
      :value="modelValue"
      :disabled="disabled"
      rows="1"
      aria-label="Message Companion"
      placeholder="和 Companion 说点什么"
      @input="updateMessage"
      @keydown="handleKeydown"
    />
    <button
      type="submit"
      :disabled="disabled"
      aria-label="Send message"
    >
      发送
    </button>
  </form>
</template>
