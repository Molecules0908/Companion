const SUPPORTED_ACTIONS = new Set(['wave', 'nod'])

export function createAvatarActionQueue({
  onActionChange = () => {},
  duration = 500,
  setTimer = (callback, delay) => globalThis.setTimeout(callback, delay),
  clearTimer = (timerId) => globalThis.clearTimeout(timerId),
} = {}) {
  const pendingActions = []
  let currentAction = 'none'
  let timerId = null

  const playNext = () => {
    if (pendingActions.length === 0) {
      currentAction = 'none'
      timerId = null
      onActionChange(currentAction)
      return
    }

    currentAction = pendingActions.shift()
    onActionChange(currentAction)
    timerId = setTimer(playNext, duration)
  }

  return Object.freeze({
    enqueue(action) {
      if (!SUPPORTED_ACTIONS.has(action)) {
        throw new Error(`Unsupported avatar action: ${action}`)
      }

      pendingActions.push(action)
      if (currentAction === 'none') {
        playNext()
      }
    },
    getAction() {
      return currentAction
    },
    dispose() {
      if (timerId !== null) {
        clearTimer(timerId)
        timerId = null
      }
      pendingActions.length = 0
      currentAction = 'none'
    },
  })
}
