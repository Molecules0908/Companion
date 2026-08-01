const WINDOW_MODE_SIZES = Object.freeze({
  companion: Object.freeze([300, 300]),
  chat: Object.freeze([420, 600]),
})

const nullStateStore = Object.freeze({
  load: () => null,
  save: () => {},
})

const clamp = (value, minimum, maximum) => (
  Math.min(Math.max(value, minimum), maximum)
)

export function ensureVisible(bounds, workArea) {
  const maximumX = workArea.x + Math.max(0, workArea.width - bounds.width)
  const maximumY = workArea.y + Math.max(0, workArea.height - bounds.height)

  return {
    x: clamp(bounds.x, workArea.x, maximumX),
    y: clamp(bounds.y, workArea.y, maximumY),
  }
}

export function createWindowController({
  getWindow,
  stateStore = nullStateStore,
  getDisplayMatching = () => null,
  schedule = (callback, delay) => setTimeout(callback, delay),
  clearSchedule = (timer) => clearTimeout(timer),
  moveDebounceMs = 200,
}) {
  let currentMode = 'companion'
  let latestState = null
  let moveTimer = null

  const persistPosition = () => {
    const bounds = getWindow()?.getBounds?.()
    if (bounds === undefined) {
      return null
    }

    latestState = {
      x: bounds.x,
      y: bounds.y,
      mode: currentMode,
    }
    stateStore.save(latestState)
    return { ...latestState }
  }

  const correctPosition = (bounds) => {
    const display = getDisplayMatching(bounds)
    if (display?.workArea === undefined) {
      return { x: bounds.x, y: bounds.y }
    }
    return ensureVisible(bounds, display.workArea)
  }

  return Object.freeze({
    showWindow() {
      getWindow()?.show()
    },
    hideWindow() {
      getWindow()?.hide()
    },
    toggleWindow() {
      const window = getWindow()
      if (!window) {
        return
      }

      if (window.isVisible()) {
        window.hide()
      } else {
        window.show()
      }
    },
    setWindowMode(mode) {
      const size = WINDOW_MODE_SIZES[mode]
      if (size === undefined) {
        throw new Error(`Unsupported window mode: ${mode}`)
      }

      const window = getWindow()
      currentMode = mode
      window?.setSize(...size)

      const currentBounds = window?.getBounds?.()
      if (currentBounds !== undefined) {
        const bounds = {
          ...currentBounds,
          width: size[0],
          height: size[1],
        }
        const position = correctPosition(bounds)
        window.setPosition(position.x, position.y)
        latestState = { ...position, mode }
        stateStore.save(latestState)
      }
    },
    restoreState() {
      const state = stateStore.load()
      if (state === null) {
        return null
      }

      const window = getWindow()
      const size = WINDOW_MODE_SIZES[state.mode]
      currentMode = state.mode
      window?.setSize(...size)
      const position = correctPosition({
        x: state.x,
        y: state.y,
        width: size[0],
        height: size[1],
      })
      window?.setPosition(position.x, position.y)
      latestState = { ...position, mode: state.mode }
      try {
        stateStore.save(latestState)
      } catch {
        // Restored in-memory state remains usable when persistence is unavailable.
      }
      return { ...latestState }
    },
    savePosition: persistPosition,
    trackPosition() {
      const window = getWindow()
      window?.on('move', () => {
        if (moveTimer !== null) {
          clearSchedule(moveTimer)
        }
        moveTimer = schedule(() => {
          moveTimer = null
          try {
            persistPosition()
          } catch {
            // A background disk failure must not terminate the Electron main process.
          }
        }, moveDebounceMs)
      })
    },
    getWindowState() {
      if (latestState !== null) {
        return { ...latestState }
      }

      const savedState = stateStore.load()
      return savedState === null ? null : { ...savedState }
    },
  })
}
