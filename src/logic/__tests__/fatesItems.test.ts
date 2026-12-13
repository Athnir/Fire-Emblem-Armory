import { describe, expect, it } from 'vitest'
import { ALL_WEAPONS } from '../../data/weapons'
import { FATES_ITEMS } from '../../data/weapons/fatesItems'
import { FATES_SHOPS } from '../../data/weapons/fatesShops'
import { FATES_CLASS_PAIR_UP, FATES_PAIR_UP, FATES_TAG_TEAM } from '../../data/supports/fatesSupports'
import { GAME_CHAPTERS } from '../../data/maps/gameChapters'
import { ALL_MAPS } from '../../data/maps'
import { cumulativeForgeBonus, forgesOnCritTable } from '../forge'
import { FATES_ITEM_SOURCES } from '../fatesItems'
import { firstChapter } from '../fatesWeapons'
import { FATES_FORK } from '../../data/maps/fatesStory'

const weapon = (name: string) => ALL_WEAPONS.find((w) => w.name === name)!
const item = (name: string) => FATES_ITEMS.find((w) => w.name === name)!
const sources = (name: string) => FATES_ITEM_SOURCES[name] ?? []
const story = (route: string) => FATES_FORK.choices.find((c) => c.id === route)!.story

describe("the second audit's weapon fixes (2026-12-13)", () => {
  it('reads what the records say: Nosferatu drains half, the Mushroom Staff boosts its user, Brynhildr works while carried', () => {
    expect(weapon('Nosferatu').effects).toContain('restores HP equal to half the damage dealt')
    expect(weapon('Mushroom Staff').effects).toContain("the user's Resistance +2")
    expect(weapon('Dumpling Rod').effects).toBe('Restores 10 HP to an ally; use to recover 10 HP')
    expect(weapon("Leo's Iceblade").effects).toBe('After combat, Magic and Skill -2 (stacks; recovers 1 a turn)')
    expect(weapon('Brynhildr').effects).toContain('while in possession (even unequipped)')
    expect(weapon('Ganglari').effects).toBe('Avatar only; cannot trade')
  })

  it('gives the amiibo shop weapons their 500 sell price', () => {
    for (const n of ["Marth's Spatha", "Ike's Backup", "Lucina's Estoc", "Robin's Primer"]) expect(weapon(n).purchase?.sell, n).toBe(500)
  })

  it("forges none of the weapons the game gives only once (the user's call: all unforgeable)", () => {
    for (const n of ['Ganglari (reward)', 'Missiletainn', 'Hagakure Blade', 'Waterwheel', 'Aurgelmir', 'Chakram', 'Pursuer', 'Excalibur'])
      expect(weapon(n).forgeable, n).toBe(false)
  })

  it("forges the Bronze Axe on the crit weapons' table (its forge class), though it can't crit", () => {
    const axe = weapon('Bronze Axe')
    expect(axe.canCrit).toBe(false)
    expect(forgesOnCritTable(axe)).toBe(true)
    expect(axe.stats.hit + cumulativeForgeBonus(forgesOnCritTable(axe), 7).hit).toBe(100)
    expect(ALL_WEAPONS.filter((w) => w.game && forgesOnCritTable(w) !== w.canCrit && w.category !== 'Staff' && w.category !== 'Rod').map((w) => w.name)).toEqual(['Bronze Axe'])
  })

  it("marks the foe-only weapons from their records' flags: no follow-up, Anankos's magic breath, the Saws' debuffs", () => {
    for (const n of ['Rock', 'Massive Rock', 'Dragon Breath', 'Dragon Breath (1-3)']) expect(weapon(n).canFollowUp, n).toBe(false)
    expect(weapon('Dragon Breath').isMagic).toBe(true)
    expect(weapon('Dragon Breath (1-3)').isMagic).toBeUndefined()
    expect(weapon('Saw').effects).toContain('On-hit debuff: Strength/Magic -4')
    expect(weapon('Big Saw').effects).toContain('On-hit debuff: Strength/Magic -6')
  })

  it("lists Conquest 27's map-wide Entrap apart, foe-only, carried there", () => {
    const e = weapon('Entrap (Conquest 27)')
    expect(e.foeOnly).toBe(true)
    expect(e.stats.range).toBe('1~255')
    expect(e.mapSources?.every((s) => s.mapId === 'fe14c-27')).toBe(true)
    expect(weapon('Entrap').mapSources?.some((s) => s.mapId === 'fe14c-27')).toBeFalsy()
  })

  it("leaves out the Fujin Yumi's bronze form (only the prologue's allied Takumi holds it: the user's call)", () => {
    expect(ALL_WEAPONS.some((w) => w.name === 'Fujin Yumi (Bronze form)')).toBe(false)
  })

  it("reads the scripts' gifts: Missiletainn at Paralogue 20, Paralogue 21's Physic and Mend by the green units alive", () => {
    expect(weapon('Missiletainn').mapSources?.map((s) => s.how)).toContain("Given to Ophelia at the end of the chapter (or to the convoy, if she isn't alive)")
    expect(weapon('Physic').mapSources?.some((s) => s.mapId === 'fe14-x21' && s.how.endsWith('if 3 or more green units survive'))).toBe(true)
    expect(weapon('Mend').mapSources?.some((s) => s.mapId === 'fe14-x21' && s.how.endsWith('if exactly one green unit survives'))).toBe(true)
  })

  it("gives Museum Melee's chest prizes and Ballistician Blitz's random ally gift as chances that never decide the first chapter", () => {
    expect(GAME_CHAPTERS['fe14-dlc-6b'].prizes?.length).toBeGreaterThan(150)
    const iron = weapon('Iron Sword').mapSources!.find((s) => s.how === "A chest's random prize")!
    expect(iron.random).toBe(true)
    const pan = weapon('Frying Pan').mapSources!.filter((s) => s.how.includes('a random ally gift'))
    expect(pan).toHaveLength(1)
    // A random line doesn't make a weapon turn up early: with only the chest prize's line, the Iron Sword never turns up.
    const c = { story: story('Birthright'), at: 3, route: 'Birthright' as const }
    expect(firstChapter({ ...weapon('Iron Sword'), purchase: undefined, game: undefined, mapSources: [iron] }, c)).toBe(Infinity)
  })

  it("doesn't list Corrin's later presets as gear: Revelation's Ganglari is Chapter 2's alone", () => {
    const kits = ALL_MAPS.flatMap((m) => (m.kit ?? []).filter((k) => k.name === 'Corrin').map(() => m.id))
    expect(kits).toEqual(['fe14-1'])
  })
})

describe('the shops, from the item records', () => {
  it('reads every stock from the records: the Energy Drop (Serenes: Strength Drop) at the stores at level 3', () => {
    expect(FATES_SHOPS['Energy Drop']?.map((e) => e.shop)).toEqual(['Rod Store', 'Staff Store'])
    expect(FATES_SHOPS['Strength Drop']).toBeUndefined()
    expect(FATES_SHOPS['Master Seal']?.[0].stock).toEqual([2, 7, null])
  })
})

describe('the Supports tab, from GameData.bin', () => {
  it("has the 47 adults' tables and no Pegasus Knight (a Fire Emblem Cipher class, not the game's)", () => {
    expect(Object.keys(FATES_TAG_TEAM)).toHaveLength(47)
    expect(Object.keys(FATES_PAIR_UP)).toHaveLength(47)
    expect(FATES_CLASS_PAIR_UP['Pegasus Knight']).toBeUndefined()
    expect(FATES_TAG_TEAM.Jakob).toEqual([{ hit: 10 }, { crit: 3 }, { dodge: 5 }, { crit: 3 }, { crit: 3, dodge: 5 }])
    expect(FATES_CLASS_PAIR_UP['Falcon Knight']).toEqual({ mov: 1, spd: 3, res: 3 })
  })
})

describe('the Items tab', () => {
  it("reads each effect from the use routine: boosters held at the maximum, Dragon Herbs without HP, Boots to +2 in all", () => {
    expect(item('Energy Drop').effect).toBe("Raises Str by 2 for good, held at its user's maximum (the item doesn't raise the maximum).")
    expect(item('Dragon Herbs').effect).toContain('every stat but HP by 1')
    expect(item('Boots').effect).toBe('Raises Mov by 1 for good, at most +2 in all from Boots.')
    expect(item('Rainbow Tonic').effect).toContain('Str, Mag, Skl, Spd, Def and Res +2 and Lck +4')
    expect(item('Seed of Trust').effect).toContain('1 support point')
    expect(item('Battle Seal').effect).toBe('Str, Mag, Skl and Spd +2 while carried.')
  })

  it('leaves out the skill scrolls, the gold bags and the Obstacle', () => {
    for (const n of ['Paragon', 'Aether', '1000G', 'Obstacle']) expect(FATES_ITEMS.some((w) => w.name === n), n).toBe(false)
  })

  it('sells by building level on each route, its stores the route builds', () => {
    const lines = sources('Master Seal').filter((s) => s.kind === 'town-shop')
    expect(lines.filter((s) => s.mapId.startsWith('fe14b-')).map((s) => s.text)).toEqual([
      'Sold at the Rod Store (level 1: 2 in stock)',
      'Sold at the Rod Store (level 2: 7 in stock)',
      'Sold at the Rod Store (level 3: unlimited)',
    ])
    expect(lines.filter((s) => s.mapId.startsWith('fe14b-')).map((s) => s.mapId)).toEqual(['fe14b-7', 'fe14b-14', 'fe14b-21'])
    expect(lines.filter((s) => s.mapId.startsWith('fe14r-'))).toHaveLength(6)
  })

  it("gives the ally gifts and the Lottery as chances, and the scripts' and maps' lines", () => {
    expect(sources('Seed of Trust').filter((s) => s.kind === 'castle-gift').every((s) => s.random)).toBe(true)
    expect(sources('Arms Scroll').some((s) => s.kind === 'lottery' && s.random)).toBe(true)
    expect(sources('Boots').some((s) => s.mapId === 'fe14c-16' && s.text.endsWith('if you choose to kill Shura'))).toBe(true)
    expect(sources('Concoction').some((s) => s.mapId === 'fe14-4' && s.kind === 'gift-later')).toBe(true)
    expect(sources('Sighting Lens').every((s) => s.kind.startsWith('dlc-'))).toBe(true)
  })
})
