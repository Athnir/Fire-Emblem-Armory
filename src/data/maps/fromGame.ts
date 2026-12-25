import type { ChapterMap, MapChange, MapObjective, SwitchWalls, Tile } from './types'
import { GAME_CHAPTERS } from './gameChapters'
import { GAME_TERRAIN } from './gameTerrain'
import { GAME_UNITS } from './gameUnits'

const OBJECTIVE_LABEL: Record<MapObjective['type'], string> = {
  seize: 'Seize point',
  defend: 'Defend point',
  escape: 'Escape point',
  arrive: 'Arrival point',
  burn: 'Supplies to burn',
}

/** The game's victory rule as a sentence, naming the boss where there's only one. */
function victory(rule: string, id: string): string {
  const bosses = [...new Set((GAME_UNITS[id]?.units ?? []).filter((u) => u.type === 'boss' && !u.generic).map((u) => u.name))]
  if (rule === 'Defeat the boss' && bosses.length === 1) return `Defeat ${bosses[0]}.`
  if (rule === 'Seize') return 'Seize the marked tile.'
  return `${rule}.`
}

function defeat(rule: string): string {
  const turns = rule.match(/(?:within|in) (\d+) turns/)
  return turns ? `Corrin dies, your army is routed, or ${turns[1]} turns pass.` : 'Corrin dies, or your army is routed.'
}

/**
 * A chapter built wholly from the game's own files: terrain, objective, chests and villages, Dragon
 * Veins, and (through the units pass in index.ts) every unit. `extra` adds what the files don't say,
 * like notes on who joins.
 */
export function gameMap(id: string, extra: Partial<ChapterMap> = {}): ChapterMap {
  const ch = GAME_CHAPTERS[id]
  const terrain = GAME_TERRAIN[id]
  const effect = ch.veinEffect
    ? ch.veinEffectNormal
      ? `${ch.veinEffect} (On Normal: ${ch.veinEffectNormal})`
      : ch.veinEffect
    : 'A Dragon Vein.'
  return {
    id,
    route: ch.route,
    chapter: ch.chapter,
    ...(ch.availableIn ? { availableIn: ch.availableIn } : {}),
    ...(ch.route === 'DLC' ? { heading: ch.prefix } : {}),
    title: ch.title,
    location: ch.location,
    width: terrain.width,
    height: terrain.height,
    grid: terrain.grid,
    ...(terrain.dark ? { dark: terrain.dark } : {}),
    ...(terrain.fills ? { fills: terrain.fills } : {}),
    ...(terrain.decor ? { decor: terrain.decor } : {}),
    ...(terrain.ruins ? { ruins: terrain.ruins } : {}),
    ...(terrain.wallLooks ? { wallLooks: terrain.wallLooks } : {}),
    terrainOverrides: terrain.terrain,
    victory: victory(ch.rule, id),
    defeat: defeat(ch.rule),
    objectives: Object.entries(ch.objectives).map(([type, tiles]) => ({
      type: type as MapObjective['type'],
      tiles,
      label: OBJECTIVE_LABEL[type as MapObjective['type']],
    })),
    units: [],
    starts: [],
    objects: ch.objects,
    changes: [
      ...terrain.veins.map((v) => ({
        id: `vein-${v.tile[0]}-${v.tile[1]}`,
        trigger: 'dragonVein' as const,
        tile: { default: v.tile },
        usableBy: 'Royals',
        effect,
        ...(v.patch.length ? { patch: v.patch } : {}),
        ...(v.flips !== undefined ? { flips: v.flips } : {}),
      })),
      // Traps the chapter script springs when one of your units stops in their zone (Birthright 10's and Revelation 11's spikes).
      ...(terrain.traps ?? []).map((t) => ({
        id: `trap-${t.zone.join('-')}`,
        trigger: 'trap' as const,
        tile: { default: [t.zone[0], t.zone[3]] as Tile },
        usableBy: 'Your units',
        effect: `Springs when one of your units stops in the outlined area: these tiles become ${[...new Set(t.patch.map((p) => terrain.terrain[p.becomes]?.name ?? p.becomes))].join(' / ')}.`,
        wide: true as const,
        zone: t.zone,
        patch: t.patch,
      })),
      ...darkLifts(id),
    ],
    ...(terrain.switchWalls ? { switchWalls: terrain.switchWalls } : {}),
    ...extra,
    notes: [
      ...(ch.amiibo ? [amiiboNote(ch.amiibo)] : []),
      ...(terrain.switchWalls ? [wallsNote(terrain.switchWalls)] : []),
      ...(terrain.movingBlocks ? [blocksNote(terrain.movingBlocks)] : []),
      ...(extra.notes ?? []),
    ],
  }
}

/** What lifts Revelation's darkness, a change for each trigger (the user, 2026-12-24: show just the section you're in, each door or tile
 * reached loading the next with its spawns): a door opened (Revelation 24) or a tile reached (Revelation 7), the darkness it lifts and
 * the groups its script places then. A door opens as it's previewed; the triggers of one lift preview together (`sameChange`). */
function darkLifts(id: string): MapChange[] {
  const terrain = GAME_TERRAIN[id]
  const units = GAME_UNITS[id]
  if (!terrain.darkLifts) return []
  const at = ([x, y]: Tile) => `(${x}, ${y})`
  const place = ([x1, y1, x2, y2]: [number, number, number, number]) =>
    x1 === x2 && y1 === y2 ? at([x1, y1]) : `the area at ${at([x1, y1])}–${at([x2, y2])}`
  const or = (xs: string[]) => (xs.length > 1 ? `${xs.slice(0, -1).join(', ')} or ${xs[xs.length - 1]}` : xs[0])
  const and = (xs: string[]) => (xs.length > 1 ? `${xs.slice(0, -1).join(', ')} and ${xs[xs.length - 1]}` : xs[0])
  return terrain.darkLifts.flatMap((lift) => {
    const waves = lift.groups.flatMap((g) => units?.waves.find((w) => w.group === g)?.label.replace(/^Group /, '') ?? [])
    const joins = lift.groups.flatMap((g) => units?.joins.filter((j) => j.group === g).map((j) => j.name) ?? [])
    const comes = [
      ...(waves.length ? [`Group${waves.length > 1 ? 's' : ''} ${and(waves)} appear${waves.length > 1 ? '' : 's'}`] : []),
      ...(joins.length ? [`${and(joins)} arrive${joins.length > 1 ? '' : 's'}`] : []),
    ]
    const brings = lift.groups.filter((g) => units?.waves.some((w) => w.group === g) || units?.joins.some((j) => j.group === g))
    const effect = lift.door
      ? `When ${lift.at.length > 1 ? `the door at ${or(lift.at.map(place))}` : 'this door'} is opened, the darkness beyond lifts`
      : `As soon as one of your units reaches ${or(lift.at.map(place))}, the darkness nearby lifts`
    const said = `${effect}${comes.length ? `, and ${and(comes)}` : ''}.`
    return lift.at.map((rect): MapChange => {
      // A tile of an area nearest the darkness it lifts marks it.
      const tiles: Tile[] = []
      for (let x = rect[0]; x <= rect[2]; x++) for (let y = rect[1]; y <= rect[3]; y++) tiles.push([x, y])
      const gap = (t: Tile) => Math.min(...lift.lifts.map(([x, y]) => Math.abs(x - t[0]) + Math.abs(y - t[1])))
      const tile = tiles.reduce((best, t) => (gap(t) < gap(best) ? t : best))
      const opened = lift.door ? terrain.spent?.find((s) => s.tile[0] === tile[0] && s.tile[1] === tile[1]) : undefined
      return {
        id: `dark-${tile[0]}-${tile[1]}`,
        trigger: 'event',
        tile: { default: tile },
        usableBy: '',
        effect: said,
        ...(opened ? { patch: [{ tile, becomes: opened.becomes }] } : {}),
        lifts: lift.lifts,
        ...(brings.length ? { brings } : {}),
      }
    })
  })
}

/** How an amiibo Hero Battle opens, from its hero's amiibo script (one talk a visit; checked in the game). */
function amiiboNote({ hero, talk }: { hero: string; talk: number }): string {
  const nth = ['first', 'second', 'third', 'fourth', 'fifth'][talk - 1] ?? `${talk}th`
  return `Opens through ${hero}'s amiibo: scanned in My Castle, ${hero} visits, and talking to ${hero} on the ${nth} visit puts this battle on the world map as a Hero Battle. Winning it recruits ${hero}.`
}

/** What the chapter script does with its stone blocks (Revelation 23's), from its turn handler: every player phase from turn 2 each
 * block moves to its other stop, and back the next turn (the flag it toggles). */
function blocksNote(blocks: [Tile, Tile][]): string {
  const at = ([x, y]: Tile) => `(${x}, ${y})`
  return (
    `From turn 2, at the start of every player phase, its ${blocks.length} stone blocks (two tiles by two, the floor pads) move to ` +
    `their other stop, and back the next turn: ${blocks.map(([a, b]) => `${at(a)} and ${at(b)}`).join(', ')} (each block's bottom ` +
    `left tile). The ground beside each stop is paved, as the game paves it.`
  )
}

/** What the chapter script does with its switching walls (Revelation 16's flame walls), in a sentence or two. */
function wallsNote(sw: SwitchWalls): string {
  const list = (ns: number[]) => `${ns.slice(0, -1).join(', ')} and ${ns[ns.length - 1]}`
  const words = ['no', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten']
  const turns = sw.turns.map((t) => `walls ${list(t.walls)} flip on every turn that divides by ${t.every}`)
  return (
    `The battle starts with one of ${words[sw.starts.length] ?? sw.starts.length} sets of walls down, picked at random. ` +
    `From turn ${Math.min(...sw.turns.map((t) => t.from))}, ` +
    `${turns.join(', and ')}. Each Dragon Vein flips its own wall, up or down, and stays usable: it can be used again every turn.`
  )
}
