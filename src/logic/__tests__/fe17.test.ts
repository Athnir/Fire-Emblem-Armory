import { describe, expect, it } from 'vitest'
import { FE17_ENGRAVE_COST_RATE, FE17_ENGRAVINGS } from '../../data/fe17/fe17Engrave'
import { FE17_ITEM_SOURCES } from '../../data/fe17/fe17ItemSources'
import { FE17_ITEMS } from '../../data/fe17/fe17Items'
import { FE17_LISTED } from '../../data/fe17/fe17Listed'
import { FE17_MAPS } from '../../data/fe17/fe17Maps'
import { FE17_MAP_SET, FE17_STORY } from '../../data/fe17/fe17MapSet'
import { FE17_REFINE, FE17_SMITHY_OPENS } from '../../data/fe17/fe17Refine'
import { FE17_SUPPORTS } from '../../data/fe17/fe17Supports'
import { FE17_MOVE_CLASSES, FE17_TERRAIN } from '../../data/fe17/fe17Terrain'
import type { ChapterMap, Difficulty, MapUnit } from '../../data/maps/types'
import { rowCodes, sameTile } from '../maps'
import { paintedPlace } from '../paintedHouses'
import { trueHit } from '../trueHit'

const map = (id: string) => FE17_MAPS.find((m) => m.id === id)!
const on = (u: MapUnit, d: Difficulty) => !u.difficulties || u.difficulties.includes(d)
const DIFFS: Difficulty[] = ['Normal', 'Hard', 'Maddening']
const foes = (m: ChapterMap, d: Difficulty) => m.units.filter((u) => u.type !== 'ally' && on(u, d))
const totals = (m: ChapterMap) => DIFFS.map((d) => foes(m, d).length)
const arriving = (m: ChapterMap) =>
  DIFFS.map((d) => (m.reinforcements ?? []).reduce((n, g) => n + g.units.filter((u) => on(u, d)).length, 0))
const whenOn = (g: { when?: string | Partial<Record<Difficulty, string>> }, d: Difficulty) =>
  typeof g.when === 'string' ? g.when : g.when?.[d]
/** How many times a group comes, read from its time: 'Turns 6, 12 and 13, player phase' 3, 'Every turn from 8 to 10' 3, once for a
 * time set off by an event; null for one that goes on. */
const comes = (when: string): number | null => {
  if (when.includes('; or ')) return null
  const span = (a: string, b: string, step = 1) => Math.floor((Number(b) - Number(a)) / step) + 1
  const steps: Record<string, number> = { turn: 1, 'other turn': 2, 'third turn': 3, 'fourth turn': 4 }
  let m = when.match(/^Turns? ([\d, and]+?)(?:, then every (turn|other turn|third turn|fourth turn) from (\d+) to (\d+))?, (?:player|enemy|ally|end)/)
  if (m) return m[1].match(/\d+/g)!.length + (m[2] ? span(m[3], m[4], steps[m[2]]) : 0)
  m = when.match(/^Every (turn|other turn|third turn|fourth turn) from (\d+) to (\d+), /)
  if (m) return span(m[2], m[3], steps[m[1]])
  if (/^When |^At the (start|end) of the \w+ (player|enemy|ally) phase (on an \w+ turn )?after /.test(when)) return 1
  return null
}
/** Every foe the groups bring, each group as many times as it comes. */
const arrivingAll = (m: ChapterMap) =>
  DIFFS.map((d) =>
    (m.reinforcements ?? []).reduce((n, g) => {
      const w = whenOn(g, d)
      return w ? n + g.units.filter((u) => on(u, d)).length * (comes(w) ?? NaN) : n
    }, 0),
  )

describe("Engage's story maps", () => {
  it('has the Prologue and Chapters 1 to 26, each grid its own size', () => {
    expect(FE17_MAPS.filter((m) => m.route === 'Story').map((m) => m.id)).toEqual(
      Array.from({ length: 27 }, (_, k) => `fe17-m${String(k).padStart(3, '0')}`),
    )
    for (const m of FE17_MAPS) {
      expect(m.grid.length, m.id).toBe(m.height)
      for (const row of m.grid) expect(row.length, m.id).toBe(m.width * 2)
    }
    // The grid's own window (its MapTerrain object): Chapter 4 is 23 by 20.
    expect([map('fe17-m004').width, map('fe17-m004').height]).toEqual([23, 20])
    expect(FE17_STORY.maps.map((m) => FE17_STORY.short(m)).slice(0, 3)).toEqual(['Prologue', 'Ch.1', 'Ch.2'])
  })

  it("gives every tile a terrain from the game's table, with a cost for every movement type", () => {
    const codes = new Set(FE17_MAPS.flatMap((m) => m.grid.flatMap(rowCodes)))
    for (const code of codes) {
      const info = FE17_TERRAIN[code]
      expect(info, code).toBeDefined()
      for (const c of FE17_MOVE_CLASSES) expect(info!.move[c], `${code} ${c}`).not.toBeUndefined()
    }
    // Woods and thickets: Avo +30, two moves on foot or horseback, one for fliers and dragons (terrain.xml).
    expect(FE17_TERRAIN.ba).toMatchObject({ avo: 30, move: { Infantry: 2, Cavalry: 2, Fliers: 1, Dragons: 1 } })
  })

  it("matches Fire Emblem Wiki's starting foes on every difficulty", () => {
    // [Normal, Hard, Maddening], each chapter page's enemy count (its Normal/Hard tab where it gives one for both).
    const wiki: Record<string, number[]> = {
      'fe17-m000': [1, 1, 1], 'fe17-m001': [3, 4, 5], 'fe17-m002': [3, 3, 3], 'fe17-m003': [12, 14, 14], 'fe17-m004': [14, 17, 18],
      'fe17-m005': [25, 25, 27], 'fe17-m006': [17, 19, 27], 'fe17-m007': [21, 21, 30], 'fe17-m008': [17, 19, 21],
      'fe17-m009': [27, 29, 30], 'fe17-m010': [21, 23, 27], 'fe17-m011': [22, 23, 28], 'fe17-m012': [12, 13, 13],
      'fe17-m013': [35, 36, 42], 'fe17-m014': [35, 35, 43], 'fe17-m015': [30, 35, 38], 'fe17-m016': [32, 34, 34],
      'fe17-m017': [35, 41, 45], 'fe17-m018': [32, 36, 41], 'fe17-m019': [28, 28, 36], 'fe17-m020': [28, 31, 39],
      'fe17-m021': [28, 28, 34], 'fe17-m022': [27, 32, 41], 'fe17-m023': [31, 36, 46], 'fe17-m024': [25, 25, 36],
      'fe17-m025': [48, 49, 53], 'fe17-m026': [11, 11, 11],
    }
    for (const [id, counts] of Object.entries(wiki)) expect(totals(map(id)), id).toEqual(counts)
    // Chapter 4's reinforcements as the wiki counts them: the Ruffian on turn 2, two Corrupted on turn 4 and two on turn 5, and three
    // more on turn 7 on Maddening.
    expect(arriving(map('fe17-m004'))).toEqual([5, 5, 8])
  })

  it("comes on every turn its script places it, matching the wiki's reinforcement totals", () => {
    // Each group as many times as it comes (Chapter 25's waves come on every turn of a span; the wiki counts each).
    const wiki: Record<string, number[]> = {
      'fe17-m002': [6, 6, 6], 'fe17-m008': [4, 10, 12], 'fe17-m012': [11, 13, 13], 'fe17-m024': [26, 30, 33],
      'fe17-m025': [28, 83, 123], 'fe17-s010': [18, 18, 27], 'fe17-s011': [36, 104, 112], 'fe17-e002': [10, 26, 26],
    }
    for (const [id, counts] of Object.entries(wiki)) expect(arrivingAll(map(id)), id).toEqual(counts)
    // Chapter 22's last wave comes every third turn from turn 13 until Alear has the rings back from all eleven emblems.
    expect(whenOn(map('fe17-m022').reinforcements!.at(-1)!, 'Normal')).toMatch(
      /^Every third turn from 13, player phase, until your units have talked to Sigurd, .* and Eirika$/,
    )
  })

  it('says what sets each group off: a defeat, a fight, a unit reaching a tile, an AI starting', () => {
    const groups = (id: string) => map(id).reinforcements!.map((g) => whenOn(g, 'Normal'))
    // Chapter 21: a Corrupted Wyrm after each of Zephia and Griss falls; Zephia's and Veyle's own calls once they start to move.
    expect(groups('fe17-m021')).toContain('At the start of the next player phase after Zephia is defeated')
    expect(groups('fe17-m021')).toContain('At the start of the next player phase after Veyle starts to move')
    // Chapter 9: Kagetsu's and Zelkov's men once each reaches his fort.
    expect(groups('fe17-m009')).toEqual([
      'At the start of the next player phase after Kagetsu reaches the fort at (16, 17)',
      'At the start of the next player phase after Zelkov reaches the fort at (16, 3)',
    ])
    // Chapter 5's countdown starts with a fight with the fourth platoon or the wall by the throne broken.
    expect(groups('fe17-m005')[0]).toMatch(/^At the start of the second player phase after one of your units fights .*, or the rickety wall at \(7, 21\) is broken$/)
    // Nothing is left as "After an event in the chapter".
    for (const m of FE17_MAPS)
      for (const g of [...(m.reinforcements ?? []), ...(m.joiners ?? [])])
        for (const d of DIFFS) expect(whenOn(g, d) ?? '', m.id).not.toMatch(/an event in the chapter/)
  })

  it('starts with its doors, breakable walls and roofs in place, each previewed open', () => {
    const at = (m: ChapterMap, [x, y]: [number, number]) => rowCodes(m.grid[m.height - y])[x - 1]
    // Chapter 5: a rickety wall (20 HP) over the stairs by the throne, a door (30 HP) on the treasury (the terrain's layers).
    const m5 = map('fe17-m005')
    expect(at(m5, [7, 21])).toBe('wz')
    expect(at(m5, [13, 12])).toBe('ob')
    const wall = m5.changes.find((c) => sameTile(c.tile.default!, [7, 21]))!
    expect(wall.effect).toBe('A rickety wall with 20 HP: attack it down and it opens.')
    expect(new Set(wall.patch!.map((p) => p.becomes))).toEqual(new Set(['tc']))
    expect(m5.changes.find((c) => sameTile(c.tile.default!, [13, 12]))!.effect).toMatch(/^A door with 30 HP: .*a Thief opens it/)
    // Chapter 15: rooms closed under roofs until their doors open, miasma inside.
    const m15 = map('fe17-m015')
    const door = m15.changes.find((c) => sameTile(c.tile.default!, [8, 10]))!
    expect(door.effect).toMatch(/and the room behind it opens\.$/)
    expect(door.patch!.length).toBeGreaterThan(40)
    expect(door.patch!.some((p) => at(m15, p.tile) === 'ws' && p.becomes === 'eg')).toBe(true)
  })

  it('previews what the scripts change on the map, and when', () => {
    const shifts = (id: string) => map(id).changes.filter((c) => c.trigger === 'event')
    // Chapter 16's tide, in on turn 1 and every fourth turn from 4, out every fourth turn from 2.
    expect(shifts('fe17-m016')[0].effect).toBe(
      'Turn 1, then every fourth turn from 4, player phase: 287 tiles become shoal; every fourth turn from 2, player phase, they become beach again.',
    )
    // Chapter 22's ring pedestals clear as each set of emblems appears; Fell Xenologue 6's later islands sink on Hard and Maddening only.
    expect(shifts('fe17-m022')).toHaveLength(4)
    expect(shifts('fe17-e006').find((c) => c.effect.startsWith('Turn 8'))?.difficulties).toEqual(['Hard', 'Maddening'])
  })

  it('lays the maps\' lasting effects over their tiles, their numbers added to the tile\'s', () => {
    const codes = (id: string) => map(id).grid.flatMap(rowCodes)
    // Chapter 19's miasma, Chapter 17's flames, Chapter 24's fog (the terrain's overlaps).
    expect(codes('fe17-m019').filter((c) => c === 'eg').length).toBeGreaterThan(90)
    expect(codes('fe17-m017').filter((c) => c === 'ef').length).toBeGreaterThan(70)
    expect(codes('fe17-m024').filter((c) => c === 'ea').length).toBe(98)
    // Fog over woods: Avo 30 + 30 (App.BattleDetail.CalcAvoid adds the overlap's to the tile's); flames hurt by 10 HP.
    expect(FE17_TERRAIN.eb).toMatchObject({ avo: 60, move: { Infantry: 3, Fliers: 1 } })
    expect(FE17_TERRAIN.ef?.note).toBe('Takes 10 HP at the start of each turn (not fliers).')
    expect(FE17_TERRAIN.eg?.note).toBe('Def -20 for your units, +20 for foes.')
    // Terrain heals by HP: the heal tile's 10 is 10 HP.
    expect(FE17_TERRAIN.ha?.heal).toBe(10)
    expect(FE17_MAP_SET.healInHp).toBe(true)
  })

  it("marks looters from their AI (ai.xml's routines), and names a village's raiders", () => {
    // Chapter 14's thieves (its first two groups): each goes for a chest, then leaves by its exit (AI_MV_TreasureToEscape), never
    // attacking.
    const thieves = map('fe17-m014').reinforcements!.flatMap((g) => g.units).filter((u) => u.looter)
    expect(thieves.map((u) => u.note)).toContain(
      'Lv 12 Thief. Goes for the chest at (25, 27), empties it, then makes for (30, 23) and leaves the map, never attacking.',
    )
    expect(thieves.every((u) => u.goesTo?.length)).toBe(true)
    // Paralogue 1's two Barbarians each make for a village (AI_MI_Village), which names them.
    expect(map('fe17-s001').objects.filter((o) => o.type === 'village' && o.note === 'Barbarian can raze it before you visit.')).toHaveLength(2)
    // Chapter 4's Barbarian turns to the other village once its own is visited (the visit's AiSetSequence).
    expect(map('fe17-m004').reinforcements![0].units[0].note).toMatch(/When the village at \(15, 11\) is visited, it goes for the village at \(8, 5\)/)
  })

  it('places what the openings bring: Chapter 10 opens with nineteen of its foes', () => {
    expect(totals(map('fe17-m010'))[0]).toBe(21)
  })

  it('says who a talk recruits, and how else the unit joins: each talk played, its join read', () => {
    const unit = (id: string, name: string) => map(id).units.find((u) => u.name === name)!
    // A talk whose function has the one talked to join (UnitJoin); the bond scene's end joins Jade and Saphir anyway if they survive
    // (m009_kizuna's and m019_kizuna's Ending), and Seadall's talk binds Emblem Corrin to him (UnitCreateGodUnit).
    expect(unit('fe17-m009', 'Jade').talk).toBe('Recruit: talk with Alear or Diamant; she joins after the battle anyway if she survives')
    expect(unit('fe17-m015', 'Seadall').talk).toBe('Recruit: talk with Alear; he joins with Emblem Corrin')
    expect(unit('fe17-m018', 'Lindon').talk).toBe('Recruit: talk with Alear, Ivy or Hortensia')
    expect(unit('fe17-m019', 'Saphir').talk).toBe(
      'Recruit: talk with Alear, Diamant or Alcryst; she joins after the battle anyway if she survives',
    )
    // Paralogue 1's Jean comes on turn 1; Paralogue 2's Anna comes out of the chest, yours at once if Alear opens it (s002.lua).
    const joiner = (id: string, name: string) => map(id).joiners!.find((j) => j.name === name)!
    expect(joiner('fe17-s001', 'Jean').talk).toBe('Recruit: talk with Alear; he joins after the battle anyway if he survives')
    expect(joiner('fe17-s002', 'Anna').talk).toBe(
      'Recruit: talk with Alear; she joins at once if Alear opens the chest at (14, 4), and after the battle anyway if she survives',
    )
    // No one else on Engage's maps is a talk's recruit (Chapter 4's talks with Céline's retainers, Chapter 9's with Jade once she's
    // yours and Chapter 22's emblem talks recruit no one).
    const talked = new Set(FE17_MAPS.flatMap((m) => [...m.units, ...(m.joiners ?? [])].filter((u) => u.talk).map((u) => u.name)))
    expect([...talked].sort()).toEqual(['Anna', 'Jade', 'Jean', 'Lindon', 'Saphir', 'Seadall'])
  })

  it("gives a unit its person's items before its placement's, as the game creates it", () => {
    // App.Unit.CreateFromDispos: CreateImpl1 adds person.xml's Items, SetDispos the placement's (Jade's and Saphir's are empty).
    const unit = (id: string, name: string) => map(id).units.find((u) => u.name === name)!
    expect(unit('fe17-m009', 'Jade').carries).toEqual(['Steel Axe', 'Vulnerary'])
    expect(unit('fe17-m019', 'Saphir').carries).toEqual(['Brave Axe', 'Tomahawk', 'Elixir'])
    // The emblems Fell Xenologue 3's foes summon carry their own weapons.
    const marth = map('fe17-e003').reinforcements!.flatMap((g) => g.units).find((u) => u.name === 'Marth')!
    expect(marth.carries).toEqual(['Rapier (Marth, foes)', 'Mercurius (Marth, foes)', 'Falchion (Marth, foes)'])
  })

  it("outlines where a unit's escape wins the battle", () => {
    // An escape event whose function sets the win variable (勝利): Chapter 11's Alear, Chapter 15's Seadall. Seadall's wins only
    // once he has joined you (its condition holds after his talk); the escape by the way in does nothing.
    expect(map('fe17-m011').objectives).toEqual([{ type: 'escape', tiles: [[8, 2], [9, 2]], label: 'Escape' }])
    expect(map('fe17-m015').objectives).toEqual([
      { type: 'escape', tiles: [[24, 2], [25, 2]], label: 'Where Seadall escapes, once he has joined you' },
    ])
    expect(FE17_MAPS.filter((m) => m.objectives.length).map((m) => m.id)).toEqual(['fe17-m011', 'fe17-m015'])
    // An escape whose function sets the loss variable (敗北, App.MapSituation.IsGameOver) is named in the loss text, its tiles not
    // outlined (the user's call): Paralogue 15's "foe escapes" is the Barbarian carrying off the Pact Ring (s015.lua 指輪持ち逃げ).
    expect(map('fe17-s015').defeat).toBe('Alear is defeated or the Barbarian carrying the Pact Ring escapes.')
    expect(FE17_MAPS.filter((m) => / escapes\b/.test(m.defeat)).map((m) => m.id)).toEqual(['fe17-s015'])
  })
})

describe("Engage's maps as its battle scenes draw them", () => {
  // scripts/fe17_ground.py renders each scene from above (scripts/fe17_art.py) into data-raw/fe17-ground.json.
  const codes = (id: string) => map(id).grid.flatMap(rowCodes)
  it('gives every map its own colours, its skirmishes and trial maps too', () => {
    for (const m of FE17_MAPS) expect(m.fills, m.id).toBeDefined()
    expect(map('fe17-m004-sk').fills).toEqual(map('fe17-m004').fills)
  })

  it('draws floors, decks and piers apart from the plain, all working alike', () => {
    expect(codes('fe17-m014').filter((c) => c === 't1').length).toBeGreaterThan(400) // the palace's floors (床)
    expect(codes('fe17-m018').filter((c) => c === 't3').length).toBeGreaterThan(300) // the ships' decks (甲板)
    for (const c of ['t1', 't3'] as const) expect(FE17_TERRAIN[c]!.move, c).toEqual(FE17_TERRAIN.ta!.move)
    expect(map('fe17-m018').fills?.we).toBeDefined() // the sea, its colour blue
  })

  it("deepens the scenes' pale colours (no light or grading in them): no colour lighter than 0.8", () => {
    const lightness = (hex: string) => {
      const [r, g, b] = [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16) / 255)
      return (Math.max(r, g, b) + Math.min(r, g, b)) / 2
    }
    for (const m of FE17_MAPS) for (const [code, c] of Object.entries(m.fills ?? {})) expect(lightness(c!), `${m.id} ${code}`).toBeLessThanOrEqual(0.8)
  })
})

describe("Engage's paralogues", () => {
  it('lists the fifteen, each opening before the chapter after the one its world map spot names', () => {
    const side = FE17_MAPS.filter((m) => m.route === 'Paralogue' && m.id.startsWith('fe17-s'))
    expect(side.map((m) => m.id)).toEqual(Array.from({ length: 15 }, (_, k) => `fe17-s${String(k + 1).padStart(3, '0')}`))
    // Paralogue 1, Budding Talent, opens once Chapter 5 is cleared (chapter.xml): played before Chapter 6.
    expect(FE17_STORY.opensAt!('fe17-s001')).toBe(FE17_STORY.maps.findIndex((m) => m.id === 'fe17-m006'))
    expect(map('fe17-s001').title).toBe('Budding Talent')
  })

  it("matches Fire Emblem Wiki's starting foes (The Radiant Hero's page gives no count)", () => {
    const wiki: Record<string, number[]> = {
      'fe17-s001': [13, 15, 16], 'fe17-s002': [20, 21, 22], 'fe17-s003': [9, 9, 9], 'fe17-s004': [22, 22, 33],
      'fe17-s006': [27, 27, 29], 'fe17-s007': [18, 18, 22], 'fe17-s008': [31, 38, 47], 'fe17-s009': [31, 31, 36],
      'fe17-s010': [32, 37, 38], 'fe17-s011': [18, 20, 30], 'fe17-s012': [26, 34, 40], 'fe17-s013': [6, 7, 7],
      'fe17-s014': [30, 34, 39], 'fe17-s015': [15, 15, 19],
    }
    for (const [id, counts] of Object.entries(wiki)) expect(totals(map(id)), id).toEqual(counts)
    // Where the groups come once, their totals match too: The Crux of Fate's 4, 6 and 6, The Connector's 28, 28 and 37.
    expect(arriving(map('fe17-s007'))).toEqual([4, 6, 6])
    expect(arriving(map('fe17-s015'))).toEqual([28, 28, 37])
  })
})

describe("Engage's Divine Paralogues", () => {
  it("shows the lowest army level band, matching Fire Emblem Wiki's starting foes", () => {
    const wiki: Record<string, number[]> = {
      'fe17-g001': [34, 43, 38], 'fe17-g002': [31, 42, 36], 'fe17-g003': [24, 32, 27], 'fe17-g004': [29, 42, 37],
      'fe17-g005': [43, 57, 46], 'fe17-g006': [16, 22, 22],
    }
    for (const [id, counts] of Object.entries(wiki)) expect(totals(map(id)), id).toEqual(counts)
    // A foe's level is the army level (App.Unit.CreateDlcGodEnemy), and the map says how the game measures it (App.GmapUtil).
    expect(map('fe17-g001').units.every((u) => u.type === 'ally' || u.note?.startsWith('Lv: your army level'))).toBe(true)
    expect(map('fe17-g001').notes.some((x) => x.startsWith('Your army level is the average level of your 8 highest-level units'))).toBe(true)
    // The Ancestor's boss is Tiki, a person of her own (her asset is AID_Person_チキ, not a generic soldier's).
    expect(map('fe17-g001').units.find((u) => u.type === 'boss')?.name).toBe('Tiki')
    // A kind's name is never a named foe's: the Fabrications (the Phantom Wyverns' own label reads so too) and Corrupted Wyrms.
    const named = FE17_MAPS.flatMap((m) => [...m.units, ...(m.reinforcements ?? []).flatMap((g) => g.units)]).filter((u) => u.type === 'named')
    expect(named.filter((u) => /Fabrication|Phantom|Corrupted Wyrm|Wyvern|Wolf/.test(u.name))).toEqual([])
    // Soren's waves stop once one of your units enters an area (EventEntryArea 5, 12 to 16, 15), and the area is drawn; so is every
    // marked area a time names, in every map.
    const waves = map('fe17-g004').reinforcements!.filter((g) => String(g.when).includes('marked area'))
    expect(waves).toHaveLength(22)
    expect(waves.every((g) => JSON.stringify(g.areas) === JSON.stringify([{ who: 'player', rect: [6, 13, 17, 16] }]))).toBe(true)
    const marked = FE17_MAPS.flatMap((m) => m.reinforcements ?? []).filter((g) => JSON.stringify(g.when).includes('marked area'))
    expect(marked.filter((g) => !g.areas?.length)).toEqual([])
    // Each opens once Chapter 6 is cleared (the first, Fire Emblem Wiki; the rest after it).
    expect(FE17_STORY.opensAt!('fe17-g003')).toBe(FE17_STORY.maps.findIndex((m) => m.id === 'fe17-m007'))
  })
})

describe("Engage's Fell Xenologue", () => {
  it('is a story of its own, its six battles its chapters, opening with the Ancient Well (Chapter 6 cleared)', () => {
    expect(FE17_MAP_SET.routes!.list).toEqual(['Main story', 'Fell Xenologue'])
    expect(FE17_MAP_SET.routes!.maps('Fell Xenologue').map((m) => m.title)).toEqual([
      'Dragons from Afar', 'Seeds of Unrest', 'Path to War', 'Clash of Queens', 'The Fell Heir', 'Seven Bracelets',
    ])
    expect(FE17_MAP_SET.routes!.side('Fell Xenologue')).toEqual([])
    expect(FE17_STORY.opensAt!('fe17-e001')).toBe(FE17_STORY.maps.findIndex((m) => m.id === 'fe17-m007'))
  })

  it("matches Fire Emblem Wiki's starting foes", () => {
    const wiki: Record<string, number[]> = {
      'fe17-e001': [11, 18, 25], 'fe17-e002': [23, 35, 43], 'fe17-e003': [23, 34, 53], 'fe17-e004': [18, 23, 24],
      'fe17-e005': [32, 39, 52], 'fe17-e006': [44, 55, 62],
    }
    for (const [id, counts] of Object.entries(wiki)) expect(totals(map(id)), id).toEqual(counts)
    expect(arriving(map('fe17-e001'))).toEqual([2, 5, 6])
  })
})

describe("Engage's skirmishes", () => {
  it("gives each location with foes its skirmish, in a list of its own, on the location's terrain", () => {
    const main = FE17_MAP_SET.routes!.fourth!.maps('Main story')
    expect(FE17_MAP_SET.routes!.fourth!.label).toBe('Skirmishes')
    expect(main.length).toBe(41)
    expect(FE17_MAP_SET.routes!.fourth!.maps('Fell Xenologue').map((m) => m.title)[0]).toBe('Bracelet Altar')
    const florra = map('fe17-m004-sk')
    expect(florra.title).toBe('Florra Mill Town')
    expect([florra.width, florra.height]).toEqual([map('fe17-m004').width, map('fe17-m004').height])
    // Twenty foe slots the game fills, one of them the leader; ten deployment tiles (dispos m004e).
    expect(totals(florra)).toEqual([20, 20, 20])
    expect(florra.units.filter((u) => u.name === 'Random foe (leader)')).toHaveLength(1)
    expect(florra.starts).toHaveLength(10)
    // It appears once Chapter 4 is cleared.
    expect(FE17_STORY.opensAt!('fe17-m004-sk')).toBe(FE17_STORY.maps.findIndex((m) => m.id === 'fe17-m005'))
  })
})

describe("Engage's Tempest Trials", () => {
  it('gives each trial map a map per line-up, the six trials first and the shared final stage last', () => {
    const trials = FE17_MAP_SET.routes!.third!.maps('Main story')
    expect(FE17_MAP_SET.routes!.third!.label).toBe('Tempest Trials')
    expect(trials).toHaveLength(56)
    expect(trials[0].title).toBe('Verdant Plain, map 1, line-up 1')
    expect(trials.at(-1)!.title).toBe('Final stage, map 6, line-up 1')
    expect(FE17_MAP_SET.routes!.third!.maps('Fell Xenologue')).toEqual([])
    // The first four trials open once Chapter 11 is cleared (chapter.xml's やり込み UnlockCid), Vicious Volcano with Chapter 23.
    expect(FE17_STORY.opensAt!('fe17-c001-1-1')).toBe(FE17_STORY.maps.findIndex((m) => m.id === 'fe17-m012'))
    expect(FE17_STORY.opensAt!('fe17-c006-1-1')).toBe(FE17_STORY.maps.findIndex((m) => m.id === 'fe17-m024'))
  })
})

describe("Engage's weapons", () => {
  it("sells from the chapter after the one whose clearing opens the armory (Chapter 4), the stock staying as a town shop's", () => {
    const iron = FE17_ITEM_SOURCES['Iron Sword'].filter((s) => s.kind === 'town-shop')
    expect(iron.map((s) => s.mapId)).toEqual(['fe17-m005'])
    // A list added later holds from the later of its chapter and the shop's opening; a limited stock says so until an unlimited list.
    expect(FE17_ITEM_SOURCES['Silver Lance'].filter((s) => s.kind === 'town-shop').map((s) => [s.mapId, s.limited])).toEqual([
      ['fe17-m015', 1],
      ['fe17-m018', 2],
      ['fe17-m021', undefined],
    ])
  })

  it("gives the Somniel's donations, the Ancient Well's chances and the free and paid bonuses (hubinvestment.xml, item.xml 報酬)", () => {
    const at = (name: string) => FE17_ITEM_SOURCES[name].map((x) => [x.mapId, x.kind, x.text])
    expect(at('Wo Dao')).toContainEqual(['fe17-m008', 'gift', 'Given for donating to Brodia at the Bulletin Board, level 3 (15,000 gold in all)'])
    // Each row of the well's tier rolls its own chance (App.RewardData.CalcRewards), from the chapter after the well opens (Chapter 6).
    expect(at('Brave Sword')).toContainEqual([
      'fe17-m007',
      'random',
      'Sometimes given by the Ancient Well when items are thrown in (tier 5, items worth 20,000 or more; a 15% chance)',
    ])
    // The free update's bonus and the Order of Heroes set are counted; the Expansion Pass's bonuses say so, for its switch.
    expect(at('Steel Sword')).toContainEqual(['fe17-m004', 'gift', 'Update Bonus 1, taken at the Somniel'])
    expect(at('Fólkvangr')).toEqual([['fe17-m004', 'gift', 'From the free Order of Heroes Item Set, taken at the Somniel']])
    expect(at('Silver Lance')).toContainEqual(['fe17-m004', 'gift', 'Expansion Pass Bonus, taken at the Somniel (the Expansion Pass)'])
    expect(at('Mage Cannon').every((x) => x[2].includes('Expansion Pass'))).toBe(true)
  })

  it('reads effectiveness and its multiplier from the skill table', () => {
    expect(FE17_LISTED.find((w) => w.name === 'Armorslayer')?.effective).toEqual(['armour'])
    expect(FE17_LISTED.find((w) => w.name === 'Levin Sword')?.magic).toBe(true)
  })

  it('refines each weapon five levels at the smithy, from the chapter after it opens', () => {
    // The Iron Sword as Fire Emblem Wiki gives it: +1 Mt 7, +2 Hit 95, +3 Mt 9; each step's ore and gold its own (item.xml's refine table).
    const iron = FE17_LISTED.find((w) => w.name === 'Iron Sword')!
    expect(FE17_REFINE[iron.id].slice(0, 3).map((l) => [l.mt, l.hit])).toEqual([[7, 90], [7, 95], [9, 95]])
    expect(FE17_REFINE[iron.id][4]).toMatchObject({ iron: 200, steel: 15, silver: 1, gold: 1400 })
    expect(FE17_SMITHY_OPENS).toBe('fe17-m006')
  })

  it("gives each emblem's engage weapons from the chapter it joins, those past its bond cap once its paralogue lifts it", () => {
    const at = (name: string) => FE17_ITEM_SOURCES[name].map((x) => [x.mapId, x.kind, x.text])
    // Marth joins in Chapter 1's battle: his Rapier from Chapter 2; his Falchion (bond 15, past the cap at 10: LevelCap 11 is the first
    // locked level, App.GodBond.IsLevelCapNormal) with The Hero-King.
    expect(at('Rapier (Marth)')).toEqual([['fe17-m001', 'engage-later', 'Engage weapon of Marth at bond level 1']])
    expect(at('Falchion (Marth)')).toEqual([
      ['fe17-s014', 'engage', 'Engage weapon of Marth at bond level 15 (past bond level 10, where its bond stops until The Hero-King lifts the cap)'],
    ])
    // Emblem Alear has no unlock variable, so no cap (App.GodUnit.IsUnlockedLevelCap): its bond follows its wearer's support with
    // Alear (A is bond 20), and its Oligoludia is yours from the chapter after its ring is made (m022.lua's Ending).
    expect(at('Oligoludia (Alear)')).toEqual([['fe17-m022', 'engage-later', 'Engage weapon of Alear at bond level 20']])
    // Roy comes with Diamant in Chapter 8 (the Ally group's emblem); Tiki after her Divine Paralogue, a breath for each unit type.
    expect(at('Lancereaver (Roy)')[0].slice(0, 2)).toEqual(['fe17-m008', 'engage-later'])
    expect(at('Fire Breath (Tiki)')[0][2]).toBe('Engage weapon of Tiki at bond level 1, for Backup, Cavalry, Covert or Qi Adept units')
    // Every emblem's weapon is marked for the "Show emblem weapons" switch: the engage weapons, and the copies foes' emblems carry.
    const flagged = (name: string) => FE17_LISTED.find((w) => w.name === name) as (typeof FE17_LISTED)[number] & { emblem?: true }
    expect(flagged('Rapier (Marth)').emblem).toBe(true)
    expect(flagged('Mercurius (Marth, foes)').emblem).toBe(true)
    expect(flagged('Iron Sword').emblem).toBeUndefined()
    // An engage weapon is wielded only while engaged, and never sold.
    const rapier = FE17_LISTED.find((w) => w.name === 'Rapier (Marth)')!
    expect(rapier.rules?.[0]).toBe('An engage weapon: wielded only while engaged with its emblem')
    expect(rapier.worth).toBeNull()
  })

  it("gives Alear Libération after Chapter 2, and counts your own units' gear once, where each is first yours", () => {
    const at = (name: string) => FE17_ITEM_SOURCES[name].map((x) => [x.mapId, x.kind, x.text])
    // Chapter 2's bond scene (m002_kizuna's MapOpening: ItemGain): Libération is no foe's alone.
    expect(at('Libération')).toContainEqual(['fe17-m002', 'gift-later', 'Given to Alear after the battle'])
    expect(FE17_LISTED.find((w) => w.name === 'Libération')?.foeOnly).toBeUndefined()
    // Alear steps in on Chapter 1's first turn with an Iron Sword; Chapter 3's Firenese army joins on a later turn.
    expect(at('Iron Sword')).toContainEqual(['fe17-m001', 'kit', 'Carried by Alear'])
    expect(at('Iron Lance')).toContainEqual(['fe17-m003', 'kit-later', 'Carried by Alfred'])
    // A green unit that never joins (Fell Xenologue's Generals, Chapter 12's villagers) gives you nothing.
    const kits = Object.values(FE17_ITEM_SOURCES).flat().filter((s) => s.kind.startsWith('kit'))
    expect(kits.some((s) => /General|Halberdier|Villager|Sniper/.test(s.text))).toBe(false)
    // Chapter 12's villagers each give a thing if they survive; Fell Xenologue 6 hands Alear a Libération by difficulty.
    expect(at('Obstruct').find((x) => x[1] === 'gift-later')?.[2]).toMatch(/^Given after the battle if the Villager at \(\d+, \d+\) survives$/)
    expect(FE17_ITEM_SOURCES['Libération (upgraded, Normal)'].map((s) => [s.mapId, s.kind, s.difficulties])).toEqual([
      ['fe17-e006', 'gift', ['Normal']],
    ])
    // Nel and Rafal join at the Somniel once Fell Xenologue is cleared (hub_solanelcommon_p3's HubSolanelEvilEnd), Rafal by the
    // name its battles knew him by too (Nil: the same portrait, 049Il).
    expect(at('Fell Slaystone')).toEqual([
      ['fe17-e006', 'kit-later', 'Carried by Rafal (Nil), who joins at the Somniel once Fell Xenologue is cleared'],
      // Evolving one from Nel's stone, a side story's line, counts from the chapter Fell Xenologue opens before, behind the pass.
      ['fe17-m007', 'forge', 'Evolved from a Fell Magicstone at the smithy: 500 gold, 20 Iron (the Expansion Pass)'],
    ])
    expect(at('Fell Magicstone')).toEqual([
      ['fe17-e006', 'kit-later', 'Carried by Nel, who joins at the Somniel once Fell Xenologue is cleared'],
      ['fe17-m007', 'forge', 'Evolved from a Fell Weightstone at the smithy: 500 gold, 20 Iron (the Expansion Pass)'],
    ])
  })

  it('takes engravings on any weapon but a staff or a blast, each from the chapter its emblem is yours', () => {
    const w = (name: string) => FE17_LISTED.find((x) => x.name === name) as (typeof FE17_LISTED)[number] & { engrave?: true }
    expect(w('Iron Sword').engrave).toBe(true)
    expect(w('Heal').engrave).toBeUndefined()
    expect(FE17_ENGRAVE_COST_RATE).toBe(0.1)
    const marth = FE17_ENGRAVINGS.find((e) => e.emblem === 'Marth')!
    expect(marth).toMatchObject({ name: 'Beginnings', from: 'fe17-m002', mt: 1, wt: 0, hit: 10, crit: 10, avo: 5, ddg: 5 })
    // The house leaders share one ring, whose engraving is Edelgard's "Rivals" (Dimitri's and Claude's words have no text), from the
    // Somniel once Chapter 6 is cleared.
    expect(FE17_ENGRAVINGS.filter((e) => ['Edelgard', 'Dimitri', 'Claude'].includes(e.emblem)).map((e) => [e.name, e.from])).toEqual([
      ['Rivals', 'fe17-m007'],
    ])
    expect(FE17_ENGRAVINGS).toHaveLength(20)
  })

  it("rolls hit as Fates does (App.BattleMath.GetHitRatio10000)", () => {
    expect(trueHit('hybrid-fates', 75).trueHitBasisPoints).toBe(8500)
    expect(trueHit('hybrid-fates', 50).trueHitBasisPoints).toBe(5000)
  })
})

describe("Engage's supports", () => {
  it('gives each type its four levels from the support table', () => {
    expect(FE17_SUPPORTS.map((t) => t.type)).toEqual(['Default', 'Balanced', 'Hit', 'Crit', 'Avoid', 'Dodge'])
    for (const t of FE17_SUPPORTS) expect(t.levels.map((l) => l.level)).toEqual(['C', 'B', 'A', 'Ring'])
    // The Hit type at the ring: Hit +30, Avoid +5 (reliance.xml).
    expect(FE17_SUPPORTS.find((t) => t.type === 'Hit')!.levels[3]).toEqual({ level: 'Ring', hit: 30, crit: 0, avoid: 5, dodge: 0 })
  })
})

// The review of every map (2026-11-14): Engage's buildings as its scenes show them (scripts/fe17_buildings.py).
describe("Engage's buildings drawn as what its scenes stand there", () => {
  const codes = (id: string) => map(id).grid.flatMap(rowCodes)
  it('draws its windmills, yurts, houses and forts as themselves, each with the Edifice numbers', () => {
    expect(Object.values(map('fe17-m004').decor ?? {}).filter((d) => d === 'windmill')).toHaveLength(24) // six windmills
    expect(Object.values(map('fe17-s004').decor ?? {}).filter((d) => d === 'yurt')).toHaveLength(36) // six yurts
    expect(codes('fe17-m004').filter((c) => /^r[a-r]$/.test(c)).length).toBeGreaterThan(10) // two houses
    expect(codes('fe17-s009').filter((c) => /^c[a-i]$/.test(c))).toHaveLength(30) // two forts
    for (const c of ['ra', 'ca'] as const) expect(FE17_TERRAIN[c]!.move, c).toEqual(FE17_TERRAIN.oe!.move)
  })

  it('has the villages the user saw as ruins in ruins', () => {
    expect(map('fe17-c002-1-1').ruins?.length).toBeGreaterThan(10)
    expect(map('fe17-m004').ruins).toBeUndefined()
    // Chapter 6's houses and the Young Lion's village roofless, Serenity in Ruin's caved in, each drawn whole over its box (2026-11-27).
    const wrecks = (id: string, kind: string) => Object.values(map(id).decor ?? {}).filter((d) => d === kind).length
    expect(wrecks('fe17-m006', 'shell')).toBeGreaterThan(80)
    expect(wrecks('fe17-s012', 'shell')).toBe(9)
    expect(wrecks('fe17-m017', 'ruin-brown')).toBeGreaterThan(40)
    expect(map('fe17-m006').decorBoxes?.some(([x0, x1, y0, y1]) => [x0, x1, y0, y1].join() === '5,6,12,13')).toBe(true)
    // the Young Lion's temple its stone bricks, no ruins left
    expect(map('fe17-s012').ruins).toBeUndefined()
  })
  it("draws the review's notes of 2026-11-27 as the user saw them", () => {
    const decor = (id: string) => map(id).decor ?? {}
    const at = (id: string, x: number, y: number) => rowCodes(map(id).grid[map(id).height - y])[x - 1]
    // Floral Field 3's windmill the top edge cuts; the Vicious Volcano's lone peaks on the edge outcrops
    expect([decor('fe17-c002-3-1')['1,20'], decor('fe17-c002-3-1')['2,20']]).toEqual(['windmill', 'windmill'])
    expect([decor('fe17-c006-3-1')['3,1'], decor('fe17-c006-2-1')['7,1']]).toEqual(['outcrop', 'outcrop'])
    // the Desert Dunes' map 4's shacks, its house and the roof the edge cuts, its stalls
    for (const k of ['6,13', '7,11', '9,13', '1,5']) expect(decor('fe17-c005-4-1')[k], k).toBe('shack')
    // (the roof its edge cuts two tiles since the user painted the map, 2026-11-28, a stall under it)
    expect([at('fe17-c005-4-1', 10, 19), at('fe17-c005-4-1', 12, 19), at('fe17-c005-4-1', 11, 12)]).toEqual(['rh', 'rg', 'o5'])
    // Chapter 13's breakable squares shacks and its house at (22, 8)
    for (const k of ['3,16', '10,12', '9,10', '12,8']) expect(decor('fe17-m013')[k], k).toBe('shack')
    expect(at('fe17-m013', 23, 8)).toBe('rh')
    // Chapter 14's boulders light brown; the Kingdom of Might's low walls and breakable fences its walls
    expect(map('fe17-m014').outcropTint).toBe('#a98660')
    expect([map('fe17-m008').looksAs?.['7,16'], map('fe17-m008').looksAs?.['8,12']]).toEqual(['wa', 'wa'])
    // Queen Lumera's garden paths a checkerboard of slabs and grass
    expect([at('fe17-m002', 5, 10), at('fe17-m002', 4, 10), at('fe17-m002', 7, 3)]).toEqual(['gf', 'gg', 'gf'])
    // The Connector's pedestal an altar; the Caring Princess's rails its ship's wood
    expect(decor('fe17-s015')['15,11']).toBe('altar')
    expect(map('fe17-s013').railsInShipWood).toBe(true)
  })
  it("draws the review's notes of 2026-11-28 as the user saw them", () => {
    const at = (id: string, x: number, y: number) => rowCodes(map(id).grid[map(id).height - y])[x - 1]
    // the Floral Field's maps 2 and 3: their houses three by three Three Houses' destroyed houses, the one two wide at (1, 10) a house
    // three wide the left edge cuts (its second answers: "village 2x3 cut off village ruins"), map 2's windmill the bottom edge cuts its
    // top tiles ("(10, 1) (9, 1) top 2 tiles of windmill"); their second line-ups the same
    for (const id of ['fe17-c002-2-1', 'fe17-c002-2-2']) {
      expect(map(id).decorBoxes, id).toEqual([[0, 2, 10, 12], [9, 10, 0, 1], [13, 15, 10, 12], [17, 19, 16, 18]])
      expect([map(id).decor?.['9,1'], map(id).decor?.['10,1']], id).toEqual(['windmill', 'windmill'])
    }
    for (const id of ['fe17-c002-3-1', 'fe17-c002-3-2']) {
      expect([map(id).decor?.['16,2'], map(id).decor?.['1,11'], map(id).ruins], id).toEqual(['shell', 'shell', undefined])
      expect(map(id).decorBoxes, id).toContainEqual([0, 2, 10, 12])
    }
    // Queen Lumera's white stones set in its grass, its paths' slabs, the grass's numbers
    expect([at('fe17-m002', 10, 2), at('fe17-m002', 7, 8), at('fe17-m002', 7, 6), at('fe17-m002', 9, 2)]).toEqual(['gf', 'gf', 'gf', 'ta'])
    expect(FE17_TERRAIN.gf!.move).toEqual(FE17_TERRAIN.ta!.move)
    // its statues on its grass among the white stones ("(7, 7) (7, 9) on grass tiles")
    expect([map('fe17-m002').standOn?.['7,7'], map('fe17-m002').standOn?.['7,9']]).toEqual(['ta', 'ta'])
    // Chapter 13's (8, 1) and (9, 1) a market stall (its painted front no more: "these should be market tile")
    expect([at('fe17-m013', 8, 1), at('fe17-m013', 9, 1), map('fe17-m013').paintedHouses?.['8,1']?.[1]]).toEqual(['o5', 'o7', 'stall'])
    // the Ancestor's and the Brash General's low walls their walls' stone ("(10, 9) (26, 9) these sections are still not he correct
    // color", "(12, 17) brick walls should all be this (10, 23) color"); their skirmishes the same
    for (const [id, k] of [['fe17-g001', '10,9'], ['fe17-g001', '26,9'], ['fe17-g001-sk', '11,10'], ['fe17-g002', '12,17'], ['fe17-g002-sk', '12,17']])
      expect(map(id).looksAs?.[k], `${id} ${k}`).toBe('wa')
    // the Brash General's walls of every kind outside its temple, (1, 16) to (12, 24), its cave's rock, and the corners named rock
    const g002 = map('fe17-g002').looksAs ?? {}
    expect([g002['18,11'], g002['12,24'], g002['1,16'], g002['12,16'], g002['10,23']]).toEqual(['wt', 'wt', 'wt', undefined, undefined])
  })
  it('draws the houses the user painted as they painted them (2026-11-28), and the junk not a shack as crates', () => {
    const paint = (id: string, x: number, y: number) => map(id).paintedHouses?.[`${x},${y}`]
    const place = (id: string, x: number, y: number) => paintedPlace(map(id), [x, y])
    const at = (id: string, x: number, y: number) => rowCodes(map(id).grid[map(id).height - y])[x - 1]
    // Chapter 13: each door where it was painted, (13, 12) in the middle of its front, (8, 15) at its right end
    expect(place('fe17-m013', 13, 12)).toMatchObject({ look: 'front', part: 'door', left: true, right: true })
    expect(place('fe17-m013', 8, 15)).toMatchObject({ look: 'front', part: 'door', left: true, right: false })
    // two houses side by side, and a number painted in two places two houses
    expect(paint('fe17-m013', 6, 16)?.[0]).not.toBe(paint('fe17-m013', 7, 16)?.[0])
    expect(paint('fe17-m013', 13, 6)?.[0]).not.toBe(paint('fe17-m013', 10, 1)?.[0])
    // the market stalls along its bottom edge a roof the edge cuts, carried past it
    expect(paint('fe17-m013', 21, 0)?.[1]).toBe('roof')
    expect(place('fe17-m013', 21, 1)).toMatchObject({ look: 'roof', down: true, left: true, right: true })
    // the house at (22, 8) to (24, 9), its door at (23, 8) over its door mat (the user's note of 2026-11-27)
    expect([paint('fe17-m013', 23, 8)?.[1], paint('fe17-m013', 23, 9)?.[1], at('fe17-m013', 23, 8)]).toEqual(['door', 'roof', 'rh'])
    // all roof and taller than it's wide, side-on; its skirmish the same
    for (const id of ['fe17-m013', 'fe17-m013-sk']) expect(place(id, 1, 17)?.look, id).toBe('side')
    // Chapter 19's houses three tall: a roof row over two rows of walls, the door in the middle of the front; its skirmish the same
    for (const id of ['fe17-m019', 'fe17-m019-sk']) expect([10, 9, 8].map((y) => paint(id, 11, y)?.[1]), id).toEqual(['roof', 'wall', 'door'])
    // its crates and the obstacle the user painted as a house's roof are a house now, the Edifice's numbers, nothing drawn over them
    expect([at('fe17-m019', 12, 1), at('fe17-m019', 13, 1)].every((c) => /^r[a-r]$/.test(c))).toBe(true)
    expect(map('fe17-m019').decor?.['13,1']).toBeUndefined()
    expect(FE17_TERRAIN[at('fe17-m019', 12, 1) as keyof typeof FE17_TERRAIN]?.move).toEqual(FE17_TERRAIN.oe!.move)
    // the Desert Dunes' map 1: a door at the right end of its front at (6, 11), a front at the top edge its roof past it; the
    // second line-up the same
    for (const id of ['fe17-c005-1-1', 'fe17-c005-1-2']) {
      expect(place(id, 6, 11), id).toMatchObject({ look: 'front', part: 'door', left: true, right: false })
      expect(paint(id, 12, 18)?.[1], id).toBe('roof')
    }
    // junk one or two tiles long crates (its numbers and crack kept), the squares two by two still shacks
    for (const [id, k] of [['fe17-m013', '13,9'], ['fe17-m013', '7,9'], ['fe17-m013', '15,13'], ['fe17-c005-1-1', '1,6'], ['fe17-c005-4-1', '9,10']])
      expect(map(id).decor?.[k], `${id} ${k}`).toBe('crates')
    expect([map('fe17-m013').decor?.['3,16'], map('fe17-c005-1-1').decor?.['2,13']]).toEqual(['shack', 'shack'])
    expect(at('fe17-m013', 13, 9)).toBe('wz')
    // boxes and market stalls painted too (the second look): each heap its own group, a stall along its row
    expect(paint('fe17-m013', 13, 9)?.[1]).toBe('box')
    expect(paint('fe17-m013', 13, 9)?.[0]).toBe(paint('fe17-m013', 14, 9)?.[0])
    expect(paint('fe17-m013', 13, 9)?.[0]).not.toBe(paint('fe17-m013', 13, 11)?.[0])
    expect([paint('fe17-c005-1-1', 9, 15)?.[1], at('fe17-c005-1-1', 9, 15)]).toEqual(['stall', 'o8'])
    // the second look: market stalls on junk keep the junk's code (it can still be broken), a stall three wide along its row, boxes
    // over the Edifice, and the building tiles the user cleared its plain blocks, nothing over them
    expect([paint('fe17-m013', 2, 13)?.[1], at('fe17-m013', 2, 13), map('fe17-m013').decor?.['2,13']]).toEqual(['stall', 'wz', undefined])
    expect(place('fe17-m013', 2, 13)).toMatchObject({ part: 'stall', left: false, right: true })
    expect([7, 8, 9].map((x) => at('fe17-c005-1-1', x, 3))).toEqual(['o5', 'o6', 'o7'])
    expect([at('fe17-m019', 25, 21), map('fe17-m019').decor?.['25,21'], at('fe17-m013', 2, 2), map('fe17-m013').decor?.['2,2']])
      .toEqual(['oe', 'crates', 'oe', 'crates'])
    for (const [x, y] of [[25, 7], [26, 7], [10, 15], [10, 17]])
      expect([at('fe17-m019', x, y), map('fe17-m019').decor?.[`${x},${y}`], paint('fe17-m019', x, y)], `${x},${y}`).toEqual(['oe', undefined, undefined])
    // every crate and stall on a painted map is the paint's
    // the Desert Dunes' map 4 (painted after): the door of the house at (5, 17) on its right, the stalls at (12, 18) and (3, 15) to
    // (3, 16) a stall a row, the front under the house at (4, 12) a stall; its second line-up the same
    for (const id of ['fe17-c005-4-1', 'fe17-c005-4-2']) {
      expect(place(id, 6, 17), id).toMatchObject({ look: 'front', part: 'door', left: true, right: false })
      expect([at(id, 12, 18), at(id, 3, 15), at(id, 3, 16), at(id, 4, 11), at(id, 5, 11)], id).toEqual(['o8', 'o8', 'o8', 'o5', 'o7'])
    }
    // what the user painted stands on tiles no unit enters on foot: scenery on a tile units walk stays that tile (the user's call,
    // 2026-11-28, the Desert Dunes' map 2's box on sand: "leave it as sand")
    for (const m of FE17_MAPS)
      for (const k of Object.keys(m.paintedHouses ?? {})) {
        const [x, y] = k.split(',').map(Number)
        if (x < 1 || y < 1 || x > m.width || y > m.height) continue
        expect(FE17_TERRAIN[at(m.id, x, y) as keyof typeof FE17_TERRAIN]?.move?.Infantry ?? null, `${m.id} ${k}`).toBeNull()
      }
    for (const id of ['fe17-m013', 'fe17-m019', 'fe17-c005-1-1', 'fe17-c005-4-1']) {
      const m = map(id)
      for (const [k, v] of Object.entries(m.decor ?? {})) if (v === 'crates') expect(m.paintedHouses?.[k]?.[1], `${id} ${k}`).toBe('box')
      m.grid.forEach((row, i) => rowCodes(row).forEach((c, x) => {
        if (/^o[5-8]$/.test(c)) expect(m.paintedHouses?.[`${x + 1},${m.height - i}`]?.[1], `${id} ${x + 1},${m.height - i}`).toBe('stall')
      }))
    }
  })
})

// The review of every map (2026-11-15): Engage's water, walls and floors kept apart, its shacks, its ship and its dais.
describe("Engage's maps' kinds kept apart and drawn as their scenes show them", () => {
  const value = (c: string) => Math.max(...[1, 3, 5].map((i) => parseInt(c.slice(i, i + 2), 16))) / 255
  it('keeps water the app\'s blue unless its scene\'s is blue, and every wall a step darker than every floor', () => {
    // the Desert Dunes' sea, white in its unlit scene, is the game's deep blue in its lit render (scripts/fe17_render.py)
    const sea = map('fe17-c005-1-1').fills!.we!
    expect(parseInt(sea.slice(5, 7), 16)).toBeGreaterThan(Math.max(parseInt(sea.slice(1, 3), 16), parseInt(sea.slice(3, 5), 16)))
    expect(map('fe17-e006').fills?.we).toBeUndefined()
    for (const m of FE17_MAPS) {
      const f = m.fills ?? {}
      const floors = (['ta', 't1', 'tc', 'td', 'ga', 'gb', 't3', 't2'] as const).flatMap((c) => (f[c] ? [value(f[c]!)] : []))
      for (const w of ['wa', 'wb', 'wt'] as const) if (f[w] && floors.length) expect(value(f[w]!), `${m.id} ${w}`).toBeLessThanOrEqual(Math.min(...floors) - 0.09)
    }
    expect(map('fe17-m026').fills?.wd).toBe('#0b0b0e') // the Last Engage's sky, black round its island
  })
  it("draws the Desert Dunes' junk as shacks, the Caring Princess's dais as a small fort", () => {
    for (const id of ['fe17-c005-1-1', 'fe17-c005-2-1']) {
      const shacks = Object.entries(map(id).decor ?? {}).filter(([, d]) => d === 'shack')
      expect(shacks.length, id).toBeGreaterThanOrEqual(16)
    }
    const dais = map('fe17-s013').grid.flatMap((r) => r.match(/.{2}/g) ?? []).filter((c) => /^q[a-i]$/.test(c))
    expect(dais).toHaveLength(7)
    expect(FE17_TERRAIN.qa!.move).toEqual(FE17_TERRAIN.wa!.move)
  })
  it("draws the Sage Lord's fort whole round its gate", () => {
    const castle = map('fe17-s010').grid.flatMap((r) => r.match(/.{2}/g) ?? []).filter((c) => /^c[a-i]$/.test(c))
    expect(castle).toHaveLength(14)
  })
})

// The user's review (2026-11-26): Engage's tiles drawn as the game names them, by each map's own terrain ids.
describe("Engage's tiles drawn as the game names them", () => {
  const codes = (id: string) => map(id).grid.flatMap(rowCodes)
  const decor = (id: string) => map(id).decor ?? {}
  const count = (id: string, kind: string) => Object.values(decor(id)).filter((d) => d === kind).length
  const at = (id: string, x: number, y: number) => rowCodes(map(id).grid[map(id).height - y])[x - 1]
  it('draws its rocks and boulders as rock outcrops in their own colour, keeping the cliffs along the edge', () => {
    // the Four Hounds' bricks, every boulder and peak; Seashore Travels' boulders
    expect(count('fe17-m023', 'outcrop')).toBe(181)
    expect(map('fe17-m023').outcropTint).toBe(true)
    expect(count('fe17-m016', 'outcrop')).toBe(71)
    // A Clash of Forces: its six outcrops in the middle, not the snowy rims along its edges
    expect(count('fe17-m009', 'outcrop')).toBe(17)
    expect(decor('fe17-m009')['1,19']).toBeUndefined()
    // the Verdant Plain's lone peak among its grass, not the peaks at its corners
    expect([decor('fe17-c001-3-1')['8,11'], decor('fe17-c001-3-1')['1,16']]).toEqual(['outcrop', undefined])
    expect(['4,14', '8,8', '6,6', '8,5'].map((k) => decor('fe17-m001')[k])).toEqual(['outcrop', 'outcrop', 'outcrop', 'outcrop'])
  })
  it('draws the sky as the void, and its pillars, lights, statues, coffins and palisades over their tiles', () => {
    for (const id of ['fe17-c000-1-1', 'fe17-c000-6-1', 'fe17-g003', 'fe17-m003', 'fe17-m010'])
      expect(Object.values(map(id).wallLooks ?? {}), id).toContain('void')
    expect(map('fe17-g003').wallLooks?.['13,11']).toBe('void')
    // the Retaking the Castle's chamber: pillars and candelabras
    expect([decor('fe17-m005')['10,20'], decor('fe17-m005')['11,25']]).toEqual(['pillar', 'candle'])
    // the Kingless Castle's beacons braziers, lit or put out (Radiant Dawn's torch: the user, braziers are no candlesticks)
    expect([count('fe17-m020', 'brazier'), count('fe17-m020', 'brazierOut')]).toEqual([9, 4])
    expect(decor('fe17-m020')['5,19']).toBe('brazierOut')
    expect([decor('fe17-m002')['7,7'], decor('fe17-m002')['7,9']]).toEqual(['statue', 'statue'])
    expect([decor('fe17-s006')['6,21'], decor('fe17-s006')['4,21']]).toEqual(['coffin', 'pillar'])
    expect(decor('fe17-c003-1-1')['5,6']).toBe('palisade')
    expect(['24,23', '22,23', '21,20', '25,20'].map((k) => decor('fe17-s014')[k])).toEqual(['pillar', 'pillar', 'pillar', 'pillar'])
    expect(map('fe17-s014').ruins ?? []).not.toContain('22,23')
  })
  it('keeps its walls out of the void and makes every lone staircase stairs going down', () => {
    // the Final Guardian's walls a dark stone, what lies beyond them the void
    const wall = map('fe17-m025').fills!.wa!
    expect(Math.max(...[1, 3, 5].map((i) => parseInt(wall.slice(i, i + 2), 16)))).toBeGreaterThan(40)
    expect(map('fe17-m025').wallLooks?.['1,32']).toBe('void')
    expect(codes('fe17-s002').filter((c) => c === 'gl')).toHaveLength(2) // (11, 16) and (17, 16); its plain stairs flights
    // A lone staircase is a stairwell (the user, 2026-12-25), the Radiant Hero's three too, and those a room's opening lays (Chapter
    // 15's (3, 9) and (7, 9)); only the Mysterious Merchant's plain ones (steps down) and Fell Xenologue 5's (staircases) stay stairs.
    expect(codes('fe17-s005').filter((c) => c === 'gl')).toHaveLength(3)
    const room = map('fe17-m015').changes.find((c) => c.id === 'fe17-m015-open-8-10')!.patch!
    expect([[3, 9], [7, 9]].map(([x, y]) => room.find((p) => sameTile(p.tile, [x, y]))?.becomes)).toEqual(['gl', 'gl'])
    for (const m of FE17_MAPS) {
      if (/^fe17-(s002|e005)/.test(m.id)) continue
      const stairs = new Set<string>()
      m.grid.forEach((row, i) => rowCodes(row).forEach((c, x) => (c === 'tc' || c === 'gl') && stairs.add(`${x + 1},${m.height - i}`)))
      for (const c of m.changes) for (const p of c.patch ?? []) if (p.becomes === 'tc' || p.becomes === 'gl') stairs.add(p.tile.join(','))
      const lone = [...stairs].filter((k) => {
        const [x, y] = k.split(',').map(Number)
        return ![[x + 1, y], [x - 1, y], [x, y + 1], [x, y - 1]].some((t) => stairs.has(t.join(',')))
      })
      const tc = new Set<string>()
      m.grid.forEach((row, i) => rowCodes(row).forEach((c, x) => c === 'tc' && tc.add(`${x + 1},${m.height - i}`)))
      for (const c of m.changes) for (const p of c.patch ?? []) if (p.becomes === 'tc') tc.add(p.tile.join(','))
      expect(lone.filter((k) => tc.has(k)), m.id).toEqual([])
    }
    // its five, and the flights the user named down stairs (2026-11-27), its skirmish too
    for (const id of ['fe17-m025', 'fe17-m025-sk']) expect(codes(id).filter((c) => c === 'gl'), id).toHaveLength(15)
  })
  it('lights its dark from its lit beacons, and makes each beacon put out a torch to light (the user, 2026-12-25)', () => {
    for (const m of FE17_MAPS) {
      const decor = Object.entries(m.decor ?? {})
      const torches = m.changes.filter((c) => c.trigger === 'torch')
      if (!m.fog) {
        expect([m.lights, torches.length], m.id).toEqual([undefined, 0])
        continue
      }
      // Every brazier put out is a torch, off at the start, that lights 3 round it; every lit one lights 3 from the start.
      const out = decor.filter(([, d]) => d === 'brazierOut').map(([k]) => k).sort()
      expect(torches.map((c) => c.tile.default.join(',')).sort(), m.id).toEqual(out)
      expect(torches.every((c) => c.radius === 3 && !c.lit), m.id).toBe(true)
      const lit = new Set((m.lights ?? []).map((l) => l.tile.join(',')))
      for (const [k, d] of decor) if (d === 'brazier') expect(lit.has(k), `${m.id} ${k}`).toBe(true)
    }
    expect(map('fe17-m020').changes.filter((c) => c.trigger === 'torch')).toHaveLength(4)
    expect(map('fe17-m020').lights!.filter((l) => map('fe17-m020').decor?.[l.tile.join(',')] === 'brazier')).toHaveLength(9)
    expect(map('fe17-m020').notes.some((n) => /a unit next to an unlit one can light it/.test(n))).toBe(true)
  })
  it('draws its bridges whole, stone ones stone, its paved road and town paved, a crater amid lava the lava, a cave its rock', () => {
    expect(map('fe17-c002-2-1').wideBridges).toBe(true)
    for (const id of ['fe17-m004', 'fe17-s010']) expect([codes(id).includes('t8'), codes(id).includes('tb')], id).toEqual([true, false])
    expect(FE17_TERRAIN.t8!.move).toEqual(FE17_TERRAIN.tb!.move)
    // (its paths' slabs, and the nineteen white stones set in its grass, the user's notes of 2026-11-28)
    expect(codes('fe17-m002').filter((c) => c === 'gf')).toHaveLength(63)
    expect(codes('fe17-m002').filter((c) => c === 'gg')).toHaveLength(14)
    expect(codes('fe17-m017').filter((c) => c === 'gb').length).toBeGreaterThan(150)
    expect(map('fe17-g004').looksAs?.['24,25']).toBe('wp')
    expect([map('fe17-g002').looksAs?.['17,11'], map('fe17-g002').looksAs?.['2,23']]).toEqual(['wt', undefined])
  })
  it("draws the houses the map's edge cuts as houses, low walls and bare buildings in its walls' stone, a sigil in a floor that floor", () => {
    // the Desert Dunes: houses running off the left, right and bottom edges
    expect([at('fe17-c005-2-1', 1, 7), at('fe17-c005-2-1', 17, 16), at('fe17-c005-2-1', 6, 1)]).toEqual(['rc', 'ra', 'rc'])
    expect([map('fe17-m008').fills?.wg, map('fe17-m008').fills?.oe]).toEqual([map('fe17-m008').fills?.wa, map('fe17-m008').fills?.wa])
    expect(map('fe17-g001').fills?.wg).toBe(map('fe17-g001').fills?.wa)
    expect(codes('fe17-m015').some((c) => /^c[a-i]$/.test(c))).toBe(false) // its towers, no fort
    expect([at('fe17-g001', 18, 28), at('fe17-g001', 4, 28)]).toEqual(['t1', 't1'])
    expect(map('fe17-c002-1-1').variedRuins).toBe(true)
  })
})

// The second audit's marks on Engage (2026-12-14), each read in the game's tables or code.
describe("Engage's weapon rules and items (the second audit)", () => {
  const weapon = (name: string) => FE17_LISTED.find((w) => w.name === name)!
  const item = (name: string) => FE17_ITEMS.find((w) => w.name === name)!

  it("reads each weapon's rules from its skills' actions (skill.xml), Smash and the blasts' Let Fly included", () => {
    expect(weapon('Iron Blade').rules).toEqual([
      'Smash: when its user starts the fight, it strikes last and pushes the foe back a tile',
      'No follow-up attack',
    ])
    const blast = weapon('Freeze Blast')
    expect(blast.rules?.[0]).toBe('Only a Mage Cannoneer can fire it')
    expect(blast.rules).toContain('When its user starts the fight, a 50% chance it freezes the foe it hits (always during Let Fly)')
    // Hit 255 with a never-miss skill: no number, "Never misses" (the user's call).
    expect(weapon('Surge').hit).toBeUndefined()
    expect(weapon('Surge').rules).toContain('Never misses')
  })

  it("gives staves their effect, EXP and interference hit, and says who may wield a weapon (EquipCondition)", () => {
    expect(weapon('Physic').effect).toBe("Restores an ally's HP; healing power 8.")
    expect(weapon('Physic').exp).toBe(35)
    expect(weapon('Silence').rules).toEqual(["Hits at its user's Mag + Dex + 70 against the foe's (Res x 3 + Lck) / 2 + its terrain's Avo"])
    expect(weapon('Libération').rules?.[0]).toBe('Only Alear can wield it')
    expect(weapon('Libération').unsellable).toBe(true)
    // The final boss holds Obscurité too: never named.
    expect(weapon('Obscurité').rules?.[0]).toBe('Only Veyle, Nel and Rafal can wield it')
    expect(FE17_LISTED.some((w) => w.name.endsWith(' ') || /\+\+? \(Veronica\)\+/.test(w.name))).toBe(false)
    expect(weapon('Fortify+ (Veronica)')).toBeDefined()
  })

  it('lists the consumables, boosters and seals with what each does, the Item Surge and the pass', () => {
    expect(item('Vulnerary')).toMatchObject({ category: 'Consumable', uses: 3, effect: 'Restores 15 HP.' })
    expect(item('Vulnerary').surge).toBe('Recovers 15 HP for unit and allies within 2 spaces.')
    expect(item('Seraph Robe').effect).toBe("Raises its user's max HP by 5 for good.")
    expect(item('Mystic Satchel').pass).toBe(true)
    expect(new Set(FE17_ITEMS.map((w) => w.category))).toEqual(new Set(['Consumable', 'Stat booster', 'Seal']))
  })

  it("marks the Expansion Pass's engravings (its Divine Paralogues' emblems and the house leaders' ring)", () => {
    expect(FE17_ENGRAVINGS.filter((e) => e.pass).map((e) => e.emblem).sort()).toEqual(
      ['Camilla', 'Chrom', 'Edelgard', 'Hector', 'Soren', 'Tiki', 'Veronica'],
    )
    // One engage line per weapon: the house leaders' ring by its three, behind the pass; Ephraim's are Eirika's.
    expect(FE17_ITEM_SOURCES['Aymr (Edelgard, Dimitri and Claude)'][0].text).toBe(
      'Engage weapon of Edelgard, Dimitri and Claude at bond level 1 (the Expansion Pass)',
    )
    expect(Object.values(FE17_ITEM_SOURCES).flat().some((s) => s.text.includes('of Ephraim'))).toBe(false)
  })
})
