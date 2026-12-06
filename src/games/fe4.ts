import { Fe4Maps } from '../components/Fe4Maps'
import { Fe4Items, Fe4Weapons } from '../components/Fe4Weapons'
import { FE4_BONUSES } from '../data/fe4/fe4Bonuses'
import { FE4_ITEM_SOURCES } from '../data/fe4/fe4ItemSources'
import { FE4_LISTED } from '../data/fe4/fe4Listed'
import { FE4_STORY } from '../data/fe4/fe4MapSet'
import type { GameParts } from '.'
import { turnsUpAt } from '../logic/spoiler'

/** Genealogy of the Holy War's screens and data: loaded on their own the first time the game is picked. */
const parts: GameParts = {
  weapons: Fe4Weapons,
  items: Fe4Items,
  maps: Fe4Maps,
  // No support levels; the Charm and lover bonuses that stand in for them are a unit's own (the Roster's).
  supports: null,
  triangle: {
    beats: FE4_BONUSES.beats,
    outside: 'Bows and staves are outside the triangle.',
    advantage: [{ hit: FE4_BONUSES.triangle, avoid: FE4_BONUSES.triangle }],
    loser: 'winner-only',
    mtLabel: 'Mt',
    rules: [
      `Only the side with the advantage gets anything: +${FE4_BONUSES.triangle} hit and +${FE4_BONUSES.triangle} avoid. The other side's numbers don't change, but its hit against the higher avoid is ${FE4_BONUSES.triangle} lower.`,
      'Light and dark magic each beat fire, thunder and wind; nothing beats them.',
      "Weapon rank doesn't change it.",
    ],
    leadership: {
      byStars: FE4_BONUSES.leadership.map((v) => ({ hit: v, avoid: v })),
      // $84:DB52 adds leadership only from the receiver's own army's commander ($84:DBF4 against $84:9FC4, the unit with flag 0x100 in
      // its own army, $84:C461), 1 to 3 tiles away; another army's commander never gives it, allied or not (the hostility test at
      // $84:DB9F is the Charm's and the lover's). Every army's commander (unit flag 0x100, $84:D990) has one.
      rules: [
        `A unit gets its own army's commander's leadership bonus while the commander is within ${FE4_BONUSES.reach} tiles (counting steps).`,
        "Every army's commander gets their own leadership bonus wherever they are (your lord, on your side).",
        'It adds to the triangle and anything else; nothing is rounded.',
      ],
    },
  },
  story: FE4_STORY,
  newWeapons: (mapId) => {
    const index = new Map(FE4_STORY.maps.map((m, i) => [m.id, i]))
    const at = index.get(mapId)
    return FE4_LISTED.filter((w) => {
      const first = Math.min(Infinity, ...(FE4_ITEM_SOURCES[w.name] ?? []).map((s) => turnsUpAt(FE4_STORY, s.mapId, s.kind.endsWith('-later'))))
      return first === at
    }).length
  },
}

export default parts
