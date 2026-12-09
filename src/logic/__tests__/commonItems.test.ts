import { describe, expect, it } from 'vitest'
import { FE7_ITEM_SOURCES } from '../../data/fe7/fe7ItemSources'
import { FE8_ITEM_SOURCES } from '../../data/fe8/fe8ItemSources'
import { fixedPlace, isCommonItem } from '../commonItems'

describe("the common items' rule (the user's, 2026-12-09)", () => {
  it("names the eight common items by every game's spelling, never the Torch staff", () => {
    for (const n of ['Vulnerary', 'Elixir', 'Concoction', 'Door key', 'Door Key', 'Chest Key', 'Chest key (5 uses)', 'Torch', 'Torch (item)',
      'Antitoxin', 'Pure water', 'Pure Water'])
      expect(isCommonItem(n), n).toBe(true)
    for (const n of ['Torch (staff)', 'Master Key', 'Lockpick', 'Hero Crest']) expect(isCommonItem(n), n).toBe(false)
  })

  it('keeps only shops and fixed places: no drops, carriers, starting items or chances', () => {
    const kept = (src: typeof FE8_ITEM_SOURCES, n: string) => (src[n] ?? []).filter(fixedPlace)
    const fe8 = kept(FE8_ITEM_SOURCES, 'Elixir')
    expect(fe8.length).toBeGreaterThan(0)
    for (const s of fe8) expect(s.kind, s.text).toMatch(/^(shop|town-shop|village|chest|hidden)/)
    expect(fe8.some((s) => s.text.startsWith('Dropped') || s.text.startsWith('Carried') || s.random)).toBe(false)
    expect(fe8.some((s) => s.kind === 'chest')).toBe(true)
    expect(kept(FE7_ITEM_SOURCES, 'Door key').some((s) => s.kind === 'shop')).toBe(true)
    expect(fixedPlace({ mapId: 'x', kind: 'chest', text: 'Sometimes in a chest (40%)', random: true })).toBe(false)
    expect(fixedPlace({ mapId: 'x', kind: 'town-shop-later', text: 'Sold at the vendor in Ide (world map)' })).toBe(true)
    // Gifts stay (the user: "gifts are good to keep"); a random event tile doesn't.
    for (const kind of ['gift', 'gift-later', 'event-later', 'talk-later', 'dlc-gift-later', 'renown', 'merchant-later'])
      expect(fixedPlace({ mapId: 'x', kind, text: 'Given' }), kind).toBe(true)
    for (const kind of ['drop', 'drop-later', 'kit', 'kit-later', 'foe', 'event-tile', 'random-drop'])
      expect(fixedPlace({ mapId: 'x', kind, text: 'x' }), kind).toBe(false)
  })
})
