import { describe, expect, it } from 'vitest'
import { FE12_ITEM_SOURCES } from '../../data/fe12/fe12ItemSources'
import { FE12_ITEMS } from '../../data/fe12/fe12Items'
import { FE12_LISTED } from '../../data/fe12/fe12Listed'
import { FE12_MAPS } from '../../data/fe12/fe12Maps'
import { FE12_FORK, FE12_MAP_SET, FE12_STORY } from '../../data/fe12/fe12MapSet'
import { FE12_SUPPORTS } from '../../data/fe12/fe12Supports'
import { FE12_TERRAIN } from '../../data/fe12/fe12Terrain'
import { FE12_TRIANGLE } from '../../data/fe12/fe12Triangle'
import { FE12_WEAPONS } from '../../data/fe12/fe12Weapons'
import { GAMES, MISSING_GAMES } from '../../games'
import { rowCodes, wholeBridgeBoxes } from '../maps'
import { walkFork } from '../spoiler'

const map = (id: string) => FE12_MAPS.find((m) => m.id === id)!
const weapon = (name: string) => FE12_WEAPONS.find((w) => w.name === name)!
const MODES = ['Normal', 'Hard', 'Maniac', 'Lunatic', 'Reverse Lunatic']

describe("New Mystery of the Emblem's chapters", () => {
  it('is in the picker as the 12th game, no longer a placeholder', () => {
    expect(GAMES.find((g) => g.id === 'fe12')).toMatchObject({ number: 12, hitSystem: '2rn' })
    expect(MISSING_GAMES.some((g) => g.number === 12)).toBe(false)
  })

  it('has Prologue I-VIII (IV, VI and VII twice), Chapters 1-23 with each gaiden chapter where it comes, and the Endgame', () => {
    expect(FE12_STORY.maps.map((m) => m.id)).toEqual([
      'fe12-p1', 'fe12-p2', 'fe12-p3', 'fe12-p4', 'fe12-p4b', 'fe12-p5', 'fe12-p6', 'fe12-p6b', 'fe12-p7', 'fe12-p7b', 'fe12-p8',
      'fe12-1', 'fe12-2', 'fe12-3', 'fe12-3x', 'fe12-4', 'fe12-5', 'fe12-6', 'fe12-6x', 'fe12-7', 'fe12-8', 'fe12-9', 'fe12-10',
      'fe12-10x', 'fe12-11', 'fe12-12', 'fe12-13', 'fe12-13x', 'fe12-14', 'fe12-15', 'fe12-16', 'fe12-16x', 'fe12-17', 'fe12-18',
      'fe12-19', 'fe12-20', 'fe12-20x', 'fe12-21', 'fe12-22', 'fe12-23', 'fe12-final',
    ])
    // The Archanean Chronicles and the downloadable chapters are a list of their own.
    expect(FE12_MAP_SET.extras!.maps.map((m) => m.id)).toEqual([
      'fe12-ac1', 'fe12-ac2', 'fe12-ac3', 'fe12-ac4', 'fe12-dl1', 'fe12-dl2', 'fe12-dl3',
    ])
  })

  it("splits three times in the prologue: the answer at the end of III, V and VI picks the next chapter's version", () => {
    const ids = (route: string) => walkFork(FE12_FORK, route).story.maps.map((m) => m.id)
    expect(FE12_FORK.choices.map((c) => c.label)).toEqual(['Prologue IV (Yes)', 'Prologue IV (No)'])
    // Each split asks the game's own question (the message its Ending's DialogYesNo follows), its buttons the chapter, then the answer.
    expect(FE12_FORK.question).toMatch(/^At the end of Prologue III, Jagen asks: "Don't tell me you're still in the dark/)
    expect(FE12_FORK.choices.map((c) => c.proceed)).toEqual(['Proceed to Prologue IV: answered Yes', 'Proceed to Prologue IV: answered No'])
    expect(FE12_FORK.choices[0].fork!.question).toBe(`At the end of Prologue V, Katarina asks: "What's the matter, Kris? Is there something bothering you?"`)
    expect(FE12_FORK.choices[0].fork!.choices[1].fork!.question).toMatch(/^At the end of Prologue VI, Katarina asks: /)
    const yes = ids('yes/yes/yes')
    expect(yes.slice(0, 11)).toEqual(['fe12-p1', 'fe12-p2', 'fe12-p3', 'fe12-p4b', 'fe12-p5', 'fe12-p6b', 'fe12-p7b', 'fe12-p8', 'fe12-1', 'fe12-2', 'fe12-3'])
    const mixed = ids('no/yes/no')
    expect(mixed.slice(0, 8)).toEqual(['fe12-p1', 'fe12-p2', 'fe12-p3', 'fe12-p4', 'fe12-p5', 'fe12-p6b', 'fe12-p7', 'fe12-p8'])
    expect(mixed.at(-1)).toBe('fe12-final')
  })

  it('takes its names and titles from the translation patch, and its five modes from its menu', () => {
    expect(map('fe12-1').title).toBe('Grustian Expedition')
    expect(map('fe12-final').title).toBe('Light and Shadow')
    expect(map('fe12-ac1').title).toBe('Fall')
    expect(FE12_MAP_SET.difficulties.map((d) => d.value)).toEqual(MODES)
    expect(map('fe12-1').defeat).toBe('Marth or Kris is defeated')
    expect(map('fe12-p1').defeat).toBe('Kris is defeated')
  })

  it('opens each gaiden chapter by a turn limit the difficulty scales (GetNormalizeTurn), or another way', () => {
    const turns = (id: string) =>
      MODES.map((mode) => {
        const n = [...(map(id).notes ?? []), ...(map(id).notesOn ?? []).filter((x) => x.difficulties.includes(mode as never)).map((x) => x.note)]
        return Number(/by turn (\d+)/.exec(n.find((x) => x.startsWith('Opens if')) ?? '')?.[1])
      })
    // 24 turns x 100, 120, 140, 160 and 180%, rounded down.
    expect(turns('fe12-3x')).toEqual([24, 28, 33, 38, 43])
    expect(turns('fe12-10x')).toEqual([15, 18, 21, 24, 27])
    const say = (id: string) => (map(id).notesOn ?? []).find((n) => n.note.startsWith('Opens if'))!.note
    expect(say('fe12-6x')).toContain('or if Rickard is in your army when it ends')
    expect(say('fe12-13x')).toContain('or if no foe has escaped the map')
    expect(say('fe12-16x')).toContain('Kris is in a promoted class at level 5 or higher')
    expect(say('fe12-20x')).toContain('at least 3 of Roshea, Wolf, Sedgar, Vyland and Midia')
    // Prologue VIII's end sets 3x's flag too; Chapter 20 goes on only with the Binding Shield (its ChapterNext, else BadEnd).
    expect(say('fe12-3x')).toContain('or if no more than 1 of your units fell in the prologue')
    expect(say('fe12-20x')).toContain('and only once the Binding Shield is completed there')
    expect(map('fe12-20').notes).toContain(
      'The story goes on only if the Binding Shield is completed here, with all five orbs gathered; otherwise the game ends after this chapter.',
    )
  })
})

describe("New Mystery of the Emblem's maps", () => {
  it('keeps the units each mode places, its items gated and its weapons stepped up as the foe builder does', () => {
    // Chapter 15's Paladin: its Ridersbane (a 0x7d weapon) forged Mt +4 on Maniac, +8 on Lunatic (tier 3).
    const paladins = map('fe12-15').units.filter((u) => u.name === 'Paladin' && u.note?.includes('Ridersbane'))
    expect(paladins.map((u) => [u.difficulties, u.carries?.[0]])).toEqual([
      [['Normal', 'Hard'], 'Ridersbane'],
      [['Maniac'], 'Ridersbane (forged: Mt +4, Hit +20)'],
      [['Lunatic', 'Reverse Lunatic'], 'Ridersbane (forged: Mt +8, Hit +20)'],
    ])
    // Each mode's own levels and rank floor, Lunatic's +10 hit and Reverse Lunatic's order.
    const on = (mode: string) => map('fe12-15').notesOn!.filter((n) => n.difficulties.includes(mode as never)).map((n) => n.note)
    expect(on('Hard')[0]).toContain("gain 8 levels' worth of growth")
    expect(on('Lunatic')[0]).toContain('Foes get +10 hit.')
    expect(on('Reverse Lunatic')[0]).toContain('the foe strikes first')
  })

  it("starts Prologue I with Kris; on Normal Jagen and the soldier come back with the tutorial's steps", () => {
    expect(map('fe12-p1').forced).toEqual([{ name: 'Kris', tile: [9, 1] }])
    expect(map('fe12-p1').units.map((u) => [u.name, u.difficulties])).toEqual([
      ['Jagen', ['Hard', 'Maniac', 'Lunatic', 'Reverse Lunatic']],
      ['Soldier', ['Hard', 'Maniac', 'Lunatic', 'Reverse Lunatic']],
    ])
  })

  it('has its secret shops (a VIP Card) with their limited stock, and its hidden treasures', () => {
    const shop = map('fe12-5').objects.find((o) => o.type === 'shop' && o.kind === 'Secret shop')
    expect(shop).toMatchObject({ stock: ['Master Seal (1 in stock)'] })
    expect(map('fe12-11').objects.filter((o) => o.type === 'hidden')).toHaveLength(10)
    expect(FE12_ITEM_SOURCES['Lady Sword']).toContainEqual(expect.objectContaining({ mapId: 'fe12-11', kind: 'hidden' }))
  })

  it("gives the Endgame's altars, where Medeus stands and the dragons appear, the summoning sigil's code", () => {
    expect(FE12_TERRAIN.oi).toMatchObject({ name: 'Altar', avo: 20, def: 2 })
    expect(Object.values(FE12_TERRAIN.oi!.move).every((c) => c === null)).toBe(true)
  })

  it('wins Archanean Chronicles 4 when Nyna reaches her tile', () => {
    expect(map('fe12-ac4').objectives).toEqual([{ type: 'arrive', tiles: [[23, 29]], label: 'Nyna arrives here' }])
  })

  it('sells the Iron weapons, Fire and Heal at the preparations, from Chapter 1', () => {
    const prep = (name: string) => FE12_ITEM_SOURCES[name].filter((s) => s.text === "Sold at the preparations' armory").map((s) => s.mapId)
    expect(prep('Iron Sword')[0]).toBe('fe12-1')
    expect(prep('Heal')).toContain('fe12-final')
    expect(prep('Iron Sword').some((id) => id.startsWith('fe12-p'))).toBe(false)
  })

})

/** Fire Emblem Wiki's chapter boxes (New Mystery tab, Normal): the grid's columns and rows, the foes on the map at the start, and
 * the reinforcements over the chapter. 16x's size is fireemblemwod.com's (the wiki has none); 20x's box says 15x21, its whole map
 * image with the border, whose grid inside is 13x19. Where a named foe and their stand-in are both listed (Chapters 8, 9, 16, 19),
 * the box counts one of each pair, as does the map. */
const WIKI: Record<string, [number, number, number, number | null]> = {
  p1: [9, 6, 0, 2], p2: [9, 6, 1, 1], p3: [9, 6, 2, 1], p4: [9, 6, 4, 0], p4b: [9, 6, 5, 0], p5: [12, 10, 6, 0], p6: [9, 6, 5, 0],
  p6b: [9, 6, 5, 0], p7: [11, 8, 7, 2], p7b: [11, 8, 7, 2], p8: [9, 18, 11, 4], 1: [20, 20, 11, 1], 2: [30, 30, 14, 0],
  3: [30, 30, 14, 5], '3x': [30, 6, 9, 2], 4: [30, 30, 18, 4], 5: [30, 24, 24, 1], 6: [30, 30, 20, 12], '6x': [9, 10, 12, 0],
  7: [30, 30, 17, 15], 8: [30, 30, 19, 13], 9: [30, 30, 18, 6], 10: [30, 30, 20, 0], '10x': [9, 15, 7, null], 11: [30, 30, 29, 0],
  12: [30, 30, 19, 11], 13: [30, 30, 28, 6], '13x': [16, 11, 9, 0], 14: [30, 30, 24, 3], 15: [30, 30, 33, 14], 16: [30, 30, 26, 4],
  '16x': [12, 9, 9, 2], 17: [30, 28, 29, 6], 18: [30, 22, 24, 16], 19: [30, 23, 26, 10], 20: [30, 28, 28, 16], '20x': [13, 19, 13, 0],
  21: [30, 30, 29, 4], 22: [30, 30, 32, 30], 23: [30, 30, 28, 10], final: [30, 30, 23, null], ac1: [14, 22, 22, 0],
  ac2: [30, 22, 22, 12], ac3: [22, 22, 29, 0], ac4: [30, 30, 29, 40], dl1: [21, 23, 20, 7], dl2: [22, 21, 26, 14], dl3: [21, 14, 16, 10],
}
const ORDINALS = ['first', 'second', 'third', 'fourth', 'fifth', 'sixth']
/** How many times a group comes, read from its time on a difficulty: 'Turns 4-8, enemy phase' 5, 'The first and third enemy phases
 * after...' 2, once for one set off by an event or that comes the first of its turns; null for one that goes on. */
const comes = (when: string): number | null => {
  if (/^Every /.test(when)) return null
  if (/: the first of them/.test(when) || /^(As the tutorial|When a unit enters|The first player phase with no foe)/.test(when)) return 1
  let m = /^Turns? ([\d, and-]+?), (enemy|player) phase/.exec(when)
  if (m) return m[1].split(/, | and /).reduce((n, p) => n + (p.includes('-') ? Number(p.split('-')[1]) - Number(p.split('-')[0]) + 1 : 1), 0)
  m = /^Each of the first (\d+) /.exec(when)
  if (m) return Number(m[1])
  m = /^The ([a-z, ]+?) (enemy|player) phases? /.exec(when)
  if (m) return m[1].split(/, | and /).filter((w) => ORDINALS.includes(w)).length
  return NaN
}
const onNormal = (u: { difficulties?: string[] }) => !u.difficulties || u.difficulties.includes('Normal')
const whenOn = (g: { when?: string | Partial<Record<string, string>> }, d: string) => (typeof g.when === 'string' ? g.when : g.when?.[d])

describe("New Mystery of the Emblem's maps against Fire Emblem Wiki", () => {
  it('has each grid and each Normal start of the chapter boxes', () => {
    for (const m of FE12_MAPS) {
      const [cols, rows, foes] = WIKI[m.id.slice(5)]
      expect([m.width, m.height], m.id).toEqual([cols, rows])
      const start = m.units.filter((u) => ['enemy', 'named', 'boss'].includes(u.type) && onNormal(u)).length
      // Prologue VI: Ogma (Draug) walks off the map in the opening on Normal and comes back once the rest are beaten; the box counts
      // him among the five.
      expect(start, m.id).toBe(['fe12-p6', 'fe12-p6b'].includes(m.id) ? foes - 1 : foes)
    }
  })

  it("brings each chapter's reinforcements on Normal, as many as the boxes count", () => {
    for (const m of FE12_MAPS) {
      const want = WIKI[m.id.slice(5)][3]
      if (want === null) continue // 10x's copies and the Endgame's summons go on without end
      const got = (m.reinforcements ?? []).reduce((n, g) => {
        const w = whenOn(g, 'Normal')
        return w ? n + (comes(w) ?? NaN) * g.units.filter(onNormal).length : n
      }, 0)
      // Prologue VI: Ogma's (Draug's) return is the box's fifth foe at the start.
      expect(got, m.id).toBe(['fe12-p6', 'fe12-p6b'].includes(m.id) ? want + 1 : want)
    }
  })
})

describe("New Mystery of the Emblem's reinforcements, read path by path", () => {
  const group = (id: string, i: number) => map(id).reinforcements![i]

  it('gives each difficulty its own turns (a check of GetHard in an and-chain, or a turn apart)', () => {
    // Chapter 4's two groups: turn 6 on Normal, 6 and 8 on Hard, 5 and 7 on Maniac, 3 and 4 on Lunatic; the first alone a turn before.
    expect(MODES.map((d) => whenOn(group('fe12-4', 1), d))).toEqual([
      'Turn 6, enemy phase', 'Turns 6 and 8, enemy phase', 'Turns 5 and 7, enemy phase', 'Turns 3 and 4, enemy phase', 'Turns 3 and 4, enemy phase',
    ])
    expect(group('fe12-4', 0).units.every((u) => !u.difficulties?.includes('Normal'))).toBe(true)
    // Chapter 6's four groups come a turn sooner on Lunatic, every unit on every difficulty.
    expect(whenOn(group('fe12-6', 0), 'Normal')).toBe('Turn 4, enemy phase')
    expect(whenOn(group('fe12-6', 0), 'Lunatic')).toBe('Turn 3, enemy phase')
    // Chapter 18: z02 on turns 2, 4 and 6, z03 on the turns between (one handler's GetTurn() checks).
    expect(map('fe12-18').reinforcements!.map((g) => whenOn(g, 'Normal'))).toEqual([
      'Turn 2, enemy phase, while the village at (2, 7) is unvisited', 'Turns 2, 4 and 6, enemy phase', 'Turns 3 and 5, enemy phase',
    ])
  })

  it('times a counter by the phases since what starts it: an area, a chest, a door, or a turn on harder modes', () => {
    expect(whenOn(group('fe12-12', 1), 'Normal')).toBe('The third enemy phase after one of your units enters the area below')
    expect(whenOn(group('fe12-12', 0), 'Lunatic')).toBe(
      'The first enemy phase after one of your units enters the area below or turn 2 begins, whichever comes first',
    )
    expect(whenOn(group('fe12-22', 1), 'Normal')).toMatch(/^The first, third and fifth enemy phases after one of the chests at .* or turn 6 begins/)
    expect(whenOn(group('fe12-17', 1), 'Normal')).toBe('The first enemy phase after the door at (11, 8) is opened')
    expect(whenOn(group('fe12-20', 0), 'Lunatic')).toContain("(from turn 4, the script can also set them off by the foes' moves)")
    expect(whenOn(map('fe12-p6').reinforcements![0], 'Normal')).toBe('The first player phase with no foe left on the map')
  })

  it('stands a generic in for a person killed in an earlier chapter, at the start and among the reinforcements', () => {
    const standIns = (id: string) =>
      [...map(id).units, ...(map(id).reinforcements ?? []).flatMap((g) => g.units)].filter((u) => u.standIn).map((u) => [u.name, u.standIn!.name, u.standIn!.when])
    expect(standIns('fe12-8')).toContainEqual(['Jeorge', 'Sniper', 'Jeorge was killed in Chapter 5'])
    expect(standIns('fe12-9')).toContainEqual(['Astram', 'Hero', 'Astram was killed in Chapter 7 or 8'])
    expect(standIns('fe12-16')).toContainEqual(['Astram', 'Hero', 'Astram was killed in Chapter 7, 8 or 9'])
    expect(standIns('fe12-19').map((x) => x[0])).toEqual(expect.arrayContaining(['Sedgar', 'Wolf', 'Vyland']))
    // No group is left placed only for the stand-in.
    expect(map('fe12-9').reinforcements).toHaveLength(1)
    // Chapter 6's Rickard, placed only if Chapter 5 neither recruited nor killed him.
    expect(map('fe12-6').units.find((u) => u.name === 'Rickard')!.note).toContain("Placed only if Rickard wasn't recruited or killed in Chapter 5")
  })

  it("returns Chapter 10x's copies and summons the Endgame's dragons as their scripts do", () => {
    expect(whenOn(group('fe12-10x', 0), 'Normal')).toMatch(/second enemy phase after/)
    expect(whenOn(group('fe12-10x', 0), 'Hard')).toBe("Each of Roro's copies that falls comes back at its place on the next enemy phase")
    expect(whenOn(group('fe12-10x', 1), 'Normal')).toContain('come back 12 times in all')
    expect(whenOn(group('fe12-10x', 1), 'Hard')).toContain('come back 20 times in all')
    // Five summoning points; over each 20 turns, 9 summons in 4 turns on Normal and Hard (45), 12 on Maniac and up (60).
    const summons = (d: string) => map('fe12-final').reinforcements!.reduce((n, g) => n + /^Turns ([\d, and]+),/.exec(whenOn(g, d)!)![1].split(/, | and /).length, 0)
    expect(map('fe12-final').reinforcements).toHaveLength(5)
    expect(MODES.map(summons)).toEqual([45, 45, 60, 60, 60])
    expect(map('fe12-final').notes).toContain(
      "While any of Lena, Maria, Nyna or Elice is still on the enemy's side, Medeus comes back to life whenever defeated.",
    )
  })
})

describe("New Mystery of the Emblem's weapons", () => {
  it('reads who may use a weapon from the equip check', () => {
    expect(weapon('Rapier').rules).toContain('Marth only')
    expect(weapon('Wing Spear').rules).toContain('Caeda only')
    expect(weapon('Excalibur').rules).toEqual(expect.arrayContaining(['Men only', 'Merric can use it from rank E']))
    expect(weapon('Aura').rules).toEqual(expect.arrayContaining(['Women only', 'Linde can use it from rank E']))
    expect(weapon('Longbow').rules).toContain('Archers and Snipers only')
  })

  it('has no weight (nothing in battle reads it), never-wearing weapons, and its effectiveness bits', () => {
    expect(FE12_WEAPONS.every((w) => w.wt === undefined)).toBe(true)
    expect(weapon('Falchion')).toMatchObject({ uses: null, effective: ['fe12-dragons-all'] })
    expect(weapon('Wyrmslayer').effective).toEqual(['fe12-dragons'])
    expect(weapon('Swordslayer').effective).toEqual(['fe12-swordfighter'])
    expect(weapon('Swarm').rules).toContain("The foe can't counter it, it never counters, and its wielder never strikes twice with it")
    expect(weapon('Gradivus').rules).toContain("Can't be forged")
  })

  it('marks the weapons only foes carry, and lists only what something gives', () => {
    expect(FE12_LISTED.find((w) => w.name === 'Dark Breath')?.foeOnly).toBe(true)
    expect(FE12_LISTED.find((w) => w.name === 'Iron Sword')?.foeOnly).toBeUndefined()
  })

  it("names Cecille's Sword without the patch's spacing code (0x89 before a space)", () => {
    expect(weapon("Cecille's Sword")).toBeDefined()
    expect(FE12_WEAPONS.some((w) => w.name.includes('\ufffd'))).toBe(false)
  })
})

describe("New Mystery of the Emblem's joins, as the placements make them", () => {
  const rows = (name: string, mapId: string) => (FE12_ITEM_SOURCES[name] ?? []).filter((s) => s.mapId === mapId).map((s) => [s.kind, s.text])
  const anyone = (id: string, name: string) =>
    [...map(id).units, ...(map(id).reinforcements ?? []).flatMap((g) => g.units)].filter((u) => u.name === name)

  it('has only Marth visit a village, but any unit on the maps that let it (SetGameMode(2): the Chronicles, the DLC)', () => {
    const joiners = FE12_MAPS.filter((m) => m.route === 'Story').flatMap((m) => m.joiners ?? [])
      .filter((j) => typeof j.when === 'string' && j.when.includes('village'))
    expect(joiners).toHaveLength(9)
    for (const j of joiners) expect(j.when).toMatch(/^Joins when Marth visits the village at \(\d+, \d+\)$/)
  })

  it("counts a unit's gear where a record of yours with 0x80 brings it in: the opening, a turn, the end", () => {
    // The opening (Chapter 2's Catria, on the map from the start), a returning unit's new copies (Merric in Chapter 10, after
    // Prologue VIII's end sent him away), a turn (Prologue V's Merric, Chapter 6's Frey and Norne: joiners), the end (kit-later).
    expect(map('fe12-2').forced).toContainEqual({ name: 'Catria', tile: [17, 5] })
    expect(rows('Excalibur', 'fe12-10')).toEqual([['kit', 'Carried by Merric on joining']])
    expect(map('fe12-p5').joiners).toEqual([{ name: 'Merric', tile: [2, 3], from: [2, 3], group: 'm01', when: 'Turn 2, player phase' }])
    expect(rows('Fire', 'fe12-p5')).toContainEqual(['kit-later', 'Carried by Merric on joining'])
    expect(map('fe12-6').joiners!.map((j) => [j.name, j.when])).toEqual([['Frey', 'Turn 3, player phase'], ['Norne', 'Turn 3, player phase']])
    expect(rows('Devil Axe', 'fe12-10')).toEqual([['kit-later', 'Carried by Dice on joining']])
    expect(rows('Thunder', 'fe12-17')).toContainEqual(['kit-later', 'Carried by Frost on joining'])
    // Placed as the first player phase starts, before you move: Cecille, in both versions of Prologue VI.
    for (const id of ['fe12-p6', 'fe12-p6b']) {
      expect(map(id).forced).toEqual([{ name: 'Cecille', tile: [9, 4] }])
      expect(rows('Steel Sword', id)).toContainEqual(['kit', 'Carried by Cecille on joining'])
    }
    expect(rows('Steel Sword', 'fe12-1').some(([, t]) => t.includes('Cecille'))).toBe(false)
    // Chapter 20's end places Nyna, Elice, Maria and Lena for its scene and takes them off again: none joins there.
    expect(rows('Thoron', 'fe12-20')).toEqual([])
    // Chapter 21's Michalis, under the checks its end makes.
    expect(rows('Silver Lance', 'fe12-21')).toContainEqual([
      'kit-later', 'Carried by Michalis on joining (if Minerva stops on the village at (27, 29) by turn 15, before it is visited, and Marth then visits it)',
    ])
  })

  it("follows each way through the prologue's answers, the units it brings counted once on each", () => {
    expect(rows('Iron Bow', 'fe12-p4')).toEqual([['kit-later', 'Carried by Gordin on joining']])
    expect(rows('Iron Sword', 'fe12-p4b')).toEqual([['kit-later', 'Carried by Athena on joining']])
    expect(rows('Iron Lance', 'fe12-p4b')).toContainEqual(['kit', 'Carried by Caeda on joining'])
    // Chapter 1's deployment brings in whoever the prologue's answers left out.
    expect(rows('Steel Bow', 'fe12-1')).toEqual([['kit', 'Carried by Gordin on joining (if the answer at the end of Prologue III was Yes)']])
    expect(rows('Steel Lance', 'fe12-1')).toEqual([['kit', 'Carried by Draug on joining (if the answer at the end of Prologue V was No)']])
  })

  it("takes nothing from the Chronicles and the downloadable chapters: one-map scenarios that keep nothing (the user's call)", () => {
    expect(Object.values(FE12_ITEM_SOURCES).flat().filter((s) => /^fe12-(ac|dl)/.test(s.mapId))).toEqual([])
    expect(map('fe12-dl1').joiners!.map((j) => j.name)).toEqual(['Michalis', 'Feena'])
  })

  it('says each recruiting talk on the starting foes, a stand-in or not', () => {
    // Jeorge, Astram, Sedgar and Wolf stand on tiles a generic takes once they're killed: their entries carry the talk, and their drop
    // badge stays, as defeating one instead drops it (the user's call, 2026-12-05).
    const talk = (id: string, name: string) => [...new Set(anyone(id, name).map((u) => u.talk))]
    expect(talk('fe12-8', 'Jeorge')).toEqual(['Recruit: talk with Gordin or Marth'])
    expect(talk('fe12-16', 'Astram')).toEqual(['Recruit: talk with Jeorge'])
    expect(talk('fe12-19', 'Sedgar')).toEqual(['Recruit: talk with Vyland'])
    expect(talk('fe12-19', 'Wolf')).toEqual(['Recruit: talk with Sedgar'])
    expect(anyone('fe12-19', 'Wolf').every((u) => u.drops && u.standIn?.drops)).toBe(true)
  })
})

describe("New Mystery of the Emblem's triangle and supports", () => {
  it('reads the triangle and the rank bonuses from its database, a staff row included', () => {
    expect(FE12_TRIANGLE.beats).toEqual({ Sword: ['Axe'], Lance: ['Sword'], Axe: ['Lance'] })
    expect(FE12_TRIANGLE.advantage.A).toEqual([1, 10])
    expect(FE12_TRIANGLE.rankBonus.Staff.A).toEqual([3, 0])
  })

  it("reads the supports' numbers in the battle code", () => {
    expect(FE12_SUPPORTS).toEqual({
      reach: 3,
      slots: 5,
      levels: {
        C: { hit: 5, avoid: 5, crit: 0, critAvoid: 0 },
        B: { hit: 10, avoid: 10, crit: 0, critAvoid: 0 },
        A: { hit: 10, avoid: 10, crit: 5, critAvoid: 5 },
      },
      geosphere: 10,
    })
  })
})

// The review of 2026-11-22: water the art doesn't draw blue keeps the app's blue (Chapters 6x and 17 and Paralogue 7 came out green
// and brown), and the villages are walled compounds as the game draws them.
describe("New Mystery's water and villages", () => {
  it('colours its rivers and lakes blue or leaves them the app\'s blue', () => {
    for (const m of FE12_MAPS) {
      for (const code of ['tg', 'we'] as const) {
        const hex = m.fills?.[code]
        if (!hex) continue
        const [r, g, b] = [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16))
        expect(b > r + 12 && b >= g, `${m.id} ${code} ${hex}`).toBe(true)
      }
    }
    expect(FE12_MAPS.find((m) => m.id === 'fe12-6x')?.fills?.tg).toBeUndefined()
  })
  it("draws every map's villages as the walled compounds the game draws", () => {
    expect(FE12_MAPS.filter((m) => m.grid && !m.walledVillages).map((m) => m.id)).toEqual([])
  })
})

describe("New Mystery's maps, the user's notes (2026-11-24)", () => {
  const code = (id: string, x: number, y: number) => rowCodes(map(id).grid[map(id).height - y])[x - 1]
  const decorOf = (id: string, kind: string) => Object.keys(map(id).decor ?? {}).filter((k) => map(id).decor![k] === kind)

  it("draws the stairs its art has, on Mystery of the Emblem's spots and the maps only it has", () => {
    // Chapter 10's flight between its towers, a row longer than Mystery of the Emblem's (14-16, 1-5); the throne room's great flight
    // in the Final, on the same 7 x 5 tiles.
    expect(decorOf('fe12-10', 'stairs').length).toBe(18)
    expect(map('fe12-10').decor?.['15,6']).toBe('stairs')
    expect(decorOf('fe12-final', 'stairs').length).toBe(35)
    expect(decorOf('fe12-10x', 'stairs').sort()).toEqual(['4,3', '5,3', '6,3'])
    expect(decorOf('fe12-dl1', 'stairs').length).toBe(11)
    // Every stair is on floor, the floor's numbers kept.
    for (const m of FE12_MAPS) for (const k of decorOf(m.id, 'stairs')) expect(code(m.id, ...(k.split(',').map(Number) as [number, number])), `${m.id} ${k}`).toBe('t1')
  })

  it("lays bones on Chapter 11's Bones tiles and the skulls its art lays on the sand", () => {
    const bones = decorOf('fe12-11', 'bones')
    // The game's Bones terrain (a plain's numbers): every plain-coded tile on the map.
    for (let y = 1; y <= 30; y++) for (let x = 1; x <= 30; x++) if (code('fe12-11', x, y) === 't0') expect(bones, `${x},${y}`).toContain(`${x},${y}`)
    // Skulls on the sand at Mystery of the Emblem's spots, none on the castle's pale stone.
    for (const k of ['10,29', '21,30', '26,28', '25,18', '1,11', '19,10']) expect(bones, k).toContain(k)
    expect(bones).not.toContain('2,27')
    expect(bones.length).toBe(59)
  })

  it("reads Chapter 12's broken walkways whole, and the wooden walkway down to its castle as a bridge", () => {
    const boxes = wholeBridgeBoxes(map('fe12-12'))
    expect(boxes.get('15,20')).toEqual({ span: 'ns', box: [14, 16, 4, 26] })
    expect(boxes.get('15,8')).toEqual({ span: 'ns', box: [14, 16, 4, 26] })
    expect(boxes.get('5,27')).toEqual({ span: 'ew', box: [2, 11, 26, 27] })
    expect(boxes.get('20,27')).toEqual({ span: 'ew', box: [13, 25, 27, 27] })
    expect(boxes.has('3,28')).toBe(false)
    expect(code('fe12-12', 15, 8)).toBe('t1')
    expect(FE12_MAPS.every((m) => m.wideBridges)).toBe(true)
  })

  it('takes the rest of the notes: wood tiles, the pond in its river\'s blue, walls apart from the floor, a ruin on its ground', () => {
    for (const [x, y] of [[13, 14], [11, 10], [9, 14]] as const) expect(code('fe12-15', x, y), `${x},${y}`).toBe('gj')
    expect(code('fe12-16x', 9, 1)).toBe('gj')
    expect(code('fe12-17', 10, 27)).toBe('we')
    expect(code('fe12-17', 12, 26)).toBe('tg')
    expect(map('fe12-17').fills?.we).toBe(map('fe12-17').fills?.tg)
    expect(map('fe12-20x').fills?.t1).not.toBe('#444444')
    expect(map('fe12-p5').standOn?.['11,3']).toBe('ga')
  })
})

describe("New Mystery of the Emblem's audit fixes (2026-12-05)", () => {
  const item = (name: string) => FE12_ITEMS.find((x) => x.name === name)!
  const lines = (name: string) => FE12_ITEM_SOURCES[name] ?? []
  it("says what the weapons do: Nosferatu's drain, the stones' classes and users, Parthia's fading Res, the unsellable finds", () => {
    expect(weapon('Nosferatu').rules).toContain('Heals its wielder by the damage each strike deals, up to max HP')
    expect(weapon('Divinestone').effective).toEqual(['fe12-manakete'])
    expect(weapon('Icestone').rules?.[0]).toBe('Manaketes and dragons only')
    expect(weapon('Icestone').rules).toContain("Its user fights as the I. Dragon class, which takes the Manakete's place in the battle")
    expect(weapon('Stonehoist').rules?.[0]).toBe('Ballisticians only')
    expect(weapon('Parthia').rules).toContain("Can be used to raise its user's Res by 7, 1 less each turn")
    expect(weapon('Blunt Sword')).toMatchObject({ worth: null })
    expect(weapon('Blunt Sword').rules).toContain("Can't be sold")
    expect(weapon('Polish').rules).toContain("Heals 10 HP plus the user's staff rank bonus (C +1, B +2, A +3), no Magic added")
    expect(weapon('Brave Sword').rules).toContain('Also sold at the online shop, over Nintendo Wi-Fi Connection (closed): not counted here')
  })
  it("lists How's Everyone?'s finds, Cecille's added gear, recruits' drops both ways and the Lunatic breaths apart", () => {
    expect(lines('Blunt Sword')).toEqual([
      { mapId: 'fe12-2', kind: 'find', text: "Found at random in How's Everyone?, from Chapter 2 on (3.48% of its finds)", random: true },
    ])
    expect(lines('Steel Bow')).toContainEqual({ mapId: 'fe12-p6', kind: 'kit', text: 'Carried by Cecille on joining' })
    expect(lines('Elfire')).toContainEqual({ mapId: 'fe12-p6', kind: 'kit', text: "Carried by Cecille on joining, if Kris's class uses tomes" })
    expect(lines('Mercurius')).toContainEqual({ mapId: 'fe12-16', kind: 'drop', text: 'Dropped by Astram, if defeated instead of recruited' })
    expect(lines('Fire Breath (1–2)').every((s) => s.difficulties?.join() === 'Lunatic,Reverse Lunatic')).toBe(true)
  })
  it('says what each item does, from the use routine (arm9 0x2049f60) and the flags', () => {
    expect(item('Vulnerary').effect).toBe("Restores 10 HP, up to its user's max HP.")
    expect(item('Boots').effect).toBe('Raises Mov by 2 for good, at most +2 in all.')
    expect(item('Str Potion').effect).toBe('Raises Str by 2 for the rest of the chapter.')
    expect(item('Darksphere').effect).toMatch(/unless the foe holds the Lightsphere/)
    expect(item('Aquarius').stats).toEqual({ mag: 1, res: 1 })
    expect(item("Iote's Shield").effect).toBe("While held, weapons effective against fliers aren't effective against its holder.")
  })
})
