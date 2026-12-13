import { createElement } from 'react'
import { ChapterWeapons } from '../components/ChapterWeapons'
import type { ChapterWeaponsConfig } from '../components/ChapterWeapons'
import { FatesMaps } from '../components/FatesMaps'
import { FatesSupports } from '../components/FatesSupports'
import { FatesWeapons } from '../components/FatesWeapons'
import { FATES_FORK } from '../data/maps/fatesStory'
import { FATES_TRIANGLE } from '../data/weapons/fatesTriangle'
import { ALL_WEAPONS } from '../data/weapons'
import { firstChapter, hiddenByDefault, offDifficulty } from '../logic/fatesWeapons'
import { FATES_ITEMS } from '../data/weapons/fatesItems'
import { FATES_ALL_STORY, FATES_ITEM_SOURCES, fatesRouteName } from '../logic/fatesItems'
import { DIFFICULTIES } from '../data/maps/types'
import type { GameParts } from '.'

/** The Items tab: every item that isn't a weapon, from the item table (its use kinds read in the program's effect routine), where a
 * shop level stocks it on each route, My Castle's allies and Lottery Shop give it (chances), a rank reward does, and the maps hold
 * it. The common consumables and keys are listed only at their shops, fixed places and gifts (the user's rule, 2026-12-09). */
const ITEMS: ChapterWeaponsConfig = {
  weapons: FATES_ITEMS.filter((w) => FATES_ITEM_SOURCES[w.name]?.length),
  sources: FATES_ITEM_SOURCES,
  story: FATES_ALL_STORY,
  categories: ['Consumable', 'Stat booster', 'Promotion item', 'Key', 'Held item', 'Treasure'],
  magic: new Set(),
  statNames: { hp: 'HP', str: 'Str', mag: 'Mag', skl: 'Skl', spd: 'Spd', lck: 'Lck', def: 'Def', res: 'Res' },
  rankLabel: () => '',
  shopName: "My Castle's shops",
  routeName: fatesRouteName,
  optional: [
    { label: 'Show visit & battle rewards', covers: (s) => s.kind === 'reward' },
    { label: 'Show DLC items', covers: (s) => s.kind.startsWith('dlc-') },
  ],
  itemsMode: true,
}

/** Fates' screens and data: loaded on their own the first time the game is picked. */
const parts: GameParts = {
  weapons: FatesWeapons,
  items: () => createElement(ChapterWeapons, { config: ITEMS }),
  maps: FatesMaps,
  supports: FatesSupports,
  triangle: {
    beats: FATES_TRIANGLE.beats,
    outside: 'Staves and stones are outside the triangle.',
    advantage: Object.entries(FATES_TRIANGLE.advantage).map(([rank, [atk, hit]]) => ({ rank, mt: atk, hit })),
    loser: 'mirror',
    mtLabel: 'Atk',
    rules: [
      "What it's worth depends on the rank the advantaged unit has in its weapon's type; the other side loses the same amount.",
      'The side at a disadvantage also loses its weapon rank bonus (below).',
      `Reaver weapons ("Inverts weapon advantage and doubles its effects") turn an advantage into a disadvantage and back, at double the amount, when only one side holds one. When both do, it's back to normal.`,
    ],
    reaver: 'flip-double',
    rankBonus: {
      rows: Object.entries(FATES_TRIANGLE.rankBonus).map(([types, byRank]) => ({
        types,
        byRank,
        first: types.startsWith('Staff') ? 'Healing' : 'Atk',
      })),
      rules: [
        "A unit's rank in the weapon type it's using adds this on its own, unless it's at a triangle disadvantage.",
        "For staves it adds to the HP healed and to the staff's hit.",
      ],
    },
  },
  fork: FATES_FORK,
  newWeapons: (mapId, route, difficulty = 'Normal') => {
    const story = FATES_FORK.choices.find((c) => c.id === route)?.story ?? FATES_FORK.before
    const at = story.maps.findIndex((m) => m.id === mapId)
    if (at < 0) return 0
    const chapter = { story, at, route: route as 'Birthright' | 'Conquest' | 'Revelation' | undefined }
    // Counts what the list shows by default: no rank rewards and no DLC items.
    return ALL_WEAPONS.filter(
      (w) => !hiddenByDefault(w) && !offDifficulty(w, difficulty) && story.maps[firstChapter(w, chapter, false, difficulty)]?.id === mapId,
    ).length
  },
  difficulties: DIFFICULTIES.map((d) => ({ value: d, label: d })),
}

export default parts
