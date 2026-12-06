import { describe, expect, it } from 'vitest'
import { FE7_ITEMS } from '../../data/fe7/fe7Items'
import { FE7_ITEM_SOURCES } from '../../data/fe7/fe7ItemSources'
import { FE7_LISTED } from '../../data/fe7/fe7Listed'
import { FE7_MAPS } from '../../data/fe7/fe7Maps'
import { FE7_FORK, FE7_STORY } from '../../data/fe7/fe7MapSet'
import { FE7_SUPPORTS } from '../../data/fe7/fe7Supports'
import { FE7_MOVE_CLASSES, FE7_TERRAIN } from '../../data/fe7/fe7Terrain'
import { FE7_TRIANGLE } from '../../data/fe7/fe7Triangle'
import { FE7_WEAPONS } from '../../data/fe7/fe7Weapons'
import type { ChapterMap, ReinforcementGroup, Difficulty } from '../../data/maps/types'
import { gbaSupportBonus } from '../gbaSupports'
import { rowCodes, wideBridgeSpans } from '../maps'
import { walkFork } from '../spoiler'

const map = (id: string) => FE7_MAPS.find((m) => m.id === id)!
const allUnits = (m: ChapterMap) => [...m.units, ...(m.reinforcements ?? []).flatMap((g) => g.units)]
const red = (m: ChapterMap, d: Difficulty) => m.units.filter((u) => u.type !== 'ally' && (!u.difficulties || u.difficulties.includes(d))).length

describe("The Blazing Blade's maps", () => {
  it("starts each map as the opening leaves it, and previews its doors, rooms, scripts' changes, walls and snags", () => {
    const codes = (m: ChapterMap) => m.grid.flatMap((row) => rowCodes(row))
    // Kenneth's and Jerme's chapters: rooms under their roofs, opened by their doors.
    expect(codes(map('fe7-e-25-jerme')).filter((c) => c === 'ws')).toHaveLength(155)
    expect(map('fe7-e-25-jerme').changes.filter((c) => c.id.startsWith('door-'))).toHaveLength(9)
    expect(FE7_TERRAIN.ws!.move).toEqual(Object.fromEntries(FE7_MOVE_CLASSES.map((c) => [c, null])))
    // Night of Farewells' tide, turn by turn. A script that only closes a village is no change to preview (the user's call): Chapter
    // 30's turn 12 closing Renault's village is in the village's note, and its other closing is the razing the looter's note says.
    const words = (id: string) => map(id).changes.filter((c) => c.id.startsWith('event-')).map((c) => c.effect)
    expect(words('fe7-e-26x')).toContain('Turn 22, your phase: the water recedes.')
    expect(map('fe7-e-30').changes).toEqual([])
    expect(FE7_MAPS.some((m) => m.changes.some((c) => c.effect.includes('village closes')))).toBe(false)
    const renault = map('fe7-e-30').objects.find((o) => o.type === 'village' && o.tile[0] === 6 && o.tile[1] === 28)!
    expect('note' in renault && renault.note).toBe(
      "Brigand can raze it before you visit. Renault joins your army. The chapter's script closes it on turn 12, your phase.",
    )
    // A door opens the last change whose rectangle holds it, as the game's lookup does (0x0802BD0C): Lyn's Chapter 6's door at
    // (17, 11) opens the room with the Armorslayer's chest, under its roof until then.
    const lyn6 = map('fe7-lyn-6')
    const door = lyn6.changes.find((c) => c.id === 'door-17-11')!
    expect(door.patch).toContainEqual({ tile: [17, 13], becomes: 'oa' })
    expect(codes(lyn6)[(lyn6.height - 13) * lyn6.width + 16]).toBe('ws')
    // Sands of Time's secret shop stands in plains outside the castle's walls: only a warped unit reaches it.
    for (const id of ['fe7-e-29', 'fe7-h-31']) {
      const shop = map(id).objects.find((o) => o.type === 'shop')!
      expect('note' in shop && shop.note, id).toMatch(/^Walled in: .*the Warp staff/)
    }
    const walledIn = FE7_MAPS.flatMap((m) => m.objects.filter((o) => 'note' in o && o.note?.startsWith('Walled in')).map(() => m.id))
    expect(walledIn).toEqual(['fe7-e-29', 'fe7-h-31'])
    // A snag (20 HP) clears onto its bridge; a cracked wall takes the chapter's wall HP (Cameron's chapter: 30).
    const lyn7 = map('fe7-lyn-7').changes.find((c) => c.id === 'break-3-4')!
    expect(lyn7.effect).toBe('A snag with 20 HP: attack it down and it opens.')
    expect(lyn7.patch).toEqual([{ tile: [3, 4], becomes: 't0' }, { tile: [4, 4], becomes: 'ts' }])
    // Drawn as a snag, not a crack.
    expect(lyn7.snag).toBe(true)
    expect(map('fe7-e-19').changes.some((c) => c.snag)).toBe(false)
    expect(map('fe7-e-19').changes.filter((c) => c.trigger === 'breakable').every((c) => c.effect.includes('30 HP'))).toBe(true)
    for (const m of FE7_MAPS) expect(new Set(m.changes.map((c) => c.id)).size, m.id).toBe(m.changes.length)
  })

  it("draws houses and inns as tiles of their own (Avo 10 like a village, but no looter goes for them), and terrain 55 as the village it is", () => {
    const at = (m: ChapterMap, t: [number, number]) => rowCodes(m.grid[m.height - t[1]])[t[0] - 1]
    // Every village stands on a village tile and every house on a house tile.
    for (const m of FE7_MAPS)
      for (const o of m.objects)
        if (o.type === 'village') expect(at(m, o.tile), `${m.id} (${o.tile.join(', ')})`).toBe(o.note?.includes('(A house.)') ? 'ot' : 'oc')
    expect(FE7_TERRAIN.ot).toMatchObject({ name: 'House / inn', avo: 10 })
    expect(FE7_MAPS.some((m) => m.grid.some((row) => rowCodes(row).includes('oe')))).toBe(false)
    // Victory or Death's villages stand on terrain 55, which the game calls Ruins as it does the rough ground of 37 (the opening razes
    // a third into that rough ground).
    const ch30 = map('fe7-e-30')
    expect(ch30.objects.filter((o) => o.type === 'village').map((o) => at(ch30, o.tile))).toEqual(['oc', 'oc'])
    expect(at(ch30, [12, 21])).toBe('tm')
    expect(FE7_TERRAIN.oc!.name).toBe('Village / ruins (village)')
  })

  it("shows each story's trap list: ballistae, fire tiles and gas vents", () => {
    const traps = (id: string, kind: string) => map(id).objects.filter((o) => o.type === 'trap' && o.kind === kind)
    expect(traps('fe7-e-28', 'fire')).toHaveLength(25)
    expect(traps('fe7-h-30', 'gas')).toHaveLength(14)
    // Hector's story reads its own list: Eliwood's version of the chapter has no gas vents.
    expect(FE7_MAPS.filter((m) => m.objects.some((o) => o.type === 'trap' && o.kind === 'gas')).map((m) => m.id)).toEqual(['fe7-h-30'])
    const weapons = (id: string) => map(id).objects.flatMap((o) => (o.type === 'ballista' ? [o.weapon] : []))
    expect(weapons('fe7-e-30').sort()).toEqual(['Ballista', 'Iron ballista', 'Iron ballista', 'Iron ballista', 'Killer ballista', 'Killer ballista', 'Killer ballista'])
    expect(map('fe7-e-28').unconfirmed).toContain("When in the turn a trap's countdown ticks over isn't confirmed.")
    expect(map('fe7-h-30').unconfirmed).toContain("When in the turn a trap's countdown ticks over, and what a gas vent's gas does, aren't confirmed.")
  })


  it('keeps one group per arrival, and says who sets an area off and when', () => {
    // The same units on the same tiles are one group, its time per difficulty; two such groups only where both come at once on
    // one difficulty (two copies arriving).
    const key = (g: ReinforcementGroup) =>
      JSON.stringify(g.units.map((u) => [u.name, u.tile, u.from, u.type, u.carries, u.drops, u.talk, (u.note ?? '').replace(/^Lv \d+( \([^)]*\))?/, '')]).sort())
    const whenOn = (g: ReinforcementGroup, d: Difficulty) => (typeof g.when === 'string' ? g.when : g.when?.[d])
    for (const m of FE7_MAPS) {
      const groups = m.reinforcements ?? []
      groups.forEach((g, i) =>
        groups.slice(i + 1).forEach((o) => {
          if (key(g) === key(o)) expect((['Normal', 'Hard'] as Difficulty[]).some((d) => whenOn(g, d) && whenOn(g, d) === whenOn(o, d)), `${m.id} ${g.label} ${o.label}`).toBe(true)
        }),
      )
      // An area's group says who stops there and that it comes at once; none just "enters".
      for (const g of groups) {
        const whens = typeof g.when === 'string' ? [g.when] : Object.values(g.when ?? {})
        for (const w of whens) expect(w, `${m.id} ${g.label}`).not.toMatch(/enters the (marked )?area/)
        if (g.areas) for (const w of whens) expect(w, `${m.id} ${g.label}`).toMatch(/stops in|stands on|is in the marked area|is left in the marked area/)
      }
    }
  })

  it('says what a talk that recruits no one does: clears the chapter, or opens another', () => {
    const talk = (id: string, name: string) => allUnits(map(id)).find((u) => u.name === name)?.talk
    // Fargus's talk goes on to the chapter the end does; Nino's with Jaffar sends the end to 26x instead (its own flag, 8).
    expect(talk('fe7-e-16x', 'Fargus')).toBe('Talk with anyone (clears the chapter)')
    expect(talk('fe7-e-26', 'Jaffar')).toBe('Talk with Nino (opens Chapter 26x)')
    expect(talk('fe7-h-28', 'Jaffar')).toBe('Talk with Nino (opens Chapter 28x)')
  })

  it("makes a group placed on each difficulty by a handler of its own one group, its turns per difficulty", () => {
    expect(map('fe7-e-13').reinforcements![0].when).toEqual({ Normal: 'Every turn from 3 to 4, your phase', Hard: 'Every turn from 2 to 4, your phase' })
    expect(map('fe7-e-13x').reinforcements![0].when).toBe('Turns 2 and 5, your phase')
    // Lyn's Chapter 4: turn 3, then every turn from 4 to 7, is every turn from 3 to 7.
    expect(map('fe7-lyn-4').reinforcements![0].when).toBe('Every turn from 3 to 7, your phase')
  })

  it("never takes an end scene's cast for the battle's units, and follows a script's calls", () => {
    // Lloyd speaks only in the Linus chapters' end scene; Nergal and Limstella in 29x's (its turn-6 script goes to the next chapter).
    for (const id of ['fe7-e-23-linus', 'fe7-h-24-linus', 'fe7-e-29x', 'fe7-h-31x'])
      expect((map(id).reinforcements ?? []).flatMap((g) => g.units).some((u) => ['Lloyd', 'Nergal', 'Limstella'].includes(u.name)), id).toBe(false)
    expect(FE7_ITEM_SOURCES['Ereshkigal']?.some((s) => s.mapId === 'fe7-e-29x')).toBeFalsy()
    // Hector's 32x: a check routine's event (type 14: one of your units on one of nine tiles) brings four Berserkers and two Snipers
    // (Normal) or six Berserkers (Hard), and the flag its script sets brings the rest at once: one arrival, its tiles marked.
    const late = map('fe7-h-32x').reinforcements![0]
    expect(late.when).toBe('As soon as one of your units stands on a marked tile')
    expect(late.areas).toHaveLength(9)
    const on = (d: Difficulty) => late.units.filter((u) => !u.difficulties || u.difficulties.includes(d)).map((u) => u.name).sort().join(',')
    expect(on('Normal')).toBe('Berserker,Berserker,Berserker,Berserker,General,General,Sniper,Sniper,Sniper,Sniper')
    expect(on('Hard')).toBe(Array(10).fill('Berserker').join(','))
  })

  it("keeps the skull for the chapter's own boss: the death quote that sets flag 2 there", () => {
    const type = (id: string, name: string) => [...new Set(allUnits(map(id)).filter((u) => u.name === name).map((u) => u.type))]
    // Kishuna passes through Aion's chapter, and leaves 22x on turn 5; Darin holds Cameron's chapter's throne.
    expect(type('fe7-e-18x', 'Kishuna')).toEqual(['named'])
    expect(type('fe7-e-22x', 'Kishuna')).toEqual(['named'])
    expect(type('fe7-e-19', 'Cameron')).toEqual(['named'])
    expect(type('fe7-e-19', 'Darin')).toEqual(['boss'])
    // Vaida is cleared off only as the 11 turns end: still Unfulfilled Heart's boss.
    expect(type('fe7-e-24', 'Vaida')).toEqual(['boss'])
    expect(map('fe7-e-24').units.find((u) => u.name === 'Vaida')!.note).not.toMatch(/leaves the map/)
  })

  it("has Lyn's story, and Eliwood's and Hector's with both versions of the split chapters, each grid its own size", () => {
    expect(FE7_MAPS.filter((m) => m.route === 'Lyn')).toHaveLength(12)
    expect(FE7_MAPS.filter((m) => m.route === 'Eliwood')).toHaveLength(30)
    expect(FE7_MAPS.filter((m) => m.route === 'Hector')).toHaveLength(34)
    for (const m of FE7_MAPS) {
      expect(m.grid.length, m.id).toBe(m.height)
      for (const row of m.grid) expect(row.length, m.id).toBe(m.width * 2)
    }
    // Lyn's story is played on Normal only.
    for (const m of FE7_MAPS) expect(m.difficulties, m.id).toEqual(m.route === 'Lyn' ? ['Normal'] : undefined)
  })

  it("gives every tile a terrain from the game's table, with a cost for every movement type", () => {
    for (const code of new Set(FE7_MAPS.flatMap((m) => m.grid.flatMap(rowCodes)))) {
      const info = FE7_TERRAIN[code]
      expect(info, code).toBeDefined()
      for (const mc of FE7_MOVE_CLASSES) expect(mc in info!.move, `${code} ${mc}`).toBe(true)
    }
    expect(FE7_TERRAIN.bb).toMatchObject({ def: 2, avo: 20, heal: 20 })
    expect(FE7_TERRAIN.bc).toMatchObject({ def: 2, res: 5, avo: 20, heal: 10 })
    const peak = FE7_TERRAIN.bu!.move
    expect(Object.entries(peak).filter(([, c]) => c !== null).map(([k]) => k)).toEqual(['Brigands', 'Berserkers', 'Fliers'])
    expect(FE7_TERRAIN.tm!.move['Infantry']).toBe(2)
  })

  it('places every unit inside its map', () => {
    for (const m of FE7_MAPS) {
      for (const u of allUnits(m)) {
        const [x, y] = u.tile
        expect(x >= 1 && x <= m.width && y >= 1 && y <= m.height, `${m.id} ${u.name} ${u.tile}`).toBe(true)
      }
    }
  })

  it("starts each chapter with the enemies the Fire Emblem Wiki counts (its chapter data, per story and difficulty)", () => {
    // [Normal, Hard] from each chapter page's "enemy" figure, reinforcements left out; Lyn's story has Normal only.
    const wiki: Record<string, number[]> = {
      'fe7-lyn-prologue': [2], 'fe7-lyn-1': [5], 'fe7-lyn-2': [6], 'fe7-lyn-3': [9], 'fe7-lyn-4': [14], 'fe7-lyn-5': [7],
      'fe7-lyn-6': [7], 'fe7-lyn-7': [11], 'fe7-lyn-7x': [12], 'fe7-lyn-8': [14], 'fe7-lyn-9': [5], 'fe7-lyn-10': [11],
      'fe7-e-11': [10, 13], 'fe7-e-12': [15, 20], 'fe7-e-13': [12, 16], 'fe7-e-13x': [13, 17], 'fe7-e-14': [21, 22],
      'fe7-e-15': [19, 21], 'fe7-e-16': [25, 28], 'fe7-e-16x': [14, 21], 'fe7-e-17': [18, 20], 'fe7-e-18': [21, 29],
      'fe7-e-18x': [24, 27], 'fe7-e-19': [26, 33], 'fe7-e-20': [18, 26], 'fe7-e-21': [14, 22], 'fe7-e-22': [20, 27],
      'fe7-e-22x': [15, 19], 'fe7-e-23-lloyd': [18, 28], 'fe7-e-23-linus': [27, 37], 'fe7-e-24': [23, 34],
      'fe7-e-25-kenneth': [25, 34], 'fe7-e-25-jerme': [38, 46], 'fe7-e-26': [28, 35], 'fe7-e-26x': [28, 36], 'fe7-e-27': [43, 43],
      'fe7-e-28': [26, 32], 'fe7-e-29': [28, 35], 'fe7-e-29x': [0, 0], 'fe7-e-30': [25, 36], 'fe7-e-final': [17, 17],
      'fe7-e-final-2': [7, 7],
      'fe7-h-11': [9, 10], 'fe7-h-12': [12, 16], 'fe7-h-13': [14, 19], 'fe7-h-13x': [15, 21], 'fe7-h-14': [18, 30],
      'fe7-h-15': [10, 16], 'fe7-h-16': [18, 24], 'fe7-h-17': [25, 29], 'fe7-h-17x': [14, 21], 'fe7-h-18': [11, 24],
      'fe7-h-19': [21, 33], 'fe7-h-19x': [20, 30], 'fe7-h-19x-2': [23, 27], 'fe7-h-20': [25, 38], 'fe7-h-21': [16, 23],
      'fe7-h-22': [16, 36], 'fe7-h-23': [20, 31], 'fe7-h-23x': [15, 21], 'fe7-h-24-lloyd': [19, 28], 'fe7-h-24-linus': [25, 39],
      'fe7-h-25': [27, 27], 'fe7-h-26': [24, 34], 'fe7-h-27-kenneth': [24, 36],
      // The wiki gives Hector Hard 50; the event data's Hector Hard group (the fourth enemy group of Chapter 25b's event data,
      // read in scripts/build-fe7-maps.py) holds 54 units, all of them enemies on distinct tiles. The game wins.
      'fe7-h-27-jerme': [38, 54],
      'fe7-h-28': [34, 39], 'fe7-h-28x': [32, 50], 'fe7-h-29': [43, 45], 'fe7-h-30': [22, 22], 'fe7-h-31': [27, 37],
      'fe7-h-31x': [0, 0], 'fe7-h-32': [32, 39], 'fe7-h-32x': [17, 17], 'fe7-h-final': [17, 17], 'fe7-h-final-2': [7, 7],
    }
    for (const m of FE7_MAPS) {
      const [normal, hard] = wiki[m.id]
      expect(red(m, 'Normal'), `${m.id} Normal`).toBe(normal)
      if (hard !== undefined) expect(red(m, 'Hard'), `${m.id} Hard`).toBe(hard)
    }
  })

  it("plays each opening: Taking Leave's brigands round Groznyi, Marcus, Lowen and Rebecca beside Eliwood", () => {
    const m = map('fe7-e-11')
    expect(m.units.find((u) => u.name === 'Groznyi')).toMatchObject({ type: 'boss', carries: ['Iron axe'] })
    expect(m.forced!.map((f) => f.name)).toEqual(['Marcus', 'Lowen', 'Rebecca'])
    expect(m.lord).toBe('Eliwood')
    // A chapter with preparations starts with the event data's enemy group for the story and difficulty.
    expect(map('fe7-h-14').units.filter((u) => u.name === 'Erik')).toHaveLength(2)
  })

  it('reads who recruits whom, per story', () => {
    const talk = (id: string, name: string) =>
      [...allUnits(map(id)), ...(map(id).joiners ?? [])].find((u) => u.name === name && u.talk)?.talk
    expect(talk('fe7-lyn-5', 'Erk')).toBe('Recruit: talk with Lyn')
    expect(talk('fe7-e-13', 'Guy')).toBe('Recruit: talk with Matthew')
    expect(talk('fe7-e-22', 'Hawkeye')).toBe('Recruit: talk with Eliwood')
    expect(talk('fe7-h-22', 'Hawkeye')).toBeUndefined()
    expect(talk('fe7-h-23', 'Hawkeye')).toBe('Recruit: talk with Hector')
  })

  it('says when the gaiden chapters and the split chapters are played', () => {
    expect(map('fe7-lyn-7x').notes[0]).toMatch(/^Opens if Chapter 7 is cleared within 15 turns\./)
    expect(map('fe7-h-17x').notes[0]).toMatch(/^Opens if Chapter 17 is cleared/)
    expect(map('fe7-e-16x').notes[0]).toMatch(/^Opens if Chapter 16 is cleared/)
    expect(map('fe7-h-32x').notes[0]).toMatch(/within 20 turns/)
    expect(map('fe7-e-25-jerme').notes[0]).toMatch(/^Played when Guy, Dorcas, Bartre and Raven/)
  })

  it("marks looters from the movement AI: what each goes for, and the exits a leaver heads for", () => {
    for (const m of FE7_MAPS) {
      const units = [...m.units, ...(m.reinforcements ?? []).flatMap((g) => g.units), ...(m.joiners ?? [])]
      const has = (t: string) => m.objects.some((o) => o.type === t)
      for (const u of units) {
        // A looter only where there's something to loot, and its note says what.
        if (u.looter) {
          expect(has('village') || has('chest'), `${m.id} ${u.name}`).toBe(true)
          expect(u.note, `${m.id} ${u.name}`).toMatch(/[Gg]oes for the (villages|chests|villages and chests), (razing|emptying|razing or emptying) what it reaches/)
        }
        // Exits only for a unit whose note says it leaves, each on the map.
        if (u.goesTo) {
          expect(u.note, `${m.id} ${u.name}`).toMatch(/leaves the map/)
          for (const [x, y] of u.goesTo) expect(x >= 1 && x <= m.width && y >= 1 && y <= m.height, `${m.id} ${u.name}`).toBe(true)
        }
      }
    }
  })

  it('reads the looters: Legault for the chests and out by the stairs, the brigands for the villages they can raze', () => {
    const legault = map('fe7-h-20').units.find((u) => u.name === 'Legault')!
    expect(legault).toMatchObject({ looter: true, goesTo: [[1, 21], [1, 20], [1, 19]] })
    expect(legault.note).toBe('Lv 12 Thief; goes for the chests, emptying what it reaches, then leaves the map by an exit')
    // A village names the looters on the map at the start that can raze it.
    expect(map('fe7-lyn-3').objects.filter((o) => o.type === 'village').map((o) => o.note)).toEqual([
      'Brigand can raze it before you visit. Wil joins your army.',
      'Brigand can raze it before you visit.',
    ])
    // The Corsairs of Hector's Chapter 24 (Linus) wait a turn first (their script's 0x0E, then 0x04's).
    expect(map('fe7-h-24-linus').units.filter((u) => u.note === 'Lv 10; after a turn, goes for the villages, razing what it reaches')).toHaveLength(7)
  })

  it("keeps each difficulty's level, says on Hard what Hard gives that the level doesn't, and reads the fog from the scripts", () => {
    // A unit whose Hard group gives it another level is one entry saying both (The Port of Badon's Archer).
    expect(map('fe7-e-16x').units.find((u) => u.note === 'Lv 8 (Hard 17)')).toMatchObject({ name: 'Archer' })
    // Hector Hard: 5 levels' worth for every foe. On Hard in either story, a promoted foe the game levels gets 19 rather than 9.
    const hard = (id: string) => (map(id).notesOn ?? []).filter((n) => n.difficulties.join() === 'Hard').map((n) => n.note).join(' ')
    for (const m of FE7_MAPS) {
      if (m.route === 'Hector') expect(hard(m.id), m.id).toMatch(/^On Hard, foes gain 5 levels' worth of their class's growth/)
      else expect(hard(m.id), m.id).not.toMatch(/foes gain/)
    }
    expect(hard('fe7-e-16x')).toMatch(/^On Hard, a promoted foe the game levels gets 19 extra levels' worth .* rather than Normal's 9/)
    expect(FE7_MAPS.filter((m) => m.route === 'Lyn').every((m) => !m.notesOn)).toBe(true)
    // Living Legend: fog on Hector Hard only (its turn-1 event's condition), none in Eliwood's story.
    expect(map('fe7-h-23').fogOn).toEqual(['Hard'])
    expect(map('fe7-h-23').fog).toBeUndefined()
    expect(map('fe7-e-22').fog ?? map('fe7-e-22').fogOn).toBeUndefined()
    // A Grim Reunion fogs over on turn 3; Battle before Dawn's fog lifts on turn 16.
    expect(map('fe7-lyn-9')).toMatchObject({ fog: true, notes: expect.arrayContaining(['Fog of war from turn 3, your phase.']) })
    for (const id of ['fe7-e-26', 'fe7-h-28']) expect(map(id).notes, id).toContain('The fog lifts on turn 16, your phase.')
  })
})

describe("The Blazing Blade's story under the spoiler block", () => {
  it("walks Lyn's story, then Eliwood's or Hector's, splitting at Lloyd or Linus and at Kenneth or Jerme", () => {
    expect(walkFork(FE7_FORK, '').story.maps).toHaveLength(12)
    const e = walkFork(FE7_FORK, 'eliwood/lloyd/kenneth').story.maps.map((m) => m.id)
    expect(e).toContain('fe7-e-23-lloyd')
    expect(e).toContain('fe7-e-25-kenneth')
    expect(e).not.toContain('fe7-e-23-linus')
    expect(e[e.length - 1]).toBe('fe7-e-final-2')
    const h = walkFork(FE7_FORK, 'hector/linus/jerme').story.maps.map((m) => m.id)
    expect(h.filter((id) => id.startsWith('fe7-h'))).toHaveLength(32)
    // Every map is in some story.
    const reached = new Set<string>()
    for (const r of ['eliwood/lloyd/kenneth', 'eliwood/linus/jerme', 'hector/lloyd/kenneth', 'hector/linus/jerme'])
      for (const m of walkFork(FE7_FORK, r).story.maps) reached.add(m.id)
    for (const m of FE7_MAPS) expect(reached.has(m.id), m.id).toBe(true)
  })

  it('names chapters by story without the block', () => {
    expect(FE7_STORY.name(map('fe7-h-13'))).toBe("Chapter 13, Hector's story")
    expect(FE7_STORY.name(map('fe7-lyn-prologue'))).toBe('Prologue')
  })
})

describe("The Blazing Blade's weapons, triangle and supports", () => {
  it("reads the item table: Durandal is Eliwood's, effective against dragons; Luna ignores defence", () => {
    const w = (name: string) => FE7_WEAPONS.find((x) => x.name === name)!
    expect(w('Durandal')).toMatchObject({ mt: 17, rank: 'Prf', effective: ['wyvern'], stats: { str: 5 } })
    expect(w('Durandal').rules).toContain('Eliwood only')
    expect(w('Luna').rules).toContain("The target's Def or Res counts as 0")
    expect(w('Eclipse').rules).toContain("Deals half the target's current HP, rounded up")
    expect(w('Lancereaver').rules).toContain('Reverses the weapon triangle and doubles it')
  })

  it('reads the magic swords from the battle code: Res at either range; magic, with half Str and no crits, from 2 tiles away', () => {
    const w = (name: string) => FE7_WEAPONS.find((x) => x.name === name)!
    expect(w('Light Brand').rules).toEqual([
      "Strikes with light magic from 2 tiles away (Light in the weapon triangle): half the wielder's Str adds to its Mt, rounded up, " +
        "and it can't land critical hits",
      'The target defends with its Res at either range',
      // The EXP routine gives none for a strike with magic (0x08029B4E).
      'Gives no weapon EXP from 2 tiles away',
    ])
    expect(w('Runesword').rules).toContain('Gives no weapon EXP')
    expect(w('Wind sword').rules?.[0]).toMatch(/^Strikes with anima magic from 2 tiles away \(Anima in the weapon triangle\)/)
    // The Runesword is dark magic at any range.
    expect(w('Runesword').rules?.[0]).toBe(
      "Strikes with dark magic (Dark in the weapon triangle): half the wielder's Str adds to its Mt, rounded up, the target defends " +
        "with its Res, and it can't land critical hits",
    )
  })

  it("reads drops: a foe whose character or class has ability 0x08000000 drops its last item (the Final Chapter's ghosts)", () => {
    const final = map('fe7-e-final')
    expect(final.units.find((u) => u.name === 'Lloyd')!.drops).toEqual(['Regal blade'])
    expect(final.units.find((u) => u.name === 'Darin')!.drops).toEqual(['Rex Hasta'])
    expect(FE7_LISTED.find((x) => x.name === 'Regal blade')!.foeOnly).toBeUndefined()
  })

  it('lists only what turns up, marking what only foes carry', () => {
    for (const x of FE7_LISTED) expect(FE7_ITEM_SOURCES[x.name]?.length, x.name).toBeGreaterThan(0)
    expect(FE7_LISTED.find((x) => x.name === 'Iron sword')!.foeOnly).toBeUndefined()
  })

  it("counts a unit's starting items once per story, where it joins, not every chapter the opening reloads it", () => {
    const joins = new Map<string, Set<string>>()
    for (const list of Object.values(FE7_ITEM_SOURCES)) {
      for (const s of list.filter((x) => x.kind.startsWith('kit'))) {
        const key = `${s.text.match(/^Carried by (.+?)(,| on)/)![1]} in ${map(s.mapId).route}'s story`
        joins.set(key, new Set([...(joins.get(key) ?? []), s.mapId.replace(/-(kenneth|jerme|lloyd|linus)$/, '')]))
      }
    }
    // The two versions of a split chapter are one chapter (Karel joins in either version of Chapter 25).
    for (const [who, chapters] of joins) expect([...chapters], who).toHaveLength(1)
    const where = (name: string) => FE7_ITEM_SOURCES[name].map((s) => `${s.mapId}: ${s.text}`)
    expect(where('Mani Katti')).toEqual([
      'fe7-lyn-2: Given to Lyn at the end of the chapter',
      'fe7-e-15: Carried by Lyn on joining',
      'fe7-h-16: Carried by Lyn on joining',
    ])
    // Athos joins in the Final Chapter with the legendary weapons; a routine in the opening adds the Sol Katti (0x0807DBF5).
    for (const name of ['Durandal', 'Armads', 'Forblaze', 'Aureola', 'Sol Katti'])
      expect(where(name), name).toEqual(['fe7-e-final: Carried by Athos on joining', 'fe7-h-final: Carried by Athos on joining'])
    // What a foe holds is only said for a weapon nothing else gives, difficulty by difficulty.
    const holds = (s: { difficulties?: string[] }, d: string) => !s.difficulties || s.difficulties.includes(d)
    for (const [name, list] of Object.entries(FE7_ITEM_SOURCES))
      for (const d of ['Normal', 'Hard'])
        if (list.some((s) => !s.kind.startsWith('foe') && holds(s, d)))
          expect(list.filter((s) => s.kind.startsWith('foe') && holds(s, d)), `${name} on ${d}`).toEqual([])
  })

  it('says which difficulties a line holds on, so the picked one shows only its own', () => {
    // Erik drops a Silver lance on Normal and a Horseslayer on Hard.
    const erik = (item: string) => FE7_ITEM_SOURCES[item].filter((s) => s.mapId === 'fe7-e-14' && s.text === 'Dropped by Erik')
    expect(erik('Silver lance').map((s) => s.difficulties)).toEqual([['Normal']])
    expect(erik('Horseslayer').map((s) => s.difficulties)).toEqual([['Hard']])
    // Fiora brings an Axereaver on Hard.
    expect(FE7_ITEM_SOURCES['Axereaver'].filter((s) => s.text === 'Carried by Fiora on joining').map((s) => s.difficulties)).toEqual([['Hard'], ['Hard']])
    // Nothing else gives an Aura on Hard, or a Purge on Normal, so the foes who carry them there are said (on that one).
    const on = (item: string, d: string) => FE7_ITEM_SOURCES[item].filter((s) => !s.difficulties || s.difficulties.includes(d))
    expect(on('Aura', 'Hard').map((s) => s.text)).toContain('Carried by Kenneth, a foe')
    // Vaida brings her Spear when a talk recruits her in Cog of Destiny, on both difficulties, so no foe's Spear is said: Eubans's
    // drop on Normal stays.
    expect(FE7_ITEM_SOURCES['Spear'].map((s) => `${s.mapId} ${s.kind}`)).toEqual(['fe7-e-21 drop', 'fe7-e-27 kit-later', 'fe7-h-22 drop', 'fe7-h-29 kit-later'])
    expect(on('Purge', 'Normal').length).toBeGreaterThan(0)
    // Lyn's story is played on Normal only: its lines say nothing about difficulty.
    for (const list of Object.values(FE7_ITEM_SOURCES)) for (const s of list) if (s.mapId.startsWith('fe7-lyn')) expect(s.difficulties).toBeUndefined()
  })

  it('gives the triangle 15 hit and 1 Mt, and supports at 81, 161 and 241 points', () => {
    expect([FE7_TRIANGLE.hit, FE7_TRIANGLE.mt]).toEqual([15, 1])
    expect(FE7_SUPPORTS.levels).toEqual({ C: 81, B: 161, A: 241 })
    expect(gbaSupportBonus(FE7_SUPPORTS, 'Fire', [{ affinity: 'Thunder', level: 1 }])).toEqual({ atk: 0, def: 0, hit: 2, avoid: 5, crit: 5, dodge: 2 })
  })
})

describe("The Blazing Blade's maps, the user's notes (2026-11-23)", () => {
  const at = (m: ChapterMap, x: number, y: number) => rowCodes(m.grid[m.height - y])[x - 1]
  const light = (hex: string) => [1, 3, 5].reduce((a, i) => a + parseInt(hex.slice(i, i + 2), 16), 0)

  it("draws the Finals' staircases across their whole width, and Hector 19x's short bright grass as grass, not paving", () => {
    for (const id of ['fe7-e-final', 'fe7-h-final'])
      for (const k of ['8,19', '9,19', '10,19', '8,18', '10,18', '8,1', '9,1', '10,1']) expect(map(id).decor?.[k], `${id} ${k}`).toBe('stairs')
    for (const id of ['fe7-e-final-2', 'fe7-h-final-2'])
      for (let y = 2; y <= 14; y++) for (const x of [11, 12, 13, 14, 15]) expect(map(id).decor?.[`${x},${y}`], `${id} ${x},${y}`).toBe('stairs')
    expect([at(map('fe7-h-19x-2'), 3, 1), at(map('fe7-h-19x-2'), 1, 13)]).toEqual(['t0', 't0'])
    expect(FE7_MAPS.some((m) => m.grid.some((r) => rowCodes(r).includes('gb')))).toBe(true) // the towns' yellow paving stays
  })

  it("keeps its low stone walls a step apart from its floors, stands its dock's barrel on the dock, and turns round the buildings the user turned", () => {
    for (const id of ['fe7-lyn-3', 'fe7-e-16x']) {
      const f = map(id).fills!
      expect(light(f.wg!), id).toBeLessThan(Math.min(light(f.gf!), light(f.ga!)) - 60)
    }
    // Its inn is a house, as the game plays it (the user: no need to tell it apart); the barrel at the dock's edge on the dock.
    expect(map('fe7-e-16x').standOn).toEqual({ '3,9': 't3' })
    expect(map('fe7-lyn-6').mirror).toEqual([[2, 3, 2, 3]])
    expect(map('fe7-e-12').mirror).toEqual([[4, 4, 15, 15]])
  })

  it('takes the viewer rules settled while finishing it: whole bridges, deck shops, sand yards, clear signs', () => {
    for (const m of FE7_MAPS) for (const rule of ['wideBridges', 'deckShops', 'sandYards', 'clearSigns'] as const) expect(m[rule], `${m.id} ${rule}`).toBe(true)
    // Eliwood 13's short bridge two tiles tall in a river running north to south: laid east to west.
    expect(wideBridgeSpans(map('fe7-e-13')).get('11,2')).toBe('ew')
  })
})

describe("The Blazing Blade's look-over fixes (the user's marks, 2026-11-26)", () => {
  const where = (item: string, text: RegExp) => (FE7_ITEM_SOURCES[item] ?? []).filter((s) => text.test(s.text)).map((s) => `${s.mapId} ${s.kind}`)
  const groups = (id: string) => map(id).reinforcements ?? []

  it("plays both answers of Pale Flower of Darkness's turn-10 check: Harken, or Karel", () => {
    // Kenneth's version (0x0807D4ED): Harken if at most one of flags 9-11 is set, which the three promoted foes' deaths set.
    const harken = groups('fe7-e-25-kenneth').find((g) => g.units.some((u) => u.name === 'Harken'))!
    expect(harken.when).toBe('Turn 10, your phase, if at most one of the Sage at (4, 12), the Druid at (3, 24) and the Bishop at (14, 13) is defeated')
    expect(harken.units[0].talk).toBe('Recruit: talk with Eliwood or Hector or Oswin or Lowen or Marcus or Isadora')
    expect(map('fe7-e-25-kenneth').joiners!.find((j) => j.name === 'Karel')!.when).toBe(
      'Turn 10, your phase, if two or more of the Sage at (4, 12), the Druid at (3, 24) and the Bishop at (14, 13) are defeated',
    )
    // Jerme's (0x0807D529): Harken if at most 3 of flags 9-0x11 are set, the nine doors' own.
    expect(groups('fe7-h-27-jerme').find((g) => g.units.some((u) => u.name === 'Harken'))!.when).toBe('Turn 10, your phase, if at most three of its nine doors are opened')
    expect(map('fe7-h-27-jerme').joiners!.find((j) => j.name === 'Karel')!.when).toBe('Turn 10, your phase, if four or more of its nine doors are opened')
    expect(where('Brave sword', /Harken/)).toEqual(['fe7-e-25-kenneth kit-later', 'fe7-e-25-jerme kit-later', 'fe7-h-27-kenneth kit-later', 'fe7-h-27-jerme kit-later'])
  })

  it("places Karla in Hector's 31x if Bartre is deployed as a Warrior of Lv 5 or more, and says what their fight does", () => {
    const karla = map('fe7-h-31x').joiners!.find((j) => j.name === 'Karla')!
    expect(karla.when).toBe('Turn 1, your phase, if Bartre is deployed as a Warrior of Lv 5 or more')
    expect(karla.talk).toBe(
      'Recruit: talk with Bartre: if Bartre holds a weapon he can use, the two fight, and she joins your army if both survive it (one who falls dies); without one, she leaves the map',
    )
    expect(where('Wo Dao', /Karla/)).toEqual(['fe7-h-31x kit-later'])
  })

  it("plays Cog of Destiny's turn events with their areas' flags set, pass by pass: Vaida's on the first", () => {
    for (const id of ['fe7-e-27', 'fe7-h-29']) {
      expect(groups(id).length, id).toBe(6)
      for (const g of groups(id)) expect(g.areas, `${id} ${g.id}`).toHaveLength(1)
      const vaida = groups(id).find((g) => g.units.some((u) => u.name === 'Vaida'))!
      expect(vaida.when).toBe('Your phase, the turn after one of your units stops in the marked area, unless more than 49 foes are on the map')
      expect(vaida.areas).toEqual([{ who: 'player', rect: [1, 12, 16, 27] }])
      // Her load is skipped once her death (any chapter) has set flag 0x89.
      expect(vaida.units.find((u) => u.name === 'Vaida')!.note).toBe('Lv 9 Wyvern Lord; placed only if not defeated in an earlier chapter')
    }
    expect(groups('fe7-e-27')[0].when).toBe('Your phase, 1, 3, 5 and 7 turns after one of your units stops in the marked area')
    expect(where('Spear', /Vaida/)).toEqual(['fe7-e-27 kit-later', 'fe7-h-29 kit-later'])
  })

  it("has Nils join at the end of Cog of Destiny, and Matthew and Serra in Eliwood's Chapter 12", () => {
    // New Resolve's opening makes Nils a unit in the not-yet-joined state (0x72 with 0x10000); Ninis's Grace and the Elixir are
    // Ninian's. Cog of Destiny's end loads him with the record's Vulnerary.
    for (const item of ["Ninis's Grace", 'Elixir']) expect(where(item, /Nils/), item).toEqual([])
    expect(where('Vulnerary', /Nils/)).toEqual(['fe7-lyn-7 kit', 'fe7-e-27 kit-later', 'fe7-h-29 kit-later'])
    // Chapter 12's turn 4 loads them as yours; 0x6F only hides your units, so they're yours from Chapter 13 (not 16x's reload).
    expect(where('Lockpick', /Matthew/)).toEqual(['fe7-lyn-6 kit-later', 'fe7-e-12 kit-later', 'fe7-h-11 kit'])
    expect(where('Heal', /Serra/)).toEqual(['fe7-lyn-5 kit-later', 'fe7-e-12 kit-later', 'fe7-h-12 kit'])
  })

  it("names the Final Chapter's two maps by their goals, the game's own text", () => {
    expect([map('fe7-e-final').title, map('fe7-e-final-2').title]).toEqual(['Light (Defeat the dark druid, Nergal)', 'Light (Defeat the ancient fire dragon)'])
    expect(map('fe7-h-19x-2').heading).toBe('Ch.19x pt 2')
  })
})

describe("The Blazing Blade's audit marks (2026-12-05) and Items tab (2026-12-06)", () => {
  const w = (name: string) => FE7_WEAPONS.find((x) => x.name === name)!
  const item = (name: string) => FE7_ITEMS.find((x) => x.name === name)!

  it('reads the locks, the Swordslayer, Eclipse and the healing staves in the code', () => {
    expect(w('Wo Dao').rules).toContain('Myrmidons, Swordmasters and Lyn (Lord, Blade Lord) only')
    expect(w('Flametongue').rules).toContain('Fire Dragons only')
    expect(w('Swordslayer').effective).toEqual(['fe7-swordfighter'])
    expect(w('Eclipse').rules).toEqual(expect.arrayContaining(["Can't land critical hits", "Can't make a follow-up attack"]))
    expect(w('Fortify').effect).toBe('Restores Mag + 10 HP to every ally within range.')
    expect(w('Mend').effect).toBe('Restores Mag + 20 HP to an adjacent ally.')
  })

  it("tells the Torch staff from the Torch and Vaida's Spear from the Spear", () => {
    // The staff: the secret shops and the Dread Isle's Thieves alone; the villages and the rest give the one-use Torch.
    expect([...new Set(FE7_ITEM_SOURCES['Torch (staff)'].map((s) => s.kind))].sort()).toEqual(['drop', 'shop'])
    expect(FE7_ITEM_SOURCES['Torch'].some((s) => s.kind === 'village')).toBe(true)
    expect(FE7_ITEM_SOURCES["Spear (Vaida's)"]).toContainEqual({ mapId: 'fe7-e-24', kind: 'foe', text: 'Carried by Vaida, a foe' })
    expect(FE7_LISTED.find((x) => x.name === "Spear (Vaida's)")?.foeOnly).toBe(true)
  })

  it('lists every other item by what the item code does', () => {
    expect(item('Vulnerary')).toMatchObject({ uses: 3, effect: 'Restores 10 HP.' })
    expect(item('Elixir').effect).toContain('all HP')
    expect(item('Heaven seal').effect).toContain("never the story's own lord")
    expect(item('Earth seal').effect).toContain('Brigand to Berserker')
    expect(item('Ocean seal').effect).toBe('Promotes a unit of Lv 10 or more: Pirate to Berserker.')
    expect(item('Fell contract').effect).toBe('Promotes a unit of Lv 10 or more: Thief to Assassin.')
    expect(item('Delphi shield').effect).toContain('Rienfleche')
    expect(item('Chest key (5 uses)').uses).toBe(5)
    expect(FE7_ITEM_SOURCES["Afa's Drops"].map((s) => s.mapId)).toEqual(['fe7-e-22', 'fe7-h-23'])
    expect(item('Red gem').category).toBe('Treasure')
    expect(FE7_ITEMS.some((x) => ['Gold', '3, 000 G', 'Emblem seal', 'Dance'].includes(x.name))).toBe(false)
  })
})
