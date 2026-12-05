import { describe, expect, it } from 'vitest'
import { FE4_ITEM_SOURCES } from '../../data/fe4/fe4ItemSources'
import { FE4_LISTED } from '../../data/fe4/fe4Listed'
import { FE4_STORY } from '../../data/fe4/fe4MapSet'

const at = (item: string, kind: string) =>
  (FE4_ITEM_SOURCES[item] ?? []).filter((s) => s.kind === kind).map((s) => `${FE4_STORY.short(FE4_STORY.maps.find((m) => m.id === s.mapId)!)} ${s.text}`)

describe("Genealogy of the Holy War's item sources, from its scripts, shop lists and foes' records", () => {
  it("sells what Serenes' item-locations page lists as each chapter's vendor (fan names in brackets)", () => {
    // Chapter 1: Slim Sword, Iron Lance, Javelin, Steel Axe. Chapter 3: the silver weapons and Elfire.
    for (const item of ['Slim Sword', 'Iron Lance', 'Javelin', 'Steel Axe']) expect(at(item, 'shop'), item).toContain('Ch.1 Sold at the home castle')
    for (const item of ['Silver Sword', 'Silver Lance', 'Silver Axe', 'Silver Bow', 'Elfire']) expect(at(item, 'shop'), item).toContain('Ch.3 Sold at the home castle')
    // The shop sells copies, one each: a line says how many its list holds.
    expect(FE4_ITEM_SOURCES['Iron Lance'].filter((s) => s.kind === 'shop').every((s) => (s.limited ?? 0) >= 1)).toBe(true)
  })

  it("gives the drops Serenes lists for each boss (Return Ring: Philip; Thunder Sword: Jacoban; Tornado: Musar; Bolganone: Hilda)", () => {
    expect(at('Return Ring', 'drop')).toContain('Ch.2 Dropped by Philip')
    expect(at('Levin Sword', 'drop')).toContain('Ch.3 Dropped by Jacobi')
    expect(at('Bolganone', 'drop')).toContain('Ch.10 Dropped by Hilda')
    // Serenes' Musar is Mousa in the text the game shows ("Sounds like Sir Mousa's leading the charge"; Musar is an unused draft's).
    expect(at('Tornado', 'drop-later')).toContain('Ch.9 Dropped by Mousa, arriving mid-chapter')
  })

  it('gives the talks, visits and hidden finds Serenes lists (Silver Sword: Alvis; Holsety: Silesia; Hero Axe: Lex)', () => {
    expect(at('Silver Sword', 'talk-later')).toEqual(['Prologue Sigurd talks to Arvis'])
    expect(at('Forseti', 'castle')).toEqual(['Ch.4 Given to Lewyn entering Silesse'])
    expect(at('Brave Axe', 'hidden')).toEqual(['Ch.1 Found by Lex at (28, 26)'])
    expect(at('Speed Ring', 'village')).toContain('Prologue Given at a village')
  })

  it("lists what a unit carries when it joins you (Sigurd's Steel Sword and Iron Lance, Seliph's Slim Sword)", () => {
    expect(at('Steel Sword', 'kit')).toContain('Prologue Carried by Sigurd from the start')
    expect(at('Iron Lance', 'kit')).toContain('Prologue Carried by Sigurd from the start')
    expect(at('Slim Sword', 'kit')).toContain('Ch.6 Carried by Seliph from the start')
    // Arden comes in the Prologue opening's unit list, on your side.
    expect(at('Iron Sword', 'kit')).toContain('Prologue Carried by Arden on joining')
    // A child and the substitute standing in for them carry the same copies: one line for the pair.
    expect(at('Silver Bow', 'kit-later')).toEqual(['Ch.8 Carried by Febail or Asaello on joining'])
    expect(at('Iron Blade', 'kit')).toContain('Ch.6 Carried by Larcei or Creidne on joining')
    // Only one of Iuchar and Iucharba joins (their talks share flag 0x1D): what each carries is had only if he does, and the Steel
    // Axe both carry is one copy either way.
    expect(at('Speed Ring', 'kit-later')).toEqual(['Ch.6 Carried by Iuchar on joining, if Iuchar joins rather than Iucharba'])
    expect(at('Paragon Ring', 'kit-later')).toEqual(['Ch.6 Carried by Iucharba on joining, if Iucharba joins rather than Iuchar'])
    expect(at('Steel Axe', 'kit-later')).toContain('Ch.6 Carried by Iuchar or Iucharba on joining, whichever joins')
    expect(Object.values(FE4_ITEM_SOURCES).flat().filter((s) => /^Carried by Iuchar(ba)? on joining$/.test(s.text))).toEqual([])
    // Chulainn joins from Chapter 2's arena: his own items count from the next chapter.
    expect(at('Iron Blade', 'kit-later')).toContain('Ch.2 Carried by Chulainn on joining')
  })

  it("counts a recruit's own items and a talk's or an event's gift from the next chapter", () => {
    // Deirdre joins when Sigurd reaches her in Chapter 1; Jamke when Deirdre talks to him; Quan, Ethlyn and Finn on the Prologue's turn 3.
    expect(at('Aura', 'kit-later')).toEqual(['Ch.1 Carried by Deirdre on joining'])
    expect(at('Killer Bow', 'kit-later')).toEqual(['Ch.1 Carried by Jamke on joining'])
    expect(at('Steel Lance', 'kit-later')).toEqual(['Prologue Carried by Quan on joining'])
    expect(Object.values(FE4_ITEM_SOURCES).flat().filter((x) => x.kind === 'talk' || x.kind === 'event' || x.kind === 'kit').every(
      (x) => x.kind === 'kit' || x.mapId === 'fe4-final')).toBe(true)
    // A block's gift: Chapter 9's Berserk Staff, once Galatia is seized and Charlot has spoken to Hannibal (trigger 0x0C: Charlot stops
    // next to him), and a gift that depends on a flag says which (Chapter 6's scene 0x1EA: Julia's Aura before Isaach falls, Nosferatu after).
    // The talk is trigger 0x16, which Coirpre or his substitute Charlot answers.
    expect(at('Berserk Staff', 'event-later')).toEqual(['Ch.9 Given to Charlot after you seize Galatia and Coirpre or Charlot talks to Hannibal and Charlot stops next to Hannibal'])
    expect(at('Aura', 'talk-later')).toEqual(['Ch.6 Julia talks to Seliph, before you seize Isaach'])
    expect(at('Nosferatu', 'talk-later')).toEqual(['Ch.6 Julia talks to Seliph, after you seize Isaach'])
  })

  it('reads the drops of armies that arrive hostile or turn on you, and none from a foe that leaves before anyone can reach it', () => {
    expect(at('Sleep Staff', 'drop-later')).toEqual(['Ch.2 Dropped by Clement, arriving mid-chapter'])
    expect(at('Silver Blade', 'drop-later')).toEqual(['Ch.3 Dropped by Chagall, arriving mid-chapter'])
    expect(at('Ridersbane', 'drop-later')).toContain('Ch.7 Dropped by Bramsel, arriving mid-chapter')
    // The Prologue's Gandolf leaves on turn 1's enemy phase, some 40 tiles from your army: his Skill Ring is his Chapter 1 drop.
    expect([...at('Skill Ring', 'drop'), ...at('Skill Ring', 'drop-later')]).toEqual(['Ch.1 Dropped by Munnir, arriving mid-chapter', 'Ch.7 Dropped by Javarro, arriving mid-chapter'])
  })

  it("marks the weapons no copy exists of as foe-only, with every foe carrying them, and says a foe's weapon nowhere else", () => {
    // The 140 copies the game tracks ($83:F489) cover every weapon type but these eleven; Steal takes only gold ($84:EAD9).
    expect(FE4_LISTED.filter((w) => w.foeOnly).map((w) => w.name)).toEqual([
      'Gungnir', 'Helswath', 'Valflame', 'Meteor', 'Mjölnir', 'Bolting', 'Blizzard', 'Jörmungandr', 'Fenrir', 'Hel', 'Loptous',
    ])
    // An army that comes hostile and turns friendly later still carries its weapons as foes (the Final Chapter's Arion, before Altena's
    // talk; Chapter 5's Fire Mages, before they turn neutral).
    expect(at('Gungnir', 'foe-later')).toEqual([
      'Ch.5 Carried by Travant, a foe, arriving mid-chapter',
      'Ch.9 Carried by Arion, a foe, arriving mid-chapter',
      'Final Carried by Arion, a foe, arriving mid-chapter',
    ])
    expect(at('Meteor', 'foe-later')).toContain('Ch.5 Carried by a foe Fire Mage, arriving mid-chapter')
    expect(at('Blizzard', 'foe')).toEqual(['Ch.4 Carried by a foe Mage Fighter', 'Ch.4 Carried by a foe Wind Mage'])
    for (const [item, list] of Object.entries(FE4_ITEM_SOURCES)) {
      if (list.some((x) => !x.kind.startsWith('foe'))) expect(list.filter((x) => x.kind.startsWith('foe')), item).toEqual([])
    }
  })

  it("names a child and its substitute in the talks either can have, and gives Julia her Lightning in the Final Chapter", () => {
    const texts = (item: string) => FE4_ITEM_SOURCES[item].map((s) => s.text)
    // Triggers 0x15 and 0x16 take a child and its substitute as one ($86:8864, $86:9C95).
    expect(texts('Balmung')).toContain('Shannan talks to Patty or Daisy')
    expect(texts('Brave Sword')).toContain('Patty or Daisy talks to Seliph')
    // Scene 0x195 calls $86:C6A2: instance 94 to Julia if she has no weapon she can attack with.
    expect(FE4_ITEM_SOURCES.Lightning).toContainEqual({
      mapId: 'fe4-final', kind: 'event',
      text: 'Given to Julia at the start of the enemy phase after you seize Friege, if she has no weapon she can attack with',
    })
  })
})
