import type { ChapterMap, HousePart, Tile } from '../data/maps/types'
import { tileKey } from './maps'

/**
 * How a painted house is drawn (`paintedHouses`: Engage's towns as the user painted them, 2026-11-28):
 * - `side`: all roof, two tiles wide at most and taller than it's wide: a town house turned side-on, its roof alone, the ridge front to
 *   back, as the app draws one;
 * - `roof`: all roof otherwise: a roof seen from above, its shingles joining tile to tile and edged where it ends;
 * - `front`: a house with walls or a door: its roof along its top, its walls, its front with the door where it was painted.
 */
export type HouseLook = 'side' | 'roof' | 'front'

/** A painted tile's place in its group: its look (a house's) and part, and which of its neighbours are the same group (the tiles past
 * the map's edge a house is carried over count). */
export interface PaintedPlace {
  look?: HouseLook
  part: HousePart
  up: boolean
  down: boolean
  left: boolean
  right: boolean
  /** The tile above or below is the same house's roof (a roof over the front deeper than a row runs on, no eave between). */
  roofAbove: boolean
  roofBelow: boolean
}

const LOOKS = new WeakMap<ChapterMap, Map<number, HouseLook>>()

/** Each painted house's look, by its tiles' parts and its size (a heap of crates or a stall has none). */
function looks(map: ChapterMap): Map<number, HouseLook> {
  const cached = LOOKS.get(map)
  if (cached) return cached
  const houses = new Map<number, { xs: number[]; ys: number[]; roof: boolean }>()
  for (const [k, [id, part]] of Object.entries(map.paintedHouses ?? {})) {
    if (part === 'box' || part === 'stall') continue
    const [x, y] = k.split(',').map(Number)
    const h = houses.get(id) ?? { xs: [], ys: [], roof: true }
    h.xs.push(x)
    h.ys.push(y)
    h.roof &&= part === 'roof'
    houses.set(id, h)
  }
  const out = new Map<number, HouseLook>()
  for (const [id, { xs, ys, roof }] of houses) {
    const w = Math.max(...xs) - Math.min(...xs) + 1
    const h = Math.max(...ys) - Math.min(...ys) + 1
    out.set(id, !roof ? 'front' : w <= 2 && h > w ? 'side' : 'roof')
  }
  LOOKS.set(map, out)
  return out
}

/** A painted tile's place in its house, or undefined where the user painted none. */
export function paintedPlace(map: ChapterMap, [x, y]: Tile): PaintedPlace | undefined {
  const paint = map.paintedHouses
  const own = paint?.[tileKey([x, y])]
  if (!paint || !own) return undefined
  const [id, part] = own
  const at = (dx: number, dy: number) => paint[tileKey([x + dx, y + dy])]
  const same = (dx: number, dy: number) => at(dx, dy)?.[0] === id
  return {
    look: looks(map).get(id),
    part,
    up: same(0, 1),
    down: same(0, -1),
    left: same(-1, 0),
    right: same(1, 0),
    roofAbove: same(0, 1) && at(0, 1)![1] === 'roof',
    roofBelow: same(0, -1) && at(0, -1)![1] === 'roof',
  }
}
