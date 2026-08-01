export const AvatarEffectEventType = Object.freeze({
  MESSAGE_SENT: 'message_sent',
  ASSISTANT_REPLY: 'assistant_reply',
  CHAT_FINISHED: 'chat_finished',
  REQUEST_FAILED: 'request_failed',
  IDLE_ENTER: 'idle_enter',
  IDLE_EXIT: 'idle_exit',
  ACTION_TRIGGER: 'action_trigger',
  BACKEND_STATE_UPDATED: 'backend_state_updated',
  VOICE_INPUT_STARTED: 'voice_input_started',
  VOICE_INPUT_FINISHED: 'voice_input_finished',
  SPEECH_STARTED: 'speech_started',
  SPEECH_FINISHED: 'speech_finished',
})

const SUPPORTED_TYPES = new Set(Object.values(AvatarEffectEventType))

const isCanonicalUtcTimestamp = (timestamp) => {
  try {
    return new Date(timestamp).toISOString() === timestamp
  } catch {
    return false
  }
}

const immutableCopy = (value) => {
  if (Array.isArray(value)) {
    return Object.freeze(value.map(immutableCopy))
  }
  if (value !== null && typeof value === 'object') {
    return Object.freeze(Object.fromEntries(
      Object.entries(value).map(([key, nestedValue]) => [
        key,
        immutableCopy(nestedValue),
      ]),
    ))
  }
  return value
}

export function createAvatarEffectEvent({
  type,
  payload = {},
  timestamp = new Date().toISOString(),
}) {
  if (!SUPPORTED_TYPES.has(type)) {
    throw new Error(`Unsupported avatar effect event: ${type}`)
  }
  let normalizedTimestamp
  try {
    normalizedTimestamp = new Date(timestamp).toISOString()
  } catch {
    throw new Error('Avatar effect event timestamp must be a UTC ISO string')
  }
  if (normalizedTimestamp !== timestamp) {
    throw new Error('Avatar effect event timestamp must be a UTC ISO string')
  }

  return Object.freeze({
    type,
    payload: immutableCopy(payload),
    timestamp: normalizedTimestamp,
  })
}

export function isAvatarEffectEvent(event) {
  return (
    event !== null
    && typeof event === 'object'
    && SUPPORTED_TYPES.has(event.type)
    && event.payload !== null
    && typeof event.payload === 'object'
    && Object.isFrozen(event.payload)
    && isCanonicalUtcTimestamp(event.timestamp)
    && Object.isFrozen(event)
  )
}
