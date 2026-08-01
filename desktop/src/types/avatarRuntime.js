const DEFAULT_RUNTIME_STATE = Object.freeze({
  status: 'idle',
  expression: 'neutral',
  emotion: 'neutral',
  action: 'none',
})

const SUPPORTED_VALUES = Object.freeze({
  status: new Set(['idle', 'listening', 'thinking', 'speaking']),
  expression: new Set(['neutral', 'happy', 'thinking', 'concerned']),
  emotion: new Set(['neutral', 'happy', 'comfort', 'concerned', 'excited']),
  action: new Set(['none', 'wave', 'nod']),
})

const isCanonicalUtcTimestamp = (timestamp) => {
  try {
    return new Date(timestamp).toISOString() === timestamp
  } catch {
    return false
  }
}

export function createAvatarRuntimeSnapshot({
  status = DEFAULT_RUNTIME_STATE.status,
  expression = DEFAULT_RUNTIME_STATE.expression,
  emotion = DEFAULT_RUNTIME_STATE.emotion,
  action = DEFAULT_RUNTIME_STATE.action,
  updatedAt = new Date().toISOString(),
} = {}) {
  if (!isCanonicalUtcTimestamp(updatedAt)) {
    throw new Error('Avatar runtime updatedAt must be a UTC ISO string')
  }

  return Object.freeze({ status, expression, emotion, action, updatedAt })
}

export function isAvatarRuntimeSnapshot(snapshot) {
  return (
    snapshot !== null
    && typeof snapshot === 'object'
    && SUPPORTED_VALUES.status.has(snapshot.status)
    && SUPPORTED_VALUES.expression.has(snapshot.expression)
    && SUPPORTED_VALUES.emotion.has(snapshot.emotion)
    && SUPPORTED_VALUES.action.has(snapshot.action)
    && isCanonicalUtcTimestamp(snapshot.updatedAt)
  )
}
