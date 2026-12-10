import { storyOrder } from '../../logic/spoiler'
import type { MapSet } from '../maps/mapSet'
import type { ChapterMap } from '../maps/types'
import { FE17_MAPS } from './fe17Maps'
import { FE17_OPENS } from './fe17Opens'
import { FE17_MOVE_CLASSES, FE17_MOVE_CLASS_EXAMPLES } from './fe17Terrain'

const STORY_MAPS = FE17_MAPS.filter((m) => m.route === 'Story')
/** A paralogue says what opens it, at the top of its page (the user's call, 2026-12-05): the chapter before the one FE17_OPENS names. */
function withOpens(m: ChapterMap): ChapterMap {
  const at = m.route === 'Paralogue' ? STORY_MAPS.findIndex((s) => s.id === FE17_OPENS[m.id]) : -1
  if (at < 1) return m
  const before = STORY_MAPS[at - 1]
  return { ...m, opens: `Opens on the world map once ${before.chapter === 0 ? 'the Prologue' : `Chapter ${before.chapter}`} is cleared.` }
}
const MAPS = FE17_MAPS.map(withOpens)
const PARALOGUES = MAPS.filter((m) => m.route === 'Paralogue')
const XENOLOGUE = FE17_MAPS.filter((m) => m.route === 'Fell Xenologue')
/** The Tempest Trials' maps, a map per line-up (a dropdown of their own: the user's call; the Relay Trials are left out). */
const TRIALS = FE17_MAPS.filter((m) => m.route === 'Challenge')
/** Each location's skirmish (a dropdown of their own: the user's call), the main story's and Fell Xenologue's. */
const SKIRMISHES = FE17_MAPS.filter((m) => m.route === 'Skirmish')
const xenologueSkirmish = (m: ChapterMap) => XENOLOGUE.some((x) => x.id === m.skirmishOf)

/** "Prologue", "Chapter 4", "Paralogue", "Fell Xenologue 1": the game's own headings. */
const name = (m: ChapterMap) => m.heading ?? m.title
const short = (m: ChapterMap) =>
  m.route === 'Paralogue' ? m.title : m.route === 'Fell Xenologue' ? `FX ${m.chapter}` : m.chapter === 0 ? 'Prologue' : `Ch.${m.chapter}`

/** Engage as it's played: the Prologue, then Chapters 1-26. A paralogue opens on the world map once the chapter it names is cleared,
 * so it's played before the next chapter's battle; Fell Xenologue opens with the Somniel's Ancient Well (fe17Opens.ts). */
export const FE17_STORY = {
  ...storyOrder(STORY_MAPS, { name, short }),
  opensAt: (id: string) => {
    const at = FE17_OPENS[id]
    return at ? STORY_MAPS.findIndex((m) => m.id === at) : Infinity
  },
}

/** Every map, for naming where a weapon turns up (a paralogue's or Fell Xenologue's too). */
export const FE17_ALL = storyOrder([...STORY_MAPS, ...PARALOGUES, ...XENOLOGUE], { name, short })

/** The stories the bar selects: the main story, and Fell Xenologue, a story of its own (the user's call). */
const STORIES = ['Main story', 'Fell Xenologue'] as const
const label = (m: ChapterMap) => (m.route === 'Story' && m.chapter === 0 ? `Prologue: ${m.title}` : `${name(m)}: ${m.title}`)

/** Engage on the map page: the main story's chapters and its paralogues (the Divine Paralogues with them), or Fell Xenologue's, on its
 * three difficulties. */
export const FE17_MAP_SET: MapSet = {
  maps: MAPS,
  routes: {
    list: STORIES,
    maps: (r) => (r === 'Fell Xenologue' ? XENOLOGUE : STORY_MAPS),
    side: (r) => (r === 'Fell Xenologue' ? [] : PARALOGUES),
    of: (m) => (m.route === 'Fell Xenologue' ? 'Fell Xenologue' : 'Main story'),
    sideLabel: 'Paralogues',
    third: { label: 'Tempest Trials', maps: (r) => (r === 'Fell Xenologue' ? [] : TRIALS) },
    fourth: {
      label: 'Skirmishes',
      maps: (r) => SKIRMISHES.filter((m) => xenologueSkirmish(m) === (r === 'Fell Xenologue')),
    },
  },
  // Off until its switch is ticked (the user's call, 2026-11-26); shown, it opens all at once with the Ancient Well after Chapter 6.
  // The Expansion Pass (paid DLC), off until ticked (the user's call, 2026-11-26: any DLC is): Fell Xenologue and the Divine
  // Paralogues.
  sideStory: { game: 'fe17', route: 'Fell Xenologue', label: 'Show the Expansion Pass', also: (m) => m.heading === 'Divine Paralogue' },
  difficulties: (['Normal', 'Hard', 'Maddening'] as const).map((value) => ({ value, label: value })),
  moveClasses: FE17_MOVE_CLASSES,
  moveClassExamples: FE17_MOVE_CLASS_EXAMPLES,
  lord: 'Alear',
  // Terrain heals and hurts by HP (App.MapSequenceTurnBeginEffect: the heal tile's 10 is 10 HP).
  healInHp: true,
  story: FE17_STORY,
  chapterLabel: label,
  mapLabel: label,
}
