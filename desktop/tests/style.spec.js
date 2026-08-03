import { readFileSync } from 'node:fs'
import path from 'node:path'
import { describe, expect, it } from 'vitest'


const styles = readFileSync(
  path.join(process.cwd(), 'src', 'style.css'),
  'utf8',
)

describe('desktop renderer styles', () => {
  it('keeps the page roots transparent and prevents viewport scrolling', () => {
    expect(styles).toMatch(/html,\s*body,\s*#app\s*{[^}]*background:\s*transparent;/s)
    expect(styles).toMatch(/html,\s*body,\s*#app\s*{[^}]*overflow:\s*hidden;/s)
  })

  it('keeps the avatar surface draggable', () => {
    expect(styles).toMatch(/\.companion-avatar--draggable\s*{[^}]*-webkit-app-region:\s*drag;/s)
  })

  it('keeps conversation history interactive and internally scrollable', () => {
    expect(styles).toMatch(
      /\.chat-history--interactive\s*{[^}]*-webkit-app-region:\s*no-drag;/s,
    )
    expect(styles).toMatch(/\.chat-history\s*{[^}]*overflow-y:\s*auto;/s)
  })

  it('aligns role messages and wraps long content', () => {
    expect(styles).toMatch(/\.chat-message--user\s*{[^}]*align-self:\s*flex-end;/s)
    expect(styles).toMatch(/\.chat-message--assistant\s*{[^}]*align-self:\s*flex-start;/s)
    expect(styles).toMatch(/\.chat-message__content\s*{[^}]*overflow-wrap:\s*anywhere;/s)
    expect(styles).toMatch(/\.chat-message__content\s*{[^}]*white-space:\s*pre-wrap;/s)
  })

  it('keeps mode controls interactive and the avatar draggable', () => {
    expect(styles).toMatch(
      /\.mode-toggle--interactive\s*{[^}]*-webkit-app-region:\s*no-drag;/s,
    )
    expect(styles).toMatch(
      /\.companion-avatar--draggable\s*{[^}]*-webkit-app-region:\s*drag;/s,
    )
  })

  it('uses expanded chat layout dimensions without unbounded history', () => {
    expect(styles).toMatch(/\.companion-layout--chat\s*{[^}]*width:\s*100%;/s)
    expect(styles).toMatch(
      /\.companion-layout--chat\s+\.chat-history\s*{[^}]*overflow-y:\s*auto;/s,
    )
  })

  it('defines lightweight Avatar lifecycle animations', () => {
    expect(styles).toMatch(/\.avatar--idle\s+img\s*{[^}]*animation:/s)
    expect(styles).toMatch(/\.avatar--thinking\s+img\s*{[^}]*animation:/s)
    expect(styles).toMatch(/\.avatar--speaking\s+img\s*{[^}]*animation:/s)
    expect(styles).toMatch(/\.avatar--happy\s+img\s*{[^}]*animation:/s)
    expect(styles).toMatch(/\.avatar--concerned\s+img\s*{[^}]*animation:/s)
  })

  it('disables Avatar animation when reduced motion is requested', () => {
    expect(styles).toMatch(
      /@media\s*\(prefers-reduced-motion:\s*reduce\)\s*{[^}]*\.companion-avatar\s+img\s*{[^}]*animation:\s*none;/s,
    )
  })

  it('defines composable emotion and action animations', () => {
    expect(styles).toMatch(/\.avatar--emotion-happy\s*{[^}]*animation:/s)
    expect(styles).toMatch(/\.avatar--emotion-comfort\s*{[^}]*animation:/s)
    expect(styles).toMatch(/\.avatar--action-wave\s+img\s*{[^}]*animation:/s)
    expect(styles).toMatch(/\.avatar--action-nod\s+img\s*{[^}]*animation:/s)
  })

  it('does not include development control styles', () => {
    expect(styles).not.toContain('.avatar-controls')
  })

  it('wraps long bubble content without overflowing the window', () => {
    expect(styles).toMatch(/\.chat-bubble\s*{[^}]*max-width:/s)
    expect(styles).toMatch(/\.chat-bubble\s*{[^}]*overflow-wrap:\s*anywhere;/s)
    expect(styles).toMatch(/\.chat-bubble\s*{[^}]*white-space:\s*pre-wrap;/s)
    expect(styles).toMatch(/\.chat-bubble\s*{[^}]*max-height:/s)
    expect(styles).toMatch(/\.chat-bubble\s*{[^}]*overflow-y:\s*auto;/s)
  })

  it('keeps the bubble close control outside the drag region', () => {
    expect(styles).toMatch(
      /\.chat-bubble__close--interactive\s*{[^}]*-webkit-app-region:\s*no-drag;/s,
    )
    expect(styles).toMatch(
      /\.chat-bubble__close\s*{[^}]*right:\s*34px;/s,
    )
  })

  it('provides a native CSS bubble entrance effect', () => {
    expect(styles).toContain('@keyframes chat-bubble-in')
    expect(styles).toMatch(/\.chat-bubble\s*{[^}]*animation:\s*chat-bubble-in/s)
  })
})
