import { Fe6Maps } from '../components/Fe6Maps'
import { createElement } from 'react'
import { GbaSupports } from '../components/GbaSupports'
import { Fe6Weapons } from '../components/Fe6Weapons'
import { FE6_ITEM_SOURCES } from '../data/fe6/fe6ItemSources'
import { FE6_LISTED } from '../data/fe6/fe6Listed'
import { FE6_SUPPORTS } from '../data/fe6/fe6Supports'
import { FE6_FORK, FE6_MAP_SET, FE6_STORY } from '../data/fe6/fe6MapSet'
import { FE6_TRIANGLE } from '../data/fe6/fe6Triangle'
import { FE6_ITEMS } from '../data/fe6/fe6Items'
import { ChapterWeapons } from '../components/ChapterWeapons'
import type { ChapterWeaponsConfig } from '../components/ChapterWeapons'
import { onStory, turnsUpAt, walkFork } from '../logic/spoiler'
import { onDifficulty } from '../components/Difficulty'
import type { GameParts } from '.'

/** The Items tab: every non-weapon item something in the game hands out or a foe holds (a thief can steal it). */
const ITEMS: ChapterWeaponsConfig = {
  weapons: FE6_ITEMS.filter((w) => FE6_ITEM_SOURCES[w.name]?.length),
  sources: FE6_ITEM_SOURCES,
  story: FE6_STORY,
  categories: ['Consumable', 'Stat booster', 'Promotion item', 'Key', 'Held item', 'Treasure'],
  magic: new Set(),
  statNames: {},
  rankLabel: () => '',
  shopName: 'shops',
  itemsMode: true,
}

/** The Binding Blade's screens and data: loaded on their own the first time the game is picked. */
const parts: GameParts = {
  weapons: Fe6Weapons,
  items: () => createElement(ChapterWeapons, { config: ITEMS }),
  maps: Fe6Maps,
  supports: () => createElement(GbaSupports, { data: FE6_SUPPORTS }),
  triangle: {
    beats: FE6_TRIANGLE.beats,
    outside: 'Bows, staves and dragonstones are outside the triangle.',
    advantage: [{ hit: FE6_TRIANGLE.hit, mt: FE6_TRIANGLE.mt }],
    loser: 'mirror',
    mtLabel: 'Mt',
    rules: [
      'Anima magic beats light, light beats dark, and dark beats anima, by the same amounts as the weapons.',
      `The Mt change comes before effectiveness triples Mt, so an effective weapon gains ${3 * FE6_TRIANGLE.mt} with the advantage and loses as much with the disadvantage.`,
      'A reaver (Swordreaver, Lancereaver, Axereaver) turns an advantage into a disadvantage and back when only one side holds one; it doesn’t double it.',
      "Weapon rank doesn't change it, and it's the same on Hard.",
    ],
    reaver: 'flip',
  },
  fork: FE6_FORK,
  afterStory: 'The trial maps',
  newWeapons: (mapId, route, difficulty = 'Normal') => {
    const story = walkFork(FE6_FORK, route).story
    const index = new Map(story.maps.map((m, i) => [m.id, i]))
    const at = index.get(mapId)
    return FE6_LISTED.filter((w) => {
      const sources = (FE6_ITEM_SOURCES[w.name] ?? []).filter((s) => onDifficulty(difficulty, s.difficulties) && onStory(story, s.via))
      const first = Math.min(Infinity, ...sources.map((s) => turnsUpAt(story, s.mapId, s.kind.endsWith('-later'))))
      return first === at
    }).length
  },
  difficulties: FE6_MAP_SET.difficulties,
}

export default parts
