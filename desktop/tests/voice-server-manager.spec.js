import { describe, expect, it, vi } from 'vitest'

import {
  createVoiceServerManager,
  VoiceServerStatus,
} from '../electron/voice_server_manager.js'


function createProcess(pid) {
  const listeners = new Map()
  return {
    pid,
    killed: false,
    kill: vi.fn(function kill() { this.killed = true }),
    once: vi.fn((event, callback) => listeners.set(event, callback)),
    emit(event, ...args) { listeners.get(event)?.(...args) },
  }
}


function createHarness({ healthResults = [true] } = {}) {
  const processes = []
  const spawnProcess = vi.fn(() => {
    const child = createProcess()
    processes.push(child)
    return child
  })
  const checkHealth = vi.fn(async () => healthResults.shift() ?? false)
  const scheduled = []
  const schedule = vi.fn((callback) => {
    scheduled.push(callback)
    return callback
  })
  const sleep = vi.fn().mockResolvedValue(undefined)
  const manager = createVoiceServerManager({
    spawnProcess,
    checkHealth,
    schedule,
    cancelSchedule: vi.fn(),
    sleep,
    startupHealthAttempts: 1,
  })
  return {
    checkHealth, manager, processes, schedule, scheduled, sleep, spawnProcess,
  }
}


describe('VoiceServerManager', () => {
  it('starts the process and becomes ready only after health succeeds', async () => {
    const { manager, spawnProcess } = createHarness()
    const statuses = []
    manager.subscribe((status) => statuses.push(status))

    await expect(manager.start()).resolves.toBe(true)

    expect(spawnProcess).toHaveBeenCalledOnce()
    expect(manager.getStatus()).toBe(VoiceServerStatus.READY)
    expect(statuses).toEqual(['starting', 'ready'])
  })

  it('stops the owned process and reports offline', async () => {
    const { manager, processes } = createHarness()
    await manager.start()

    await manager.stop()

    expect(processes[0].kill).toHaveBeenCalledOnce()
    expect(manager.getStatus()).toBe(VoiceServerStatus.OFFLINE)
  })

  it('polls health every five seconds while ready', async () => {
    const { checkHealth, manager, schedule, scheduled } = createHarness({
      healthResults: [true, true],
    })
    await manager.start()

    expect(schedule).toHaveBeenCalledWith(expect.any(Function), 5_000)
    await scheduled[0]()

    expect(checkHealth).toHaveBeenCalledTimes(2)
    expect(schedule).toHaveBeenCalledTimes(2)
  })

  it('contains process spawn failures and enters error after three retries', async () => {
    const spawnProcess = vi.fn(() => { throw new Error('uv not found') })
    const manager = createVoiceServerManager({
      spawnProcess,
      checkHealth: vi.fn(),
      sleep: vi.fn().mockResolvedValue(undefined),
    })

    await expect(manager.start()).resolves.toBe(false)
    expect(spawnProcess).toHaveBeenCalledTimes(4)
    expect(manager.getStatus()).toBe(VoiceServerStatus.ERROR)
  })

  it('restarts after two consecutive health failures', async () => {
    const { manager, sleep, spawnProcess } = createHarness({
      healthResults: [true, false, false, true],
    })
    await manager.start()

    await manager.checkHealth()
    await manager.checkHealth()

    expect(spawnProcess).toHaveBeenCalledTimes(2)
    expect(sleep).toHaveBeenCalledWith(1_000)
    expect(manager.getStatus()).toBe(VoiceServerStatus.READY)
  })

  it('stops automatic recovery after three failed restarts', async () => {
    const { manager, spawnProcess } = createHarness({
      healthResults: [true, false, false, false, false, false],
    })
    await manager.start()

    await manager.checkHealth()
    await manager.checkHealth()

    expect(spawnProcess).toHaveBeenCalledTimes(4)
    expect(manager.getStatus()).toBe(VoiceServerStatus.ERROR)
  })

  it('recovers when the managed process exits unexpectedly', async () => {
    const { manager, processes, spawnProcess } = createHarness({
      healthResults: [true, true],
    })
    await manager.start()

    processes[0].emit('exit', 1)
    await vi.waitFor(() => {
      expect(manager.getStatus()).toBe(VoiceServerStatus.READY)
    })

    expect(spawnProcess).toHaveBeenCalledTimes(2)
  })

  it('supports explicit restart without exposing the child process', async () => {
    const { manager, spawnProcess } = createHarness({
      healthResults: [true, true],
    })
    await manager.start()

    await expect(manager.restart()).resolves.toBe(true)

    expect(spawnProcess).toHaveBeenCalledTimes(2)
    expect(manager.process).toBeUndefined()
  })

  it('does not become ready after stop interrupts startup health', async () => {
    let resolveHealth
    const process = createProcess()
    const manager = createVoiceServerManager({
      spawnProcess: () => process,
      checkHealth: () => new Promise((resolve) => { resolveHealth = resolve }),
      startupHealthAttempts: 1,
      schedule: vi.fn(),
      cancelSchedule: vi.fn(),
    })

    const starting = manager.start()
    await Promise.resolve()
    await manager.stop()
    resolveHealth(true)

    await expect(starting).resolves.toBe(false)
    expect(manager.getStatus()).toBe(VoiceServerStatus.OFFLINE)
    expect(process.kill).toHaveBeenCalledOnce()
  })

  it('does not spawn again when stopped during restart delay', async () => {
    let releaseRestart
    let confirmRestartDelay
    const restartWait = new Promise((resolve) => { releaseRestart = resolve })
    const restartDelayEntered = new Promise((resolve) => {
      confirmRestartDelay = resolve
    })
    const processes = []
    const healthResults = [true, false, false]
    const manager = createVoiceServerManager({
      spawnProcess: vi.fn(() => {
        const process = createProcess()
        processes.push(process)
        return process
      }),
      checkHealth: vi.fn(async () => healthResults.shift() ?? false),
      sleep: vi.fn(() => {
        confirmRestartDelay()
        return restartWait
      }),
      startupHealthAttempts: 1,
      schedule: vi.fn(),
      cancelSchedule: vi.fn(),
    })
    await manager.start()
    await manager.checkHealth()
    const recovering = manager.checkHealth()
    await restartDelayEntered

    await manager.stop()
    releaseRestart()
    await recovering

    expect(processes).toHaveLength(1)
    expect(manager.getStatus()).toBe(VoiceServerStatus.OFFLINE)
    expect(manager.getDiagnostics().restartCount).toBe(0)
  })

  it('bounds rapid crash recovery before a stable health interval', async () => {
    const processes = []
    const manager = createVoiceServerManager({
      spawnProcess: vi.fn(() => {
        const process = createProcess()
        processes.push(process)
        return process
      }),
      checkHealth: vi.fn().mockResolvedValue(true),
      sleep: vi.fn().mockResolvedValue(undefined),
      startupHealthAttempts: 1,
      schedule: vi.fn(),
      cancelSchedule: vi.fn(),
    })
    await manager.start()

    for (let index = 0; index < 3; index += 1) {
      processes[index].emit('exit', 1)
      await vi.waitFor(() => expect(processes).toHaveLength(index + 2))
    }
    processes[3].emit('exit', 1)
    await vi.waitFor(() => {
      expect(manager.getStatus()).toBe(VoiceServerStatus.ERROR)
    })

    expect(processes).toHaveLength(4)
  })

  it('waits for process termination before stop resolves', async () => {
    let releaseTermination
    const terminateProcess = vi.fn(() => new Promise((resolve) => {
      releaseTermination = resolve
    }))
    const manager = createVoiceServerManager({
      spawnProcess: () => createProcess(),
      terminateProcess,
      checkHealth: vi.fn().mockResolvedValue(true),
      startupHealthAttempts: 1,
      schedule: vi.fn(),
      cancelSchedule: vi.fn(),
    })
    await manager.start()
    let stopped = false

    const stopping = manager.stop().then(() => { stopped = true })
    await Promise.resolve()
    expect(stopped).toBe(false)
    releaseTermination()
    await stopping

    expect(terminateProcess).toHaveBeenCalledOnce()
    expect(stopped).toBe(true)
  })

  it('continues bounded recovery if a replacement crashes while becoming ready', async () => {
    const processes = []
    const manager = createVoiceServerManager({
      spawnProcess: () => {
        const process = createProcess()
        processes.push(process)
        return process
      },
      checkHealth: vi.fn().mockResolvedValue(true),
      sleep: vi.fn().mockResolvedValue(undefined),
      startupHealthAttempts: 1,
      schedule: vi.fn(),
      cancelSchedule: vi.fn(),
    })
    let replacementReadyCount = 0
    manager.subscribe((status) => {
      if (status === VoiceServerStatus.READY && processes.length > 1) {
        replacementReadyCount += 1
        processes.at(-1).emit('exit', 1)
      }
    })
    await manager.start()

    processes[0].emit('exit', 1)
    await vi.waitFor(() => {
      expect(manager.getStatus()).toBe(VoiceServerStatus.ERROR)
    })

    expect(replacementReadyCount).toBe(3)
    expect(processes).toHaveLength(4)
  })

  it('reports immutable pid, uptime, version, and health diagnostics', async () => {
    let currentTime = 1_000
    const manager = createVoiceServerManager({
      spawnProcess: () => createProcess(4_321),
      checkHealth: vi.fn().mockResolvedValue(true),
      now: () => currentTime,
      startupHealthAttempts: 1,
      schedule: vi.fn(),
      cancelSchedule: vi.fn(),
    })
    await manager.start()
    currentTime = 3_500

    const diagnostics = manager.getDiagnostics()

    expect(diagnostics).toEqual({
      status: 'ready',
      pid: 4_321,
      uptime: 2_500,
      version: '0.64',
      lastHealthCheck: '1970-01-01T00:00:01.000Z',
      restartCount: 0,
      lastError: null,
    })
    expect(Object.isFrozen(diagnostics)).toBe(true)
  })

  it('records failed health time and reason', async () => {
    let currentTime = 1_000
    const healthResults = [true, false]
    const manager = createVoiceServerManager({
      spawnProcess: () => createProcess(4_321),
      checkHealth: vi.fn(async () => healthResults.shift()),
      now: () => currentTime,
      startupHealthAttempts: 1,
      schedule: vi.fn(),
      cancelSchedule: vi.fn(),
    })
    await manager.start()
    currentTime = 5_000

    await manager.checkHealth()

    expect(manager.getDiagnostics()).toMatchObject({
      status: 'ready',
      lastHealthCheck: '1970-01-01T00:00:05.000Z',
      lastError: 'Voice Server health check failed',
    })
  })

  it('counts automatic restarts and clears errors after recovery', async () => {
    const healthResults = [true, false, false, true]
    const manager = createVoiceServerManager({
      spawnProcess: () => createProcess(4_321),
      checkHealth: vi.fn(async () => healthResults.shift()),
      sleep: vi.fn().mockResolvedValue(undefined),
      startupHealthAttempts: 1,
      schedule: vi.fn(),
      cancelSchedule: vi.fn(),
      terminateProcess: vi.fn().mockResolvedValue(undefined),
    })
    await manager.start()
    await manager.checkHealth()
    await manager.checkHealth()

    expect(manager.getDiagnostics()).toMatchObject({
      status: 'ready', restartCount: 1, lastError: null,
    })
  })

  it('keeps restart count but clears process diagnostics on normal stop', async () => {
    const healthResults = [true, false, false, true]
    const manager = createVoiceServerManager({
      spawnProcess: () => createProcess(4_321),
      checkHealth: vi.fn(async () => healthResults.shift()),
      sleep: vi.fn().mockResolvedValue(undefined),
      startupHealthAttempts: 1,
      schedule: vi.fn(),
      cancelSchedule: vi.fn(),
      terminateProcess: vi.fn().mockResolvedValue(undefined),
    })
    await manager.start()
    await manager.checkHealth()
    await manager.checkHealth()
    await manager.stop()

    expect(manager.getDiagnostics()).toMatchObject({
      status: 'offline', pid: null, uptime: 0, restartCount: 1, lastError: null,
    })
  })

  it('publishes diagnostic snapshots and supports unsubscribe', async () => {
    const manager = createVoiceServerManager({
      spawnProcess: () => createProcess(4_321),
      checkHealth: vi.fn().mockResolvedValue(true),
      terminateProcess: vi.fn().mockResolvedValue(undefined),
      startupHealthAttempts: 1,
      schedule: vi.fn(),
      cancelSchedule: vi.fn(),
    })
    const listener = vi.fn()
    const unsubscribe = manager.subscribeDiagnostics(listener)

    await manager.start()
    expect(listener).toHaveBeenCalled()
    expect(Object.isFrozen(listener.mock.calls.at(-1)[0])).toBe(true)
    unsubscribe()
    listener.mockClear()
    await manager.stop()
    expect(listener).not.toHaveBeenCalled()
  })

  it('never publishes ready diagnostics without a managed pid', async () => {
    const manager = createVoiceServerManager({
      spawnProcess: () => createProcess(4_321),
      checkHealth: vi.fn().mockResolvedValue(true),
      terminateProcess: vi.fn().mockResolvedValue(undefined),
      startupHealthAttempts: 1,
      schedule: vi.fn(),
      cancelSchedule: vi.fn(),
    })
    const snapshots = []
    manager.subscribeDiagnostics((snapshot) => snapshots.push(snapshot))
    await manager.start()
    await manager.stop()

    for (const snapshot of snapshots) {
      if (snapshot.status === 'ready') expect(snapshot.pid).toBe(4_321)
    }
  })
})
