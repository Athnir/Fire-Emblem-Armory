import { describe, expect, it } from 'vitest'
import { FE10_WEAPONS } from '../../data/fe10/fe10Weapons'
import { fe10ItemSources } from '../../data/fe10/fe10ItemSources'
import { FE10_ITEM_SOURCES } from '../../data/fe10/fe10ItemList'
import { FE10_ITEMS } from '../../data/fe10/fe10Items'

const w = (name: string) => FE10_WEAPONS.find((x) => x.name === name)!

describe("Radiant Dawn weapons from the game's item table", () => {
  it('reads stats, uses and worth', () => {
    expect(w('Iron Sword')).toMatchObject({ rank: 'D', mt: 6, hit: 90, crit: 0, wt: 7, range: '1', uses: 50, worth: 500, wex: 2 })
    expect(w('Silver Sword')).toMatchObject({ rank: 'A', mt: 12, hit: 80, wt: 10, uses: 30 })
    expect(w('Tempest Blade')).toMatchObject({ rank: 'S', range: '1-2' })
    expect(w('Rexflame')).toMatchObject({ rank: 'SS', stats: { spd: 3 } })
  })

  it("reads personal weapons, stat bonuses and what can't break", () => {
    expect(w('Ragnell')).toMatchObject({ rank: 'Prf', uses: null, stats: { def: 5 } })
    expect(w('Ragnell').rules).toEqual(expect.arrayContaining(['Ike only', "Can't be sold", "Can't be stolen"]))
    expect(w('Amiti').rules).toEqual(expect.arrayContaining(['Elincia (and Renning) only', 'Strikes twice in a row, when attacking and when countering']))
    expect(w('Lughnasadh')).toMatchObject({ stats: { spd: 5 }, rules: expect.arrayContaining(['Leonardo only']) })
  })

  it("reads Radiant Dawn's own rules: crossbows, Marksman range and magic effectiveness", () => {
    expect(w('Bowgun')).toMatchObject({ category: 'Crossbow', rank: '—', mt: 24, effective: ['flying'] })
    expect(w('Bowgun').rules.join(' ')).toMatch(/Mt alone/)
    // A Marksman reaches one tile further with an ordinary bow, not a longbow.
    expect(w('Iron Bow').rules).toContain('A Marksman can fire it at 2-3 range')
    expect(w('Double Bow').rules).toContain('A Marksman can fire it at 1-3 range')
    expect(w('Iron Longbow').rules.join(' ')).not.toMatch(/Marksman/)
    // Fire against beasts, thunder against dragons, wind against fliers.
    expect([w('Fire').effective, w('Thunder').effective, w('Wind').effective]).toEqual([['beast'], ['dragon'], ['flying']])
    expect(w('Worm').category).toBe('Dark')
  })

  it('lists shops and one-off bargains, and keeps what staves do', () => {
    // Florete stays a physical sword: the game never flagged it as magic.
    expect(w('Florete').flags).not.toContain('magsw')
    expect(w('Heal').rules.join(' ')).toMatch(/HP/)
    expect(w('Bowgun').shop!.normal).toMatch(/^Part 3: Ch\.2/)
    // Serenes Forest's Part 3 bargains: Florete and Silencer in Ch.4, Wo Dao in Ch.5.
    expect(w('Florete').bargain).toEqual({ normal: 'Part 3: Ch.4', hard: 'Part 3: Ch.4' })
    expect(w('Silencer').bargain!.normal).toBe('Part 3: Ch.4')
    expect(w('Wo Dao').bargain!.normal).toBe('Part 3: Ch.5')
  })

  it("lists a foe's own weapons as foe-only, and leaves out the maps' siege machines", () => {
    // Ballistae and the Onager stay on their maps.
    for (const name of ['Ballista', 'Iron Ballista', 'Killer Ballista', 'Onager']) expect(FE10_WEAPONS.some((x) => x.name === name), name).toBe(false)
    // The other Judges are what the endgame bosses' AI makes on the spot for an attack, never in a unit's slots: Ashera's
    // map-wide attacks and silence and paralysis waves, Sephiran's and Dheginsea's map-wide attacks, Lekain's silence wave.
    expect(FE10_WEAPONS.filter((x) => x.name === 'Judge').map((x) => x.id)).toEqual(['judge'])
    // Judge, Creiddylad and the staves below are a foe's own, locked to them so Steal can't take them.
    for (const name of ['Judge', 'Creiddylad', 'Rewarp', 'Elsilence', 'Elsleep']) expect(FE10_WEAPONS.find((x) => x.name === name)?.foeOnly, name).toBe(true)
    // A foe's Venin weapons can be stolen, so they're the player's.
    for (const name of ['Venin Edge', 'Venin Lance', 'Venin Axe', 'Venin Bow', 'Silence']) expect(FE10_WEAPONS.find((x) => x.name === name)?.foeOnly, name).toBeUndefined()
  })

  it('names no strike plainly, and leaves out the placeholders', () => {
    for (const name of ['Fang', 'Talon', 'Beak', 'Breath', 'dummy']) expect(FE10_WEAPONS.some((x) => x.name === name), name).toBe(false)
  })

  it("follows the code where the audit found the datasheets off (the user's marks, 2026-12-05)", () => {
    // The spirits' Tails are in their slots: foe-only (the user's call).
    for (const name of ['Fire Tail', 'Thunder Tail', 'Wind Tail']) expect(w(name).foeOnly, name).toBe(true)
    expect(fe10ItemSources('Fire Tail').some((s) => s.how === 'Carried by Spirit')).toBe(true)
    // Staves: their stats while equipped, the healing table and cures.
    expect(w('Rescue').stats).toEqual({ spd: 5, def: 4 })
    expect(w('Fortify').rules).toContain('While equipped, heals its holder 30 HP at the start of each turn')
    expect(w('Restore').rules).toContain("While equipped, cures its holder's conditions at the start of each turn")
    expect(w('Torch (staff)').rules).toContain("While equipped, adds 2 to its holder's vision")
    // Siege tomes and mastery skills.
    expect(w('Meteor').rules).toContain("Can't be countered, and can't counter")
    expect(w('Meteor').rules.some((r) => r.startsWith("The wielder's mastery skills (Aether"))).toBe(true)
    expect(w('Crossbow').rules.some((r) => r.startsWith("The wielder's mastery skills"))).toBe(true)
    expect(w('Javelin').rules.some((r) => r.startsWith("At 2 range the wielder's mastery skills"))).toBe(true)
    expect(w('Iron Bow').rules.some((r) => r.includes('mastery'))).toBe(false)
    expect(w('Fire').rules.some((r) => r.includes('mastery'))).toBe(false)
  })

  it("counts each unit's gear once, where it first joins: never a roster's preset gear or a cutscene's cast", () => {
    const w = (name: string) => FE10_WEAPONS.find((x) => x.name === name)!
    // Rolf brings his bow when the Greil Mercenaries join, in Part 3's Prologue; later rosters only place him.
    expect(w("Rolf's Bow").kitAt).toEqual(['fe10-3-prologue'])
    // Lehran joins in Endgame (5), placed on your side, with the Ashera Staff.
    expect(w('Ashera Staff').kitAt).toEqual(['fe10-4-endgame-5'])
    // Micaiah's rosters list a Thani from Part 1 Ch.3, but it's given in a base conversation before Part 1's Endgame.
    expect(w('Thani').kitAt).toBeUndefined()
    expect(w('Thani').baseAt).toEqual(['fe10-1-endgame'])
    // The endgame's rosters give Micaiah a Rexaura; in the game Lekain drops it.
    expect(w('Rexaura').kitAt).toBeUndefined()
    // Part 4 Ch.4's opening sends Tormod's items to the convoy and hands him three tomes.
    for (const name of ['Arcfire', 'Bolganone', 'Meteor']) expect(w(name).giftAt, name).toEqual(['fe10-4-4'])
    // Only cutscenes' casts carry a Slim Lance: no one can get or meet one, so it isn't listed.
    expect(FE10_WEAPONS.some((x) => x.name === 'Slim Lance')).toBe(false)
  })

  it('dates gear by the join into your army, as the maps show it: the team a join names, the startup team moves, a unit looked up by PID', () => {
    const w = (name: string) => FE10_WEAPONS.find((x) => x.name === name)!
    // Part 3 Endgame's JoinRank('bmap0315_other', -1) keeps each record's side, 10 and 9 (the armies not being played): Skrimir
    // and Tibarn come with their first rosters, in Part 4's Prologue and Ch.2.
    expect(w('Fang (Lion)').kitAt).toEqual(['fe10-4-prologue'])
    expect(w('Great Talon (Hawk)').kitAt).toEqual(['fe10-4-2'])
    // Pelleas: Part 3 Ch.13's end joins him to team 7 (away from every army); Part 4 Ch.2's turn 2 places him on your side.
    for (const name of ['Carreau', 'Verrine', 'Fenrir']) expect(w(name).kitAt, name).toEqual(['fe10-4-3'])
    // Lyre fights beside you in Part 3 Ch.1 for her own team; TEAM_0305_OP brings her into your army in Part 3 Ch.4.
    expect(w('Claw (Cat)').kitAt).toEqual(['fe10-2-2', 'fe10-3-4'])
    // TEAM_0107_ED_00 (TeamTransferPID('PID_FRIEDA', 5)) at Part 1 Ch.6's end: Fiona brings her battle placement's gear.
    expect(w('Steel Lance').kitAt).toContain('fe10-1-7')
    expect(w('Javelin').kitAt).toContain('fe10-1-7')
    // TEAM_0106_ED_00 at Part 1 Ch.5's end: Tauroneo, Zihark and Jill bring their green placements' gear, not Ch.6's roster's.
    expect(w('Steel Axe').kitAt).toContain('fe10-1-6-1')
    for (const name of ['Iron Axe', 'Short Spear', 'Steel Sword']) expect(w(name).kitAt, name).not.toContain('fe10-1-6-1')
    // Volke's talk in Part 4 Ch.5 calls UnitTransferToForce(UnitGetByPID('PID_VOLKE'), 0); Gareth and Nasir join the same way at
    // Endgame (3)'s end.
    for (const name of ['Peshkatz', 'Stiletto', 'Silver Knife']) expect(w(name).kitAt, name).toEqual(['fe10-4-endgame-1'])
    expect(w('Breath (Red Dragon)').kitAt).toEqual(['fe10-4-endgame-1', 'fe10-4-endgame-4'])
  })

  it('says which foes a weapon no base sells can be disarmed of, never a locked one', () => {
    const steal = (name: string) => fe10ItemSources(name).filter((s) => s.how.startsWith('Steal from'))
    expect(steal('Venin Edge').map((s) => `${s.mapId}: ${s.how}`)).toContain('fe10-2-1: Steal from Myrmidon')
    // The Black Knight's Alondite is locked to him.
    expect(steal('Alondite')).toEqual([])
    // Ike's Ragnell is sealsteal: locked on every difficulty, as a /L slot is (main.dol 0x8004c0b0).
    expect(steal('Ragnell')).toEqual([])
  })

  it("lists each laguz strike family once, by race and whether it's the royals' Great form, with its higher forms", () => {
    const strikes = FE10_WEAPONS.filter((x) => x.ofClass)
    // Every strike comes with its class but Ashera's Judge, a weapon of the same type in her slots.
    expect(FE10_WEAPONS.filter((x) => x.category === 'Strike' && !x.ofClass).map((x) => x.name)).toEqual(['Judge'])
    // The black dragons' two families, both plain 'Breath', go by their classes.
    expect(strikes.map((x) => x.name).sort()).toEqual([
      'Beak (Raven)', 'Breath (Dragon King)', 'Breath (Dragon Prince)', 'Breath (Red Dragon)', 'Breath (White Dragon)', 'Claw (Cat)',
      'Fang (Lion)', 'Fang (Tiger)', 'Fang (Wolf)', 'Great Beak (Raven)', 'Great Fang (Lion)', 'Great Fang (Wolf)', 'Great Talon (Hawk)',
      'Talon (Hawk)',
    ])
    // No price, never breaks, never forged; the lowest form a class starts with, and the higher ones in its rules.
    for (const s of strikes) expect(s, s.name).toMatchObject({ worth: 0, uses: null, wt: 0 })
    expect(strikes.some((s) => s.forge)).toBe(false)
    expect(w('Claw (Cat)')).toMatchObject({ rank: 'A', mt: 8, hit: 90, range: '1' })
    expect(w('Claw (Cat)').rules).toEqual(expect.arrayContaining(['Rank S form: Mt 13, Hit 90', 'Rank SS form: Mt 18, Hit 90']))
    // Giffca's class starts at the Lion's Great Fang's S form, Caineghis's at its SS form: one entry.
    expect(w('Great Fang (Lion)')).toMatchObject({ rank: 'S', mt: 17, hit: 100, rules: expect.arrayContaining(['Rank SS form: Mt 22, Hit 100']) })
    expect(w('Great Talon (Hawk)')).toMatchObject({ rank: 'S', mt: 15, rules: expect.arrayContaining(['Rank SS form: Mt 20, Hit 100']) })
    expect(w('Breath (Red Dragon)').range).toBe('1-2')
    // The white dragons' Breath is magic (its second type, neutral: Mag against Res); the others are physical.
    expect(strikes.filter((s) => s.magic).map((s) => [s.name, s.magic])).toEqual([['Breath (White Dragon)', 'neutral']])
    // Yours from the chapter its first holder joins; the Dragon King only ever fights you.
    expect(w('Fang (Wolf)').kitAt).toEqual(['fe10-1-5'])
    expect(w('Great Beak (Raven)').kitAt).toEqual(['fe10-4-prologue'])
    expect(w('Breath (Dragon King)').foeOnly).toBe(true)
    // It's not an item: never stolen.
    for (const s of strikes) expect(fe10ItemSources(s.name).filter((x) => x.how.startsWith('Steal')), s.name).toEqual([])
  })

  it('lists the cards, items that attack with Mag against Res, from the item table, the item shops and the maps', () => {
    expect(FE10_WEAPONS.filter((x) => x.category === 'Card').map((x) => x.name)).toEqual(['Spectre Card', 'Reaper Card', 'Daemon Card'])
    // No rank and no weapon experience; Mag plus the card's Mt (the item table's 5, 8 and 12), 1-2, no crits.
    expect(w('Spectre Card')).toMatchObject({ rank: '—', mt: 5, hit: 100, crit: 0, wt: 1, range: '1-2', uses: 15, worth: 3000, wex: 0 })
    expect(w('Reaper Card')).toMatchObject({ mt: 8, uses: 10, worth: 5000 })
    expect(w('Daemon Card')).toMatchObject({ mt: 12, uses: 5, worth: 5000 })
    for (const c of ['Spectre Card', 'Reaper Card', 'Daemon Card'])
      expect(w(c).rules, c).toEqual([
        "Magic users can't use it (the mage, sage, priest and cleric lines, Valkyries, Druids, Summoners, the Empress and the Chancellor); anyone else can, herons included",
        "The target can't counter",
        'No weapon triangle for either side',
        "Can't land critical hits",
      ])
    // The item shops of Part 3 and Part 4, Part 3's bargains, and a chest, a village and a buried spot on the maps.
    expect(w('Reaper Card').shop!.normal).toBe('Part 4: Prologue–Endgame (1)')
    expect(w('Reaper Card').bargain!.normal).toBe('Part 3: Ch.5, Ch.9, Ch.12–13')
    const at = (name: string) => fe10ItemSources(name).map((s) => `${s.mapId}: ${s.how}`)
    expect(at('Reaper Card')).toContain('fe10-1-endgame: Chest at (2, 8)')
    expect(at('Spectre Card')).toContain('fe10-2-1: Village at (12, 2)')
    expect(at('Daemon Card')).toContain('fe10-4-3: Buried near (4, 14)')
  })

  it("lists Ashera's own Judge, a strike-type weapon in her slots in Endgame (5), as hers alone", () => {
    // Only a unit with SID_FINALBOSS (Ashera's) can use it; light magic in its damage and the triangle; never breaks, never sold.
    expect(w('Judge')).toMatchObject({ category: 'Strike', rank: 'SS', mt: 50, hit: 100, crit: 0, wt: 16, range: '1-2', uses: null, worth: 0 })
    expect(w('Judge')).toMatchObject({ magic: 'light', foeOnly: true })
    expect(w('Judge').rules.slice(0, 3)).toEqual(['Ashera only', "Can't be sold", "Can't land critical hits"])
    expect(w('Judge').ofClass).toBeUndefined()
    expect(fe10ItemSources('Judge').map((s) => `${s.mapId}: ${s.how}`)).toEqual(['fe10-4-endgame-5: Carried by Ashera'])
  })

  it("lists the items that aren't weapons, with what the code does and where each turns up (the Items tab, 2026-12-09)", () => {
    const i = (name: string) => FE10_ITEMS.find((x) => x.name === name)!
    // The boosters' stat blocks, held at the class's caps (0x801282f0), Mov at 20 in all; the consumables' heals (0x801c8858).
    expect(i('Seraph Robe').effect).toBe("Raises max HP by 7 for good, up to the class's cap (0x801282f0, 0x80128374).")
    expect(i('Boots').effect).toMatch(/^Raises Mov by 2 for good, up to 20 Mov in all/)
    expect(i('Statue Frag').effect).toMatch(/^Raises Con by 2 for good \(/)
    expect(i('Herb').effect).toBe('Restores 10 HP (0x801c8858).')
    expect(i('Vulnerary').effect).toBe('Restores 20 HP (0x801c8858).')
    expect(i('Concoction').effect).toBe('Restores 40 HP (0x801c8858).')
    expect(i('Master Seal').rules).toEqual(["Can't be sold"])
    expect(i('Rudol Gem').stats).toEqual({ def: 10 })
    // The skill scrolls and the Satori Sign are the Roster's skills; the placeholders nothing gives stay out.
    for (const n of ['Paragon', 'Wildheart', 'Satori Sign', 'Full Guard', 'Knight Ward', 'Laguzguard', 'Frey Bomb', 'dummy']) {
      expect(FE10_ITEMS.find((x) => x.name === n), n).toBeUndefined()
    }
    // Each recruit's gear once; who a script's gift goes to, and on what; Skrimir's stone isn't yours in Part 3's Endgame.
    for (const [n, L] of Object.entries(FE10_ITEM_SOURCES)) {
      const keys = L.filter((s) => s.kind === 'kit').map((s) => `${s.mapId} ${s.text}`)
      expect(new Set(keys).size, n).toBe(keys.length)
    }
    expect(FE10_ITEM_SOURCES['Seraph Robe']).toContainEqual({ mapId: 'fe10-1-8', kind: 'kit', text: 'Carried by Rafiel on joining' })
    expect(FE10_ITEM_SOURCES['Rudol Gem']).toEqual([
      { mapId: 'fe10-4-endgame-5', kind: 'gift', text: 'Given to Sanaki by the story, if Sanaki is alive' },
    ])
    expect(FE10_ITEM_SOURCES['Laguz Stone'].some((s) => s.kind === 'gift' && s.mapId === 'fe10-3-endgame')).toBe(false)
    // The shops' bargains are limited stock; the maps' dig spots and a thief's steals come from the map data.
    expect(FE10_ITEM_SOURCES['Master Seal']).toContainEqual({ mapId: 'fe10-1-9', kind: 'shop', text: "A bargain at the base's shop (limited stock, one to buy)", limited: 1 })
    expect(FE10_ITEM_SOURCES['Master Seal'].some((s) => s.kind === 'hidden')).toBe(true)
    expect(FE10_ITEM_SOURCES['Coin'].some((s) => s.kind.startsWith('foe'))).toBe(true)
  })
})
