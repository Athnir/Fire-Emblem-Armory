import { createElement } from 'react'
import { ChapterWeapons } from '../components/ChapterWeapons'
import { Fe16Battalions } from '../components/Fe16Battalions'
import { Fe16Forge } from '../components/Fe16Forge'
import { Fe16Supports } from '../components/Fe16Supports'
import type { ChapterWeaponsConfig } from '../components/ChapterWeapons'
import { MapViewer } from '../components/MapViewer'
import { onDifficulty } from '../components/Difficulty'
import { FE16_ITEM_SOURCES } from '../data/fe16/fe16ItemSources'
import { FE16_ITEMS } from '../data/fe16/fe16Items'
import { FE16_LISTED } from '../data/fe16/fe16Listed'
import { FE16_FORK, FE16_MAP_SET, FE16_STORY } from '../data/fe16/fe16MapSet'
import { fe16PassSource } from '../data/fe16/fe16Pass'
import type { ChapterMap } from '../data/maps/types'
import { turnsUpAt, walkFork } from '../logic/spoiler'
import type { GameParts } from '.'

/** The house (White Clouds) or route (from Chapter 12) a map is its own, by its id's suffix; chapters every house plays have none. */
const ROUTE_NAMES: Record<string, string> = {
  be: 'Black Eagles', bl: 'Blue Lions', gd: 'Golden Deer', cf: 'Crimson Flower', ss: 'Silver Snow', am: 'Azure Moon',
  vw: 'Verdant Wind', cs: 'Cindered Shadows',
}
const routeName = (m: ChapterMap) =>
  m.route === 'Paralogue'
    ? 'Paralogues'
    : m.route === 'Auxiliary'
      ? 'Auxiliary battles'
      : ROUTE_NAMES[m.id.match(/-([a-z]{2})$/)?.[1] ?? '']

const WEAPONS: ChapterWeaponsConfig = {
  weapons: FE16_LISTED,
  sources: FE16_ITEM_SOURCES,
  story: FE16_STORY,
  categories: ['Sword', 'Lance', 'Axe', 'Bow', 'Gauntlets', 'Monster'],
  magic: new Set(),
  statNames: {},
  /** Against a unit it's effective on, the weapon's Mt is multiplied by 3 (the damage routine's effectiveness, 0xd99a0 and 0xc404c). */
  effectiveMultiplier: 3,
  // The rank by its skill, as the Roster writes it ("Sword D", "Brawling C": the user's call, 2026-11-26).
  rankLabel: (w) => (w.rank ? `${w.category === 'Gauntlets' ? 'Brawling' : w.category} ${w.rank}` : ''),
  shopName: 'armory',
  routeName,
  // The Expansion Pass (Cindered Shadows, its paralogues and auxiliary battles, the Pagan Altar): off until ticked (the user's call,
  // 2026-11-26), the map page's and the battalions' switch the same.
  optional: [{ label: 'Show the Expansion Pass', covers: fe16PassSource, sideStory: 'fe16' }],
  /** What the blacksmith forges the weapon into and what a repair takes (fixed_shopdata.bin sections 4 and 0), once it's open. */
  extra: (w) => createElement(Fe16Forge, { weapon: w }),
}

/** The Items tab: the equipment (shields, rings, staves and gems, one equipped at a time) and the items (consumables, seals, keys, stat
 * boosters, bullion), where something gives the player them: an item only foes hold (Solon's Circe Staff, the Dark relics) isn't
 * listed. */
const ITEMS: ChapterWeaponsConfig = {
  ...WEAPONS,
  weapons: FE16_ITEMS.filter((w) => (FE16_ITEM_SOURCES[w.name] ?? []).some((s) => !s.kind.startsWith('foe'))),
  categories: ['Consumable', 'Stat booster', 'Seal', 'Key', 'Treasure', 'Shield', 'Ring', 'Staff', 'Gem'],
  statNames: { prt: 'Prt', rsl: 'Rsl', spd: 'Spd', lck: 'Lck', mov: 'Mov', cha: 'Cha', hit: 'Hit', crit: 'Crit', avo: 'Avo', mag: 'Mag' },
  effectiveMultiplier: undefined,
  rankLabel: () => '',
  shopName: 'shop',
  extra: undefined,
  itemsMode: true,
  heldLabel: 'While equipped: ',
}

/** Fire Emblem: Three Houses' screens and data: loaded on their own the first time the game is picked. */
const parts: GameParts = {
  weapons: () => createElement(ChapterWeapons, { config: WEAPONS }),
  items: () => createElement(ChapterWeapons, { config: ITEMS }),
  maps: () => createElement(MapViewer, { set: FE16_MAP_SET }),
  battalions: () => createElement(Fe16Battalions, { routeName }),
  supports: Fe16Supports,
  // Three Houses has no weapon triangle: neither the hit (0xd9560) nor the damage routine (0xdb410) has a type-against-type term.
  triangle: null,
  fork: FE16_FORK,
  newWeapons: (mapId, route, difficulty = 'Normal') => {
    const story = walkFork(FE16_FORK, route).story
    const at = story.maps.findIndex((m) => m.id === mapId)
    return FE16_LISTED.filter((w) => {
      // What the list shows by default: nothing of the Expansion Pass.
      const sources = (FE16_ITEM_SOURCES[w.name] ?? []).filter((s) => !fe16PassSource(s) && onDifficulty(difficulty, s.difficulties))
      const first = Math.min(Infinity, ...sources.map((s) => turnsUpAt(story, s.mapId, s.kind.endsWith('-later'))))
      return first === at
    }).length
  },
  difficulties: FE16_MAP_SET.difficulties,
}

export default parts
