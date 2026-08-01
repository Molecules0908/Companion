import {
  existsSync,
  mkdirSync,
  readFileSync,
  renameSync,
  writeFileSync,
} from 'node:fs'
import path from 'node:path'


const WINDOW_MODES = new Set(['companion', 'chat'])

const isValidState = (state) => (
  state !== null
  && typeof state === 'object'
  && Number.isFinite(state.x)
  && Number.isFinite(state.y)
  && WINDOW_MODES.has(state.mode)
)

export function createWindowStateStore({ filePath }) {
  return Object.freeze({
    load() {
      if (!existsSync(filePath)) {
        return null
      }

      try {
        const state = JSON.parse(readFileSync(filePath, 'utf8'))
        return isValidState(state)
          ? { x: state.x, y: state.y, mode: state.mode }
          : null
      } catch {
        return null
      }
    },
    save(state) {
      if (!isValidState(state)) {
        throw new Error('Invalid window state')
      }

      mkdirSync(path.dirname(filePath), { recursive: true })
      const temporaryPath = `${filePath}.tmp`
      writeFileSync(temporaryPath, JSON.stringify({
        x: state.x,
        y: state.y,
        mode: state.mode,
      }))
      renameSync(temporaryPath, filePath)
    },
  })
}
