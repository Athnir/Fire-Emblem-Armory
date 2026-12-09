import type { ItemSource } from '../components/ChapterWeapons'

/** The common consumables and keys (the user's rule, 2026-12-09, every game): the Vulnerary, Elixir, Concoction, Door Key, Chest Key
 * (any number of uses), Torch (the item, never the staff), Antitoxin and Pure Water. On the Items tab they're listed only where a shop
 * sells them (a secret shop, a world map town's too) or where they lie in a fixed place (a chest, a village or house, a hidden spot),
 * never by a drop, a foe's or a unit's items, or a chance; the maps still show every drop. */
const COMMON_ITEM = /^(vulnerary|elixir|concoction|door key|chest key|torch|antitoxin|pure water)( \((item|\d+ uses)\))?$/i
const FIXED_KINDS = ['shop', 'town-shop', 'bargain', 'village', 'house', 'chest', 'hidden']

export const isCommonItem = (name: string) => COMMON_ITEM.test(name)

/** A source that's a shop or a fixed place, never a chance. */
export const fixedPlace = (s: ItemSource) =>
  !s.random && FIXED_KINDS.some((k) => s.kind === k || s.kind.startsWith(`${k}-`) || s.kind.startsWith(`${k}s`))
