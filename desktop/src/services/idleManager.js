export const PresenceState = Object.freeze({
  ACTIVE: 'ACTIVE',
  IDLE: 'IDLE',
})

const DEFAULT_IDLE_TIMEOUT = 5 * 60 * 1000


export function createIdleManager({
  timeoutMs = DEFAULT_IDLE_TIMEOUT,
  onStateChange = () => {},
  setTimer = (callback, delay) => globalThis.setTimeout(callback, delay),
  clearTimer = (timerId) => globalThis.clearTimeout(timerId),
} = {}) {
  let state = PresenceState.ACTIVE
  let timerId = null

  const scheduleIdle = () => {
    if (timerId !== null) {
      clearTimer(timerId)
    }
    timerId = setTimer(() => {
      timerId = null
      state = PresenceState.IDLE
      onStateChange(state)
    }, timeoutMs)
  }

  return Object.freeze({
    start() {
      scheduleIdle()
    },
    recordActivity() {
      if (state !== PresenceState.ACTIVE) {
        state = PresenceState.ACTIVE
        onStateChange(state)
      }
      scheduleIdle()
    },
    getState() {
      return state
    },
    dispose() {
      if (timerId !== null) {
        clearTimer(timerId)
        timerId = null
      }
    },
  })
}
