import { storyOrder } from '../../logic/spoiler'
import { ALL_MAPS } from './index'
import { castleAfter, paralogueOpensAfter } from './paralogueOpens'
import type { StoryFork, StoryOrder } from './mapSet'
import type { ChapterMap } from './types'

export { paralogueOpensAfter }

/**
 * Fates as the spoiler block walks it: the five chapters everyone plays, then Birthright, Conquest or Revelation (each
 * route's chapters from 6). The block asks which route you're on after Chapter 5.
 */
const SHARED = ALL_MAPS.filter((m) => m.route === 'Shared')
const ROUTES = ['Birthright', 'Conquest', 'Revelation'] as const

/** The chapter whose completion opens the Dragon's Gate, which holds the DLC maps (Serenes Forest, "Downloadable Content"). */
export const DLC_OPENS_AFTER = 6

const words = {
  name: (m: ChapterMap) => (m.chapter === 0 ? 'Prologue' : m.id.endsWith('-endgame') ? 'Endgame' : `Chapter ${m.chapter}`),
  short: (m: ChapterMap) => (m.chapter === 0 ? 'Prologue' : m.id.endsWith('-endgame') ? 'Endgame' : `Ch.${m.chapter}`),
}

/** The index of the first chapter after `chapter` is completed, or the last chapter if the story ends before. */
function after(maps: ChapterMap[], chapter: number): number {
  const i = maps.findIndex((m) => m.chapter > chapter)
  return i < 0 ? maps.length - 1 : i
}

function storyFor(route: (typeof ROUTES)[number]): StoryOrder {
  const maps = [...SHARED, ...ALL_MAPS.filter((m) => m.route === route)]
  const byId = new Map(ALL_MAPS.map((m) => [m.id, m]))
  return {
    ...storyOrder(maps, words),
    // The DLC and the paralogues this route can reach open by chapter; every other route's maps never do.
    opensAt: (id) => {
      const m = byId.get(id)
      if (m?.route === 'DLC') return after(maps, DLC_OPENS_AFTER)
      if (m?.route === 'Paralogue' && m.availableIn?.some((r) => r === route)) return after(maps, paralogueOpensAfter(m.chapter, route))
      // A chapter's challenge can be scouted at the castle visit after that chapter (the castle's world map: the first visit comes
      // before Chapter 7, so the shared chapters' open there; Revelation 16's after 17); a paralogue's as soon as the paralogue opens.
      if (m?.route === 'Challenge' && m.availableIn?.some((r) => r === route)) {
        const base = byId.get(m.challengeOf!)!
        return after(maps, base.route === 'Paralogue' ? paralogueOpensAfter(base.chapter, route) : castleAfter(base.chapter, route))
      }
      return Infinity
    },
  }
}

export const FATES_FORK: StoryFork = {
  before: { ...storyOrder(SHARED, words), opensAt: () => Infinity },
  choices: ROUTES.map((r) => ({ id: r, label: r, story: storyFor(r) })),
}
