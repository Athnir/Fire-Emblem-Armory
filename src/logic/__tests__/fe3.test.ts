import { describe, expect, it } from 'vitest'
import { FE3_ITEM_SOURCES } from '../../data/fe3/fe3ItemSources'
import { FE3_ITEMS } from '../../data/fe3/fe3Items'
import { FE3_LISTED } from '../../data/fe3/fe3Listed'
import { FE3_MAPS } from '../../data/fe3/fe3Maps'
import { FE3_STORY } from '../../data/fe3/fe3MapSet'
import { FE3_SUPPORTS } from '../../data/fe3/fe3Supports'
import { FE3_MOVE_CLASSES, FE3_TERRAIN } from '../../data/fe3/fe3Terrain'
import { FE3_WEAPONS } from '../../data/fe3/fe3Weapons'
import type { ChapterMap } from '../../data/maps/types'
import { atStart, rowCodes, wideBridgeSpans } from '../maps'
import { trueHit } from '../trueHit'

const map = (id: string) => FE3_MAPS.find((m) => m.id === id)!
const allUnits = (m: ChapterMap) => [...m.units, ...(m.reinforcements ?? []).flatMap((g) => g.units)]
const ids = [
  ...Array.from({ length: 19 }, (_, i) => `fe3-1-${i + 1}`),
  'fe3-1-endgame',
  ...Array.from({ length: 20 }, (_, i) => `fe3-2-${i + 1}`),
  'fe3-2-e1',
  'fe3-2-e2-1',
  'fe3-2-e2-2',
  'fe3-2-e2-3',
]

describe("Mystery of the Emblem's maps", () => {
  it('has both books, each map its own size', () => {
    expect(FE3_MAPS.map((m) => m.id)).toEqual(ids)
    for (const m of FE3_MAPS) {
      expect(m.grid.length, m.id).toBe(m.height)
      for (const row of m.grid) expect(row.length, m.id).toBe(m.width * 2)
    }
    // The cursor never reaches the stored map's outer ring ($83:D822 and on): Chapter 1 is stored 32 x 15, played 30 x 13.
    expect([map('fe3-1-1').width, map('fe3-1-1').height]).toEqual([30, 13])
  })

  it("gives every tile a terrain from the game's table, with a cost for every movement type", () => {
    const codes = new Set(FE3_MAPS.flatMap((m) => m.grid.flatMap(rowCodes)))
    for (const code of codes) {
      const info = FE3_TERRAIN[code]
      expect(info, code).toBeDefined()
      for (const mc of FE3_MOVE_CLASSES) expect(mc in info!.move, `${code} ${mc}`).toBe(true)
    }
    // Castle gates, thrones and forts heal 3 to 9 HP ($93:DF10); the rest of a castle doesn't.
    for (const code of ['ol', 'bc', 'bb'] as const) expect(FE3_TERRAIN[code]!.note, code).toContain('3 to 9 HP')
    expect(FE3_TERRAIN.ou!.note).toBeUndefined()
    expect(FE3_TERRAIN.tn!.move).toMatchObject({ 'Cavaliers & horsemen': null, 'Pegasus & dragon knights': null, Lord: 1 })
  })

  it('codes each tile by how the game treats it, and names it as the game does', () => {
    // Plains give 5 Avoid; the floors keep mounted units out, flying dragons aside (the two open floors, 34 and 35, are on no map).
    expect(FE3_TERRAIN.tv).toMatchObject({ name: 'Plain', avo: 5 })
    expect(FE3_TERRAIN.ta).toBeUndefined()
    for (const code of ['tn', 'by'] as const) {
      expect(FE3_TERRAIN[code]!.move, code).toMatchObject({ 'Cavaliers & horsemen': null, 'Pegasus & dragon knights': null, 'Flying dragons': 1 })
      expect(FE3_TERRAIN[code]!.note, code).toBe("No mounted units: pegasus and dragon knights can't enter either.")
    }
    expect(FE3_TERRAIN.by!.avo).toBe(30)
    // Rubble is rough ground every unit crosses, and houses are stood in (no looter goes for them).
    expect(FE3_TERRAIN.tm).toMatchObject({ name: 'Rubble', avo: 0, move: { Lord: 2, 'Pegasus & dragon knights': 1 } })
    expect(FE3_TERRAIN.ot).toMatchObject({ name: 'House', avo: 0 })
    expect(FE3_MAPS.some((m) => m.grid.some((row) => rowCodes(row).includes('wj')))).toBe(false)
    // The game's own names, from its terrain window: walls are "Blocked"; Chapter 8's mountains are Cliffs and its paths Corridors.
    expect(FE3_TERRAIN.w0!.name).toBe('Blocked')
    // Walls drawn as what they are: castle walls in each map's stone, a village's building over its entrance, a castle on open ground
    // whole round its gate (the user's call: scripts/build-fe3-maps.py's wall_kinds, scripts/fe3_art.py).
    const all = new Set(FE3_MAPS.flatMap((m) => m.grid.flatMap(rowCodes)))
    for (const c of ['w0', 'w2', 'ca', 'cb', 'cc'] as const) expect(all.has(c), c).toBe(true)
    expect(all.has('wa')).toBe(false)
    expect(rowCodes(map('fe3-1-1').grid[2]).slice(3, 6)).toEqual(['ca', 'cb', 'cc'])
    expect(FE3_TERRAIN.w2!.move).toEqual(FE3_TERRAIN.w0!.move)
    for (const m of FE3_MAPS) {
      const codes = new Set(m.grid.flatMap(rowCodes))
      for (const c of ['tv', 'tn', 'we'] as const) if (codes.has(c) && m.grid.flatMap(rowCodes).filter((x) => x === c).length >= 4)
        expect(m.fills?.[c], `${m.id} ${c}`).toMatch(/^#[0-9a-f]{6}$/)
    }
    // Drawn as the art shows them, with the stats of what the game calls them (the first three games' review, 2026-11-13): the black
    // beyond the Endgame's halls is the void, Book 2's lava cave's black peaks its rock, Chapter 6's dark halls another level of floor,
    // and bones lie in Chapter 11's desert; a kind with one tile takes its own colour (Chapter 10's lone path tile, not sand's tan).
    const at = (id: string, x: number, y: number) => rowCodes(map(id).grid[map(id).height - y])[x - 1]
    expect(at('fe3-2-e2-3', 2, 20)).toBe('wy')
    expect(at('fe3-2-e2-3', 2, 30)).toBe('w0')
    expect(FE3_TERRAIN.wy!.move).toEqual(FE3_TERRAIN.w0!.move)
    expect(map('fe3-2-12').grid.flatMap(rowCodes).includes('bu')).toBe(false)
    expect(at('fe3-2-12', 8, 27)).toBe('wt')
    expect(at('fe3-2-6', 9, 1)).toBe('ge')
    expect(at('fe3-2-6', 3, 3)).toBe('tn')
    expect(FE3_TERRAIN.ge!.move).toEqual(FE3_TERRAIN.tn!.move)
    expect(map('fe3-1-endgame').grid.flatMap(rowCodes).some((c) => c === 'ge' || c === 'wy')).toBe(false) // dark all over: no levels
    expect(map('fe3-2-11').decor).toMatchObject({ '2,12': 'bones', '1,11': 'bones' })
    expect(map('fe3-2-10').fills?.tl).toMatch(/^#[0-9a-f]{6}$/)
    expect(map('fe3-1-8').terrainOverrides).toMatchObject({ bm: { name: 'Cliff' }, tl: { name: 'Corridor' } })
    // Its paths as their art draws them: dirt, grass, the boards between Chapter 13's houses, Chapter 11's cobbled courtyard (the user's
    // second look); what's left of Chapter 13's paths the game mostly names Corridor.
    expect(map('fe3-1-13').terrainOverrides!.tl).toMatchObject({ name: 'Corridor / Path' })
    expect([at('fe3-1-13', 12, 11), at('fe3-1-13', 11, 10)]).toEqual(['gh', 'gh'])
    expect([at('fe3-1-9', 7, 14), at('fe3-1-9', 7, 15), at('fe3-1-9', 6, 14)]).toEqual(['tl', 'tl', 'gg'])
    expect(at('fe3-1-11', 13, 10)).toBe('gf')
    for (const code of ['gf', 'gg', 'gh'] as const) expect(FE3_TERRAIN[code]!.move).toEqual(FE3_TERRAIN.tl!.move)
    // A path's colour is its dirt's, not the grass along it.
    const [r, g, b] = [1, 3, 5].map((i) => parseInt(map('fe3-1-3').fills!.tl!.slice(i, i + 2), 16))
    expect(r).toBeGreaterThanOrEqual(g)
    expect(b).toBeLessThan(g)
    // Stairs the art draws on a floor or path; walls drawn as rock; a few darker cobbles among a floor are that floor.
    expect(map('fe3-1-8').decor?.['3,24']).toBe('stairs')
    expect([at('fe3-1-12', 26, 5), at('fe3-1-9', 19, 10)]).toEqual(['wt', 'wt'])
    expect([at('fe3-1-11', 7, 6), at('fe3-1-11', 8, 6)]).toEqual(['tn', 'tn'])
    expect(map('fe3-2-11').decor?.['19,10']).toBe('bones')
    expect(at('fe3-2-5', 2, 22)).toBe('w0') // the wall beside a village, not its building
    // Medeus stands on the Endgame's one Altar floor.
    expect(map('fe3-2-e2-3').terrainOverrides!.tn).toMatchObject({ name: 'Floor / Altar', tileNames: { Altar: [[16, 24]] } })
    // Chapter 8's pillars give Avo 30 and let mounted units by; the castle flanks of Book 2's Chapters 12 and 13 give Avo 30.
    expect(FE3_TERRAIN.b3).toMatchObject({ name: 'Pillar', avo: 30, move: { 'Cavaliers & horsemen': 2 } })
    expect(FE3_MAPS.filter((m) => m.grid.some((row) => rowCodes(row).includes('b3'))).map((m) => m.id)).toEqual(['fe3-1-8'])
    expect(FE3_TERRAIN.bv).toMatchObject({ name: 'Castle', avo: 30 })
    expect(FE3_TERRAIN.bv!.note).toBeUndefined()
    // The tunnels the thieves come out of: Avo 25.
    expect(FE3_TERRAIN.tp).toMatchObject({ name: 'Tunnel', avo: 25 })
    expect(FE3_MAPS.filter((m) => m.grid.some((row) => rowCodes(row).includes('tp'))).map((m) => m.id)).toEqual([
      'fe3-2-1', 'fe3-2-7', 'fe3-2-18', 'fe3-2-e1',
    ])
  })

  it('places every unit inside its map', () => {
    for (const m of FE3_MAPS) {
      for (const u of allUnits(m)) {
        const [x, y] = u.tile
        expect(x >= 1 && x <= m.width && y >= 1 && y <= m.height, `${m.id} ${u.name} ${u.tile}`).toBe(true)
      }
    }
  })

  it('starts each chapter with the foes the Fire Emblem Wiki lists', () => {
    // Each chapter page's Mystery of the Emblem roster ("Enemy Units"), reinforcements left out.
    const wiki: Record<string, number> = {
      'fe3-1-1': 14, 'fe3-1-2': 17, 'fe3-1-3': 15,
      // The page's headline figure says 14; its own roster lists 16 (Merach, two Iron Knights, Matthis and twelve more).
      'fe3-1-4': 16,
      'fe3-1-5': 21, 'fe3-1-6': 16, 'fe3-1-7': 20, 'fe3-1-8': 19, 'fe3-1-9': 19, 'fe3-1-10': 21,
      // Palla and Catria come in at the start only with Minerva in your army (the turn-0 script asks), as she is by then.
      'fe3-1-11': 22,
      'fe3-1-12': 17, 'fe3-1-13': 20, 'fe3-1-14': 19, 'fe3-1-15': 22, 'fe3-1-16': 23, 'fe3-1-17': 19, 'fe3-1-18': 22, 'fe3-1-19': 23,
      'fe3-1-endgame': 23, 'fe3-2-1': 15,
      // Headline 14; the roster lists 15 (Lumel, two Dracoknights, five Cavaliers, three Soldiers, two Hunters, Warren, a Thief).
      'fe3-2-2': 15,
      'fe3-2-3': 17, 'fe3-2-4': 27, 'fe3-2-5': 32, 'fe3-2-6': 20, 'fe3-2-7': 25,
      // Headline "24*"; the roster lists 21, Jeorge and Astram (who come only if they lived through Chapters 5 and 7) included.
      'fe3-2-8': 21,
      'fe3-2-9': 24, 'fe3-2-10': 24, 'fe3-2-11': 21, 'fe3-2-12': 16, 'fe3-2-13': 21, 'fe3-2-14': 17, 'fe3-2-15': 31, 'fe3-2-16': 32,
      'fe3-2-17': 30, 'fe3-2-18': 29, 'fe3-2-19': 31, 'fe3-2-20': 32, 'fe3-2-e1': 23, 'fe3-2-e2-1': 30, 'fe3-2-e2-2': 24,
      // The page counts Medeus and the four bishops (5) and puts the Earth Dragons under reinforcements; the chapter's own list
      // places five Earth Dragons as it loads.
      'fe3-2-e2-3': 10,
    }
    for (const m of FE3_MAPS) expect(m.units.length, m.id).toBe(wiki[m.id])
  })

  it("names the bosses the wiki's chapter list gives", () => {
    const bosses = (id: string) => map(id).units.filter((u) => u.type === 'boss').map((u) => u.name)
    // The patch's spellings: Marions is the wiki's Emereus, Kanaris its Kannival, Vorzen its Volzhin, Holstad its Hollstadt, Rumel its
    // Lumel, Rucke its Lykke, Guile its Gail, Toras its Torus, Dahl its Dall, Nerring its Nehring.
    const wiki: Record<string, string[]> = {
      'fe3-1-1': ['Gazzak'], 'fe3-1-2': ['Gomer'], 'fe3-1-3': ['Hyman'], 'fe3-1-4': ['Merach'], 'fe3-1-5': ['Marions'],
      'fe3-1-6': ['Harmein'], 'fe3-1-7': ['Kanaris'], 'fe3-1-8': ['Zharov'], 'fe3-1-9': ['Khozen'], 'fe3-1-10': ['Vorzen'],
      // Gharnef only passes through Chapter 12: its script takes him off on turn 4's enemy phase ($8C:B115), so he's a named foe there.
      'fe3-1-11': ['Jiol'], 'fe3-1-12': [], 'fe3-1-13': ['Holstad'], 'fe3-1-14': ['Morzas'],
      // The wiki calls Tiki the boss; she isn't on the game's boss list ($93:FEB5): she's a talk recruit.
      'fe3-1-15': [],
      'fe3-1-16': ['Camus'], 'fe3-1-17': ['Michalis'], 'fe3-1-18': ['Gharnef'], 'fe3-1-19': ['Xemcel'], 'fe3-1-endgame': ['Medeus'],
      'fe3-2-1': ['Lorenz'], 'fe3-2-2': ['Rumel'], 'fe3-2-3': ['Rucke'], 'fe3-2-4': ['Guile'], 'fe3-2-5': ['Toras'], 'fe3-2-6': ['Lang'],
      'fe3-2-7': ['Dahl'], 'fe3-2-8': ['Hardin'], 'fe3-2-9': ['Yodel'], 'fe3-2-10': ['Arlen'], 'fe3-2-11': [], 'fe3-2-12': [],
      'fe3-2-13': [], 'fe3-2-14': [], 'fe3-2-15': ['Eibel'], 'fe3-2-16': ['Willow'], 'fe3-2-17': ['Sheena'], 'fe3-2-18': [],
      'fe3-2-19': ['Nerring'], 'fe3-2-20': ['Hardin'], 'fe3-2-e1': [], 'fe3-2-e2-1': [], 'fe3-2-e2-2': ['Gharnef'],
      'fe3-2-e2-3': ['Medeus'],
    }
    for (const m of FE3_MAPS) expect(bosses(m.id), m.id).toEqual(wiki[m.id])
  })

  it('reads the objectives, recruits, starting tiles and openings', () => {
    for (const m of FE3_MAPS) {
      expect(m.defeat, m.id).toBe('Marth is defeated')
      expect(m.objectives.filter((o) => o.type === 'seize'), m.id).toHaveLength(1)
      expect(m.starts, m.id).toContainEqual(m.corrinStart)
    }
    expect(map('fe3-1-1').objectives[0]).toMatchObject({ tiles: [[5, 9]], label: 'Seize the castle with Marth' })
    expect(map('fe3-1-1').units.find((u) => u.name === 'Gazzak')).toMatchObject({ type: 'boss', carries: ['Iron Axe'] })
    // Chapter 1's opening walks Caeda in from the left while the camera scrolls 16 columns: she ends beside Marth.
    expect(map('fe3-1-1').forced?.find((f) => f.name === 'Caeda')?.tile).toEqual([26, 8])
    expect(map('fe3-1-4').units.find((u) => u.name === 'Matthis')?.talk).toBe('Recruit: talk with Lena')
    expect(map('fe3-1-4').objects).toContainEqual({
      type: 'village', tile: [22, 18], reward: '', note: 'Merric joins your army. Only Marth can visit it. Thief can raze it before you visit.',
    })
    expect(map('fe3-1-5').objects.filter((o) => o.type === 'chest')).toHaveLength(5)
    expect(map('fe3-2-e1').notes[0]).toContain('Binding Shield')
  })

  it("brings the spawn slots' reinforcements in when the scripts say, one group per arrival", () => {
    // Turn 14's event fills two slots alike: one group.
    const g = map('fe3-1-4').reinforcements!
    expect(g.map((x) => x.units.map((u) => u.name))).toEqual([['Pegasus Knight', 'Cavalier']])
    expect(g[0].when).toBe(
      "From turn 14's enemy phase, one on each tile at the start of each enemy phase while it is free, 16 on each in all; they stop " +
        'once Merach is defeated',
    )
    // Book 1's Chapter 8: turn 15 fills eight slots once each.
    expect(map('fe3-1-8').reinforcements!.map((x) => [x.when, x.units.length])).toEqual([
      ["From turn 15's enemy phase, one arrives on each tile at the start of the first enemy phase it is free", 8],
    ])
    // Slots with other odds are groups of their own (Book 1's Chapter 13).
    expect(map('fe3-1-13').reinforcements!.map((x) => (x.when as string).match(/\((\d+)% chance/)![1])).toEqual(['60', '70', '50', '80'])
    // An area event's groups show its area, held to the playable grid.
    for (const m of FE3_MAPS) {
      for (const x of m.reinforcements ?? []) {
        expect(/marked area/.test(x.when as string) === Boolean(x.areas?.length), `${m.id} ${x.id}`).toBe(true)
        for (const a of x.areas ?? []) {
          const [x1, y1, x2, y2] = a.rect
          expect(x1 >= 1 && y1 >= 1 && x2 <= m.width && y2 <= m.height && x1 <= x2 && y1 <= y2, `${m.id} ${x.id}`).toBe(true)
        }
      }
      // One group per arrival: no two groups share their time.
      const whens = (m.reinforcements ?? []).map((x) => x.when)
      expect(new Set(whens).size, m.id).toBe(whens.length)
    }
    expect(map('fe3-1-6').reinforcements![0].areas).toEqual([{ who: 'player', rect: [1, 1, 14, 8] }])
  })
})

describe("Mystery of the Emblem's map changes", () => {
  const at = (id: string, [x, y]: [number, number]) => {
    const m = map(id)
    return rowCodes(m.grid[m.height - y])[x - 1]
  }
  const change = (id: string, cid: string) => map(id).changes.find((c) => c.id === cid)!

  it("starts each map as its opening leaves it: no unit, starting tile or seize tile on a wall", () => {
    // Book 2's Chapter 20 opens by showing its whole castle (SHOW 0x10, $83:F204): before, nearly every tile was wall.
    for (const m of FE3_MAPS) {
      for (const u of m.units) expect(at(m.id, u.tile), `${m.id} ${u.name}`).not.toBe('wa')
      for (const s of m.starts) expect(at(m.id, s), `${m.id} start ${s}`).not.toBe('wa')
      for (const o of m.objectives) for (const t of o.tiles ?? []) expect(at(m.id, t), `${m.id} seize`).not.toBe('wa')
    }
    // The Endgame's Earth Dragons stand on altars no unit moves onto: the summoning sigil's code, its stats kept.
    expect(map('fe3-2-e2-3').units.filter((u) => u.name === 'Earth Dragon').every((u) => at('fe3-2-e2-3', u.tile) === 'oi')).toBe(true)
  })

  it('starts the closed rooms under their roofs, each opened by a door, a chest, an area or a turn', () => {
    expect(Object.values(FE3_TERRAIN.ws!.move).every((c) => c === null)).toBe(true)
    const roofed = FE3_MAPS.filter((m) => m.grid.flatMap(rowCodes).includes('ws')).map((m) => m.id)
    expect(roofed).toEqual(['fe3-1-15', 'fe3-2-6', 'fe3-2-14', 'fe3-2-16', 'fe3-2-17', 'fe3-2-20', 'fe3-2-e2-1'])
    for (const id of roofed) {
      const m = map(id)
      const opened = new Set(m.changes.flatMap((c) => c.patch!.map((p) => p.tile.join())))
      for (let y = 1; y <= m.height; y++) for (let x = 1; x <= m.width; x++) if (at(id, [x, y]) === 'ws') expect(opened.has(`${x},${y}`), `${id} ${x},${y}`).toBe(true)
    }
  })

  it("opens doors and lowers drawbridges for a Thief of either army or a key, and says what each script's change waits for", () => {
    for (const m of FE3_MAPS)
      for (const c of m.changes.filter((c) => c.id.startsWith('door-'))) expect(at(m.id, c.tile.default!), `${m.id} ${c.id}`).toBe('ob')
    expect(change('fe3-1-15', 'door-4-25').effect).toBe(
      'A door: a Thief of either army, or a unit holding a Door Key, opens it, and the closed room behind it opens.',
    )
    // Drawbridges (TILE_OBJECTS kind 6): their +8 metatile is a bridge; Book 2's Chapter 3 lowers its whole bridge (SHOW 0x14).
    expect(change('fe3-1-11', 'bridge-17-25').patch).toEqual([{ tile: [17, 25], becomes: 'tb' }])
    expect(change('fe3-2-3', 'bridge-14-7').patch).toHaveLength(9)
    // The Book 1 Endgame's doors start open and shut on set turns, unless a unit stands there.
    expect(change('fe3-1-endgame', 'turn-4-14').effect).toMatch(/^At the start of the enemy phase on turns 5, 6 and 7, this door shuts unless/)
    // Twin villages: visiting one closes the other.
    expect(change('fe3-1-13', 'visit-12-22').effect).toBe('Visiting this village closes the one at (9, 22).')
    // Book 2's Chapter 14: Marth stopping on three tiles lifts three rooms' roofs. Its opening sets flags 0 and 2 ($8C:B69D): Tiki's
    // room waits for 2, which only the (19, 24) event's branch for all twelve shards clears ($8B:850B), the throne room for 0, which
    // that event clears without them all ($8B:8537) and Tiki's room once 2 is ($8B:8590).
    expect(map('fe3-2-14').changes.map((c) => c.effect)).toEqual([
      'When Marth stops on (5, 22), once he has stopped on (19, 24) without all twelve shards in your army, or on (28, 22) after ' +
        'making the Starsphere at (19, 24), the closed room opens.',
      'When Marth stops on (19, 24), the closed room opens.',
      'When Marth stops on (28, 22), once he has made the Starsphere at (19, 24) (all twelve shards in your army), the closed room opens.',
    ])
  })
})

describe("Mystery of the Emblem's joins and gifts", () => {
  it("never shows a scene's cast as a unit: what an event loads and takes off again", () => {
    // Book 2's Chapter 1 brings Ogma and Catria on for a talk, Chapter 3 two Pallas, Chapter 14 Gotoh's scene ("Lena").
    expect(map('fe3-2-1').reinforcements!.flatMap((g) => g.units).some((u) => ['Ogma', 'Catria'].includes(u.name))).toBe(false)
    expect(map('fe3-2-3').reinforcements!.flatMap((g) => g.units).some((u) => u.name === 'Palla')).toBe(false)
    expect(map('fe3-2-14').joiners!.map((j) => j.name)).toEqual(['Tiki'])
    expect(FE3_ITEM_SOURCES['Bolganone'].some((s) => s.mapId === 'fe3-2-14')).toBe(false)
    expect(FE3_ITEM_SOURCES['Bolganone']).toContainEqual({ mapId: 'fe3-2-e2-3', kind: 'kit', text: 'Carried by Lena on joining' })
  })

  it("says what waits on the Starsphere in Book 2's Chapter 14, the shards' word the patch's own (their help text)", () => {
    // Tiki's event ($8B:8585) runs only once flag 2 is clear: no Starsphere, no Tiki (she has no other Book 2 record).
    expect(map('fe3-2-14').joiners![0].when).toBe(
      'As soon as Marth stops in the marked area, once he has made the Starsphere at (19, 24) (all twelve shards in your army)',
    )
    // The (19, 24) event takes the shards whether or not the army holds them all.
    expect(map('fe3-2-14').notes).toContain(
      'When Marth stops on (19, 24), he gets the Lightsphere, and the Starsphere if your army holds the Aquarius, Pisces, Aries, ' +
        'Taurus, Gemini, Cancer, Leo, Virgo, Libra, Scorpio, Sagittarius and Capricorn (the shards are taken either way).',
    )
  })

  it('counts what joins or is given during or after a battle from the next chapter, the last chapter from itself', () => {
    expect(FE3_ITEM_SOURCES['Parthia']).toContainEqual({ mapId: 'fe3-1-10', kind: 'event-later', text: 'Given at the end of the chapter to Marth' })
    expect(FE3_ITEM_SOURCES['Excalibur']).toContainEqual({ mapId: 'fe3-1-4', kind: 'kit-later', text: 'Carried by Merric on joining' })
    // A talk swaps in its own record ($87:87A9 keeps only the tile and HP): the foe the game shows as Navarre in Book 2's Chapter 6,
    // by Navarre's name and portrait ($89:A38D: 0x12, 0x12), is Samuel ($88:8B28: 0x70, 0x82); the map names him so, and says how the
    // game shows him.
    // Defeated instead, he drops what his item slots hold ($83:AE1B), so that copy comes either way.
    expect(FE3_ITEM_SOURCES['Aquarius']).toEqual([
      { mapId: 'fe3-2-6', kind: 'kit-later', text: 'Carried by Samuel on joining' },
      { mapId: 'fe3-2-6', kind: 'drop', text: 'Dropped by Samuel, if defeated instead of recruited' },
    ])
    expect(map('fe3-2-6').units.find((u) => u.name === 'Samuel')).toMatchObject({
      type: 'named', note: "Lv 5 Mercenary. Shown as Navarre, with Navarre's portrait, until the talk.", talk: 'Recruit: talk with Caeda or Ogma',
    })
    expect(map('fe3-2-6').units.some((u) => u.name === 'Navarre')).toBe(false)
    // Under the spoiler block the map is what the game shows at the start: Navarre, the note keeping who he looks like and his talk.
    expect(atStart(map('fe3-2-6')).units.find((u) => u.tile.join() === '5,24')).toMatchObject({
      name: 'Navarre', note: 'Lv 5 Mercenary.', talk: 'Recruit: talk with Caeda or Ogma',
    })
    // And the level it joins at, where the record's is another (the Final Chapter's two: no other talk's record differs).
    const at = (name: string) => map('fe3-2-e2-3').units.find((u) => u.name === name)!.note
    expect([at('Nyna'), at('Lena'), at('Maria')]).toEqual(['Lv 7 Bishop (F). Joins at Lv 3.', 'Lv 3 Bishop (F). Joins at Lv 7.', 'Lv 1 Bishop (F)'])
    // A foe who starts the talk itself (Book 1's Chapter 11: Catria and Palla talk to Marth) is the recruit, with its gear.
    expect(map('fe3-1-11').units.filter((u) => u.talk?.startsWith('Recruit: talks to Marth')).map((u) => u.name)).toEqual(['Catria', 'Palla'])
    expect(FE3_ITEM_SOURCES['Killer Sword']).toContainEqual({ mapId: 'fe3-1-11', kind: 'kit-later', text: 'Carried by Catria on joining' })
    // No one joins a book twice.
    const joins = new Map<string, Set<string>>()
    for (const lst of Object.values(FE3_ITEM_SOURCES))
      for (const s of lst) {
        const who = s.text.match(/^Carried by (.+) on joining$/)?.[1]
        if (who) joins.set(`${who} ${s.mapId.split('-')[1]}`, new Set([...(joins.get(`${who} ${s.mapId.split('-')[1]}`) ?? []), s.mapId]))
      }
    for (const [who, at] of joins) expect([...at], who).toHaveLength(1)
  })
})

describe("Mystery of the Emblem's conditions and leavers", () => {
  const unit = (id: string, name: string) => map(id).units.find((u) => u.name === name)!

  it("says what each placement, talk and village asks first, read from the scripts' checks and the condition lists", () => {
    // The opening places Catria and Palla only with Minerva in your army (IF_PRESENT), and their talks ask the same (condition 3).
    expect(unit('fe3-1-11', 'Catria')).toMatchObject({
      note: 'Lv 3 Pegasus Knight. Placed only with Minerva in your army. Comes to Marth to talk.',
      talk: 'Recruit: talks to Marth, with Minerva in your army',
    })
    // Minerva's talk waits for Maria to join (flag 4: set by the opening, cleared by Marth's talk with Maria).
    expect(unit('fe3-1-8', 'Minerva').talk).toBe('Recruit: talk with Marth, once Marth has talked to Maria')
    // Sheena's lasts until a death sets flag 18 (the Soldiers' and Archers' character events, and Samson's).
    expect(unit('fe3-2-17', 'Sheena').talk).toBe('Recruit: talk with Marth, until Samson or any Soldier or Archer is defeated')
    // Carried flags: who was recruited or fell in an earlier chapter, every setter since the last opening that cleared the flag. Book 2's
    // Chapter 6 places Rickard while flag 6 is clear ($8C:BBAE): Julian's talk in Chapter 5 sets it, and so does his fall (the program's
    // death flags, $83:BFD0).
    expect(unit('fe3-2-6', 'Rickard').note).toBe(
      "Lv 3 Thief. Placed only if Julian didn't recruit him in Chapter 5 and he wasn't defeated there. Doesn't move or attack.",
    )
    expect(unit('fe3-2-8', 'Jeorge').note).toMatch(/Placed only if Jeorge wasn't defeated in Chapter 5\.$/)
    // Astram's fall sets flag 17 in Book 2: Chapters 8 and 16 place him, and Chapter 9's turn 7 brings him, only while it's clear.
    expect(unit('fe3-2-8', 'Astram').note).toMatch(/^Lv 4 Hero\. Placed only if Astram wasn't defeated in Chapter 7\. /)
    expect(unit('fe3-2-16', 'Astram').note).toBe("Lv 5 Hero. Placed only if Astram wasn't defeated in Chapter 7, 8 or 9.")
    expect(map('fe3-2-9').reinforcements!.flatMap((g) => g.units).find((u) => u.name === 'Astram')!.note).toBe(
      "Lv 5 Hero. Comes only if Astram wasn't defeated in Chapter 7 or 8.",
    )
    // Roshea's sets 24, on which Book 2's Chapter 19's opening closes his village ($8C:BBC4).
    expect(map('fe3-2-19').objects).toContainEqual(expect.objectContaining({
      tile: [26, 3],
      note: "Roshea joins your army. Only Marth can visit it. The chapter's opening closes it if Roshea was defeated in Chapter 18. Thief " +
        'can raze it before you visit.',
    }))
    // Minerva's (19) adds nothing where the same check asks for her in your army (Catria and Palla above; Est's village, $8C:851C).
    expect(map('fe3-1-16').objects).toContainEqual(expect.objectContaining({
      tile: [13, 13], reward: 'Hammerne',
      note: 'Est joins your army if Minerva is in it. Only Marth can visit it. Thief can raze it before you visit.',
    }))
    // The deaths' flags settle every flag the openings wait on that no script sets.
    expect(FE3_MAPS.filter((m) => m.unconfirmed?.length).map((m) => m.id)).toEqual([])
    // Twin villages: each visit walls off the other ($8C:84B0, $8C:84C8, Blocked), so one of the two (and Book 2's Chapter 15's, on a
    // copy of the map: the Power Ring or the Dragon Shield).
    expect(map('fe3-1-13').objects.filter((o) => o.type === 'village').map((o) => ('note' in o ? o.note : ''))).toEqual([
      "Samson joins your army. Visiting it closes Arran's village at (9, 22): Arran or Samson, not both. Only Marth can visit it. Thief " +
        'can raze it before you visit.',
      "Arran joins your army. Visiting it closes Samson's village at (12, 22): Arran or Samson, not both. Only Marth can visit it. Thief " +
        'can raze it before you visit.',
    ])
    expect(map('fe3-2-15').objects.filter((o) => o.type === 'village').map((o) => ('note' in o ? o.note : ''))[0]).toMatch(
      /^Visiting it closes the village at \(9, 22\), which gives the Dragon Shield: the Power Ring or the Dragon Shield, not both\. /,
    )
    // The Starlight village: Marth's alone (its who byte), holding both spheres (condition 1).
    expect(map('fe3-1-17').objects).toContainEqual(expect.objectContaining({
      tile: [26, 25], reward: 'Starlight',
      note: 'Only Marth can visit it, holding the Lightsphere and Starsphere (it takes them). Thief can raze it before you visit.',
    }))
    expect(FE3_ITEM_SOURCES['Starlight']).toContainEqual({ mapId: 'fe3-1-17', kind: 'village', text: 'Given at a village for the Lightsphere and Starsphere' })
  })

  it('reads the Endgame from the seize records, and what the deaths hand out', () => {
    expect(map('fe3-2-e1').notes[0]).toBe(
      "Opens if your army holds the Binding Shield when Marth seizes the throne in Book 2's Chapter 20; without it, the game ends there.",
    )
    expect(map('fe3-2-20').notes).toContain(
      "Once Hardin is defeated, if your army holds the Lifesphere, Lightsphere, Starsphere, Geosphere and Darksphere, Marth gets the " +
        "Binding Shield (they're taken).",
    )
    // The last throne waits for Medeus (condition 18: flag 9, set by the opening, cleared by his death).
    expect(map('fe3-2-e2-3').objectives[0].label).toBe('Seize the throne with Marth, once Medeus is defeated')
    expect(map('fe3-2-e2-3').victory).toBe('Defeat Medeus, then seize throne')
  })

  it('says who leaves, and when; a boss a turn always takes off only passes through', () => {
    for (const name of ['Minerva', 'Palla', 'Catria', 'Est']) {
      expect(unit('fe3-1-6', name).note).toMatch(/Leaves at the start of the enemy phase on turn 2\. Advances on your army, never attacking\.$/)
    }
    expect(unit('fe3-1-12', 'Gharnef')).toMatchObject({ type: 'named', note: 'Lv 10 Bishop. Leaves at the start of the enemy phase on turn 4.' })
    // He can't be hurt without the Starlight (Imhullu) and leaves first: his Falchion drops only in Chapter 18.
    expect(FE3_ITEM_SOURCES['Falchion'].some((s) => s.mapId === 'fe3-1-12')).toBe(false)
    expect(unit('fe3-2-1', 'Lorenz')).toMatchObject({ type: 'boss', note: 'Lv 1 General. Leaves when Marth talks to him.' })
    expect(map('fe3-2-e2-3').units.filter((u) => u.name === 'Earth Dragon').every((u) => u.note!.endsWith('Leaves once Medeus is defeated.'))).toBe(true)
  })
})

describe("Mystery of the Emblem's foes' AI", () => {
  const units = (id: string, name: string) => allUnits(map(id)).filter((u) => u.name === name)
  const unit = (id: string, name: string) => units(id, name)[0]

  it('marks the looters, from their movement scripts, with the chests they empty and the exits they leave by', () => {
    // Movement script 0x15 and on: LOOT 1 (after one chest), go to (30, 18), leave script 26 (a walk off the map, REMOVE).
    const thieves = units('fe3-1-5', 'Thief')
    expect(thieves).toHaveLength(4)
    expect(thieves.every((u) => u.looter && u.note!.endsWith(
      'Goes for the chests, emptying what it reaches, until it has emptied one chest, then makes for (30, 18) and leaves the map, ' +
        'never attacking.',
    ) === (u.goesTo![0][1] === 18))).toBe(true)
    // Book 1's Chapter 8: its leave script 25 opens a door instead of taking it off.
    expect(unit('fe3-1-8', 'Thief').note).toBe(
      'Lv 7. Goes for the chests, emptying what it reaches, then makes for (19, 20) and opens the door at (19, 21), then makes for ' +
        '(18, 28) and leaves the map, never attacking.',
    )
    // The chests in Book 1's Chapter 15's closed rooms count: its thieves walk to the tiles that open them, then loot.
    expect(units('fe3-1-15', 'Thief').every((u) => u.looter && /^Lv \d+\. Heads for \(\d+, \d+\), then goes for the chests/.test(u.note!))).toBe(true)
    // A village names the looters on the map at the start: Book 1's Chapter 17's thief can raze the Starlight's village.
    expect(map('fe3-1-17').objects).toContainEqual(expect.objectContaining({
      tile: [26, 25], note: 'Only Marth can visit it, holding the Lightsphere and Starsphere (it takes them). Thief can raze it before you visit.',
    }))
    for (const m of FE3_MAPS) {
      for (const u of allUnits(m)) {
        expect('_ai' in u, `${m.id} ${u.name}`).toBe(false)
        for (const [x, y] of u.goesTo ?? []) expect(x >= 1 && x <= m.width && y >= 1 && y <= m.height, `${m.id} ${u.name}`).toBe(true)
      }
    }
  })

  it('says who leaves the map, who comes to talk, and who never attacks (decision script 0x02)', () => {
    // Pyrathi is the pirates' band, worn in the armies' shared face: a foe Pirate, by its class.
    const pirate = map('fe3-1-7').units.find((u) => u.name === 'Pirate' && u.goesTo)!
    expect(pirate).toMatchObject({ note: 'Lv 1. Makes for (30, 12) and leaves the map, never attacking.', goesTo: [[30, 12]] })
    expect(pirate.looter).toBeUndefined()
    expect(FE3_ITEM_SOURCES['Silver Axe']).toContainEqual({ mapId: 'fe3-1-7', kind: 'drop', text: 'Dropped by a foe Pirate' })
    // Decision scripts' 0x13: walk to that character and start the talk.
    expect(unit('fe3-1-5', 'Rickard').note).toBe('Lv 1 Thief. Comes to Marth to talk.')
    expect(unit('fe3-1-13', 'Xane').note).toMatch(/Comes to Marth to talk\.$/)
    expect(unit('fe3-2-4', 'Sirius').note).toBe('Lv 4 Paladin. Comes to Ogma to talk. Once Ogma is defeated, stops moving and attacking.')
    expect(unit('fe3-1-11', 'Catria').note).toMatch(/Comes to Marth to talk\.$/)
  })

  it('says what the events give the foes later (event command 0x18), with what sets it off', () => {
    expect(unit('fe3-2-7', 'Astram').note).toBe(
      'Lv 4 Hero. Doesn\'t move or attack. Once one of your units stops in the area from (1, 21) to (15, 30), advances on your army.',
    )
    expect(unit('fe3-1-8', 'Minerva').note).toBe(
      'Lv 1 Dragon Knight. Doesn\'t move or attack. Once Maria is defeated, advances on your army. Once Marth has talked to Maria, ' +
        'comes to Marth to talk.',
    )
    expect(unit('fe3-2-17', 'Sheena').note).toBe(
      "Lv 1 General. Doesn't move or attack. Once Samson or any Soldier or Archer is defeated, attacks what it can reach.",
    )
    // Book 2's Chapter 18: Marth's visit sends the Wolfguard off the map.
    expect(unit('fe3-2-18', 'Wolf').note).toMatch(/Once Marth visits the village at \(2, 7\), makes for \(12, 22\) and leaves the map, never attacking\.$/)
    expect(map('fe3-2-18').objects).toContainEqual(expect.objectContaining({
      tile: [2, 7],
      note: 'Wolf, Vyland, Sedgar and Roshea, with the Paladins and Horsemen, make for (12, 22) and leave the map, never attacking. ' +
        'Only Marth can visit it.',
    }))
  })

  it('reads a terrain goal from the tile under a roof, and names the nearest tile where one is nearest', () => {
    // The opening walks Gazzak out of his castle: his AI takes him back.
    expect(unit('fe3-1-1', 'Gazzak')).toMatchObject({ note: 'Lv 5 Pirate. Heads for the nearest castle tile, at (5, 9).', goesTo: [[5, 9]] })
    // Lang sits on his throne under his room's roof: no goal.
    expect(unit('fe3-2-6', 'Lang').note).toBe('Lv 10 General')
    expect(units('fe3-2-2', 'Dragon Knight').filter((u) => u.goesTo).map((u) => u.goesTo)).toEqual([[[23, 24]], [[8, 24]]])
  })
})

describe("Mystery of the Emblem's story under the spoiler block", () => {
  it("walks Book 1, then Book 2 and its final chapter's four maps, named as the status screen names them", () => {
    expect(FE3_STORY.maps.map((m) => m.id)).toEqual(ids)
    expect(FE3_STORY.name(map('fe3-1-5'))).toBe('Book 1, Chapter 5')
    expect(FE3_STORY.name(map('fe3-1-endgame'))).toBe('Book 1, Chapter 20')
    expect(FE3_STORY.name(map('fe3-2-e1'))).toBe('Book 2, Final Chapter (part 1)')
    expect(FE3_STORY.name(map('fe3-2-e2-2'))).toBe('Book 2, Final Chapter (part 3)')
    // Short names leave the book to the source's own line.
    expect(FE3_STORY.short(map('fe3-1-5'))).toBe('Ch.5')
    expect(FE3_STORY.short(map('fe3-2-e2-3'))).toBe('Final Ch. (part 4)')
  })

  it('places every source in a chapter of the story, and names no outside source', () => {
    const chapters = new Set(FE3_STORY.maps.map((m) => m.id))
    for (const [name, lst] of Object.entries(FE3_ITEM_SOURCES)) for (const s of lst) expect(chapters.has(s.mapId), `${name} ${s.mapId}`).toBe(true)
    const texts = [
      ...Object.values(FE3_ITEM_SOURCES).flat().map((s) => s.text),
      ...FE3_WEAPONS.flatMap((w) => [...(w.rules ?? []), w.effect ?? '']),
      ...FE3_MAPS.flatMap((m) => [
        ...m.notes, ...(m.unconfirmed ?? []), ...m.changes.map((c) => c.effect), ...m.objects.map((o) => ('note' in o ? o.note ?? '' : '')),
        ...allUnits(m).map((u) => `${u.note ?? ''} ${u.talk ?? ''}`),
      ]),
    ]
    expect(texts.filter((x) => /serenes|wiki|fireemblemwod|gamer guides/i.test(x))).toEqual([])
  })

  it('says nothing at the start about who comes later', () => {
    for (const m of FE3_MAPS) {
      const s = atStart(m)
      const texts = [...s.notes, ...(s.unconfirmed ?? []), ...s.changes.map((c) => c.effect), ...s.units.map((u) => `${u.note ?? ''} ${u.talk ?? ''}`)]
      expect(texts.filter((x) => /Group \d|arrives|reinforce/i.test(x)), m.id).toEqual([])
    }
  })
})

describe("Mystery of the Emblem's weapons, hit and supports", () => {
  const w = (name: string) => FE3_WEAPONS.find((x) => x.name === name)!

  it('reads the item table: numbers, locks, the classes each item is for, and the weapons the battle code treats apart', () => {
    expect(w('Iron Sword')).toMatchObject({ mt: 5, hit: 90, wt: 2, uses: 42, worth: 420, rank: '1' })
    expect(w('Rapier')).toMatchObject({ rank: 'Prf', effective: ['armour', 'cavalier'] })
    expect(w('Rapier').rules![0]).toBe('Marth and Phina only')
    expect(w('Lady Sword').rules![0]).toBe('Female Knights and Dancers only')
    expect(w('Levin Sword').rules![0]).toContain('Mt alone')
    expect(w('Falchion')).toMatchObject({ uses: null, effective: ['dragons-all'] })
    expect(w('Wyrmslayer').effective).toEqual(['dragons-most'])
    // Iote's Shield and the Lightsphere switch effectiveness off ($83:B364): said on them (the Items tab), not on the weapons.
    // A tome is Str + Mt against Res, with no terrain avoid; the Levin Sword's type has the tome bit, so it's magic too.
    expect(w('Fire').rules).toEqual(expect.arrayContaining(["Its attack is its wielder's Str plus its Mt",
      'Fought against Res, and terrain gives the foe no avoid against it', "Your unit can't hurt the Shadow Dragon with it"]))
    expect(w('Levin Sword')).toMatchObject({ magic: true })
    expect(w('Devil Sword').rules![0]).toBe("May turn on your unit wielding it: a (21 − Luck)% chance each strike (a foe's never does)")
  })

  it('lists the dragonstones with their breath, the ballistae, the broken weapons, and what a shop pays', () => {
    expect(w('Firestone')).toMatchObject({
      category: 'Dragonstone', mt: 12, hit: 80, wt: 20, range: '1-2', uses: 18, worth: 18000, effective: ['icedragon'],
    })
    // Two Manakete classes ($88:A4B1): the Firestone is Bantu's and Tiki's, the other stones Tiki's alone.
    expect(w('Icestone').rules![0]).toBe("Manaketes only: Tiki (Bantu's Manakete class can't use it)")
    expect(w('Firestone').rules!.slice(0, 3)).toEqual([
      'Manaketes only: Bantu and Tiki',
      'Turns a Manakete into a Fire Dragon for 5 turns plus a random 0 to half its Luck, its HP and max HP doubled (held at 52)',
      'Its dragon fights with Fire Breath',
    ])
    // The Divine Dragon fights with Ice Breath before chapter 21 ($93:D2DA), Mist Breath after.
    expect(w('Divinestone')).toMatchObject({ mt: 10, hit: 80, effective: ['firedragon'] })
    expect(w('Earthstone').rules).toContain('Dark Breath halves the attack of whoever fights its dragon')
    // Medeus's stones: the Earthstone he carries in Book 1 is foe-only; nothing in the game carries the Darkstone.
    expect(FE3_LISTED.find((x) => x.name === 'Earthstone')!.foeOnly).toBe(true)
    expect(FE3_LISTED.some((x) => x.name === 'Darkstone')).toBe(false)
    expect(FE3_LISTED.find((x) => x.name === 'Divinestone')!.foeOnly).toBeUndefined()
    // The ballistae: the Shooters' (who can't move), foe-only.
    for (const name of ['Thunderbolt', 'Arrowspate', 'Stonehoist', 'Hoistflamme', 'Pachyderm']) {
      expect(FE3_LISTED.find((x) => x.name === name), name).toMatchObject({ category: 'Ballista', range: '3-10', foeOnly: true })
    }
    // A sword, lance, bow or axe at 0 uses becomes its Broken one ($83:C054).
    expect(w('Broken Lance')).toMatchObject({ mt: 0, hit: 20, uses: null })
    expect(FE3_ITEM_SOURCES['Broken Lance']).toContainEqual({
      mapId: 'fe3-1-1', kind: 'broken', text: 'What a lance becomes when its uses run out',
    })
    // Aum's second record is its own entry, named the same on the maps (Endgame 2's second part's chest).
    expect(FE3_ITEM_SOURCES['Aum (5 uses)']).toEqual([{ mapId: 'fe3-2-e2-2', kind: 'chest', text: 'In a chest' }])
    // A shop pays half the value of the uses left in tens, rounded down ($87:9540).
    expect(w('Slim Lance')).toMatchObject({ worth: 450, sell: 220 })
    expect(w('Iron Sword').sell).toBeUndefined()
  })

  it('lists what turns up: drops included, foe-only only where nothing else gives it', () => {
    for (const x of FE3_LISTED) expect(FE3_ITEM_SOURCES[x.name]?.length, x.name).toBeGreaterThan(0)
    expect(FE3_ITEM_SOURCES.Falchion).toContainEqual({ mapId: 'fe3-1-18', kind: 'drop', text: 'Dropped by Gharnef' })
    expect(FE3_ITEM_SOURCES.Gradivus).toContainEqual({ mapId: 'fe3-2-20', kind: 'drop', text: 'Dropped by Hardin' })
    expect(FE3_LISTED.filter((x) => x.foeOnly).map((x) => x.name)).toEqual([
      'Thunderbolt', 'Arrowspate', 'Stonehoist', 'Hoistflamme', 'Pachyderm', 'Imhullu', 'Dulam', 'Meteor', 'Swarm', 'Earthstone',
    ])
    // Chapter 1's armory, as Serenes Forest's shop list has it.
    expect(map('fe3-1-1').objects.find((o) => o.type === 'shop')).toMatchObject({
      kind: 'Armory',
      stock: ['Iron Sword', 'Iron Lance', 'Javelin', 'Iron Bow', 'Iron Axe'],
    })
  })

  it('rolls hit with one scaled byte, a hit at or below the displayed hit', () => {
    expect(trueHit('1rn-byte', 0).trueHitBasisPoints).toBe(117)
    expect(trueHit('1rn-byte', 50).trueHitBasisPoints).toBe(5117)
    expect(trueHit('1rn-byte', 99).trueHitBasisPoints).toBe(10000)
    expect(trueHit('1rn-byte', 100).trueHitBasisPoints).toBe(10000)
  })

  it('gives supports +5 or +10 within 3 tiles, and the Geosphere +10; avoid is held at 100 and wraps at 128', () => {
    expect(FE3_SUPPORTS).toMatchObject({ reach: 3, bonuses: [5, 10], geosphere: 10, avoidCap: 100, wraps: 128 })
  })
})

describe("Mystery of the Emblem's maps, the user's notes (2026-11-22)", () => {
  const at = (m: ChapterMap, x: number, y: number) => rowCodes(m.grid[m.height - y])[x - 1]
  it("marks the Endgame's stairwells, the staircases' middles, and its cliffs as rock", () => {
    const end = map('fe3-1-endgame')
    for (const k of ['25,5', '26,6', '27,5', '26,4', '19,22', '13,22', '1,16']) expect(end.decor?.[k], k).toBe('downstairs')
    for (const [id, x, y] of [['fe3-1-15', 5, 4], ['fe3-1-18', 15, 12], ['fe3-2-10', 14, 3], ['fe3-2-16', 18, 6], ['fe3-2-e2-1', 16, 14]] as const)
      expect(map(id).decor?.[`${x},${y}`], id).toBe('stairs')
    for (let x = 19; x <= 28; x++) expect(at(map('fe3-1-9'), x, 1)).toBe('wt')
    expect(at(map('fe3-1-12'), 30, 4)).toBe('wt')
  })

  it("draws Book 2 Chapter 1's grey path as dirt, the green paths as grass, and Chapter 6's staircase on one floor", () => {
    expect(at(map('fe3-2-1'), 15, 7)).toBe('tl')
    expect(rowCodes(map('fe3-1-1').grid.join('')).filter((c) => c === 'gg').length).toBeGreaterThan(5)
    expect([at(map('fe3-2-6'), 15, 3), at(map('fe3-2-6'), 16, 3)]).toEqual(['tn', 'tn'])
  })
})

describe("Mystery of the Emblem's maps, the user's notes (2026-11-23)", () => {
  it('lays each bridge across the water along its sides, so a short bridge two tiles wide has its rails over the water', () => {
    expect(FE3_MAPS.every((m) => m.wideBridges)).toBe(true)
    // Book 2 Chapter 7: two tiles across the map's top row, water either side, land to the south: it runs north to south.
    expect(wideBridgeSpans(map('fe3-2-7')).get('13,30')).toBe('ns')
    // Book 2's Endgame (1): two tiles tall in a river running north to south: it runs east to west; the long one by it north to south.
    expect(wideBridgeSpans(map('fe3-2-e1')).get('26,10')).toBe('ew')
    expect(wideBridgeSpans(map('fe3-2-e1')).get('28,14')).toBe('ns')
    // Bridges joined in an L or a T (Book 1 Chapter 2's roads of bridges) go tile by tile.
    expect(wideBridgeSpans(map('fe3-1-2')).has('7,9')).toBe(false)
  })

  it("draws the great staircase's left edge as stairs, and the stone before Book 2 Chapter 14's throne as a stone table", () => {
    for (let y = 15; y <= 19; y++) for (let x = 13; x <= 19; x++) expect(map('fe3-2-e2-3').decor?.[`${x},${y}`], `${x},${y}`).toBe('stairs')
    expect(map('fe3-2-14').decor?.['5,27']).toBe('table')
  })
})

describe("Mystery of the Emblem, the audit's marks (2026-11-29)", () => {
  const sources = (name: string) => FE3_ITEM_SOURCES[name].map((s) => `${s.mapId} ${s.kind} ${s.text}`)
  const w = (name: string) => FE3_WEAPONS.find((x) => x.name === name)!

  it("counts the units a seize scene loads and keeps as joining: Book 2's Linde and Caeda ($8C:8685, $8C:8741)", () => {
    for (const name of ['Aura', 'Thunder', 'Resire']) expect(sources(name), name).toContain('fe3-2-2 kit-later Carried by Linde on joining')
    expect(sources('Killer Lance')).toContain('fe3-2-4 kit-later Carried by Caeda on joining')
  })

  it("brings Book 2 Chapter 7's Fire Dragon into the slot turn 3's Armor Knights fill, as a group of its own ($8B:8282)", () => {
    expect(sources('Firestone')).toContain('fe3-2-7 drop-later Dropped by a foe Fire Dragon, arriving mid-chapter')
    expect(map('fe3-2-7').reinforcements?.some((g) => g.units.some((u) => u.name === 'Fire Dragon'))).toBe(true)
  })

  it("gives nothing for Hardin with the Darksphere before the Lightsphere can be had (Book 2's Chapter 14)", () => {
    expect(sources('Gradivus')).toEqual(['fe3-1-16 drop Dropped by Camus', 'fe3-2-20 drop Dropped by Hardin'])
    const hardin = map('fe3-2-8').units.find((u) => u.name === 'Hardin')!
    expect(hardin.drops).toBeUndefined()
    expect(hardin.note).toMatch(/can't be defeated here\.$/)
  })

  it("lists a recruitable foe's item slots as dropped if it's defeated instead, with its drop badge ($83:AE1B)", () => {
    expect(sources('MagShield')).toContain('fe3-1-5 drop Dropped by Wendell, if defeated instead of recruited')
    expect(map('fe3-1-5').units.find((u) => u.name === 'Wendell')?.drops).toEqual(['MagShield'])
  })

  it("heals with Physic as Heal does, prices Again per use, and counts the supports by pair", () => {
    expect(w('Physic').effect).toBe("Restores 10 HP plus its user's Str to an ally at any distance.")
    expect(w('Broken Axe').rules![0]).toMatch(/^What an axe becomes/)
    expect(w('Again').sell).toBe(4990)
    expect(FE3_SUPPORTS).toMatchObject({ entries: 29, pairs: 21, oneWay: 13, unequal: 1 })
  })
})

describe("Mystery of the Emblem's Items tab (the user's call, 2026-12-06)", () => {
  const item = (name: string) => FE3_ITEMS.find((x) => x.name === name)!

  it('lists what using or holding each item does, read in the code, and something gives each one', () => {
    for (const x of FE3_ITEMS) expect(FE3_ITEM_SOURCES[x.name]?.length, x.name).toBeGreaterThan(0)
    expect(item('Vulnerary')).toMatchObject({ uses: 3, worth: 300, effect: 'Restores 10 HP.' })
    expect(item('Boots').effect).toBe('Raises Move by 4 for good, up to 12.')
    expect(item('Angelic Robe').effect).toContain('up to 52')
    expect(item('Bishop Ring').effect).toBe('Promotes a unit of Lv 10 or more: Cleric or Mage to Bishop.')
    expect(item('Knight Crest').effect).toContain('a Cavalier dismounted indoors too')
    expect(item('Chest Key').effect).toBe('Opens a chest its user stands on.')
    // The star shards' growths ($83:BDCC), Capricorn passed over, the Starsphere +30 to every growth.
    expect(item('Aries').effect).toBe("While held, its holder's growth rates change: Luck +40%.")
    expect(item('Cancer').effect).toBe("While held, its holder's growth rates change: Str -10%, Def +50%.")
    expect(item('Capricorn').effect).toContain('passes it over')
    expect(item('Starsphere').effect).toContain('30 higher')
    // Two records the patch calls Geosphere: Book 1's, used for an earthquake, and Book 2's orb.
    expect(item('Geosphere (3 uses)')).toMatchObject({ uses: 3, category: 'Consumable' })
    expect(item('Geosphere').category).toBe('Held item')
    expect(FE3_ITEM_SOURCES['Geosphere (3 uses)']).toEqual([{ mapId: 'fe3-1-15', kind: 'chest', text: 'In a chest' }])
    // Book 2's Chapter 14 gives the Lightsphere, and the Starsphere for the shards, from the next chapter.
    expect(FE3_ITEM_SOURCES['Starsphere']).toContainEqual({
      mapId: 'fe3-2-14', kind: 'event-later', text: 'Given when Marth stops on (19, 24), if your army holds all twelve shards',
    })
    // The story's items stay out.
    expect(FE3_ITEMS.some((x) => ['Binding Shield', 'Emblem'].includes(x.name))).toBe(false)
  })

  it("says what the Lightsphere and Iote's Shield do on them, not on the weapons they touch", () => {
    expect(item('Lightsphere').effect).toContain('no weapon is effective against its holder')
    expect(item("Iote's Shield").effect).toBe('While held, no weapon is effective against its holder.')
    for (const w of FE3_WEAPONS) expect((w.rules ?? []).join(' '), w.name).not.toMatch(/Lightsphere|Iote/)
  })
})
