import path from 'node:path'
import { describe, expect, it, vi } from 'vitest'

vi.mock('electron', () => ({
  app: {
    isPackaged: false,
    on: vi.fn(),
    quit: vi.fn(),
    whenReady: vi.fn(),
  },
  BrowserWindow: vi.fn(),
}))

import {
  createConversationSession,
  createWindowOptions,
  registerChatHandler,
  registerSessionResetHandler,
  registerWindowModeHandler,
  registerWindowStateHandler,
  registerWindowHandlers,
  registerAvatarRuntimeHandlers,
  registerVoiceHandlers,
  registerVoiceStatusHandlers,
  startVoiceServerBeforeWindow,
  createVoiceShutdownHandler,
  registerVoiceDiagnosticsHandlers,
  resolveRendererTarget,
  sendMessage,
  spawnVoiceServerProcess,
} from '../electron/main.js'
import { createAvatarRuntimeBridge } from '../electron/avatar_runtime_bridge.js'


function createPcmWavDataUrl() {
  const bytes = Buffer.alloc(46)
  bytes.write('RIFF', 0)
  bytes.writeUInt32LE(38, 4)
  bytes.write('WAVE', 8)
  bytes.write('fmt ', 12)
  bytes.writeUInt32LE(16, 16)
  bytes.writeUInt16LE(1, 20)
  bytes.writeUInt16LE(1, 22)
  bytes.writeUInt32LE(16_000, 24)
  bytes.writeUInt32LE(32_000, 28)
  bytes.writeUInt16LE(2, 32)
  bytes.writeUInt16LE(16, 34)
  bytes.write('data', 36)
  bytes.writeUInt32LE(2, 40)
  return `data:audio/wav;base64,${bytes.toString('base64')}`
}


describe('Electron main process', () => {
  it('starts the managed Voice Server with production FunASR defaults', () => {
    const spawnProcess = vi.fn(() => ({ pid: 1234 }))

    spawnVoiceServerProcess(spawnProcess)

    expect(spawnProcess).toHaveBeenCalledWith(
      'uv',
      expect.any(Array),
      expect.objectContaining({
        env: expect.objectContaining({
          ...process.env,
          COMPANION_ASR_PROVIDER: 'funasr',
          COMPANION_ASR_DEVICE: 'auto',
          COMPANION_ASR_ALLOW_DOWNLOAD: 'true',
        }),
      }),
    )
  })

  it('uses the approved fixed transparent window options', () => {
    const options = createWindowOptions()

    expect(options).toEqual({
      width: 300,
      height: 300,
      frame: false,
      transparent: true,
      backgroundColor: '#00000000',
      alwaysOnTop: true,
      resizable: false,
      webPreferences: {
        nodeIntegration: false,
        contextIsolation: true,
        preload: expect.stringMatching(/electron[\\/]preload\.js$/),
      },
    })
  })

  it('sends a show-message event to the renderer', () => {
    const browserWindow = {
      webContents: {
        send: vi.fn(),
      },
    }

    sendMessage(browserWindow, '你好')

    expect(browserWindow.webContents.send).toHaveBeenCalledWith(
      'show-message',
      '你好',
    )
  })

  it('handles send-chat and forwards reply and avatar events', async () => {
    let handler
    const ipc = {
      handle: vi.fn((channel, callback) => {
        expect(channel).toBe('send-chat')
        handler = callback
      }),
    }
    const response = {
      reply: '后端回复',
      avatar_state: {
        status: 'idle',
        expression: 'happy',
        action: 'wave',
      },
    }
    const backendClient = {
      sendMessage: vi.fn().mockResolvedValue(response),
    }
    const event = {
      sender: {
        send: vi.fn(),
      },
    }

    const session = createConversationSession()
    registerChatHandler({ ipc, backendClient, session })
    await handler(event, '你好')

    expect(backendClient.sendMessage).toHaveBeenCalledWith({
      message: '你好',
      conversationId: null,
    })
    expect(event.sender.send).toHaveBeenNthCalledWith(
      1,
      'show-message',
      '后端回复',
    )
    expect(event.sender.send).toHaveBeenNthCalledWith(
      2,
      'update-avatar',
      response.avatar_state,
    )
    expect(session.conversationId).toBeNull()
  })

  it('stores the returned conversation id for the next request', async () => {
    let handler
    const ipc = {
      handle: (_channel, callback) => {
        handler = callback
      },
    }
    const backendClient = {
      sendMessage: vi.fn()
        .mockResolvedValueOnce({
          reply: '第一轮',
          conversation_id: 'conversation-42',
        })
        .mockResolvedValueOnce({
          reply: '第二轮',
          conversation_id: 'conversation-42',
        }),
    }
    const event = {
      sender: {
        send: vi.fn(),
      },
    }
    const session = createConversationSession()

    registerChatHandler({ ipc, backendClient, session })
    await handler(event, '第一条')
    await handler(event, '第二条')

    expect(backendClient.sendMessage).toHaveBeenNthCalledWith(1, {
      message: '第一条',
      conversationId: null,
    })
    expect(backendClient.sendMessage).toHaveBeenNthCalledWith(2, {
      message: '第二条',
      conversationId: 'conversation-42',
    })
    expect(session.conversationId).toBe('conversation-42')
  })

  it('resets only the current conversation id', async () => {
    let resetHandler
    const ipc = {
      handle: vi.fn((channel, callback) => {
        expect(channel).toBe('reset-session')
        resetHandler = callback
      }),
    }
    const session = createConversationSession({
      conversationId: 'conversation-42',
    })

    registerSessionResetHandler({ ipc, session })
    await resetHandler()

    expect(session).toEqual({
      conversationId: null,
    })
  })

  it('routes window IPC through the window controller', async () => {
    const handlers = new Map()
    const ipc = {
      handle: vi.fn((channel, callback) => handlers.set(channel, callback)),
    }
    const windowController = {
      hideWindow: vi.fn(),
      showWindow: vi.fn(),
      toggleWindow: vi.fn(),
    }
    const quit = vi.fn()

    registerWindowHandlers({ ipc, windowController, quit })
    await handlers.get('hide-window')()
    await handlers.get('show-window')()
    await handlers.get('toggle-window')()
    await handlers.get('quit-app')()

    expect(windowController.hideWindow).toHaveBeenCalledOnce()
    expect(windowController.showWindow).toHaveBeenCalledOnce()
    expect(windowController.toggleWindow).toHaveBeenCalledOnce()
    expect(quit).toHaveBeenCalledOnce()
  })

  it('routes voice IPC through the Main voice client', async () => {
    const handlers = new Map()
    const ipc = {
      handle: vi.fn((channel, callback) => handlers.set(channel, callback)),
    }
    const voiceClient = {
      transcribe: vi.fn().mockResolvedValue('hello'),
      synthesize: vi.fn().mockResolvedValue(createPcmWavDataUrl()),
    }
    const authorizedSender = { id: 1 }
    registerVoiceHandlers({
      ipc,
      voiceClient,
      getAuthorizedSender: () => authorizedSender,
    })
    const audio = {
      bytes: new Uint8Array([1]),
      contentType: 'audio/webm',
      filename: 'recording.webm',
    }

    await expect(handlers.get('voice:transcribe')(
      { sender: authorizedSender },
      audio,
    )).resolves.toBe('hello')
    await expect(handlers.get('voice:synthesize')(
      { sender: authorizedSender },
      'reply',
    )).resolves.toContain(
      'data:audio/wav',
    )
    expect(voiceClient.transcribe).toHaveBeenCalledWith(audio)
    expect(voiceClient.synthesize).toHaveBeenCalledWith('reply')
  })

  it('passes optional voice context from IPC to the Voice client', async () => {
    const handlers = new Map()
    const ipc = { handle: vi.fn((channel, callback) => handlers.set(channel, callback)) }
    const authorizedSender = { id: 1 }
    const voiceClient = {
      transcribe: vi.fn(),
      synthesize: vi.fn().mockResolvedValue(createPcmWavDataUrl()),
    }
    registerVoiceHandlers({
      ipc, voiceClient, getAuthorizedSender: () => authorizedSender,
    })
    const voiceContext = { style: { tone: 'warm' } }

    await handlers.get('voice:synthesize')(
      { sender: authorizedSender }, { text: 'reply', voiceContext },
    )

    expect(voiceClient.synthesize).toHaveBeenCalledWith('reply', voiceContext)
  })

  it('rejects unauthorized, blank, oversized, and malformed TTS IPC', async () => {
    const handlers = new Map()
    const ipc = {
      handle: vi.fn((channel, callback) => handlers.set(channel, callback)),
    }
    const authorizedSender = { id: 1 }
    const voiceClient = {
      transcribe: vi.fn(),
      synthesize: vi.fn().mockResolvedValue('not-audio'),
    }
    registerVoiceHandlers({
      ipc,
      voiceClient,
      getAuthorizedSender: () => authorizedSender,
      maxTtsTextLength: 5,
    })
    const synthesize = handlers.get('voice:synthesize')

    await expect(synthesize({ sender: { id: 2 } }, 'hello'))
      .rejects.toThrow('Unauthorized Voice synthesis request')
    await expect(synthesize({ sender: authorizedSender }, '   '))
      .rejects.toThrow('non-empty text')
    await expect(synthesize({ sender: authorizedSender }, '123456'))
      .rejects.toThrow('exceeds 5 characters')
    await expect(synthesize({ sender: authorizedSender }, 'hello'))
      .rejects.toThrow('invalid TTS audio')
  })

  it('rejects unauthorized and invalid voice transcription payloads', async () => {
    const handlers = new Map()
    const ipc = {
      handle: vi.fn((channel, callback) => handlers.set(channel, callback)),
    }
    const voiceClient = { transcribe: vi.fn(), synthesize: vi.fn() }
    const authorizedSender = { id: 1 }
    registerVoiceHandlers({
      ipc,
      voiceClient,
      getAuthorizedSender: () => authorizedSender,
      maxAudioBytes: 4,
    })
    const transcribe = handlers.get('voice:transcribe')

    await expect(transcribe({ sender: { id: 2 } }, {
      bytes: new Uint8Array([1]),
      contentType: 'audio/webm',
      filename: 'recording.webm',
    })).rejects.toThrow('Unauthorized Voice transcription request')
    await expect(transcribe({ sender: authorizedSender }, {
      bytes: new Uint8Array([1, 2, 3, 4, 5]),
      contentType: 'audio/webm',
      filename: 'recording.webm',
    })).rejects.toThrow('exceeds 4 bytes')
    await expect(transcribe({ sender: authorizedSender }, {
      bytes: new Uint8Array([1]),
      contentType: 'text/plain',
      filename: 'recording.webm',
    })).rejects.toThrow('audio content type')

    expect(voiceClient.transcribe).not.toHaveBeenCalled()
  })

  it('serves and broadcasts read-only Voice Server status', async () => {
    const handlers = new Map()
    const ipc = { handle: vi.fn((channel, callback) => handlers.set(channel, callback)) }
    let statusListener
    const manager = {
      getStatus: vi.fn().mockReturnValue('ready'),
      subscribe: vi.fn((callback) => {
        statusListener = callback
        return vi.fn()
      }),
    }
    const broadcast = vi.fn()

    registerVoiceStatusHandlers({ ipc, manager, broadcast })

    await expect(handlers.get('get-voice-status')()).resolves.toBe('ready')
    statusListener('offline')
    expect(broadcast).toHaveBeenCalledWith('voice-status-updated', 'offline')
    expect(handlers.has('start-voice-server')).toBe(false)
  })

  it('serves and broadcasts read-only Voice diagnostics', async () => {
    const handlers = new Map()
    const ipc = { handle: vi.fn((channel, callback) => handlers.set(channel, callback)) }
    let diagnosticsListener
    const snapshot = Object.freeze({
      status: 'ready', pid: 4321, uptime: 5000, version: '0.64',
      lastHealthCheck: '2026-08-01T05:30:00.000Z',
      restartCount: 1, lastError: null,
    })
    const manager = {
      getDiagnostics: vi.fn().mockReturnValue(snapshot),
      subscribeDiagnostics: vi.fn((callback) => {
        diagnosticsListener = callback
        return vi.fn()
      }),
    }
    const broadcast = vi.fn()

    registerVoiceDiagnosticsHandlers({ ipc, manager, broadcast })

    await expect(handlers.get('get-voice-diagnostics')()).resolves.toBe(snapshot)
    diagnosticsListener(snapshot)
    expect(broadcast).toHaveBeenCalledWith('voice-diagnostics-updated', snapshot)
    expect(handlers.has('set-voice-diagnostics')).toBe(false)
  })

  it('waits for Voice Server startup before creating the window', async () => {
    const calls = []
    const manager = {
      start: vi.fn(async () => { calls.push('ready'); return true }),
    }
    const createDesktopWindow = vi.fn(() => calls.push('window'))

    await startVoiceServerBeforeWindow({ manager, createDesktopWindow })

    expect(calls).toEqual(['ready', 'window'])
  })

  it('still creates the window when Voice Server startup fails', async () => {
    const manager = { start: vi.fn().mockRejectedValue(new Error('uv missing')) }
    const createDesktopWindow = vi.fn()

    await expect(startVoiceServerBeforeWindow({
      manager, createDesktopWindow,
    })).resolves.toBeUndefined()
    expect(createDesktopWindow).toHaveBeenCalledOnce()
  })

  it('delays final quit until the Voice Server has stopped', async () => {
    let finishStop
    const manager = {
      stop: vi.fn(() => new Promise((resolve) => { finishStop = resolve })),
    }
    const quit = vi.fn()
    const handler = createVoiceShutdownHandler({ manager, quit })
    const event = { preventDefault: vi.fn() }

    handler(event)
    expect(event.preventDefault).toHaveBeenCalledOnce()
    expect(quit).not.toHaveBeenCalled()
    finishStop()
    await Promise.resolve()
    await Promise.resolve()
    expect(quit).toHaveBeenCalledOnce()

    handler({ preventDefault: vi.fn() })
    expect(manager.stop).toHaveBeenCalledOnce()
  })

  it('routes set-window-mode through the window controller', async () => {
    let handler
    const ipc = {
      handle: vi.fn((channel, callback) => {
        expect(channel).toBe('set-window-mode')
        handler = callback
      }),
    }
    const windowController = { setWindowMode: vi.fn() }

    registerWindowModeHandler({ ipc, windowController })
    await handler({}, 'chat')

    expect(windowController.setWindowMode).toHaveBeenCalledWith('chat')
  })

  it('returns a window state snapshot through narrow IPC', async () => {
    let handler
    const ipc = {
      handle: vi.fn((channel, callback) => {
        expect(channel).toBe('get-window-state')
        handler = callback
      }),
    }
    const windowController = {
      getWindowState: vi.fn().mockReturnValue({
        x: 25,
        y: 40,
        mode: 'chat',
      }),
    }

    registerWindowStateHandler({ ipc, windowController })

    expect(await handler()).toEqual({ x: 25, y: 40, mode: 'chat' })
  })

  it('mirrors published Avatar runtime and serves read-only queries', async () => {
    const handlers = new Map()
    const listeners = new Map()
    const ipc = {
      handle: vi.fn((channel, callback) => handlers.set(channel, callback)),
      on: vi.fn((channel, callback) => listeners.set(channel, callback)),
    }
    const runtimeBridge = createAvatarRuntimeBridge()
    const broadcast = vi.fn()
    const sender = { id: 1 }
    const next = {
      status: 'speaking',
      expression: 'happy',
      emotion: 'happy',
      action: 'nod',
      updatedAt: '2026-07-31T12:00:00.000Z',
    }

    registerAvatarRuntimeHandlers({
      ipc,
      runtimeBridge,
      broadcast,
      getAuthorizedSender: () => sender,
    })
    listeners.get('publish-avatar-runtime')({ sender }, next)

    expect(await handlers.get('get-avatar-runtime')()).toEqual(next)
    expect(broadcast).toHaveBeenCalledWith('avatar-runtime-updated', next)
  })

  it('ignores invalid and unauthorized Runtime publications', async () => {
    let publish
    const ipc = {
      handle: vi.fn(),
      on: (_channel, callback) => { publish = callback },
    }
    const runtimeBridge = createAvatarRuntimeBridge()
    const authorizedSender = { id: 1 }

    registerAvatarRuntimeHandlers({
      ipc,
      runtimeBridge,
      broadcast: vi.fn(),
      getAuthorizedSender: () => authorizedSender,
    })
    const initial = runtimeBridge.getSnapshot()

    expect(() => publish({ sender: authorizedSender }, { status: 'idle' }))
      .not.toThrow()
    publish({ sender: { id: 2 } }, {
      status: 'thinking',
      expression: 'thinking',
      emotion: 'neutral',
      action: 'none',
      updatedAt: '2026-07-31T12:00:00.000Z',
    })

    expect(runtimeBridge.getSnapshot()).toBe(initial)
  })

  it('shows a connection failure without changing the avatar', async () => {
    const error = new Error('backend exploded')
    const consoleError = vi.spyOn(console, 'error').mockImplementation(() => {})
    let handler
    const ipc = {
      handle: (_channel, callback) => {
        handler = callback
      },
    }
    const backendClient = {
      sendMessage: vi.fn().mockRejectedValue(error),
    }
    const event = {
      sender: {
        send: vi.fn(),
      },
    }

    const session = createConversationSession({
      conversationId: 'existing-conversation',
    })
    registerChatHandler({ ipc, backendClient, session })
    const result = await handler(event, '你好')

    expect(result).toEqual({ ok: false })
    expect(event.sender.send).toHaveBeenCalledOnce()
    expect(event.sender.send).toHaveBeenCalledWith(
      'show-message',
      '连接失败',
    )
    expect(consoleError).toHaveBeenCalledWith(
      'Desktop chat request failed',
      error,
    )
    expect(session.conversationId).toBe('existing-conversation')
    consoleError.mockRestore()
  })

  it('prefers the configured development server URL', () => {
    expect(
      resolveRendererTarget({
        isPackaged: false,
        devServerUrl: 'http://127.0.0.1:4173',
      }),
    ).toEqual({
      type: 'url',
      value: 'http://127.0.0.1:4173',
    })
  })

  it('falls back to localhost port 5173 in development', () => {
    expect(
      resolveRendererTarget({
        isPackaged: false,
        devServerUrl: '',
      }),
    ).toEqual({
      type: 'url',
      value: 'http://localhost:5173',
    })
  })

  it('resolves the production renderer from dist', () => {
    const appRoot = path.join('D:', 'Companion', 'desktop')
    const target = resolveRendererTarget({
      isPackaged: true,
      appRoot,
    })

    expect(target.type).toBe('file')
    expect(path.normalize(target.value)).toBe(
      path.join(appRoot, 'dist', 'index.html'),
    )
  })
})
