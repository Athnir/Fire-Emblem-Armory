import type { ItemSource } from '../components/ChapterWeapons'
import { ALL_MAPS, mapLabel } from '../data/maps'
import type { StoryOrder } from '../data/maps/mapSet'
import type { ChapterMap } from '../data/maps/types'
import { FATES_PROGRESS, LOTTERY_CHAPTERS, LOTTERY_RANK_LEVELS } from '../data/weapons/fatesCastle'
import { FATES_ITEMS } from '../data/weapons/fatesItems'
import type { FatesItem } from '../data/weapons/fatesItems'
import { FATES_BUILDING_CHAPTERS, FATES_SHOPS } from '../data/weapons/fatesShops'
import { RANK_REWARDS } from '../data/weapons/rankRewards'
import { allyGiftVillages, itemSources, kitSources } from './itemSources'
import type { ItemSource as MapLine } from './itemSources'
import { storyOrder } from './spoiler'

type StoryRoute = 'Birthright' | 'Conquest' | 'Revelation'
const ROUTES: StoryRoute[] = ['Birthright', 'Conquest', 'Revelation']
const PREFIX: Record<StoryRoute, string> = { Birthright: 'fe14b', Conquest: 'fe14c', Revelation: 'fe14r' }
/** The shops each route builds: the Hoshidan pair, the Nohrian pair, or (Revelation) both. */
const SHOPS: Record<StoryRoute, string[]> = {
  Birthright: ['Dawn Armory', 'Rod Store'],
  Conquest: ['Dusk Armory', 'Staff Store'],
  Revelation: ['Dawn Armory', 'Rod Store', 'Dusk Armory', 'Staff Store'],
}
/** The routes whose allies give from each pool, and the lotteries each route's Lottery Shop runs. */
const POOL_ROUTES: Record<'Hoshido' | 'Nohr', StoryRoute[]> = { Hoshido: ['Birthright', 'Revelation'], Nohr: ['Conquest', 'Revelation'] }
const LOTTERY_ROUTES: Record<'Dawn' | 'Dusk', StoryRoute[]> = { Dawn: ['Birthright', 'Revelation'], Dusk: ['Conquest', 'Revelation'] }
/** The chapter whose completion opens My Castle's shops, and with them its allies' gifts and rank rewards. */
const CASTLE_OPENS_AFTER = FATES_BUILDING_CHAPTERS['Dawn Armory'][0]

/** The map id of a story chapter on a route: the shared Chapters 1 to 5, then the route's own. */
const chapterId = (route: StoryRoute, chapter: number) => (chapter <= 5 ? `fe14-${chapter}` : `${PREFIX[route]}-${chapter}`)

/** Every Fates map, as the Items tab names them without the block: each route's chapters, the paralogues and the DLC maps. */
export const FATES_ALL_STORY: StoryOrder = storyOrder(
  ALL_MAPS.filter((m) => ['Shared', 'Birthright', 'Conquest', 'Revelation', 'Paralogue', 'DLC'].includes(m.route)),
  {
    name: mapLabel,
    short: (m) =>
      m.route === 'Paralogue' ? `Paralogue ${m.chapter}` : m.route === 'DLC' ? m.title : m.id.endsWith('-endgame') ? 'Endgame' : `Ch.${m.chapter}`,
  },
)

/** The story a line's chapter is in, as the Items tab groups them. */
export const fatesRouteName = (m: ChapterMap) =>
  m.route === 'Birthright' || m.route === 'Conquest' || m.route === 'Revelation' ? m.route : m.route === 'Paralogue' ? 'paralogues' : m.route === 'DLC' ? 'DLC' : undefined

const levelText = (levels: number[]) =>
  levels.length === 3 ? 'any level' : `level ${levels.length === 1 ? levels[0] : `${levels.slice(0, -1).join(', ')} or ${levels[levels.length - 1]}`}`

const SIDE_MAPS = new Set(ALL_MAPS.filter((m) => m.route === 'Paralogue' || m.route === 'DLC').map((m) => m.id))

/** A map line (a chest, a village, a drop, a script's gift, a unit's gear) as the Items tab's source: its kind by what it is. What
 * comes at a story chapter's end counts from the next chapter ('-later'); a side map's counts from the chapter that opens it anyway. */
function fromMap(s: MapLine): ItemSource {
  const later = s.arrives && !SIDE_MAPS.has(s.mapId) ? '-later' : ''
  const kind = s.how.startsWith('Chest')
    ? 'chest'
    : s.how.startsWith('Village')
      ? 'village'
      : s.how.startsWith('Dropped by')
        ? `drop${later}`
        : s.how.startsWith('Starts with') || s.how.startsWith('Carried by')
          ? `kit${later}`
          : s.how === "A chest's random prize"
            ? 'chest'
            : `gift${later}`
  return {
    mapId: s.mapId,
    kind: s.dlc ? `dlc-${kind}` : kind,
    text: s.how,
    ...(s.difficulties && { difficulties: s.difficulties }),
    ...(s.random && { random: true as const }),
  }
}

/** Where one item turns up, as the Items tab lists it. */
function sourcesOf(item: FatesItem): ItemSource[] {
  const out: ItemSource[] = []
  for (const route of ROUTES) {
    // A shop level that stocks it: from the chapter after the one whose completion opens the level, on the routes that build the shop.
    for (const e of FATES_SHOPS[item.name] ?? []) {
      if (!SHOPS[route].includes(e.shop)) continue
      e.stock.forEach((stock, i) => {
        if (stock === 0 || (i > 0 && e.stock[i - 1] === stock)) return
        out.push({
          mapId: chapterId(route, FATES_BUILDING_CHAPTERS[e.shop][i] + 1),
          kind: 'town-shop',
          text: `Sold at the ${e.shop} (level ${i + 1}: ${stock === null ? 'unlimited' : `${stock} in stock`})`,
          ...(stock !== null && { limited: stock }),
        })
      })
    }
    // My Castle's allies can hand it over once the highest chapter cleared reaches its gate in a pool the route draws from, and never
    // before the castle opens: a chance (whatever the pool has, at random).
    const gates = (Object.keys(item.allyGift) as ('Hoshido' | 'Nohr')[])
      .filter((pool) => POOL_ROUTES[pool].includes(route))
      .map((pool) => FATES_PROGRESS.findIndex((p) => p >= item.allyGift[pool]!))
      .filter((n) => n >= 0)
    if (gates.length) {
      out.push({ mapId: chapterId(route, Math.max(CASTLE_OPENS_AFTER, Math.min(...gates)) + 1), kind: 'castle-gift', text: 'Given by allies in My Castle', random: true })
    }
    // The Lottery Shop: a prize of its rank, from the chapter after its first level that draws that rank opens.
    for (const lottery of ['Dawn', 'Dusk'] as const) {
      const levels = item.lottery[lottery] ? LOTTERY_RANK_LEVELS[item.lottery[lottery]!] ?? [] : []
      if (!levels.length || !LOTTERY_ROUTES[lottery].includes(route)) continue
      out.push({
        mapId: chapterId(route, LOTTERY_CHAPTERS[levels[0] - 1] + 1),
        kind: 'lottery',
        text: `A prize in the Lottery Shop's ${lottery} Lottery at ${levelText(levels)}`,
        random: true,
      })
    }
    // My Castle's rank rewards: given once on reaching a Battle Points or Visit Points total, any time the castle is open (behind
    // their switch, as on the weapon page).
    for (const r of RANK_REWARDS) {
      for (const [track, name] of [['Battle Points', r.battle], ['Visit Points', r.visit]] as const) {
        if (name === item.name) out.push({ mapId: chapterId(route, CASTLE_OPENS_AFTER + 1), kind: 'reward', text: `My Castle's ${track} reward at ${r.points} points` })
      }
    }
    // A child who joins past their class's top level (story level 22, from Chapter 19) carries an Offspring Seal holding the levels
    // left over (0x3d44f0); using it promotes them with those levels.
    if (item.iid === 'IID_チャイルドプルフ') {
      out.push({ mapId: chapterId(route, 19), kind: 'kit', text: 'Carried by a child who joins from Chapter 19 on, holding the levels past their class\'s top' })
    }
  }
  out.push(...itemSources(item.name).map(fromMap), ...kitSources(item.name).map(fromMap))
  // A village that draws a random ally gift (Ballistician Blitz's) can give anything in the pools.
  if (Object.keys(item.allyGift).length) out.push(...allyGiftVillages().map(fromMap))
  return out
}

/** Every item's sources, by name. */
export const FATES_ITEM_SOURCES: Record<string, ItemSource[]> = Object.fromEntries(FATES_ITEMS.map((w) => [w.name, sourcesOf(w)]))
