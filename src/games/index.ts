import type { ComponentType } from 'react'
import type { StoryFork, StoryOrder } from '../data/maps/mapSet'
import type { Difficulty } from '../data/maps/types'
import type { TriangleRules } from '../logic/triangle'
import type { HitSystem } from '../logic/trueHit'

/** What the game picker and the true hit page need: small, so it's in the app from the start. */
export interface GameInfo {
  id: string
  /** Its number in the series (Fates is the 14th): the picker's order and the number it's listed with. */
  number: number
  /** As the picker lists it: the game's name without "Fire Emblem" (the user's call, 2026-11-26). */
  title: string
  /** Short form for tight spots. */
  short: string
  /** Missing while the game's hit system hasn't been checked in its own code yet. */
  hitSystem?: HitSystem
  /** Where the game's code bends its roll for a skill, as the true hit page says it. */
  hitNote?: string
}

/** A game's screens and data. These are big, so each game's are their own file, loaded when the game is first picked. */
export interface GameParts {
  weapons?: ComponentType
  /** The Items tab: every non-weapon item the player can come across (the user's call, 2026-12-06). Absent until a game's items are
   * read, so it has no tab. */
  items?: ComponentType
  maps?: ComponentType
  /** How supports boost units, and how the boosts add up. `null`: the game has nothing like supports, so the tab is left out. */
  supports?: ComponentType | null
  /** Three Houses' battalions and their gambits: a tab of its own. Absent for every other game, which has no tab for it. */
  battalions?: ComponentType
  /** The weapon triangle: who beats whom, what it's worth, its special rules, and leadership where the game has it. `null`: the game
   * has no triangle (Mystery of the Emblem), so the tab is left out. */
  triangle?: TriangleRules | null
  /** The chapters in the order they're played, for the spoiler block. A game without it can't use the block yet. */
  story?: StoryOrder
  /** For a game whose story splits (Fates' routes): the chapters before the split and one story per route. */
  fork?: StoryFork
  /** What opens once the story is cleared ('The trial maps'), said when the block reaches the last chapter. */
  afterStory?: string
  /** How many weapons turn up for the first time in a chapter (a map id) on a difficulty, so the block can say what "Proceed"
   * opened. */
  newWeapons?: (mapId: string, route?: string, difficulty?: Difficulty) => number
  /** The difficulties the bar offers, as the player picks them (labels) and as the data names them (values): every page shows the
   * picked one's data. A game with one or none has no choice. */
  difficulties?: { value: Difficulty; label: string }[]
}

/** The difficulty a game opens on: the one called Normal (or a bundle naming it, "Easy / Normal"), else its first. */
export function defaultDifficulty(options: { value: Difficulty; label: string }[]): Difficulty {
  return (options.find((d) => d.label.split(' / ').includes('Normal')) ?? options[0])?.value ?? 'Normal'
}

/**
 * Every game the app covers, in the series' order (the order they came out). Picking one shows all of that game's tools together; a game whose weapons or maps aren't in
 * yet shows that tab as coming soon. Adding a game is one entry here plus its own file in this folder (`load` imports it),
 * its data and its screens. The build precaches every file, so each game works offline without being opened first.
 */
export interface Game extends GameInfo {
  load: () => Promise<GameParts>
}

export const GAMES: Game[] = [
  {
    id: 'fe1',
    number: 1,
    title: 'Shadow Dragon & the Blade of Light',
    short: 'Blade of Light',
    hitSystem: '1rn-byte-fifths',
    load: () => import('./fe1').then((m) => m.default),
  },
  {
    id: 'fe2',
    number: 2,
    title: 'Gaiden',
    short: 'Gaiden',
    hitSystem: '1rn-byte-below',
    load: () => import('./fe2').then((m) => m.default),
  },
  {
    id: 'fe3',
    number: 3,
    title: 'Mystery of the Emblem',
    short: 'Mystery of the Emblem',
    hitSystem: '1rn-byte',
    load: () => import('./fe3').then((m) => m.default),
  },
  {
    id: 'fe4',
    number: 4,
    title: 'Genealogy of the Holy War',
    short: 'Genealogy of the Holy War',
    hitSystem: '1rn',
    // Miracle's avoid is added in the roll ($84:E575-E5B2) but not to the displayed hit ($84:DA53); Luna and Sol skip the roll ($84:E564).
    hitNote:
      "Two skills bend it: a defender's Miracle adds its avoid in the roll but not to the hit shown, so the shown hit is higher than the real one, and a Luna or Sol always hits.",
    load: () => import('./fe4').then((m) => m.default),
  },
  {
    id: 'fe5',
    number: 5,
    title: 'Thracia 776',
    short: 'Thracia 776',
    hitSystem: '1rn',
    // The hit is held between 1 and 99 ($83:D42C), as the forecast shows it ($80:D72D); a Luna that activates sets the strike's hit to
    // 100 ($83:D843), and so does a Sol, which activates only with a weapon of no other effect or one that drains HP ($83:D86A).
    hitNote:
      'Every hit is held between 1 and 99, the one the forecast shows too, so it never shows 0 or 100. A Luna that activates always hits, and so does a Sol (which activates only with a weapon of no other effect, or one that drains HP).',
    load: () => import('./fe5').then((m) => m.default),
  },
  {
    id: 'fe6',
    number: 6,
    title: 'The Binding Blade',
    short: 'The Binding Blade',
    hitSystem: '2rn-fe6',
    load: () => import('./fe6').then((m) => m.default),
  },
  {
    id: 'fe7',
    number: 7,
    title: 'The Blazing Blade',
    short: 'The Blazing Blade',
    hitSystem: '2rn',
    load: () => import('./fe7').then((m) => m.default),
  },
  {
    id: 'fe8',
    number: 8,
    title: 'The Sacred Stones',
    short: 'The Sacred Stones',
    hitSystem: '2rn',
    load: () => import('./fe8').then((m) => m.default),
  },
  {
    id: 'fe9',
    number: 9,
    title: 'Path of Radiance',
    short: 'Path of Radiance',
    hitSystem: '2rn',
    load: () => import('./fe9').then((m) => m.default),
  },
  {
    id: 'fe10',
    number: 10,
    title: 'Radiant Dawn',
    short: 'Radiant Dawn',
    hitSystem: '2rn',
    load: () => import('./fe10').then((m) => m.default),
  },
  {
    id: 'fe11',
    number: 11,
    title: 'Shadow Dragon',
    short: 'Shadow Dragon',
    hitSystem: '2rn',
    load: () => import('./fe11').then((m) => m.default),
  },
  {
    id: 'fe12',
    number: 12,
    title: 'New Mystery of the Emblem',
    short: 'New Mystery',
    hitSystem: '2rn',
    load: () => import('./fe12').then((m) => m.default),
  },
  {
    id: 'fe13',
    number: 13,
    title: 'Awakening',
    short: 'Awakening',
    hitSystem: '2rn',
    load: () => import('./fe13').then((m) => m.default),
  },
  {
    id: 'fates',
    number: 14,
    title: 'Fates',
    short: 'Fates',
    hitSystem: 'hybrid-fates',
    load: () => import('./fates').then((m) => m.default),
  },
  {
    id: 'fe15',
    number: 15,
    title: 'Shadows of Valentia',
    short: 'Shadows of Valentia',
    hitSystem: 'hybrid-fates',
    load: () => import('./fe15').then((m) => m.default),
  },
  {
    id: 'fe16',
    number: 16,
    title: 'Three Houses',
    short: 'Three Houses',
    hitSystem: '2rn-mod100',
    load: () => import('./fe16').then((m) => m.default),
  },
  {
    id: 'fe17',
    number: 17,
    title: 'Engage',
    short: 'Engage',
    hitSystem: 'hybrid-fates',
    load: () => import('./fe17').then((m) => m.default),
  },
]

/** A mainline game the app doesn't have yet, listed in its place in the picker and on the home screen so the gap shows. */
export interface MissingGame {
  number?: number
  title: string
  why: string
}

/** The mainline games not in the app: Fortune's Weave, too new for solid data (CLAUDE.md). */
export const MISSING_GAMES: MissingGame[] = [
  { title: "Fortune's Weave", why: 'not in the app yet' },
]

/** As the picker lists a game: its number, then its title. */
export function gameLabel(game: { number?: number; title: string }): string {
  return game.number ? `${game.number}. ${game.title}` : game.title
}

export type PickerEntry = { game: Game; missing?: undefined } | { game?: undefined; missing: MissingGame }

/** The picker's list: every game and every missing one, in the series' order (one without a number last). */
export function pickerList(): PickerEntry[] {
  const n = (e: PickerEntry) => (e.game ? e.game.number : e.missing.number) ?? Infinity
  return [...GAMES.map((game): PickerEntry => ({ game })), ...MISSING_GAMES.map((missing): PickerEntry => ({ missing }))].sort(
    (a, b) => n(a) - n(b),
  )
}
