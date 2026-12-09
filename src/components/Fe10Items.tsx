import { FE10_ITEM_SOURCES } from '../data/fe10/fe10ItemList'
import { FE10_ITEMS } from '../data/fe10/fe10Items'
import { FE10_MAP_SET } from '../data/fe10/fe10MapSet'
import { ChapterWeapons } from './ChapterWeapons'
import type { ChapterWeaponsConfig } from './ChapterWeapons'

/** The Items tab: every item that isn't a weapon, where the story gives it, a base sells it, a map holds it or a foe drops it. */
const CONFIG: ChapterWeaponsConfig = {
  weapons: FE10_ITEMS.filter((w) => FE10_ITEM_SOURCES[w.name]?.length),
  sources: FE10_ITEM_SOURCES,
  story: FE10_MAP_SET.story!,
  categories: ['Consumable', 'Stat booster', 'Promotion item', 'Key', 'Held item', 'Treasure'],
  magic: new Set(),
  statNames: { hp: 'HP', str: 'Str', mag: 'Mag', skl: 'Skl', spd: 'Spd', lck: 'Lck', def: 'Def', res: 'Res', mov: 'Mov', con: 'Con' },
  rankLabel: () => '',
  shopName: 'the base',
  // Each part numbers its own chapters, so a row says the part its chapters are in ('In a chest (Part 1): Ch.4').
  routeName: (m) => `Part ${FE10_MAP_SET.story!.part!(m)}`,
  itemsMode: true,
}

/** Radiant Dawn's items, read from the game's own item table. */
export function Fe10Items() {
  return <ChapterWeapons config={CONFIG} />
}
