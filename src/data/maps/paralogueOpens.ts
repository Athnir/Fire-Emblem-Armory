import { CASTLE_FROM, FATES_JOINS, NO_CASTLE_AFTER, PARALOGUE_AFTER, PARALOGUE_PARENT } from './fatesJoins'

/**
 * Jakob joins in Chapter 6 for a female Corrin but only after Chapter 15 for a male one (the game's castle_join.bin puts him and
 * Felicia in the castle from Chapter 15 on every route), which only the player knows: his
 * son Dwyer's paralogue is held to the later date so it can't show early.
 */
const JOINS_LATE: Record<string, number> = { Jakob: 15 }
/** The chapter he joins a female Corrin's army in. */
const JOINS_EARLY: Record<string, number> = { Jakob: 6 }

/** The first chapter from `chapter` with a My Castle visit after it: the castle first comes before Chapter 7 (`CASTLE_FROM`), so
 * nothing opens there before Chapter 6 is cleared, and Revelation 16 goes straight on into 17 (its ending skips the castle), so what
 * opens there opens after 17. */
export function castleAfter(chapter: number, route: string): number {
  let n = Math.max(chapter, (CASTLE_FROM[route] ?? 1) - 1)
  while (NO_CASTLE_AFTER[route]?.includes(n)) n++
  return n
}

/**
 * The chapter whose completion opens a paralogue on a route, as the program checks it (0x3d2e6c): the chapter its record says to
 * clear first (Chapter 7; Birthright 15 for Paralogue 6) and, for a child's, the chapter its fixed parent joins your army for
 * good (the other parent is whoever you marry), whichever is later, at the next My Castle visit. Soleil's father Laslow joins in
 * Conquest 12, so hers opens in 13; Shigure follows his mother Azura, not his father; Corrin, Kana's parent, is always there.
 */
export function paralogueOpensAfter(paralogue: number, route: string): number {
  const parent = PARALOGUE_PARENT[paralogue]
  const joins = !parent || parent === 'Corrin' ? 0 : (JOINS_LATE[parent] ?? FATES_JOINS[route]?.[parent] ?? 0)
  return castleAfter(Math.max(PARALOGUE_AFTER[paralogue][route], joins), route)
}

/** What opens a paralogue, said at the top of its page (the user's call, 2026-12-05): the chapter after which My Castle opens it on
 * each route that reaches it, and a child's fixed parent, who must be in your army and married. */
export function paralogueOpensText(paralogue: number, routes: string[]): string {
  const at = new Map<number, string[]>()
  for (const r of routes) {
    const c = paralogueOpensAfter(paralogue, r)
    at.set(c, [...(at.get(c) ?? []), r])
  }
  const list = [...at.entries()].map(([c, rs]) => `Chapter ${c} on ${rs.join(' and ')}`)
  const when = at.size === 1 ? `Chapter ${[...at.keys()][0]}` : `${list.slice(0, -1).join(', ')} or ${list[list.length - 1]}`
  const parent = PARALOGUE_PARENT[paralogue]
  const needs = !parent ? '' : parent === 'Corrin' ? ', once Corrin is married' : `, once ${parent} is in your army and married`
  // Jakob joins a female Corrin's army in Chapter 6, a male one's only after 15 (JOINS_LATE): the earlier date for her.
  const late = parent ? JOINS_LATE[parent] : undefined
  const early = late ? castleAfter(Math.max(...routes.map((r) => Math.max(PARALOGUE_AFTER[paralogue][r], JOINS_EARLY[parent!] ?? 0))), routes[0]) : 0
  const female = late && early < late ? ` (with a female Corrin, Chapter ${early}: ${parent} joins her army in Chapter ${JOINS_EARLY[parent!]})` : ''
  return `Opens at the My Castle visit after ${when}${female}${needs}.`
}
