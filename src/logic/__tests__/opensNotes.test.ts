import { describe, expect, it } from 'vitest'
import { FE11_MAP_SET } from '../../data/fe11/fe11MapSet'
import { FE12_MAP_SET } from '../../data/fe12/fe12MapSet'
import { FE16_MAP_SET } from '../../data/fe16/fe16MapSet'
import { FE17_MAP_SET } from '../../data/fe17/fe17MapSet'
import { PARALOGUE_MAPS } from '../../data/maps/paralogues'
import { opensNotes } from '../maps'

// An optional map's unlock condition goes at the top of its page, apart from its notes (the user's call, 2026-12-05: every game's
// paralogues and x chapters).
describe('what opens an optional map', () => {
  const map = (set: { maps: { id: string }[] }, id: string) => set.maps.find((m) => m.id === id) as Parameters<typeof opensNotes>[0]
  it("takes a map's own 'Opens ...' note, or the picked difficulty's", () => {
    expect(opensNotes(map(FE11_MAP_SET, 'fe11-6x'), 'Normal')).toEqual(['Opens if 15 or fewer of your units are alive at the end of Chapter 6.'])
    expect(opensNotes(map(FE12_MAP_SET, 'fe12-3x'), 'Normal')[0]).toMatch(/^Opens if Chapter 3 is cleared by turn \d+/)
    expect(opensNotes(map(FE11_MAP_SET, 'fe11-6'), 'Normal')).toEqual([])
  })
  it("says Three Houses' months and needs, and the Fates and Engage paralogues' openings from their tables", () => {
    expect(opensNotes(map(FE16_MAP_SET, 'fe16-p38'), 'Normal')).toEqual([
      'Can be fought in the months of Chapters 16 to 18 on Silver Snow, Chapters 16 to 22 on Azure Moon and Chapters 16 to 19 on Verdant Wind.',
      'Needs Byleth and Rhea at support C or above.',
    ])
    expect(PARALOGUE_MAPS[0].opens).toBe('Opens at the My Castle visit after Chapter 7.')
    expect(PARALOGUE_MAPS[3].opens).toMatch(/^Opens at the My Castle visit after Chapter 15 \(with a female Corrin, Chapter 7: Jakob joins her army in Chapter 6\)/)
    for (const m of PARALOGUE_MAPS) expect(m.opens, m.id).toMatch(/^Opens at the My Castle visit after Chapter \d+/)
    expect(opensNotes(map(FE17_MAP_SET, 'fe17-s001'), 'Normal')).toEqual(['Opens on the world map once Chapter 5 is cleared.'])
  })
})
