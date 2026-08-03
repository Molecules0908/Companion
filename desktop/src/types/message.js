export const MessageRole = Object.freeze({
  USER: 'user',
  ASSISTANT: 'assistant',
})

const supportedRoles = new Set(Object.values(MessageRole))

const createMessageId = () => {
  if (typeof globalThis.crypto?.randomUUID === 'function') {
    return globalThis.crypto.randomUUID()
  }

  return `message-${Date.now()}-${Math.random().toString(16).slice(2)}`
}

export const createMessage = ({
  role,
  content,
  id = createMessageId(),
  timestamp = new Date(),
}) => {
  if (!supportedRoles.has(role)) {
    throw new Error(`Unsupported message role: ${role}`)
  }

  return {
    id,
    role,
    content,
    timestamp,
  }
}
