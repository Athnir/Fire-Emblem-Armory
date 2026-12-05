import type { ForkChoice, StoryFork, StoryOrder } from '../data/maps/mapSet'
import type { ChapterMap } from '../data/maps/types'

/**
 * The spoiler block: with it on, a game opens at its first chapter and "Proceed" reveals the next one, so nothing
 * from a chapter you haven't reached shows up (a weapon you won't get for ten chapters, a map, a shop).
 */
export interface Reach {
  /** Whether the block is on for the game being shown. */
  on: boolean
  /** The index in the game's story of the chapter you're on (Infinity with the block off). */
  at: number
  /** Whether a map has been reached. A side map outside the story (the trial maps) counts once the story is cleared. */
  has: (mapId: string) => boolean
  /** Whether this map is the chapter you're on. The weapon list shows what that chapter gives, not what came before. */
  here: (mapId: string) => boolean
  /** The map of the chapter you're on. */
  now?: string
  /** The game's story as the block is walking it (the chosen route's, for a game that splits). */
  story?: StoryOrder
  /** The route chosen at the split, for a game that has one. */
  route?: string
}

/** No block: everything counts as reached. */
export const SEES_ALL: Reach = { on: false, at: Infinity, has: () => true, here: () => true }

export function reachOf(story: StoryOrder, at: number, route?: string): Reach {
  const index = new Map(story.maps.map((m, i) => [m.id, i]))
  const last = story.maps.length - 1
  const opens = (id: string) => (story.opensAt ? story.opensAt(id) <= at : at >= last)
  return {
    on: true,
    at,
    has: (id) => (index.has(id) ? index.get(id)! <= at : opens(id)),
    here: (id) => index.get(id) === at,
    now: story.maps[at]?.id,
    story,
    route,
  }
}

/**
 * The chapter (an index in the story) a source of an item turns up in: its map's own chapter, or the chapter after that for a foe
 * who arrives mid-chapter (what they carried is known once that chapter is over). A side map counts from the chapter that opens
 * it, what arrives on it too: it's played before that chapter, so what it hands over is yours there (and a side map that opens with
 * the story's last chapter still shows what it gives). Infinity when the story never reaches it.
 */
/** Whether a source line holds on the story being walked: a line that needs the story to have come through one of some maps
 * (`via`: Yoder's route weapon in The Binding Blade's shared Chapter 21) holds only where one of them is in it. */
export function onStory(story: StoryOrder, via?: string[]): boolean {
  return !via || via.some((id) => story.maps.some((m) => m.id === id))
}

export function turnsUpAt(story: StoryOrder, mapId: string, arrives?: boolean): number {
  const own = story.maps.findIndex((m) => m.id === mapId)
  // Outside the story: the chapter that opens it, or, with no `opensAt`, the story's last chapter (as `reachOf` opens it).
  if (own < 0) return story.opensAt ? story.opensAt(mapId) : story.maps.length - 1
  return arrives ? own + 1 : own
}

/** A game's story from its main chapters, naming each one the way the game numbers it. */
export function storyOrder(
  maps: ChapterMap[],
  words: Pick<StoryOrder, 'name' | 'short' | 'part'>,
): StoryOrder {
  const plain = maps.map(words.name)
  const shared = new Map<string, number>()
  for (const n of plain) shared.set(n, (shared.get(n) ?? 0) + 1)
  const placed = new Map<string, number>()
  const names = new Map(
    maps.map((m, i) => {
      const n = plain[i]
      if (shared.get(n) === 1) return [m.id, n] as const
      const k = (placed.get(n) ?? 0) + 1
      placed.set(n, k)
      return [m.id, `${n} (part ${k})`] as const
    }),
  )
  return { maps, ...words, name: (m) => names.get(m.id) ?? words.name(m) }
}

/**
 * Where a route (the choice ids made so far, joined by '/') leads through a game's splits: the story it opens, the choices made
 * (each with the split it was made at), and the split waiting at the end of that story, if any. An id that isn't a choice of
 * its split ends the walk there.
 */
export function walkFork(
  fork: StoryFork,
  route?: string,
): { story: StoryOrder; chosen: { fork: StoryFork; choice: ForkChoice }[]; pending?: StoryFork } {
  let story = fork.before
  let pending: StoryFork | undefined = fork
  const chosen: { fork: StoryFork; choice: ForkChoice }[] = []
  for (const id of (route ?? '').split('/').filter(Boolean)) {
    const choice: ForkChoice | undefined = pending?.choices.find((c) => c.id === id)
    if (!pending || !choice) break
    chosen.push({ fork: pending, choice })
    story = choice.story
    pending = choice.fork
  }
  return { story, chosen, pending }
}
