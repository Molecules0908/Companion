import { describe, expect, it, vi } from 'vitest'

import {
  createWindowController,
  ensureVisible,
} from '../electron/window_controller.js'


describe('Window controller', () => {
  it('shows and hides the current window', () => {
    const window = {
      show: vi.fn(),
      hide: vi.fn(),
      isVisible: vi.fn(),
    }
    const controller = createWindowController({
      getWindow: () => window,
    })

    controller.showWindow()
    controller.hideWindow()

    expect(window.show).toHaveBeenCalledOnce()
    expect(window.hide).toHaveBeenCalledOnce()
  })

  it('toggles from visible to hidden and back', () => {
    const window = {
      show: vi.fn(),
      hide: vi.fn(),
      isVisible: vi.fn()
        .mockReturnValueOnce(true)
        .mockReturnValueOnce(false),
    }
    const controller = createWindowController({
      getWindow: () => window,
    })

    controller.toggleWindow()
    controller.toggleWindow()

    expect(window.hide).toHaveBeenCalledOnce()
    expect(window.show).toHaveBeenCalledOnce()
  })

  it.each([
    ['companion', 300, 300],
    ['chat', 420, 600],
  ])('applies the fixed %s mode size', (mode, width, height) => {
    const window = { setSize: vi.fn() }
    const controller = createWindowController({ getWindow: () => window })

    controller.setWindowMode(mode)

    expect(window.setSize).toHaveBeenCalledWith(width, height)
  })

  it('rejects window modes outside the fixed whitelist', () => {
    const window = { setSize: vi.fn() }
    const controller = createWindowController({ getWindow: () => window })

    expect(() => controller.setWindowMode('fullscreen')).toThrow(
      'Unsupported window mode: fullscreen',
    )
    expect(window.setSize).not.toHaveBeenCalled()
  })

  it.each([
    [{ x: 900, y: 100, width: 300, height: 300 }, { x: 700, y: 100 }],
    [{ x: 100, y: 700, width: 300, height: 300 }, { x: 100, y: 500 }],
    [{ x: -40, y: -20, width: 300, height: 300 }, { x: 0, y: 0 }],
    [{ x: 200, y: 150, width: 300, height: 300 }, { x: 200, y: 150 }],
  ])('clamps bounds to the display work area', (bounds, expected) => {
    expect(ensureVisible(bounds, {
      x: 0,
      y: 0,
      width: 1000,
      height: 800,
    })).toEqual(expected)
  })

  it('restores saved mode and a corrected startup position', () => {
    const window = {
      setSize: vi.fn(),
      setPosition: vi.fn(),
    }
    const stateStore = {
      load: vi.fn().mockReturnValue({ x: 900, y: 700, mode: 'chat' }),
      save: vi.fn(),
    }
    const controller = createWindowController({
      getWindow: () => window,
      stateStore,
      getDisplayMatching: vi.fn().mockReturnValue({
        workArea: { x: 0, y: 0, width: 1000, height: 800 },
      }),
    })

    expect(controller.restoreState()).toEqual({ x: 580, y: 200, mode: 'chat' })
    expect(window.setSize).toHaveBeenCalledWith(420, 600)
    expect(window.setPosition).toHaveBeenCalledWith(580, 200)
    expect(stateStore.save).toHaveBeenCalledWith({
      x: 580,
      y: 200,
      mode: 'chat',
    })
  })

  it('debounces move events and saves only the latest position', () => {
    let moveHandler
    let scheduled
    const window = {
      on: vi.fn((event, handler) => {
        expect(event).toBe('move')
        moveHandler = handler
      }),
      getBounds: vi.fn().mockReturnValue({
        x: 30,
        y: 40,
        width: 300,
        height: 300,
      }),
    }
    const stateStore = { load: vi.fn(), save: vi.fn() }
    const clearSchedule = vi.fn()
    const controller = createWindowController({
      getWindow: () => window,
      stateStore,
      schedule: (callback) => {
        scheduled = callback
        return Symbol('timer')
      },
      clearSchedule,
    })
    controller.trackPosition()

    moveHandler()
    moveHandler()
    scheduled()

    expect(clearSchedule).toHaveBeenCalledOnce()
    expect(stateStore.save).toHaveBeenCalledOnce()
    expect(stateStore.save).toHaveBeenCalledWith({
      x: 30,
      y: 40,
      mode: 'companion',
    })
  })

  it('corrects and saves position after expanding window mode', () => {
    const window = {
      setSize: vi.fn(),
      setPosition: vi.fn(),
      getBounds: vi.fn().mockReturnValue({
        x: 750,
        y: 350,
        width: 300,
        height: 300,
      }),
    }
    const stateStore = { load: vi.fn(), save: vi.fn() }
    const controller = createWindowController({
      getWindow: () => window,
      stateStore,
      getDisplayMatching: () => ({
        workArea: { x: 0, y: 0, width: 1000, height: 800 },
      }),
    })

    controller.setWindowMode('chat')

    expect(window.setSize).toHaveBeenCalledWith(420, 600)
    expect(window.setPosition).toHaveBeenCalledWith(580, 200)
    expect(stateStore.save).toHaveBeenCalledWith({
      x: 580,
      y: 200,
      mode: 'chat',
    })
  })

  it('contains background move persistence failures', () => {
    let moveHandler
    let scheduled
    const window = {
      on: (_event, handler) => {
        moveHandler = handler
      },
      getBounds: () => ({ x: 40, y: 50, width: 300, height: 300 }),
    }
    const stateStore = {
      load: vi.fn(),
      save: vi.fn(() => {
        throw new Error('disk full')
      }),
    }
    const controller = createWindowController({
      getWindow: () => window,
      stateStore,
      schedule: (callback) => {
        scheduled = callback
        return 1
      },
    })
    controller.trackPosition()
    moveHandler()

    expect(() => scheduled()).not.toThrow()
    expect(controller.getWindowState()).toEqual({
      x: 40,
      y: 50,
      mode: 'companion',
    })
  })
})
