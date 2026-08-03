import { readFileSync } from 'node:fs'
import path from 'node:path'
import vm from 'node:vm'
import { describe, expect, it, vi } from 'vitest'


function executePreload() {
  const listeners = new Map()
  const domListeners = new Map()
  const ipcRenderer = {
    invoke: vi.fn(),
    send: vi.fn(),
    on: vi.fn((channel, listener) => listeners.set(channel, listener)),
    removeListener: vi.fn((channel, listener) => {
      if (listeners.get(channel) === listener) {
        listeners.delete(channel)
      }
    }),
  }
  const exposed = {}
  const contextBridge = {
    exposeInMainWorld: vi.fn((name, api) => {
      exposed[name] = api
    }),
  }
  const source = readFileSync(
    path.join(process.cwd(), 'electron', 'preload.js'),
    'utf8',
  )
  const window = {
    addEventListener: vi.fn((event, listener) => {
      domListeners.set(event, listener)
    }),
  }

  vm.runInNewContext(source, {
    require: () => ({ contextBridge, ipcRenderer }),
    window,
  })

  return {
    contextBridge, domListeners, exposed, ipcRenderer, listeners,
  }
}

describe('Electron preload bridge', () => {
  it('exposes a minimal standalone Voice transcription API', () => {
    const { exposed } = executePreload()

    expect(Object.keys(exposed.voice)).toEqual(['transcribe'])
    expect(exposed.voice.transcribe).toBeTypeOf('function')
    expect(exposed.voice.ipcRenderer).toBeUndefined()
    expect(exposed.voice.require).toBeUndefined()
    expect(exposed.voice.fetch).toBeUndefined()
    expect(Object.isFrozen(exposed.voice)).toBe(true)
  })

  it('exposes only the approved Companion APIs', () => {
    const { exposed } = executePreload()

    expect(Object.keys(exposed.companion)).toEqual([
      'showMessage',
      'sendChat',
      'onAvatarUpdate',
      'resetSession',
      'hideWindow',
      'showWindow',
      'quitApp',
      'setWindowMode',
      'getWindowState',
      'getAvatarRuntime',
      'onAvatarRuntimeUpdate',
      'voice',
    ])
    expect(exposed.companion.showMessage).toBeTypeOf('function')
    expect(exposed.companion.sendChat).toBeTypeOf('function')
    expect(exposed.companion.onAvatarUpdate).toBeTypeOf('function')
    expect(exposed.companion.ipcRenderer).toBeUndefined()
    expect(exposed.companion.require).toBeUndefined()
    expect(exposed.companion.setAvatarRuntime).toBeUndefined()
    expect(exposed.companion.updateAvatarRuntime).toBeUndefined()
    expect(Object.keys(exposed.companion.voice)).toEqual([
      'transcribe',
      'synthesize',
      'getStatus',
      'onStatusUpdate',
      'getDiagnostics',
      'onDiagnosticsUpdate',
    ])
    expect(Object.isFrozen(exposed.companion.voice)).toBe(true)
  })

  it('exposes read-only Voice Server status query and subscription', () => {
    const { exposed, ipcRenderer, listeners } = executePreload()
    const callback = vi.fn()

    exposed.companion.voice.getStatus()
    const unsubscribe = exposed.companion.voice.onStatusUpdate(callback)
    listeners.get('voice-status-updated')({}, 'offline')

    expect(ipcRenderer.invoke).toHaveBeenCalledWith('get-voice-status')
    expect(callback).toHaveBeenCalledWith('offline')
    unsubscribe()
    expect(exposed.companion.voice.start).toBeUndefined()
    expect(exposed.companion.voice.stop).toBeUndefined()
    expect(exposed.companion.voice.restart).toBeUndefined()
  })

  it('exposes read-only Voice diagnostics query and subscription', () => {
    const { exposed, ipcRenderer, listeners } = executePreload()
    const callback = vi.fn()

    exposed.companion.voice.getDiagnostics()
    const unsubscribe = exposed.companion.voice.onDiagnosticsUpdate(callback)
    const snapshot = { status: 'offline', restartCount: 2, lastError: 'failed' }
    listeners.get('voice-diagnostics-updated')({}, snapshot)

    expect(ipcRenderer.invoke).toHaveBeenCalledWith('get-voice-diagnostics')
    expect(callback).toHaveBeenCalledWith(snapshot)
    unsubscribe()
    expect(exposed.companion.voice.setDiagnostics).toBeUndefined()
    expect(exposed.companion.voice.manager).toBeUndefined()
    expect(exposed.companion.voice.process).toBeUndefined()
  })

  it('re-freezes Voice diagnostics after IPC cloning', async () => {
    const { exposed, ipcRenderer, listeners } = executePreload()
    const snapshot = {
      status: 'ready', pid: 4321, uptime: 10, version: '0.64',
      lastHealthCheck: null, restartCount: 0, lastError: null,
    }
    ipcRenderer.invoke.mockResolvedValue(snapshot)
    const callback = vi.fn()
    exposed.companion.voice.onDiagnosticsUpdate(callback)

    const queried = await exposed.companion.voice.getDiagnostics()
    listeners.get('voice-diagnostics-updated')({}, snapshot)

    expect(Object.isFrozen(queried)).toBe(true)
    expect(Object.isFrozen(callback.mock.calls[0][0])).toBe(true)
  })

  it('converts audio to bytes before invoking Main voice IPC', async () => {
    const { exposed, ipcRenderer } = executePreload()
    const audio = new Blob(['voice'], { type: 'audio/webm' })

    await exposed.voice.transcribe(audio)

    const [channel, payload] = ipcRenderer.invoke.mock.calls[0]
    expect(channel).toBe('voice:transcribe')
    expect(Array.from(payload.bytes)).toEqual([118, 111, 105, 99, 101])
    expect(payload).toMatchObject({
      contentType: 'audio/webm',
      filename: 'recording.webm',
    })
  })

  it('rejects Blob input without an audio content type before IPC', async () => {
    const { exposed, ipcRenderer } = executePreload()

    await expect(exposed.voice.transcribe(new Blob(['voice'])))
      .rejects.toThrow('audio content type')
    expect(ipcRenderer.invoke).not.toHaveBeenCalled()
  })

  it('invokes Main TTS without exposing the server URL or HTTP client', () => {
    const { exposed, ipcRenderer } = executePreload()

    exposed.companion.voice.synthesize('hello')

    expect(ipcRenderer.invoke).toHaveBeenCalledWith('voice:synthesize', 'hello')
    expect(exposed.companion.voice.serverUrl).toBeUndefined()
    expect(exposed.companion.voice.fetch).toBeUndefined()
  })

  it('passes optional voice context without breaking the legacy TTS call', () => {
    const { exposed, ipcRenderer } = executePreload()
    const voiceContext = { style: { tone: 'warm' } }

    exposed.companion.voice.synthesize('hello', voiceContext)

    expect(ipcRenderer.invoke).toHaveBeenCalledWith(
      'voice:synthesize', { text: 'hello', voiceContext },
    )
  })

  it.each([
    ['hideWindow', 'hide-window'],
    ['showWindow', 'show-window'],
    ['quitApp', 'quit-app'],
  ])('exposes %s as a narrow IPC invocation', (method, channel) => {
    const { exposed, ipcRenderer } = executePreload()

    exposed.companion[method]()

    expect(ipcRenderer.invoke).toHaveBeenCalledWith(channel)
  })

  it('invokes reset-session without exposing session state', () => {
    const { exposed, ipcRenderer } = executePreload()

    exposed.companion.resetSession()

    expect(ipcRenderer.invoke).toHaveBeenCalledWith('reset-session')
    expect(exposed.companion.conversationId).toBeUndefined()
  })

  it('invokes set-window-mode with only the approved mode value', () => {
    const { exposed, ipcRenderer } = executePreload()

    exposed.companion.setWindowMode('chat')

    expect(ipcRenderer.invoke).toHaveBeenCalledWith('set-window-mode', 'chat')
  })

  it('reads window state without exposing storage or Electron objects', () => {
    const { exposed, ipcRenderer } = executePreload()

    exposed.companion.getWindowState()

    expect(ipcRenderer.invoke).toHaveBeenCalledWith('get-window-state')
    expect(exposed.companion.windowStateStore).toBeUndefined()
  })

  it('forwards show-message payloads without exposing the Electron event', () => {
    const { exposed, listeners } = executePreload()
    const callback = vi.fn()

    exposed.companion.showMessage(callback)
    listeners.get('show-message')({ sender: 'private' }, '你好')

    expect(callback).toHaveBeenCalledWith('你好')
  })

  it('returns an unsubscribe function that removes the exact listener', () => {
    const { exposed, ipcRenderer, listeners } = executePreload()
    const callback = vi.fn()
    const unsubscribe = exposed.companion.showMessage(callback)
    const listener = listeners.get('show-message')

    unsubscribe()

    expect(ipcRenderer.removeListener).toHaveBeenCalledWith(
      'show-message',
      listener,
    )
    expect(listeners.has('show-message')).toBe(false)
  })

  it('invokes send-chat with only the message', () => {
    const { exposed, ipcRenderer } = executePreload()

    exposed.companion.sendChat('你好')

    expect(ipcRenderer.invoke).toHaveBeenCalledWith('send-chat', '你好')
  })

  it('subscribes to avatar updates and supports unsubscribe', () => {
    const { exposed, ipcRenderer, listeners } = executePreload()
    const callback = vi.fn()
    const unsubscribe = exposed.companion.onAvatarUpdate(callback)
    const listener = listeners.get('update-avatar')

    listener({ sender: 'private' }, {
      status: 'idle',
      expression: 'happy',
      action: 'wave',
    })
    expect(callback).toHaveBeenCalledWith({
      status: 'idle',
      expression: 'happy',
      action: 'wave',
    })

    unsubscribe()
    expect(ipcRenderer.removeListener).toHaveBeenCalledWith(
      'update-avatar',
      listener,
    )
  })

  it('reads the Main Avatar runtime mirror', () => {
    const { exposed, ipcRenderer } = executePreload()

    exposed.companion.getAvatarRuntime()

    expect(ipcRenderer.invoke).toHaveBeenCalledWith('get-avatar-runtime')
  })

  it('subscribes to runtime mirror updates and supports unsubscribe', () => {
    const { exposed, ipcRenderer, listeners } = executePreload()
    const callback = vi.fn()
    const unsubscribe = exposed.companion.onAvatarRuntimeUpdate(callback)
    const listener = listeners.get('avatar-runtime-updated')
    const snapshot = {
      status: 'idle', expression: 'neutral', emotion: 'neutral', action: 'none',
      updatedAt: '2026-07-31T12:00:00.000Z',
    }

    listener({ sender: 'private' }, snapshot)
    expect(callback).toHaveBeenCalledWith(snapshot)

    unsubscribe()
    expect(ipcRenderer.removeListener).toHaveBeenCalledWith(
      'avatar-runtime-updated',
      listener,
    )
  })

  it('forwards the private Renderer runtime signal without exposing a writer', () => {
    const { domListeners, exposed, ipcRenderer } = executePreload()
    const snapshot = {
      status: 'thinking', expression: 'thinking', emotion: 'neutral', action: 'none',
      updatedAt: '2026-07-31T12:00:00.000Z',
    }

    domListeners.get('companion:publish-avatar-runtime')({ detail: snapshot })

    expect(ipcRenderer.send).toHaveBeenCalledWith(
      'publish-avatar-runtime',
      snapshot,
    )
    expect(exposed.companion.publishAvatarRuntime).toBeUndefined()
  })

  it('ignores malformed private Runtime signals', () => {
    const { domListeners, ipcRenderer } = executePreload()

    expect(() => domListeners.get('companion:publish-avatar-runtime')({
      detail: '{invalid',
    })).not.toThrow()
    expect(ipcRenderer.send).not.toHaveBeenCalled()
  })
})
