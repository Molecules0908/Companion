import {
  createAvatarRuntimeSnapshot,
  isAvatarRuntimeSnapshot,
} from '../src/types/avatarRuntime.js'


export function createAvatarRuntimeBridge({
  initialSnapshot = createAvatarRuntimeSnapshot(),
} = {}) {
  if (!isAvatarRuntimeSnapshot(initialSnapshot)) {
    throw new Error('Invalid AvatarRuntimeSnapshot')
  }
  let currentSnapshot = createAvatarRuntimeSnapshot(initialSnapshot)
  const listeners = new Set()

  return Object.freeze({
    getSnapshot() {
      return currentSnapshot
    },
    updateSnapshot(snapshot) {
      if (!isAvatarRuntimeSnapshot(snapshot)) {
        throw new Error('Invalid AvatarRuntimeSnapshot')
      }
      currentSnapshot = createAvatarRuntimeSnapshot(snapshot)
      for (const listener of [...listeners]) {
        listener(currentSnapshot)
      }
      return currentSnapshot
    },
    subscribe(callback) {
      if (typeof callback !== 'function') {
        throw new Error('Avatar runtime bridge subscriber must be a function')
      }
      listeners.add(callback)
      return () => listeners.delete(callback)
    },
    dispose() {
      listeners.clear()
    },
  })
}
