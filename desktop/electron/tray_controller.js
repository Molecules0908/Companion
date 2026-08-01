export function createTrayController({
  icon,
  createTray,
  buildMenu,
  windowController,
  quit,
}) {
  const tray = createTray(icon)
  const menu = buildMenu([
    {
      label: '显示 Companion',
      click: () => windowController.showWindow(),
    },
    {
      label: '隐藏 Companion',
      click: () => windowController.hideWindow(),
    },
    {
      label: '退出 Companion',
      click: quit,
    },
  ])

  tray.setToolTip('Companion')
  tray.setContextMenu(menu)
  return tray
}
