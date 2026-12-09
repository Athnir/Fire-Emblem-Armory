import { FE9_ITEM_SOURCES } from '../data/fe9/fe9ItemList'
import { FE9_ITEMS } from '../data/fe9/fe9Items'
import { FE9_MAP_SET } from '../data/fe9/fe9MapSet'
import { ChapterWeapons } from './ChapterWeapons'
import type { ChapterWeaponsConfig } from './ChapterWeapons'

/** The Items tab: every item that isn't a weapon, where the story gives it, a base sells it, a map holds it or a foe drops it. */
const CONFIG: ChapterWeaponsConfig = {
  weapons: FE9_ITEMS.filter((w) => FE9_ITEM_SOURCES[w.name]?.length),
  sources: FE9_ITEM_SOURCES,
  story: FE9_MAP_SET.story!,
  categories: ['Consumable', 'Stat booster', 'Promotion item', 'Key', 'Held item', 'Treasure'],
  magic: new Set(),
  statNames: { hp: 'HP', str: 'Str', mag: 'Mag', skl: 'Skl', spd: 'Spd', lck: 'Lck', def: 'Def', res: 'Res', mov: 'Mov', con: 'Con' },
  rankLabel: () => '',
  shopName: 'the base',
  itemsMode: true,
}

/** Path of Radiance's items, read from the game's own item table. */
export function Fe9Items() {
  return <ChapterWeapons config={CONFIG} />
}
