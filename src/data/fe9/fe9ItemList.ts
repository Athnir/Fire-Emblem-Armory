import type { ItemSource } from '../../components/ChapterWeapons'
import { itemSourcesFor } from '../../logic/fe9ItemSources'
import { FE9_ITEM_LINES, FE9_ITEMS } from './fe9Items'
import { FE9_MAP_SET } from './fe9MapSet'

/** The story's maps (the trial maps keep nothing). */
const STORY_MAPS = FE9_MAP_SET.maps.filter((m) => m.route !== 'Trial')
const mapLines = itemSourcesFor({ ...FE9_MAP_SET, maps: STORY_MAPS })

/** A map line ('Chest at (2, 22)', 'Dropped by Ikanau') as the Items tab's source, by what it is. */
function fromMap(s: ReturnType<typeof mapLines>[number]): ItemSource | undefined {
  const later = s.arrives ? '-later' : ''
  const at = (kind: string, text: string): ItemSource => ({ mapId: s.mapId, kind, text, ...(s.difficulties && { difficulties: s.difficulties }) })
  if (s.how.startsWith('Chest at')) return at('chest', 'In a chest')
  if (s.how.startsWith('Village at')) return at('village', 'Given at a village')
  if (s.how.startsWith('Buried near')) return at('hidden', 'Buried in the sand')
  if (s.how.startsWith('Dropped by')) return at(`drop${later}`, s.how.replace(/ \(reinforcement\)$/, ''))
  return undefined
}

/** What a thief can take from a foe that nothing sells (the map's gem badge: an Energy Drop, a Coin), seen on the map. */
function steals(name: string): ItemSource[] {
  const out: ItemSource[] = []
  for (const m of STORY_MAPS) {
    const units = [...m.units.map((u) => [u, ''] as const), ...(m.reinforcements ?? []).flatMap((g) => g.units.map((u) => [u, '-later'] as const))]
    for (const [u, later] of units) {
      if (!u.steal?.includes(name)) continue
      const line: ItemSource = { mapId: m.id, kind: `foe${later}`, text: `Carried by ${u.name}, a foe: a thief can steal it` }
      if (u.difficulties) line.difficulties = u.difficulties
      if (!out.some((x) => x.mapId === line.mapId && x.text === line.text && x.kind === line.kind)) out.push(line)
    }
  }
  return out
}

/** Path of Radiance's items and where each turns up: the base shops, gifts and recruits' gear (generated), the maps' chests,
 * villages, buried items and drops, and what a thief can take. */
export const FE9_ITEM_SOURCES: Record<string, ItemSource[]> = Object.fromEntries(
  FE9_ITEMS.map((w) => [
    w.name,
    [...(FE9_ITEM_LINES[w.name] ?? []), ...mapLines(w.name).flatMap((s) => fromMap(s) ?? []), ...steals(w.name)],
  ]),
)
