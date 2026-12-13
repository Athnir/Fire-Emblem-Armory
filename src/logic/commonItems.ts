import type { ItemSource } from '../components/ChapterWeapons'

/** The common consumables and keys (the user's rule, 2026-12-09, every game): the Vulnerary, Elixir, Concoction, Door Key, Chest Key
 * (any number of uses), Torch (the item, never the staff), Antitoxin and Pure Water. On the Items tab they're listed only where a shop
 * or merchant sells them (a secret shop, a world map town's too), where they lie in a fixed place (a chest, a village or house, a hidden
 * spot or find) and where the story gives them (a scene's, a talk's or a reward's gift: the user, "gifts are good to keep"), never by
 * a drop, a foe's or a unit's items, or a chance (Awakening's event tiles); the maps still show every drop. */
const COMMON_ITEM = /^(vulnerary|elixir|concoction|door key|chest key|torch|antitoxin|pure water)( \((item|\d+ uses)\))?$/i
const FIXED_KINDS = ['shop', 'town-shop', 'bargain', 'merchant', 'village', 'house', 'chest', 'hidden', 'find', 'gift', 'event', 'talk',
  'renown', 'quest', 'reward']
const CHANCES = ['event-tile']

export const isCommonItem = (name: string) => COMMON_ITEM.test(name)

/** A source that's a shop, a fixed place or a gift, never a chance; a DLC's or the amiibo's the same as the game's. */
export const fixedPlace = (s: ItemSource) => {
  const kind = s.kind.replace(/^(dlc|amiibo)-/, '')
  return !s.random && !CHANCES.some((k) => kind.startsWith(k)) &&
    FIXED_KINDS.some((k) => kind === k || kind.startsWith(`${k}-`) || kind.startsWith(`${k}s`))
}
