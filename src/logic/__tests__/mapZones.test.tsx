/**
 * How the map page draws its zones and the ground under its effects (the user's notes of 2026-12-25): objectives of one kind side by
 * side are one zone, fenced round its outside with no line inside it; an effect laid over a tile stands on the floor round it, never on
 * a building beside it; a gate three doors deep has its doors running on between its top and bottom.
 */
import { renderToStaticMarkup } from 'react-dom/server'
import { describe, expect, it } from 'vitest'
import { MapGrid } from '../../components/MapViewer'
import { SpriteG } from '../../icons/PixelSprite'
import { RAMPART_GATE } from '../../icons/sprites'
import { FE10_MAPS } from '../../data/fe10/fe10Maps'
import { FE17_MAPS } from '../../data/fe17/fe17Maps'
import type { ChapterMap } from '../../data/maps/types'
import { applyChanges } from '../maps'

const CELL = 10
const GUTTER = 7

const draw = (map: ChapterMap) =>
  renderToStaticMarkup(
    <MapGrid map={map} difficulty="Normal" selected={null} radius={new Set()} potsBroken={false} previewing={new Set()} arrivals={[]}
      triggers={[]} onSelect={() => {}} />,
  )

/** The lines drawn in a colour, as [x1, y1, x2, y2]. */
const lines = (svg: string, colour: string) =>
  [...svg.matchAll(/<line x1="([\d.]+)" y1="([\d.]+)" x2="([\d.]+)" y2="([\d.]+)" stroke="([^"]+)"/g)]
    .filter((m) => m[5] === colour)
    .map((m) => m.slice(1, 5).map(Number))

describe('zones', () => {
  it("draws Radiant Dawn's Part 3 Ch.13's two defend areas as one zone, no line between them", () => {
    const map = FE10_MAPS.find((m) => m.id === 'fe10-3-13')!
    expect(map.objectives.filter((o) => o.type === 'defend')).toHaveLength(2)
    const blue = lines(draw(map), '#38bdf8')
    // The side between rows 21 and 22: inside the zone over the lower area's columns (9 to 15), its edge elsewhere.
    const y = (map.height - 21) * CELL
    const along = (x: number) => blue.some(([x1, y1, x2, y2]) => y1 === y && y2 === y && x1 === GUTTER + (x - 1) * CELL && x2 === x1 + CELL)
    for (let x = 9; x <= 15; x++) expect(along(x), `column ${x}`).toBe(false)
    for (const x of [1, 8, 16, 23]) expect(along(x), `column ${x}`).toBe(true)
  })
})

describe('the ground under an effect', () => {
  it("stands Engage's miasma on the floor round it, not on a building beside it (Chapter 15's (22, 14))", () => {
    const base = FE17_MAPS.find((m) => m.id === 'fe17-m015')!
    const map = applyChanges(base, new Set(['fe17-m015-open-21-16']))
    const svg = draw(map)
    const fill = ([x, y]: [number, number]) =>
      svg.match(new RegExp(`<rect x="${GUTTER + (x - 1) * CELL}" y="${(map.height - y) * CELL}" width="${CELL}" height="${CELL}" fill="([^"]+)"`))?.[1]
    expect(fill([22, 14])).toBeDefined()
    expect(fill([22, 14])).toBe(fill([23, 14]))
  })
})

describe('gates', () => {
  it("draws the middle of Engage's Chapter 25's doors three deep as the gate's doors running on, not a lone door", () => {
    const map = FE17_MAPS.find((m) => m.id === 'fe17-m025')!
    const svg = draw(map)
    const piece = (sprite: keyof typeof RAMPART_GATE, [x, y]: [number, number]) =>
      svg.includes(renderToStaticMarkup(<SpriteG sprite={RAMPART_GATE[sprite]} x={GUTTER + (x - 1) * CELL} y={(map.height - y) * CELL} />))
    for (const x of [9, 19]) {
      expect([piece('top', [x, 19]), piece('deep', [x, 18]), piece('bottom', [x, 17])], `column ${x}`).toEqual([true, true, true])
    }
  })
})
