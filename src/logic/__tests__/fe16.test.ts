import { describe, expect, it } from 'vitest'
import { FE16_BATTALIONS, FE16_BATTALION_SOURCES, FE16_GAMBITS } from '../../data/fe16/fe16Battalions'
import { FE16_FORGE } from '../../data/fe16/fe16Forge'
import { FE16_ITEM_SOURCES } from '../../data/fe16/fe16ItemSources'
import { FE16_ITEMS } from '../../data/fe16/fe16Items'
import { FE16_SUPPORTS } from '../../data/fe16/fe16Supports'
import { FE16_LISTED } from '../../data/fe16/fe16Listed'
import { FE16_MAPS } from '../../data/fe16/fe16Maps'
import { FE16_OPENS } from '../../data/fe16/fe16Opens'
import { FE16_FORK, FE16_MAP_SET } from '../../data/fe16/fe16MapSet'
import { FE16_MOVE_CLASSES, FE16_TERRAIN } from '../../data/fe16/fe16Terrain'
import type { ChapterMap, Difficulty, MapUnit } from '../../data/maps/types'
import { covers, rowCodes, terrainAt, terrainInfo, tileKey } from '../maps'
import { lightness, visibleFills, VOID_COLOUR } from '../mapFills'
import { walkFork } from '../spoiler'
import { trueHit } from '../trueHit'

const map = (id: string) => FE16_MAPS.find((m) => m.id === id)!
const on = (u: MapUnit, d: Difficulty) => !u.difficulties || u.difficulties.includes(d)
const foes = (m: ChapterMap, d: Difficulty) => m.units.filter((u) => u.type !== 'ally' && on(u, d))
const count = (m: ChapterMap, d: Difficulty, name: string) => foes(m, d).filter((u) => u.name === name).length
const weapon = (name: string) => FE16_LISTED.find((w) => w.name === name)
const DIFFS: Difficulty[] = ['Normal', 'Hard', 'Maddening']
const totals = (m: ChapterMap) => DIFFS.map((d) => foes(m, d).length)
/** The red army alone: Fire Emblem Wiki counts a third army (yellow) apart. */
const red = (m: ChapterMap) => DIFFS.map((d) => foes(m, d).filter((u) => !u.yellow).length)

describe("Three Houses' White Clouds maps", () => {
  it('has the Prologue and Chapters 1 to 11, Chapters 1, 4, 7 and 11 once per house, each grid its own size', () => {
    expect(FE16_MAPS.filter((m) => m.route === 'Story').map((m) => m.id)).toEqual([
      'fe16-0', 'fe16-1-be', 'fe16-1-bl', 'fe16-1-gd', 'fe16-2', 'fe16-3', 'fe16-4-be', 'fe16-4-bl', 'fe16-4-gd', 'fe16-5', 'fe16-6',
      'fe16-7-be', 'fe16-7-bl', 'fe16-7-gd', 'fe16-8', 'fe16-9', 'fe16-10', 'fe16-11-be', 'fe16-11-bl', 'fe16-11-gd',
    ])
    for (const m of FE16_MAPS) {
      expect(m.grid.length, m.id).toBe(m.height)
      for (const row of m.grid) expect(row.length, m.id).toBe(m.width * 2)
    }
    // The grid stores the playable area's bounds in half tiles (archive file 365 + map): the Prologue's is 21 by 20.
    expect([map('fe16-0').width, map('fe16-0').height]).toEqual([21, 20])
  })

  it("gives every tile a terrain from the game's table, with a cost for every movement type", () => {
    const codes = new Set(FE16_MAPS.flatMap((m) => m.grid.flatMap(rowCodes)))
    for (const code of codes) {
      const info = FE16_TERRAIN[code]
      expect(info, code).toBeDefined()
      expect(Object.keys(info!.move).sort(), code).toEqual([...FE16_MOVE_CLASSES].sort())
    }
    // Forest: Prt 1, Avoid 30 (fixed_stagedata.bin's terrain 3).
    expect(FE16_TERRAIN.ba).toMatchObject({ def: 1, avo: 30 })
  })

  it("draws your units' tiles: the slots, Byleth's own and every unit the game places", () => {
    // (An auxiliary battle's ten slots are all the game's 'Player' slots: no tile is Byleth's own.)
    for (const m of FE16_MAPS.filter((x) => x.route !== 'Auxiliary')) {
      const starts = new Set(m.starts.map(tileKey))
      expect(m.corrinStart, m.id).toBeDefined()
      expect(starts.has(tileKey(m.corrinStart!)), m.id).toBe(true)
      for (const f of m.forced ?? []) if (f.tile) expect(starts.has(tileKey(f.tile)), `${m.id} ${f.name}`).toBe(true)
    }
    // The Prologue places Byleth and the three lords; nothing is yours to place.
    expect(map('fe16-0').starts).toHaveLength(4)
    expect(map('fe16-0').forced?.map((f) => f.name)).toEqual(['Edelgard', 'Dimitri', 'Claude'])
    // The mock battle: Byleth, the house's leader and three slots (Fire Emblem Wiki: 2-5 units). The script's two Normal-only slots
    // more are a switched-off event's, and their records are of no army: the game never places them.
    for (const h of ['be', 'bl', 'gd']) {
      expect(map(`fe16-1-${h}`).starts, h).toHaveLength(5)
      expect(totals(map(`fe16-1-${h}`)), h).toEqual([10, 10, 10])
    }
    expect(map('fe16-1-be').forced).toEqual([{ name: 'Edelgard', tile: [16, 6] }])
  })

  it('names the leader beside Byleth in the battles every house plays alike, and says where nothing places them', () => {
    // Chapter 2's opening walks the house's leader onto (12, 27) of the grid; Chapters 3, 5 and 10 leave the leader to a slot.
    expect(map('fe16-2').forced).toEqual([{ name: 'Your house leader (Edelgard, Dimitri or Claude)', tile: [13, 3] }])
    for (const id of ['fe16-3', 'fe16-5', 'fe16-10']) {
      expect(map(id).forced, id).toEqual([{ name: 'Your house leader (Edelgard, Dimitri or Claude)' }])
      expect(map(id).defeat, id).toBe('Byleth or your house leader (Edelgard, Dimitri or Claude) falls in battle')
    }
    expect(map('fe16-8').defeat).toBe('Byleth, your house leader (Edelgard, Dimitri or Claude), or Jeralt falls in battle')
    // Chapter 6's lose condition names Byleth alone: no leader is needed.
    expect(map('fe16-6').forced).toBeUndefined()
    // The Holy Tomb: the Black Eagles' leader is the foe's commander; the others must bring theirs.
    expect(map('fe16-11-be').defeat).toBe('Byleth falls in battle')
    expect(map('fe16-11-be').units.find((u) => u.type === 'boss')?.name).toBe('Edelgard')
    expect(map('fe16-11-bl').units.find((u) => u.type === 'boss')?.name).toBe('Flame Emperor')
    expect(map('fe16-11-bl').forced).toEqual([{ name: 'Dimitri' }])
  })

  it("places the Prologue's foes per difficulty as Fire Emblem Wiki lists them", () => {
    const m = map('fe16-0')
    // Normal: Kostas and 6 Ruffians with Iron Swords (the default weapon a unit with empty slots is given, 0x19e41c).
    expect(count(m, 'Normal', 'Ruffian')).toBe(6)
    expect(foes(m, 'Normal').filter((u) => u.name === 'Ruffian').every((u) => u.carries?.[0] === 'Iron Sword')).toBe(true)
    // Hard: 4 Ruffians (one with an Iron Axe) and 2 Thieves with Iron Axes; Maddening: 4 Ruffians and 4 Thieves.
    expect([count(m, 'Hard', 'Ruffian'), count(m, 'Hard', 'Thief')]).toEqual([4, 2])
    expect([count(m, 'Maddening', 'Ruffian'), count(m, 'Maddening', 'Thief')]).toEqual([4, 4])
    const kostas = m.units.filter((u) => u.name === 'Kostas')
    expect(kostas[0]).toMatchObject({ type: 'boss', carries: ['Iron Axe'], drops: ['Iron Axe'] })
    // The commander is the scenario's level, 3 (Maddening 6); the rest two lower. (Maddening's own entry: its AI waits on other foes.)
    expect(kostas.map((u) => [u.note?.split('; ')[0], u.difficulties])).toEqual([
      ['Lv 3 Thief', ['Normal', 'Hard']],
      ['Lv 6 Thief', ['Maddening']],
    ])
  })

  it("places Chapter 2's foes as the files have them (one more Fighter than Fire Emblem Wiki counts on Normal and Hard)", () => {
    const m = map('fe16-2')
    expect(count(m, 'Normal', 'Thief')).toBe(5)
    expect(count(m, 'Normal', 'Archer')).toBe(3)
    expect(count(m, 'Hard', 'Archer')).toBe(6)
    expect(count(m, 'Maddening', 'Brigand')).toBe(1)
    // Fire Emblem Wiki: 5 Fighters on Normal and Hard, 8 on Maddening. The unit table places records 25-30 from the start on every
    // difficulty and Maddening alone takes record 30 off for a Brigand (event 7), so the files have 6 on Normal and Hard.
    expect(count(m, 'Normal', 'Fighter')).toBe(6)
    expect(count(m, 'Maddening', 'Fighter')).toBe(8)
    // The Fighter whose drop field is 1015 carries the Chest Key (item 1014) and drops it (0x1a0ef8).
    expect(foes(m, 'Normal').find((u) => u.drops?.includes('Chest Key'))?.carries).toEqual(['Iron Axe', 'Chest Key'])
  })

  it('fields the foes Fire Emblem Wiki counts once switched-off events and units of no army are left out', () => {
    // Chapter 9: 4, 5 and 7 Demonic Beasts. A switched-off opening event would place all nine on every difficulty.
    expect(totals(map('fe16-9'))).toEqual([4, 5, 7])
    // Chapter 6: 26, 28 and 32 foes at the start; its one Armored Knight of no army would make each one more.
    expect(totals(map('fe16-6'))).toEqual([26, 28, 32])
    // Chapter 11: 28, 35 and 40.
    for (const h of ['be', 'bl', 'gd']) expect(totals(map(`fe16-11-${h}`)), h).toEqual([28, 35, 40])
    // Chapter 8: Fire Emblem Wiki counts 20 (14 Rampaging Villagers, Commoners as a name no portrait carries goes by the class, and 6
    // soldiers). Records 42 and 47, of rank 6, are reinforcement points: two more villagers 'every third turn starting turn 1' (the
    // wiki), which stop on Normal and Hard after an event and keep coming on Maddening.
    expect(totals(map('fe16-8'))).toEqual([20, 20, 20])
    expect(count(map('fe16-8'), 'Normal', 'Commoner')).toBe(14)
    const villagers = map('fe16-8').reinforcements!.filter((g) => g.units.every((u) => u.name === 'Commoner'))
    const until = 'Turn 1 and every third turn after, until an event in the chapter stops them'
    expect(villagers.map((g) => g.when)).toEqual([{ Normal: until, Hard: until }, { Maddening: 'Turn 1 and every third turn after' }])
    // Their copies come in two levels under the battle's, as the wiki has them (Lv 15 of the battle's 17).
    expect(villagers[0].units[0].note).toBe('Lv 15 (Hard 16)')
  })

  it("swaps a recruited student for a soldier of their class on the same tile (Chapter 7's stand-ins)", () => {
    const felix = map('fe16-7-be').units.find((u) => u.name === 'Felix')!
    // Read after 'if' (the tile's info and the swapped unit's note): 'If you recruited Felix ..., a Mercenary stands here instead'.
    expect(felix.standIn).toMatchObject({ name: 'Mercenary', when: 'you recruited Felix into your house before this battle' })
  })

  it('notes a student the script swaps for a soldier later or elsewhere once recruited, and keeps the student on the map', () => {
    const unit = (id: string, name: string) =>
      [...map(id).units, ...(map(id).reinforcements ?? []).flatMap((g) => g.units)].find((u) => u.name === name)!
    // Verdant Wind's To War at Gronder: a Kingdom General (a Pegasus Knight) arrives for Ingrid in the third army's phase. Its script
    // places Dedue only while he isn't recruited, but no Golden Deer can recruit him: he has no recruit talk (the monastery's script,
    // file 360, offers none), so only the Blue Lions ever have him, and his note doesn't say it.
    expect(unit('fe16-17-vw', 'Ingrid').note).toContain(
      "if you recruited Ingrid into your house before this battle, a Pegasus Knight comes in Ingrid's place",
    )
    expect(unit('fe16-17-vw', 'Dedue').note).not.toContain('recruited Dedue')
    // Nor a stand-in for one no house can have by then: Catherine's talk opens in Chapter 4 (The Magdred Ambush is 3), Hilda's never
    // for the Black Eagles in White Clouds, and Crimson Flower's Catherine is never yours.
    expect(unit('fe16-3', 'Catherine').standIn).toBeUndefined()
    expect(unit('fe16-7-be', 'Hilda').standIn).toBeUndefined()
    expect(unit('fe16-7-bl', 'Hilda').standIn).toMatchObject({ name: 'Brigand' })
    expect(unit('fe16-p53-cf', 'Catherine').note).not.toContain('recruited Catherine')
    // Crimson Flower's Chapter 13: only the Alliance General on Leonie's own tile takes her place; her escort comes either way.
    expect(unit('fe16-32-cf', 'Leonie').note).toContain("a Paladin comes in Leonie's place")
  })

  it("gives the Blue Lions' Rite of Rebirth its own two Myrmidons more (Hard and Maddening, without flag 61)", () => {
    const last = (h: string) => map(`fe16-4-${h}`).reinforcements!.at(-1)!
    expect(last('be').units).toHaveLength(2)
    expect(last('bl').units).toHaveLength(4)
    expect(last('bl').units.every((u) => u.difficulties?.join() === 'Hard,Maddening')).toBe(true)
  })

  it('says each arrival in one sentence, a chain of steps with its areas numbered (Chapter 8)', () => {
    const g = map('fe16-8').reinforcements!.find((x) => x.units.some((u) => u.name === 'Death Knight'))!
    expect(g.when).toBe(
      'At the start of the enemy phase with one of your units, or Jeralt, in area 2, once one of your units has been in area 1 at the ' +
        'start of your phase',
    )
    expect(new Set(g.areas!.map((a) => a.step))).toEqual(new Set([1, 2]))
    // No arrival says the same thing twice.
    for (const m of FE16_MAPS) {
      for (const r of m.reinforcements ?? []) {
        // (Times merged for the same units, said one after another with '; ', may share their words.)
        for (const w of (typeof r.when === 'string' ? [r.when] : Object.values(r.when ?? {})).flatMap((x) => x!.split('; '))) {
          const parts = w.toLowerCase().split(/, (?![^(]*\))/)
          expect(new Set(parts).size, `${m.id} ${w}`).toBe(parts.length)
        }
      }
    }
    expect(map('fe16-3').reinforcements![0].when).toBe('Once the foe Dark Mage at (12, 8) is defeated')
  })

  it("stretches a monster over its square: on the map, on ground units enter, and over no other unit's tiles", () => {
    const square = (u: MapUnit) => {
      const s = u.size ?? 1
      return Array.from({ length: s * s }, (_, k) => [u.tile[0] + (k % s), u.tile[1] - Math.floor(k / s)] as [number, number])
    }
    let monsters = 0
    for (const m of FE16_MAPS) {
      for (const d of DIFFS) {
        const units = m.units.filter((u) => on(u, d))
        for (const u of units.filter((x) => x.size)) {
          monsters++
          for (const t of square(u)) {
            expect(t[0] >= 1 && t[0] <= m.width && t[1] >= 1 && t[1] <= m.height, `${m.id} ${u.name} ${t}`).toBe(true)
            expect(Object.values(terrainInfo(m, terrainAt(m, t)).move).some((c) => c !== null), `${m.id} ${u.name} ${t}`).toBe(true)
            // (Chapter 8's script stacks two Armored Knights on one tile on Hard, so only a monster's square is checked for others.)
            for (const o of units) if (o !== u) expect(covers(o, t), `${m.id} ${d} ${u.name} ${t} ${o.name}`).toBe(false)
          }
        }
      }
    }
    expect(monsters).toBeGreaterThan(0)
    // Chapter 9's Experimental Demonic Beasts are 2 by 2 (the monster table's +56, plus one; Fire Emblem Wiki: size 2); tapping any
    // tile of the square finds the beast.
    const beast = map('fe16-9').units.find((u) => u.size)!
    expect(beast.size).toBe(2)
    expect(covers(beast, [beast.tile[0] + 1, beast.tile[1] - 1])).toBe(true)
    expect(covers(beast, [beast.tile[0] + 2, beast.tile[1]])).toBe(false)
    // Chapter 5: once Miklan falls, the Black Beast stands on his tile (the script walks it in): the battle ends with it.
    const black = map('fe16-5').reinforcements!.flatMap((g) => g.units.map((u) => ({ ...u, when: g.when }))).find((u) => u.name === 'Black Beast')
    expect(black).toMatchObject({ type: 'boss', size: 2, tile: map('fe16-5').units.find((u) => u.name === 'Miklan')!.tile, when: 'Once Miklan is defeated' })
  })

  it("gives each monster its health bars (the monster table's +52; Fire Emblem Wiki: Experimental Demonic Beasts two)", () => {
    for (const m of FE16_MAPS) for (const u of m.units) if (u.size) expect(u.bars, `${m.id} ${u.name}`).toBeGreaterThan(1)
    const beasts = map('fe16-9').units.filter((u) => u.name === 'Exp. Demonic Beast')
    expect(beasts.every((u) => u.bars === 2 && /; 2 health bars(;|$)/.test(u.note ?? ''))).toBe(true)
    // Miklan's Black Beast has three; no one else on the White Clouds maps has any.
    expect(map('fe16-5').reinforcements!.flatMap((g) => g.units).find((u) => u.name === 'Black Beast')?.bars).toBe(3)
    expect(FE16_MAPS.filter((m) => m.route === 'Story').flatMap((m) => m.units).filter((u) => u.bars && !u.size)).toEqual([])
    // Part II: the Immaculate One is 3 by 3 with four bars (Fire Emblem Wiki), the Hegemon Husk one tile with four.
    expect(map('fe16-37-cf').units.find((u) => u.name === 'The Immaculate One')).toMatchObject({ size: 3, bars: 4 })
    // (Its commander, whose name no other record shows, goes by it: 'Hegemon Edelgard'.)
    const husk = map('fe16-30-am').units.find((u) => u.name === 'Hegemon Edelgard')!
    expect([husk.size, husk.bars]).toEqual([undefined, 4])
  })

  it("marks the Holy Tomb's looters: each takes its Crest Stones, then leaves the map at (11, 1)", () => {
    for (const h of ['be', 'bl', 'gd']) {
      const m = map(`fe16-11-${h}`)
      const stones = m.grid.flatMap((row, r) => rowCodes(row).flatMap((c, x) => (c === 'ow' ? [[x + 1, m.height - r]] : [])))
      expect(stones, h).toHaveLength(20)
      const looters = foes(m, 'Normal').filter((u) => u.looter)
      expect(looters.map((u) => u.name).sort(), h).toEqual([...Array(5).fill('Brigand'), ...Array(5).fill('Thief')])
      // Between them they go for every stone once, and each ends at the exit.
      const taken = looters.flatMap((u) => u.goesTo!.slice(0, -1))
      expect(taken.map(tileKey).sort(), h).toEqual(stones.map((t) => tileKey(t as [number, number])).sort())
      for (const u of looters) expect(u.goesTo!.at(-1), `${h} ${u.name}`).toEqual([11, 1])
      for (const t of taken) expect(terrainAt(m, t), h).toBe('ow')
    }
    expect(map('fe16-11-bl').notes[1]).toBe(
      'When the battle is won: if no Crest Stone is carried off the map, Rusted Bow (Silver Bow), Knowledge Gem and Advanced Seal; if ' +
        '1 to 10 Crest Stones are carried off the map, Advanced Seal; if 11 to 19 Crest Stones are carried off the map, Rusted Bow ' +
        '(Silver Bow); if all 20 Crest Stones are carried off the map, nothing.',
    )
  })
})

// Each route's chapters from 12 (fixed_flow.bin: chapter k's battle, a scenario): the same chapters, in the same order, as Fire Emblem
// Wiki's route pages (Crimson Flower 12-18, Silver Snow 13-21 after the shared 12, Azure Moon and Verdant Wind 13-22).
const PART_TWO: Record<string, string[]> = {
  'Crimson Flower': [31, 32, 33, 34, 35, 36, 37].map((s) => `fe16-${s}-cf`),
  'Silver Snow': [12, 13, 14, 15, 16, 20, 22, 24, 26, 28].map((s) => `fe16-${s}-ss`),
  'Azure Moon': [12, 13, 14, 15, 16, 17, 21, 23, 25, 27, 30].map((s) => `fe16-${s}-am`),
  'Verdant Wind': [12, 13, 14, 15, 16, 17, 20, 22, 24, 26, 29].map((s) => `fe16-${s}-vw`),
}

describe("Three Houses' Part II maps", () => {
  it("plays each route's own battles from Chapter 12, numbered as the game numbers its chapters", () => {
    for (const [route, ids] of Object.entries(PART_TWO)) {
      const maps = FE16_MAPS.filter((m) => m.route === route)
      expect(maps.map((m) => m.id), route).toEqual(ids)
      expect(maps.map((m) => m.chapter), route).toEqual(ids.map((_, k) => 12 + k))
    }
    expect(map('fe16-20-ss').title).toBe('Taking Fort Merceus')
    expect(map('fe16-20-ss').chapter).toBe(17)
  })

  it('fields the foes Fire Emblem Wiki counts at the start of every Part II battle, on each difficulty', () => {
    // Fire Emblem Wiki's map data (each battle page's ChapData 'enemy'): one total per difficulty (Hard's standing for Maddening where
    // a page gives two). Shambhala's is the number the game first shows; the rest wait behind doors.
    const WIKI: Record<string, number[]> = {
      'fe16-31-cf': [19, 22, 22], 'fe16-32-cf': [22, 25, 31], 'fe16-33-cf': [18, 19, 24], 'fe16-34-cf': [20, 20, 20],
      'fe16-35-cf': [30, 33, 42], 'fe16-36-cf': [15, 20, 22], 'fe16-37-cf': [38, 45, 49],
      'fe16-13': [31, 36, 39], 'fe16-14': [31, 35, 36], 'fe16-15': [29, 31, 31], 'fe16-16': [18, 25, 27],
      'fe16-17': [22, 22, 22], 'fe16-20': [30, 37, 37], 'fe16-21-am': [35, 40, 40], 'fe16-23-am': [30, 32, 35],
      'fe16-24': [36, 38, 46], 'fe16-25-am': [38, 41, 48], 'fe16-26': [23, 29, 37], 'fe16-27-am': [43, 46, 53],
      'fe16-28-ss': [33, 42, 42], 'fe16-30-am': [48, 52, 54],
      // Exceptions, each one less than the wiki. Chapter 12 (the other routes'): the wiki counts the repeating Armored Knight among
      // those at the start, though its own notes have it first come on turn 3 (the script places its point then). The Enbarr
      // Infiltration: its Death Knight comes in one of two versions by event flag 71, both shown as groups at the start. Verdant
      // Wind's last battle: an Agarthan Assassin withdraws in the opening scene (its RemoveFromMap), which the wiki still counts.
      'fe16-12': [32, 38, 38], 'fe16-22': [35, 39, 42], 'fe16-29-vw': [44, 47, 52],
    }
    // (The wiki counts the third army, To War at Gronder's yellow units, apart: 'other'.)
    for (const ids of Object.values(PART_TWO)) {
      for (const id of ids) expect(red(map(id)), id).toEqual(WIKI[id] ?? WIKI[id.replace(/-[a-z]{2}$/, '')])
    }
    // Saving Derdriu's green units: the wiki's 5, 5 and 6.
    expect(DIFFS.map((d) => map('fe16-23-am').units.filter((u) => u.type === 'ally' && on(u, d)).length)).toEqual([5, 5, 6])
  })

  it('sends repeating reinforcements from their points (rank 4, 5 or 6: every turn, every other turn, every third turn)', () => {
    // Protecting Garreg Mach: two Falcon Knights south of Randolph on odd-numbered turns (the wiki), a Paladin too on Maddening,
    // until the fire attack stops them; they aren't on the map at the start.
    const g = map('fe16-14-ss').reinforcements!.find((x) => x.units.some((u) => u.name === 'Falcon Knight'))!
    expect(g.when).toBe('Turn 1 and every other turn after, until an event in the chapter stops them')
    expect(g.units.map((u) => [u.name, u.difficulties])).toEqual([
      ['Falcon Knight', undefined],
      ['Falcon Knight', undefined],
      ['Paladin', ['Maddening']],
    ])
    // Chapter 12's Armored Knight from turn 3, every other turn, until the Death Knight falls; the Winged Demonic Beast from turn 9,
    // every third turn, until Hubert does (the wiki's notes).
    const whens = map('fe16-12-am').reinforcements!.map((x) => x.when)
    expect(whens).toContain('Turn 3, then every other turn after, until Death Knight is defeated')
    expect(whens).toContain('Turn 9, then every third turn after, until Hubert is defeated')
    // An area that stops a point isn't one of the group's outlines (those bring it in), so it's said by its corners.
    expect(map('fe16-p60').reinforcements!.map((x) => x.when)).toContain(
      'Every turn, until one of your units has entered the area from (21, 16) to (29, 21) or the foe Brigand at (25, 26) is defeated',
    )
    for (const m of FE16_MAPS)
      for (const x of m.reinforcements ?? []) expect(JSON.stringify(x.when), m.id).not.toMatch(/[{}]area/)
  })

  it('brings the students back for the reunion (Chapter 13): Byleth and the leader start, the rest arrive on turns 3 and 5', () => {
    expect(map('fe16-13-ss').forced).toEqual([{ name: 'Seteth', tile: [1, 9] }])
    expect(map('fe16-13-am').forced).toEqual([{ name: 'Dimitri', tile: [1, 9] }])
    const ss = map('fe16-13-ss').joiners!
    expect(ss.map((j) => j.name)).toEqual(['Dorothea', 'Caspar', 'Petra', 'Bernadetta', 'Linhardt', 'Ferdinand'])
    // The second three come from turn 5 on (TurnNumber's comparison 3, 'or later') with one of your units in the area the joiners show.
    const later = 'At the start of your phase with one of your units in the marked area, from turn 5'
    expect(new Set(ss.map((j) => j.when))).toEqual(new Set(['Turn 3, your phase', later]))
    expect(ss.filter((j) => j.when === later).every((j) => j.areas?.length === 1)).toBe(true)
    // Azure Moon's Gilbert joins at its time skip on his own (0x3d91b0), so he always comes.
    expect(map('fe16-13-am').joiners!.find((j) => j.name === 'Gilbert')).toBeDefined()
    expect(map('fe16-13-am').joiners!.find((j) => j.name === 'Gilbert')?.note).toBeUndefined()
  })

  it("follows who is yours when Part II begins: Silver Snow's church knights, the students who leave at the time skip, Dedue", () => {
    const unit = (id: string, name: string) =>
      [...map(id).units, ...(map(id).reinforcements ?? []).flatMap((g) => g.units)].filter((u) => u.name === name)
    // After scenario 11, Catherine, Cyril, Shamir and Seteth join Silver Snow on their own (0x3d7720): The Battle of Garreg Mach sends
    // a Knight of Seiros for each of Shamir and Catherine (its events 67 and 77), never Shamir or Catherine as green units (72, 82).
    expect(unit('fe16-12-ss', 'Shamir')).toEqual([])
    expect(unit('fe16-12-ss', 'Catherine')).toEqual([])
    expect(unit('fe16-12-am', 'Catherine')).toHaveLength(1)
    // A recruited Ashe or Lorenz leaves at the time skip (0x3d91b0) where their house isn't the route's (Ashe on Silver Snow and
    // Verdant Wind, Lorenz on Silver Snow and Azure Moon): the battle fights them, and defeating one offers Persuade or Kill.
    for (const id of ['fe16-15-ss', 'fe16-15-vw']) {
      expect(unit(id, 'Ashe')[0].standIn, id).toBeUndefined()
      expect(unit(id, 'Ashe')[0].note, id).toContain(
        'if you recruited Ashe before the time skip, once defeated Ashe can be persuaded to become your ally again',
      )
    }
    for (const id of ['fe16-16-ss', 'fe16-16-am']) {
      expect(unit(id, 'Lorenz')[0].note, id).toContain('if you recruited Lorenz before the time skip')
      expect(unit(id, 'Lorenz')[0].note, id).not.toContain("in Lorenz's place")
    }
    // Lorenz is Verdant Wind's own: only the Alliance General's set comes there (its event 28, never 29).
    expect(unit('fe16-16-vw', 'Lorenz')).toEqual([])
    // Dedue leaves Azure Moon after Chapter 12, lost unless War for the Weak was cleared, and comes back on turn 2 of Chapter 16.
    expect(map('fe16-16-am').joiners!.find((j) => j.name === 'Dedue')).toMatchObject({
      when: 'Turn 2, your phase', note: 'If War for the Weak was cleared in Part I',
    })
  })

  it("says each route's lose condition, its leader, and the locations it defends", () => {
    expect(map('fe16-13-ss').defeat).toBe('Byleth falls in battle')
    expect(map('fe16-13-am').defeat).toBe('Byleth or Dimitri falls in battle')
    expect(map('fe16-32-cf').defeat).toBe('Byleth or Edelgard falls in battle')
    // Protecting Garreg Mach: two defended locations at the map's top (the tiles the opening marks blue).
    expect(map('fe16-14-vw').objectives.map((o) => [o.type, o.tiles])).toEqual([
      ['defend', [[7, 26], [8, 26], [9, 26]]],
      ['defend', [[18, 26]]],
    ])
  })

  it("shows both versions of a unit an event flag decides (the Enbarr Infiltration's Death Knight, by The Face Beneath)", () => {
    const dk = map('fe16-22-ss').reinforcements!.filter((g) => g.units.some((u) => u.name === 'Death Knight'))
    expect(dk.map((g) => [g.when, g.units[0].carries?.[0]])).toEqual([
      ['At the start of the battle, if Caspar defeated the Death Knight in "The Face Beneath" (event flag 71)', 'Brave Lance'],
      ['At the start of the battle, unless Caspar defeated the Death Knight in "The Face Beneath" (event flag 71)', 'Scythe of Sariel'],
    ])
  })
})

describe("Three Houses' paralogues", () => {
  const para = (id: string) => map(id)
  it('outlines every area a time names, the ones that stop a group too', () => {
    // Sword and Shield of Seiros: the Brigands' point stops once one of your units enters an area, said by its corners and drawn.
    const g = para('fe16-p60').reinforcements!.find((x) => String(x.when).startsWith('Every turn, until'))!
    expect(g.areas).toEqual([{ who: 'player', rect: [21, 16, 29, 21] }])
    const named = FE16_MAPS.flatMap((m) => [...(m.reinforcements ?? []), ...(m.joiners ?? [])]).filter((x) =>
      /marked area|the area from|in area \d/.test(JSON.stringify(x.when)),
    )
    expect(named.filter((x) => !x.areas?.length)).toEqual([])
  })
  it('fields the foes Fire Emblem Wiki counts at the start of every paralogue, on each difficulty', () => {
    // Each paralogue page's map data ('enemy'; Foreign Land and Sky's route pages, Retribution's '(paralogue)' page; The Face Beneath
    // and Death Toll give the number the battle starts with, not the one shown during preparations).
    const WIKI: Record<string, number[]> = {
      'fe16-p38': [26, 30, 42], 'fe16-p39': [30, 35, 40], 'fe16-p40': [26, 29, 32], 'fe16-p41': [19, 21, 24], 'fe16-p42': [6, 7, 7],
      'fe16-p43': [32, 33, 34], 'fe16-p44': [25, 29, 33], 'fe16-p45': [26, 21, 26], 'fe16-p46': [29, 32, 36], 'fe16-p47': [20, 26, 30],
      'fe16-p48': [33, 39, 44], 'fe16-p49': [19, 20, 26], 'fe16-p50': [6, 6, 6], 'fe16-p51': [41, 49, 57], 'fe16-p52': [18, 20, 25],
      'fe16-p53-cf': [20, 25, 28], 'fe16-p53-ss': [20, 25, 28], 'fe16-p54': [32, 39, 42], 'fe16-p55': [21, 27, 32],
      'fe16-p56': [14, 16, 19], 'fe16-p57': [19, 23, 28], 'fe16-p58': [17, 21, 28], 'fe16-p59': [22, 26, 30], 'fe16-p60': [22, 27, 31],
      // The DLC's: the wiki's DLC page (Black Market Scheme 20, then 26 on Hard and Maddening).
      'fe16-p93': [20, 26, 26], 'fe16-p94': [18, 21, 25], 'fe16-p97': [23, 23, 23],
    }
    expect(FE16_MAPS.filter((m) => m.route === 'Paralogue').map((m) => m.id).sort()).toEqual(Object.keys(WIKI).sort())
    for (const [id, n] of Object.entries(WIKI)) expect(red(para(id)), id).toEqual(n)
    // The green units the wiki lists apart ('other'): War for the Weak's 7, True Chivalry's 11, Death Toll's 5.
    expect(DIFFS.map((d) => para('fe16-p44').units.filter((u) => u.type === 'ally' && on(u, d)).length)).toEqual([11, 11, 11])
  })

  it("opens each one when the monastery's script does, on the routes it reaches, and says what else it needs", () => {
    expect(para('fe16-p42').notes[0]).toBe('Can be fought in the months of Chapters 8 to 10.')
    expect(para('fe16-p42').availableIn).toEqual(['Crimson Flower', 'Silver Snow', 'Azure Moon', 'Verdant Wind'])
    expect(para('fe16-p39')).toMatchObject({
      availableIn: ['Azure Moon'],
      notes: ['Can be fought in the months of Chapters 19 to 22.', 'Battalion given when the battle is won: the Blue Lion Knights.'],
    })
    // Eternal Guardian: Rhea's, after she's back, with her support with Byleth at C.
    expect(para('fe16-p38').notes).toEqual([
      'Can be fought in the months of Chapters 16 to 18 on Silver Snow, Chapters 16 to 22 on Azure Moon and Chapters 16 to 19 on Verdant Wind.',
      'Needs Byleth and Rhea at support C or above.',
    ])
    // Gilbert is Azure Moon's from its time skip (0x3d91b0): only the support is asked.
    expect(para('fe16-p48').notes[1]).toBe('Needs Annette and Gilbert at support C or above.')
    // Dividing the World asks for Hilda in your army (DeathFlag kinds 2 and 3 read her in-army bits, 0x547d50), and Hilda's recruit
    // talk is the Blue Lions', or Silver Snow's from Chapter 12 (file 360): never the Black Eagles' in White Clouds, never Crimson
    // Flower's. The paralogue check (0x3f10c0) takes either of its two persons before the time skip, both after it.
    expect(para('fe16-p57').availableIn).toEqual(['Silver Snow', 'Azure Moon', 'Verdant Wind'])
    expect(para('fe16-p57').notes.slice(0, 2)).toEqual([
      'Can be fought in the months of Chapters 12 to 17 on Silver Snow, Chapters 10 to 19 on Azure Moon and Chapters 10 to 18 on Verdant Wind.',
      'Needs Hilda in your army, and Cyril too from Chapter 13.',
    ])
    expect(FE16_OPENS['fe16-p57']).toEqual({ 'Silver Snow': 12, 'Azure Moon': 10, 'Verdant Wind': 10 })
    // A White Clouds paralogue about two takes either: Falling Short of Heaven, Ashe or Catherine. An Ocean View asks nothing more,
    // Flayn joining every house after Chapter 6 (0x3d7720).
    expect(para('fe16-p45').notes[1]).toBe('Needs Ashe or Catherine in your army.')
    expect(para('fe16-p58').notes.some((n) => n.startsWith('Needs'))).toBe(false)
    expect(para('fe16-p52').notes[1]).toContain("unless Seteth and Flayn both fell in Protecting Garreg Mach (Crimson Flower's Chapter 15)")
  })

  it('plays one map for every route that fights a paralogue alike, the leader by house where it opens in White Clouds', () => {
    expect(para('fe16-p42').forced).toEqual([{ name: 'Your house leader (Edelgard, Dimitri or Claude)', tile: [14, 18] }])
    expect(para('fe16-p44').defeat).toBe('Byleth, your house leader (Edelgard, Dimitri or Claude), Felix, or Rodrigue falls in battle')
    // Foreign Land and Sky: Crimson Flower fights the Church from the battle's second unit table (scenario +36 bit 1), as the wiki's
    // Crimson Flower page lists it: Holy Knights and Warlocks for the Empire's Assassins and Dark Bishops.
    const names = (id: string) => new Set(foes(para(id), 'Normal').map((u) => u.name))
    expect(names('fe16-p53-cf').has('Holy Knight') && !names('fe16-p53-cf').has('Assassin')).toBe(true)
    expect(names('fe16-p53-ss').has('Assassin') && !names('fe16-p53-ss').has('Holy Knight')).toBe(true)
  })

  it('says what each reward waits on where the script counts something simple', () => {
    expect(para('fe16-p44').notes.find((n) => n.startsWith('When the battle is won'))).toBe(
      'When the battle is won: if 3 or 4 of the 5 green Commoners fall, Bullion; if 1 or 2 of the 5 green Commoners fall, Wo Dao and ' +
        'Large Bullion; if none of the 5 green Commoners fall, Aegis Shield and Extra Large Bullion.',
    )
    expect(FE16_ITEM_SOURCES['Wo Dao']).toContainEqual({
      mapId: 'fe16-p44',
      kind: 'event-later',
      text: 'Given when the battle is won, if 1 or 2 of the 5 green Commoners fall',
    })
  })

  it('opens a paralogue in the spoiler walk at the chapter its month belongs to', () => {
    const bl = walkFork(FE16_FORK, 'bl').story
    expect(bl.opensAt!('fe16-p42')).toBe(bl.maps.findIndex((m) => m.id === 'fe16-8'))
    expect(bl.opensAt!('fe16-p40')).toBe(Infinity)
    const be = walkFork(FE16_FORK, 'be').story
    expect(be.opensAt!('fe16-p40')).toBe(Infinity)
    const cf = walkFork(FE16_FORK, 'be/cf').story
    expect(cf.opensAt!('fe16-p40')).toBe(cf.maps.findIndex((m) => m.id === 'fe16-34-cf'))
  })
})

describe("Three Houses' Cindered Shadows", () => {
  const cs = FE16_MAPS.filter((m) => m.route === 'Cindered Shadows')
  it("plays its seven battles as its route's chapters (fixed_flow.bin section 5: Chapter 5 has none), on Normal and Hard", () => {
    expect(cs.map((m) => [m.id, m.chapter])).toEqual([
      ['fe16-86-cs', 1], ['fe16-87-cs', 2], ['fe16-88-cs', 3], ['fe16-89-cs', 4], ['fe16-90-cs', 6], ['fe16-91-cs', 7], ['fe16-92-cs', 8],
    ])
    expect(FE16_MAP_SET.routes!.maps('Cindered Shadows')).toEqual(cs)
    for (const m of cs) expect(m.difficulties, m.id).toEqual(['Normal', 'Hard'])
    // Its maps' grids are the DLC's own (the base game's are placeholders): the Abyss is 25 by 29.
    expect([map('fe16-86-cs').width, map('fe16-86-cs').height]).toEqual([25, 29])
  })

  it('fields the foes Fire Emblem Wiki counts at the start of each battle, on Normal and Hard', () => {
    const WIKI: Record<string, number[]> = {
      'fe16-86-cs': [25, 27], 'fe16-87-cs': [10, 11], 'fe16-88-cs': [24, 30], 'fe16-89-cs': [0, 0], 'fe16-90-cs': [30, 35],
      'fe16-91-cs': [24, 32], 'fe16-92-cs': [1, 1],
    }
    for (const m of cs) expect(red(m).slice(0, 2), m.id).toEqual(WIKI[m.id])
    // Ambush in the Arena: the Ashen Wolves fight beside Byleth.
    expect(map('fe16-87-cs').forced?.map((f) => f.name)).toEqual(['Yuri', 'Balthus', 'Constance', 'Hapi'])
    expect(map('fe16-86-cs').units.find((u) => u.name === 'Yuri')?.note).toMatch(/^Lv \d+ \(Hard \d+\)/)
  })
})

describe("Three Houses' auxiliary battles", () => {
  const aux = FE16_MAPS.filter((m) => m.route === 'Auxiliary')
  it('lists the 25 auxiliary battles (scenarios 61-85) in a dropdown of their own on every route', () => {
    expect(aux.map((m) => m.id)).toEqual(Array.from({ length: 25 }, (_, k) => `fe16-a${61 + k}`))
    for (const r of ['Crimson Flower', 'Silver Snow', 'Azure Moon', 'Verdant Wind']) {
      expect(FE16_MAP_SET.routes!.third!.maps(r), r).toEqual(aux)
    }
    expect(map('fe16-a61').title).toBe('Battle in the Outskirts')
  })

  it("draws their foes where they stand, picked at random each time, with their slots and the part of the game that offers them", () => {
    for (const m of aux) {
      for (const u of m.units) {
        expect(['Random foe', 'Random monster'], `${m.id} ${u.name}`).toContain(u.name)
        expect(u.carries, m.id).toBeUndefined()
      }
    }
    // Ten slots of yours and fifteen foes (four monsters where monsters alone fight); the Expansion Pass's seven slots.
    expect([map('fe16-a61').starts.length, map('fe16-a61').units.length]).toEqual([10, 15])
    expect([map('fe16-a69').starts.length, map('fe16-a69').units.length]).toEqual([10, 4])
    expect(map('fe16-a81').starts).toHaveLength(7)
    // (Which part offers each is Fire Emblem Wiki's list of auxiliary battle maps: the README.)
    expect(map('fe16-a61').notes[0]).toBe('Offered on free days (the Battle menu) during Part I (White Clouds) only.')
    expect(map('fe16-a72').notes[0]).toBe('Offered on free days (the Battle menu) during Part II only.')
    expect(map('fe16-a81').notes[0]).toContain('with the Expansion Pass')
    // Their commander still drops its record's Bullion.
    expect(map('fe16-a61').units.find((u) => u.drops)?.drops).toEqual(['Bullion'])
  })

  it("gives the rare monsters' Rusted weapons as sources (Fire Emblem Wiki): the legendary ones once", () => {
    const lines = FE16_ITEM_SOURCES['Rusted Bow (Parthia)'].filter((x) => x.mapId.startsWith('fe16-a'))
    expect(lines.length).toBeGreaterThan(0)
    expect(lines[0].text).toBe('Dropped by a rare monster (King of Wings) at random, only once')
    expect(FE16_ITEM_SOURCES['Rusted Sword (Silver Sword)'].some((x) => x.text === 'Dropped by a rare monster (King of Fangs or Wings) at random')).toBe(true)
  })

  it('opens each in the spoiler walk with the free days of its part: Chapter 2, or Chapter 13 for Part II alone', () => {
    const am = walkFork(FE16_FORK, 'bl').story
    expect(am.opensAt!('fe16-a61')).toBe(am.maps.findIndex((m) => m.id === 'fe16-2'))
    expect(am.opensAt!('fe16-a72')).toBe(am.maps.findIndex((m) => m.id === 'fe16-13-am'))
  })
})

describe("Three Houses' White Clouds weapons", () => {
  it('lists only what something gives, a unit carries or a foe holds', () => {
    for (const w of FE16_LISTED) expect(FE16_ITEM_SOURCES[w.name]?.length, w.name).toBeGreaterThan(0)
  })

  it("gives the lords' and students' starting weapons and the Sword of the Creator after Chapter 4", () => {
    expect(FE16_ITEM_SOURCES['Iron Bow']).toContainEqual({ mapId: 'fe16-0', kind: 'kit', text: 'Carried by Claude from the start' })
    expect(FE16_ITEM_SOURCES['Sword of the Creator']).toEqual(
      ['be', 'bl', 'gd'].map((h) => ({ mapId: `fe16-4-${h}`, kind: 'event-later', text: 'Given when the battle is won' })),
    )
  })

  it("reads the record's stats and effectiveness", () => {
    expect(weapon('Iron Sword')).toMatchObject({ rank: 'E', mt: 5, hit: 90, crit: 0, wt: 5, uses: 40 })
    expect(weapon('Armorslayer')?.effective).toEqual(['armour'])
    expect(weapon('Iron Gauntlets')?.rules).toContain('Strikes twice when its wielder starts the fight')
  })

  it("names each Rusted weapon for what the blacksmith forges it into (the Holy Tomb's reward)", () => {
    // fixed_shopdata.bin section 4: Rusted Bow record 111 is forged into a Silver Bow. The script gives it when no Crest Stone is
    // carried off, and again when 11 to 19 are.
    expect(weapon('Rusted Bow (Silver Bow)')).toMatchObject({ mt: 0, hit: 30, rules: ['The blacksmith forges it into a Silver Bow'] })
    expect(FE16_ITEM_SOURCES['Rusted Bow (Silver Bow)'].filter((s) => s.mapId === 'fe16-11-be').map((s) => s.text)).toEqual([
      'Given when the battle is won, if no Crest Stone is carried off the map',
      'Given when the battle is won, if 11 to 19 Crest Stones are carried off the map',
    ])
  })
})

describe("Three Houses' relics and the rest: every way the files (and, where they're silent, Fire Emblem Wiki) give a weapon", () => {
  const src = (name: string) => FE16_ITEM_SOURCES[name] ?? []

  it('gives every relic you can have a way to get it on some route, and keeps the ones only foes hold foe-only', () => {
    const obtainable = [
      'Sword of the Creator', 'Sublime Creator Sword', 'Thunderbrand', 'Areadbhar', 'Failnaught', 'Aymr', 'Lance of Ruin', 'Lúin',
      'Crusher', 'Freikugel', 'Blutgang', 'Spear of Assal', 'Scythe of Sariel', 'Sword of Begalta', 'Sword of Moralta', 'The Inexhaustible',
      'Cursed Ashiya Sword', 'Axe of Ukonvasara', 'Bow of Zoltan', 'Sword of Zoltan', 'Axe of Zoltan', 'Tathlum Bow', 'Vajra-Mushti',
      'Blessed Lance', 'Cursed Ashiya Sword+', 'Bow of Zoltan+',
    ]
    for (const name of obtainable) {
      expect(weapon(name), name).toBeDefined()
      expect(weapon(name)!.foeOnly, name).toBeUndefined()
    }
    // Fire Emblem Wiki: unobtainable, each wielded by a foe alone (Rhea and Edelgard, Kronya, Nemesis and the Elites of Verdant Wind's
    // last battle).
    const foes = ['Sword of Seiros', 'Athame', 'Dark Creator Sword', 'Dark Thunderbrand', 'Dark Lance of Ruin', 'Areadbhar Γ', 'Lúin Δ',
      'Freikugel Λ', 'Dark Crusher', 'Failnaught Τ']
    for (const name of foes) expect(weapon(name)?.foeOnly, name).toBe(true)
    // Unused (the wiki): nothing gives them and no foe holds them, so they aren't listed.
    for (const name of ['Ridill', 'Dark Blutgang']) expect(weapon(name), name).toBeUndefined()
  })

  it("reads the scenes that hand weapons over (the talk events' opcode 95), each on the maps it follows", () => {
    expect(src('Lance of Ruin')).toEqual([
      { mapId: 'fe16-5', kind: 'event-later', text: 'Given to Sylvain at the end of the chapter, if he is in your army and you refuse to give the lance to Rhea' },
      { mapId: 'fe16-p46', kind: 'event-later', text: "Given at the end of the paralogue, if Sylvain didn't take it in Chapter 5" },
    ])
    expect(src('Areadbhar')).toEqual([{ mapId: 'fe16-15-am', kind: 'event-later', text: 'Given to Dimitri by Rodrigue at the end of the chapter' }])
    expect(src('Failnaught')).toEqual([
      { mapId: 'fe16-23-am', kind: 'event-later', text: 'Given by Claude at the end of the chapter' },
      { mapId: 'fe16-13-vw', kind: 'kit', text: 'Carried by Claude from Part II' },
    ])
    expect(src('Aymr')).toEqual([{ mapId: 'fe16-32-cf', kind: 'kit', text: 'Carried by Edelgard from Part II' }])
    // The paralogues' closing scenes (TALK_EV03_{2k + 1} after paralogue 38 + k; the update's TALK_EV06_003 after Black Market Scheme).
    const closing = { kind: 'event-later', text: 'Given at the end of the paralogue' }
    expect(src('Sword of Begalta')).toEqual([{ mapId: 'fe16-p41', ...closing }])
    expect(src('Crusher')).toEqual([{ mapId: 'fe16-p48', ...closing }])
    expect(src('Lúin')).toEqual([{ mapId: 'fe16-p49', ...closing }])
    expect(src('The Inexhaustible')).toEqual([{ mapId: 'fe16-p52', ...closing }])
    expect(src('Blutgang')).toEqual([{ mapId: 'fe16-p56', ...closing }])
    expect(src('Freikugel')).toEqual([{ mapId: 'fe16-p57', ...closing }])
    expect(src('Spear of Assal')).toEqual([{ mapId: 'fe16-p58', ...closing }])
    expect(src('Vajra-Mushti')).toContainEqual({ mapId: 'fe16-p93', ...closing })
    expect(src('Scythe of Sariel')).toEqual([
      { mapId: 'fe16-p47', kind: 'event-later', text: 'Given at the end of the paralogue, if Caspar defeated the Death Knight' },
      // persondata section 6 by the person's playable index (+32): record 43 is Jeritza's.
      { mapId: 'fe16-32-cf', kind: 'kit', text: 'Carried by Jeritza on joining' },
    ])
    expect(src('Blessed Lance').filter((s) => s.kind === 'event-later').map((s) => s.mapId)).toEqual(['fe16-7-be', 'fe16-7-bl', 'fe16-7-gd'])
    // The faculty and knights bring their gear from the first chapter a house can recruit them (file 360's RecruitTalk checks):
    // Catherine from Chapter 4 for the Blue Lions and the Golden Deer, on Silver Snow from 12, never the Black Eagles before it or
    // Crimson Flower; Cyril the same from Chapter 5, which every house fights, so from each house's Chapter 4 on ('-later').
    expect(src('Thunderbrand').filter((s) => s.kind === 'kit')).toEqual([
      { mapId: 'fe16-4-bl', kind: 'kit', text: 'Carried by Catherine on joining' },
      { mapId: 'fe16-4-gd', kind: 'kit', text: 'Carried by Catherine on joining' },
      { mapId: 'fe16-12-ss', kind: 'kit', text: 'Carried by Catherine on joining' },
    ])
    expect(src('Iron Axe').filter((s) => s.text === 'Carried by Cyril on joining').map((s) => [s.mapId, s.kind])).toEqual([
      ['fe16-4-bl', 'kit-later'], ['fe16-4-gd', 'kit-later'], ['fe16-12-ss', 'kit'],
    ])
    // Shamir from Chapter 5 in every house.
    expect(src('Iron Bow').filter((s) => s.text === 'Carried by Shamir on joining').map((s) => s.mapId)).toEqual(['fe16-5'])
    // A change mid-battle counts from the next chapter (the audit, 2026-12-14).
    expect(src('Sublime Creator Sword')).toEqual([
      { mapId: 'fe16-10', kind: 'event-later', text: "Byleth's Sword of the Creator becomes it once Kronya is defeated" },
    ])
  })

  it("gives Ambush at Ailell's Sword of Moralta when Byleth talks with Rodrigue, on Azure Moon alone (the battle's talk list)", () => {
    // A talk's gift mid-battle counts from the next chapter (the ruleset's talk-later).
    expect(src('Sword of Moralta')).toEqual([{ mapId: 'fe16-15-am', kind: 'event-later', text: 'Given when Byleth talks with Rodrigue' }])
    expect(map('fe16-15-am').notes).toContain('When Byleth talks with Rodrigue: Sword of Moralta.')
    expect(map('fe16-15-ss').notes.join(' ')).not.toContain('Sword of Moralta')
  })

  it('reads the chests (the .bai past its unit tables): on a chest tile on the map, and a source', () => {
    const chests = FE16_MAPS.flatMap((m) => m.objects.filter((o) => o.type === 'chest').map((o) => ({ m, o })))
    expect(chests.length).toBeGreaterThan(50)
    for (const { m, o } of chests) expect(terrainInfo(m, terrainAt(m, o.tile)).name, `${m.id} ${o.tile}`).toBe('Chest')
    // Fire Emblem Wiki's chests: Chapter 13 (Silver Snow, Azure Moon, Verdant Wind), the Bow of Zoltan on every route.
    expect(map('fe16-13-am').objects).toContainEqual({ type: 'chest', tile: [24, 14], contents: 'Cursed Ashiya Sword' })
    expect(map('fe16-13-am').objects).toContainEqual({ type: 'chest', tile: [24, 5], contents: 'Axe of Ukonvasara' })
    for (const r of ['ss', 'am', 'vw']) {
      expect(src('Cursed Ashiya Sword')).toContainEqual({ mapId: `fe16-13-${r}`, kind: 'chest', text: 'In a chest' })
      expect(src('Axe of Ukonvasara')).toContainEqual({ mapId: `fe16-13-${r}`, kind: 'chest', text: 'In a chest' })
    }
    expect(src('Bow of Zoltan').map((s) => s.mapId)).toEqual(['fe16-32-cf', 'fe16-26-ss', 'fe16-27-am', 'fe16-26-vw'])
    // An item from 1400 is named (5056 + item - 1400): Paralogue Legend of the Lake's 1469 is Umbral Steel.
    expect(map('fe16-p52').objects).toContainEqual({ type: 'chest', tile: [20, 26], contents: 'Umbral Steel' })
  })

  it("sells the Pagan Altar's weapons, a limited offer only where a level adds to it", () => {
    expect(src('Venin Edge')).toContainEqual({
      mapId: 'fe16-0', kind: 'town-shop-later', text: "Sold for renown at the Abyss's Pagan Altar (the Expansion Pass) once it reaches level 2",
    })
    // The Rapier: one at level 1, three at level 2 (two more); the armory's Levin Sword one at level 2 and none more at 3.
    expect(src('Rapier').filter((s) => s.kind === 'town-shop-later').map((s) => s.limited)).toEqual([1, 2])
    // The armory reaches level 2 with Chapter 8's month (fixed_lobby_common.bin section 0's +9, every route the same).
    expect(src('Levin Sword').filter((s) => s.text.startsWith("Sold at the monastery's armory"))).toEqual([
      { mapId: 'fe16-8', kind: 'town-shop', text: "Sold at the monastery's armory once it reaches level 2", limited: 1 },
    ])
  })

  it('names a map for every source, and forges only from a base you can have', () => {
    const ids = new Set(FE16_MAPS.map((m) => m.id))
    for (const [name, lst] of Object.entries(FE16_ITEM_SOURCES)) for (const s of lst) expect(ids.has(s.mapId), `${name} ${s.mapId}`).toBe(true)
    // Cindered Shadows' scrap heap: a Rusted Sword forged into an Iron Sword, forged there (not at the main story's Chapter 5).
    expect(src('Rusted Sword (Iron Sword)')).toEqual([
      { mapId: 'fe16-87-cs', kind: 'gift', text: 'Found in the scrap heap', difficulties: ['Normal', 'Hard'] },
    ])
    expect(src('Iron Sword')).toContainEqual({
      mapId: 'fe16-87-cs', kind: 'forge', text: 'Forged from a Rusted Sword (Iron Sword) at the blacksmith (professor level E+): 210 gold and 2 Smithing Stone',
    })
  })
})

describe("Three Houses' rare things to steal", () => {
  /** Every unit on every map with the group it arrives in: start units, reinforcements and stand-ins. */
  const everyUnit = FE16_MAPS.flatMap((m) =>
    [...m.units, ...(m.reinforcements ?? []).flatMap((g) => g.units)].map((u) => ({ m, u })),
  )
  const marked = everyUnit.filter(({ u }) => u.steal)
  const steal = (id: string, name: string) =>
    everyUnit.filter(({ m, u }) => m.id === id && u.name === name && u.steal).map(({ u }) => u.steal)
  // What the shops keep in regular stock (availability 1, renewed at every shop update), as Fire Emblem Wiki's shop lists give them:
  // the monastery's armory and item shop, Anna's shop (her unlimited stock) and the Abyss's Pagan Altar.
  const REGULAR_STOCK = [
    'Leather Shield', 'Iron Shield', 'Steel Shield', 'Vulnerary', 'Concoction', 'Antitoxin', 'Pure Water', 'Torch', 'Door Key',
    'Chest Key', 'Beginner Seal', 'Intermediate Seal', 'Advanced Seal', 'Elixir', 'Master Seal', 'Silver Shield', 'Master Key',
    'Abyssian Exam Pass',
  ]

  it('lists only what the unit carries and does not drop, on foes alone, never on a random foe', () => {
    expect(marked.length).toBeGreaterThan(0)
    for (const { m, u } of marked) {
      const at = `${m.id} ${u.name} ${u.tile}`
      expect(u.steal!.length, at).toBeGreaterThan(0)
      for (const item of u.steal!) {
        expect(u.carries, at).toContain(item)
        expect(u.drops ?? [], at).not.toContain(item)
      }
      // A thief steals from the red and third armies (0xca560), never from a green unit or one that joins you.
      expect(u.type, at).not.toBe('ally')
      expect(u.talk?.startsWith('Recruit') ?? false, at).toBe(false)
    }
    for (const { m, u } of everyUnit) expect(u.standIn?.steal, `${m.id} ${u.name}`).toBeUndefined()
    expect(marked.filter(({ m }) => m.route === 'Auxiliary')).toEqual([])
  })

  it('never lists a weapon, a relic, something used up at once, or anything a shop keeps in regular stock', () => {
    const weapons = new Set(FE16_LISTED.map((w) => w.name))
    const items = new Set(marked.flatMap(({ u }) => u.steal!))
    for (const item of items) {
      // Steal's item check (0x40cb80) refuses a record of type below 8 (the weapons and spells) and the regalia (+22 bit 0x40).
      expect(weapons.has(item), item).toBe(false)
      expect(REGULAR_STOCK, item).not.toContain(item)
    }
    for (const relic of ['Aegis Shield', 'Ochain Shield', 'Seiros Shield', 'Caduceus Staff', 'Rafail Gem', 'Fetters of Dromi']) {
      expect(items.has(relic), relic).toBe(false)
    }
    // Only Anna's one-off stat boosters, rings and Hexlock Shields, the Pagan Altar's one-off staff, and what no shop sells.
    expect([...items].sort()).toEqual([
      'Accuracy Ring', 'Aurora Shield', 'Critical Ring', 'Dark Seal', 'Energy Drop', 'Evasion Ring', 'Goddess Icon', 'Goddess Ring',
      'Hexlock Shield', 'Lampos Shield', 'Magic Staff', 'Prayer Ring', 'Seraph Robe', 'Speed Ring',
    ])
    // (Among them The Great Bridge Coup's Acheron, once on each route that fights it: SpawnSpooky places him.)
    expect(marked).toHaveLength(52)
  })

  it("marks the foes Fire Emblem Wiki's item pages list as ones to steal from", () => {
    // Energy Drop, Goddess Icon and Seraph Robe: Insurmountable's Wyvern Lord, Bow Knight and other Wyvern Lord, The Silver Maiden's
    // Paladin, Fortress Knight and War Master, The Sleeping Sand Legend's Sniper and two Warlocks.
    expect(steal('fe16-p40', 'Wyvern Lord').sort()).toEqual([['Energy Drop'], ['Seraph Robe']])
    expect(steal('fe16-p40', 'Bow Knight')).toEqual([['Goddess Icon']])
    expect(steal('fe16-p39', 'Paladin')).toEqual([['Energy Drop']])
    expect(steal('fe16-p39', 'Fortress Knight')).toEqual([['Goddess Icon']])
    expect(steal('fe16-p39', 'War Master')).toEqual([['Seraph Robe']])
    expect(steal('fe16-p41', 'Sniper')).toEqual([['Energy Drop']])
    expect(steal('fe16-p41', 'Warlock').sort()).toEqual([['Goddess Icon'], ['Seraph Robe']])
    // The shields no shop sells: Nader's and Ladislava's Aurora Shield, Gwendal's Lampos Shield.
    expect(steal('fe16-p40', 'Nader')).toEqual([['Aurora Shield']])
    expect(steal('fe16-16-am', 'Ladislava')).toEqual([['Aurora Shield']])
    expect(steal('fe16-15-vw', 'Gwendal')).toEqual([['Lampos Shield']])
    // The mock battle's leaders: Edelgard's Accuracy Ring, Dimitri's and Claude's Evasion Rings.
    expect(steal('fe16-7-bl', 'Edelgard')).toEqual([['Accuracy Ring']])
    expect(steal('fe16-7-be', 'Claude')).toEqual([['Evasion Ring']])
    // The Face Beneath's Death Knight: the Accuracy Ring (the wiki's chapter page), not the Dark Seal he drops or his Elixir.
    expect(steal('fe16-p47', 'Death Knight')).toEqual([['Accuracy Ring']])
    // The Great Bridge Coup's arriving Acheron: 'Evasion Ring: Steal from Acheron (reinforcement)' on every route that fights it.
    for (const r of ['ss', 'am', 'vw']) expect(steal(`fe16-16-${r}`, 'Acheron'), r).toEqual([['Evasion Ring']])
    // Cindered Shadows' Ambush in the Arena: the arriving Death Knight's Dark Seal and Warlock's Goddess Ring.
    expect(steal('fe16-87-cs', 'Death Knight')).toEqual([['Dark Seal']])
    expect(steal('fe16-87-cs', 'Warlock')).toEqual([['Goddess Ring']])
    // Silver Snow's last battle: seven Hexlock Shields, three more on Hard and Maddening (the wiki's ten).
    const hexlocks = everyUnit.filter(({ m, u }) => m.id === 'fe16-28-ss' && u.steal?.includes('Hexlock Shield')).map(({ u }) => u)
    expect([hexlocks.length, hexlocks.filter((u) => !u.difficulties).length]).toEqual([10, 7])
    // A Master Seal isn't rare (Anna keeps them in stock): Crimson Flower's Lysithea holds one and isn't marked.
    const lysithea = map('fe16-33-cf').units.find((u) => u.name === 'Lysithea')!
    expect(lysithea.carries).toContain('Master Seal')
    expect(lysithea.steal).toBeUndefined()
  })
})

describe("Three Houses' SpawnSpooky arrivals (bsi action 620: the unit on the action's own tile)", () => {
  /** The units arriving on a difficulty, each with its group's time on that difficulty. */
  const arrivals = (m: ChapterMap, d: Difficulty) =>
    (m.reinforcements ?? []).flatMap((g) =>
      g.units.filter((u) => on(u, d)).map((u) => ({ ...u, when: typeof g.when === 'string' ? g.when : g.when?.[d], areas: g.areas })),
    )

  it("brings Acheron to The Great Bridge Coup where the script puts him, with Fire Emblem Wiki's group, levels and Evasion Ring", () => {
    for (const r of ['ss', 'am', 'vw']) {
      const m = map(`fe16-16-${r}`)
      // Not on the map at the start: he arrives (the spoiler block hides him until then).
      expect(m.units.some((u) => u.name === 'Acheron'), r).toBe(false)
      const g = m.reinforcements!.find((x) => x.units.some((u) => u.name === 'Acheron'))!
      // SpawnSpooky (21, 27, 10, 5, 1): grid (27, 10), the app's (28, 10); his record stands one tile east, (28, 10) of the grid.
      expect(g.units.find((u) => u.name === 'Acheron'), r).toMatchObject({
        type: 'boss', tile: [28, 10], note: 'Lv 33 (Hard 34, Maddening 40) Warlock', carries: ['Evasion Ring'], steal: ['Evasion Ring'],
      })
      // The wiki: 'Acheron ... 3 Armored Knights ... 2 Paladins', after a unit reaches column 17 or passes the L-shaped wall. The
      // script's other branch (after Ladislava's defeat or a battle with Ferdinand, as a unit's action ends) is a phase start's event
      // testing an action's end: left out (README).
      expect(g.units.map((u) => u.name).sort(), r).toEqual(['Acheron', 'Armored Knight', 'Armored Knight', 'Armored Knight', 'Paladin', 'Paladin'])
      expect(g.when, r).toBe('At the start of the enemy phase with one of your units in the marked areas')
      expect(g.areas?.map((a) => a.rect), r).toEqual([[1, 1, 17, 20], [18, 1, 22, 11]])
    }
  })

  it("adds Chapter 10's warped-in soldiers and beasts once Kronya falls: Fire Emblem Wiki's +10, +13 and +13", () => {
    const m = map('fe16-10')
    expect(DIFFS.map((d) => arrivals(m, d).length)).toEqual([10, 13, 13])
    expect(arrivals(m, 'Normal').every((u) => u.when === 'Once Kronya is defeated')).toBe(true)
    // The wiki's 'Steel Axe: Dropped by enemy Armored Knight (reinforcement)'.
    expect(FE16_ITEM_SOURCES['Steel Axe']).toContainEqual({
      mapId: 'fe16-10', kind: 'drop-later', text: 'Dropped by a foe Armored Knight, arriving mid-chapter',
    })
  })

  it("lands Nader and his Wyvern Lords with Capturing Derdriu's first wave, as Fire Emblem Wiki counts it", () => {
    const m = map('fe16-33-cf')
    const landing = (d: Difficulty) => arrivals(m, d).filter((u) => u.when === 'At the start of the enemy phase')
    // Nader, 4 (Normal), 5 (Hard) or 6 (Maddening) Bow Knights and 4 or 5 Wyvern Lords.
    expect(DIFFS.map((d) => landing(d).length)).toEqual([9, 10, 12])
    expect(landing('Normal').find((u) => u.name === 'Nader')).toMatchObject({ tile: [25, 19], drops: ['Aurora Shield'] })
  })

  it("sends Saving Derdriu's Imperial soldiers on the tiles the wiki gives once Hilda (or the green War Master standing in) falls", () => {
    const m = map('fe16-23-am')
    const g = m.reinforcements!.filter((x) => x.units.some((u) => u.name === 'Fortress Knight' || u.name === 'Falcon Knight'))
    const when = 'Once Hilda or the green War Master at (18, 24) is defeated'
    expect(g.map((x) => x.when)).toEqual([when, { Hard: when, Maddening: when }])
    // The wiki's (16, 4), (15, 4), (16, 8), (15, 8) in the grid's own coordinates; the Falcon Knights' (18, 2) and (19, 9) come on Hard
    // and Maddening by the script (the wiki: Maddening only).
    expect(g[0].units.map((u) => [u.name, u.tile])).toEqual([
      ['Fortress Knight', [17, 26]], ['Hero', [16, 26]], ['Fortress Knight', [17, 22]], ['Hero', [16, 22]],
    ])
    expect(g[1].units.map((u) => [u.name, u.tile, u.difficulties])).toEqual([
      ['Falcon Knight', [19, 28], ['Hard', 'Maddening']], ['Falcon Knight', [20, 21], ['Hard', 'Maddening']],
    ])
  })

  it("adds Crimson Flower's Golems to Rhea's soldiers: Fire Emblem Wiki's 12 (Normal and Hard) and 16 (Maddening)", () => {
    const m = map('fe16-31-cf')
    const soldiers = (d: Difficulty) =>
      arrivals(m, d).filter((u) => u.when === 'Once Flayn, Seteth and Gilbert are defeated; turn 11' && u.name !== 'Rhea')
    expect(DIFFS.map((d) => soldiers(d).length)).toEqual([12, 12, 16])
    expect(soldiers('Normal').filter((u) => u.name === 'Golem').map((u) => [u.tile, u.size])).toEqual([[[12, 25], 2], [[13, 22], 2]])
  })

  it("says what opens Search for the Chalice's groups: the Magic Seals (fixed_gimmick.bin), the area or the Golem, the Golem chain", () => {
    const m = map('fe16-88-cs')
    const whens = m.reinforcements!.map((g) => g.when)
    // The western and central Magic Seals (records 84 and 85: grid (0, 28) and (9, 29)).
    expect(whens).toContain('Once the Magic Seal at (1, 2) is used')
    expect(whens).toContain('Once the Magic Seal at (10, 1) is used')
    // The wiki's 'After defeating the southeastern Golem': the script's other way in, a unit in the area, is an 'or'.
    expect(whens).toContain('At the start of the enemy phase with one of your units in the marked area or once the foe Golem at (16, 15) is defeated')
    // A Golem from the southern border on turn 3, another each time the one before it there falls: twice on Normal, four times on Hard
    // (the wiki: every odd-numbered turn, endlessly).
    // Each also checks that Simone stands and that neither Magic Seal's event has run: what stops them, said once at the end.
    const unless = ', unless Simone is defeated or the Magic Seal at (10, 1) or (1, 2) is used first'
    expect(whens).toContainEqual({
      Normal: 'Turn 3, the enemy phase; at the start of the enemy phase, once the foe Golem at (6, 2) is defeated' + unless,
      Hard: 'Turn 3, the enemy phase; at the start of the enemy phase, once the foe Golem at (6, 2) is defeated (3 times)' + unless,
    })
    // The wiki's +12 that aren't the Golem chain.
    expect(arrivals(m, 'Normal').filter((u) => !(u.name === 'Golem' && u.tile[1] === 2))).toHaveLength(12)
  })

  it('places the Cindered Shadows arrivals the script warps in, and words the moment condition 400 tests as during a phase', () => {
    expect(arrivals(map('fe16-86-cs'), 'Normal').find((u) => u.name === 'Giant Crawler')).toMatchObject({
      tile: [18, 5], size: 2, when: 'As soon as one of your units enters the marked areas',
    })
    // A Beast in the Cathedral's Verrat beside the Umbral Beast (the wiki: at the start of enemy phase 1), after an event of trigger
    // 18000 whose condition 400 tests another moment than a phase's start.
    expect(arrivals(map('fe16-92-cs'), 'Normal').filter((u) => u.when === 'During your phase').map((u) => [u.name, u.tile])).toEqual([
      ['Verrat', [6, 11]],
    ])
    // (After the last wave, each 4 turns after the one before, counted from the turn action 560 stores as it comes, or once every foe
    // is defeated after it: Fire Emblem Wiki's 'upon defeating the first wave', 'the second wave'...)
    expect(arrivals(map('fe16-87-cs'), 'Normal').find((u) => u.name === 'Death Knight')?.when).toBe(
      'During the enemy phase, once Group 3 has arrived',
    )
    // A Harrowing Escape: the Warlock and Assassin once all your units are past the first gate (the wiki: 'after all player units reach
    // the first checkpoint').
    expect(arrivals(map('fe16-89-cs'), 'Normal').filter((u) => u.name === 'Warlock' && u.tile.join() === '2,7').map((u) => u.when)).toContain(
      'Once none of your units is left in the marked areas, then every other turn after, until an event in the chapter stops them; once none of your units is left in the marked areas',
    )
  })

  it('never shows an end scene (what runs once the battle is won, DidCompleteMap) as an arrival, nor a unit off the grid', () => {
    // Ambush in the Arena's closing scene brings Aelfric; Besieged in the Chapel Ruins' its Dark Bishops: neither is a unit on the map.
    expect(arrivals(map('fe16-87-cs'), 'Normal').some((u) => u.name === 'Aelfric' || u.name === 'Yuri')).toBe(false)
    expect(arrivals(map('fe16-90-cs'), 'Normal').some((u) => u.name === 'Dark Bishop')).toBe(false)
    for (const m of FE16_MAPS) {
      for (const d of m.difficulties ?? DIFFS) {
        for (const u of arrivals(m, d)) {
          expect(u.tile[0] >= 1 && u.tile[0] <= m.width && u.tile[1] >= 1 && u.tile[1] <= m.height, `${m.id} ${u.name} ${u.tile}`).toBe(true)
        }
      }
    }
  })
})

describe("Three Houses' arrival times, read from the script's condition trees", () => {
  /** Each group's time on a difficulty, by the names of its units. */
  const times = (id: string, d: Difficulty = 'Normal') =>
    (map(id).reinforcements ?? []).map((g) => ({
      names: g.units.map((u) => u.name).sort().join(),
      when: typeof g.when === 'string' ? g.when : g.when?.[d],
    }))
  const at = (id: string, names: string, d: Difficulty = 'Normal') => times(id, d).find((g) => g.names === names)?.when

  it("says an 'or' as 'or', with each way whole (Fire Emblem Wiki's chapter pages)", () => {
    // 'Upon entering the warp nexus ..., or upon opening the door to it'.
    expect(at('fe16-6', 'Archer,Archer,Cavalier,Cavalier,Cavalier,Cavalier')).toBe(
      'As soon as one of your units enters the marked area or once the door at (22, 13) is opened',
    )
    // Lorenz's group: event 14 (Ladislava's defeat, or a battle with Ferdinand or the Imperial General standing in for him). The
    // script's other way, after an event that is switched off, can't happen.
    expect(at('fe16-16-ss', 'Lorenz,Mage,Mage,Priest')).toBe(
      'Once Ferdinand or the foe Paladin at (5, 19) has fought, or once Ladislava is defeated',
    )
    // 'On turn 10, or after any player unit ... ending their turn within three tiles of Mercedes or Caspar'.
    expect(at('fe16-p47', 'Dark Knight,Dark Knight,Hero,Hero,Sniper,Sniper')).toBe(
      'Turn 10, the enemy phase, or once one of your units has come within 3 tiles of Mercedes or Caspar',
    )
    // 'After a player unit ends their turn within two spaces of Duke Gerth, or upon defeating Myson'.
    expect(times('fe16-p94').some((g) => g.when?.endsWith('within 2 tiles of Duke Gerth, or once Myson is defeated'))).toBe(true)
    // 'After reaching one of the shoals or bridges, or upon defeating Sylvain or his replacement'.
    expect(at('fe16-36-cf', 'Fortress Knight,Fortress Knight,Mercedes')).toBe(
      'At the start of the enemy phase, once one of your units has entered the marked areas, or once Sylvain or the foe Great Knight ' +
        'at (25, 11) is defeated',
    )
    // 'Turn 10 or upon any player unit entering the northwest regions'.
    expect(at('fe16-p48', 'Fortress Knight,Fortress Knight,Paladin,Paladin')).toBe(
      'Turn 10 or once one of your units has entered the marked areas',
    )
  })

  it('says what an arrival needs together as one, and a defeat that stands for every foe it names (Crimson Flower 12)', () => {
    // 'After Gilbert, Flayn, and Seteth are defeated, or ... of turn 11 if one of them has not been defeated yet'. What stops the turn-11
    // way (all three defeated) is, as a set, the other way in: not said again.
    expect(at('fe16-31-cf', 'Rhea')).toBe('Once Flayn, Seteth and Gilbert are defeated; turn 11')
    // 'Upon all the southeast Fortress Knights being defeated'.
    const all = 'Once the 4 foe Fortress Knights at (24, 5), (22, 5), (21, 4) and (21, 2) are defeated'
    expect(times('fe16-p48').some((g) => g.when?.startsWith(all))).toBe(true)
  })

  it('says what stops a one-off arrival where its event checks it: a unit standing, another event not yet run', () => {
    // 'All reinforcements are halted if the Thief Leader is defeated'.
    expect(at('fe16-90-cs', 'Sniper')).toBe('Turn 2, the enemy phase, unless the foe Warrior at (3, 20) is defeated first')
    // 'Fifteen turns after the first wave, or if a unit is in range ... Does not trigger if Dimitri has already been defeated': the
    // turns are counted from the first wave's moment (action 560 stores the turn as one of your units enters its areas).
    expect(at('fe16-36-cf', 'Paladin,Paladin')).toBe(
      '15 turns after one of your units has entered the area from (1, 14) to (30, 30) or the area from (14, 8) to (30, 13) or the area ' +
        'from (16, 7) to (30, 7), the enemy phase, or once one of your units has been in the marked area at the start of the enemy ' +
        'phase, unless Dedue or Dimitri is defeated first',
    )
    // A unit a difficulty doesn't place stands for nothing: Reclaiming the Capital's westernmost Titanus is Hard and Maddening's.
    expect(at('fe16-21-am', 'Sniper')).toBe(
      'Once the foe Grappler at (4, 12), the foe Grappler at (2, 12) and the foe Warlock at (3, 14) are defeated, once one of your ' +
        'units has entered the marked area',
    )
    expect(at('fe16-21-am', 'Sniper', 'Hard')).toMatch(/^Once the foe Titanus at \(4, 16\), /)
    // Every stop reads 'unless ... first' (an event flag's 'unless' is a condition of its own).
    for (const m of FE16_MAPS) {
      for (const g of m.reinforcements ?? []) {
        for (const w of typeof g.when === 'string' ? [g.when] : Object.values(g.when ?? {})) {
          for (const part of w!.split('; ')) {
            if (part.includes(', unless ') && !part.includes('(event flag')) expect(part.endsWith(' first'), `${m.id} ${part}`).toBe(true)
          }
        }
      }
    }
  })

  /** A list of who falls as a set of names, its tiles kept whole: 'Gilbert, Flayn and Seteth are defeated'. */
  const fallen = (words: string) =>
    new Set(words.replace(/ (is|are) defeated$/, '').split(/, (?![^(]*\))| and (?![^(]*\))| or (?![^(]*\))/))
  const parts = (w: string) => w.split('; ')

  it("never says again, as what stops it, a group's other way in, whatever order it names the units in", () => {
    for (const m of FE16_MAPS) {
      for (const g of m.reinforcements ?? []) {
        for (const w of typeof g.when === 'string' ? [g.when] : Object.values(g.when ?? {})) {
          const ways = parts(w!).map((p) => /^Once (.*) (is|are) defeated$/.exec(p.split(', unless ')[0])?.[1]).filter(Boolean)
          for (const p of parts(w!)) {
            const unless = /, unless (.*) first$/.exec(p)?.[1]
            if (!unless || !/ (is|are) defeated$/.test(unless)) continue
            const stop = [...fallen(unless)].sort().join('|')
            for (const way of ways) expect([...fallen(way!)].sort().join('|'), `${m.id} ${w}`).not.toBe(stop)
          }
        }
      }
    }
    // Protecting Garreg Mach: the area way's stops are Flayn's later events, each after the group's other ways in (the defeats, turn
    // 12): not said, so no clause mixes the defeats' 'and' with their 'or'.
    expect(times('fe16-34-cf').filter((g) => g.when?.startsWith('At the start of the enemy phase')).map((g) => g.when)).toContain(
      'At the start of the enemy phase with one of your units in the marked area',
    )
  })

  it("says each 'unless' unambiguously: no clause mixes 'and' with 'or'", () => {
    for (const m of FE16_MAPS) {
      for (const g of m.reinforcements ?? []) {
        for (const w of typeof g.when === 'string' ? [g.when] : Object.values(g.when ?? {})) {
          for (const p of parts(w!)) {
            const unless = /, unless (.*) first$/.exec(p)?.[1]
            // (A list of names joined by 'and' is one clause: 'Gilbert, Flayn and Seteth are defeated'.)
            if (unless) expect(/ (is|are) defeated and | has come and /.test(unless) && / or /.test(unless), `${m.id} ${p}`).toBe(false)
          }
        }
      }
    }
  })

  it("says a unit out of an area as leaving it (MovedSpecificUnitInRectangle's seventh argument, 0x5451b8)", () => {
    // Black Market Scheme: 'Turn 6 (Normal/Hard) ..., or after the player unit southeast of the church leaves their starting area'.
    expect(at('fe16-p93', 'Assassin,Thief')).toBe('As soon as one of your units leaves the marked area; turn 6')
    // Weathervanes of Fódlan's Annette and Gilbert 'leave the southeast area'; Besieged in the Chapel Ruins' Giant Bird.
    const bird = map('fe16-90-cs').units.find((u) => u.name === 'Giant Bird')
    expect(bird?.note).toMatch(/; as soon as Balthus leaves the area from \(1, 1\) to \(4, 6\), goes for Balthus$/)
  })
})

describe("Three Houses' unit AI, read from the scripts and the program's AI kinds", () => {
  /** Every unit of a map, at the start and arriving, with its note. */
  const units = (id: string) => [...map(id).units, ...(map(id).reinforcements ?? []).flatMap((g) => g.units)]
  const notes = (id: string, name: string) => units(id).filter((u) => u.name === name).map((u) => u.note ?? '')
  const AI = /holds its ground|never moves or attacks|never attacks|goes for|heads for|moves with/

  it('says who a foe goes for, from when, as Fire Emblem Wiki has it', () => {
    // An Inevitable Encounter: 'He and his squad begin moving after the first four Ruffians are defeated' (Normal), 'or he or the
    // Thieves are provoked' (Hard): MoveToUnitAI2 sends them for Byleth, the first of their targets on the map.
    const area = 'at the start of the enemy phase, once one of your units has entered the area from (11, 15) to (21, 20) or '
    expect(notes('fe16-0', 'Kostas')).toEqual([
      `Lv 3 Thief; ${area}the 4 foe Ruffians at (11, 7), (8, 12), (9, 13) and (10, 13) are defeated, goes for Byleth`,
      `Lv 6 Thief; ${area}the 6 foes (4 Ruffians and 2 Thieves) are defeated, goes for Byleth`,
    ])
    // Jeralt: 'Immobile until all enemies but Kostas and his nearby Thieves are defeated'.
    expect(notes('fe16-0', 'Jeralt')[0]).toBe(
      'Lv 3 Paladin; holds its ground until the 4 foe Ruffians at (11, 7), (8, 12), (9, 13) and (10, 13) are defeated, once turn 2 has come',
    )
    // Saving Derdriu: the Heroes that go for Judith, and the soldiers that come once Hilda falls (Claude, then Byleth). Lord Arundel:
    // 'Immobile until any player unit enters the northern area; ignores combat and moves northeast for the first turn after becoming
    // mobile'.
    expect(units('fe16-23-am').filter((u) => u.note?.endsWith('; goes for Judith')).map((u) => u.tile)).toEqual([[9, 16], [12, 19], [13, 20]])
    expect(notes('fe16-23-am', 'Lord Arundel')[0]).toMatch(
      /; holds its ground; .*, heads for \(8, 28\), never attacking; as soon as Lord Arundel enters the area from \(7, 27\) to \(10, 29\), goes for Claude$/,
    )
    const once = (map('fe16-23-am').reinforcements ?? []).filter((g) => g.when === 'Once Hilda or the green War Master at (18, 24) is defeated')
    expect(once.flatMap((g) => g.units).every((u) => u.note?.endsWith('; goes for Claude, then Byleth'))).toBe(true)
    // Weathervanes of Fódlan: 'attacks only Annette once no longer immobile' (MoveToUnitAI2's last argument 0).
    const fk = notes('fe16-p48', 'Fortress Knight').filter((n) => n.includes('Annette'))
    expect(fk.length).toBeGreaterThan(4)
    expect(fk.every((n) => n.endsWith('goes for Annette, attacking no one else'))).toBe(true)
  })

  it('says where a foe heads, and that it holds its ground until then', () => {
    // The Forgotten: 'Immobile until turn 4 or any unit enters the seven-tile square centered on the Onager, at which point he
    // prioritizes escaping'.
    expect(notes('fe16-p46', 'Thief')).toContain(
      'Lv 13; holds its ground; on turn 4 or once one of your units has entered the area from (10, 8) to (16, 14), heads for (23, 1), ' +
        'never attacking',
    )
    // Land of the Golden Deer: 'Immobile until turn 3, at which point he prioritizes escaping via the south'.
    expect(notes('fe16-p54', 'Thief')).toContain(
      'Lv 13 (Hard 14, Maddening 21); holds its ground; on turn 3, heads for the area from (11, 1) to (12, 1), never attacking',
    )
    // Salvation at the Chapel's Nobles never move (their kind's +4 leaves them no Mov).
    expect(new Set(notes('fe16-9', 'Noble'))).toEqual(new Set(['Lv 15; never moves or attacks']))
  })

  it('says it per difficulty where the script does (Chapter 5: the Black Beast goes for Byleth on Maddening)', () => {
    const beast = (map('fe16-5').reinforcements ?? []).flatMap((g) => g.units).filter((u) => u.name === 'Black Beast')
    expect(beast.map((u) => [u.difficulties, u.note])).toEqual([
      [['Normal', 'Hard'], 'Lv 11 (Hard 12) Black Beast; 3 health bars'],
      [['Maddening'], 'Lv 17 Black Beast; 3 health bars; goes for Byleth'],
    ])
    // Gilbert, green: once Miklan falls, he goes for the beast.
    expect(notes('fe16-5', 'Gilbert')).toEqual(['Lv 10 (Hard 11, Maddening 16) Fortress Knight; once Miklan is defeated, goes for the Black Beast'])
  })

  it("leaves the plain ways unsaid, a looter's to its own words, and keeps every note short", () => {
    // A Ruffian that waits until one of your units is in its reach.
    expect(map('fe16-0').units.find((u) => u.name === 'Ruffian' && u.tile[0] === 11)?.note).toBe('Lv 1 (Maddening 4)')
    for (const m of FE16_MAPS) {
      for (const u of [...m.units, ...(m.reinforcements ?? []).flatMap((g) => g.units)]) {
        if (u.looter) expect(AI.test(u.note ?? ''), `${m.id} ${u.name}`).toBe(false)
        // (The AI's words at most 200 characters: a third army's unit says what its army is too.)
        expect((u.note ?? '').length, `${m.id} ${u.name}`).toBeLessThanOrEqual(320)
      }
    }
    // A foe's range (TeamMovedIntoRangeOf, any unit of the team, `0x547200`): True Chivalry's villagers stop while a foe is near, and
    // the Kingdom Soldiers stay with them once one is far.
    expect(notes('fe16-p44', 'Commoner')).toContain(
      'Lv 15 (Hard 16); heads for (1, 4), never attacking; at the start of the allied army\'s phase, once a foe has come within 3 tiles ' +
        'of the green Commoner at (14, 10), never attacks until an event in the chapter',
    )
    expect(notes('fe16-p44', 'Mercenary')).toContain(
      'Lv 15 (Hard 16, Maddening 22); at the start of the allied army\'s phase, once a foe is 4 or more tiles from the green Commoner ' +
        'at (14, 10), moves with the green Commoner at (14, 10) until the green Commoner at (14, 10) is defeated',
    )
  })
})

describe("Three Houses' times: every condition read in the program has words", () => {
  const times = (id: string, d: Difficulty = 'Normal') =>
    (map(id).reinforcements ?? []).map((g) => ({
      names: g.units.map((u) => u.name).sort().join(),
      when: typeof g.when === 'string' ? g.when : g.when?.[d],
      areas: g.areas,
    }))
  const at = (id: string, names: string, d: Difficulty = 'Normal') => times(id, d).find((g) => g.names === names)?.when
  const notes = (id: string, name: string) => map(id).units.filter((u) => u.name === name).map((u) => u.note ?? '')

  it('counts turns from the turn action 560 stores (Foreign Land and Sky, Ambush in the Arena)', () => {
    // 'Two turns after Petra waits on the western stronghold': event 35 stores the turn as she stands on the fort, event 38 checks the
    // turn less it.
    for (const id of ['fe16-p53-cf', 'fe16-p53-ss']) {
      const g = times(id).find((x) => x.names === 'Bishop,Fortress Knight,Fortress Knight')!
      expect(g.when).toBe('2 turns after Petra has entered the marked area, your phase')
      expect(g.areas).toEqual([{ who: 'player', rect: [3, 10, 3, 10] }])
      expect(terrainAt(map(id), [3, 10])).toBe('bb')
    }
    // Each wave 4 turns after the one before, or once every foe is defeated after it: said by its group.
    const waves = (map('fe16-87-cs').reinforcements ?? []).slice(0, 4).map((g) => g.when)
    expect(waves).toEqual([
      'Turn 4, the enemy phase, or once every foe is defeated',
      '4 turns after Group 1 arrives, the enemy phase, or once Group 1 has arrived and every foe is defeated',
      '4 turns after Group 2 arrives, the enemy phase, or once Group 2 has arrived and every foe is defeated',
      'During the enemy phase, once Group 3 has arrived',
    ])
    // Assault on Enbarr: 'Three turns after defeating Dorothea' (the wiki counts the turn she falls on).
    expect(at('fe16-27-am', 'Mortal Savant,Mortal Savant')).toBe('2 turns after Dorothea or the foe Warlock at (5, 17) is defeated, the enemy phase')
  })

  it("says what Crimson Flower 12's Pegasus Knights wait for: turn 11, unless Flayn, Seteth and Gilbert are all defeated", () => {
    // 'On turn 11 if not all three are defeated': after Rhea's turn-11 arrival, whose record the difficulty picks (a wait for an event
    // the difficulty never runs can't be one of the ways in).
    for (const d of DIFFS) {
      const pk = times('fe16-31-cf', d).filter((g) => g.names.includes('Pegasus Knight') && g.when)
      expect(pk.map((g) => g.when), d).toEqual(['Turn 11, unless Gilbert, Flayn and Seteth are defeated first'])
    }
  })

  it("words team battles, ranges, HP, counts, tiles and who's left (Battle of the Eagle and Lion's third army and the rest)", () => {
    // Blue Lions: the Golden Deer 'begin moving if any of the Black Eagles are provoked by a player unit'; the Black Eagles 'two turns
    // after any of the Golden Deer are provoked'.
    expect(notes('fe16-7-bl', 'Raphael')[0]).toMatch(/; at the start of the third army's phase, once one of your units has fought a foe, goes for Edelgard$/)
    expect(notes('fe16-7-bl', 'Hubert')[0]).toMatch(
      /; 2 turns after one of your units has fought a unit of the third army, the enemy phase, goes for Claude$/,
    )
    // War for the Weak: TeamDidBattleAndDefeat, a green unit's.
    expect(at('fe16-p43', 'Armored Knight,Armored Knight')).toBe('Once a green unit has defeated the foe Warrior at (1, 4)')
    // Besieged in the Chapel Ruins: some of a team left (CheckTeamSurvivors) is what stops it.
    expect(at('fe16-90-cs', 'Giant Bird,Giant Wolf,Giant Wolf')).toBe(
      'Once the foe Warrior at (3, 20) is defeated, or once Edelgard has defeated Metodey or Metodey is defeated, unless every unit of ' +
        'the third army and every foe are defeated first',
    )
    // To War at Gronder: 'after Hubert is defeated, and a female Fortress Knight, a Demonic Beast, or Petra is defeated or Edelgard is
    // provoked' (a count each defeat or the battle with Edelgard adds to).
    expect(at('fe16-17-am', 'Leonie,Sniper,Sniper')).toContain(
      'once 2 of these have happened: Hubert is defeated, Bernadetta is defeated, the foe Sniper at (17, 15) is defeated, Petra is ' +
        'defeated, the foe Assassin at (15, 8) is defeated, either foe Demonic Beast at (11, 9) or (6, 12) is defeated or Edelgard has fought',
    )
    // A Harrowing Escape: a count of your units past the checkpoint; The Rite of Rising: a tile one of yours but the Ashen Wolves takes.
    expect(at('fe16-89-cs', 'Fortress Knight')).toBe(
      'Once 2 of your units have entered the area from (17, 16) to (24, 20) or the area from (21, 21) to (24, 29)',
    )
    expect(at('fe16-91-cs', 'Mage')).toBe('As soon as one of your units other than the Ashen Wolves enters the marked areas')
    // Assault on Enbarr: a chest not yet opened is what stops each Assassin.
    expect(times('fe16-27-am').filter((g) => g.names === 'Assassin').map((g) => g.when)).toEqual([
      'At the start of the enemy phase, once Dorothea or the foe Warlock at (5, 17) is defeated, unless the chest at (17, 13) is opened first',
      'At the start of the enemy phase, once Dorothea or the foe Warlock at (5, 17) is defeated, unless the chest at (25, 29) is opened first',
    ])
  })

  it('leaves no mark of an arrival in any time or note, and few notes on an event in the chapter', () => {
    let vague = 0
    for (const m of FE16_MAPS) {
      const text = JSON.stringify([m.units, m.reinforcements, m.joiners])
      expect(/[\u0000-\u0002]/.test(text), m.id).toBe(false)
      for (const u of [...m.units, ...(m.reinforcements ?? []).flatMap((g) => g.units)]) if (u.note?.includes('an event in the chapter')) vague++
    }
    expect(vague).toBeLessThan(400)
  })
})

describe("Three Houses' spoiler walk", () => {
  const WHITE_CLOUDS = (h: string) => [
    'fe16-0', `fe16-1-${h}`, 'fe16-2', 'fe16-3', `fe16-4-${h}`, 'fe16-5', 'fe16-6', `fe16-7-${h}`, 'fe16-8', 'fe16-9', 'fe16-10',
    `fe16-11-${h}`,
  ]
  it('asks for a house after the Prologue; the Blue Lions go on to Azure Moon and the Golden Deer to Verdant Wind', () => {
    expect(FE16_FORK.choices.map((c) => c.id)).toEqual(['be', 'bl', 'gd'])
    expect(walkFork(FE16_FORK, 'bl').story.maps.map((m) => m.id)).toEqual([...WHITE_CLOUDS('bl'), ...PART_TWO['Azure Moon']])
    expect(walkFork(FE16_FORK, 'gd').story.maps.map((m) => m.id)).toEqual([...WHITE_CLOUDS('gd'), ...PART_TWO['Verdant Wind']])
    expect(walkFork(FE16_FORK, 'bl').pending).toBeUndefined()
  })

  it('asks the Black Eagles again at Chapter 12: Crimson Flower or Silver Snow', () => {
    const be = walkFork(FE16_FORK, 'be')
    expect(be.story.maps.map((m) => m.id)).toEqual(WHITE_CLOUDS('be'))
    expect(be.pending?.choices.map((c) => [c.id, c.proceed])).toEqual([
      ['cf', 'Proceed to Chapter 12: Crimson Flower'],
      ['ss', 'Proceed to Chapter 12: Silver Snow'],
    ])
    expect(walkFork(FE16_FORK, 'be/cf').story.maps.map((m) => m.id)).toEqual([...WHITE_CLOUDS('be'), ...PART_TWO['Crimson Flower']])
    expect(walkFork(FE16_FORK, 'be/ss').story.maps.map((m) => m.id)).toEqual([...WHITE_CLOUDS('be'), ...PART_TWO['Silver Snow']])
  })
})

describe("Three Houses' supports", () => {
  it("gives Fire Emblem Wiki's Linked Attack and Gambit Boost bonuses by level, read from the support tables and the program", () => {
    // Fire Emblem Wiki: Linked Attack from one ally (None, C, B, A, S): hit and avoid +3, +5, +7, +10, +15; attack +0-+5 for certain
    // pairs (the support table's 23); Gambit Boost attack +1-+5, hit +5-+25.
    expect(FE16_SUPPORTS.linked).toEqual({ hit: [3, 5, 7, 10, 15], avoid: [3, 5, 7, 10, 15], pairAttack: [0, 1, 2, 3, 5], pairs: 23 })
    expect(FE16_SUPPORTS.gambit).toEqual({ attack: [1, 2, 3, 4, 5], hit: [5, 10, 15, 20, 25] })
    // The + ranks count as the rank below (the program's rank table, 0xcea420).
    expect(FE16_SUPPORTS.rankLevels['B+']).toBe('B')
  })
})

describe("Three Houses' hit roll", () => {
  it('rolls two numbers mod 100 and averages them (0x5bb8a0), counted over every state of its generator', () => {
    expect(trueHit('2rn-mod100', 0).trueHitBasisPoints).toBe(0)
    expect(trueHit('2rn-mod100', 50).trueHitBasisPoints).toBe(5054)
    expect(trueHit('2rn-mod100', 80).trueHitBasisPoints).toBe(9221)
    // The plain two-number model would give 44.68% at 47; the generator's own period gives 44.69%.
    expect(trueHit('2rn-mod100', 47).trueHitBasisPoints).toBe(4469)
    expect(trueHit('2rn-mod100', 100).trueHitBasisPoints).toBe(10000)
  })
})

describe("Three Houses' battalions", () => {
  const bat = (name: string) => FE16_BATTALIONS.find((b) => b.name === name)!
  const src = (name: string) => FE16_BATTALION_SOURCES[name]
  const gambit = (name: string) => Object.values(FE16_GAMBITS).find((g) => g.name === name)!

  it("reads each battalion's stats by level as Serenes Forest's tables have them, the fraction of a gain dropped", () => {
    expect(bat('Macuil Evil Repelling Co.')).toMatchObject({ rank: 'A', kind: 'Infantry', endurance: 105, price: 2500 })
    expect(bat('Macuil Evil Repelling Co.').stats).toMatchObject({ Mag: [3, 4, 5, 6, 7], Hit: [20, 22, 25, 27, 30], Cha: [10, 10, 10, 10, 10] })
    expect(bat('Church of Seiros Soldiers').stats).toMatchObject({ Hit: [0, 1, 2, 3, 5], Prot: [1, 1, 2, 2, 3], Res: [1, 1, 2, 2, 3] })
    // Fire Emblem Wiki's own example: Jeralt's Mercenaries gain 2.5 Avoid a level, 2 on the first and third level-ups, 3 on the others.
    expect(bat("Jeralt's Mercenaries").stats.Avo).toEqual([5, 7, 10, 12, 15])
    // A name the game uses twice: the second record is the foes' copy, listed apart.
    expect(bat('Reaper Knights')).toMatchObject({ rank: 'B', endurance: 105 })
    expect(bat('Reaper Knights (143)')).toMatchObject({ rank: 'E', foeOnly: true })
  })

  it("has every gambit's Mt, Hit, range, uses and area size as Fire Emblem Wiki's gambit pages, the area from the program", () => {
    // [Mt (0: none), Hit, range, uses, tiles in the area (the wiki's area pictures: line 2, triangle 5x3, target 2 radius...)].
    const WIKI: Record<string, [number, number, string, number, number]> = {
      Onslaught: [8, 50, '1', 2, 2], Assembly: [4, 50, '1', 2, 2], Reversal: [8, 50, '1', 2, 2], Lure: [4, 50, '1', 2, 2],
      Disturbance: [4, 60, '1', 2, 2], Blaze: [10, 50, '1', 1, 9], Fusillade: [5, 50, '2-3', 2, 5], 'Assault Troop': [10, 50, '1', 2, 4],
      Absorption: [4, 30, '1', 1, 13], 'Poisoned Arrows': [4, 60, '2-3', 2, 5], 'Resonant Flames': [6, 60, '1-2', 1, 13],
      'Resonant Ice': [7, 50, '1-2', 1, 13], 'Resonant Lightning': [8, 40, '1-2', 1, 13], 'Resonant White Magic': [8, 100, '1', 3, 6],
      'Flash-Fire Arrows': [7, 50, '1', 2, 4], 'Group Lance Attack': [6, 50, '1', 2, 3], 'Linked Horses': [12, 50, '1', 1, 6],
      'Poison Tactic': [5, 60, '1', 1, 9], 'Recovery Roar': [0, 100, '1', 5, 13], 'Impregnable Wall': [0, 100, '1', 5, 3],
      'Sacred Shield': [0, 100, '1', 5, 3], Retribution: [0, 100, '1', 2, 6], Stride: [0, 100, '1', 2, 13], Blessing: [0, 100, '1', 1, 5],
      'Dance of the Goddess': [0, 100, '1', 1, 5], 'Ashes and Dust': [12, 50, '2-3', 2, 13], 'Raging Flames': [15, 50, '1', 2, 10],
      'Wave Attack': [13, 60, '1', 2, 13], 'Line of Lances': [5, 50, '1', 2, 6], 'Group Flames': [2, 60, '1-2', 1, 5],
      'Group Ice': [3, 50, '1-2', 1, 5], 'Group Lightning': [4, 40, '1-2', 1, 5], 'Mad Melee': [4, 60, '1', 2, 3],
      'Random Shot': [8, 40, '1', 2, 3], 'Absolute Defense': [0, 100, '1', 2, 9], 'Battleground Café': [0, 100, '1', 3, 9],
      'Battleground Clean Up': [15, 40, '1', 1, 6],
    }
    const gambits = Object.values(FE16_GAMBITS)
    expect(gambits.length).toBe(37)
    for (const g of gambits) {
      const [lo, hi] = g.range
      expect([g.mt ?? 0, g.hit, lo === hi ? `${lo}` : `${lo}-${hi}`, g.uses, g.area.length], g.name).toEqual(WIKI[g.name])
      // The target, straight ahead at the shortest range, is always in its own area.
      expect(g.area, g.name).toContainEqual([0, -lo])
    }
    // The triangle is widest beside the user (Blaze: 5 tiles, then 3, then 1 further on), as the wiki's picture draws it.
    expect([-1, -2, -3].map((y) => gambit('Blaze').area.filter((t) => t[1] === y).length)).toEqual([5, 3, 1])
    // The game's own kinds: Battleground Café helps allies (section 8 +6 = 5), though the wiki draws it with the attack icon.
    expect(gambit('Battleground Café').kind).toBe('support')
    expect(gambit('Resonant White Magic')).toMatchObject({ kind: 'support', heals: true })
  })

  it("hires the guild's battalions from the chapter Fire Emblem Wiki gives, by house in White Clouds and by route after", () => {
    expect(src('Church of Seiros Soldiers')).toContainEqual({
      mapId: 'fe16-3', kind: 'guild', text: 'Hired at the Battalion Guild', routes: ['cf', 'ss', 'am', 'vw'],
    })
    // Crimson Flower's guild, from its Chapter 12, sells no Church battalion (the record's route bits leave Crimson Flower out).
    expect(src('Church of Seiros Soldiers')).toContainEqual({ mapId: 'fe16-31-cf', kind: 'guild-gone', text: 'No longer offered by the Battalion Guild' })
    expect(src('Empire Infantry')).toEqual([{ mapId: 'fe16-3', kind: 'guild', text: 'Hired at the Battalion Guild', routes: ['cf', 'ss'] }])
    expect(src('Seiros Brawlers')[0]).toMatchObject({ mapId: 'fe16-8', kind: 'guild' })
    for (const name of ['Holy Knights of Seiros', 'Macuil Evil Repelling Co.'])
      expect(src(name).filter((s) => s.kind === 'guild').map((s) => s.mapId), name).toEqual(['fe16-14-ss', 'fe16-14-am', 'fe16-14-vw'])
    expect(src('Blue Lion Knights').filter((s) => s.kind === 'guild').map((s) => s.mapId)).toEqual(['fe16-14-am'])
  })

  it("says what a battle gives and what it needs, on the battalion and in the map's notes", () => {
    expect(src('Macuil Evil Repelling Co.')).toContainEqual({
      mapId: 'fe16-p59', kind: 'event-later', text: 'Given when the battle is won, if Hanneman is in your army',
    })
    expect(map('fe16-p59').notes).toContain(
      'Battalions given when the battle is won: the Macuil Evil Repelling Co., if Hanneman is in your army; the Indech Sword ' +
        'Fighters, if Manuela is in your army.',
    )
    // The Enbarr Infiltration gives it when Seteth and Flayn both reach the area by the Church, and when one of them does.
    expect(src('Macuil Evil Repelling Co.')).toContainEqual({
      mapId: 'fe16-22-ss',
      kind: 'event-later',
      text: 'Given when the battle is won, if Seteth has entered the area from (1, 8) to (4, 14) or Flayn has entered the area from (1, 8) to (4, 14)',
    })
    // Foreign Land and Sky's gifts wait on its closing talk, which every victory needs: they always come.
    expect(src('Varley Archers')).toContainEqual({ mapId: 'fe16-p53-ss', kind: 'event-later', text: 'Given when the battle is won' })
  })

  it('lists a battalion only foes lead as foe-only, with who leads it; every other one with a way to get it', () => {
    const ids = new Set(FE16_MAPS.map((m) => m.id))
    for (const b of FE16_BATTALIONS) {
      const ss = src(b.name)
      expect(ss.length, b.name).toBeGreaterThan(0)
      for (const s of ss) expect(ids.has(s.mapId), `${b.name}: ${s.mapId}`).toBe(true)
      expect(ss.every((s) => s.kind.startsWith('foe')), b.name).toBe(!!b.foeOnly)
      expect(FE16_GAMBITS[b.gambit], b.name).toBeDefined()
    }
    expect(src('Kronya Subordinates')).toEqual([{ mapId: 'fe16-10', kind: 'foe', text: 'Led by Kronya' }])
  })
})

describe("Three Houses' maps as its stages draw them", () => {
  // scripts/fe16_ground.py renders each stage from above (scripts/fe16_art.py) into data-raw/fe16-ground.json.
  const codes = (id: string) => map(id).grid.flatMap(rowCodes)
  it("gives every map its own colours, Cindered Shadows' from the DLC's stages", () => {
    for (const m of FE16_MAPS) expect(m.fills, m.id).toBeDefined()
    // The battle stage's terrain under its models: the mock battle's field (Grassland) green, not the cathedral set above it.
    const [r, g, b] = [1, 3, 5].map((i) => parseInt(map('fe16-1-be').fills!.t0!.slice(i, i + 2), 16))
    expect(g).toBeGreaterThan(b)
    expect(r).toBeLessThan(200)
  })

  // The game names every kind of tile; its walls, ramparts, houses and cliffs play alike, so they were all drawn as cliffs, and its
  // grass, plains and floors shared one colour (the user, 2026-11-25): each is drawn as the thing it is, coloured from the photos.
  const hex = (c: string) => [1, 3, 5].map((i) => parseInt(c.slice(i, i + 2), 16))
  const chroma = (c: string) => { const [r, g, b] = hex(c); return Math.max(r, g, b) - Math.min(r, g, b) }
  it("draws walls and ramparts as walls and houses as buildings, never as cliffs (Crimson Flower's 35)", () => {
    const c = codes('fe16-35-cf')
    expect(c.filter((x) => x === 'wx').length).toBeGreaterThan(100)
    expect(c.filter((x) => x === 'w7').length).toBeGreaterThan(30)
    expect(c).not.toContain('wb')
    // the same numbers the merged kinds had: only fliers cross them
    for (const code of ['wx', 'w7', 'wb'] as const) {
      expect(FE16_TERRAIN[code]!.move.Fliers, code).toBe(1)
      expect(FE16_TERRAIN[code]!.move['Infantry & armor'], code).toBeNull()
    }
  })

  it("parts the town's stone floor from the headland's grass, each in the photos' colour (33)", () => {
    const f = map('fe16-33-cf').fills!
    expect(codes('fe16-33-cf').filter((x) => x === 't1').length).toBeGreaterThan(200)
    expect(codes('fe16-33-cf').filter((x) => x === 't0').length).toBeGreaterThan(50)
    expect(chroma(f.t1!)).toBeLessThan(chroma(f.t0!))
    expect(FE16_TERRAIN.t1!.move).toEqual(FE16_TERRAIN.t0!.move)
  })

  it("finds the stone road through 31's town in the photos, and keeps the bridge fortress (32) stone", () => {
    expect(codes('fe16-31-cf').filter((x) => x === 'gb' || x === 't1').length).toBeGreaterThan(100)
    expect(codes('fe16-32-cf').filter((x) => x === 'ga' || x === 't0').length).toBe(0)
  })

  it('draws the pillars, altars, coffins and graves the game names on its walls', () => {
    const decor = FE16_MAPS.flatMap((m) => Object.values(m.decor ?? {}))
    for (const kind of ['pillar', 'altar', 'sarcophagus', 'grave'] as const) expect(decor, kind).toContain(kind)
  })

  it("parts its plains' dirt from their grass: Gronder's tracks, the Sealed Forest's trails", () => {
    expect(codes('fe16-7-be').filter((c) => c === 'ga').length).toBeGreaterThan(100)
    expect(codes('fe16-10').filter((c) => c === 'ga').length).toBeGreaterThan(200)
    expect(FE16_TERRAIN.ga!.move).toEqual(FE16_TERRAIN.ta!.move)
  })

  // The user's notes on every map, 2026-11-25 (the second round).
  const at = (id: string, x: number, y: number) => terrainAt(map(id), [x, y])
  it('draws every building as its roofs seen from above, each roof a box of its own, and the ruined ones in ruins or caved in', () => {
    for (const m of FE16_MAPS) {
      const boxes = m.decorBoxes ?? []
      for (let y = 1; y <= m.height; y++)
        for (let x = 1; x <= m.width; x++) {
          if (terrainAt(m, [x, y]) !== 'w7') continue
          const key = tileKey([x, y])
          if (m.ruins?.includes(key)) continue
          expect(m.decor?.[key], `${m.id} ${key}`).toMatch(/^(roof-|ruin-|shell$)/)
          // in one box, every box at most four tiles either way
          expect(boxes.filter(([x0, x1, y0, y1]) => x >= x0 && x <= x1 && y >= y0 && y <= y1).length, `${m.id} ${key}`).toBe(1)
        }
      for (const [x0, x1, y0, y1] of boxes) expect(Math.max(x1 - x0, y1 - y0), m.id).toBeLessThan(4)
    }
    // Crimson Flower 31's and 34's town roofs are red tile; Azure Moon 21's slate.
    for (const id of ['fe16-31-cf', 'fe16-34-cf']) expect(new Set(Object.values(map(id).decor!)), id).toEqual(new Set(['roof-red']))
    expect(Object.values(map('fe16-21-am').decor!).filter((d) => d === 'roof-slate').length).toBeGreaterThan(100)
    // Crimson Flower 37's houses stand, every one in ruins (the user, in the game): its slate roofs caved in over their boxes. The Chapel
    // Ruins' (Chapter 9's and the maps on its stage) are destroyed houses, roofless. Only those maps.
    for (const [id, kind] of [['fe16-37-cf', 'ruin-slate'], ['fe16-9', 'shell']]) {
      expect(map(id).ruins, id).toBeUndefined()
      expect(Object.keys(map(id).decor!).length, id).toBe(map(id).grid.flatMap(rowCodes).filter((c) => c === 'w7').length)
      expect(new Set(Object.values(map(id).decor!)), id).toEqual(new Set([kind]))
    }
    expect(FE16_MAPS.filter((m) => Object.values(m.decor ?? {}).some((d) => /^(ruin-|shell$)/.test(d))).map((m) => m.id).sort())
      .toEqual(['fe16-37-cf', 'fe16-9', 'fe16-90-cs', 'fe16-a74', 'fe16-a75'])
    // Verdant Wind 29's broken stones among its marsh in ruins.
    expect(map('fe16-29-vw').ruins!.every((k) => terrainAt(map('fe16-29-vw'), k.split(',').map(Number) as [number, number]) === 'wt')).toBe(true)
  })

  it('draws a breakable wall as the walls round it with the crack of a wall you break, previewed broken as the game has it', () => {
    const walls = FE16_MAPS.flatMap((m) => m.grid.flatMap(rowCodes).filter((c) => c === 'wz').map(() => m.id))
    expect(walls.length).toBeGreaterThan(50)
    for (const m of FE16_MAPS) {
      const n = m.grid.flatMap(rowCodes).filter((c) => c === 'wz').length
      expect(m.changes.filter((c) => c.trigger === 'breakable').length, m.id).toBe(n)
      if (n) expect(m.breakablesAsWalls, m.id).toBe(true)
    }
    // Crimson Flower 31's at (8, 7) in its rampart: 20 HP, broken it's grassland; (7, 23) in the palace becomes floor.
    const c31 = map('fe16-31-cf').changes
    expect(c31.find((c) => c.id === 'break-8-7')).toMatchObject({ patch: [{ tile: [8, 7], becomes: 't0' }] })
    expect(c31.find((c) => c.id === 'break-8-7')!.effect).toMatch(/20 HP.*grassland/)
    expect(c31.find((c) => c.id === 'break-7-23')!.patch![0].becomes).toBe('t1')
  })

  it("gives the Avo Floor a pattern of its own apart from Cover's (4-be: the user), and draws altars in rows as their stone", () => {
    const c4 = map('fe16-4-be').grid.flatMap(rowCodes)
    expect(c4).toContain('b9')
    expect(c4).toContain('bo')
    for (const m of FE16_MAPS) if (m.grid.flatMap(rowCodes).includes('b9')) expect(m.avoFloors, m.id).toBe(true)
    // No altar icon on Chapter 4's or 11's altar rows (only 11's Holy Tomb keeps one); Chapter 6's lone altar keeps it.
    expect(Object.values(map('fe16-4-be').decor!)).not.toContain('altar')
    expect(Object.entries(map('fe16-11-be').decor!).filter(([, d]) => d === 'altar').map(([k]) => k)).toEqual(['11,17'])
    expect(Object.values(map('fe16-6').decor!).filter((d) => d === 'altar').length).toBe(1)
    // Chapter 10's altars (the kind fliers cross) are pillars; 11's graves round the tomb its dais, no icon.
    expect(Object.values(map('fe16-10').decor!)).not.toContain('altar')
    expect(Object.values(map('fe16-10').decor!).filter((d) => d === 'pillar').length).toBe(8)
    expect(map('fe16-11-be').decor!['11,18']).toBeUndefined()
  })

  it("draws a Floor as stone, Grassland never as paving, and a town's Plain as its paving (the user's notes)", () => {
    // No dirt on a Floor: 31's palace, 21-am's, 34's paths.
    const rows31 = map('fe16-31-cf').grid.map(rowCodes)
    expect(rows31.slice(0, 13).flat()).not.toContain('ga')
    expect(codes('fe16-21-am')).not.toContain('ga')
    expect(codes('fe16-34-cf').filter((c) => c === 't1').length).toBe(125)
    // 31's grey road up its middle (12-14) and tan stone paths, (12, 6) to (14, 1) stone; 35's grass outside its walls no paving.
    for (let y = 1; y <= 6; y++) for (const x of [12, 14]) expect(at('fe16-31-cf', x, y), `${x},${y}`).toBe('gb')
    expect(at('fe16-31-cf', 23, 2)).toBe('gf')
    expect(at('fe16-31-cf', 4, 4)).toBe('gf')
    expect(codes('fe16-35-cf')).not.toContain('gb')
    // Silver Snow 22's streets one paving; a63's city no dirt; a64's lawns at (8, 9) and (7, 7); a83's castle cobbles.
    expect(codes('fe16-22-ss').filter((c) => c === 'ta' || c === 'gf' || c === 'gg' || c === 'ga')).toEqual([])
    expect(codes('fe16-a63')).not.toContain('ga')
    expect(at('fe16-a64', 8, 9)).toBe('gg')
    expect(at('fe16-a64', 7, 7)).toBe('gg')
    expect(codes('fe16-a64')).not.toContain('ga')
    expect(codes('fe16-a83').filter((c) => c === 'gb').length).toBeGreaterThan(100)
    // a62: grass and dirt only.
    expect(new Set(codes('fe16-a62').filter((c) => c[0] === 't' || c[0] === 'g'))).toEqual(new Set(['gg', 'ga', 'tc']))
    for (const code of ['gb', 'gf', 'gg'] as const) expect(FE16_TERRAIN[code]!.move).toEqual(FE16_TERRAIN.ta!.move)
  })

  it('stands its chests, forts, levers and onagers on the ground round them, not the HUD or icon colour the photos give them', () => {
    for (const m of FE16_MAPS) for (const code of ['oa', 'bb', 'ov', 'ox'] as const) expect(m.fills?.[code], `${m.id} ${code}`).toBeUndefined()
  })

  it('keeps the floors of its dark halls a clear step over their walls as drawn, and no wall the void (5, 6, 13, 37)', () => {
    for (const id of ['fe16-4-be', 'fe16-5', 'fe16-6', 'fe16-11-be', 'fe16-13-ss', 'fe16-37-cf']) {
      const f = visibleFills(map(id).fills)
      const present = new Set(codes(id))
      const walls = (['wa', 'wx', 'wb'] as const).filter((c) => present.has(c) && f[c])
      const grounds = (['tw', 't1', 'ta'] as const).filter((c) => present.has(c) && f[c])
      expect(walls.length && grounds.length, id).toBeTruthy()
      for (const w of walls) {
        expect(f[w], `${id} ${w}`).not.toBe(VOID_COLOUR)
        for (const g of grounds) expect(lightness(f[g]!) - lightness(f[w]!), `${id} ${g} ${w}`).toBeGreaterThan(0.09)
      }
    }
  })

  it("draws the tiles the user named as what they are: 24-ss's stairs up, 29-vw's and Chapter 7's boards, a77's grave and stones", () => {
    for (const [x, y] of [[13, 27], [13, 28], [5, 21], [21, 21]]) expect(at('fe16-24-ss', x, y), `${x},${y}`).toBe('tc')
    expect(codes('fe16-24-ss')).toContain('gl')
    expect(codes('fe16-29-vw')).not.toContain('tb')
    expect(terrainInfo(map('fe16-29-vw'), 'gi').name).toBe('Bridge')
    expect(at('fe16-29-vw', 4, 24)).toBe('gi')
    expect(codes('fe16-7-be').filter((c) => c === 'gi').length).toBe(19)
    expect(terrainInfo(map('fe16-7-be'), 'gi').name).toBe('Floor')
    // a77's (15, 16) Echoes' heap of a few stones (the user's fourth look: "15s rock outcroping")
    expect(map('fe16-a77').decor).toMatchObject({ '5,17': 'grave', '12,12': 'outcrop', '13,12': 'outcrop', '13,13': 'outcrop', '15,16': 'stones' })
    // its bridges drawn whole, a rail along each side over the water (Silver Snow 22's, a67's at (8, 13))
    for (const id of ['fe16-22-ss', 'fe16-a67']) expect(map(id).wideBridges, id).toBe(true)
  })

  // The user's third look (2026-11-26).
  it("paves Chapter 10's altar platform, traces Chapter 3's night path, and gives a82's (11, 20) the dirt round it", () => {
    for (const [x, y] of [[8, 17], [10, 19], [12, 20], [8, 16]]) expect(at('fe16-10', x, y), `${x},${y}`).toBe('gb')
    expect(map('fe16-10').decor?.['7,20']).toBe('pillar')
    for (const [x, y] of [[15, 10], [9, 12], [18, 8], [22, 6]]) expect(at('fe16-3', x, y), `${x},${y}`).toBe('ga')
    expect(at('fe16-a82', 11, 20)).toBe('ga')
  })

  it("draws its craters, which take 20% of HP a turn, as the cracked magma, and Chapter 4's altars as its candlesticks", () => {
    expect(codes('fe16-15-ss')).toContain('dh')
    expect(FE16_TERRAIN.dh!.note).toMatch(/20% of max HP/)
    const d = map('fe16-4-be').decor ?? {}
    expect([d['10,20'], d['10,21'], d['1,13'], d['5,20']]).toEqual(['candle', 'candle', 'candle', 'candle'])
    // one right over a pillar is that pillar's top
    expect([d['6,21'], d['9,21']]).toEqual(['pillar', 'pillar'])
    expect([map('fe16-5').decor?.['9,14'], map('fe16-5').decor?.['13,14']]).toEqual(['candle', 'candle'])
  })

  it("paints every roof of Crimson Flower 32 grey and of 35 brown, and draws Silver Snow 20's floor as one stone", () => {
    const roofs = (id: string) => new Set(Object.values(map(id).decor ?? {}).filter((k) => k.startsWith('roof-')))
    expect(roofs('fe16-32-cf')).toEqual(new Set(['roof-grey']))
    expect(roofs('fe16-35-cf')).toEqual(new Set(['roof-brown']))
    // the user's fifth look (2026-11-27): every Floor tile (23, 18)'s stone, the tan its fourth look named at (16, 29), on all three
    // maps of the stage
    for (const id of ['fe16-20-ss', 'fe16-20-vw', 'fe16-25-am']) {
      expect([at(id, 18, 20), at(id, 15, 20), at(id, 16, 29), at(id, 23, 18)], id).toEqual(['t1', 't1', 't1', 't1'])
      expect(codes(id).filter((k) => k === 'ge' || k === 'gf'), id).toHaveLength(0)
      expect(map(id).fills?.t1, id).toBe(map('fe16-20-ss').fills?.t1)
    }
    // Protecting Garreg Mach's fences wooden, bold as Radiant Dawn's (the user, 2026-11-27), on every route's copy.
    for (const id of ['fe16-34-cf', 'fe16-14-ss', 'fe16-14-am', 'fe16-14-vw']) {
      const fences = map(id).grid.flatMap((r, i) => rowCodes(r).flatMap((c, x) => (c === 'wg' ? [`${x + 1},${map(id).height - i}`] : [])))
      expect(fences, id).toHaveLength(9)
      for (const k of fences) expect(map(id).wallLooks?.[k], `${id} ${k}`).toBe('fence')
      expect(map(id).boldFences, id).toBe(true)
    }
  })

  it("gives Crimson Flower 36's water one colour, its ground a clear step over it", () => {
    const f = visibleFills(map('fe16-36-cf').fills)
    expect(new Set([f.we, f.wl, f.tg]).size).toBe(1)
    for (const g of ['te', 't0', 'tw'] as const) expect(lightness(f[g]!) - lightness(f.we!), g).toBeGreaterThan(0.09)
  })

  it("draws rubble set in Chapter 6's walls as the walls, a77's rocks one outcrop, ruins varied, and Silver Snow 24's fire orb, ballista and stairs on the floor", () => {
    expect([map('fe16-6').looksAs?.['18,11'], map('fe16-6').looksAs?.['6,18']]).toEqual(['wa', 'wa'])
    expect(map('fe16-29-vw').variedRuins).toBe(true)
    const on = map('fe16-24-ss').standOn ?? {}
    expect([on['3,18'], on['23,18'], on['13,17']]).toEqual(['tw', 'tw', 'tw'])
  })

  it("draws the Prologue's razed house as a ruin, and keeps the desert stage's plain and walls apart from its sand (the user's calls)", () => {
    expect(map('fe16-0').ruins).toEqual(['11,13', '12,13', '11,14', '12,14'])
    for (const id of ['fe16-a65', 'fe16-a71', 'fe16-p41']) {
      const f = map(id).fills!
      const apart = (a: string, b: string) => [1, 3, 5].reduce((n, i) => n + Math.abs(parseInt(a.slice(i, i + 2), 16) - parseInt(b.slice(i, i + 2), 16)), 0)
      expect(apart(f.ta!, f.td!), id).toBeGreaterThan(30)
      expect(apart(f.wb!, f.td!), id).toBeGreaterThan(60)
    }
  })
})

describe("Three Houses, the second audit's marks (2026-12-14)", () => {
  const src = (name: string) => FE16_ITEM_SOURCES[name] ?? []
  const item = (name: string) => FE16_ITEMS.find((w) => w.name === name)!

  it("reads the relics' arts and recoil, the Crest weapons' healing and the Creator swords' range from the code", () => {
    expect(weapon('Aymr')!.rules).toEqual([
      'Linked to the Crest of Seiros', 'Raging Storm, its combat art, needs the Crest of Seiros, major or minor',
      'A wielder with no Crest at all loses 10 HP after each combat (never below 1)',
    ])
    // 0x40cc90 spares the Sword of the Creator; 150 is the owner's range (0xb00b4).
    expect(weapon('Sword of the Creator')!.rules!.join(' ')).not.toContain('loses 10 HP')
    expect(weapon('Sword of the Creator')!.range).toBe('1-2')
    expect(weapon('Sword of Seiros')!.rules).toContain(
      "Restores 10% of its wielder's max HP at the start of each turn: 20% for a wielder with the minor Crest of Seiros, 30% with the major one, 15% from a Dragon Sign of it")
    expect(weapon('Devil Sword')!.rules).toContain('Its wielder loses 10 HP after each combat (never below 1)')
    expect(weapon('Dragon Claws')!.effective).toContain('fe16-dragon')
  })

  it("gives the blacksmith's recipes and repairs, from the Smithy's chapter", () => {
    expect(FE16_FORGE['Iron Sword'].forge).toContainEqual(expect.objectContaining({ into: 'Steel Sword', price: 360, level: 'D+' }))
    expect(FE16_FORGE['Iron Sword'].repair).toBeTruthy()
  })

  it("reads the battles' item swaps, the arrivals' gear and the joins", () => {
    // Clash at the Imperial Capital's events 3 and 7 empty Hegemon Edelgard's slots: the plain Crest of Flames Power on Hard alone.
    expect(src('Crest of Flames Power')).toEqual([{ mapId: 'fe16-30-am', kind: 'foe', text: 'Carried by Hegemon Edelgard, a foe', difficulties: ['Hard'] }])
    // Flayn joins on her own in Chapter 7 in every house (0x3d7904), with her Training Lance.
    expect(src('Training Lance').filter((s) => s.kind === 'kit').map((s) => s.mapId)).toEqual(['fe16-7-be', 'fe16-7-bl', 'fe16-7-gd'])
    // The quest table's rewards (file 25), the Expansion Pass's quest behind its switch.
    expect(src('Killer Knuckles+')).toContainEqual({ mapId: 'fe16-14-am', kind: 'quest', text: 'Reward for the quest "Thieves at the Throat" (the Expansion Pass)' })
  })

  it("lists the equipment and items, not meals, event items or the foes' own", () => {
    const names = FE16_ITEMS.map((w) => w.name)
    for (const n of ['Leather Shield', 'Prayer Ring', 'Magic Staff', 'Experience Gem', 'Vulnerary', 'Master Seal', 'Bullion', 'Seraph Robe', 'Rocky Burdock'])
      expect(names).toContain(n)
    for (const n of ['Grilled Duck', 'Crest Stone', 'Trade Secret', 'Spellbreak Key', 'Spare slot 15']) expect(names).not.toContain(n)
    // Solon's Circe Staff and the Dark relics only foes hold: the tab leaves them out (src/games/fe16.ts).
    for (const n of ['Circe Staff', 'Dark Aegis Shield']) expect(src(n).every((s) => s.kind.startsWith('foe'))).toBe(true)
  })

  it('says what each does from its record and the abilities that share its effects', () => {
    expect(item('Talisman Shield')).toMatchObject({ category: 'Shield', stats: { prt: 1, rsl: 2 }, wt: 4, worth: 2500, sell: 620 })
    expect(item('Prayer Ring').rules).toEqual([
      'Miracle: a lethal blow leaves its wearer at 1 HP instead, at a chance equal to its Lck (if its HP is above 1)',
      "Restores 10% of its wearer's max HP at the start of each turn",
    ])
    expect(item('Rafail Gem').rules).toContain("Weapons effective against infantry, armored units, cavalry or fliers aren't effective against its wearer")
    // The equipped equipment's relic flag deals the same recoil as a weapon's (0x15d850).
    expect(item('Aegis Shield').rules).toContain('A wearer with no Crest at all loses 10 HP after each combat (never below 1)')
    // 0x9d8b4 adds property 27 to an attack spell's range alone.
    expect(item('Thyrsus').rules).toContain('Range +2 for magic that attacks (not for healing or other spells)')
    expect(item('Experience Gem').rules).toEqual(['Multiplies the EXP its wearer earns by 1.5'])
    expect(item('Seraph Robe').effect).toBe("Raises its user's max HP by 5 for good.")
    expect(item('Elixir').effect).toBe('Restores 99 HP.')
  })

  it('gives their sources: the shops by level, Anna from Chapter 15, joins, steals and the greenhouse', () => {
    expect(src('Master Seal')).toContainEqual({ mapId: 'fe16-14-am', kind: 'town-shop', text: "Sold at the monastery's item shop once it reaches level 3", limited: 5 })
    for (const id of ['fe16-34-cf', 'fe16-15-ss', 'fe16-15-am', 'fe16-15-vw'])
      expect(src('Hexlock Shield')).toContainEqual({ mapId: id, kind: 'town-shop', text: "Sold at Anna's shop", limited: 1 })
    // The join (0x3d0dc0) adds fixed_lobby_common.bin section 4's item, except for a house's own students at the start (0x3d20ac).
    expect(src('Rocky Burdock').filter((s) => s.kind === 'kit').map((s) => s.mapId)).toEqual(['fe16-1-be', 'fe16-1-bl'])
    expect(src('Intermediate Seal')).toContainEqual({ mapId: 'fe16-4-bl', kind: 'kit', text: 'Carried by Catherine on joining' })
    expect(src('Hexlock Shield')).toContainEqual({ mapId: 'fe16-33-cf', kind: 'steal', text: 'Steal from Claude' })
    expect(src('Rocky Burdock').filter((s) => s.kind === 'garden').every((s) => s.random)).toBe(true)
  })
})
