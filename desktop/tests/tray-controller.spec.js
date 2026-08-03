import { describe, expect, it, vi } from 'vitest'

import { createTrayController } from '../electron/tray_controller.js'


describe('Tray controller', () => {
  it('builds show, hide, and quit actions through approved boundaries', () => {
    const tray = {
      setContextMenu: vi.fn(),
      setToolTip: vi.fn(),
    }
    const createTray = vi.fn(() => tray)
    const buildMenu = vi.fn((template) => ({ template }))
    const windowController = {
      showWindow: vi.fn(),
      hideWindow: vi.fn(),
    }
    const quit = vi.fn()

    const result = createTrayController({
      icon: 'tray-icon',
      createTray,
      buildMenu,
      windowController,
      quit,
    })
    const template = buildMenu.mock.calls[0][0]

    expect(template.map((item) => item.label)).toEqual([
      '显示 Companion',
      '隐藏 Companion',
      '退出 Companion',
    ])

    template[0].click()
    template[1].click()
    template[2].click()

    expect(windowController.showWindow).toHaveBeenCalledOnce()
    expect(windowController.hideWindow).toHaveBeenCalledOnce()
    expect(quit).toHaveBeenCalledOnce()
    expect(result).toBe(tray)
  })
})
