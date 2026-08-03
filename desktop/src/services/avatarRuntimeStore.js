import { createAvatarRuntimeSnapshot } from '../types/avatarRuntime.js'


export function createAvatarRuntimeStore({
  initialSnapshot = createAvatarRuntimeSnapshot(),
  now = () => new Date().toISOString(),
  publishSnapshot = () => {},
} = {}) {
  let currentSnapshot = createAvatarRuntimeSnapshot(initialSnapshot)
  const listeners = new Set()

  return Object.freeze({
    getSnapshot() {
      return currentSnapshot
    },
    update(fields = {}) {
      currentSnapshot = createAvatarRuntimeSnapshot({
        status: fields.status ?? currentSnapshot.status,
        expression: fields.expression ?? currentSnapshot.expression,
        emotion: fields.emotion ?? currentSnapshot.emotion,
        action: fields.action ?? currentSnapshot.action,
        updatedAt: now(),
      })
      for (const listener of [...listeners]) {
        listener(currentSnapshot)
      }
      publishSnapshot(currentSnapshot)
      return currentSnapshot
    },
    subscribe(callback) {
      if (typeof callback !== 'function') {
        throw new Error('Avatar runtime subscriber must be a function')
      }
      listeners.add(callback)
      return () => listeners.delete(callback)
    },
    dispose() {
      listeners.clear()
    },
  })
}
