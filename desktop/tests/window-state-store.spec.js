import { mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs'
import os from 'node:os'
import path from 'node:path'
import { afterEach, describe, expect, it } from 'vitest'

import { createWindowStateStore } from '../electron/window_state_store.js'


const directories = []

const createStore = () => {
  const directory = mkdtempSync(path.join(os.tmpdir(), 'companion-window-'))
  directories.push(directory)
  const filePath = path.join(directory, 'window-state.json')
  return { filePath, store: createWindowStateStore({ filePath }) }
}

afterEach(() => {
  for (const directory of directories.splice(0)) {
    rmSync(directory, { recursive: true, force: true })
  }
})

describe('WindowStateStore', () => {
  it('saves and loads a window-only snapshot', () => {
    const { filePath, store } = createStore()
    const state = { x: 120, y: 80, mode: 'chat' }

    store.save(state)

    expect(store.load()).toEqual(state)
    expect(JSON.parse(readFileSync(filePath, 'utf8'))).toEqual(state)
  })

  it('returns null when no saved state exists', () => {
    const { store } = createStore()

    expect(store.load()).toBeNull()
  })

  it('ignores malformed or unsupported saved state', () => {
    const { filePath, store } = createStore()
    writeFileSync(filePath, JSON.stringify({ x: 'left', y: 1, mode: 'wide' }))

    expect(store.load()).toBeNull()
  })

  it('rejects invalid snapshots before writing', () => {
    const { store } = createStore()

    expect(() => store.save({ x: 1, y: 2, mode: 'wide' })).toThrow(
      'Invalid window state',
    )
  })
})
