import { createElement } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { describe, expect, it } from 'vitest'
import { MapGrid } from '../../components/MapViewer'
import { FE5_ITEMS } from '../../data/fe5/fe5Items'
import { FE5_ITEM_SOURCES } from '../../data/fe5/fe5ItemSources'
import { FE5_LISTED } from '../../data/fe5/fe5Listed'
import { FE5_MAPS } from '../../data/fe5/fe5Maps'
import { FE5_FORK, FE5_MAP_SET, FE5_STORY } from '../../data/fe5/fe5MapSet'
import { FE5_SUPPORTS } from '../../data/fe5/fe5Supports'
import { FE5_MOVE_CLASSES, FE5_TERRAIN } from '../../data/fe5/fe5Terrain'
import { FE5_TRIANGLE } from '../../data/fe5/fe5Triangle'
import { FE5_WEAPONS } from '../../data/fe5/fe5Weapons'
import type { ChapterMap } from '../../data/maps/types'
import { rowCodes, terrainAt } from '../maps'
import { turnsUpAt, walkFork } from '../spoiler'

const map = (id: string) => FE5_MAPS.find((m) => m.id === id)!
const allUnits = (m: ChapterMap) => [...m.units, ...(m.reinforcements ?? []).flatMap((g) => g.units)]
const foes = (m: ChapterMap) => m.units.filter((u) => u.type !== 'ally').length

describe("Thracia 776's maps", () => {
  it('has every chapter, each grid its own size', () => {
    expect(FE5_MAPS).toHaveLength(35)
    for (const m of FE5_MAPS) {
      expect(m.grid.length, m.id).toBe(m.height)
      for (const row of m.grid) expect(row.length, m.id).toBe(m.width * 2)
    }
    // The stored map keeps a column and a row the cursor never reaches ($83:BDD8): Chapter 1 is stored 23 x 21.
    expect([map('fe5-1').width, map('fe5-1').height]).toEqual([22, 20])
  })

  it("gives every tile a terrain from the game's table, with a cost for every movement type", () => {
    for (const code of new Set(FE5_MAPS.flatMap((m) => m.grid.flatMap(rowCodes)))) {
      const info = FE5_TERRAIN[code]
      expect(info, code).toBeDefined()
      for (const mc of FE5_MOVE_CLASSES) expect(mc in info!.move, `${code} ${mc}`).toBe(true)
    }
    // Indoors, mounted units and fliers have to dismount; forts, gates and thrones heal a flat 5 HP.
    expect(FE5_TERRAIN.tn!.move).toMatchObject({ Mounted: null, Fliers: null, Infantry: 1 })
    expect(FE5_TERRAIN.bb!.note).toContain('5 HP')
  })

  it('places every unit inside its map', () => {
    for (const m of FE5_MAPS) {
      for (const u of allUnits(m)) {
        const [x, y] = u.tile
        expect(x >= 1 && x <= m.width && y >= 1 && y <= m.height, `${m.id} ${u.name} ${u.tile}`).toBe(true)
      }
    }
  })

  it('starts each chapter with the enemies the Fire Emblem Wiki counts', () => {
    // Each chapter page's "enemy" figure, reinforcements left out.
    const wiki: Record<string, number> = {
      'fe5-1': 15, 'fe5-2': 12, 'fe5-2x': 16, 'fe5-3': 19, 'fe5-4': 18, 'fe5-4x': 28, 'fe5-5': 40,
      // The opening loads Raydrik, Tolman's squad of 17, six Lance Armors and two Soldiers: 26. The wiki's roster names the same
      // classes and gives 25, without saying which unit it leaves out.
      'fe5-6': 26,
      'fe5-7': 20,
      // Marty, out of your army since Chapter 3, is put back on the map as an enemy (the wiki counts him).
      'fe5-8': 12,
      'fe5-8x': 39, 'fe5-9': 31, 'fe5-10': 30, 'fe5-11': 28, 'fe5-11x': 36, 'fe5-12': 27, 'fe5-12x': 17,
      // The prep group holds 39 of Friege's units (Paulus, loaded after it, leaves before the battle); the wiki gives 38.
      'fe5-13': 39,
      'fe5-14': 38, 'fe5-14x': 7, 'fe5-15': 20, 'fe5-16a': 40, 'fe5-17a': 38, 'fe5-16b': 21, 'fe5-17b': 40, 'fe5-18': 41,
      'fe5-19': 36, 'fe5-20': 22, 'fe5-21': 39, 'fe5-21x': 30, 'fe5-22': 46, 'fe5-23': 17, 'fe5-24': 40, 'fe5-24x': 23,
      'fe5-final': 37,
    }
    for (const m of FE5_MAPS) expect(foes(m), m.id).toBe(wiki[m.id])
  })

  it("names the defeat conditions the wiki gives: Leif, Ced in Chapter 23, and the tiles enemies mustn't reach", () => {
    expect(map('fe5-1').defeat).toBe('Leif is defeated')
    expect(map('fe5-23').defeat).toBe('Leif or Ced is defeated')
    for (const id of ['fe5-9', 'fe5-13', 'fe5-14', 'fe5-20']) expect(map(id).defeat, id).toContain('or an enemy reaches')
  })

  it('reads the objectives, recruits and the openings', () => {
    expect(map('fe5-1').objectives).toEqual([{ type: 'seize', tiles: [[17, 16]], label: 'Seize the gate with Leif' }])
    expect(map('fe5-1').units.find((u) => u.name === 'Weismann')).toMatchObject({ type: 'boss', tile: [17, 16], carries: ['Longsword'] })
    expect(map('fe5-15').objectives[0]).toMatchObject({ type: 'arrive' })
    expect(map('fe5-4').objectives[0]).toMatchObject({ type: 'escape' })
    expect(map('fe5-8').units.find((u) => u.name === 'Marty')).toMatchObject({ type: 'named', talk: 'Recruit: talk with Osian or Halvan' })
  })

  it("never shows an end scene's cast as an arrival, nor starting tiles nothing uses", () => {
    // A script that ends the chapter only stages its end scene: Chapter 4's Ishtar, Julius, Veld and Manfroy, Chapter 9's Altena (on
    // the escape point) and Chapter 2x's Safy (on the gate Leif seizes, joining at the end).
    const arriving = (id: string) => [...(map(id).reinforcements ?? []).flatMap((g) => g.units), ...(map(id).joiners ?? [])].map((u) => u.name)
    for (const name of ['Ishtar', 'Julius', 'Veld', 'Manfroy']) expect(arriving('fe5-4')).not.toContain(name)
    expect(arriving('fe5-9')).not.toContain('Altena')
    expect(arriving('fe5-2x')).not.toContain('Safy')
    expect(FE5_ITEM_SOURCES['Heal']).toContainEqual({ mapId: 'fe5-2x', kind: 'kit-later', text: 'Carried by Safy, who joins at the end of the chapter' })
    // Chapter 4 has no preparations and its opening places everyone: its starting-position list is unused (and partly off the map).
    expect(map('fe5-4').starts).toEqual([])
    for (const m of FE5_MAPS)
      for (const [x, y] of m.starts) expect(x >= 1 && x <= m.width && y >= 1 && y <= m.height, `${m.id} (${x}, ${y})`).toBe(true)
  })

  it('says when each gaiden chapter opens', () => {
    for (const id of ['fe5-2x', 'fe5-4x', 'fe5-8x', 'fe5-11x', 'fe5-12x', 'fe5-14x', 'fe5-21x', 'fe5-24x'])
      expect(map(id).notes.some((n) => n.startsWith('Opens if')), id).toBe(true)
  })

  it("gives the houses that wait on an earlier chapter's escape, each saying whose", () => {
    // Flags 0x81-0xA8 last from chapter to chapter ($8C:9B4B, cleared only by a new game, $83:FC14). Chapter 4x's escapes set one per
    // child (SetFlagByCharacterTable, $8C:A2F4, the table at $FD:8F82), and each of Chapter 6's houses tests one ($99:A8AB: Bowie's
    // for the Paragon Manual); Chapter 11x's civilians' (the table at $99:DBC9) are Chapter 12's.
    const village = (id: string, x: number, y: number) =>
      map(id).objects.find((o) => o.type === 'village' && o.tile[0] === x && o.tile[1] === y) as { reward: string; note?: string } | undefined
    expect(village('fe5-6', 2, 14)?.reward).toBe('Paragon Manual, if Bowie escaped in Chapter 4x')
    expect(village('fe5-6', 2, 8)?.reward).toBe("Od's Scroll, if Leena escaped in Chapter 4x")
    expect(village('fe5-6', 13, 11)?.reward).toBe('Master Seal, if Emily escaped in Chapter 4x')
    expect(village('fe5-6', 13, 17)?.note).toBe('Hicks joins your army if Murphy escaped in Chapter 4x. (A house.)')
    expect(map('fe5-6').joiners?.find((j) => j.name === 'Hicks')?.when).toBe(
      'When the house at (13, 17) is visited, if Murphy escaped in Chapter 4x',
    )
    expect(FE5_ITEM_SOURCES['Paragon Manual']).toEqual([{ mapId: 'fe5-6', kind: 'village', text: 'Given at a house, if Bowie escaped in Chapter 4x' }])
    expect(village('fe5-12', 24, 3)?.reward).toBe("Heim's Scroll, if Sera escaped in Chapter 11x")
    expect(village('fe5-12', 20, 18)?.reward).toBe('Silence, if Peter escaped in Chapter 11x')
    // The Magic Ring's definition itself waits on Rosa's flag ($99:DCAB); anyone else, Olwen too without it, gets the Vulnerary.
    expect(village('fe5-12', 8, 4)?.reward).toBe('Magic Ring if visited by Olwen and if Rosa escaped in Chapter 11x; otherwise: Vulnerary')
    expect(map('fe5-12').notes.some((n) => n.includes('nothing to visit'))).toBe(false)
  })

  it('says what sets off an event that waits on another, and who a talk and a capture recruit', () => {
    // Chapter 16B: only Leif's own move onto the gate Reinkoch holds brings Miranda ($99:ED8B, then $99:EDA0 on its flag).
    expect(map('fe5-16b').joiners?.find((j) => j.name === 'Miranda')?.when).toBe('As soon as Leif stops on the gate at (10, 11)')
    expect(map('fe5-14').joiners?.find((j) => j.name === 'Homer')?.when).toBe('When Nanna visits the house at (23, 24)')
    expect(map('fe5-16a').joiners?.find((j) => j.name === 'Schroff')?.when).toBe(
      'When Leif visits the house at (41, 10), if Leif visited the church at (18, 14) in Chapter 15',
    )
    // Chapter 17A: Karin's talk only sets flag 10; the end script makes Misha yours if it's set, Karin is alive and free and Misha
    // is held ($FD:C3A4, $FD:C3AF, $FD:C3BE, $FD:C402), so her items are yours from the next chapter.
    expect(map('fe5-17a').units.find((u) => u.name === 'Misha')?.talk).toBe(
      'Recruit: talk with Karin, then capture her and hold her until the chapter ends, with Karin alive and not captured (mounted, she ' +
        'counts as Con 20 for a capture until put to sleep)',
    )
    expect(FE5_ITEM_SOURCES['Wind Sword']).toContainEqual({ mapId: 'fe5-17a', kind: 'kit-later', text: 'Carried by Misha, who joins at the end of the chapter' })
    // Chapter 11x's Fred waits on his flag from Chapter 11 (144: his escape, $99:D1B6, or the end script while he's alive and free,
    // $99:D499), which 11x can't open without.
    expect(map('fe5-11x').joiners?.find((j) => j.name === 'Fred')?.when).toBe(
      'Turn 2, your phase, if Fred escaped in Chapter 11 or was alive and not captured at its end',
    )
  })

  it("times Chapter 14's arrivals by the counter its turns keep ($7E:4976, one more each enemy phase from turn 6 to 15)", () => {
    const groups = Object.fromEntries((map('fe5-14').reinforcements ?? []).map((g) => [g.label, g.when]))
    expect(groups).toEqual({
      'Group 1': 'Every enemy phase from turn 1 to 5',
      'Group 2': 'Every enemy phase from turn 1 to 5',
      'Group 3': 'Turn 9, enemy phase',
    })
    expect(map('fe5-14').joiners?.find((j) => j.name === 'McCloy')?.when).toBe("Turn 8, the other army's phase")
  })

  it('draws a visit whose event brings someone, through its own flag, as the visit it is', () => {
    const village = (id: string, x: number, y: number) =>
      map(id).objects.find((o) => o.type === 'village' && o.tile[0] === x && o.tile[1] === y) as { note?: string } | undefined
    // Chapter 14's house keeps its flag only for Nanna ($FD:9B56), which brings Homer ($FD:9A30).
    expect(village('fe5-14', 23, 24)?.note).toMatch(/^Homer joins your army if visited by Nanna\. \(A house\.\)/)
    expect(village('fe5-16a', 41, 10)?.note).toMatch(
      /^Schroff joins your army if visited by Leif and if Leif visited the church at \(18, 14\) in Chapter 15\./,
    )
    expect(village('fe5-17a', 1, 21)?.note).toBe('Sara joins your army. (A church.)')
    for (const [id, x, y] of [['fe5-14', 23, 24], ['fe5-16a', 41, 10]] as const) {
      expect(rowCodes(map(id).grid[map(id).height - y])[x - 1], id).toBe('oe')
      expect(map(id).notes.some((n) => n.includes(`the house at (${x}, ${y})`)), id).toBe(false)
    }
  })

  it("keeps a capture line where the item's other sources come later on its route or on another route only", () => {
    // The chapter the weapon page lists an item from under the spoiler block, on a route (ChapterWeapons' firstAt).
    const first = (item: string, route: string) => {
      const story = walkFork(FE5_FORK, route).story
      return story.maps[Math.min(...FE5_ITEM_SOURCES[item].map((s) => turnsUpAt(story, s.mapId, s.kind.endsWith('-later'))))]?.id
    }
    // Misha's Ridersbane, yours from the end of 17A, leaves its capture lines from Chapter 8 on; her Wind Sword leaves 16B's on route B.
    expect([first('Ridersbane', 'a'), first('Ridersbane', 'b')]).toEqual(['fe5-8', 'fe5-8'])
    expect([first('Wind Sword', 'a'), first('Wind Sword', 'b')]).toEqual(['fe5-18', 'fe5-16b'])
    // A capture line goes where another way comes as early on every route: Chapter 4's chests give a Javelin, so only Chapter 1's stays.
    expect(FE5_ITEM_SOURCES['Javelin'].filter((s) => s.kind.startsWith('foe')).map((s) => s.mapId)).toEqual(['fe5-1'])
    // A foe that joins at the chapter's end brings the copy it's captured with: counted once, as it joins (Lifis in 2x).
    expect(FE5_ITEM_SOURCES["Hoðr's Scroll"]).toEqual([
      { mapId: 'fe5-2x', kind: 'kit-later', text: 'Carried by Lifis, who joins at the end of the chapter' },
    ])
    // The other army's units, hostile to yours in 17A and 14, are captured as foes are (a mounted one once Sleep can be yours).
    expect(FE5_ITEM_SOURCES['Ridersbane']).toContainEqual({ mapId: 'fe5-17a', kind: 'foe', text: 'Carried by a Pegasus Rider of the other army: capture to take it' })
  })

  it('marks looters with the torch badge: what their movement AI goes for, and the exits they leave by after', () => {
    // Movement command 8 goes for the nearest church, village or house, and a chest for a unit with a free slot and a Chest Key, or a
    // Lockpick and Steal ($8D:9640, $8D:B88C); the raze action runs the tile's events ($8D:851D). Command 2 hands over to an AI whose
    // command 0x0F leaves by an escape point ($8D:C07E, the chapter's list at $8F:8706).
    const looters = (m: ChapterMap) =>
      [...m.units, ...(m.reinforcements ?? []).flatMap((g) => g.units), ...(m.joiners ?? [])].filter((u) => u.looter)
    for (const m of FE5_MAPS) {
      for (const u of looters(m)) {
        expect(u.note, `${m.id} ${u.name}`).toMatch(/\bgoes for the (?:nearest )?\w/i)
        for (const [x, y] of u.goesTo ?? []) expect(x >= 1 && x <= m.width && y >= 1 && y <= m.height, `${m.id} ${u.name}`).toBe(true)
      }
    }
    const brigands = map('fe5-12').units.filter((u) => u.looter)
    expect(brigands).toHaveLength(8)
    expect(brigands[0].note).toMatch(/; goes for the houses, razing what it reaches$/)
    // The villages a foe can raze name the looters on the map at the start.
    const house = map('fe5-12').objects.find((o) => o.type === 'village' && o.tile[0] === 24 && o.tile[1] === 3) as { note?: string }
    expect(house.note).toMatch(/Brigand can raze it before you visit\.$/)
    // Chapter 12x's thieves hold Chest Keys: one chest each, then off the map.
    expect(map('fe5-12x').units.find((u) => u.looter)).toMatchObject({
      note: expect.stringMatching(/goes for the nearest chest and empties it, then leaves the map by an exit$/),
      goesTo: [[12, 15], [16, 15], [23, 15], [3, 11], [11, 11], [21, 9]],
    })
    // The other army's pirates in 17A raid on their own phase, where none of its raze events fires (they wait for the enemy phase).
    expect(map('fe5-17a').joiners?.find((j) => j.name === 'Pirate')?.note).toMatch(/but razes nothing/)
  })

  it("says where the other army is hostile to yours, though drawn green: the chapter record's +0x2A bit 2", () => {
    // $84:94E6 sets the armies' hostility from it ($83:B2C2); the side check ($83:B34F) every attack, Capture and Steal makes reads it.
    // Chapters 2x, 12, 14 and 17A have the bit (and not bit 1: the other army and the enemy don't fight); only 14 and 17A field units.
    const hostile = /^In this chapter the other army is hostile to yours, not to the enemy/
    const said = (m: ChapterMap) => [
      ...m.units.filter((u) => u.type === 'ally').map((u) => (u.note ?? '').split('. ').slice(-1)[0]),
      ...(m.joiners ?? []).filter((j) => j.ally).map((j) => j.note ?? ''),
    ]
    for (const m of FE5_MAPS) {
      const notes = said(m)
      if (['fe5-14', 'fe5-17a'].includes(m.id)) for (const n of notes) expect(n, m.id).toMatch(hostile)
      else for (const n of notes) expect(n, m.id).not.toMatch(hostile)
    }
    expect(said(map('fe5-17a'))).toHaveLength(9) // Misha, her seven Pegasus Riders and the pirates' arrival
  })

  it("draws Chapter 24's secret shop, the game's only one, on the door its tile is", () => {
    // The Secret Shop command is offered on a shop's tile that's neither an armory's nor a vendor's ($87:8B59). Fire Emblem Wiki:
    // Life, Speed, Skill, Power and Shield Rings, "in the isolated top-right chamber", with the door unlocked.
    const secret = FE5_MAPS.flatMap((m) => m.objects.filter((o) => o.type === 'shop' && o.kind === 'Secret shop').map((o) => ({ id: m.id, o })))
    expect(secret).toHaveLength(1)
    expect(secret[0]).toMatchObject({
      id: 'fe5-24',
      o: { tile: [21, 42], stock: ['Life Ring', 'Speed Ring', 'Skill Ring', 'Strength Ring', 'Shield Ring'] },
    })
    expect(map('fe5-24').objects).toContainEqual({ type: 'door', tile: [21, 42] })
  })
})

describe("Thracia 776's map changes", () => {
  const changes = (id: string, prefix: string) => map(id).changes.filter((c) => c.id.startsWith(prefix))
  const becomes = (c: ChapterMap['changes'][number], t: [number, number]) =>
    c.patch!.find((p) => p.tile[0] === t[0] && p.tile[1] === t[1])?.becomes
  const opens = (m: ChapterMap, x: number, y: number) =>
    m.changes.some((c) => c.patch?.some((p) => p.tile[0] === x && p.tile[1] === y && p.becomes !== 'ws'))

  it('previews every door and drawbridge, each opened by a key, a thief with a Lockpick or the Unlock staff', () => {
    let doors = 0
    let bridges = 0
    for (const m of FE5_MAPS) {
      for (const c of m.changes.filter((x) => x.id.startsWith('door-') || x.id.startsWith('bridge-'))) {
        const tile = c.tile.default
        const door = c.id.startsWith('door-')
        // On the door ('ob') or raised drawbridge ('wo') tile, which opens onto floor, road or a magic floor (Chapter 24x's), or
        // lowers into a bridge.
        expect(terrainAt(m, tile), `${m.id} ${c.id}`).toBe(door ? 'ob' : 'wo')
        expect(door ? ['tn', 'tl', 't0', 'bw'] : ['tb'], `${m.id} ${c.id}`).toContain(becomes(c, tile))
        expect(c.effect, c.id).toMatch(door ? /Door Key, or with a Lockpick if it has Steal, and the Unlock staff/ : /Bridge Key/)
        if (door) doors++
        else bridges++
      }
      // Every door and drawbridge tile on the map opens: the Door and Drawbridge commands run its definition ($87:8F14, $87:8FF6).
      for (let y = 1; y <= m.height; y++)
        for (let x = 1; x <= m.width; x++)
          if (['ob', 'wo'].includes(terrainAt(m, [x, y])))
            expect(opens(m, x, y), `${m.id} (${x}, ${y})`).toBe(true)
    }
    expect([doors, bridges]).toEqual([103, 5])
    // The Unlock staff targets a door its user can see ($87:C3E1): on a fog map, once it's in sight.
    expect(changes('fe5-4x', 'door-')[0].effect).toContain('from any distance once it can be seen')
    // Chapter 5's arena door also opens a wall in the west; Chapter 8x's door at (10, 17) opens the one at (6, 20) with it.
    expect(map('fe5-5').changes.find((c) => c.id === 'door-23-20')!.effect).toContain('The wall at (1, 12) opens too.')
    expect(map('fe5-8x').changes.find((c) => c.id === 'door-10-17')!.effect).toContain('The door at (6, 20) opens with it.')
  })

  it('keeps rooms under a roof closed until a change opens them, the units inside out of sight', () => {
    for (const m of FE5_MAPS) {
      for (let y = 1; y <= m.height; y++)
        for (let x = 1; x <= m.width; x++)
          if (terrainAt(m, [x, y]) === 'ws')
            expect(opens(m, x, y), `${m.id} (${x}, ${y})`).toBe(true)
    }
    expect(FE5_TERRAIN.ws!.move).toMatchObject({ Fliers: null, Infantry: null })
    const closed = FE5_MAPS.filter((m) => m.grid.some((row) => rowCodes(row).includes('ws'))).map((m) => m.id)
    expect(closed).toEqual(['fe5-4', 'fe5-24', 'fe5-final'])
    // Chapter 4's upper room opens with its doors at (11, 24) and (12, 24); Dalsin waits inside.
    expect(map('fe5-4').changes.find((c) => c.id === 'door-11-24')!.effect).toContain('The closed room behind it opens with it.')
    expect(map('fe5-4').units.find((u) => u.name === 'Dalsin')!.note).toContain('Out of sight in a closed room')
    // The Final Chapter's throne room: once your units stand on all six magic seals, as your phase starts ($B9:BAED).
    const throne = map('fe5-final').changes.find((c) => c.id.startsWith('event-'))!
    expect(throne.effect).toMatch(/^At the start of the first player phase with your units on all six magic seals .+: the closed room opens/)
    expect(map('fe5-final').units.find((u) => u.name === 'Veld')!.note).toContain('Out of sight')
  })

  it("puts Chapter 24's Kia chest in the room only a civilian opens, on the other army's phase", () => {
    // Fire Emblem Wiki: the center-north door "can only be opened by one of the Civilians", one of the four boys picked on turn 5.
    const m = map('fe5-24')
    expect(m.objects).toContainEqual({ type: 'chest', tile: [10, 43], contents: 'Kia' })
    expect(m.objects.some((o) => o.type === 'hidden')).toBe(false)
    const room = m.changes.find((c) => c.id === 'event-10-38')!
    expect(terrainAt(m, [10, 43])).toBe('ws')
    expect(becomes(room, [10, 43])).toBe('oa')
    expect(becomes(room, [10, 38])).toBe('tn')
    expect(room.effect).toContain("only on the other army's phase")
    expect(room.effect).toContain('one of the four civilians')
    expect(FE5_ITEM_SOURCES['Kia']).toEqual([{ mapId: 'fe5-24', kind: 'chest', text: 'In a chest' }])
  })

  it('says foes raze houses, villages and churches on the enemy phase (no toggle), and break cracked walls that have no HP', () => {
    for (const m of FE5_MAPS) {
      // A raze is said in its village's note, or the map's for a house with nothing to visit, never previewed (the user's call).
      expect(changes(m.id, 'raze-'), m.id).toEqual([])
      for (const c of changes(m.id, 'wall-')) {
        expect(c.trigger).toBe('breakable')
        expect(terrainAt(m, c.tile.default), `${m.id} ${c.id}`).toBe('wj')
        expect(c.effect).toContain("no HP: your units can't break it")
      }
    }
    // The 57 that could be razed: each said once, in a village's note or among a map note's houses and churches.
    const said = FE5_MAPS.reduce((n, m) => {
      const inVillages = m.objects.filter((o) => o.type === 'village' && /can raze it on the enemy phase/.test(o.note ?? '')).length
      const listed = m.notes.find((t) => t.startsWith('A foe standing on a house or church with nothing to visit'))
      return n + inVillages + (listed ? (listed.match(/ at \(/g) ?? []).length : 0)
    }, 0)
    expect(said).toBe(57)
    // Fire Emblem Wiki, The Onslaught: "The east and west gates and the chipped sections of wall can be broken by an enemy", and
    // turn into wasteland.
    expect(changes('fe5-14', 'wall-').map((c) => becomes(c, c.tile.default))).toEqual(['te', 'te', 'te', 'te'])
    expect(changes('fe5-20', 'wall-')).toHaveLength(6)
    expect(map('fe5-21x').notes).toContain(
      'The cracked walls at (2, 7), (27, 7) and (11, 1) never break: no event of the chapter breaks them.',
    )
  })

  it("starts each map with its opening's changes made", () => {
    // Fire Emblem Wiki, Iz Coast: every village but "the one destroyed in the opening cutscene".
    expect(terrainAt(map('fe5-2'), [17, 13])).toBe('tm')
    expect(map('fe5-2').objects.filter((o) => o.type === 'village' && /can raze it/.test(o.note ?? ''))).toHaveLength(3)
    // Chapter 11's courtyard doors start open; the trap shuts them. Fire Emblem Wiki, Fort Dandrum: "If Leif or a unit carrying him
    // waits in the northern courtyard (columns 5–11, rows 8–11...) before Kempf leaves the map, six doors ... appear".
    const doors: [number, number][] = [[8, 30], [8, 28], [8, 26], [8, 20], [8, 18], [8, 16]]
    for (const t of doors) expect(['tn', 'tl', 't0', 'gf', 'ga']).toContain(terrainAt(map('fe5-11'), t))
    const trap = map('fe5-11').changes.find((c) => c.zone)!
    expect(trap.zone).toEqual([5, 21, 11, 24])
    expect(trap.effect).toMatch(
      /^As soon as Leif, or a unit carrying Leif, stops in the area from \(5, 21\) to \(11, 24\), while Kempf is on the map:/,
    )
    for (const t of doors) expect(becomes(trap, t)).toBe('ob')
    // Chapter 11x's bottom door is opened by its opening.
    expect(terrainAt(map('fe5-11x'), [2, 1])).toBe('tn')
  })

  it("fills Chapter 4's chests at random with Leif's and Lifis's items and four the game adds", () => {
    // Fire Emblem Wiki, The Dungeon: "anywhere from 4 to 16 chests", the Javelin, Steel Sword, Rapier and Vulnerary in them.
    const m = map('fe5-4')
    const chests = m.objects.filter((o) => o.type === 'chest')
    expect(chests).toHaveLength(16)
    for (const c of chests) expect(terrainAt(m, c.tile)).toBe('oa')
    expect(m.notes[0]).toMatch(/^As the chapter opens, the items Leif and Lifis carry are taken from them/)
    for (const name of ['Javelin', 'Steel Sword', 'Rapier', 'Vulnerary'])
      expect(FE5_ITEM_SOURCES[name], name).toContainEqual({ mapId: 'fe5-4', kind: 'chest', text: 'In a chest' })
  })

  it('says what sets off the changes turns and areas make', () => {
    // Fire Emblem Wiki, Across the River: "When a player unit crosses the river to the east bank (acts within columns 21–30, rows
    // 1–23), the western bridge is removed".
    expect(changes('fe5-22', 'event-')[0].effect).toBe(
      'At the start of the first enemy phase after one of your units stops in the area from (21, 7) to (30, 29): the bridge is raised.',
    )
    expect(changes('fe5-17a', 'event-').map((c) => c.effect)).toEqual([
      "At the start of turn 10's enemy phase: a bridge is lowered.",
      "At the start of turn 15's enemy phase: the bridge is raised.",
      'As soon as a unit stops on (28, 22): the wall opens.',
    ])
    // Chapter 17B: Leif's visit to any of the eight houses closes them all; the gates open once 20,000 gold is paid.
    expect(changes('fe5-17b', 'visit-')[0]).toMatchObject({
      wide: true,
      effect: 'When Leif visits any of these eight houses, all eight close.',
    })
    expect(changes('fe5-17b', 'event-').some((c) => c.effect.includes('once 20,000 gold is paid at the house at (1, 5)'))).toBe(true)
    // Nothing a chapter's end scene does is drawn: Chapter 4's central room stays shut.
    expect(terrainAt(map('fe5-4'), [11, 14])).toBe('w7') // the game's Roof over it
  })
})

describe("Thracia 776's foes worth capturing", () => {
  const unit = (id: string, name: string) => allUnits(map(id)).find((u) => u.name === name)!
  // What an armory or vendor sells in any chapter (the game's one secret shop, in Chapter 24, doesn't count).
  const sold = new Set(
    FE5_MAPS.flatMap((m) => m.objects.flatMap((o) => (o.type === 'shop' && o.kind !== 'Secret shop' ? o.stock : []))),
  )

  it('takes them by capture', () => {
    expect(FE5_MAP_SET.takeBy).toBe('capture')
  })

  it('marks only foes, with things they carry that no shop sells and that last', () => {
    let marked = 0
    for (const m of FE5_MAPS) {
      for (const u of allUnits(m)) {
        if (!u.steal) continue
        marked++
        // The other army's units only where the chapter makes it hostile to yours (+0x2A bit 2: Chapters 14 and 17A).
        if (u.type === 'ally') expect(['fe5-14', 'fe5-17a'], `${m.id} ${u.name}`).toContain(m.id)
        expect(u.steal.length, `${m.id} ${u.name}`).toBeGreaterThan(0)
        for (const s of u.steal) {
          expect(u.carries, `${m.id} ${u.name}`).toContain(s)
          expect(sold.has(s), `${m.id} ${u.name} ${s}`).toBe(false)
          // Used up for a moment: never marked, even where nothing sells it.
          expect(['Vulnerary', 'Pure Water', 'Antitoxin', 'Torch', 'Door Key', 'Chest Key', 'Bridge Key', 'Lockpick']).not.toContain(s)
        }
      }
      for (const j of m.joiners ?? []) expect('steal' in j, `${m.id} ${j.name}`).toBe(false)
    }
    expect(marked).toBeGreaterThan(0)
  })

  it("doesn't mark a foe a talk recruits: its items come with it", () => {
    for (const m of FE5_MAPS) {
      for (const u of allUnits(m)) if (u.talk?.startsWith('Recruit')) expect(u.steal, `${m.id} ${u.name}`).toBeUndefined()
    }
    expect(unit('fe5-24', 'Galzus').carries).toContain('Master Sword')
  })

  it('names every item, the skill manuals at the end of the item table included', () => {
    for (const m of FE5_MAPS) for (const u of allUnits(m)) for (const c of u.carries ?? []) expect(c, m.id).not.toMatch(/^item 0x/)
    // Fire Emblem Wiki: Gustaf (Gustav) carries an Adept Manual.
    expect(unit('fe5-18', 'Gustav').carries).toContain('Adept Manual')
  })

  it("counts a weapon or staff only when fewer than 15 capturable foes in the whole game hold it (the user's call)", () => {
    // Thracia's shops sell so few weapons that "no shop sells it" alone would mark nearly every soldier.
    const arms = new Set(FE5_WEAPONS.map((w) => w.name))
    const holders = new Map<string, number>()
    for (const m of FE5_MAPS) for (const u of allUnits(m)) for (const s of u.steal ?? []) holders.set(s, (holders.get(s) ?? 0) + 1)
    for (const [s, n] of holders) if (arms.has(s)) expect(n, s).toBeLessThan(15)
    for (const common of ['Javelin', 'Short Lance', 'Jörmungandr', 'Battle Axe', 'Ridersbane', 'Thoron', 'Hel', 'Longbow', 'Greatsword'])
      expect(holders.has(common), common).toBe(false)
    // An item that lasts counts whatever its count: the scrolls and skill manuals.
    expect(unit('fe5-12', 'Colho').steal).toEqual(['Vantage Manual'])
  })

  it('marks the foes Fire Emblem Wiki says are captured, with what its inventories list', () => {
    // Cohen: Blizzard, Berserk, Restore, Master Lance. Brook: Master Lance, Armorslayer, Master Bow and a Ridersbane, which 34
    // capturable foes hold. Largo: a Greatbow beside a Greatlance and a Ridersbane (common) and a Master Seal, which shops sell.
    expect(unit('fe5-22', 'Cohen').steal).toEqual(['Blizzard', 'Berserk', 'Restore', 'Master Lance'])
    expect(unit('fe5-16a', 'Brook').steal).toEqual(['Master Lance', 'Armorslayer', 'Master Bow'])
    expect(unit('fe5-10', 'Largo').steal).toEqual(['Greatbow'])
    expect(unit('fe5-17b', 'Amalda').steal).toEqual(['Master Sword', "Bragi's Scroll"])
    // Veld in the Endgame: captured by a unit with at least 12 Con (his own 6 and the Dark Bishop's 5); his Jörmungandr is common,
    // and his Petrify becomes a Fenrir as it's taken ($83:B1A9), so it's nothing rare to take (the user's call).
    expect(unit('fe5-final', 'Veld').steal).toBeUndefined()
    // Palman, Lobos, Truman (Tolman) and Weismann can be captured too, but hold only common weapons.
    for (const [id, name] of [['fe5-17b', 'Palman'], ['fe5-3', 'Lobos'], ['fe5-6', 'Tolman'], ['fe5-1', 'Weismann']])
      expect(unit(id, name).steal, name).toBeUndefined()
    // Mounted foes once the Sleep staff can be yours (Salem's, from Chapter 12): Mueller's Master Sword, Farden's Flame Sword.
    expect(unit('fe5-17a', 'Muller').steal).toEqual(['Master Sword'])
    expect(unit('fe5-23', 'Faden').steal).toEqual(['Flame Sword', 'Master Lance'])
  })

  it("leaves unmarked the foes no unit of yours can capture", () => {
    // Con 20 (Fire Emblem Wiki: Gustaf, Zaom, List, Baldack, Wolf, Nikalaf and Zyle "cannot be captured due to his high
    // constitution"); Raydrik, and Mus made from him, too.
    for (const [id, name] of [
      ['fe5-18', 'Gustav'], ['fe5-21x', 'Zaun'], ['fe5-13', 'Liszt'], ['fe5-14', 'Baldach'], ['fe5-19', 'Wolfe'], ['fe5-17a', 'Nicolov'],
      ['fe5-15', 'Seil'], ['fe5-24', 'Raydrik'], ['fe5-final', 'Mus'],
    ])
      expect(unit(id, name).steal, name).toBeUndefined()
    // Mounted (Con 20) before a Sleep staff can be yours: Eisenau and Merlock, as the wiki says.
    expect(unit('fe5-7', 'Eisenhau').steal).toBeUndefined()
    expect(unit('fe5-9', 'Merloch').steal).toBeUndefined()
    expect(allUnits(map('fe5-6')).filter((u) => u.name === 'Cavalier').every((u) => !u.steal)).toBe(true)
    // The skill bit that bars capture: Kempf, Fred and Olwen.
    for (const [id, name] of [['fe5-11', 'Kempf'], ['fe5-10', 'Fred'], ['fe5-10', 'Olwen']])
      expect(unit(id, name).steal, name).toBeUndefined()
    // Mareeta leaves Chapter 5 once she's captured; Veld watches its arena from a room no unit can walk or fly into.
    expect(unit('fe5-5', 'Mareeta').steal).toBeUndefined()
    expect(unit('fe5-5', 'Veld').steal).toBeUndefined()
  })
})

describe("Thracia 776's story under the spoiler block", () => {
  it('walks Chapters 1 to 15 with their gaiden chapters, then 16A and 17A or 16B and 17B, then the rest', () => {
    expect(walkFork(FE5_FORK, '').story.maps).toHaveLength(21)
    const a = walkFork(FE5_FORK, 'a').story.maps.map((m) => m.id)
    expect(a).toContain('fe5-17a')
    expect(a).not.toContain('fe5-16b')
    expect(a[a.length - 1]).toBe('fe5-final')
    const reached = new Set([...a, ...walkFork(FE5_FORK, 'b').story.maps.map((m) => m.id)])
    for (const m of FE5_MAPS) expect(reached.has(m.id), m.id).toBe(true)
    expect(FE5_STORY.name(map('fe5-12x'))).toBe('Chapter 12x')
  })
})

describe("Thracia 776's weapons, triangle and supports", () => {
  const w = (name: string) => FE5_WEAPONS.find((x) => x.name === name)!

  it('reads the item table, with its prices worked out as the game does', () => {
    expect(w('Iron Sword')).toMatchObject({ mt: 6, hit: 70, wt: 6, uses: 40, worth: 2200 })
    expect(w('Light Brand').rules).toContain('Leif only')
    // Bragi's Blade's list of wielders has no end marker, so it runs on into Light Brand's: Leif can wield it too.
    expect(w("Bragi's Blade").rules![0]).toBe('Nanna, Dermott, Fergus and Leif only')
    expect(w('Flame Sword').rules![0]).toContain('fire magic from 2 tiles away')
  })

  it("lists what turns up; a weapon only foes hold that can be neither captured nor robbed of it is foe-only", () => {
    for (const x of FE5_LISTED) expect(FE5_ITEM_SOURCES[x.name]?.length, x.name).toBeGreaterThan(0)
    expect(FE5_ITEM_SOURCES['Forseti']).toContainEqual({ mapId: 'fe5-23', kind: 'kit-later', text: 'Carried by Ced on joining' })
    // The Loptrian Fang: Raydrik and Mus are at Con 20, and it weighs 20, which no thief's Con passes. The Shadow Sword: Chapter 5's
    // Mareeta, behind the arena door whose opening takes her away (Fire Emblem Wiki: stolen only through a glitch).
    // The Venin weapons, Venin and Petrify become ordinary ones as they're taken ($83:B1A9): never yours either.
    expect(FE5_LISTED.filter((x) => x.foeOnly).map((x) => x.name).sort()).toEqual(
      ['Loptrian Fang', 'Petrify', 'Shadow Sword', 'Venin', 'Venin Axe', 'Venin Bow', 'Venin Edge', 'Venin Lance'],
    )
    expect(FE5_ITEM_SOURCES['Shadow Sword']).toEqual([
      { mapId: 'fe5-5', kind: 'foe-held-later', text: 'Carried by Mareeta, a foe, arriving mid-chapter: neither capture nor Steal can take it' },
    ])
  })

  it("takes a foe's items by capture where it can be captured, else by Steal where a thief could", () => {
    // Fire Emblem Wiki: the Adept manual, "steal from enemy Gustaf" in Chapter 18; the Thrud Scroll, stolen from Baráth in
    // Chapter 20. Both are at Con 20 or barred from capture; Steal needs only more Spd than the foe and more Con than the item weighs.
    expect(FE5_ITEM_SOURCES['Adept Manual']).toEqual([
      { mapId: 'fe5-18', kind: 'foe', text: 'Carried by Gustav, a foe: a thief with more than 12 Spd can steal it' },
    ])
    expect(FE5_ITEM_SOURCES["Thrud's Scroll"]).toEqual([
      { mapId: 'fe5-20', kind: 'foe', text: 'Carried by Bharat, a foe: a thief with more than 8 Spd can steal it' },
    ])
    // Every foe's line says how, and one that can't be taken is only said where nothing else gives the item.
    for (const [name, list] of Object.entries(FE5_ITEM_SOURCES)) {
      const held = list.filter((s) => s.kind.startsWith('foe-held'))
      if (held.length) expect(held, name).toHaveLength(list.length)
      for (const s of list.filter((x) => x.kind.startsWith('foe')))
        expect(s.text, name).toMatch(
          s.kind.startsWith('foe-held')
            ? /: (neither capture nor Steal can take it|taken, it becomes an? .+)$/
            : /: (capture to take it|a thief .+ can steal it)$/,
        )
    }
  })

  it('never gives a Venin weapon: taken, it becomes the ordinary one ($83:B1A9), whose line the taking is', () => {
    expect(FE5_ITEM_SOURCES['Venin Edge']).toContainEqual({
      mapId: 'fe5-11', kind: 'foe-held', text: 'Carried by Kempf, a foe: taken, it becomes an Iron Sword',
    })
    expect(w('Venin Edge').rules).toContain('Taken from a foe (captured or stolen), it becomes an Iron Sword: you never hold one')
    expect(w('Petrify').rules).toContain('Taken from a foe (captured or stolen), it becomes a Fenrir: you never hold one')
    expect(FE5_ITEM_SOURCES['Fenrir']).toContainEqual({
      mapId: 'fe5-final', kind: 'foe', text: 'Carried as a Petrify tome by Veld, a foe: capture to take it',
    })
    // No foe is marked for one (the user's call: they lose their effect as they're taken).
    for (const m of FE5_MAPS) for (const u of allUnits(m)) expect(u.steal ?? [], u.name).not.toContain('Venin Edge')
  })

  it("keeps the Torch staff's sources apart from the vendors' one-use Torch, which shares its name", () => {
    expect(FE5_ITEM_SOURCES['Torch'].map((s) => [s.mapId, s.kind])).toEqual([
      ['fe5-11', 'chest'],
      ['fe5-14x', 'kit'],
    ])
    expect(FE5_ITEM_SOURCES['Torch (item)']).toContainEqual({ mapId: 'fe5-8', kind: 'shop', text: 'Sold at the vendor' })
  })

  it('names the one visitor a gift needs, and says what an end gift waits on', () => {
    expect(FE5_ITEM_SOURCES['Vouge']).toEqual([{ mapId: 'fe5-1', kind: 'village', text: 'Given at a house to Osian' }])
    expect(FE5_ITEM_SOURCES['Brave Axe']).toContainEqual({ mapId: 'fe5-1', kind: 'village', text: 'Given at a house to Halvan' })
    expect(FE5_ITEM_SOURCES['Dragonpike']).toContainEqual({ mapId: 'fe5-14', kind: 'village', text: 'Given at a house to Dean' })
    // Chapter 7's end tests lasting flag 129, set in Chapter 3 by a visit of a unit carrying Cairpre (condition 0x14).
    expect(FE5_ITEM_SOURCES['Warp']).toContainEqual({
      mapId: 'fe5-7', kind: 'event-later',
      text: 'Given to your army at the end of the chapter if a unit carrying Cairpre visited the house at (23, 10) in Chapter 3',
    })
    // Chapter 19's end tests 14 to 17, which the escapes set (SetFlagByCharacterTable, $8C:A2F4).
    expect(FE5_ITEM_SOURCES['Master Seal']).toContainEqual({
      mapId: 'fe5-19', kind: 'event-later', text: 'Given to your army at the end of the chapter if Chris and the three Civilians all escape',
    })
    // Chapter 23's end sets 14 only while Saias is carried and Leif's talk (flag 13) wasn't had ($FD:FA8D-$FD:FB1B).
    expect(FE5_ITEM_SOURCES["Bragi's Blade"]).toEqual([
      { mapId: 'fe5-23', kind: 'talk-later', text: 'Leif talks to Saias' },
      {
        mapId: 'fe5-23', kind: 'event-later',
        text: "Given to Leif at the end of the chapter if Saias is being carried as it ends and Leif hasn't talked to Saias",
      },
    ])
    // Chapter 15's church: Leif's visit runs the end script ($FD:AFB0), which gives the Restore once.
    expect(FE5_ITEM_SOURCES['Restore'].filter((s) => s.mapId === 'fe5-15')).toEqual([
      { mapId: 'fe5-15', kind: 'village-later', text: 'Given to Leif on visiting the church, which ends the chapter' },
    ])
  })

  it("counts a talk's gift, an end gift and a talk recruit's gear from the next chapter, and names a generic by its class", () => {
    expect(FE5_ITEM_SOURCES['Paragon Sword']).toEqual([{ mapId: 'fe5-9', kind: 'talk-later', text: 'Callion talks to Selphina' }])
    expect(FE5_ITEM_SOURCES['Grafcalibur']).toContainEqual({ mapId: 'fe5-4x', kind: 'kit-later', text: 'Carried by Asbel on joining' })
    expect(FE5_ITEM_SOURCES['Kingmaker']).toContainEqual({ mapId: 'fe5-12x', kind: 'kit-later', text: 'Carried by Perne on joining' })
    for (const list of Object.values(FE5_ITEM_SOURCES))
      for (const s of list) expect(s.kind, s.text).not.toMatch(/^(talk|event)$/)
    // Chapter 13's 'Leonster' soldiers, an army's name: a Lance Knight's and a Bow Knight's.
    expect(FE5_ITEM_SOURCES['Iron Lance']).toContainEqual({ mapId: 'fe5-13', kind: 'kit', text: 'Carried by a Lance Knight on joining' })
    expect(FE5_ITEM_SOURCES['Steel Bow']).toContainEqual({ mapId: 'fe5-13', kind: 'kit', text: 'Carried by a Bow Knight on joining' })
  })

  it("counts a unit's starting items once per route, where it joins", () => {
    const routes = (id: string) => (/16a|17a/.test(id) ? ['A'] : /16b|17b/.test(id) ? ['B'] : ['A', 'B'])
    const joins = new Map<string, Set<string>>()
    for (const list of Object.values(FE5_ITEM_SOURCES)) {
      for (const s of list.filter((x) => x.kind.startsWith('kit'))) {
        const who = s.text.match(/^Carried by (.+?)(,| on)/)![1]
        for (const r of routes(s.mapId)) joins.set(`${who} (${r})`, new Set([...(joins.get(`${who} (${r})`) ?? []), s.mapId]))
      }
    }
    for (const [who, chapters] of joins) expect([...chapters], who).toHaveLength(1)
  })

  it('gives only the advantaged side 5 hit and avoid; leadership 3 per star; supports +10 or +20 within 3 tiles', () => {
    expect([FE5_TRIANGLE.bonus, FE5_TRIANGLE.leadershipPerStar, FE5_TRIANGLE.charm]).toEqual([5, 3, 10])
    expect(FE5_TRIANGLE.beats.Light).toEqual(['Wind', 'Fire', 'Thunder'])
    expect(FE5_SUPPORTS).toMatchObject({ reach: 3, bonuses: [10, 20] })
  })
})

describe("Thracia 776's maps drawn as the game draws them (scripts/fe5_art.py)", () => {
  it("keeps the kinds the game names apart and gives each map its own colours", () => {
    const all = new Set(FE5_MAPS.flatMap((m) => m.grid.flatMap(rowCodes)))
    for (const c of ['t0', 'gf', 'ga', 'w0', 'wx', 'w7'] as const) expect(all.has(c), c).toBe(true)
    for (const c of ['ta', 'wa', 'w8'] as const) expect(all.has(c), c).toBe(false)
    // Its roads cobbled and its dirt paths dirt (the review of every map), with the road's and the plain's numbers.
    expect(FE5_TERRAIN.gf!.move).toEqual(FE5_TERRAIN.t0!.move)
    expect(FE5_TERRAIN.ga!.move).toEqual(FE5_TERRAIN.t0!.move)
    for (const m of FE5_MAPS) expect(m.fills, m.id).toBeDefined()
    expect(map('fe5-1').fills?.gf).toMatch(/^#[0-9a-f]{6}$/) // Chapter 1's roads, their own colour
    // A house is drawn whole over its outdoor walls, three tiles wide and two tall, its door in the middle of its front; the walls
    // between the houses are the village's stone walls (the review of every map).
    const at = (id: string, x: number, y: number) => rowCodes(map(id).grid[map(id).height - y])[x - 1]
    expect([at('fe5-1', 7, 17), at('fe5-1', 8, 17), at('fe5-1', 9, 17), at('fe5-1', 7, 16), at('fe5-1', 8, 16), at('fe5-1', 9, 16)])
      .toEqual(['ra', 'rb', 'rc', 'rg', 'oe', 'ri'])
    expect(at('fe5-1', 6, 19)).toBe('wx')
    expect(map('fe5-6').grid.flatMap(rowCodes).filter((c) => /^r[a-i]$/.test(c)).length).toBeGreaterThan(80) // Chapter 6's town
    expect(FE5_TERRAIN.rb!.move).toEqual(FE5_TERRAIN.wx!.move)
  })

  it('draws each building entered by a gate whole, as its art shows it: a castle, a timber hall, a wooden fort or a stone keep', () => {
    const at = (id: string, x: number, y: number) => rowCodes(map(id).grid[map(id).height - y])[x - 1]
    const front = (id: string, x: number, y: number) => [at(id, x - 1, y), at(id, x, y), at(id, x + 1, y)]
    const top = (id: string, x: number, y: number) => [at(id, x - 1, y), at(id, x, y), at(id, x + 1, y)]
    // The gate keeps its code in the middle of the front; the walls round it are the building's pieces.
    expect(front('fe5-13', 9, 18)).toEqual(['cg', 'bd', 'ci']) // Chapter 13's castle, its blue-domed towers
    expect(top('fe5-13', 9, 20)).toEqual(['ca', 'cb', 'cc'])
    expect(front('fe5-9', 6, 28)).toEqual(['lg', 'bd', 'li']) // a timber hall
    expect(front('fe5-21', 23, 8)).toEqual(['jg', 'bd', 'ji']) // a wooden fort
    expect(front('fe5-19', 18, 62)).toEqual(['mg', 'bd', 'mi']) // a stone keep
    // A hall whose gate is the doorstep below its door.
    expect(front('fe5-2', 9, 30)).toEqual(['lg', 'lh', 'li'])
    expect(at('fe5-2', 9, 29)).toBe('bd')
    const kinds = (k: string) => FE5_MAPS.filter((m) => m.grid.flatMap(rowCodes).some((c) => c === `${k}a`)).map((m) => m.id)
    expect(kinds('l')).toEqual(['fe5-2', 'fe5-8', 'fe5-9', 'fe5-12'])
    expect(kinds('j')).toEqual(['fe5-2x', 'fe5-10', 'fe5-16a', 'fe5-21', 'fe5-22'])
    expect(kinds('m')).toEqual(['fe5-7', 'fe5-19', 'fe5-23'])
    // Each works as the outdoor walls it is, named by its building.
    for (const c of ['ca', 'la', 'ja', 'ma'] as const) expect(FE5_TERRAIN[c]!.move, c).toEqual(FE5_TERRAIN.wx!.move)
    expect(FE5_TERRAIN.ja!.name).toBe('Fort (outdoor walls)')
  })

  it("draws a house alone with nothing to visit as the village's scenery, and its supply depots", () => {
    const tiles = (m: ChapterMap, code: string) =>
      m.grid.flatMap((row, i) => rowCodes(row).flatMap((c, x) => (c === code ? [[x + 1, m.height - i]] : [])))
    const lone = FE5_MAPS.flatMap((m) => tiles(m, 'ot').map((t) => ({ m, t })))
    expect(lone.length).toBeGreaterThan(10)
    for (const { m, t } of lone) {
      expect(m.objects.some((o) => o.type === 'village' && o.tile[0] === t[0] && o.tile[1] === t[1]), `${m.id} ${t}`).toBe(false)
      expect(terrainAt(m, [t[0], t[1] + 1])[0], `${m.id} ${t}`).not.toBe('r')
    }
    expect(FE5_TERRAIN.ot).toEqual(FE5_TERRAIN.oe)
    expect(tiles(map('fe5-7'), 'oq')).toEqual([[6, 3]]) // Chapter 7's supply depot
  })
})

describe("Thracia 776's maps, the user's notes (2026-11-22)", () => {
  const at = (m: ChapterMap, x: number, y: number) => rowCodes(m.grid[m.height - y])[x - 1]
  it('marks its stairwells, Chapter 14\'s small houses on its walls, and its walls grey', () => {
    expect(map('fe5-12x').decor?.['21,9']).toBe('downstairs')
    expect(map('fe5-24x').decor?.['2,26']).toBe('downstairs')
    expect(Object.values(map('fe5-11').decor ?? {}).filter((k) => k === 'downstairs')).toHaveLength(2)
    const town = map('fe5-14')
    expect(Object.values(town.decor ?? {}).filter((k) => k === 'house').length).toBeGreaterThan(30)
    expect(rowCodes(town.grid.join('')).some((c) => /^r[a-c]$/.test(c))).toBe(false)
    const [r, g, b] = [1, 3, 5].map((i) => parseInt(town.fills!.wx!.slice(i, i + 2), 16))
    expect(Math.max(r, g, b) - Math.min(r, g, b)).toBeLessThan(20)
  })

  it('draws its roofs in bricks, Chapter 4\'s dark edge lined with walls, and Chapter 24x lighter', () => {
    expect(map('fe5-24').wallLooks?.['6,39']).toBe('bricks')
    expect(map('fe5-final').wallLooks?.['16,21']).toBe('bricks')
    expect(at(map('fe5-4'), 14, 1)).toBe('w0')
    expect(at(map('fe5-4'), 20, 6)).toBe('w0')
    expect(map('fe5-24x').fills?.tn).not.toBe('#132313')
  })

  it("draws Chapter 2's razed house in ruins, Chapter 3's and 20's top-row shops as house fronts, and marks its shops as buildings", () => {
    expect(map('fe5-2').ruins).toEqual(expect.arrayContaining(['16,14', '17,14', '18,14', '16,13', '18,13']))
    expect([at(map('fe5-2'), 6, 25), at(map('fe5-2'), 10, 16), at(map('fe5-2'), 17, 11)]).toEqual(['ga', 'ga', 'ga'])
    expect([at(map('fe5-3'), 1, 31), at(map('fe5-3'), 2, 31), at(map('fe5-3'), 3, 31)]).toEqual(['rg', 'on', 'ri'])
    // Chapter 20's top row: three houses side by side, each three tiles round its door (the user: a supply depot, an arena, a vendor).
    expect(rowCodes(map('fe5-20').grid[0]).slice(0, 10)).toEqual(['rg', 'oq', 'ri', 'gf', 'rg', 'oo', 'ri', 'rg', 'on', 'ri'])
    for (const m of FE5_MAPS) expect(m.villageBuildings, m.id).toBe(true)
  })

  it("draws a supply depot's house whole round its door, and lines Chapter 4's halls with walls by its cells and its rings' corners", () => {
    const six = map('fe5-6')
    expect([27, 28, 29].map((x) => at(six, x, 18))).toEqual(['ra', 'rb', 'rc'])
    expect([27, 28, 29].map((x) => at(six, x, 17))).toEqual(['rg', 'oq', 'ri'])
    const four = map('fe5-4')
    expect([at(four, 8, 16), at(four, 15, 16), at(four, 6, 29), at(four, 17, 29)]).toEqual(['w0', 'w0', 'w0', 'w0'])
    expect([at(four, 11, 29), at(four, 12, 29)]).toEqual(['ws', 'ws'])
    expect([at(map('fe5-4x'), 6, 2), at(map('fe5-4x'), 9, 2)]).toEqual(['w0', 'w0'])
  })

  it('stands its one-tile houses and supply depots on the ground round them, as every house (the user: not a block of their own)', () => {
    const m = map('fe5-7')
    // A tile's colour as the map page draws it: its first square.
    const svg = renderToStaticMarkup(createElement(MapGrid, {
      map: m, difficulty: FE5_MAP_SET.difficulties[0].value, selected: null, radius: new Set<string>(), potsBroken: false, previewing: new Set<string>(),
      arrivals: [], triggers: [], onSelect: () => {},
    }))
    const fill = (x: number, y: number) => svg.match(new RegExp(`<rect x="${7 + (x - 1) * 10}" y="${(m.height - y) * 10}" width="10" height="10" fill="([^"]+)"`))?.[1]
    expect([at(m, 2, 40), at(m, 3, 40), at(m, 6, 3), at(m, 7, 3)]).toEqual(['oe', 't0', 'oq', 't0'])
    expect(fill(2, 40)).toBe(fill(3, 40))
    expect(fill(6, 3)).toBe(fill(7, 3))
  })
})

describe("Thracia 776's maps, the user's notes (2026-11-23)", () => {
  const at = (m: ChapterMap, x: number, y: number) => rowCodes(m.grid[m.height - y])[x - 1]
  const draw = (m: ChapterMap) => renderToStaticMarkup(createElement(MapGrid, {
    map: m, difficulty: FE5_MAP_SET.difficulties[0].value, selected: null, radius: new Set<string>(), potsBroken: false, previewing: new Set<string>(),
    arrivals: [], triggers: [], onSelect: () => {},
  }))
  // A tile's colour as the map page draws it (its first square), and the icons drawn on it.
  const fill = (svg: string, m: ChapterMap, x: number, y: number) =>
    svg.match(new RegExp(`<rect x="${7 + (x - 1) * 10}" y="${(m.height - y) * 10}" width="10" height="10" fill="([^"]+)"`))?.[1]
  const icons = (svg: string, m: ChapterMap, x: number, y: number) =>
    [...svg.matchAll(new RegExp(`<g transform="translate\\(${7 + (x - 1) * 10} ${(m.height - y) * 10}\\)[^>]*>(.*?)</g>`, 'g'))].map((g) => g[1]).join('')
  const grass = (m: ChapterMap): [number, number] => {
    for (let y = 1; y <= m.height; y++) for (let x = 1; x <= m.width; x++) if (at(m, x, y) === 't0') return [x, y]
    throw new Error(`${m.id}: no grass`)
  }

  it("draws a church alone as one, standing on grass, with no house drawn over its visit, and Chapter 14's town houses on grass", () => {
    for (const [id, x, y] of [['fe5-15', 18, 14], ['fe5-21', 30, 26], ['fe5-17a', 1, 21]] as const) {
      const m = map(id)
      const svg = draw(m)
      expect(at(m, x, y), id).toBe('oj')
      expect(fill(svg, m, x, y), id).toBe(fill(svg, m, ...grass(m)))
      expect(icons(svg, m, x, y), id).toContain('#6f5a8c') // the church's roof
      expect(icons(svg, m, x, y), id).not.toContain('#b5452f') // no house's roof over it
    }
    const town = map('fe5-14')
    const svg = draw(town)
    const houses = Object.keys(town.decor ?? {}).filter((k) => town.decor![k] === 'house')
    expect(houses.length).toBeGreaterThan(50)
    for (const k of houses) expect(fill(svg, town, ...(k.split(',').map(Number) as [number, number])), k).toBe(fill(svg, town, ...grass(town)))
  })

  it('draws the stairs its art shows, though the game files every flight as the floor, road or plain it stands on', () => {
    // Chapter 3's: the steps under its castle's three gates.
    for (const k of ['12,19', '12,20', '2,23', '22,23']) expect(map('fe5-3').decor?.[k], k).toBe('stairs')
    // Chapter 4's dungeon: its green-lit flights, those going off the map's sides drawn sideways, and its top hall's, a closed room's.
    for (const k of ['11,1', '12,2', '1,12', '1,13', '22,12', '23,13', '11,29', '12,29']) expect(map('fe5-4').decor?.[k], k).toBe('stairs')
    // Every one stands on a tile units walk (the tile keeps its numbers), never on a wall.
    for (const m of FE5_MAPS)
      for (const [k, kind] of Object.entries(m.decor ?? {}))
        if (kind === 'stairs') {
          const [x, y] = k.split(',').map(Number)
          expect(['t1', 'tn', 'tl', 't0', 'ws', 'ga', 'gf'], `${m.id} ${k}`).toContain(terrainAt(m, [x, y]))
        }
  })

  it("hangs its shops' signs on a dark board, the sword, potion or card bright (the user: every game's, its frozen maps too)", () => {
    expect(FE5_MAPS.every((m) => m.clearSigns)).toBe(true)
  })
})

describe("Thracia 776's Items tab (the user's call, 2026-12-06)", () => {
  const item = (name: string) => FE5_ITEMS.find((x) => x.name === name)!

  it('lists what each item does by its use effect, and something gives each one', () => {
    for (const x of FE5_ITEMS) expect(FE5_ITEM_SOURCES[x.name]?.length, x.name).toBeGreaterThan(0)
    // The Vulnerary fills HP ($87:BF8F); the rings are one level-up roll at 300% or so ($88:8297), held at their caps.
    expect(item('Vulnerary')).toMatchObject({ uses: 3, worth: 600, effect: 'Restores all HP.' })
    expect(item('Life Ring').effect).toBe('Raises max HP by 7 for good, up to 80.')
    expect(item('Leg Ring').effect).toBe('Raises Mov by 2 for good, up to 20.')
    expect(item('Lockpick').effect).toContain('only a unit with Steal')
    expect(item('Torch (item)').effect).toBe('In fog, lights the area round its user.')
    expect(item('Stamina Drink').effect).toContain('fatigue')
    expect(item("Od's Scroll").effect).toContain('Skl +30%')
    expect(item('Member Card').category).toBe('Key')
    // The skill manuals are the Roster's (they teach skills), and the Master Crown nothing gives.
    expect(FE5_ITEMS.some((x) => x.name.endsWith(' Manual') || x.name === 'Master Crown')).toBe(false)
  })
})
