import { describe, expect, it } from 'vitest'
import { FE2_ITEM_SOURCES } from '../../data/fe2/fe2ItemSources'
import { FE2_LISTED } from '../../data/fe2/fe2Listed'
import { FE2_MAPS } from '../../data/fe2/fe2Maps'
import { FE2_BLOCK, FE2_MAP_SET } from '../../data/fe2/fe2MapSet'
import { FE2_TERRAIN } from '../../data/fe2/fe2Terrain'
import { FE2_ITEMS } from '../../data/fe2/fe2Items'
import { FE2_WEAPONS } from '../../data/fe2/fe2Weapons'
import { GAMES, MISSING_GAMES } from '../../games'
import { trueHit } from '../trueHit'

const map = (id: string) => FE2_MAPS.find((m) => m.id === id)!
const rowCodes = (row: string) => row.match(/../g) ?? []
const weapon = (name: string) => FE2_WEAPONS.find((w) => w.name === name)!
/** A shield or ring (the Items tab): what it does, its effect first. */
const held = (name: string) => {
  const x = FE2_ITEMS.find((w) => w.name === name)!
  return [x.effect!.replace(/\.$/, ''), ...(x.rules ?? [])]
}
const count = (id: string) =>
  map(id).units.reduce<Record<string, number>>((n, u) => ({ ...n, [u.name]: (n[u.name] ?? 0) + 1 }), {})

/**
 * Serenes Forest's Gaiden tables (inventory: swords, lances, bows, miscellaneous): [its name, Mt, Hit, Crit, range, Wt], each row
 * matched to the item by the Japanese name it gives (the app names them as Shadows of Valentia does). Where the cartridge differs, the
 * game wins: the Falchion's Hit is 100 in its table (Serenes: 80); the Lightning Sword's damage is its 15 less the foe's Res (9:$826C;
 * Serenes: "always does 15 damage", no Mt); the Tentacle is Mt 12, Hit 80 and reaches only the foe beside it (Serenes: 10, 90, 1-8).
 */
const SERENES: Record<string, [string, number | null, number, number, string, number]> = {
  'Steel Sword': ['Steel Sword', 4, 80, 0, '1', 1],
  'Silver Sword': ['Silver Sword', 8, 90, 0, '1', 1],
  'Brave Sword': ['Hero Sword', 5, 100, 30, '1', 0],
  'Shadow Sword': ['Darkness Sword', 13, 70, 0, '1', 5],
  'Lightning Sword': ['Thunder Sword', null, 80, 0, '1-2', 3],
  'Blessed Sword': ['Holy Sword', 3, 100, 15, '1', 0],
  'Royal Sword': ['Royal Sword', 7, 100, 20, '1', 0],
  Falchion: ['Falchion', 10, 80, 0, '1', 0],
  'Steel Lance': ['Steel Lance', 4, 80, 0, '1', 1],
  'Silver Lance': ['Silver Lance', 8, 90, 0, '1', 1],
  Javelin: ['Javelin', 3, 70, 0, '1-2', 2],
  Ridersbane: ['Knight Killer', 3, 85, 0, '1', 1],
  'Blessed Lance': ['Holy Lance', 3, 90, 10, '1', 0],
  Gradivus: ['Gradius', 15, 100, 0, '1-2', 0],
  Astra: ['Shooting Star', 10, 100, 50, '1', 0],
  Luna: ['Moonlight', 10, 100, 0, '1', 1],
  Sol: ['Sun', 20, 80, 0, '1', 2],
  'Steel Bow': ['Steel Bow', 3, 70, 0, '1-5', 1],
  'Silver Bow': ['Silver Bow', 7, 80, 0, '1-5', 2],
  'Blessed Bow': ['Holy Bow', 5, 100, 10, '1-5', 0],
  Tentacle: ['Tentacle', 10, 90, 0, '1-8', 0],
}

describe('Gaiden in the app', () => {
  it('is in the picker as the 2nd game, no longer a placeholder', () => {
    expect(GAMES.find((g) => g.id === 'fe2')).toMatchObject({ number: 2, hitSystem: '1rn-byte-below' })
    expect(MISSING_GAMES.some((g) => g.number === 2)).toBe(false)
  })

  it('rolls hit as its code does: (100 × a random byte) >> 8, a hit when below the displayed hit', () => {
    const at = (h: number) => trueHit('1rn-byte-below', h).trueHitBasisPoints
    // ceil(2.56 h) of 256.
    expect([0, 1, 50, 80, 99, 100].map(at)).toEqual([0, 117, 5000, 8008, 9922, 10000])
  })
})

describe("Gaiden's weapons against Serenes Forest's tables", () => {
  it('has every weapon of the tables, with their numbers but where the cartridge differs', () => {
    for (const [name, [, mt, hit, crit, range, wt]] of Object.entries(SERENES)) {
      const w = weapon(name)
      const want = { mt, hit, crit, range, wt }
      if (name === 'Falchion') want.hit = 100
      if (name === 'Lightning Sword') want.mt = 15
      if (name === 'Tentacle') Object.assign(want, { mt: 12, hit: 80, range: '1' })
      expect({ mt: w.mt, hit: w.hit, crit: w.crit, range: w.range, wt: w.wt }, name).toEqual(want)
    }
    // Serenes Forest's items: the shields' Def, the rings and shields that heal (the turn's start, 3:$9185: any item of special 10;
    // the Gradivus too, which Serenes leaves out).
    expect(held('Leather Shield')).toContain('Def +3 against weapons')
    expect(held('Steel Shield')).toContain('Def +5 against weapons')
    expect(held('Silver Shield')).toContain('Def +7 against weapons')
    expect(held('Dracoshield')).toContain('Def +13 against weapons, Res +13 against spells and the Lightning Sword')
    expect(held('Hexlock Shield')).toContain("A spell's hit against its holder is 10")
    const heal = 'Its holder recovers 5 HP at the start of each turn'
    const heals = [
      ...FE2_WEAPONS.filter((w) => w.rules?.includes(heal)).map((w) => w.name),
      ...FE2_ITEMS.filter((w) => held(w.name).includes(heal)).map((w) => w.name),
    ]
    expect(heals.sort()).toEqual(
      ['Blessed Lance', 'Gradivus', 'Astra', 'Sol', 'Luna', 'Blessed Sword', 'Falchion', 'Royal Sword', 'Blessed Bow', 'Blessed Shield',
        'Dracoshield', 'Blessed Ring', 'Angel Ring', 'Speed Ring', 'Mage Ring', 'Prayer Ring'].sort(),
    )
  })

  it('reads who may use them, and their effectiveness, from the code', () => {
    expect(weapon('Falchion').rules).toContain('Alm only')
    expect(weapon('Royal Sword').rules).toContain('Alm only')
    expect(weapon('Javelin').rules).toContain("Soldiers can't use it")
    expect(weapon('Ridersbane').effective).toEqual(['fe2-mounted'])
    expect(weapon('Steel Bow').effective).toEqual(['fe2-fliers'])
    expect(weapon('Blessed Bow').effective).toEqual(['fe2-monsters'])
  })

  it('lists what something gives: chests, drops, recruits; Duma\'s Tentacle as his alone', () => {
    const where = (name: string) => FE2_ITEM_SOURCES[name].map((s) => s.text)
    expect(where('Lightning Sword')).toContain('In a chest at S. Fort')
    expect(where('Royal Sword')).toContain("In a chest at Tozeh's Fort")
    expect(where('Dracoshield')).toContain('Dropped by Desaix')
    // One desert's leader falls and the other joins (7:$A484), so each copy says which way it comes; both are counted.
    expect(where('Brave Sword')).toEqual(expect.arrayContaining(['Dropped by Deen, in the north desert', "Carried by Deen on joining, if Celica's army takes the south desert"]))
    expect(where('Steel Shield')).toEqual(expect.arrayContaining(['Dropped by Sonya, in the south desert', "Carried by Sonya on joining, if Celica's army takes the north desert"]))
    // Astra, Sol and Luna only drop at random from monsters holding nothing (15:$F225).
    for (const name of ['Astra', 'Sol', 'Luna']) expect(where(name).every((t) => t.startsWith('Sometimes dropped by')), name).toBe(true)
    expect(FE2_LISTED.find((w) => w.name === 'Tentacle')?.foeOnly).toBe(true)
    expect(FE2_LISTED.find((w) => w.name === 'Falchion')?.foeOnly).toBeUndefined()
  })

  it("counts a guest's items from the battle it fights in: Palla's and Catria's from Sofia Shore, whose Garth opens their talks", () => {
    // They fight as guests at Sofia Shore (15:$F181) and are talked to at S. Sofia once Garth falls (15:$F1C3: flag event 37), so
    // what they bring counts from the battle after it, not from Seb (beside S. Sofia too).
    expect(FE2_ITEM_SOURCES.Javelin).toContainEqual({ mapId: 'fe2-3c-1', kind: 'kit-later', text: 'Carried by Palla on joining' })
    expect(FE2_ITEM_SOURCES['Angel Ring']).toContainEqual({ mapId: 'fe2-3c-1', kind: 'kit-later', text: 'Carried by Catria on joining' })
    expect(Object.values(FE2_ITEM_SOURCES).flat().some((s) => /Palla|Catria/.test(s.text) && s.mapId === 'fe2-2-8')).toBe(false)
  })

  it("says what the code does with Luna and the Javelin; the Tentacle is a sword to the game (15:$F50C: 11-19)", () => {
    expect(weapon('Luna').rules).toContain("Its holder's strikes always hit, spells too, even if it can't use lances (9:$8207)")
    expect(weapon('Tentacle').category).toBe('Sword')
    // The triangle attack swaps a Javelin for the unarmed strike (6:$9C99); the spoiler block shows it once Palla, Catria and Est
    // are all Celica's: Est joins at Fort Geeth, so from the battle after its.
    const javelin = FE2_LISTED.find((w) => w.name === 'Javelin')!
    const rule = javelin.rules!.find((r) => r.startsWith('In the triangle attack'))!
    expect(javelin.rulesFrom?.[rule]).toEqual({ mapId: 'fe2-3c-6', later: true })
  })

  it("lists the random drops of the chapters' random armies and the monsters the bosses' deaths gather (15:$F225, 15:$F18D)", () => {
    const at = (name: string) => FE2_ITEM_SOURCES[name].map((s) => `${s.mapId} ${s.text}`)
    expect(at('Astra')).toContain('fe2-3c-2 Sometimes dropped by a foe Gargoyle holding nothing (if the chapter picks its army)')
    expect(at('Angel Ring')).toContain('fe2-3c-6 Sometimes dropped by a foe Brigand holding nothing, among the monsters that gather here once Garth falls')
    // Luna is keyed on the Fiend (#71), not any Baron.
    expect(FE2_ITEM_SOURCES.Luna.every((s) => s.text.includes('a foe Fiend')), 'Luna').toBe(true)
    expect(at('Luna')).toContain('fe2-4c-5 Sometimes dropped by a foe Fiend holding nothing, among the monsters that gather here once Dolth falls')
  })
})

describe("Gaiden's battles", () => {
  it('has each chapter\'s battles by army, then the battle with Duma; the encounters a list of their own', () => {
    const story = FE2_BLOCK.maps.map((m) => m.id)
    expect(story.filter((id) => id.startsWith('fe2-1-'))).toHaveLength(7)
    expect(story.filter((id) => id.startsWith('fe2-3a-'))).toHaveLength(7)
    // Celica's eight, but the south desert, which is listed apart (below).
    expect(story.filter((id) => id.startsWith('fe2-3c-'))).toHaveLength(7)
    expect(story.at(-1)).toBe('fe2-5-1')
    expect(FE2_MAP_SET.third!.maps.every((m) => m.heading === 'Dungeons' && m.id.startsWith('fe2-d'))).toBe(true)
  })

  it('fights one of the two deserts before Fort Geeth: the north in the story, the south with the optional battles, both saying so', () => {
    // The fallen leader's death sets $6D92 bit 6 or 7 (9:$8CAB); the world map then marches the other desert's army to Fort Geeth's
    // town (7:$A484), and an army that reaches a town leaves the world map (7:$9C41), so the other battle never comes.
    expect(map('fe2-3c-4').title).toBe('N. Desert')
    expect(map('fe2-3c-5').title).toBe('S. Desert')
    expect(map('fe2-3c-4').notes[0]).toMatch(/^You fight this battle or the S\. Desert battle, not both: .*Only one of them joins\.$/)
    expect(map('fe2-3c-5').notes[0]).toMatch(/^You fight this battle or the N\. Desert battle, not both: .*Only one of them joins\.$/)
    expect(FE2_MAP_SET.extras!.maps.map((m) => m.id)).toEqual(['fe2-3c-5'])
    expect(FE2_BLOCK.maps.some((m) => m.id === 'fe2-3c-5')).toBe(false)
    // Under the spoiler block it opens with the story's next battle, Fort Geeth's.
    expect(FE2_BLOCK.opensAt!('fe2-3c-5')).toBe(FE2_BLOCK.maps.findIndex((m) => m.id === 'fe2-3c-6'))
  })

  it("places Sofia Gate's two armies as Fire Emblem Wiki lists them, and says who leaves when the other falls", () => {
    expect(count('fe2-1-7')).toEqual({ Slayde: 1, Desaix: 1, Arcanist: 1, Knight: 1, Archer: 5, Soldier: 2, Cavalier: 6 })
    expect(map('fe2-1-7').units.find((u) => u.name === 'Desaix')!.drops).toEqual(['Dracoshield'])
    expect(map('fe2-1-7').notes).toContain('When Slayde falls, Desaix leaves the battle (15:$F20C).')
    expect(map('fe2-2-4').notes).toContain('When Barth falls, the Brigands leave the battle (15:$F20C).')
    expect(map('fe2-4a-8').victory).toBe('Defeat Rudolf')
  })

  it("gives its forts and swamps the turn's healing and damage, in HP", () => {
    // Its forts the supply tile, as Echoes' supplies, which remake them, with a fort's numbers (the user's final pass, 2026-11-27).
    expect(FE2_TERRAIN.nd).toMatchObject({ name: 'Supplies', avo: 40, heal: 5 })
    expect(FE2_TERRAIN.bb).toBeUndefined()
    expect(FE2_TERRAIN.df).toMatchObject({ name: 'Swamp', heal: -5 })
    expect(FE2_TERRAIN.b2).toMatchObject({ name: 'Grave', avo: 60 })
  })
})

describe("Gaiden's maps drawn as the game draws them (scripts/fe2_art.py)", () => {
  const codes = (id: string) => FE2_MAPS.find((m) => m.id === id)!.grid.flatMap((r) => r.match(/../g) ?? [])
  const all = new Set(FE2_MAPS.flatMap((m) => m.grid.flatMap((r) => r.match(/../g) ?? [])))
  it("gives each map its own colours, its walls by what they are, a brown map's plains as dirt and its small castles whole", () => {
    for (const c of ['t0', 'ga', 'wt', 'wy', 'w9', 'qa', 'qh']) expect(all.has(c), c).toBe(true)
    for (const c of ['ta', 'wa']) expect(all.has(c), c).toBe(false)
    // The caves' plains are bare earth; the open fields' grass.
    expect(codes('fe2-d0').includes('ga')).toBe(true)
    expect(codes('fe2-d0').includes('t0')).toBe(false)
    expect(codes('fe2-1-2').includes('ga')).toBe(false)
    expect(FE2_TERRAIN.ga!.move).toEqual(FE2_TERRAIN.t0!.move)
    // Chapter 1's second battle: two forts in the open, each drawn whole round its fort and stairs (a stone fort's pieces, `q`).
    expect(codes('fe2-1-2').filter((c) => /^q[a-i]$/.test(c)).length).toBe(14)
    for (const m of FE2_MAPS) expect(m.fills, m.id).toBeDefined()
    expect(FE2_MAPS.find((m) => m.id === 'fe2-d20')!.fills!.t0).toBe('#7bbcff') // the Dragon Tower's plain is sky, as the game draws it
  })

  // The first three games' review (2026-11-13): tiles drawn as what they are though the game codes them as plain, floor or castle.
  const at = (id: string, x: number, y: number) => { const m = map(id); return m.grid[m.height - y].slice(2 * (x - 1), 2 * x) }
  it('draws its stone bridges, gangplanks, decks and masts as themselves, with the stats of what the game codes them as', () => {
    expect(at('fe2-1-6', 17, 15)).toBe('t8')
    for (const y of [11, 12, 13, 14, 15, 16]) expect(at('fe2-3c-1', 20, y)).toBe('t8')
    expect(at('fe2-3c-1', 11, 8)).toBe('t8') // a bridge two tiles tall: its deck, and its side under it (a wall: drawn as the side)
    expect(at('fe2-3c-1', 11, 7)).toBe('wx')
    expect(map('fe2-3c-1').decor?.['11,7']).toBe('bridge')
    expect(at('fe2-2-2', 12, 11)).toBe('tb') // the gangplank between two ships
    expect(at('fe2-2-2', 11, 8)).toBe('w4') // a mast's foot on a deck (the user: not a barrel)
    // A two-wide stone bridge's halves and its ends on the bank (the user's second look).
    for (const [x, y] of [[8, 7], [9, 7], [8, 18], [12, 12]] as const) expect(at(x === 12 ? 'fe2-4a-8' : 'fe2-3a-7', x, y)).toBe('t8')
    expect(codes('fe2-2-2').includes('t3')).toBe(true)
    // Plain and floor play alike, so a bridge over either is one terrain; a mast is a castle tile, which only fliers cross.
    expect(FE2_TERRAIN.t8!.move).toEqual(FE2_TERRAIN.t0!.move)
    expect(FE2_TERRAIN.t3!.move).toEqual(FE2_TERRAIN.t0!.move)
    expect(FE2_TERRAIN.w4!.move).toEqual(FE2_TERRAIN.wx!.move)
  })
  it("draws the mountains its art shows as a rocky shore or a ship's raised deck as those, with a mountain's numbers", () => {
    for (const x of [1, 4, 7, 10, 12]) expect(at('fe2-3a-7', x, 7)).toBe('na')
    expect(at('fe2-4c-4', 11, 8)).toBe('na')
    for (const [x, y] of [[19, 8], [21, 14], [21, 15]] as const) expect(at('fe2-2-2', x, y)).toBe('nb')
    for (const code of ['na', 'nb'] as const) {
      expect(FE2_TERRAIN[code]!.move).toEqual(FE2_TERRAIN.bm!.move)
      expect(FE2_TERRAIN[code]!.avo).toBe(FE2_TERRAIN.bm!.avo)
    }
  })
  it('puts your army on its second list of tiles only where the first is too short for it (8:$9E33)', () => {
    // Act 4's fortress: twenty tiles on the first list, so none on the second (the user: tiles on its walls).
    expect(map('fe2-4a-7').starts).toHaveLength(20)
    expect(map('fe2-4a-7').starts.some(([x]) => x >= 26)).toBe(false)
  })
  it("draws a door nothing opens on its wall, and a small castle whole only where it stands in the open", () => {
    expect(at('fe2-3c-8', 13, 21)).toBe('w0')
    expect(map('fe2-3c-8').decor?.['13,21']).toBe('door')
    expect(map('fe2-4c-4').decor?.['9,16']).toBe('door')
    // Walls inside a castle or a dungeon stay walls; the fort of four corner walls round a cross of floor (Act 4) is drawn whole.
    for (const id of ['fe2-1-7', 'fe2-d23', 'fe2-4a-8']) expect(codes(id).some((c) => /^[cq][a-i]$/.test(c)), id).toBe(false)
    expect([at('fe2-4a-3', 23, 12), at('fe2-4a-3', 25, 12), at('fe2-4a-3', 23, 10), at('fe2-4a-3', 25, 10)]).toEqual(['qa', 'qc', 'qg', 'qi'])
    expect(at('fe2-4a-3', 24, 11)).toBe('nd')
  })
})

describe("Gaiden's maps, the user's notes (2026-11-22)", () => {
  it('draws its cave walls\' faces as rock, with the castle\'s numbers, and a waterfall\'s foot as its river', () => {
    const altar = map('fe2-5-1')
    expect(altar.wallLooks?.['18,15']).toBe('rock')
    expect(Object.keys(altar.wallLooks ?? {}).every((k) => rowCodes(altar.grid[altar.height - Number(k.split(',')[1])])[Number(k.split(',')[0]) - 1] === 'wx')).toBe(true)
    expect(map('fe2-4a-6').fills?.we).toBe(map('fe2-4a-6').fills?.tg)
  })

  it('names its cliffs and ships\' raised decks for what they are, with a mountain\'s numbers', () => {
    const shore = map('fe2-2-4').terrain!.na!
    expect(shore.name).toBe('Coastal cliff (plays as a mountain)')
    expect(map('fe2-2-2').terrain!.nb!.name).toBe("Ship's raised deck (plays as a mountain)")
    expect(shore.move).toEqual(map('fe2-2-4').terrain!.bm!.move)
  })
})

describe("Gaiden's maps, the user's notes (2026-11-23)", () => {
  const codes = (id: string) => map(id).grid.flatMap((r) => rowCodes(r))
  const at = (id: string, x: number, y: number) => { const m = map(id); return m.grid[m.height - y].slice(2 * (x - 1), 2 * x) }
  it("draws Regal's slabs in its river as stone bridges, with the castle floor's numbers the game gives their middles (4a-6)", () => {
    // Tile $D0 (castle floor, Avo +20: 15:$E8DE) between a stone bridge's ends ($B9, $BC), as the art draws it: one bridge.
    for (const y of [17, 19]) expect([3, 4, 5, 6, 7].map((x) => at('fe2-4a-6', x, y))).toEqual(['t8', 'nc', 'nc', 'nc', 't8'])
    const regal = map('fe2-4a-6')
    expect(regal.terrain!.nc!.name).toBe('Stone bridge (plays as a castle floor)')
    expect(regal.terrain!.nc!.avo).toBe(20)
    expect(regal.terrain!.nc!.move).toEqual(regal.terrain!.b0!.move)
    expect(regal.fills?.nc).toBe(regal.fills?.t8)
    // The castle's own floor stays castle floor, and no other map has castle floor between a stone bridge's ends.
    expect(at('fe2-4a-6', 2, 25)).toBe('b0')
    expect(FE2_MAPS.filter((m) => codes(m.id).includes('nc')).map((m) => m.id)).toEqual(['fe2-4a-6'])
  })
})

describe("Gaiden's Items tab (the user's call, 2026-12-06)", () => {
  it('holds its shields and rings, off the weapon page, and a random drop is marked as a chance', () => {
    expect(FE2_ITEMS.map((w) => w.name)).toHaveLength(11)
    expect(FE2_ITEMS.every((w) => w.category === 'Held item')).toBe(true)
    expect(FE2_LISTED.some((w) => FE2_ITEMS.some((x) => x.name === w.name))).toBe(false)
    const random = Object.values(FE2_ITEM_SOURCES).flat().filter((s) => s.text.startsWith('Sometimes '))
    expect(random.length).toBeGreaterThan(0)
    expect(random.every((s) => s.random)).toBe(true)
  })
})
