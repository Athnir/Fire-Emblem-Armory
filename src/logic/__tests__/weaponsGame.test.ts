import { describe, expect, it } from 'vitest'
import { ALL_WEAPONS } from '../../data/weapons'
import { GAME_ITEMS } from '../../data/weapons/gameItems'
import { effectivenessIcons } from '../../icons/weaponIcons'

/** The icon labels, as the game's effectiveness names. */
const TARGET: Record<string, string> = {
  'armored units': 'armour', dragons: 'dragon', fliers: 'flying', 'mounted and beast units': 'beast', monsters: 'monster',
  'sword users': 'sword', 'lance users': 'lance', 'axe users': 'axe', 'tome users': 'tome',
}

describe("weapons match the game's own item data", () => {
  for (const w of ALL_WEAPONS) {
    it(w.name, () => {
      const g = GAME_ITEMS[w.name]
      expect(g, 'in the game item table').toBeDefined()
      const range = g.range[0] === g.range[1] ? `${g.range[0]}` : `${g.range[0]}~${g.range[1]}`
      const staff = w.category === 'Staff' || w.category === 'Rod'
      // A staff's 'Mt' in the game is how much it heals; the app shows staves without Might.
      if (!staff) expect(w.stats.mt, 'mt').toBe(g.mt)
      expect([w.stats.hit, w.stats.crit, w.stats.avoid, w.stats.dodge], 'hit, crit, avoid, dodge').toEqual([g.hit, g.crit, g.avoid, g.dodge])
      expect(w.stats.range, 'range').toBe(range)
      expect(w.rank, 'rank').toBe(g.rank)
      if (w.purchase) expect([w.purchase.buy, w.purchase.sell ?? g.sell], 'buy, sell').toEqual([g.buy, g.sell])
      else expect(g.buy, 'sold in a shop').toBe(0)
      if (g.uses) expect(w.stats.uses, 'uses').toBe(g.uses)
      const ours = w.effectiveness ? effectivenessIcons(w.effectiveness.vs).map((t) => TARGET[t.label]) : []
      expect(ours.sort(), 'effective against').toEqual([...g.effective].sort())
      expect(!!w.effectiveness?.nonEffectivePenalty, 'penalty against everything else').toBe(g.weakVsOthers)
      // Follow-up speed: one field for your own follow-ups, one for the foe's against you (Effie's Lance has both).
      const fx = w.effects.toLowerCase()
      const signed = (n: number) => (n > 0 ? `+${n}` : `${n}`)
      const own = fx.replaceAll("enemy's follow-up attack speed", '')
      if (g.followUpSpd) expect(own, 'own follow-up speed').toContain(`follow-up attack speed ${signed(g.followUpSpd)}`)
      if (g.guardSpd) expect(fx, "foe's follow-up speed").toContain(`enemy's follow-up attack speed ${signed(-g.guardSpd)}`)
      // The game's flag (ISID_必殺奥義禁止) bars crits and offensive skills together; no follow-up (ISID_追撃禁止) is said.
      if (!staff) expect(!w.canCrit, "can't crit or trigger skills").toBe(g.noCritOrSkills)
      if (g.noFollowUp) expect(w.canFollowUp === false || /cannot make follow-up/i.test(w.effects), 'no follow-up').toBe(true)
    })
  }
})

describe('weapon texts', () => {
  it("say what a weapon does, not the stat changes the While-equipped line already shows, nor comparisons with others", () => {
    for (const w of ALL_WEAPONS) {
      expect(w.effects, w.name).not.toMatch(/instead of the usual|until next turn|special skills|follow up/i)
    }
  })

  // The amounts block of the item record (+0x38, HP to Res): Setsuna's Yumi takes Skill/Def/Res, as its own help text says.
  const STAT: Record<string, string> = { Strength: 'str', Magic: 'mag', Skill: 'skl', Speed: 'spd', Luck: 'lck', Defense: 'def', Resistance: 'res' }
  it("give each on-hit debuff the stats and amounts the game's item record has", () => {
    const debuffing = ALL_WEAPONS.filter((w) => w.effects.includes('On-hit debuff:'))
    // The daggers and shuriken, and the foes' Saws (worked as theirs are: 0x528ec4).
    expect(debuffing.length).toBe(36)
    for (const w of debuffing) {
      const said: Record<string, number> = {}
      for (const part of w.effects.split('On-hit debuff:')[1].split('.')[0].split(',')) {
        const m = part.trim().match(/^([A-Za-z/]+) -(\d+)$/)
        if (m) for (const s of m[1].split('/')) said[STAT[s]] = Number(m[2])
      }
      const { hp: _, ...game } = GAME_ITEMS[w.name].amounts ?? {}
      expect(said, w.name).toEqual(game)
    }
  })

  it("give each heal at the start of a turn the game's amount (the Blessed weapons' 10, checked in-game; Mikoto's Yumi's 5)", () => {
    const healing = ALL_WEAPONS.filter((w) => /Restores \d+ HP at the start of each turn/.test(w.effects))
    expect(healing.map((w) => w.name).sort()).toEqual(['Blessed Bow', 'Blessed Lance', 'Kris Knife', "Mikoto's Yumi", 'Spirit Katana'])
    for (const w of healing) expect(Number(w.effects.match(/Restores (\d+) HP/)![1]), w.name).toBe(GAME_ITEMS[w.name].amounts?.hp)
  })
})

describe('My Castle rank rewards', () => {
  it('name only weapons the list has (or items that aren\'t weapons)', async () => {
    const { RANK_REWARDS } = await import('../../data/weapons/rankRewards')
    for (const r of RANK_REWARDS) {
      for (const name of [r.battle, r.visit]) {
        if (GAME_ITEMS[name]) expect(ALL_WEAPONS.some((w) => w.name === name), name).toBe(true)
      }
    }
  })

  it('gives the Dual Club at 160 Visit Points', () => {
    expect(ALL_WEAPONS.find((w) => w.name === 'Dual Club')!.rankRewards).toEqual([{ track: 'Visit Points', points: 160 }])
  })
})

describe('special rules read from the game text', () => {
  it('finds every weapon that strikes twice', () => {
    expect(ALL_WEAPONS.filter((w) => w.strikesTwice).map((w) => w.name).sort()).toEqual(
      ['Brave Axe', 'Brave Lance', 'Brave Sword', 'Crescent Bow', 'Lightning', 'Snake Spirit', "Soldier's Knife"].sort(),
    )
  })
  it('finds every weapon whose Mt doubles', () => {
    expect(ALL_WEAPONS.filter((w) => w.mightBoost).map((w) => w.name).sort()).toEqual(
      ['Venge Katana', 'Venge Naginata', 'Venge Club', "Hana's Katana", 'Ink Painting', "Hinata's Katana", "Izana's Scroll", "Subaki's Pike"].sort(),
    )
  })
})
