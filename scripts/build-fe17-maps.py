"""
Builds src/data/fe17/fe17Maps.ts, fe17Terrain.ts, fe17ItemSources.ts and fe17Opens.ts: Fire Emblem Engage's battles (the story,
the paralogues, Fell Xenologue, the skirmishes and the Tempest Trials), read from the game's own chapter table, terrain grids, unit
placements and battle scripts (scripts/fe17_data.py, scripts/fe17_events.py; data-raw/fe17/README.md). Run (a few minutes):
    python scripts/build-fe17-maps.py

Each battle is played by its script on each difficulty: what the game places at the start and the opening leaves on the map are
its units; what the turns place, and what each of the chapter's events brings on or holds back (a defeat, a fight, an area, a unit
reaching a tile, an AI starting: `arrivals`), are its groups and joiners, with every turn they come on; what a village visit or a
chest's event gives is the village's or the chest's. Coordinates: the game's x across and z up
from the bottom row (0-based), inside the terrain grid's window; the app's (1, 1) is the window's bottom-left tile.
"""
import colorsys
import functools
import json
import os
import re
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import art_ground  # noqa: E402
import map_pieces  # noqa: E402
import fe17_data as D  # noqa: E402
import fe17_events as E  # noqa: E402
import gba_maps as gm  # noqa: E402
from terrain_codes import encode  # noqa: E402

GAME = 'fe17'
# A tile an AI slot names: pos(x,z).
AI_TILE = re.compile(r'pos\((-?\d+),\s*(-?\d+)\)')
TITLE = 'Fire Emblem Engage'
SCRIPT = 'build-fe17-maps.py'
DIFFS = ['Normal', 'Hard', 'Maddening']
STORY = ['M%03d' % k for k in range(27)]
# The paralogues and the Divine Paralogues (DLC): the second list. Each opens once the chapter its world map spot names
# (chapter.xml GmapSpotOpenCondition) is cleared; the first Divine Paralogue names none: it opens once Chapter 6 is cleared (Fire
# Emblem Wiki), and the other five once it's cleared.
SIDE = ['S%03d' % k for k in range(1, 16)] + ['G%03d' % k for k in range(1, 7)]
DIVINE_OPENS = 'M006'
# Fell Xenologue (DLC): a story of its own (the user's call), entered from the Somniel's Ancient Well (Fire Emblem Wiki), which opens
# once Chapter 6 is cleared (hubarea.xml); its chapters follow each other.
XENO = ['E%03d' % k for k in range(1, 7)]
WELL = 'AID_不思議な井戸'
ROUTE = {'M': 'Story', 'S': 'Paralogue', 'G': 'Paralogue', 'E': 'Fell Xenologue'}
TURNS = 40
LEADER = 16          # App.DisposData.Flags: Leader (the boss)
POS = 128            # a deployment tile
MUST = 256
LORD = 'PID_リュール'
MOVE_GROUPS = [('Infantry', 'Foot', 1), ('Cavalry', 'Horse', 2), ('Fliers', 'Fly', 3), ('Dragons', 'Dragon', 4)]
PHASE = {0: 'player phase', 1: 'enemy phase', 2: 'ally phase'}
# A cause also set off this many turns in: a group whose time moves with it comes so many phases after it; one that doesn't waits
# for its own turns.
LATE = 5
EVERY = {1: 'every turn', 2: 'every other turn', 3: 'every third turn', 4: 'every fourth turn', 5: 'every fifth turn',
         6: 'every sixth turn'}
# The armory, item shop and smithy open with these chapters cleared (hubarea.xml 施設情報); a shop list's own condition names the
# chapter whose clearing adds it.
FACILITY = {'armory': 'AID_武器屋', 'item': 'AID_道具屋', 'smithy': 'AID_錬成屋', 'flea': 'AID_蚤の市'}

GROUND = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data-raw', 'fe17-ground.json')
# What each block of its Edifice tiles is, from its battle scene's models (scripts/fe17_buildings.py).
BUILDINGS = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data-raw', 'fe17-buildings.json')
# The maps whose villages the user saw as ruins (the review of every map): their houses drawn in ruins.
RUINED = ('fe17-c002-', 'fe17-m006', 'fe17-s012')
# Canal towns as the user saw them in the game (2026-11-27, The Doting Sister's): their blocks the scene heaps crates on bare stone
# like their other buildings ("the boxes are almost completely bricks ... the white bricks are the same as the bricks that should
# replace most of the current boxes"), the thin stacks along the canals, the market stands among them, crates ("the market
# stands are boxes actually").
CANAL_TOWNS = ('fe17-g005',)
# The maps whose walls their scene builds of brick models (Stone_Wall06Brick, which a ruin's names match), the game's plain structures
# (建造物), drawn as their walls' blocks, not ruins, and their rubble rubble wherever it lies, never a ruin's walls in a line (the user, in
# the game, 2026-11-27: Fell Xenologue 5's "the various ruin tiles into bricks and the rubble stays rubble").
BRICK_WALLS = ('fe17-e005', 'fe17-s012')
# Its houses in ruins drawn whole over their boxes as Three Houses' (the user, 2026-11-27): Chapter 6's roofless, the ring of their walls
# round the fallen roof ('its all houses in ruins, lets put in the variant from 3h'), as its scene stands them, and the Young Lion's
# village ('can be the razed village 3x3'); Serenity in Ruin's standing with their roofs caved in, the charred rafters showing ('all the
# houses should be ruined houses'), their timber brown.
WRECKS = {'fe17-m006': 'shell', 'fe17-s012': 'shell', 'fe17-m017': 'ruin-brown'}
# The Floral Field's maps 2 and 3: their houses three tiles by three the same, the rest of their ruins as they were (the user, 2026-11-28:
# "ruined house tiles insted of rubble tiles for the 3x3 houses").
WRECKS_3X3 = {'fe17-c002-2-': 'shell', 'fe17-c002-3-': 'shell'}
# Blocks the user parted by hand (2026-11-27), each replacing the scene's blocks it shares a tile with: the Desert Dunes' map 4's
# house and the roof the map's edge cuts ('(9, 20) to (11, 19) is a house, (12, 20) (12, 18) is a roof'), its market stalls ('(11, 12)
# (12, 12) are marketstalls', the side-on house above them kept); Chapter 13's house ('(22, 8) to (24, 9) is a house with (23, 7) as its
# doormat': its door over (23, 7)).
HAND_BLOCKS = {'fe17-c005-4-': [('house', [(9, 19), (10, 19), (11, 19), (9, 20), (10, 20), (11, 20)]), ('house', [(12, 18), (12, 19), (12, 20)]),
                                ('stall', [(11, 12), (12, 12)]), ('house', [(12, 13), (12, 14), (12, 15)])],
               'fe17-m013': [('house', [(22, 8), (23, 8), (24, 8), (22, 9), (23, 9), (24, 9)]), (None, [(23, 10)])]}
# The maps whose lone stairs are staircases, none going down (the user, in the game, 2026-11-27: Fell Xenologue 5's "all staircases are
# not down staircases on this map").
NO_STAIRWELLS = ('fe17-e005',)
# The maps whose lone plain stairs are steps down to a lower floor, kept stairs (the user, the Mysterious Merchant's: stairs going down
# only where they go off the map).
STEP_DOWNS = ('fe17-s002',)
PIECE_NAMES = {'r': 'House', 'c': 'Fort', 'o': 'Market stall', 'q': 'Large Pillar'}
# The colours a map's scene gets wrong, set by hand (the user's calls): the Last Engage's sky round its island the void, black; the
# Mysterious Merchant's courtyard green grass, not dirt (its photos' sunlit grass); The Doting Sister's buildings its streets' dark
# slate and its streets a mauve grey (in the game, 2026-11-27: "the bricks should be more grey than white ... basically swap the colors
# of the bricks and the cobble and darken the cobble to grey insted of white").
FILLS = {'fe17-m026': {'wd': '#0b0b0e'}, 'fe17-s002': {'ta': '#6a6816'}, 'fe17-g005': {'t1': '#6f6870', 'oe': '#3b3a49'},
         'fe17-e006': {'ge': '#b98f98', 'gb': '#d9b2d4', 'ta': '#764948'},
         # The Young Lion's ruined temple stone bricks (BRICK_WALLS) in its render's grey stone (the user, 2026-11-27: 'all ruin tiles are
         # stone bricks').
         'fe17-s012': {'oe': '#8e8a7c'}}
# The maps whose junk (wz, two tiles by two) its scene draws as wooden shacks (the user, the Desert Dunes stages): drawn as shacks.
SHACKS = ('fe17-c005-', 'fe17-m013')
# Junk drawn as shacks by box (x0, y0, x1, y1; a box the map's edge cuts runs off it), where a block of it isn't two by two on its own
# (the user, 2026-11-27, the Desert Dunes' map 4: '(6, 13) (7, 11) (9, 13) (1, 5) all should be the wood shacks', the last one the map's
# edge cuts; Chapter 13's 'breakable 2x2 squares', those that touch another square or more junk), each piece by its place in its box.
SHACK_BOXES = {'fe17-c005-4-': [(6, 12, 7, 13), (7, 10, 8, 11), (9, 12, 10, 13), (0, 4, 1, 5)],
               'fe17-m013': [(10, 11, 11, 12), (9, 9, 10, 10), (11, 7, 12, 8)]}
# The houses the user painted (2026-11-28, on a page made for it, the Engage house painter: "have the painted maps done"), which tiles
# of a town's buildings are roof, wall or door and where each house ends: {map id: {"x,y": [house, part]}}. A map whose skirmish or
# second line-up fights on its field takes its paint.
HOUSE_PAINT = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data-raw', 'fe17-house-paint.json'),
                             encoding='utf-8'))
PAINT_SHARED = {'fe17-m013-sk': 'fe17-m013', 'fe17-m019-sk': 'fe17-m019', 'fe17-c005-1-2': 'fe17-c005-1-1',
                'fe17-c005-4-2': 'fe17-c005-4-1'}
# A painted tile's kind: a house's parts one house, boxes a heap of crates, a market stall a stall.
PAINT_KIND = {'roof': 'house', 'wall': 'house', 'door': 'house', 'box': 'box', 'stall': 'stall'}
# The maps whose dais of large pillars round a floor with stairs is a small stone fort (the user, the Caring Princess's: a fort fix).
DAIS_FORTS = {'fe17-s013'}

# The user's review (2026-11-26): its tiles drawn as the game names them, by each map's own terrain ids at the start (TIDS, kept as
# each grid is encoded; `game_looks`).
# Its rocks (岩) and boulders (大岩) rock outcrops (`decor` 'outcrop', in the rock's own colour: the user, the bricks and the cliffs
# among the ground are rock outcroppings), but a block of rocks along the map's edge bigger than EDGE_CLIFF its cliffs (A Clash of
# Forces' snowy rims); its peaks and cliffs (山, 崖) standing apart from the map's edge, no bigger than SMALL_PEAK, outcrops too (the
# user: the cliffs not on the map's edge), and every one on the maps the user named (the Four Hounds': all the bricks).
EDGE_CLIFF, SMALL_PEAK = 12, 6
# A peak alone on its tile is an outcrop even on the map's edge (the user, 2026-11-27, the Vicious Volcano's '(3, 1) stone outcroppings').
LONE_PEAK = 1
# Outcrops in a colour the user gave (Chapter 14's boulders, 2026-11-27: 'these outcropings are light brown'), not their wall code's.
OUTCROP_COLOURS = {'fe17-m014': '#a98660'}
# Low walls and breakable fences drawn as the map's walls, their bricks in the walls' colour (the user, 2026-11-27, the Kingdom of
# Might's: 'lets use the (5, 9) color tiles for all the stone brick colors', its breakable bricks 'the same brick as the rest of the
# walls while keeping its breakable overlay').
# The Ancestor's and the Brash General's low walls the same, their walls' stone (the user, 2026-11-28: "(10, 9) (26, 9) these sections are
# still not he correct color", "(12, 17) brick walls should all be this (10, 23) color").
ONE_STONE = ('fe17-m008', 'fe17-g001', 'fe17-g002')
# Stone set among grass in a checkerboard, the slabs on every other tile (the user, 2026-11-27, Queen Lumera's garden: 'more of a
# checkerboard pattern of white cobblestone and grass'): its paved paths off the main road (the columns given) drawn so, a slab where
# x + y is odd, as its scene lays them, grass between (`gg`, the road's numbers); the plaza at its top row kept paved.
CHECKER_PATHS = {'fe17-m002': (6, 8)}
# White stones set in Queen Lumera's grass, as the game shows them (the user, 2026-11-28, "white cobblestone (10, 5) (12, 3) ..."): its
# paths' white slabs (`gf`), the grass's numbers the same (both the game's Ground).
WHITE_STONES = {'fe17-m002': [(10, 5), (12, 3), (11, 2), (10, 2), (4, 2), (3, 2), (2, 3), (4, 5), (4, 11), (10, 11), (10, 14), (11, 15),
                              (4, 14), (3, 15), (8, 7), (8, 9), (7, 8), (6, 9), (6, 7), (7, 6), (7, 10)]}
# Tiles on the ground the user named, not the ground most of their neighbours are (Queen Lumera's statues on its grass among the white
# stones: the user, 2026-11-28, "(7, 7) (7, 9) on grass tiles").
STAND_ON = {'fe17-m002': {(7, 7): 'ta', (7, 9): 'ta'}}
# More of a town's paving, by tile (the user, 2026-11-27, Serenity in Ruin's: '... are all stone cobble').
PAVING_MORE = {'fe17-m017': [(21, 15), (24, 15), (25, 15), (26, 15), (27, 15), (32, 20), (32, 24), (14, 20), (15, 20), (19, 20), (16, 24),
                             (8, 20), (7, 20), (4, 20), (5, 24), (6, 24)]}
# Stairs going down by box (x0, y0, x1, y1), where the game doesn't mark them for no battle (the user, 2026-11-27, the Final Guardian's
# and Gradlon Temple's: 'are all down stairs').
DOWN_STAIRS = {'fe17-m025': [(10, 11, 12, 11), (16, 2, 18, 2), (2, 18, 2, 19), (26, 18, 26, 19)]}
# What stands on a tile, by hand (the user, 2026-11-27: The Connector's central pedestal 'lets make this an altar').
TILE_DECOR = {'fe17-s015': {(15, 11): 'altar'}}
ROCKS, PEAKS = {'TID_岩', 'TID_大岩'}, {'TID_山', 'TID_崖'}
ROCK_CODE = {'TID_岩': 'wt', 'TID_大岩': 'wa', 'TID_山': 'wb', 'TID_崖': 'wb'}
ALL_OUTCROPS = ('fe17-m023',)
# What stands on a wall's tile, drawn over it: its large pillars (大柱), beacons (篝火: braziers, lit; 篝火消 put out), candelabras
# (燭台), statues (石像), coffins (石棺) and palisades (防柵) (the user: pillars, candlesticks, statues, braziers as Radiant Dawn's
# torches; not void, nor ruins on a black ground).
DECOR_TIDS = {'TID_大柱': 'pillar', 'TID_篝火': 'brazier', 'TID_篝火常': 'brazier', 'TID_篝火消': 'brazierOut', 'TID_燭台': 'candle',
              'TID_石像': 'statue', 'TID_石棺': 'coffin', 'TID_防柵': 'palisade'}
# Lone buildings its scene stands round columns on (the user, the Hero-King's dais: pillars).
PILLARS = {'fe17-s014': [(24, 23), (22, 23), (21, 20), (25, 20)]}
# The maps whose scenes leave what's beyond their walls black (the Final Guardian's, the Azure Twin's): the tiles off its limits
# (進入不可) the void there, its walls walls (the user: the void tiles are actually walls).
VOID_BEYOND = ('fe17-m025', 'fe17-s008')
# A cave whose walls are its rock (the user, the Brash General's: cave walls, all but its temple's, the box x0, x1, y0, y1), every kind
# the game files with its walls (its vents and rubble: 2026-11-28, "random brick tiles left over, all of the ones should be made into
# cliff tile if its outside of (12, 16) to (1, 24)"), and the corners named rock ("(12, 24) (1, 16) are cliff tiles").
CAVE_WALLS = {'fe17-g002': ((1, 12, 16, 24), {(12, 24), (1, 16)})}
# Bridges its scenes build of stone (`t8`, a bridge's numbers: A Land in Bloom's, the Sage Lord's white bridges).
STONE_BRIDGES = ('fe17-m004', 'fe17-s010')
# Roads its scene paves with white stone (the user, Queen Lumera's garden: a cobble's pattern, not a dirt road's): paving, `gf`.
PAVED_ROADS = ('fe17-m002',)
# A town its scene paves well past its roads (the user, Serenity in Ruin's: cobble should cover most of the town), traced on its lit
# render (its stone's hue, the town's rows): its paving `gb` with a plain's numbers, its colour off the render, the rows from the top.
# Ground its scene paves (the user, in the game, 2026-11-27: Fell Xenologue 6's "most of the ground tiles are actually stone"), read
# off its scene's materials with the rock models its battle map hides left out (FloorTile_01 its islands' paving, _02 and _03 its
# plaza's), the photos' broken edges kept as they show them: 'S' its paving drawn as stone slabs (`ge`), 'P' its plaza's small
# pavers (`gb`), both with a plain's numbers; the rest of its plain its broken earth. The rows from the top.
STONE_GROUND = {'fe17-e006': (32, [
    '...........................S',
    '...S......PPPP.PPPPP......SS..S',
    '..SS......PPPPPP.PPP.....SSSS.SS',
    '....S....PP.PPPPPPPPPP..SSS...SS',
    'SSSS..SS.PPPPP...PP.PP..SSSS.SS',
    'S.SS.SSS..PPPP...PPPPP..SSSSSSS',
    'S..SSSS...PPP....P.PPP..SSS...SS',
    'SS.SSSS....PPPPPPPPP....S.S...SS',
    'SSS...SS.SPPPP.PPPPP...SSSS...SS',
    '..S...SSSSS.PPPP.PP...SS.SSSSSS',
    '..S...S.SSSPPPPPPPPSSSSSSSSSSS',
    '..SSSSSSS.S..PPPP...SSSSSS.SSSS',
    '.SSSS.S.SS..........SS.SSSSS.SSS',
    'SSS.S..SS............SSSS.SSS.S',
    '....S..........SS..SSSS...SSSSS',
    '...SSS.......SS...SSSS....SSSSS',
    '...SSS......SSS...SSS......S.S',
    '...S.S.....SS.S...SSS......SSS',
    '...SSS....SSSSSSSSSS.S.....SS',
    '.SSSSSS...S..SSSSS.SSSS....SSS',
    '.SSSSSSS......S..SSSSSSS..SSSS',
    '.SS...S..........S.SSSS.SSS.SSS',
    '.SS...S..............SS.SSSSSSS',
    'S.S...SS.SSSSSS.........SSSSS.SS',
    '.SSSSSSS.SSSSSSS........S.S...SS',
    '.SSS.SS..SSSSS...S.......SS...S',
    '.SSSSS....SS.S...SS.......S...S',
    '..SSS......SSS...SS..S.....SSSS',
    '..........SSSSSSSSSS.SS....SSS.S',
    '.........SSSSSSSS.SS..SS..S.SSSS',
    '........SSSS.SSSSSSSS..S..SSS',
    '.........SSSSSSSSSSSSS......SS',
])}
TOWN_PAVING = {'fe17-m017': ('#785345', 31, [
    '..##........................#',
    '..############............###',
    '..####.......#####......#####',
    '..###.........#####....###..#',
    '..###.........###......##...#.##',
    '..#...#.....##..###....##...##',
    '......##...##...#......#.....#',
    '..##..#########...#....####.##',
    '...##...###......##....#....#',
    '...##..####...###......##...#',
    '...##..#...#..###......##',
    '....##..#####..###.....######.#',
    '.....#########..####....####',
    '....#.........#....##',
    '....#...###.........#',
    '........###.........#...###',
])}
# A building block its scene shows as no fort (the user, Dancer in the Ruins: its towers, in its walls' stone).
NO_FORTS = ('fe17-m015',)
# A sigil set in a castle's floor (the Ancestor's): that floor, its numbers the same (the user: stone like the floor round it).
SIGILS = ('TID_魔法陣', 'TID_魔法陣_氷結界')
# Each map's terrain id per app tile at the start: {map id: {(x, y): tid}} (an overlap's, the tile's under it).
TIDS = {}

# Each terrain kind by the game's terrain id: its letter (scripts/terrain_codes.py GAME['fe17']).
LETTER = {
    'TID_平地': '.', 'TID_草原': '.', 'TID_地面': '.', 'TID_加勢マス': '.', 'TID_謎の平地': '.',
    'TID_起動盤': '.', 'TID_火山弾跡': '.', 'TID_魔法陣': '.', 'TID_魔法陣_氷結界': '.',
    # Floors and decks are drawn apart from the plain, in their own maps' colours (scripts/fe17_ground.py), though they work alike.
    'TID_床': '1', 'TID_床_ターゲット・ワープ禁': '1', 'TID_床_氷結界': '1', 'TID_甲板': '3', 'TID_船着き場': '3',
    # A floor every unit crosses that carries a battle prohibition (its Prohibition: All; what it stops isn't traced): floor.
    'TID_床_全戦禁': '1',
    'TID_道': 'R', 'TID_橋': 'b', 'TID_壊れた橋': 'b', 'TID_階段': 'S', 'TID_階段_戦禁': 'S',
    'TID_砂漠': 's', 'TID_砂浜': 's', 'TID_砂浜_M016': 's', 'TID_流砂': 's',
    'TID_浅瀬': 'h', 'TID_砂場': 'h', 'TID_金貨の山': 'h', 'TID_泉': 'h', 'TID_氷の床': 'I',
    'TID_茂み': 'f', 'TID_林': 'f', 'TID_砦': 'F', 'TID_柱': 'p', 'TID_柱_ターゲット・ワープ禁': 'p', 'TID_サボテン': 'f',
    'TID_ローズアーチ': 'f', 'TID_遺跡': 'f',
    'TID_回復床': 'H', 'TID_防衛床': 'P', 'TID_防衛床_ターゲット・ワープ禁': 'P',
    'TID_川': 'w', 'TID_水路': 'w', 'TID_海': 'a', 'TID_海_影無': 'a', 'TID_湖': 'a', 'TID_池': 'a', 'TID_海_全戦禁': '#',
    'TID_山': 'C', 'TID_崖': 'C', 'TID_空': 'x', 'TID_岩': 'K', 'TID_土嚢': 'r', 'TID_低障害物': 'r', 'TID_防柵': 'r',
    'TID_防壁': 'r', 'TID_瓦礫': 'r', 'TID_瓦礫_ターゲット・ワープ禁': 'r', 'TID_溶岩': 'M', 'TID_森': 'T', 'TID_植込': 'T',
    'TID_長椅子': 'r', 'TID_崩れた床': 'x', 'TID_低い壁': 'r', 'TID_荷車': 'r', 'TID_井戸': 'r', 'TID_積み荷': 'r',
    'TID_噴火口': 'x',
    'TID_無し': '#', 'TID_進入不可': '#', 'TID_大岩': '#', 'TID_障害物': '#', 'TID_瓦礫_全戦禁': '#', 'TID_上橋': 'Y',
    'TID_民家': 'B', 'TID_民家入口': 'B', 'TID_建物': 'B', 'TID_風車': 'B', 'TID_建物灯': 'B', 'TID_船体': 'B', 'TID_建造物': 'B',
    'TID_建造物灯': 'B', 'TID_配置物': '#', 'TID_石像': '#', 'TID_祭壇': '#', 'TID_石棺': '#', 'TID_廃墟': 'B', 'TID_大柱': '#',
    'TID_帆柱': '#', 'TID_台座': '#', 'TID_壁': '#', 'TID_柵': '#', 'TID_動物像': '#', 'TID_ソラ像': '#', 'TID_魔法障壁': '#',
'TID_墓地': '#', 'TID_噴気孔': '#', 'TID_篝火': '#', 'TID_篝火消': '#', 'TID_篝火常': '#', 'TID_燭台': '#',
    'TID_邪竜脈': '#', 'TID_扉_破壊不可': 'd',
    'TID_壊れる壁': 'W', 'TID_壊れる壁_HP30': 'W', 'TID_壊れる壁_HP50': 'W', 'TID_破壊可能_HP20': 'W', 'TID_破壊可能_HP30': 'W',
    'TID_破壊可能_HP50': 'W', 'TID_防護柵': 'W', 'TID_雪だるま': 'W', 'TID_干し草': 'W', 'TID_結晶': 'W', 'TID_水晶': 'W',
    'TID_水晶_味方破壊': 'W', 'TID_壊れる壁_HP90_敵のみ': 'W',
    'TID_扉': 'd', 'TID_扉_HP30': 'd', 'TID_宝箱': 'c', 'TID_空宝箱': 'c', 'TID_宝箱_氷結界': 'c', 'TID_屋根': '#',
    'TID_弓砲台': 'L', 'TID_弓砲台_S010': 'L', 'TID_魔砲台': 'O', 'TID_火炎砲台': 'G', 'TID_火炎砲台_M019': 'G',
    'TID_火炎砲台_S013': 'G',
    'TID_進入不可_M026': 'N', 'TID_竜１': 'N', 'TID_竜２': 'N', 'TID_竜３': 'N', 'TID_竜４': 'N', 'TID_竜５': 'N', 'TID_竜６': 'N',
    'TID_竜７': 'N',
}
LETTER['TID_屋根'] = 'Q'          # a roof over a closed room (a terrain layer: it lifts when its group's door opens)
# What lies over a tile at the start (a map's overlaps: Corrin's Dragon Vein terrain, the Corrupted's miasma), by the kind of tile under
# it: open ground (plain, road, floor, sand, stairs) or cover (woods, pillars). Its Def, Avoid and healing add to the tile's, its
# move cost to the tile's on foot and horseback (fliers and dragons add its fly cost: App.TerrainCostData.GetCost).
OVERLAY_LETTER = {
    ('TID_霧_永続', 'open'): 'e', ('TID_霧_永続', 'cover'): 'j', ('TID_水溜まり_永続', 'open'): 'u', ('TID_水溜まり_永続', 'cover'): 'U',
    ('TID_土柱_永続', 'open'): 'z', ('TID_炎上_永続', 'open'): 'i', ('TID_瘴気_永続', 'open'): 'm', ('TID_瘴気_永続', 'cover'): 'D',
    ('TID_氷床_永続', 'open'): 'q',
}
DOOR_FLAG, ROOF_FLAG, FLY_ENABLE = 1, 1024, 16384      # App.TerrainData.Flags
# The emblems' rings on their pedestals (Chapter 22): objects no unit enters.
for _tid in ('シグルド', 'セリカ', 'ミカヤ', 'ロイ', 'リーフ', 'ルキナ', 'リン', 'アイク', 'ベレト', 'カムイ', 'エイリーク'):
    LETTER[f'TID_{_tid}の指輪'] = '#'


def text(label, default=''):
    t = D.text(label, default) if label else default
    return t.replace('[6:3:]', 'Alear') if t else t


def kind_portrait(person):
    """Whether a person is drawn with a kind's portrait (UnitIconID 700-899, not a boss's 8xxBoss): see Names."""
    m = re.match(r'(\d+)(.*)', person['UnitIconID'] or '')
    return bool(m) and 700 <= int(m.group(1)) < 900 and not m.group(2).endswith('Boss')


class Names:
    def __init__(self):
        self.person = {r['Pid']: r for r in D.rows('person')}
        self.job = {r['Jid']: r for r in D.rows('job')}
        self.item = {r['Iid']: r for r in D.rows('item')}
        shown = {}
        for r in self.person.values():
            if r['Name']:
                shown.setdefault(text(r['Name']) or r['Name'], []).append(r)
        # A name several persons share, one of them drawn as a generic soldier or with a kind's portrait: an army's, a role's or a
        # monster's name, so the unit goes by its class. The generic soldiers' bodies are the assets named for soldiers (AID_一般兵,
        # AID_異形兵, AID_幻影兵, AID_レア異形兵); a named character's are its own (AID_Person_チキ, Nel's dragon form AID_エル竜化). The
        # kinds' portraits (UnitIconID 700-899) are the Corrupted's (702Morph, 706MorphDragon), the Fabrications' (713Phantom,
        # 715PhantomDragon) and the soldiers' and villagers' (800..., 850...); the 8xxBoss ones are the named bosses' own. Names are
        # compared as shown: the Phantom Wyverns, Wolves and Dragons have labels of their own that read "Fabrication" too.
        self.generic_names = {s for s, rs in shown.items() if len(rs) > 1 and any(r['Aid'].endswith('兵') or kind_portrait(r) for r in rs)}

    def job_of(self, row):
        p = self.person.get(row['Pid'], {})
        return row.get('Jid') or p.get('Jid', '')

    def class_name(self, jid):
        j = self.job.get(jid)
        return text(j['Name']) if j else jid

    def generic(self, pid):
        p = self.person.get(pid)
        return p is not None and (text(p['Name']) or p['Name']) in self.generic_names

    def name(self, row):
        pid = row['Pid']
        p = self.person.get(pid)
        if p is None:
            return pid
        if self.generic(pid):
            return self.class_name(self.job_of(row))
        return text(p['Name']) or pid

    def item_name(self, iid):
        r = self.item.get(iid)
        return D.item_label(iid) if r and r['Name'] else None

    def level(self, row, d):
        v = row[('LevelN', 'LevelH', 'LevelL')[d]]
        if v not in ('', '0'):
            return int(v)
        p = self.person.get(row['Pid'])
        return int(p['Level']) if p and p['Level'] else 1


def app_tile(t, x, z):
    return [x - t['x'] + 1, z - t['z'] + 1]


def ai_fields(v):
    """An AI slot's parameters ('pos(17,5),0,pos(25,1),0'): split at the commas outside brackets."""
    out, depth, cur = [], 0, ''
    for ch in v or '':
        depth += (ch == '(') - (ch == ')')
        if ch == ',' and depth == 0:
            out.append(cur.strip())
            cur = ''
        else:
            cur += ch
    return out + ([cur.strip()] if cur.strip() else [])


def behaviour(ai, t):
    """(words, looter, goes to, raids) for what a unit's AI sends it to do (its slots: ai.xml defines each routine's commands), or
    None where it only fights. AI_MV_TreasureToEscape goes for the chest in its first field (command 94), then switches its mind to
    AI_MI_Escape and makes for the tile in its third (96) and leaves; AI_MV_VillageToEscape the same for a village (95);
    AI_MV_VillageToAttack goes for its village, then switches its attack to AI_AT_Attack; AI_MV_Escape makes for its tile and leaves.
    AI_AT_Null never attacks; AI_AC_Turn n waits for turn n."""
    (mi, mi_v), (at, _), (mv, mv_v), (ac, ac_v) = ai['mind'], ai['attack'], ai['move'], ai['cause']
    f = ai_fields(mv_v) or ai_fields(mi_v)

    def tile(k):
        m = AI_TILE.fullmatch(f[k]) if len(f) > k else None
        return app_tile(t, int(m.group(1)), int(m.group(2))) if m else None

    def at_(x):
        return f'({x[0]}, {x[1]})'
    quiet = ', never attacking' if at == 'AI_AT_Null' else ''
    out = None
    if mv == 'AI_MV_TreasureToEscape' and tile(0) and tile(2):
        out = (f'goes for the chest at {at_(tile(0))}, empties it, then makes for {at_(tile(2))} and leaves the map{quiet}', True,
               [tile(2)], None)
    elif mv == 'AI_MV_VillageToEscape' and tile(0) and tile(2):
        out = (f'goes for the village at {at_(tile(0))}, razes it, then makes for {at_(tile(2))} and leaves the map{quiet}', True,
               [tile(2)], tile(0))
    elif mi == 'AI_MI_Village' or mv == 'AI_MV_VillageToAttack':
        what = f'the village at {at_(tile(0))}' if tile(0) else 'a village'
        out = (f'goes for {what}, razing it, then attacks', True, None, tile(0) or 'any')
    elif mv == 'AI_MV_Escape' and tile(0):
        out = (f'makes for {at_(tile(0))} and leaves the map{quiet}', False, [tile(0)], None)
    if out and ac == 'AI_AC_Turn' and (ac_v or '').isdigit() and int(ac_v) > 1:
        out = (f'from turn {ac_v}, {out[0]}',) + out[1:]
    return out


def unit_entry(n, u, d, t):
    row = u.row
    force = u.force
    boss = int(row['Flag'] or 0) & LEADER and force == E.FORCE_ENEMY
    generic = n.generic(u.pid)
    kind = 'boss' if boss else ('ally' if force == E.FORCE_ALLY else ('enemy' if generic else 'named'))
    e = {'type': kind, 'name': n.name(row), 'tile': app_tile(t, u.x, u.z), '_pid': u.pid}
    if kind == 'ally' and generic:
        e['generic'] = True
    # A unit the battle creates holds its person's own items (person.xml Items: Jade's Steel Axe, the emblems Fell Xenologue's foes
    # summon), then its placement's (App.Unit.CreateFromDispos: CreateImpl1 adds the person's, SetDispos the placement's, with their
    # drop flags; a skirmish's and a Tempest Trial's foe the same, App.Unit.CreateEncountPost).
    person = n.person.get(u.pid) or {}
    items = [(iid, '') for iid in D.flag_list(person.get('Items', ''))] + [
        (row[f'Item{k}.Iid'], row[f'Item{k}.Drop']) for k in range(1, 7) if row[f'Item{k}.Iid']]
    drops = [n.item_name(i) for i, dr in items if dr == '1' and n.item_name(i)]
    carries = [n.item_name(i) for i, dr in items if dr != '1' and n.item_name(i)]
    if drops:
        e['drops'] = drops
    if carries:
        e['carries'] = carries
    note = f'Lv {n.level(row, d)} {n.class_name(n.job_of(row))}'
    did = behaviour(getattr(u, 'ai', None) or E.Unit(row, '', 0, 0, 0).ai, t)
    if did:
        words, looter, goes, raids = did
        note += f'. {words[0].upper()}{words[1:]}.'
        if looter:
            e['looter'] = True
        if goes:
            e['goesTo'] = goes
        if raids:
            e['_raids'] = raids
    e['note'] = note
    return e


def ordinal(k):
    words = {1: 'next', 2: 'second', 3: 'third', 4: 'fourth', 5: 'fifth', 6: 'sixth', 7: 'seventh', 8: 'eighth', 9: 'ninth',
             10: 'tenth'}
    if k in words:
        return words[k]
    return f"{k}{'th' if 10 <= k % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(k % 10, 'th')}"


def phase_words(phase, kind):
    return f'end of the {PHASE[phase]}' if kind == 'EventEntryTurnEnd' else PHASE[phase]


def joined(words, last='and'):
    words = list(dict.fromkeys(words))
    return words[0] if len(words) == 1 else f"{', '.join(words[:-1])} {last} {words[-1]}"


def turn_words(turns):
    """Turns in words: 'Turn 5', 'Turns 6, 12 and 13', 'Every third turn from 13' (the turns played reach TURNS: it goes on),
    'Turns 3, 5 and 7, then every turn from 9'."""
    turns = sorted(turns)
    step = turns[-1] - turns[-2] if len(turns) > 1 else 0
    k = len(turns) - 1
    while k > 0 and turns[k] - turns[k - 1] == step:
        k -= 1
    head, tail = turns[:k], turns[k:]
    goes_on = len(tail) > 2 and tail[-1] + step > TURNS
    if not goes_on and len(tail) < (3 if step == 1 else 4):
        head, tail = turns, []
    pattern = None
    if tail:
        pattern = f"{EVERY.get(step, f'every {step} turns')} from {tail[0]}" + ('' if goes_on else f' to {tail[-1]}')
    if not head:
        return pattern[0].upper() + pattern[1:]
    items = f"Turn {head[0]}" if len(head) == 1 else f"Turns {joined([str(x) for x in head])}"
    return items + (f', then {pattern}' if pattern else '')


def schedule_words(keys):
    """Placements (turn, phase, kind) in words, a phase at a time: 'Every third turn from 13, player phase'."""
    by = {}
    for turn, phase, kind in keys:
        by.setdefault((phase, kind), []).append(turn)
    parts = [f'{turn_words(sorted(set(ts)))}, {phase_words(p, k)}' for (p, k), ts in by.items()]
    return parts[0] + ''.join(f'; {x[0].lower()}{x[1:]}' for x in parts[1:])


def after_words(keys, clause, parity=False):
    """Placements so many phases after a cause in words: 'At the start of the next player phase after Zephia is defeated', 'At the
    start of each of the next 9 player phases after ...', 'At the start of every player phase after ...' (to the turns' end)."""
    by = {}
    for k, phase, kind in keys:
        by.setdefault((phase, kind), []).append(k)
    parts = []
    for (phase, kind), ks in by.items():
        ks = sorted(set(ks))
        edge = 'end' if kind == 'EventEntryTurnEnd' else 'start'
        run = ks == list(range(ks[0], ks[-1] + 1))
        if parity and len(ks) == 1:
            # The cause comes at turn 0 in the probes: the group waits for a turn as odd or even as its own.
            parts.append(f"At the {edge} of the next {PHASE[phase]} on an {'odd' if ks[0] % 2 else 'even'} turn after {clause}")
        elif len(ks) == 1:
            parts.append(f'At the {edge} of the {ordinal(ks[0])} {PHASE[phase]} after {clause}')
        elif run and ks[-1] + LATE >= TURNS:
            parts.append(f'At the {edge} of every {PHASE[phase]} from the {ordinal(ks[0])} after {clause}')
        elif run and ks[0] == 1:
            parts.append(f'At the {edge} of each of the next {len(ks)} {PHASE[phase]}s after {clause}')
        elif run:
            parts.append(f'At the {edge} of each {PHASE[phase]} from the {ordinal(ks[0])} to the {ordinal(ks[-1])} after {clause}')
        elif len(ks) > 2 and len({b - a for a, b in zip(ks, ks[1:])}) == 1:
            nth = EVERY.get(ks[1] - ks[0], f'every {ks[1] - ks[0]} turns').replace(' turn', f' {PHASE[phase]}')
            parts.append(f'At the {edge} of {nth} from the {ordinal(ks[0])} to the {ordinal(ks[-1])} after {clause}')
        else:
            parts.append(f"At the {edge} of the {joined([ordinal(k) for k in ks])} {PHASE[phase]}s after {clause}")
    return '; '.join(parts)


def tile_rects(tiles, t):
    """Tiles as rectangles in the app's coordinates: [left, bottom, right, top], rows merged where they line up."""
    rows = {}
    for x, z in tiles:
        rows.setdefault(z, []).append(x)
    runs = []
    for z, xs in sorted(rows.items()):
        xs = sorted(xs)
        start = prev = xs[0]
        for x in xs[1:] + [None]:
            if x is not None and x == prev + 1:
                prev = x
                continue
            runs.append((start, prev, z))
            if x is not None:
                start = prev = x
    out = []
    for x1, x2, z in sorted(runs):
        if out and out[-1][0] == x1 and out[-1][2] == x2 and out[-1][3] == z - 1:
            out[-1][3] = z
        else:
            out.append([x1, z, x2, z])
    return [[a - t['x'] + 1, b - t['z'] + 1, c - t['x'] + 1, d - t['z'] + 1] for a, b, c, d in out]


class Clauses:
    """What sets an event off, as a clause ('Zephia is defeated', 'one of your units talks to Céline'): the chapter's people by
    name, a foe with no name of its own by its class and tile. Clauses that share a verb and its object, or a subject and its verb,
    are said once ('one of your units fights the Archer at (18, 15) or the Mage at (13, 15)')."""
    ANY = 'one of your units'

    def __init__(self, n, t, b, present):
        self.n, self.t = n, t
        self.units = {}
        for u in b.units:
            self.units.setdefault(u.pid, []).append(u)
        # Everyone some run of the battle puts on the map: a cause naming anyone else (Chapter 5's fourth platoon's Mage, placed on
        # Hard and Maddening only) can't happen.
        self.present = present

    def who(self, pid):
        if not pid:
            return self.ANY
        name = self.n.name({'Pid': pid, 'Jid': ''})
        us = self.units.get(pid, [])
        if us and (self.n.generic(pid) or name == self.n.class_name(self.n.job_of(us[0].row))):
            tiles = joined([self.at(u.start[0], u.start[1]) for u in us])
            return f'the {name} at {tiles}' if len(us) == 1 else f'the {name}s at {tiles}'
        return name

    def at(self, x, z):
        return f"({int(x) - self.t['x'] + 1}, {int(z) - self.t['z'] + 1})"

    def tile_name(self, x, z, b):
        """What stands on a tile at the start: a layer over it (a breakable wall, a door), or its terrain."""
        tid = next((L['Attr'] for L in self.t['layers'] if L['X'] <= x < L['X'] + L['W'] and L['Y'] <= z < L['Y'] + L['H']),
                   None) or b._terrain_get(int(x), int(z))
        r = next((r for r in D.rows('terrain') if r['Tid'] == tid), None)
        return (text(r['Name']) if r else '').lower() or 'tile'

    def triple(self, ev, b):
        """(subject, verb, object) of what sets the event off; None where it names someone the battle never places."""
        k, a = ev['kind'], ev['args']
        pids = [a[1]] if k in ('EventEntryDie', 'EventEntryEscape', 'EventEntryFixed') else [a[1], a[3]] if k in (
            'EventEntryTalk', 'EventEntryBattleTalk', 'EventEntryBattleBefore', 'EventEntryBattleAfter') else []
        if any(p and p not in self.present for p in pids):
            return None
        if k == 'EventEntryDie':
            return (self.who(a[1]), 'is defeated', '')
        if k == 'EventEntryTalk':
            return (self.who(a[1]), 'talks to', self.who(a[3]))
        if k in ('EventEntryBattleTalk', 'EventEntryBattleBefore', 'EventEntryBattleAfter'):
            # The two sides: a foe named first with no one second is a fight with that foe.
            if a[1] and a[2] == E.FORCE_ENEMY and not a[3]:
                return (self.ANY, 'fights', self.who(a[1]))
            return (self.who(a[1]), 'fights', self.who(a[3])) if a[3] else (self.who(a[1]), 'fights', '')
        if k == 'EventEntryArea':
            return (self.ANY if a[5] in (E.FORCE_PLAYER, -1) else 'a foe', 'enters', 'the marked area')
        if k == 'EventEntryVisit':
            return (f'the village at {self.at(a[1], a[2])}', 'is visited', '')
        if k == 'EventEntryTbox':
            return (f'the chest at {self.at(a[1], a[2])}', 'is opened', '')
        if k == 'EventEntryDestroy':
            name = self.tile_name(a[1], a[2], b)
            visited = any(e['kind'] == 'EventEntryVisit' and (e['args'][1], e['args'][2]) == (a[1], a[2]) for e in b.events)
            if name == 'house' or visited:
                return (f'the village at {self.at(a[1], a[2])}', 'is razed', '')
            return (f'the {name} at {self.at(a[1], a[2])}', 'is broken', '')
        if k == 'EventEntryDoor':
            return (f'the door at {self.at(a[1], a[2])}', 'is opened', '')
        if k == 'EventEntryEscape':
            return (self.who(a[1]), 'escapes', '')
        if k == 'EventEntryFixed':
            return (self.who(a[1]), 'finishes an action', '')
        if k in ('EventEntryReviveBefore', 'EventEntryReviveAfter'):
            return (self.who(a[1]), 'uses a revival stone', '')
        if k in ('EventEntryEngageBefore', 'EventEntryEngageAfter'):
            return (self.who(a[1]) if len(a) > 1 and isinstance(a[1], str) else self.ANY, 'engages', '')
        return None

    def words(self, triples, last='or'):
        """Clauses as one: shared verbs and objects said once."""
        by_object = {}
        for sub, verb, obj in triples:
            subs = by_object.setdefault((verb, obj), [])
            if sub not in subs:
                subs.append(sub)
        by_subject = {}
        for (verb, obj), subs in by_object.items():
            sub = self.ANY if self.ANY in subs else joined(subs, 'or')
            by_subject.setdefault((sub, verb), []).append(obj)
        by_sub = {}
        for (sub, verb), objs in by_subject.items():
            objs = [o for o in objs if o]
            by_sub.setdefault(sub, []).append(' '.join(x for x in (verb, joined(objs, 'or') if objs else '') if x))
        clauses = [f"{sub} {listed(preds, last)}" for sub, preds in by_sub.items()]
        return listed(clauses, last, comma=len(clauses) > 2 or any(',' in x for x in clauses))

    def where(self, tiles, b):
        return f"the {self.tile_name(*tiles[0], b)} at {self.at(*tiles[0])}" if len(tiles) == 1 else 'the marked area'

    def cause(self, c, b):
        """One cause as a clause, or None where it can't happen."""
        kind = c[0]
        if kind == 'ai':
            return None if c[1] not in self.present else f'{self.who(c[1])} starts to move'
        if kind == 'ai-all':
            return f"{joined([self.who(p) for p in c[1]])} have {'both' if len(c[1]) == 2 else 'all'} started to move"
        if kind == 'event':
            tr = self.triple(b.events[c[1]], b)
            return self.words([tr]) if tr else None
        if kind == 'at':
            tr = self.triple(b.events[c[1]], b)
            return f'{self.words([tr])} in {self.where(c[3], b)}' if tr else None
        if kind == 'stand':
            return f'{self.who(c[2])} reaches {self.where(c[3], b)}'
        if kind in ('clear', 'hold'):
            ev = b.events[c[1]]
            tr = None if ev['kind'] in E.TURN_KINDS else self.triple(ev, b)
            if ev['kind'] not in E.TURN_KINDS and not tr:
                return None
            if kind == 'clear':
                gone = [self.who(u.pid) for u in (b._unit_at(x, z) for x, z in c[2]) if u is not None]
                verb = 'leaves its tile or is defeated' if c[3] == 'or' or len(gone) == 1 else 'leave their tiles or are defeated'
                what = f'{joined(gone, c[3])} {verb}'
            else:
                what = f"your units stand on {joined([self.at(x, z) for x, z in c[2]])}"
            if tr:
                return f"{self.words([tr])} {'once' if kind == 'clear' else 'while'} {what}"
            return what
        evs = [b.events[i] for i in c[1]]
        if all(e['kind'] == 'EventEntryTalk' for e in evs):
            return f"your units have talked to {joined([self.who(e['args'][3]) for e in evs])}"
        if all(e['kind'] == 'EventEntryDie' for e in evs):
            return f"{joined([self.who(e['args'][1]) for e in evs])} are all defeated"
        trs = [self.triple(e, b) for e in evs]
        if all(x and x[0].startswith('the ') and ' at ' in x[0] for x in trs) and len({(x[0].split(' at ')[0], x[1]) for x in trs}) == 1:
            thing, verb = trs[0][0].split(' at ')[0], trs[0][1]
            done = {'is broken': 'broken', 'is razed': 'razed', 'is visited': 'visited', 'is opened': 'opened'}.get(verb, verb)
            return f"{thing}s at {joined([x[0].split(' at ', 1)[1] for x in trs])} are all {done}"
        return self.words([x for x in trs if x], 'and') + ' (all of them)'

    def causes(self, cs, b):
        """Several causes, any of which does it: their clauses as one."""
        trs = [self.triple(b.events[c[1]], b) for c in cs if c[0] == 'event']
        parts = [x for x in ([self.words([x for x in trs if x])] if any(trs) else []) + [self.cause(c, b) for c in cs if c[0] != 'event']
                 if x]
        return listed(parts, 'or', comma=len(parts) > 1 and any(' or ' in x for x in parts))


def listed(parts, last, comma=False):
    """Clauses joined: 'A, B or C'; with a comma before the last where a clause has commas of its own (or `comma`)."""
    parts = list(dict.fromkeys(parts))
    if len(parts) > 1 and (comma or any(',' in x for x in parts)):
        return ', '.join(parts[:-1]) + f', {last} ' + parts[-1]
    return joined(parts, last)


class Snap:
    """A unit as it stood once the opening was over."""
    def __init__(self, u):
        self.row, self.group, self.pid, self.x, self.z, self.force = u.row, u.group, u.pid, u.x, u.z, u.force
        self.on_map = u.on_map
        self.came_from = getattr(u, 'came_from', None)
        self.ai = dict(u.ai)
        self.unit = u


def play(name, d, army_level=None):
    b = E.battle(name, d, army_level)
    b.snapshot = [Snap(u) for u in b.units]
    b.run_turns(TURNS)
    return b


def probe(name, d, army_level, cause, after=0):
    """The battle played with a cause brought about at the start, or after `after` turns: an event's moment (Battle.happen), a
    unit's AI started, a unit standing on a tile (for an event that waits for it there), or several of these at once. The battle
    and the log entry its effects start from."""
    b = E.battle(name, d, army_level)
    b.run_turns(after)
    mark = len(b.log)
    kind = cause[0]
    if kind == 'ai':
        b.active.add(cause[1])
    elif kind == 'ai-all':
        b.active |= set(cause[1])
    elif kind in ('at', 'stand'):
        u = b._unit(cause[2])
        if u is not None:
            u.x, u.z = cause[3][0]
    elif kind == 'clear':
        for x, z in cause[2]:
            u = b._unit_at(x, z)
            if u is not None:
                b._delete(u)
    elif kind == 'hold':
        yours = [u for u in b._force_units(E.FORCE_PLAYER) if u.pid == E.LORD] + [
            u for u in b._force_units(E.FORCE_PLAYER) if u.pid != E.LORD]
        for (x, z), u in zip(cause[2], yours):
            u.x, u.z = x, z
    one = (cause[1],) if kind in ('event', 'at') or (kind in ('clear', 'hold') and b.events[cause[1]]['kind'] not in E.TURN_KINDS) else ()
    for i in one or (cause[1] if kind == 'all' else ()):
        b.happen(b.events[i])
    b.run_turns(TURNS, first=after + 1)
    return b, mark


def placements(b, mark=0):
    """What the battle placed after log entry `mark`, by group: (turn, phase, kind, units) at a turn, ('now', ...) by the cause. The
    terrain one moment sets (a village razed to ruins, Chapter 16's tide, Chapter 22's ring pedestals cleared) is a group of its own,
    keyed ('terrain', its tiles and what each becomes)."""
    out = {}
    sets = {}
    for at, kind, data in b.log[mark:]:
        if at[0] not in ('turn', 'event'):
            continue
        key = (at[1], at[2], at[3]) if at[0] == 'turn' else ('now', None, None)
        if kind == 'dispos' and data['units']:
            out.setdefault(data['group'], []).append((key, data['units']))
        elif kind == 'terrain':
            sets.setdefault(at, (key, {}))[1][data['tile']] = data['tid']
    for key, tiles in sets.values():
        if tiles:
            out.setdefault(('terrain', tuple(sorted(tiles.items()))), []).append((key, None))
    return out


def standing(b, ev):
    """For an event whose condition reads where a unit stands (Chapter 22's emblems appear once Alear ends an action near their
    rings; Chapter 9's reinforcements once Kagetsu reaches the fort): the unit and the tiles where it holds."""
    pos = sorted(r[4:] for r in b.condition_reads(ev) if r.startswith('pos:'))
    for pid in pos:
        tiles = b.where(ev, pid)
        if tiles:
            return pid, tuple(tiles)
    return None


def on_tiles(b, ev):
    """For an event whose condition reads who stands on some tiles (Chapter 11's Ivy waits for her escape tiles to be clear, The Lonely
    Heir's switches for your units): ('clear', tiles, 'or'/'and') where emptying them makes it hold (any one, or all), ('hold',
    tiles) where your units on them do; None otherwise, or where it holds already."""
    tiles = sorted({tuple(int(v) for v in r[5:].split(',')) for r in b.condition_reads(ev) if r.startswith('tile:')})
    if not tiles or b.holds_with(ev):
        return None
    if b.holds_with(ev, empty=tiles):
        return ('clear', tuple(tiles), 'or' if any(b.holds_with(ev, empty=[x]) for x in tiles) else 'and')
    if b.holds_with(ev, mine=tiles):
        return ('hold', tuple(tiles))
    return None


def arrivals(name, d, level, b, n, t):
    """What arrives after the start, and when: the groups the turns place with nothing else happening, and what each of the
    chapter's events (a defeat, a talk, a fight, an area, a village...), each unit's AI starting, a unit reaching the tiles an event
    waits for, or a set of like events brings on or holds back. [(group, when, units, areas)], and what the villages and chests
    give: {(kind, tile): items}."""
    base_places = placements(b)
    base = {g: [k for k, _ in es if k[0] != 'now'] for g, es in base_places.items()}
    first = {g: es[0][1] for g, es in base_places.items()}
    events = b.events
    causes = []
    for ev in events:
        if ev['kind'] in E.TURN_KINDS:
            continue
        spot, held = standing(b, ev), on_tiles(b, ev)
        causes.append(('at', ev['index'], *spot) if spot else (held[0], ev['index'], *held[1:]) if held else ('event', ev['index']))
    asked = sorted(x for x in b.ai_asked if x)
    causes += [('ai', pid) for pid in asked]
    like = {}
    for ev in events:
        if ev['kind'] not in E.TURN_KINDS:
            like.setdefault((ev['kind'], id(ev['args'][0])), []).append(ev['index'])
    causes += [('all', tuple(ix)) for ix in like.values() if len(ix) > 1]
    if len(asked) > 1:
        causes.append(('ai-all', tuple(asked)))
    # A turn event whose condition waits for a unit on a tile (Chapter 9's fort): that unit standing there.
    for ev in events:
        if ev['kind'] in E.TURN_KINDS and not ev['runs']:
            spot, held = standing(b, ev), on_tiles(b, ev)
            if spot:
                causes.append(('stand', ev['index'], *spot))
            elif held:
                causes.append((held[0], ev['index'], *held[1:]))
    now, later, until, objects, ran, present = {}, {}, {}, {}, set(), {u.pid for u in b.units}
    results = []
    for c in causes:
        try:
            pb, mark = probe(name, d, level, c)
        except E.LuaError:
            continue
        ran |= {ev['index'] for ev in pb.events if ev['runs']}
        present |= {u.pid for u in pb.units}
        results.append((c, pb, mark))
    clauses = Clauses(n, t, b, present)
    seen, seen_causes = {}, [c for c, _, _ in results]
    retargets = {}
    # The script's functions that set a unit's AI.
    ai_funcs = {m.group(1) for m in re.finditer(r'(?ms)^function\s+([^\s(]+)\s*\(.*?^end', D.script(name)) if 'AiSetSequence' in m.group(0)}
    for c, pb, mark in results:
        # A cause that sets a unit's AI to a looter's or a runner's routine (Chapter 4: the bandit makes for the other village once
        # the one it was after is visited): said on that unit.
        log = pb.log[mark:]
        # Its AI change may be for someone who comes later (Chapter 4's bandit, on turn 2): brought about later too, where the event's
        # function sets an AI.
        fn = events[c[1]]['args'][0] if c[0] in ('event', 'at', 'clear', 'hold') else None
        if getattr(fn, 'name', None) in ai_funcs:
            lb, lmark = probe(name, d, level, c, after=LATE)
            log = log + lb.log[lmark:]
        for at, kind, data in log:
            if kind == 'ai' and at[0] == 'event' and clauses.cause(c, b):
                did = behaviour(data['unit'].ai, t)
                if did:
                    line = f"When {clauses.cause(c, b)}, it {did[0]} instead."
                    if line not in retargets.setdefault(data['unit'].pid, []):
                        retargets[data['unit'].pid].append(line)
        got = placements(pb, mark)
        single = ([('event', i) for i in c[1]] + [('at', i) for i in c[1]]) if c[0] == 'all' else (
            [('ai', p) for p in c[1]] if c[0] == 'ai-all' else [])
        # In the order each group first comes (a set's order changes from run to run, and the groups' numbers with it).
        for g in dict.fromkeys([*base, *got]):
            keys = [k for k, _ in got.get(g, [])]
            seen[c, g] = keys
            if any(seen.get((y, g)) == keys for x in single for y in seen_causes
                   if y[0] in ('event', 'at', 'clear', 'hold', 'ai') and x[0] in ('event', 'at', 'ai') and y[1] == x[1]):
                continue
            if any(k[0] == 'now' for k in keys):
                now.setdefault(g, {})[c] = next(us for k, us in got[g] if k[0] == 'now')
                first.setdefault(g, now[g][c])
            extra = list((Counter(k for k in keys if k[0] != 'now') - Counter(base.get(g, []))).elements())
            if extra:
                lb, lmark = probe(name, d, level, c, after=LATE)
                late_keys = [k for k, _ in placements(lb, lmark).get(g, []) if k[0] != 'now']
                late = sorted((Counter(late_keys) - Counter(k for k in base.get(g, []) if k[0] > LATE)).elements())
                moved = sorted((k[0] + LATE, k[1], k[2]) for k in extra if k[0] + LATE <= TURNS)
                parity = False
                if late != moved:
                    eb, emark = probe(name, d, level, c, after=LATE - 1)
                    even = sorted((Counter(k for k, _ in placements(eb, emark).get(g, []) if k[0] != 'now')
                                   - Counter(k for k in base.get(g, []) if k[0] > LATE - 1)).elements())
                    parity = even == sorted((k[0] + LATE - 1, k[1], k[2]) for k in extra if k[0] + LATE - 1 <= TURNS)
                later.setdefault(g, {})[c] = (sorted(extra), late == moved or parity, parity)
                first.setdefault(g, next(us for k, us in got[g] if k in extra))
            if Counter(base.get(g, [])) - Counter(keys):
                until.setdefault(g, []).append(c)
        if c[0] in ('event', 'at', 'clear', 'hold') and events[c[1]]['kind'] in ('EventEntryVisit', 'EventEntryTbox'):
            ev = events[c[1]]
            tile = tuple(app_tile(t, int(ev['args'][1]), int(ev['args'][2])))
            for at, kind, data in pb.log[mark:]:
                if kind == 'item' and at[0] == 'event':
                    iid = data['iid']
                    objects.setdefault((ev['kind'], tile), set()).add(
                        n.item_name(iid) or (iid.replace('IID_', '').replace('G', ' gold') if 'G' in iid else iid))
    # A turn event nothing sets off whose condition reads more than the script's variables, the difficulty and the turn (how many
    # foes are left, a unit's state): what it places comes after an event the chapter's checks decide.
    for ev in events:
        if ev['kind'] not in E.TURN_KINDS or ev['runs'] or ev['index'] in ran:
            continue
        if b.condition_reads(ev) <= E.DECIDED:
            continue
        pb, mark = probe(name, d, level, ('all', (ev['index'],)))
        for g, es in placements(pb, mark).items():
            if g not in base and g not in now and g not in later:
                now.setdefault(g, {})[('vague', ev['index'])] = es[0][1]
                first.setdefault(g, es[0][1])
    out = []
    for g in first:
        parts = []
        if base.get(g):
            stop = [c for c in until.get(g, []) if clauses.cause(c, b)]
            parts.append(schedule_words(base[g]) + (f', until {clauses.causes(stop, b)}' if stop else ''))
        whens = [c for c in now.get(g, {}) if c[0] != 'vague' and clauses.cause(c, b)]
        if whens:
            parts.append(f'When {clauses.causes(whens, b)}')
        if any(c[0] == 'vague' for c in now.get(g, {})):
            parts.append('After an event in the chapter')
        rel, fixed = {}, {}
        for c, (keys, moves, parity) in later.get(g, {}).items():
            if not clauses.cause(c, b):
                continue
            if moves:
                rel.setdefault((tuple(keys), parity), []).append(c)
            else:
                fixed.setdefault(tuple(keys), []).append(c)
        for keys, cs in fixed.items():
            parts.append(f'{schedule_words(keys)}, once {clauses.causes(cs, b)}')
        for (keys, parity), cs in rel.items():
            parts.append(after_words(keys, clauses.causes(cs, b), parity))
        if not parts:
            continue
        when = parts[0] + ''.join(f'; or {p[0].lower()}{p[1:]}' for p in parts[1:])
        # The areas its time names: those whose entry brings it in, and those whose entry stops it ("until one of your units enters
        # the marked area": Soren's Divine Paralogue).
        rects = []
        stops = [c for c in until.get(g, []) if clauses.cause(c, b)] if base.get(g) else []
        for c in list(now.get(g, {})) + list(later.get(g, {})) + stops:
            if c[0] == 'event' and events[c[1]]['kind'] == 'EventEntryArea':
                a = events[c[1]]['args']
                x1, z1, x2, z2 = (int(v) for v in a[1:5])
                r = {'who': 'player', 'rect': [x1 - t['x'] + 1, z1 - t['z'] + 1, x2 - t['x'] + 1, z2 - t['z'] + 1]}
                if r not in rects:
                    rects.append(r)
            elif c[0] in ('at', 'stand') and len(c[3]) > 1:
                u = b._unit(c[2])
                who = 'enemy' if u is not None and u.force == E.FORCE_ENEMY else 'player'
                for rect in tile_rects(c[3], t):
                    r = {'who': who, 'rect': rect}
                    if r not in rects:
                        rects.append(r)
        out.append((g, when, first.get(g), rects or None))
    return out, objects, retargets


def own_at_start(b):
    """Who is yours in a battle's first turn: placed on your side as it starts or by its opening, or joining by then (Chapter 8's
    Diamant and Amber, right after the battle starts): {pid: 'start'}; a join on a later turn (Chapter 3's Firenese army): 'later'."""
    out = {}
    for at, kind, data in b.log:
        first = at[0] in ('start', 'opening') or (at[0] == 'turn' and at[1] == 1)
        if kind == 'dispos':
            # Chapter 1's Alear steps in on its first turn ('Hero', placed by its turn 1 event).
            for u in data['units']:
                if u.force == E.FORCE_PLAYER and u.pid:
                    out.setdefault(u.pid, 'start' if first else 'later')
        elif kind == 'join' and data['pid']:
            out.setdefault(data['pid'], 'start' if first else 'later')
    return out


@functools.lru_cache(maxsize=None)
def script_joins():
    """Who each battle has join your army, by script (UnitJoin: its own arguments, or the `pid` it's handed: Chapter 6's Yunaka): a
    battle's script and its bond scene's (`m009_kizuna`) count for that battle; the Somniel's for the battle they wait for
    (HubIsCompleteChapter: Fell Xenologue's army joins once its last chapter is cleared). {battle: {pid: 'battle' or 'somniel'}}."""
    out = {}
    folder = os.path.join(D.ROMFS, 'scripts')
    for f in sorted(os.listdir(folder)):
        src = open(os.path.join(folder, f), encoding='utf-8-sig').read()
        key = f[:-4].lower()
        for m in re.finditer(r'UnitJoin\(([^)]*)\)', src):
            if '--' in src[src.rfind('\n', 0, m.start()) + 1:m.start()]:
                continue
            body = src[src.rfind('\nfunction', 0, m.start()):m.start()]
            pids = re.findall(r'"(PID_[^"]+)"', m.group(1))
            if not pids and m.group(1).strip() == 'pid':
                pids = re.findall(r'pid\s*=\s*"(PID_[^"]+)"', body)[-1:]
            own = re.match(r'([mseg]\d{3})', key)
            hub = re.findall(r'HubIsCompleteChapter\(\s*"([A-Z]\d{3})"\s*\)', body)
            battle = own.group(1) if own else hub[-1].lower() if hub else None
            if battle:
                for p in pids:
                    out.setdefault(battle, {}).setdefault(p, 'battle' if own else 'somniel')
    return out


def xeno_alias(n, pid):
    """The name Fell Xenologue's own persons with this person's portrait go by, where it isn't the person's own (UnitIconID: Rafal's
    049Il is Nil's, the name he has through Fell Xenologue until its last scene gives his own: e006 MID_ED1)."""
    p = n.person[pid]
    names = Counter(text(r['Name']) for r in n.person.values()
                    if re.match(r'PID_E\d{3}_', r['Pid']) and r['Name'] and r['UnitIconID'] == p['UnitIconID'])
    alias = names.most_common(1)[0][0] if names else None
    return alias if alias and alias != text(p['Name']) else None


OWN_SEEN = set()


def own_kits(name, map_id, n, starters, sources):
    """Your units' own gear, counted once, in the battle where each first becomes yours: placed on your side (Chapter 1's Alear and
    Vander) or joining by its scripts (script_joins: Chapter 3's Firenese army). It carries its placement's items there, or, with
    none, its person's (person.xml Items: Nel's after Fell Xenologue). A unit that joins after the battle's first turn counts from the
    next chapter; one the Somniel's script has join once the battle is cleared says so, with the name Fell Xenologue knew it by where
    that's another (xeno_alias: "Rafal (Nil)"). Fell Xenologue's army (persons of its own, PID_E00n_...) and the Prologue's Alear stay
    in their battles."""
    pids = dict(starters or {})
    joins = script_joins().get(name.lower(), {})
    for pid in joins:
        pids.setdefault(pid, 'later')
    rows = {}
    for _, rs in D.dispos(name):
        for r in rs:
            rows.setdefault(r['Pid'], r)
    for pid, when in pids.items():
        if pid in OWN_SEEN or re.match(r'PID_[A-Z]\d{3}_', pid) or pid not in n.person:
            continue
        OWN_SEEN.add(pid)
        r = rows.get(pid)
        iids = [r[f'Item{k}.Iid'] for k in range(1, 7) if r[f'Item{k}.Iid']] if r else []
        if not iids:
            iids = D.flag_list(n.person[pid]['Items'])
        who = n.name(r) if r else text(n.person[pid]['Name'])
        words = f'Carried by {who}'
        if joins.get(pid) == 'somniel':
            alias = xeno_alias(n, pid)
            story = ROUTE['E'] if name.upper() == XENO[-1] else text(f'MCID_{name.upper()}_PREFIX')
            words = f"Carried by {who}{f' ({alias})' if alias else ''}, who joins at the Somniel once {story} is cleared"
        for iid in iids:
            item = n.item_name(iid)
            if item:
                add_source(sources, item, map_id, 'kit' if when == 'start' else 'kit-later', words)


def end_gifts(name, n, t):
    """What the battle's end gives: its script's MapEnding and Ending, then its bond scene's (`<map>_kizuna`, the walk about the
    battlefield after it: its MapOpening, MapEnding and Ending; what its talks give, its Ending gives if they haven't: Chapter 12's
    villagers), on each difficulty, with the conditions the scripts check: a unit's death flag (EventEntryDie: given only if that unit
    survives) and how many green units are left (Paralogue 1: one thing if any is left, more if none is defeated).
    [(iid, the person it's given to or None, words, difficulties or None)]."""
    kizuna = name.lower() + '_kizuna'
    has_kizuna = os.path.exists(os.path.join(D.ROMFS, 'scripts', kizuna + '.lua'))
    if 'ItemGain' not in D.script(name.lower()) and not (has_kizuna and 'ItemGain' in D.script(kizuna)):
        return []

    def ending(d, setup):
        b = E.battle(name, d)
        setup(b)
        # The bond scene's own map isn't a skirmish's (Chapter 12's checks it before giving).
        b.lua.globals['HubIsEncountMap'] = lambda *a: False
        b.at = ('end',)
        mark = len(b.log)
        b.call('MapEnding')
        b.call('Ending')
        if has_kizuna:
            b._include(kizuna)
            for f in ('Startup', 'MapOpening', 'MapEnding', 'Ending'):
                b.call(f)
        return {(data['iid'], data['unit']) for at, kind, data in b.log[mark:] if kind == 'item'}

    def deaths(b, ev):
        """The ways a death event can happen before the end: that unit defeated, or (one for any green unit) one or every one."""
        pid, force = ev['args'][1], ev['args'][2]
        if pid:
            u = b._unit(pid)
            return [('dies', pid)] if u is not None and u.force != E.FORCE_ENEMY else []
        return [('one-green',), ('all-green',)] if force == E.FORCE_ALLY else []

    def setup_for(index, how):
        def setup(b):
            ev = b.events[index]
            if how[0] == 'dies':
                b.happen(ev)
            else:
                for u in list(b._force_units(E.FORCE_ALLY))[:1 if how[0] == 'one-green' else None]:
                    if b.condition(ev):
                        b.fire(ev, actor=u)
                    b._delete(u)
        return setup

    found = {}
    try:
        for d, dname in enumerate(DIFFS):
            first = E.battle(name, d)
            ways = [(ev['index'], how) for ev in first.registered('EventEntryDie') for how in deaths(first, ev)]
            given = ending(d, lambda b: None)
            lost = {how: given - ending(d, setup_for(i, how)) for i, how in ways}
            for iid, pid in given:
                conds = []
                green = ('one-green',) in lost and (iid, pid) in lost[('one-green',)]
                for how, gone in lost.items():
                    if how[0] != 'dies' or (iid, pid) not in gone:
                        continue
                    u = first._unit(how[1])
                    if green and u.force == E.FORCE_ALLY:
                        continue    # said by "no green unit is defeated"
                    who = n.name(u.row)
                    if n.generic(how[1]):
                        x, y = app_tile(t, u.x, u.z)
                        who = f'the {who} at ({x}, {y})'
                    conds.append(f'{who} survives')
                if green:
                    conds.append('no green unit is defeated')
                elif ('all-green',) in lost and (iid, pid) in lost[('all-green',)]:
                    conds.append('a green unit is left at the end')
                to = f' to {text(n.person[pid]["Name"])}' if pid in n.person else ''
                words = f'Given{to} after the battle' + (f" if {' and '.join(conds)}" if conds else '')
                found.setdefault((iid, pid, words), []).append(dname)
    except E.LuaError as e:
        print(f'{name}: the end scripts stopped: {e}')
    return [(iid, pid, words, None if len(ds) == len(DIFFS) else ds) for (iid, pid, words), ds in found.items()]


def fired(name, d, i, by_lord=True):
    """A battle with its event i brought about: by the lord (Battle.happen), or by another of your units (a deployment slot's)."""
    b = E.battle(name, d)
    if by_lord:
        b.happen(b.events[i])
    else:
        b.fire(b.events[i], actor=next((u for u in b._force_units(E.FORCE_PLAYER) if u.pid != LORD), None))
    return b


def with_unit(name, d, pid):
    """The battle played until a unit is on the map and not yet yours: at the start, else once the turns place it (Paralogue 1's Jean,
    on turn 1), else once the event that places it has happened, brought about by the lord or another of your units (Paralogue 2's
    Anna, out of a chest: opened by Alear, she joins at once). None where nothing does."""
    b = E.battle(name, d)
    for turn in range(1, TURNS + 1):
        if b._unit(pid) is not None:
            return b
        b.run_turns(turn, first=turn)
    if b._unit(pid) is not None:
        return b
    for ev in E.battle(name, d).events:
        if ev['kind'] in E.TURN_KINDS or ev['kind'] == 'EventEntryTalk':
            continue
        for by_lord in (True, False):
            try:
                pb = fired(name, d, ev['index'], by_lord)
            except E.LuaError:
                continue
            u = pb._unit(pid)
            if u is not None and u.force != E.FORCE_PLAYER:
                return pb
    return None


# What the lord does to an event's tile, where the event has a recruit join at once only when it's the lord who does it.
LORD_DOES = {'EventEntryTbox': 'opens the chest at', 'EventEntryVisit': 'visits the village at', 'EventEntryDoor': 'opens the door at'}


def talk_recruits(name, d, t):
    """Who the chapter's talks recruit (EventEntryTalk: its function, the talker, the talker's army, the one talked to, its army, ...,
    its condition), each talk brought about as Battle.happen does with the one talked to on the map: {pid: (talkers, emblems, acts)},
    the talkers in the script's order ('' for any of your units), the emblems the talk binds to the recruit (UnitSetGodUnit: Chapter
    15's talk gives Seadall Corrin) and what else of the lord's has the recruit join at once ('opens the chest at (14, 4)': Paralogue
    2's Anna, whose chest opened by anyone else leaves her green). A talk with someone already yours (Chapter 9's with Jade once she's
    joined) recruits no one."""
    out = {}
    for ev in E.battle(name, d).registered('EventEntryTalk'):
        talker, target = ev['args'][1], ev['args'][3]
        b = with_unit(name, d, target) if target else None
        if b is None:
            continue
        mark = len(b.log)
        try:
            if not b.happen(b.events[ev['index']]):
                continue
        except E.LuaError:
            continue
        log = b.log[mark:]
        if not any(kind == 'join' and data['pid'] == target for _, kind, data in log):
            continue
        talkers, gods, acts = out.setdefault(target, ([], [], []))
        if talker not in talkers:
            talkers.append(talker)
        for _, kind, data in log:
            if kind == 'god' and data['pid'] == target and data['gid'] not in gods:
                gods.append(data['gid'])
    for target, (_, _, acts) in out.items():
        for ev in E.battle(name, d).events:
            if ev['kind'] not in LORD_DOES:
                continue
            joins = []
            for by_lord in (True, False):
                try:
                    pb = fired(name, d, ev['index'], by_lord)
                except E.LuaError:
                    joins.append(None)
                    continue
                joins.append(any(kind == 'join' and data['pid'] == target for at, kind, data in pb.log if at[0] == 'event'))
            if joins == [True, False]:
                x, y = app_tile(t, int(ev['args'][1]), int(ev['args'][2]))
                acts.append(f"{LORD_DOES[ev['kind']]} ({x}, {y})")
    return out


def end_joins(name, d):
    """Who the battle's end has join your army when no talk has (Chapter 9's Jade: m009_kizuna's Ending joins her if she survives and
    isn't yours yet): the end played as end_gifts plays it, its bond scene (Startup, Opening, MapOpening, MapEnding, Ending) on a map
    that holds your army alone, as the walk about the battlefield does (a green unit left on the battlefield isn't in it: UnitIsExist
    is false), then again after each death the script registers for one who joins. {pid: True where only a survivor joins}."""
    kizuna = name.lower() + '_kizuna'
    has_kizuna = os.path.exists(os.path.join(D.ROMFS, 'scripts', kizuna + '.lua'))

    def ended(setup=None):
        b = E.battle(name, d)
        if setup:
            setup(b)
        b.lua.globals['HubIsEncountMap'] = lambda *a: False
        b.at = ('end',)
        mark = len(b.log)
        b.call('MapEnding')
        b.call('Ending')
        if has_kizuna:
            for u in b.units:
                if u.force != E.FORCE_PLAYER:
                    u.on_map = False
            b._include(kizuna)
            for f in ('Startup', 'Opening', 'MapOpening', 'MapEnding', 'Ending'):
                b.call(f)
        return {data['pid'] for at, kind, data in b.log[mark:] if kind == 'join' and data['pid']}
    try:
        first = E.battle(name, d)
        out = {}
        for pid in ended():
            deaths = [ev['index'] for ev in first.registered('EventEntryDie') if ev['args'][1] == pid]
            out[pid] = any(pid not in ended(lambda b, i=i: b.happen(b.events[i])) for i in deaths)
        return out
    except E.LuaError as e:
        print(f'{name}: the end scripts stopped: {e}')
        return {}


def pronoun(n, pid):
    return {'1': 'he', '2': 'she'}.get((n.person.get(pid) or {}).get('Gender'), 'it')


def talk_words(n, pid, talkers, gods, acts, survivor):
    """A talk recruit in words, as Awakening's maps give one: 'Recruit: talk with Alear or Diamant', then how the unit joins besides:
    with what the talk binds to it ('he joins with Emblem Corrin'), at once where the lord does something else ('she joins at once if
    Alear opens the chest at (14, 4)') and after the battle where its end has the unit join anyway (`survivor`: True if only alive, None
    where it doesn't)."""
    names = {r['Gid']: r for r in D.rows('god')}
    words = 'Recruit: talk with ' + joined([n.name({'Pid': p, 'Jid': ''}) if p else 'any of your units' for p in talkers], 'or')
    she = pronoun(n, pid)
    ways = [f"with Emblem {text(names[gid]['Mid'])}" for gid in gods if gid in names]
    if acts:
        ways.append(f"at once if {n.name({'Pid': LORD, 'Jid': ''})} {joined(acts, 'or')}")
    if survivor is not None:
        ways.append('after the battle anyway' + (f' if {she} survives' if survivor else ''))
    return words + (f"; {she} joins {', and '.join(ways)}" if ways else '')


# The variables that win and lose the battle once set (App.MapSituation.IsComplete reads 勝利, SetComplete sets it; IsGameOver reads
# 敗北, SetGameOver sets it): Chapter 11's and 15's escapes set the first, Paralogue 15's the second.
WIN_VAR, LOSE_VAR = '勝利', '敗北'


def escaper(n, b, clauses, pid):
    """Who an escape names, as the game's rule texts name units: a named unit by its name; a generic one by its class and what it alone
    of the map's units carries off (Paralogue 15's Barbarian carrying the Pact Ring), else by its tile ('the Barbarian at (15, 12)')."""
    if not n.generic(pid):
        return n.name({'Pid': pid, 'Jid': ''})
    def dropped(u):
        return [n.item_name(u.row[f'Item{k}.Iid']) for k in range(1, 7) if u.row[f'Item{k}.Iid'] and u.row[f'Item{k}.Drop'] == '1']
    mine = [i for u in b.units if u.pid == pid and u.on_map for i in dropped(u) if i]
    others = {i for u in b.units if u.pid != pid and u.on_map for i in dropped(u)}
    alone = [i for i in mine if i not in others]
    if alone:
        u = next(u for u in b.units if u.pid == pid and u.on_map)
        return f'the {n.class_name(n.job_of(u.row))} carrying the {alone[0]}'
    return clauses.who(pid)


def lost_by(defeat, whos):
    """The game's loss text with who loses the battle by escaping named: its own 'foe escapes' (Paralogue 15's MID_RULE_S015_LOSE)
    made that unit, or the clause added where the text doesn't say it."""
    clause = f"{joined(whos, 'or')} escapes"
    if 'foe escapes' in defeat:
        return defeat.replace('foe escapes', clause, 1)
    return f"{defeat.rstrip('. ')}, or {clause}."


def escape_goals(name, n, t, b, talks):
    """The tiles a unit escapes by to win, as objectives: an escape event (EventEntryEscape: its function, the tile, the unit, its
    condition) whose function sets the win variable (Chapter 11's Alear, Chapter 15's Seadall), the lord's 'Escape' and another's
    'Where Seadall escapes'. One whose condition holds only once another of the chapter's events has happened says so: 'once he has
    joined you' where that's the talk that recruits him (Chapter 15's: its escape at the start does nothing, and the doors the talk
    closes shut it). An escape whose function sets the loss variable instead names its unit for the loss text, no tiles outlined (the
    user's call: Paralogue 15's Barbarian carrying the Pact Ring off): (objectives, [who loses it by escaping])."""
    present = {u.pid for u in b.units}
    clauses = Clauses(n, t, b, present)
    goals, losses = {}, []
    for ev in b.registered('EventEntryEscape'):
        x, z, pid = int(ev['args'][1]), int(ev['args'][2]), ev['args'][3]
        pb = E.battle(name, 0)
        try:
            pb.fire(pb.events[ev['index']], actor=pb._unit(pid))
        except E.LuaError:
            continue
        if pb.vars.get(LOSE_VAR) == 1 and pb.vars.get(WIN_VAR) != 1:
            who = escaper(n, b, clauses, pid)
            if who not in losses:
                losses.append(who)
            continue
        if pb.vars.get(WIN_VAR) != 1:
            continue
        once = ''
        fresh = E.battle(name, 0)
        if not fresh.condition(fresh.events[ev['index']]):
            for other in b.events:
                if other['kind'] in E.TURN_KINDS or other['kind'] == 'EventEntryEscape':
                    continue
                pb = E.battle(name, 0)
                try:
                    pb.happen(pb.events[other['index']])
                    holds = pb.condition(pb.events[ev['index']])
                except E.LuaError:
                    continue
                if holds:
                    recruits = other['kind'] == 'EventEntryTalk' and other['args'][3] == pid and pid in talks
                    said = clauses.cause(('event', other['index']), b)
                    once = f', once {pronoun(n, pid)} has joined you' if recruits else f', once {said}' if said else ''
                    break
        who = 'Escape' if pid == LORD else f"Where {n.name({'Pid': pid, 'Jid': ''})} escapes"
        tiles = goals.setdefault(who + once, [])
        if app_tile(t, x, z) not in tiles:
            tiles.append(app_tile(t, x, z))
    return [{'type': 'escape', 'tiles': tiles, 'label': label} for label, tiles in goals.items()], losses


def start_units(b):
    """What stands on the map once the opening is over: the start's groups and what the opening places (Chapter 10's army)."""
    opening = {id(u) for at, kind, data in b.log if kind == 'dispos' and at[0] in ('start', 'opening') for u in data['units']}
    return [u for u in b.snapshot if u.on_map and u.force in (E.FORCE_ENEMY, E.FORCE_ALLY) and id(u.unit) in opening and u.pid]


def army_band(row):
    """A Divine Paralogue row's band in army levels: its LevelMin-LevelMax holds its unit's level, the army level plus its person's
    level less 1 (App.DisposData.CanDispos)."""
    shift = E.person_level(row['Pid']) - 1
    return max(1, int(row['LevelMin']) - shift), int(row['LevelMax'] or 255) - shift


def army_lv(row):
    """A Divine Paralogue foe's level: the army level, plus its person's own less 1 (App.Unit.CreateDlcGodEnemy)."""
    shift = E.person_level(row['Pid']) - 1
    return 'Lv: your army level' + (f' + {shift}' if shift else '')


def army_levels(name):
    """A Divine Paralogue's army level bands (army_band): their first levels, lowest first; none elsewhere."""
    return sorted({army_band(r)[0] for _, rows in D.dispos(name) for r in rows if r.get('LevelMin') not in (None, '', '0')})


def band(row):
    lo, hi = army_band(row)
    return f'{lo} or more' if hi >= 99 else f'{lo}-{hi}'


def brief(n, u):
    """A unit in a few words: its class and weapons."""
    items = [n.item_name(u.row[f'Item{k}.Iid']) for k in range(1, 7) if u.row[f'Item{k}.Iid']]
    items = [i for i in items if i]
    return n.class_name(n.job_of(u.row)) + (f" with {', '.join(items)}" if items else '')


def battle_map(cid, chapter_row, n, sources, used_tids):
    name = cid.replace('CID_', '')
    t = D.terrain(chapter_row['Terrain'].replace('MapTerrain_', '') if chapter_row['Terrain'] not in ('', 'MapTerrain_*') else name)
    per_diff, starts, groups, joiners, objects, forced = [], set(), {}, {}, {}, []
    shifts = {}
    opening_terrain = None
    corrin = None
    win = None
    levels = army_levels(name)
    tiers = {}
    starters = None
    opening_gifts = {}
    normal_talks = None
    for d, dname in enumerate(DIFFS):
        b = play(name, d, levels[0] if levels else None)
        if starters is None:
            starters = own_at_start(b)
        # Who a talk recruits, said on the unit talked to, with the end's join where a survivor joins anyway (Chapter 9's Jade).
        talks = talk_recruits(name, d, t)
        survivors = end_joins(name, d) if talks else {}
        if normal_talks is None:
            normal_talks = talks

        def told(e, pid):
            if pid in talks:
                e['talk'] = talk_words(n, pid, *talks[pid], survivors.get(pid))
            return e
        # What the start gives (Fell Xenologue 6's opening hands Alear its Libération, one on Normal, another on Hard and Maddening).
        for at, kind, data in b.log:
            if kind == 'item' and at[0] in ('start', 'opening'):
                opening_gifts.setdefault((data['iid'], data['unit']), []).append(dname)
        win = win or b.win
        if opening_terrain is None:
            opening_terrain = {data['tile']: data['tid'] for at, kind, data in b.log if kind == 'terrain' and at[0] in ('start', 'opening')}
        opening = {id(u) for at, kind, data in b.log if kind == 'dispos' and at[0] in ('start', 'opening') for u in data['units']}
        start = start_units(b)
        # A Divine Paralogue at its other army level bands: what each tile holds there instead, and what only those bands place.
        notes_at, extra = {}, []
        if levels:
            base = {(u.x, u.z): u for u in start}
            for lv in levels[1:]:
                for u in start_units(play(name, d, lv)):
                    was = base.get((u.x, u.z))
                    if was is None:
                        extra.append((band(u.row), u))
                    elif (was.pid, was.row['Jid'], brief(n, was)) != (u.pid, u.row['Jid'], brief(n, u)):
                        line = f'At army level {band(u.row)}: {brief(n, u)}'
                        if line not in notes_at.setdefault((u.x, u.z), []):
                            notes_at[(u.x, u.z)].append(line)
        for u in b.snapshot:
            if u.on_map and u.force == E.FORCE_PLAYER and id(u.unit) in opening and u.pid and u.group not in E.START_GROUPS:
                entry = {'name': n.name(u.row), 'tile': app_tile(t, u.x, u.z)}
                if entry not in forced:
                    forced.append(entry)
        units = []
        for u in start:
            e = told(unit_entry(n, u, d, t), u.pid)
            if levels:
                e['note'] = (f"{army_lv(u.row)} {brief(n, u)}; at army level {band(u.row)}"
                             + ''.join(f'. {x}' for x in notes_at.get((u.x, u.z), [])))
            units.append(e)
        per_diff.append([{**e, 'difficulties': [dname]} for e in units])
        for label, u in extra:
            g = tiers.setdefault(label, {'when': {}, 'units': []})
            g['when'][dname] = f'At the start, when your army level is {label}'
            entry = next((x for x in g['units'] if x[0] == dname), None)
            if entry is None:
                entry = (dname, [])
                g['units'].append(entry)
            seen = {(id(x[0].row), x[0].x, x[0].z) for x in entry[1]}
            if (id(u.row), u.x, u.z) not in seen:
                e = unit_entry(n, u, d, t)
                e['note'] = f'{army_lv(u.row)} {brief(n, u)}; only at army level {label}'
                entry[1].append((u, e))
        for r in b.placed('Player'):
            fl = int(r['Flag'] or 0)
            x, z = int(r['DisposX']), int(r['DisposY'])
            if fl & POS or r['Pid']:
                starts.add(tuple(app_tile(t, x, z)))
            if r['Pid'] == LORD:
                corrin = app_tile(t, x, z)
            elif r['Pid'] and fl & MUST:
                entry = {'name': n.name(r), 'tile': app_tile(t, x, z)}
                if entry not in forced:
                    forced.append(entry)
        # Groups placed after the start, and when.
        timed, got, retargets = arrivals(name, d, levels[0] if levels else None, b, n, t)
        for key, items in got.items():
            objects.setdefault(key, set()).update(items)
        # (The start's entries for this difficulty, as kept.)
        for e, u in zip(per_diff[-1], start):
            for line in retargets.get(u.pid, []):
                e['note'] += f' {line}'
        for group, when, gunits, areas in timed:
            # The areas every difficulty's time names (Fell Xenologue 6's waves stop at an area on Hard and Maddening only).
            if isinstance(group, tuple):
                g = shifts.setdefault(group, {'when': {}, 'areas': None})
            else:
                entry = groups if any(u.force == E.FORCE_ENEMY for u in gunits) else joiners
                g = entry.setdefault(group, {'when': {}, 'units': [], 'areas': None})
            for a in areas or []:
                if a not in (g['areas'] or []):
                    g['areas'] = (g['areas'] or []) + [a]
            if isinstance(group, tuple):
                g['when'].setdefault(dname, when)
                continue
            g['when'].setdefault(dname, when)
            entries = []
            for u in gunits:
                e = told(unit_entry(n, u, d, t), u.pid)
                for line in retargets.get(u.pid, []):
                    e['note'] += f' {line}'
                entries.append((u, e))
            g['units'].append((dname, entries))
    units = gm._merge_units(per_diff, DIFFS)
    for u in units:
        if u.get('difficulties') == DIFFS:
            u.pop('difficulties')
    m = {
        'id': f'fe17-{name.lower()}', 'route': ROUTE[name[0]], 'chapter': int(name[1:]),
        'title': text(f'MCID_{name}'), 'location': text(f'MCID_{name}_PLACE'),
        'heading': text(f'MCID_{name}_PREFIX'),
        'width': t['width'], 'height': t['height'], 'grid': [],
        'victory': '', 'defeat': '', 'objectives': [], 'units': units, 'starts': sorted([list(s) for s in starts]),
        'objects': [], 'changes': [], 'notes': [],
    }
    if corrin:
        m['corrinStart'] = corrin
    if forced:
        m['forced'] = forced
    mid = (win or {}).get('mid')
    m['victory'] = text(mid[0]).replace('[1:0:]', str(mid[1]) if len(mid) > 1 else '') if mid else 'Defeat the boss'
    lose = (win or {}).get('lose')
    m['defeat'] = (text(lose[0]).replace('[1:0:]', str(lose[1]) if len(lose) > 1 else '') if lose else
                   text('MID_RULE_COMMON_LOSE'))
    if int(chapter_row['Flag'] or 0) & 4:
        m['fog'] = True
        # The army's sight at the start: nearly every class's Base.Sight in job.xml (a Thief's is 5).
        m['vision'] = 3
    if levels:
        m['notes'].append('Comes with the Expansion Pass.')
        m['notes'].append("Its foes depend on your army level: the map shows the lowest band's, each foe says what it becomes at the "
                          'higher bands, and the foes only the higher bands bring are groups of their own (placed at the start).')
        slots = len(D.dispos(name)[0][1]) if D.dispos(name) and D.dispos(name)[0][0] == 'Player' else 0
        m['notes'].append(f'Your army level is the average level of your {slots} highest-level units (each level with its internal '
                          'level), rounded, plus 2; Vander counts only once three of your units have an internal level of 10 or more. '
                          'Then 5 less on Normal, 2 less on Hard and 1 more on Maddening (between 1 and 99). Each foe is that level '
                          '(plus its own less 1, where it has one), and a foe stands where its level falls in its band.')
        m['unconfirmed'] = [f"That the units it averages number {slots}, this map's deployment slots: the count the game passes as it "
                            "loads the map's units, read from the code's shape."]
    for label, g in tiers.items():
        groups[f'Army level {label}'] = {'when': g['when'], 'units': g['units'], 'areas': None}
    rein = []
    for k, (gname, g) in enumerate(groups.items(), 1):
        lists = [[{**e, 'difficulties': [dn]} for _, e in us] for dn, us in g['units']]
        merged = gm._merge_units(lists, DIFFS)
        for u in merged:
            if u.get('difficulties') == DIFFS:
                u.pop('difficulties')
        firsts = {}
        for dn, us in g['units']:
            for u, e in us:
                if getattr(u, 'came_from', None):
                    firsts[e['name'], tuple(e['tile'])] = app_tile(t, *u.came_from)
        for u in merged:
            f = firsts.get((u['name'], tuple(u['tile'])))
            if f and f != u['tile']:
                u['from'] = f
        whens = g['when']
        when = whens[DIFFS[0]] if len(set(whens.values())) == 1 and len(whens) == len(DIFFS) else whens
        if isinstance(when, dict) and len(set(when.values())) == 1:
            when = next(iter(when.values()))
        grp = {'id': f'{m["id"]}-g{k}', 'label': f'Group {k}', 'units': merged, 'when': when}
        if g['areas']:
            grp['areas'] = g['areas']
        rein.append(grp)
    if rein:
        m['reinforcements'] = rein
    js = []
    for gname, g in joiners.items():
        dn, us = g['units'][0]
        for u, e in us:
            js.append({'name': e['name'], 'tile': e['tile'], 'from': app_tile(t, *getattr(u, 'came_from', (u.x, u.z))),
                       'group': gname, **({'ally': True} if u.force == E.FORCE_ALLY else {}),
                       'when': g['when'][dn], **({'areas': g['areas']} if g['areas'] else {}),
                       **({'talk': e['talk']} if e.get('talk') else {})})
    if js:
        m['joiners'] = js
    # Where a unit's escape wins the battle (Chapter 11's Alear, Chapter 15's Seadall): the map's objective. A foe's escape that loses
    # it is named in the loss text (Paralogue 15's), its tiles not outlined.
    m['objectives'], losses = escape_goals(name, n, t, E.battle(name, 0, levels[0] if levels else None), normal_talks or {})
    if losses:
        m['defeat'] = lost_by(m['defeat'], losses)
    for (kind, tile), items in objects.items():
        if kind == 'EventEntryVisit':
            m['objects'].append({'type': 'village', 'tile': list(tile), 'reward': ', '.join(sorted(items))})
        else:
            m['objects'].append({'type': 'chest', 'tile': list(tile), 'contents': ', '.join(sorted(items))})
    # A village names the raiders on the map at the start that make for it (their AI's village, or any). A village is visited from
    # the tile in front of its door, the tile its raider's AI names.
    raiders = {}
    for u in units:
        if u.get('_raids'):
            raiders.setdefault(json.dumps(u['_raids']), []).append(u['name'])
    for o in m['objects']:
        names = raiders.get(json.dumps(o['tile']), []) + raiders.get('"any"', []) if o['type'] == 'village' else []
        if names:
            o['note'] = f"{joined(list(dict.fromkeys(names)), 'or')} can raze it before you visit."
    for u in units + [x for g in rein for x in g['units']]:
        u.pop('_raids', None)
        u.pop('_pid', None)
    # Terrain as the battle starts, top row first: what the opening sets is made, the layers and overlaps lie over it.
    m['grid'] = encode_grid(t, opening_terrain, used_tids, m['id'])
    m['changes'] = layer_changes(t, opening_terrain, used_tids, m['id']) + script_changes(t, shifts, opening_terrain, used_tids,
                                                                                          m['id'])
    # Sources: chests, villages, drops.
    for o in m['objects']:
        for item in (o.get('reward') or o.get('contents') or '').split(', '):
            if item:
                add_source(sources, item, m['id'], 'chest' if o['type'] == 'chest' else 'village',
                           f"{'In a chest' if o['type'] == 'chest' else 'From a village'} ({m['heading']})")
    # A green unit's gear is yours only if the unit joins you (own_kits); one that never does (Fell Xenologue's Generals, Chapter 12's
    # villagers) gives you nothing.
    for u in units:
        if u['type'] == 'ally':
            continue
        for item in u.get('drops', []):
            add_source(sources, item, m['id'], 'drop', f"Dropped by {u['name']}", u.get('difficulties'))
        for item in u.get('carries', []):
            add_source(sources, item, m['id'], 'foe', f"Carried by {u['name']}", u.get('difficulties'))
    for g in rein:
        # A Divine Paralogue's army-level groups stand on the map from the start (App.MapDispos.CreateDlcGodDisposTeam: the rows whose
        # LevelMin-LevelMax hold the army level), so they're no arrivals: their lines are the start's, with the band.
        when = g.get('when') if isinstance(g.get('when'), str) else ''
        at_start = when.startswith('At the start, when your army level')
        tail = f" ({when[len('At the start, '):]})" if at_start else ' (arrives later)'
        later = '' if at_start else '-later'
        for u in g['units']:
            if u['type'] == 'ally':
                continue
            for item in u.get('drops', []):
                add_source(sources, item, m['id'], 'drop' + later, f"Dropped by {u['name']}{tail}", u.get('difficulties'))
            for item in u.get('carries', []):
                add_source(sources, item, m['id'], 'foe' + later, f"Carried by {u['name']}{tail}", u.get('difficulties'))
    own_kits(name, m['id'], n, starters, sources)
    for (iid, pid), ds in opening_gifts.items():
        item = n.item_name(iid)
        if item:
            to = f' to {text(n.person[pid]["Name"])}' if pid in n.person else ''
            add_source(sources, item, m['id'], 'gift', f'Given{to} as the battle starts', None if len(ds) == len(DIFFS) else ds)
    for iid, unit, words, diffs in end_gifts(name, n, t):
        item = n.item_name(iid)
        if item:
            add_source(sources, item, m['id'], 'gift-later', words, diffs)
    return m


# A location's skirmish (dispos <map>e, script <map>_encount): its deployment tiles (Player0) and its foes' slots (Mob00, each a
# dummy person the game fills with a class from the location's pools: chapter.xml EncountJobs, encount.xml 敵兵種), on the map's own
# terrain as the skirmish's opening leaves it.
SKIRMISH_GROUPS = ('Player0', 'Mob00')


def random_foes(n, dispos, script, terrain_name, groups):
    """A battle whose foes the game draws (a skirmish's, a Tempest Trial's): its terrain as the opening leaves it, its deployment
    tiles and its foe slots (a dummy person: 'Random foe'; a person of its own: by name), per difficulty."""
    t = D.terrain(terrain_name)
    per_diff, starts, terrain = [], set(), {}
    for d, dname in enumerate(DIFFS):
        b = E.Battle(dispos, d, script=script, terrain=terrain_name, start_groups=groups)
        b.start()
        terrain.update(b.terrain)
        units = []
        for u in b.units:
            if not u.on_map or u.group != groups[1]:
                continue
            boss = int(u.row['Flag'] or 0) & LEADER
            if u.pid == 'PID_ダミー':
                units.append({'type': 'enemy', 'name': 'Random foe (leader)' if boss else 'Random foe',
                              'tile': app_tile(t, u.x, u.z), 'difficulties': [dname]})
            else:
                units.append({**unit_entry(n, u, d, t), 'difficulties': [dname]})
        per_diff.append(units)
        for r in b.placed(groups[0]):
            starts.add(tuple(app_tile(t, int(r['DisposX']), int(r['DisposY']))))
    units = gm._merge_units(per_diff, DIFFS)
    for u in units:
        if u.get('difficulties') == DIFFS:
            u.pop('difficulties')
        # The working keys unit_entry adds, which the story maps drop before writing too.
        u.pop('_pid', None)
        u.pop('_raids', None)
    return t, units, starts, terrain


def pool_words(n, chapter_row, skirmish=True):
    """A location's class pools (chapter.xml EncountJobs, encount.xml 敵兵種): one is drawn when the skirmish appears
    (App.EncountMob.SetRandomEncountJob), and each foe's class is one of its classes, another where that class can't stand on its tile
    (App.Unit.CalcEncountJob: TerrainCostData.IsNoMove)."""
    pools = {r['EJid']: [n.class_name(j) for j in D.flag_list(r['Jobs'])] for r in D.rows('encount', '敵兵種')}
    lists = [pools[e] for e in D.flag_list(chapter_row['EncountJobs']) if e in pools]
    if len(lists) == 1:
        return ("Each foe is drawn by the game: its class one of these, another where it can't stand on its tile: "
                + ', '.join(lists[0]) + '.')
    return (('When it appears, the game draws one of these pools for it: ' if skirmish else
             "The game draws its foes' classes from one of these pools: ") + '; or '.join(', '.join(p) for p in lists)
            + ". Each foe's class is one of that pool's, another where it can't stand on its tile.")


# A skirmish's rank: drawn when it appears (App.GmapSpot.TransformDispos, App.GmapUtil.GetEncountRank), from the levels of as many of
# your highest-level units as it has deployment slots (CalcEncountRank, the Divine Paralogues' average); each foe's level is the rank,
# the leader's more (App.Unit.CalcEncountLevel).
RANK_WORDS = ("Its foes' level is the skirmish's rank, drawn when it appears between the average level of your highest-level units "
              '(as many as it has deployment slots, internal levels included, plus 2) and another figure from their levels; the '
              "leader's is higher by a set amount.")


def weapon_words():
    """A drawn foe's weapons by the skirmish's rank (encount.xml 敵装備: each band's tiers and their shares; 武器カテゴリ: each tier's
    weapon for each weapon type, and the extra thrown weapons by rank)."""
    tiers = {'鉄': 'Iron', '鋼': 'Steel', '銀': 'Silver', '勇者': 'Brave', '青銅': 'Bronze'}
    bands, cur = [], None
    for r in D.rows('encount', '敵装備'):
        if r['Name']:
            cur = (r['Name'], [])
            bands.append(cur)
        elif r['Category'] in tiers and int(r['Percentage'] or 0):
            cur[1].append((tiers[r['Category']], int(r['Percentage'])))
    parts = []
    for name, ts in bands:
        if not ts:
            continue
        lo, _, hi = name.partition('-')
        when = f'{int(lo)} and up' if not hi else f'{int(lo)}-{int(hi)}'
        what = ts[0][0] if len(ts) == 1 else ' or '.join(f'{t} ({p}%)' for t, p in ts)
        parts.append(f'{when}: {what}')
    extra = [(D.item_label(r['Iid']), r['RankConditionMore'], r['RankConditionLess'], r['Percentage']) for r in D.rows('encount', '武器カテゴリ')
             if r['Iid'] and int(r['Percentage'] or 0)]
    by = {}
    for name, lo, hi, pct in extra:
        by.setdefault((lo, hi, pct), []).append(name)
    extras = '; '.join(f"{joined(names)} at rank {lo}-{hi} ({pct}%)" for (lo, hi, pct), names in by.items())
    return (f"Each foe's weapon is its type's of a tier set by the skirmish's rank: {'; '.join(parts)}"
            + (f'. Some also carry a thrown weapon: {extras}.' if extras else '.'))


@functools.lru_cache(maxsize=None)
def terrain_rows():
    return {r['Tid']: r for r in D.rows('terrain')}


def ground(tid):
    """The kind of tile an overlap lies on: open ground or cover (woods, pillars)."""
    r = terrain_rows()[tid]
    if r['CostName'] == 'COST_平地' and int(r['Avoid'] or 0) == 0 and int(r['Defense'] or 0) == 0:
        return 'open'
    if r['CostName'] == 'COST_林' and int(r['Avoid'] or 0) == 30:
        return 'cover'
    raise SystemExit(f'an overlap on {tid}: add its kind of ground')


def ground_tiles(t, terrain=None):
    """Each tile of the map's window under its layers: its grid's terrain, what the opening set (`terrain`) and what lies over it (an
    overlap: (overlap, tile) for both)."""
    out = {}
    for z in range(t['z'], t['z'] + t['height']):
        for x in range(t['x'], t['x'] + t['width']):
            out[x, z] = (terrain or {}).get((x, z), t['tiles'][z * D.GRID + x])
    for o in t['overlaps']:
        if (o['X'], o['Y']) in out:
            out[o['X'], o['Y']] = (o['Attr'], out[o['X'], o['Y']])
    return out


def start_tiles(t, terrain=None):
    """Each tile as the battle starts: the ground (ground_tiles) with the layers over it (doors, breakable walls, roofs: Chapter 15's
    miasma lies in rooms under roofs)."""
    out = ground_tiles(t, terrain)
    for L in t['layers']:
        for z in range(L['Y'], L['Y'] + L['H']):
            for x in range(L['X'], L['X'] + L['W']):
                if (x, z) in out:
                    out[x, z] = L['Attr']
    return out


def letter_of(key):
    if isinstance(key, tuple):
        return OVERLAY_LETTER[key[0], ground(key[1])]
    if key not in LETTER:
        raise SystemExit(f'no letter for {key}')
    return LETTER[key]


def tile_name(key):
    """A tile's name as the game gives it ('Rickety Wall'; an overlap's on its tile's: 'Miasma on floor')."""
    if isinstance(key, tuple):
        return f"{text(terrain_rows()[key[0]]['Name'])} on {text(terrain_rows()[key[1]]['Name']).lower()}"
    return text(terrain_rows()[key]['Name']) or key


# Each map's tiles by code and the game's name: {map id: {code: {name: [tiles]}}}, for the names a map's codes cover (terrain_names).
TILE_NAMES = {}


EMU_FILLS = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data-raw', 'fe17-emu-fills.json'),
                           encoding='utf-8')) if os.path.exists(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data-raw',
                                                                             'fe17-emu-fills.json')) else {}
# The colours of each map's lit render (scripts/fe17_lit_fills.py: its scene lit and graded as the game does it, fitted to the
# emulator's photos), for the maps and codes the photos don't cover (the user, 2026-11-23: model the game's look for the maps no
# skirmish reaches).
LIT_FILLS = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data-raw', 'fe17-lit-fills.json'),
                           encoding='utf-8')) if os.path.exists(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data-raw',
                                                                             'fe17-lit-fills.json')) else {}


def stairwells(m):
    """Each Stairs tile with no Stairs beside it made stairs going down (`gl`), on the map as it starts and in what a change lays (a
    room a wall opens: Chapter 15's (3, 9) and (7, 9)): the user, 2026-12-25, a lone staircase is a stairwell, as the game marks those
    for no battle (階段_戦禁: where its foes come up from below); but a lone plain Stairs tile on the Mysterious Merchant's map is a
    step down to a lower floor, kept stairs (STEP_DOWNS: the user, its stairs going down only where they go off the map), and none on
    a map whose stairs are all staircases (NO_STAIRWELLS). Whether the map has any."""
    if m['id'].startswith(NO_STAIRWELLS):
        return False
    ids = TIDS.get(m['id'], {})
    rows = [[r[i:i + 2] for i in range(0, len(r), 2)] for r in m['grid']]
    h, w = len(rows), len(rows[0]) if rows else 0
    found = False
    for x0, y0, x1, y1 in DOWN_STAIRS.get(m['id'].removesuffix('-sk'), []):
        for x in range(x0, x1 + 1):
            for y in range(y0, y1 + 1):
                assert rows[h - y][x - 1] == 'tc', (m['id'], x, y)
                rows[h - y][x - 1] = 'gl'
                found = True
    # Each tile's stairs as the map starts and as every change leaves it, so a flight a room's opening lays stays a flight.
    stairs = {(x + 1, h - y) for y in range(h) for x in range(w) if rows[y][x] in ('tc', 'gl')}
    for c in m.get('changes', []):
        stairs |= {tuple(p['tile']) for p in c.get('patch', []) if p['becomes'] in ('tc', 'gl')}
    lone = lambda x, y: not any((x + dx, y + dy) in stairs for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))  # noqa: E731
    steps = m['id'].startswith(STEP_DOWNS)
    for y in range(h):
        for x in range(w):
            t = (x + 1, h - y)
            if rows[y][x] == 'tc' and lone(*t) and not (steps and ids.get(t) != 'TID_階段_戦禁'):
                rows[y][x] = 'gl'
                found = True
    for c in m.get('changes', []):
        for p in c.get('patch', []):
            if p['becomes'] == 'tc' and lone(*p['tile']) and not steps:
                p['becomes'] = 'gl'
                found = True
    m['grid'] = [''.join(r) for r in rows]
    return found


def lights(m):
    """What lights a fogged map's dark (the user, 2026-12-25: the beacons lit at the start light the fog round them, and the unlit
    ones can be lit), by terrain.xml's Sight on a tile: a beacon (篝火, and 篝火常, never put out), a candelabra and a lit building
    see 3 round them from the start (`lights`); an unlit beacon (篝火消) none until a unit next to it lights it, its Command 1 the
    Light command (MID_MENU_TORCH_ON, 'Light up surroundings'; the tutorial: 'To light a beacon, move next to it and select Light'),
    when it sees as far as the lit one it becomes (its ChangeTid): a torch change, off at the start."""
    if not m.get('fog'):
        return
    table = {r['Tid']: r for r in D.rows('terrain')}
    sight = lambda tid: int((table.get(tid) or {}).get('Sight') or 0)  # noqa: E731
    lit, unlit = [], []
    for (x, y), tid in sorted(TIDS.get(m['id'], {}).items(), key=lambda kv: (-kv[0][1], kv[0][0])):
        if tid == 'TID_篝火消':
            unlit.append(([x, y], sight(table[tid]['ChangeTid'])))
        elif sight(tid) and table[tid].get('Prohibition') == '1':
            lit.append({'tile': [x, y], 'radius': sight(tid)})
    if lit:
        m['lights'] = lit
    for (x, y), radius in unlit:
        m['changes'].append({'id': f"{m['id']}-beacon-{x}-{y}", 'trigger': 'torch', 'tile': {'default': [x, y]}, 'radius': radius,
                             'usableBy': 'a unit of yours next to it (Light)',
                             'effect': f'Lights every tile within {radius} of it, lifting the fog there.'})
    if lit or unlit:
        m['notes'].append('Fog of war: the shaded tiles are hidden until one of your units, or a lit beacon, sees them; a beacon lights '
                          'the tiles within 3 of it' + (', and a unit next to an unlit one can light it (Light).' if unlit else '.'))


def on_floor(key):
    tid = key[1] if isinstance(key, tuple) else key
    return isinstance(tid, str) and tid.startswith('TID_床')


def encode_grid(t, terrain, used_tids, map_id):
    tiles = start_tiles(t, terrain)
    names = TILE_NAMES.setdefault(map_id, {})
    ids = TIDS.setdefault(map_id, {})
    rows = []
    for z in range(t['z'] + t['height'] - 1, t['z'] - 1, -1):
        line = []
        for x in range(t['x'], t['x'] + t['width']):
            key = tiles[x, z]
            used_tids.setdefault(key, set()).add(map_id)
            ids[tuple(app_tile(t, x, z))] = key[1] if isinstance(key, tuple) else key
            letter = letter_of(key)
            if key in SIGILS and sum(on_floor(tiles.get((x + dx, z + dz))) for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1))) >= 2:
                letter = '1'
            code = encode(GAME, letter)
            names.setdefault(code, {}).setdefault(tile_name(key), []).append(app_tile(t, x, z))
            line.append(code)
        rows.append(''.join(line))
    return rows


def terrain_names(m, info):
    """A map's own names for codes that cover several of the game's (Engage's breakables: Rickety Wall here, Junk there): the most
    common first, then the tiles with each other name, so the legend and the tile panel say what the game says."""
    over = {}
    for code, names in TILE_NAMES.get(m['id'], {}).items():
        order = sorted(names, key=lambda k: (-len(names[k]), k))
        if order == [info[code]['name']]:
            continue
        over[code] = {'name': ' / '.join(order), **({'tileNames': {k: names[k] for k in order[1:]}} if len(order) > 1 else {})}
    if over:
        m['terrainOverrides'] = over


def script_changes(t, shifts, terrain, used_tids, map_id):
    """What the script changes on the map after the start, a change for each set of tiles one moment sets: when (as a group's time),
    and what the tiles become; previewed on the tiles in the map's window."""
    out, back = [], []
    under = ground_tiles(t, terrain)
    for k, (key, g) in enumerate(shifts.items(), 1):
        tiles = [((x, z), tid) for (x, z), tid in key[1] if (x, z) in under]
        if not tiles:
            continue
        whens = g['when']
        when = whens[DIFFS[0]] if len(set(whens.values())) == 1 and len(whens) == len(DIFFS) else '; '.join(
            f'{d}: {w}' for d, w in whens.items())
        patch = []
        for (x, z), tid in tiles:
            # What lies over a tile stays over its new terrain only where the game keeps it (not traced): the new terrain alone.
            used_tids.setdefault(tid, set()).add(map_id)
            patch.append({'tile': app_tile(t, x, z), 'becomes': encode(GAME, letter_of(tid))})
        start = start_tiles(t, terrain)
        if all(p['becomes'] == encode(GAME, letter_of(start[x, z])) for p, ((x, z), _) in zip(patch, tiles)):
            # Tiles put back as they started (Chapter 16's tide going out): said with the change that moved them, if one did.
            back.append(({xz for xz, _ in tiles}, when, joined(sorted({tile_name(tid).lower() for _, tid in tiles}))))
            continue
        names = joined(sorted({tile_name(tid).lower() for _, tid in tiles}))
        what = (f'its tile becomes {names}' if len(tiles) == 1 else f'{len(tiles)} tiles become {names}')
        X, Y = patch[0]['tile']
        change = {'id': f'{map_id}-shift-{k}', 'trigger': 'event', 'tile': {'default': [X, Y]}, 'usableBy': '',
                  'effect': f'{when}: {what}.', 'patch': patch}
        if len(whens) < len(DIFFS):
            change['difficulties'] = [d for d in DIFFS if d in whens]
            if len(set(whens.values())) == 1:
                change['effect'] = f'{next(iter(whens.values()))}: {what}.'
        if len(tiles) > 1:
            change['wide'] = True
        change['_tiles'] = {xz for xz, _ in tiles}
        out.append(change)
    for tiles, when, names in back:
        c = next((c for c in out if c['_tiles'] == tiles), None)
        if c is not None:
            c['effect'] = c['effect'][:-1] + f'; {when[0].lower()}{when[1:]}, they become {names} again.'
    for c in out:
        del c['_tiles']
    return out


def layer_changes(t, terrain, used_tids, map_id):
    """A change per layer group: its doors and breakables open (a door with a Thief's Door command, or attacked down; a wall, junk or
    a fence attacked down), and the roofs of its group lift with them; previewed as the tiles under them."""
    groups = {}
    for L in t['layers']:
        groups.setdefault(L['Group'], []).append(L)
    out = []
    for g, Ls in sorted(groups.items()):
        rows = terrain_rows()
        opens = [L for L in Ls if not int(rows[L['Attr']]['Flag'] or 0) & ROOF_FLAG]
        roofs = [L for L in Ls if int(rows[L['Attr']]['Flag'] or 0) & ROOF_FLAG]
        tiles = [(x, z) for L in Ls for z in range(L['Y'], L['Y'] + L['H']) for x in range(L['X'], L['X'] + L['W'])
                 if t['x'] <= x < t['x'] + t['width'] and t['z'] <= z < t['z'] + t['height']]
        if not opens or not tiles:
            continue
        r = rows[opens[0]['Attr']]
        hp = [int(r[k] or 0) for k in ('Hp_N', 'Hp_H', 'Hp_L')]
        hp_words = f'{hp[0]} HP' + ('' if len(set(hp)) == 1 else f" (Hard {hp[1]}, Maddening {hp[2]})")
        name = text(r['Name']).lower()
        door = int(r['Flag'] or 0) & DOOR_FLAG
        first = (opens[0]['X'], opens[0]['Y'])
        X, Y = app_tile(t, *first)
        room = ', and the room behind it opens' if roofs else ''
        if door:
            effect = f"A {name} with {hp_words}: attack it down, or a Thief opens it with the Door command{room}."
            who = 'Any unit that can attack it, or a Thief'
        elif r['Destroyer'] == '2':
            effect = f"A {name} with {hp_words} only foes can break (it opens when one does){room}."
            who = 'Foes only'
        else:
            effect = f"A {name} with {hp_words}: attack it down and it opens{room}."
            who = 'Any unit that can attack it'
        patch = []
        under = ground_tiles(t, terrain)
        for x, z in tiles:
            key = under[x, z]
            used_tids.setdefault(key, set()).add(map_id)
            patch.append({'tile': app_tile(t, x, z), 'becomes': encode(GAME, letter_of(key))})
        out.append({'id': f'{map_id}-open-{X}-{Y}', 'trigger': 'breakable', 'tile': {'default': [X, Y]}, 'usableBy': who,
                    'effect': effect, 'patch': patch})
    return out


def skirmish_map(loc, chapter_row, n, used_tids, opens_at):
    terrain_name = chapter_row['Terrain'].replace('MapTerrain_', '') if chapter_row['Terrain'] not in ('', 'MapTerrain_*') else loc
    t, units, starts, terrain = random_foes(n, loc + 'E', f'{loc}_encount', terrain_name, SKIRMISH_GROUPS)
    m = {
        'id': f'fe17-{loc.lower()}-sk', 'route': 'Skirmish', 'skirmishOf': f'fe17-{loc.lower()}', 'chapter': int(loc[1:]),
        'heading': 'Skirmish', 'title': text(f'MCID_{loc}_PLACE') or text(f'MCID_{loc}'), 'location': text(f'MCID_{loc}_PLACE'),
        'width': t['width'], 'height': t['height'], 'grid': [], 'victory': text('MID_RULE_ANNIHILATE') or 'Rout the enemy.',
        'defeat': text('MID_RULE_COMMON_LOSE'), 'objectives': [], 'units': units, 'starts': sorted([list(x) for x in starts]),
        'objects': [], 'changes': [],
        'notes': [f"A skirmish at {text(f'MCID_{loc}_PLACE') or loc}: it appears on the world map once {text(f'MCID_{loc}_PREFIX')}: "
                  f"{text(f'MCID_{loc}')} is cleared.", pool_words(n, chapter_row), RANK_WORDS, weapon_words()],
        'unconfirmed': ["The rank's other end (it's drawn between your army's average and another figure from your units' levels), "
                        "how much higher the leader's level is, and how Enchanters and Mage Cannoneers come into the pools aren't traced "
                        'to the end.'],
    }
    m['grid'] = encode_grid(t, terrain, used_tids, m['id'])
    m['changes'] = layer_changes(t, terrain, used_tids, m['id'])
    return m


def trial_maps(n, chapters, used_tids, story_ids, opens):
    """The Tempest Trials (chapter.xml sheet やり込み): each trial's first two stages are fought on one of its four maps, its third on
    one of six maps every trial shares; each map has two line-ups (Player0 with Mob00, Player1 with Mob10). A map per line-up; each
    opens once its trial's chapter is cleared (the shared ones with the first trials)."""
    out = []
    first = {}
    for tr in D.rows('chapter', 'やり込み'):
        name = text(tr['Name'])
        at = story_ids[story_ids.index('fe17-' + tr['UnlockCid'][4:].lower()) + 1]
        for k, cid in enumerate(D.flag_list(tr['Stage1']), 1):
            first.setdefault(cid, (name, f'map {k}', at))
        for k, cid in enumerate(D.flag_list(tr['Stage3']), 1):
            if cid not in first or story_ids.index(at) < story_ids.index(first[cid][2]):
                first[cid] = ('Final stage', f'map {k}', at)
    for cid, (trial, which, at) in first.items():
        row = chapters[cid]
        key = cid[4:]
        terrain_name = row['Terrain'].replace('MapTerrain_', '') if row['Terrain'] not in ('', 'MapTerrain_*') else key
        for lineup, groups in ((1, ('Player0', 'Mob00')), (2, ('Player1', 'Mob10'))):
            if groups[1] not in dict(D.dispos(key)):
                continue
            script = row['ScriptBmap'] if row['ScriptBmap'] not in ('', '*') else key
            t, units, starts, terrain = random_foes(n, key, script, terrain_name, groups)
            mid = 'fe17-' + key.lower().replace('_', '-') + f'-{lineup}'
            final = trial == 'Final stage'
            m = {
                'id': mid, 'route': 'Challenge', 'chapter': 0, 'heading': 'Tempest Trial',
                'title': (f'Final stage, {which}' if final else f'{trial}, {which}') + f', line-up {lineup}',
                'width': t['width'], 'height': t['height'], 'grid': encode_grid(t, terrain, used_tids, mid),
                'victory': text('MID_RULE_ANNIHILATE') or 'Rout the enemy.', 'defeat': text('MID_RULE_COMMON_LOSE'),
                'objectives': [], 'units': units, 'starts': sorted([list(x) for x in starts]), 'objects': [],
                'changes': layer_changes(t, terrain, used_tids, mid),
                'notes': [('Fought as stage 3 of every Tempest Trial.' if final else f'Fought as stage 1 or 2 of the {trial} trial.')
                          + f" Each map has two line-ups; this is the {'first' if lineup == 1 else 'second'}.", pool_words(n, row, False)],
                'unconfirmed': ["How the game picks a stage's map and line-up, and each foe, isn't traced in its program."],
            }
            out.append(m)
            opens[mid] = at
    # Each trial's own maps in the trials' order, then the final stage's.
    return sorted(out, key=lambda m: (m['id'].startswith('fe17-c000'), m['id']))


def add_source(sources, item, map_id, kind, words, diffs=None):
    line = {'mapId': map_id, 'kind': kind, 'text': words}
    if diffs:
        line['difficulties'] = diffs
    lst = sources.setdefault(item, [])
    if line not in lst:
        lst.append(line)


def terrain_notes(rs):
    """What a tile's records do beyond Def, Avoid and healing: per army, at the start of a move, damage (flat HP, read in
    App.MapSequenceTurnBeginEffect), and that fliers aren't healed or hurt where the terrain isn't flier ground."""
    out = []
    for field, words in (('Defense', 'Def'), ('Avoid', 'Avo')):
        mine = sum(int(r[f'Player{field}'] or 0) for r in rs)
        foes = sum(int(r[f'Enemy{field}'] or 0) for r in rs)
        if mine or foes:
            out.append(f'{words} {mine:+d} for your units, {foes:+d} for foes')
    first = sum(int(r['MoveFirst'] or 0) for r in rs)
    if first:
        out.append(f'Mov {first:+d} for a unit that starts its move here')
    heal = sum(int(r['Heal'] or 0) for r in rs)
    if heal < 0:
        out.append(f'Takes {-heal} HP at the start of each turn' + ('' if all(int(r['Flag'] or 0) & FLY_ENABLE for r in rs if int(r['Heal'] or 0) < 0)
                                                                   else ' (not fliers)'))
    elif heal > 0 and not all(int(r['Flag'] or 0) & FLY_ENABLE for r in rs if int(r['Heal'] or 0) > 0):
        out.append("Fliers aren't healed here")
    return '. '.join(out) + '.' if out else None


def terrain_info(tid_rows, used_tids, costs):
    """Each code's TerrainInfo: the game's terrain record's Def, Avoid, healing (flat HP) and its cost group's move costs; for a tile
    with an overlap, both records' numbers added (App.BattleDetail.CalcAvoid adds the overlap's to the terrain's), its move cost
    added to the tile's."""
    info, seen = {}, {}
    for key in used_tids:
        if isinstance(key, tuple):
            ov, r = tid_rows[key[0]], tid_rows[key[1]]
            rs = [r, ov]
            name = f"{text(ov['Name'])} on {text(r['Name']).lower()}"
        else:
            r = tid_rows[key]
            rs, ov, name = [r], None, text(r['Name']) or key
        code = encode(GAME, letter_of(key))
        c = costs[r['CostName']]
        move = {}
        for label, col, mv in MOVE_GROUPS:
            cost = None if int(c[col]) == 255 else int(c[col])
            if cost is not None and ov is not None:
                cost += int(ov['FlyCost' if mv in (3, 4) else 'MoveCost'] or 0)
            move[label] = cost
        e = {'name': name, 'def': sum(int(x['Defense'] or 0) for x in rs), 'avo': sum(int(x['Avoid'] or 0) for x in rs),
             'heal': max(0, sum(int(x['Heal'] or 0) for x in rs)), 'move': move}
        note = terrain_notes(rs)
        if note:
            e['note'] = note
        seen.setdefault(code, {}).setdefault(json.dumps(e, sort_keys=True, ensure_ascii=False), []).append(key)
    for code, vs in seen.items():
        best = max(vs.items(), key=lambda kv: sum(len(used_tids[k]) for k in kv[1]))
        e = json.loads(best[0])
        names = sorted({json.loads(k)['name'] for k in vs})
        # A code several named terrains share joins their names when they're few; the walls and buildings, dozens of kinds, keep
        # the commonest's.
        if 1 < len(names) <= 4:
            e['name'] = ' / '.join([e['name']] + [x for x in names if x != e['name']])
        info[code] = e
    return info


# The Expansion Pass's classes, whose shop lists wait on them (shop.xml's condition CC_...): their items are behind the pass's switch.
PASS_CLASSES = {'CC_マージカノン': 'the Mage Cannoneer class', 'CC_エンチャント': 'the Enchanter class'}
PASS_WORDS = ' (the Expansion Pass)'


def shop_sources(sources, n, story_ids):
    """The armory's and item shop's stock (shop.xml): each list is added once its chapter is cleared, so from the next chapter, and
    never before its shop opens (hubarea.xml: both once Chapter 4 is cleared). The stock stays and adds up (later lists never repeat
    an earlier one's items; App.WeaponShopData keeps a 'stock added' key per list), so each line holds from its chapter on, as a town
    shop's: limited where its list gives a stock (each list's count added to the last), until a list with no limit."""
    nxt = {story_ids[k]: story_ids[k + 1] for k in range(len(story_ids) - 1)}
    for sheet, shop, aid in (('武器屋', 'the armory', FACILITY['armory']), ('道具屋', 'the item shop', FACILITY['item'])):
        opened = next(r['ConditionCID'] for r in D.rows('hubarea', 1) if r['AID'] == aid).replace('CID_', '').lower()
        opens = story_ids.index(nxt[f'fe17-{opened}'])
        cond = None
        for r in D.rows('shop', sheet):
            if r['Condition']:
                cond = r['Condition'].split(',')
                continue
            name = n.item_name(r['Iid'])
            if not name or not cond:
                continue
            at = nxt.get(f'fe17-{cond[0].lower()}')
            if at is None:
                continue
            at = story_ids[max(story_ids.index(at), opens)]
            pass_class = next((PASS_CLASSES[c] for c in cond if c in PASS_CLASSES), None)
            extra = f' (once {pass_class} is unlocked, with the Expansion Pass)' if pass_class else ''
            line = {'mapId': at, 'kind': 'town-shop', 'text': f'Sold at {shop} in the Somniel{extra}'}
            if r['Stock'] not in ('', '-1'):
                line['limited'] = int(r['Stock'])
            add = sources.setdefault(name, [])
            if not any(x['mapId'] == at and x['kind'] == 'town-shop' for x in add):
                add.append(line)


# What the Somniel gives besides its shops (the user's call on paid DLC, 2026-11-26: what's paid is behind the Expansion Pass's switch,
# what's free is on). The Order of Heroes Item Set is free DLC the user's files don't have: Fire Emblem Wiki's ('Free DLC; awarded when
# first visiting Somniel'), from the Somniel's first chapter.
ORDER_OF_HEROES = ['IID_フォルクヴァング', 'IID_フェンサリル', 'IID_ノーアトゥーン']
# item.xml's reward pools (報酬): the Fell Xenologue clear reward (G_拠点_邪竜の章クリア報酬受け取り済み), the Expansion Pass's purchase
# bonuses (DLC購入特典0 and 1: 'Expansion Pass Bonus 1' and '2' in the game's messages) and the free Update Bonus 1 (Patch0特典), taken
# at the Somniel. (Patch3特典 holds engage weapon materials alone.)
REWARD_POOLS = [('邪竜の章クリア', 'Taken at the Somniel once Fell Xenologue is cleared' + PASS_WORDS, 'xeno'),
                ('DLC購入特典0', 'Expansion Pass Bonus, taken at the Somniel' + PASS_WORDS, 'somniel'),
                ('DLC購入特典1', 'Expansion Pass Bonus, taken at the Somniel' + PASS_WORDS, 'somniel'),
                ('Patch0特典', 'Update Bonus 1, taken at the Somniel', 'somniel')]
# The Ancient Well's Transform Items (App.WellSequence.CalcItemExchange): five tiers of random rewards, the tier by the worth of what's
# thrown in (params.xml 井戸期待度N必要価値), each tier's list given through App.RewardData.CalcRewards: every row rolls its own chance
# in a shuffled order, and if none comes up the list is rolled again, up to 8 times, then the likeliest is given.
WELL_POOLS = ['アイテム交換_期待度１', 'アイテム交換_期待度２', 'アイテム交換_期待度３', 'アイテム交換_期待度４', 'アイテム交換_期待度５']
# The Somniel's first chapter: its own rooms (My Room, the Bulletin Board) open once Chapter 2 is cleared.
SOMNIEL_FIRST = 'AID_マイルーム'


def reward_pools():
    """item.xml's 報酬 sheet: {group: [(iid, weight)]}."""
    out, cur = {}, None
    for r in D.rows('item', '報酬'):
        if r['Group']:
            cur = r['Group']
            out[cur] = []
            continue
        if r['Iid']:
            # Each row's chance in percent (App.RewardData.GetPercent: Ratio + Factor x (level - 1), held between Min and Max).
            out[cur].append((r['Iid'], min(max(float(r['Ratio'] or 0), float(r['Min'] or 0)), float(r['Max'] or 100))))
    return out


def somniel_sources(sources, n, story_ids, xeno_end):
    """The donations' gifts (hubinvestment.xml), the Ancient Well's Transform Items, the reward pools and the Order of Heroes set."""
    nxt = {story_ids[k]: story_ids[k + 1] for k in range(len(story_ids) - 1)}

    def after(cid):
        return nxt[f"fe17-{cid.replace('CID_', '').lower()}"]
    hub = {r['AID']: r['ConditionCID'] for r in D.rows('hubarea', 1)}
    somniel = after(hub[SOMNIEL_FIRST])
    board = story_ids.index(after(hub['AID_掲示板']))
    # Donating at the Bulletin Board: each nation's levels give one item at some (BonusItem names a ボーナスアイテム group), the nation
    # open from its chapter (国データ Chapter).
    gifts = {}
    cur = None
    for r in D.rows('hubinvestment', 'ボーナスアイテム'):
        if r['Group']:
            cur = r['Group']
        elif r['ItemId']:
            gifts[cur] = r['ItemId']
    levels, nation = {}, None
    for r in D.rows('hubinvestment', 'レベル情報'):
        if r['Group']:
            nation, k = r['Group'], 0
            continue
        k += 1
        levels[(nation, k)] = (r['BonusItem'], int(r['Cost'] or 0))
    for r in D.rows('hubinvestment', '国データ'):
        if r['IsNotLevel'] == 'true':
            continue
        place = text(r['Name'])
        at = story_ids[max(story_ids.index(after(r['Chapter'])), board)]
        total = 0
        for k in range(1, 6):
            group, cost = levels.get((r['LevelInfo'], k), ('', 0))
            total += cost
            if group in gifts:
                item = n.item_name(gifts[group])
                if item:
                    add_source(sources, item, at, 'gift', f'Given for donating to {place} at the Bulletin Board, level {k} '
                                                         f'({total:,} gold in all)')
    pools = reward_pools()
    well = story_ids.index(after(hub[WELL]))
    worth = {'１２３４５'.index(r['Name'][5]) + 1: int(r['Value']) for r in D.rows('params')
             if re.match(r'^井戸期待度[１２３４５]必要価値$', r['Name'])}
    for tier, group in enumerate(WELL_POOLS, 1):
        rolls = {}
        for iid, pct in pools[group]:
            rolls.setdefault(iid, []).append(pct)
        need = f', items worth {worth[tier]:,} or more' if tier in worth else ''
        for iid, pcts in rolls.items():
            item = n.item_name(iid)
            if not item:
                continue
            chance = (f'a {pcts[0]:g}% chance' if len(pcts) == 1 else
                      'two chances, ' + ' and '.join(f'{p:g}%' for p in pcts))
            add_source(sources, item, story_ids[well], 'random', f'Sometimes given by the Ancient Well when items are thrown in '
                                                                 f'(tier {tier}{need}; {chance})')
            sources[item][-1]['random'] = True
    for group, words, when in REWARD_POOLS:
        for iid in dict.fromkeys(i for i, _ in pools[group]):
            item = n.item_name(iid)
            if item:
                add_source(sources, item, xeno_end if when == 'xeno' else somniel, 'gift', words)
    for iid in ORDER_OF_HEROES:
        item = n.item_name(iid)
        if item:
            add_source(sources, item, somniel, 'gift', 'From the free Order of Heroes Item Set, taken at the Somniel')


# The growth table's engage weapon columns: for any unit, then for each unit type (the game's names: MBSID_<type>).
ENGAGE_COLUMNS = [('EngageItems', None), ('EngageCooperations', 'Cooperation'), ('EngageHorses', 'Horse'), ('EngageCoverts', 'Covert'),
                  ('EngageHeavys', 'Heavy'), ('EngageFlys', 'Fly'), ('EngageMagics', 'Magic'), ('EngagePranas', 'Prana'),
                  ('EngageDragons', 'Dragon')]


def emblem_joins():
    """Where each of your emblems first becomes yours, by its scripts and placements: {gid: (map id, after it)}. A battle's script
    creating it (UnitCreateGodUnit, GodUnitCreate: Celica with Céline in Chapter 4) or a unit placed carrying it who joins (Roy with
    Diamant in Chapter 8) gives it during that battle, a bond script after it (Sigurd after Chapter 3), so both count from the next
    chapter; a Divine Paralogue's at its end (神竜の章_紋章士加入: from the chapter it's played before), the Somniel's once the chapter
    its event waits for is cleared (Edelgard, Dimitri and Claude after Chapter 6). An emblem with a chapter in its id is a foe's."""
    import re
    out = {}

    def note(gid, map_id, after):
        if gid not in out:
            out[gid] = (map_id, after)
    folder = os.path.join(D.ROMFS, 'scripts')
    names = sorted(os.listdir(folder))
    for f in names:
        src = open(os.path.join(folder, f), encoding='utf-8-sig').read()
        key = f[:-4]
        m = re.match(r'^([mseg]\d{3})(_kizuna)?$', key)
        hub = re.search(r'HubIsCompleteChapter\(\s*"(M\d{3})"\s*\)', src)
        for g in re.findall(r'(?:UnitCreateGodUnit\([^,]*,\s*|GodUnitCreate\(\s*|紋章士加入\(\s*)"(GID_[^"_]+)"', src):
            if m:
                note(g, f'fe17-{m.group(1)}', m.group(1)[0] != 'g')
            elif key.startswith('hub_') and hub:
                note(g, f'fe17-{hub.group(1).lower()}', True)
    for f in sorted(os.listdir(os.path.join(D.ROMFS, 'gamedata', 'dispos'))):
        name = f[:-4]
        if not re.match(r'^[mse]\d{3}$', name):
            continue
        for _, rows in D.dispos(name):
            for r in rows:
                if r['Gid'].startswith('GID_') and '_' not in r['Gid'][4:] and r['Force'] in ('0', '2'):
                    note(r['Gid'], f'fe17-{name}', True)
    # The house leaders share one ring (god.xml Change: Edelgard, Dimitri, Claude): it's made as Edelgard and changes between them.
    for g in D.rows('god'):
        for other in D.flag_list(g['Change']):
            if g['Gid'] in out:
                note(other, *out[g['Gid']])
    return out


def write_engravings(story_ids, opens, divine=()):
    """Each emblem's engraving (god.xml: EngraveWord, EngravePower, EngraveWeight, EngraveHit, EngraveCritical, EngraveAvoid,
    EngraveSecure), added to the weapon's own Mt, Wt, Hit, Crit, Avoid and Dodge (App.UnitItem.GetPower...: the item's, its refine
    level's and the engraving's, nothing held), from the chapter its emblem is yours (emblem_joins). The smithy's Engrave lists every
    emblem of yours with one (App.RefineShopEngraveGodMenu.CreateBind); it costs Bond Fragments, the weapon's price times params.xml's
    錬成屋紋章刻印コスト率 (App.ShopCore.GetEngraveCost)."""
    joins = emblem_joins()

    def index(map_id, after):
        if map_id in story_ids:
            return story_ids.index(map_id) + (1 if after else 0)
        return story_ids.index(opens[map_id])
    rows = []
    for g in D.rows('god'):
        # Dimitri's and Claude's words have no text (their ring's engraving is Edelgard's "Rivals", the same numbers).
        if not g['EngraveWord'] or not text(g['EngraveWord']) or g['Gid'] not in joins:
            continue
        at = index(*joins[g['Gid']])
        # The Expansion Pass's emblems (a Divine Paralogue's, the house leaders' ring) engrave only with it.
        pay = {'pass': True} if joins[g['Gid']][0] in divine or g['Gid'] in HOUSE_LEADER_GIDS else {}
        rows.append((at, {'id': g['Gid'].replace('GID_', ''), 'emblem': text(g['Mid']), 'name': text(g['EngraveWord']),
                          'from': story_ids[min(at, len(story_ids) - 1)], **pay,
                          **{k: int(g[f] or 0) for k, f in (('mt', 'EngravePower'), ('wt', 'EngraveWeight'), ('hit', 'EngraveHit'),
                                                            ('crit', 'EngraveCritical'), ('avo', 'EngraveAvoid'),
                                                            ('ddg', 'EngraveSecure'))}}))
    rows.sort(key=lambda r: r[0])
    rate = next(float(r['Value']) for r in D.rows('params') if r['Name'] == '錬成屋紋章刻印コスト率')
    gm.write(GAME, 'fe17Engrave.ts', [
        '/*', " * GENERATED by scripts/build-fe17-maps.py from Fire Emblem Engage's emblem table (god.xml). Do not edit by hand.", ' */',
        '',
        "/** What engraving costs in Bond Fragments: the weapon's price times this (App.ShopCore.GetEngraveCost). */",
        f'export const FE17_ENGRAVE_COST_RATE = {rate}',
        '',
        "/** Each emblem's engraving: what it adds to a weapon's Mt, Wt, Hit, Crit, Avoid and Dodge, from the chapter its emblem is yours"
        " (pass: an Expansion Pass emblem's). */",
        'export const FE17_ENGRAVINGS: { id: string; emblem: string; name: string; from: string; pass?: true; mt: number; wt: number; '
        'hit: number; crit: number; avo: number; ddg: number }[] = [',
        *[f'  {json.dumps(r, ensure_ascii=False)},' for _, r in rows],
        ']'])
    print(f'wrote fe17Engrave.ts: {len(rows)} engravings')


HOUSE_LEADERS = 'Edelgard, Dimitri and Claude'
HOUSE_LEADER_GIDS = {'GID_エーデルガルト', 'GID_ディミトリ', 'GID_クロード'}
# Emblems that are another's switched form, never a ring of their own (god.xml: Eirika's Change list names Ephraim).
SWITCHED_FORMS = {'GID_エフラム'}


def engage_sources(sources, story_ids, opens):
    """Each emblem's engage weapons (god.xml's growth table: at each bond level, for any unit or for one unit type), once the emblem is
    yours (emblem_joins); a weapon at or past the emblem's bond cap once its paralogue lifts the cap (紋章士外伝_レベルキャップ開放 in
    that paralogue's script). The cap (LevelCap, 11 for the twelve of the story) is the first bond level that's locked, so their bond
    stops at 10 (App.GodBond.IsLevelCapNormal: the next level is LevelCap and App.GodUnit.IsUnlockedLevelCap is false); an emblem with
    no unlock variable (UnlockLevelCapVarName empty: Emblem Alear, whose bond follows its wearer's support with Alear,
    App.GodBond.SetLevelFromUnitReliance) has no cap, IsUnlockedLevelCap being true for it."""
    import re
    joins = emblem_joins()
    gods = {r['Gid']: r for r in D.rows('god')}
    lifts = {}
    folder = os.path.join(D.ROMFS, 'scripts')
    for f in sorted(os.listdir(folder)):
        src = open(os.path.join(folder, f), encoding='utf-8-sig').read()
        for name, para in re.findall(r'紋章士外伝_レベルキャップ開放\(\s*"([^"]+)"\s*,\s*"(S\d{3})"', src):
            lifts.setdefault(f'G_{name}レベルキャップ解放', f'fe17-{para.lower()}')

    def index(map_id, after):
        if map_id in story_ids:
            return story_ids.index(map_id) + (1 if after else 0)
        return story_ids.index(opens[map_id])

    table, cur = {}, None
    for r in D.rows('god', '成長表'):
        if r['Ggid']:
            cur = r['Ggid']
        table.setdefault(cur, []).append(r)
    skipped, found = [], {}
    for gid, (map_id, after) in sorted(joins.items(), key=lambda kv: index(*kv[1])):
        g = gods.get(gid)
        if g is None or not g['GrowTable']:
            continue
        # The emblem as the app names it: the house leaders' one ring by its three (god.xml GGID_エーデルガルト shared), Ephraim never
        # (he shares Eirika's table only as her ring's switched form: her Change list), so his rows are hers, once.
        who = HOUSE_LEADERS if gid in HOUSE_LEADER_GIDS else text(g['Mid'])
        if gid in SWITCHED_FORMS:
            continue
        cap = int(g['LevelCap'] or 99) if g['UnlockLevelCapVarName'] else 99
        for r in table.get(g['GrowTable'], []):
            level = int(r['Level'] or 0)
            for col, kind in ENGAGE_COLUMNS:
                for iid in D.flag_list(r[col]):
                    name = D.item_label(iid)
                    if not name:
                        continue
                    at, later, cap_words = map_id, after, ''
                    if level >= cap:
                        lift = lifts.get(g['UnlockLevelCapVarName'])
                        if lift is None:
                            skipped.append(f'{name}: {who} at {level}')
                            continue
                        cap_words = (f' (past bond level {cap - 1}, where its bond stops until {text("MCID_" + lift[5:].upper())} '
                                     'lifts the cap)')
                        if index(lift, False) > index(map_id, after):
                            at, later = lift, False
                    # One weapon for several unit types at one level (Tiki's Fire Breath) is one line.
                    found.setdefault((name, who, level, at, later, cap_words), []).append(text('MBSID_' + kind) if kind else None)
    for (name, who, level, at, later, cap_words), kinds in found.items():
        types = [k for k in kinds if k]
        # The house leaders' ring comes with the Expansion Pass (hub_solanelcommon_p0.lua: GID_エーデルガルト only once
        # HasContent("E0")).
        pay = PASS_WORDS if who == HOUSE_LEADERS else ''
        words = (f"Engage weapon of {who} at bond level {level}" + (f", for {joined(types, 'or')} units" if types and None not in kinds
                                                                            else '') + cap_words + pay)
        add_source(sources, name, at, 'engage-later' if later else 'engage', words)
    if skipped:
        print('engage weapons past a bond cap nothing lifts:', '; '.join(skipped))


def forge_sources(sources, n, story_ids, side_opens=None, pass_maps=()):
    """Evolving at the smithy (item.xml 進化): a weapon becomes another for ore and gold, from the chapter after the smithy opens,
    or after the weapon it's made from first turns up."""
    opens = next(r['ConditionCID'] for r in D.rows('hubarea', 1) if r['AID'] == FACILITY['smithy'])
    first = story_ids.index(f"fe17-{opens.replace('CID_', '').lower()}") + 1
    side_opens = side_opens or {}

    def is_pass(x):
        return x['mapId'] in pass_maps or PASS_WORDS in x['text']
    recipes, base = [], None
    for r in D.rows('item', '進化'):
        if r['Eid']:
            base = r['Eid'].replace('EID_', 'IID_')
            continue
        recipes.append((base, r))
    def index(x):
        # A side map's line counts from the chapter it opens before (fe17Opens), its '-later' one the same.
        mid = x['mapId']
        return story_ids.index(mid) if mid in story_ids else story_ids.index(side_opens[mid]) if mid in side_opens else None
    for _ in range(4):
        for base, r in recipes:
            src, made = n.item_name(base), n.item_name(r['Iid'])
            if not src or not made:
                continue
            have = [x for x in sources.get(src, []) if index(x) is not None and not x['kind'].startswith('foe')
                    and not x.get('random')]
            if not have:
                continue
            free = [x for x in have if not is_pass(x)]
            at = max(first, min(index(x) for x in (free or have)))
            cost = [f"{int(r[k]):,} {w}" for k, w in (('Iron', 'Iron'), ('Steel', 'Steel'), ('Silver', 'Silver')) if r[k] not in ('', '0')]
            words = f"Evolved from {'an' if src[0] in 'AEIOU' else 'a'} {src} at the smithy: {int(r['Price'] or 0):,} gold" + (
                f", {', '.join(cost)}" if cost else '') + ('' if free else PASS_WORDS)
            line = {'mapId': story_ids[at], 'kind': 'forge', 'text': words}
            lst = sources.setdefault(made, [])
            if not any(x['kind'] == 'forge' and x['text'] == words for x in lst):
                lst.append(line)


def main():
    n = Names()
    chapters = {r['Cid']: r for r in D.rows('chapter')}
    maps, sources, used_tids = [], {}, {}
    for name in STORY:
        cid = f'CID_{name}'
        m = battle_map(cid, chapters[cid], n, sources, used_tids)
        maps.append(m)
        print(m['id'], m['heading'], m['title'], f"{m['width']}x{m['height']}", len(m['units']), 'units',
              len(m.get('reinforcements', [])), 'groups', len(m['objects']), 'objects')
    story_ids = [m['id'] for m in maps]
    opens = {}
    for name in SIDE:
        cid = f'CID_{name}'
        m = battle_map(cid, chapters[cid], n, sources, used_tids)
        maps.append(m)
        cond = chapters[cid]['GmapSpotOpenCondition'] or DIVINE_OPENS
        while cond[0] == 'G':
            cond = chapters['CID_' + cond]['GmapSpotOpenCondition'] or DIVINE_OPENS
        opens[m['id']] = story_ids[story_ids.index(f'fe17-{cond.lower()}') + 1]
        print(m['id'], m['heading'], m['title'], 'opens', opens[m['id']], len(m['units']), 'units')
    well = next(r['ConditionCID'] for r in D.rows('hubarea', 1) if r['AID'] == WELL).replace('CID_', '').lower()
    for name in XENO:
        cid = f'CID_{name}'
        m = battle_map(cid, chapters[cid], n, sources, used_tids)
        m['notes'].insert(0, 'Comes with the Expansion Pass.')
        maps.append(m)
        opens[m['id']] = story_ids[story_ids.index(f'fe17-{well}') + 1]
        print(m['id'], m['heading'], m['title'], 'opens', opens[m['id']], len(m['units']), 'units')
    # The skirmishes: one per location whose placement file has foes (m021e is an empty stub), opening with its location.
    for name in STORY + SIDE + XENO:
        rows = dict(D.dispos(name + 'E')) if os.path.exists(os.path.join(D.ROMFS, 'gamedata', 'dispos', name.lower() + 'e.xml')) else {}
        if len(rows.get('Mob00', [])) < 2:
            continue
        m = skirmish_map(name, chapters[f'CID_{name}'], n, used_tids, None)
        maps.append(m)
        own = f'fe17-{name.lower()}'
        opens[m['id']] = opens.get(own) or story_ids[min(story_ids.index(own) + 1, len(story_ids) - 1)]
        print(m['id'], m['title'], 'opens', opens[m['id']], len(m['units']), 'slots')
    for m in trial_maps(n, chapters, used_tids, story_ids, opens):
        maps.append(m)
        print(m['id'], m['title'], 'opens', opens[m['id']], len(m['units']), 'slots')
    gm.write(GAME, 'fe17Opens.ts', [
        '/*', " * GENERATED by scripts/build-fe17-maps.py from the chapter table's world map spots. Do not edit by hand.", ' */', '',
        '/** Each paralogue: the story chapter it opens before (the one after the chapter whose clearing opens it). */',
        'export const FE17_OPENS: Record<string, string> = ' + json.dumps(opens, indent=2)])
    shop_sources(sources, n, story_ids)
    xeno_ids = [f'fe17-{x.lower()}' for x in XENO]
    divine = [f'fe17-{x.lower()}' for x in SIDE if x.startswith('G')]
    somniel_sources(sources, n, story_ids, opens.get(xeno_ids[-1], story_ids[-1]))
    engage_sources(sources, story_ids, opens)
    pass_maps = set(xeno_ids) | set(divine) | {m['id'] for m in maps if m['id'].removesuffix('-sk') in set(xeno_ids) | set(divine)}
    forge_sources(sources, n, story_ids, opens, pass_maps)
    write_engravings(story_ids, opens, set(divine))
    tid_rows = {r['Tid']: r for r in D.rows('terrain')}
    costs = {r['Name']: r for r in D.rows('terrain', 1)}
    info = terrain_info(tid_rows, used_tids, costs)
    # Each map's ground as its battle scene draws it (scripts/fe17_ground.py): its colours, and its plain's dirt (the plain's numbers).
    ground = art_ground.table(GROUND)
    if any(g['dirt'] for g in ground.values()):
        info['ga'] = dict(info['ta'])
    if any(g.get('paving') for g in ground.values()):
        info['gb'] = dict(info['ta'])
    blocks = json.load(open(BUILDINGS, encoding='utf-8')) if os.path.exists(BUILDINGS) else {}
    pieces = set()
    for m in maps:
        terrain_names(m, info)
        if m['id'] in ground:
            art_ground.apply(m, ground[m['id']], lambda code: info[code]['name'], plain='ta', dirt='ga')
            m['fills'] = {code: deepen(c) for code, c in m['fills'].items()}
            # The game's look modelled (its lit render: data-raw/fe17-lit-fills.json) over the unlit art's colours,
            m['fills'].update(LIT_FILLS.get(m['id'], {}))
            # and the colours the game itself shows, where its map was photographed in the emulator's battle map view (each tile's colour
            # off the screen, the median per code: data-raw/fe17-emu-fills.json; the user: the renders aren't the game's look).
            m['fills'].update(EMU_FILLS.get(m['id'], {}))
            separate(m['fills'])
            m['fills'].update(FILLS.get(m['id']) or FILLS.get(m['id'].removesuffix('-sk'), {}))
            # Stone set among its grass (fe17_ground's paving: the Tempest Trials' cobble patches) as paving, the plain's numbers.
            paved = {tuple(t) for t in ground[m['id']].get('paving', [])}
            if paved:
                h = len(m['grid'])
                m['grid'] = [''.join('gb' if (i // 2 + 1, h - y) in paved and r[i:i + 2] == 'ta' else r[i:i + 2] for i in range(0, len(r), 2))
                             for y, r in enumerate(m['grid'])]
        pieces |= draw_buildings(m, blocks.get(m['id'], []))
        ship_wood(m)
        shacks(m)
        pieces |= dais_forts(m)
        # A lone Stairs tile is a stairwell, an opening in the floor where foes come up (the emulator's map view shows them so;
        # the user's notes, Chapter 25's five), drawn as stairs going down (`gl`, the stairs' numbers); the flights stay stairs.
        if stairwells(m):
            info.setdefault('gl', dict(info['tc'], name='Stairs going down'))
        game_looks(m)
        crystal_altars(m)
        pieces |= painted_houses(m, info)
        lights(m)
    # The codes the game's own looks bring in, with the numbers of what they're drawn over.
    used = {r[i:i + 2] for m in maps for r in m['grid'] for i in range(0, len(r), 2)}
    if 't8' in used:
        info['t8'] = dict(info['tb'], name='Bridge')
    if 'gf' in used:
        info['gf'] = dict(info['tl'], name='Ground')
    if 'gg' in used:
        info['gg'] = dict(info['tl'], name='Ground (grass)')
    if 'gb' in used:
        info.setdefault('gb', dict(info['ta']))
    if 'ge' in used:
        info['ge'] = dict(info['ta'])
    # A building drawn as itself works as the Edifice it is, named by what it is.
    for code in sorted(pieces):
        info[code] = dict(info['oe'], name=PIECE_NAMES[code[0]])
    members = []
    for label, col, mv in MOVE_GROUPS:
        members.append((label, sorted({r['Jid'] for r in n.job.values() if r['MoveType'] == str(mv) and r['Name']}), None))
    gm.write_terrain(GAME, TITLE, SCRIPT, info, members, {j: n.class_name(j) for j in n.job},
                     fliers='')
    gm.write_maps(GAME, TITLE, SCRIPT, maps)
    gm.write_sources(GAME, TITLE, SCRIPT, sources, diffs=DIFFS)


# Water its scene leaves to effects it doesn't draw comes out grey or white (the user: the Desert Dunes' white water, Seven Bracelets'
# grey): kept only where it's clearly blue, else the app's own blue.
WATERS = ('we', 'tg', 'wl', 'tf', 'wk')
# The ground units walk, and the walls kept a step darker than every kind of it (the user: the Ancestor's walls blended with its floor).
GROUNDS, WALLS = ('ta', 't1', 'tc', 'td', 'ga', 'gb', 't3', 't2'), ('wa', 'wb', 'wt')
# The darkest a wall is drawn (its value): the viewer draws a wall darker than its void line (src/logic/mapFills.ts) as the void.
WALL_LEAST = 0.16


def separate(fills):
    """A map's colours kept apart (the user, the review of every map: several blend): water the app's blue unless its scene's is
    clearly blue; each wall at least 0.1 darker in value than every ground units walk; and where both are dark enough for the viewer's
    dark-colour lift (src/logic/mapFills.ts) to draw them close, the floor lifted clear of the walls, 0.1 over them as drawn (the user,
    the Final Guardian: dark, it blends)."""
    def rgb(c):
        return [int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)]

    def hexc(r, g, b):
        return '#%02x%02x%02x' % tuple(round(max(0, min(1, v)) * 255) for v in (r, g, b))
    for c in WATERS:
        if c in fills:
            r, g, b = rgb(fills[c])
            if b - max(r, g) < 12 / 255:
                del fills[c]
    grounds = [c for c in GROUNDS if c in fills]
    if not grounds:
        return
    low = min(colorsys.rgb_to_hsv(*rgb(fills[c]))[2] for c in grounds)
    under = min(grounds, key=lambda c: colorsys.rgb_to_hsv(*rgb(fills[c]))[2])
    for c in WALLS:
        if c in fills:
            h, s, v = colorsys.rgb_to_hsv(*rgb(fills[c]))
            # Never pushed into the void (the user: the Final Guardian's, the Instructor's and the Azure Twin's walls came out as the
            # void, their stairs' shaded photos pulling them down): a wall its scene leaves all but black a step under its ground, in
            # the ground's own hue.
            if v < WALL_LEAST:
                gh, gs, _ = colorsys.rgb_to_hsv(*rgb(fills[under]))
                fills[c] = hexc(*colorsys.hsv_to_rgb(gh, gs, max(WALL_LEAST, low - 0.1)))
            elif v > low - 0.1:
                fills[c] = hexc(*colorsys.hsv_to_rgb(h, s, max(WALL_LEAST, low - 0.1)))

    def drawn(c):
        lum = colorsys.rgb_to_hls(*rgb(fills[c]))[1]
        return 0.22 + lum * (0.08 / 0.3) if lum < 0.3 else lum
    walls = [c for c in WALLS if c in fills]
    if not walls:
        return
    top = max(drawn(c) for c in walls)
    if top >= 0.3:
        return
    for c in grounds:
        if drawn(c) < top + 0.1:
            # lifted keeping its chroma, not its saturation (a dark teal kept its saturation and came out neon: Paralogue 6, as the
            # emulator shows it)
            h, lum, s = colorsys.rgb_to_hls(*rgb(fills[c]))
            to = top + 0.1
            chroma = s * (1 - abs(2 * lum - 1))
            room = 1 - abs(2 * to - 1)
            fills[c] = hexc(*colorsys.hls_to_rgb(h, to, min(1, chroma / room) if room else 0))


def shacks(m):
    """A map's junk blocks two tiles by two drawn as wooden shacks over their tiles (SHACKS): decor, the junk's numbers and cracks kept."""
    if not m['id'].startswith(SHACKS):
        return
    h = m['height']
    rows = [[r[i:i + 2] for i in range(0, len(r), 2)] for r in m['grid']]
    w = len(rows[0])
    seen = set()
    for y in range(h):
        for x in range(w):
            if rows[y][x] != 'wz' or (x, y) in seen:
                continue
            comp, todo = set(), [(x, y)]
            while todo:
                p = todo.pop()
                if p in comp or not (0 <= p[0] < w and 0 <= p[1] < h) or rows[p[1]][p[0]] != 'wz':
                    continue
                comp.add(p)
                todo += [(p[0] + 1, p[1]), (p[0] - 1, p[1]), (p[0], p[1] + 1), (p[0], p[1] - 1)]
            seen |= comp
            if comp == {(x, y), (x + 1, y), (x, y + 1), (x + 1, y + 1)}:
                m['decor'] = {**(m.get('decor') or {}), **{f'{a + 1},{h - b}': 'shack' for a, b in comp}}
    for prefix, boxes in SHACK_BOXES.items():
        if m['id'].startswith(prefix):
            for x0, y0, x1, y1 in boxes:
                m['decorBoxes'] = (m.get('decorBoxes') or []) + [[x0, x1, y0, y1]]
                for x in range(max(1, x0), min(w, x1) + 1):
                    for y in range(max(1, y0), min(h, y1) + 1):
                        assert rows[h - y][x - 1] == 'wz', (m['id'], x, y)
                        m['decor'] = {**(m.get('decor') or {}), f'{x},{y}': 'shack'}
    # The rest of its junk, the pieces one or two tiles long, crates (the user, 2026-11-28: "the breakable tiles are all wooden shack
    # tiles if they are 2x2, for the 1x2 size ones, we can make them boxes or marketstalls insted of bricks").
    for y in range(h):
        for x in range(w):
            if rows[y][x] == 'wz' and f'{x + 1},{h - y}' not in (m.get('decor') or {}):
                m['decor'] = {**(m.get('decor') or {}), f'{x + 1},{h - y}': 'crates'}


def carried(tiles, w, h):
    """A painted house only one tile deep against the map's edge carried one tile past it, as past_edge carries the scene's (the tiles
    off the map listed too): each tile past it its neighbour's part, the roof over a front, never a second door; a front along the map's
    bottom edge is its front, nothing under it."""
    xs, ys = [t[0] for t in tiles], [t[1] for t in tiles]
    out = dict(tiles)
    if min(xs) == max(xs) and min(xs) in (1, w):
        dx = -1 if min(xs) == 1 else 1
        out |= {(x + dx, y): 'wall' if part == 'door' else part for (x, y), part in tiles.items()}
    if min(ys) == max(ys) and min(ys) in (1, h) and (min(ys) == h or all(p == 'roof' for p in tiles.values())):
        dy = -1 if min(ys) == 1 else 1
        out |= {(x, y + dy): 'roof' if dy > 0 else part for (x, y), part in list(out.items())}
    return out


def painted_houses(m, info):
    """The towns the user painted (HOUSE_PAINT) drawn as painted (`paintedHouses`, {"x,y": [its group, its part]}): a number's tiles
    side by side of one kind one house, heap of crates or market stall, apart from another number's (a number given to two groups apart
    is two). A house's tiles each its roof, wall or door, the viewer picking its piece by its neighbours in the house, a house one tile
    deep against the map's edge carried past it (carried); boxes crates over their tiles (decor); a stall's tiles along each row its
    stall, its left end to its right. A house or a stall on a tile no unit enters takes its code (`ra`-`rr` by its place, `o5`-`o8`),
    its numbers the same, but junk keeps its own, so it can still be broken. What was drawn over a painted tile is gone, and a house's
    piece, a stall or a heap of crates the user cleared is none of them: a building tile the Edifice's plain blocks (the painter's
    second look, 2026-11-28: "Clear makes a tile none of these"). Returns the codes used."""
    paint = HOUSE_PAINT.get(m['id']) or HOUSE_PAINT.get(PAINT_SHARED.get(m['id'], ''))
    if not paint:
        return set()
    w, h = m['width'], m['height']
    rows = [[r[i:i + 2] for i in range(0, len(r), 2)] for r in m['grid']]
    painted = {tuple(map(int, k.split(','))): v for k, v in paint.items()}
    blocks = info['oe']

    def enters_none(code):
        """A tile no unit enters, as an Edifice: its own code a building's, or its numbers the Edifice's (not junk, which breaks)."""
        if code == 'wz':
            return False
        if code == 'oe' or re.fullmatch('r[a-r]|o[5-8]', code):
            return True
        return code in info and all(info[code].get(f) == blocks.get(f) for f in ('move', 'avo', 'def', 'heal'))
    groups = []
    for n in sorted({v[0] for v in painted.values()}):
        for kind in ('house', 'box', 'stall'):
            for group in parts({t for t, v in painted.items() if v[0] == n and PAINT_KIND[v[1]] == kind}):
                tiles = {t: painted[t][1] for t in group}
                groups.append((kind, carried(tiles, w, h) if kind == 'house' else tiles))
    m['paintedHouses'] = {f'{x},{y}': [i, part] for i, (_, group) in enumerate(groups, 1) for (x, y), part in sorted(group.items())}
    decor = m.get('decor') or {}
    for y in range(1, h + 1):
        for x in range(1, w + 1):
            if (x, y) in painted:
                continue
            if re.fullmatch('r[a-r]|o[5-8]', rows[h - y][x - 1]):
                rows[h - y][x - 1] = 'oe'
            if decor.get(f'{x},{y}') == 'crates':
                del decor[f'{x},{y}']
    used = set()
    for kind, group in groups:
        xs, ys = [t[0] for t in group], [t[1] for t in group]
        side_on = all(p == 'roof' for p in group.values()) and max(xs) - min(xs) < 2 and max(ys) - min(ys) > max(xs) - min(xs)
        for (x, y) in group:
            if not (1 <= x <= w and 1 <= y <= h):
                continue
            k = f'{x},{y}'
            decor.pop(k, None)
            for field in ('looksAs', 'wallLooks', 'standOn'):
                (m.get(field) or {}).pop(k, None)
            if k in (m.get('ruins') or []):
                m['ruins'].remove(k)
            if kind == 'box':
                # crates over the Edifice, as its scene's crates stand (a house's piece or a stall there no more)
                decor[k] = 'crates'
                if re.fullmatch('r[a-r]|o[5-8]', rows[h - y][x - 1]):
                    rows[h - y][x - 1] = 'oe'
                continue
            if not enters_none(rows[h - y][x - 1]):
                continue
            left, right = (x - 1, y) in group, (x + 1, y) in group
            if kind == 'stall':
                rows[h - y][x - 1] = 'o6' if left and right else 'o7' if left else 'o5' if right else 'o8'
            else:
                row = 2 if (x, y - 1) not in group else 0 if (x, y + 1) not in group else 1
                col = 0 if not left and right else 2 if not right and left else 1
                rows[h - y][x - 1] = 'r' + ('jklmnopqr' if side_on else 'abcdefghi')[row * 3 + col]
            used.add(rows[h - y][x - 1])
    m['decor'] = decor
    for field in ('decor', 'looksAs', 'wallLooks', 'standOn', 'ruins'):
        if field in m and not m[field]:
            del m[field]
    m['grid'] = [''.join(r) for r in rows]
    return used


def dais_forts(m):
    """A map's dais of large pillars round a floor with stairs (DAIS_FORTS) drawn as a small stone fort (`qa`-`qi`, the pillars'
    numbers), as Gaiden's and Echoes' are drawn (map_pieces.small_forts): the walls its pieces, its stairs and floor inside."""
    if m['id'] not in DAIS_FORTS:
        return set()
    codes = [[{'wa': 'wx', 'hh': 'bb'}.get(r[i:i + 2], r[i:i + 2]) for i in range(0, len(r), 2)] for r in m['grid']]
    pieces = map_pieces.small_forts(codes)
    rows = [[r[i:i + 2] for i in range(0, len(r), 2)] for r in m['grid']]
    for (y, x), code in pieces.items():
        rows[y][x] = code
    m['grid'] = [''.join(r) for r in rows]
    return set(pieces.values())


def gated(tiles, w, tall):
    """A fort's block whose box lacks only its gate, a tile of its front row units walk through (the Sage Lord's: its protection
    tile in the gate)."""
    xs, ys = [t[0] for t in tiles], [t[1] for t in tiles]
    missing = {(x, y) for x in range(min(xs), max(xs) + 1) for y in range(min(ys), max(ys) + 1)} - tiles
    return len(missing) == 1 and next(iter(missing))[1] == min(ys)


def ship_wood(m):
    """A ship's edifices (the game's 'Ship') drawn in the ship's wood, every one a wooden wall, never crates, and the obstacles on its
    decks as crates (the user, Chapter 18: wood for ships, not bricks or stones; in the game, all its Ship tiles wooden walls)."""
    h = len(m['grid'])
    names = {}
    for code, o in (m.get('terrainOverrides') or {}).items():
        for name, ts in (o.get('tileNames') or {}).items():
            for t in ts:
                names[tuple(t)] = name
        for x in range(1, m['width'] + 1):
            pass
    rows = [[r[i:i + 2] for i in range(0, len(r), 2)] for r in m['grid']]
    over = m.get('terrainOverrides') or {}

    def name(x, y):
        c = rows[h - y][x - 1]
        return names.get((x, y)) or (over.get(c) or {}).get('name') or ''
    # A walled graveyard no unit enters (the game's Cemetery: Fell Xenologue 4's, the user) as its graves on the ground.
    for y in range(1, h + 1):
        for x in range(1, m['width'] + 1):
            if rows[h - y][x - 1] == 'wa' and name(x, y) == 'Cemetery':
                m['decor'] = dict(m.get('decor') or {}, **{f'{x},{y}': 'grave'})
    decks = {(x, y) for y in range(1, h + 1) for x in range(1, m['width'] + 1) if rows[h - y][x - 1] == 't3'}
    if not decks:
        return
    # Its low walls beside its decks, the ship's rails, in its wooden walls' wood (the user, 2026-11-27, the Caring Princess's: 'lets
    # match the wood wall colors').
    m['railsInShipWood'] = True
    for y in range(1, h + 1):
        for x in range(1, m['width'] + 1):
            c = rows[h - y][x - 1]
            if c == 'oe' and name(x, y) == 'Ship':
                m['wallLooks'] = dict(m.get('wallLooks') or {}, **{f'{x},{y}': 'wood'})
                # Every Ship tile (no unit enters) the ship's wooden wall, never the crates its scene stands on some of them (the user,
                # in the game, 2026-11-27: Chapter 18's "all tiles that are ship (impassable) as wood wall tiles").
                (m.get('decor') or {}).pop(f'{x},{y}', None)
            elif c == 'wj' and 'Obstacle' in name(x, y) and any((x + dx, y + dy) in decks for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                m['decor'] = dict(m.get('decor') or {}, **{f'{x},{y}': 'crates'})


def past_edge(tiles, w, h):
    """A house block only one tile deep against the map's edge carried one tile past it, the tiles off the map included (the user, the
    Desert Dunes' and the Oasis's houses the edge cuts: houses running off the map, not bare blocks or a house's front alone)."""
    xs, ys = [t[0] for t in tiles], [t[1] for t in tiles]
    out = set(tiles)
    if min(xs) == max(xs) and min(xs) in (1, w):
        out |= {(0 if min(xs) == 1 else w + 1, y) for _, y in tiles}
    if min(ys) == max(ys) and min(ys) in (1, h):
        out |= {(x, 0 if min(ys) == 1 else h + 1) for x, _ in list(out)}
    return out


def parts(tiles):
    """Tiles in groups side by side."""
    left, out = set(tiles), []
    while left:
        part, todo = set(), [next(iter(left))]
        while todo:
            p = todo.pop()
            if p in part or p not in left:
                continue
            part.add(p)
            todo += [(p[0] + 1, p[1]), (p[0] - 1, p[1]), (p[0], p[1] + 1), (p[0], p[1] - 1)]
        left -= part
        out.append(part)
    return out


def crystal_altars(m):
    """The crystals your units break (TID_水晶_味方破壊: The Shepherd Exalt's three) drawn as the altars they stand on, breakable (the
    user, in the game, 2026-11-27: "make the 3 crystals as breakable altars"): attacked down, each leaves its pedestal (台座, a wall's
    numbers), which the map previews; in an encounter the game puts the pedestal there from the start (the crystal's ChangeEncount), an
    altar no one breaks."""
    ids = TIDS.get(m['id'], {})
    tiles = sorted(t for t, tid in ids.items() if tid == 'TID_水晶_味方破壊')
    if not tiles:
        return
    h = m['height']
    rows = [[r[i:i + 2] for i in range(0, len(r), 2)] for r in m['grid']]
    over = m.setdefault('terrainOverrides', {})
    pedestal = over.setdefault('wa', {'name': 'Pedestal'})
    m['decor'] = dict(m.get('decor') or {}, **{f'{x},{y}': 'altar' for x, y in tiles})
    if m['id'].endswith('-sk'):
        for x, y in tiles:
            rows[h - y][x - 1] = 'wa'
        m['grid'] = [''.join(r) for r in rows]
        if pedestal.get('name') != 'Pedestal':
            pedestal.setdefault('tileNames', {}).setdefault('Pedestal', []).extend([x, y] for x, y in tiles)
        return
    if pedestal.get('name') != 'Pedestal':
        pedestal.setdefault('tileNames', {}).setdefault('Pedestal', []).extend([x, y] for x, y in tiles)
    r = next(r for r in D.rows('terrain') if r['Tid'] == 'TID_水晶_味方破壊')
    hp = [int(r[k] or 0) for k in ('Hp_N', 'Hp_H', 'Hp_L')]
    hp_words = f'{hp[0]} HP' + ('' if len(set(hp)) == 1 else f' (Hard {hp[1]}, Maddening {hp[2]})')
    for x, y in tiles:
        m['changes'].append({'id': f"{m['id']}-open-{x}-{y}", 'trigger': 'breakable', 'tile': {'default': [x, y]},
                             'usableBy': 'Any unit that can attack it',
                             'effect': f'A crystal with {hp_words}: attack it down and its pedestal is left.',
                             'patch': [{'tile': [x, y], 'becomes': 'wa'}]})


def game_looks(m):
    """A map's tiles drawn as the game names them (TIDS; the user's review, 2026-11-26): its rocks, boulders and lone peaks rock
    outcrops in their own colour, its sky (空) the void, its large pillars, beacons, candelabras, statues, coffins and palisades drawn
    over their tiles on the ground round them, a cave's walls its rock, a crater in lava the lava, stone bridges, paved roads and towns,
    low walls and bare buildings in its walls' stone; its bridges whole and its ruins varied."""
    mid = m['id']
    own = mid.removesuffix('-sk')
    ids = TIDS.get(mid, {})
    h, w = m['height'], m['width']
    rows = [[r[i:i + 2] for i in range(0, len(r), 2)] for r in m['grid']]

    def code(x, y):
        return rows[h - y][x - 1] if 1 <= x <= w and 1 <= y <= h else None

    def recode(old, new):
        for r in rows:
            r[:] = [new if c == old else c for c in r]
    decor = dict(m.get('decor') or {})
    looks, looks_as = dict(m.get('wallLooks') or {}), dict(m.get('looksAs') or {})
    fills = m.get('fills') or {}
    # Rock outcrops, block by block.
    seen = set()
    for (x, y), tid in sorted(ids.items()):
        if tid not in ROCK_CODE or (x, y) in seen or code(x, y) != ROCK_CODE[tid]:
            continue
        kinds = ROCKS if tid in ROCKS else PEAKS
        block, todo = set(), [(x, y)]
        while todo:
            p = todo.pop()
            if p in block or ids.get(p) not in kinds or code(*p) != ROCK_CODE[ids[p]]:
                continue
            block.add(p)
            todo += [(p[0] + 1, p[1]), (p[0] - 1, p[1]), (p[0], p[1] + 1), (p[0], p[1] - 1)]
        seen |= block
        edge = any(a in (1, w) or b in (1, h) for a, b in block)
        for a, b in block:
            if (own.startswith(ALL_OUTCROPS) or ids[a, b] == 'TID_大岩' or (kinds is ROCKS and not (edge and len(block) > EDGE_CLIFF))
                    or (kinds is PEAKS and (not edge or len(block) <= LONE_PEAK) and len(block) <= SMALL_PEAK)):
                decor.setdefault(f'{a},{b}', 'outcrop')
    for (x, y), tid in ids.items():
        k = f'{x},{y}'
        if tid in DECOR_TIDS and code(x, y) in ('wa', 'wj'):
            decor.setdefault(k, DECOR_TIDS[tid])
        elif tid == 'TID_空' and code(x, y) == 'wd':
            looks[k] = 'void'
        elif tid == 'TID_崩れた床' and code(x, y) == 'wd':
            # A collapsed floor a hole, as the Tellius games' bridge holes are drawn (the user, in the game, 2026-11-27: Chapter 7's
            # "cliff tiles in that map are actually holes", "build them as the bridge holes in the radiant games").
            looks[k] = 'pit'
        elif tid == 'TID_進入不可' and own.startswith(VOID_BEYOND) and code(x, y) == 'wa':
            looks[k] = 'void'
        elif tid == 'TID_噴火口' and code(x, y) == 'wd' and any(code(x + dx, y + dy) == 'wp' for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
            # A crater amid the lava the lava round it (the user, the Lady of the Plains' volcano: keep these as lava), its numbers kept.
            looks_as[k] = 'wp'
        elif own in CAVE_WALLS and code(x, y) == 'wa':
            (x0, x1, y0, y1), rock = CAVE_WALLS[own]
            if not (x0 <= x <= x1 and y0 <= y <= y1) or (x, y) in rock:
                looks_as[k] = 'wt'
    for x, y in PILLARS.get(own, ()):
        decor[f'{x},{y}'] = 'pillar'
    if own in PILLARS and m.get('ruins'):
        m['ruins'] = [k for k in m['ruins'] if k not in {f'{x},{y}' for x, y in PILLARS[own]}]
    # Low walls and the buildings its scene shows as no house, fort or stall in its walls' stone (the user: the Kingdom of Might's
    # stone bricks one colour, the Ancestor's low walls its ice).
    if fills.get('wa'):
        if any(tid == 'TID_低い壁' for tid in ids.values()):
            fills['wg'] = fills['wa']
        if any(c == 'oe' for r in rows for c in r):
            fills['oe'] = fills['wa']
    if own.startswith(PAVED_ROADS) and any('tl' in r for r in rows):
        recode('tl', 'gf')
        fills['gf'] = fills.get('tl', '#c6c3b4')
    if own in TOWN_PAVING:
        colour, top, mask = TOWN_PAVING[own]
        for i, line in enumerate(mask):
            for x, c in enumerate(line, 1):
                if c == '#' and code(x, top - i) in ('ta', 'tl', 'ga'):
                    rows[h - (top - i)][x - 1] = 'gb'
        fills['gb'] = colour
    for x, y in PAVING_MORE.get(own, []):
        assert code(x, y) in ('ta', 'tl', 'ga'), (mid, x, y, code(x, y))
        rows[h - y][x - 1] = 'gb'
    if own in CHECKER_PATHS:
        x0, x1 = CHECKER_PATHS[own]
        for y in range(1, h):
            for x in range(1, w + 1):
                if code(x, y) == 'gf' and not x0 <= x <= x1 and (x + y) % 2 == 0:
                    rows[h - y][x - 1] = 'gg'
        fills['gg'] = fills.get('ta', '#6a8a3a')
    for x, y in WHITE_STONES.get(own, []):
        assert code(x, y) == 'ta', (mid, x, y, code(x, y))
        rows[h - y][x - 1] = 'gf'
    for (x, y), ground in STAND_ON.get(own, {}).items():
        m['standOn'] = {**(m.get('standOn') or {}), f'{x},{y}': ground}
    if own.startswith(ONE_STONE):
        for (x, y), tid in ids.items():
            if (code(x, y) == 'wj' and tid == 'TID_低い壁') or code(x, y) == 'wz':
                looks_as[f'{x},{y}'] = 'wa'
    for (x, y), kind in TILE_DECOR.get(own, {}).items():
        decor[f'{x},{y}'] = kind
    if own in STONE_GROUND:
        top, mask = STONE_GROUND[own]
        for i, line in enumerate(mask):
            for x, c in enumerate(line, 1):
                if c in 'SP' and code(x, top - i) == 'ta':
                    rows[h - (top - i)][x - 1] = 'ge' if c == 'S' else 'gb'
        # Its trees and rubble on the ground round them, its paving where most of it is (the user, in the game, 2026-11-27: "lets get
        # the pebbles to match the background correctly").
        stand = {}
        for y in range(1, h + 1):
            for x in range(1, w + 1):
                near = Counter(code(x + dx, y + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1) if dx or dy)
                near = {c: n for c, n in near.items() if c in ('ge', 'gb', 'ta')}
                if code(x, y) in ('ba', 'wj') and near:
                    stand[f'{x},{y}'] = max(near, key=lambda c: (near[c], c == 'ge'))
        m['standOn'] = dict(m.get('standOn') or {}, **stand)
    if own.startswith(STONE_BRIDGES):
        recode('tb', 't8')
    m['grid'] = [''.join(r) for r in rows]
    if any(c in ('tb', 't8') for r in rows for c in r):
        m['wideBridges'] = True
    if m.get('ruins'):
        m['variedRuins'] = True
    if own.startswith(BRICK_WALLS):
        m['plainRubble'] = True
    for field, value in (('decor', decor), ('wallLooks', looks), ('looksAs', looks_as)):
        if value:
            m[field] = value
    if 'outcrop' in decor.values():
        m['outcropTint'] = OUTCROP_COLOURS.get(own, True)


def split_rects(tiles, max_w=6, max_h=4):
    """A block's tiles parted into rectangles two to six wide and up to four tall, the biggest first: (rects, tiles left over)."""
    left = set(tiles)
    out = []
    while True:
        best = None
        for x, y in sorted(left):
            for w in range(2, max_w + 1):
                for hh in range(1, max_h + 1):
                    cells = {(x + i, y + j) for i in range(w) for j in range(hh)}
                    if not cells <= left:
                        continue
                    score = (w * hh, min(w, hh))
                    if best is None or score > best[0]:
                        best = (score, cells)
        if not best:
            return out, left
        out.append(best[1])
        left -= best[1]


def scene_houses(b):
    """Whether a block's houses as its scene stands them account for it (scripts/fe17_buildings.py --houses): every house model on it
    one of them, and the houses most of what isn't crates or market goods; else (houses built of parts no name says, Chapter 13's
    market) the block is parted by rectangles."""
    houses, between = b.get('houses') or [], b.get('between') or {}
    if not houses or 'house' in between.values():
        return False
    goods = sum(1 for k in between.values() if k in ('crates', 'stall'))
    return len(b['tiles']) - len(between) >= 0.6 * (len(b['tiles']) - goods)


def draw_buildings(m, blocks):
    """Draws each block of a map's Edifice tiles as the building its scene shows there (scripts/fe17_buildings.py; the user's calls,
    the review of every map: villages, windmills, yurts, forts and ruins, not blocks of wall): a house drawn whole (`ra`-`rr`), a fort
    as a castle (`ca`-`ci`), a market's stalls along their rows (`o5`-`o8`), a windmill, a yurt or crates drawn over their tiles
    (`decor`), a ruin (or a ruined village's house) in ruins (`ruins`); the rest stay blocks of wall. Returns the piece codes used."""
    rows = [[r[i:i + 2] for i in range(0, len(r), 2)] for r in m['grid']]
    h = len(rows)
    width = m['width']
    ruined = m['id'].startswith(RUINED)
    whole = {'r': set(), 'c': set()}
    cuts = []
    for prefix, hand in HAND_BLOCKS.items():
        if m['id'].startswith(prefix):
            mine = {t for _, ts in hand for t in ts}
            blocks = [b for b in blocks if not mine & {tuple(t) for t in b['tiles']}] + \
                [{'kind': kind, 'names': [], 'tiles': [list(t) for t in ts], 'houses': [], 'between': {}} for kind, ts in hand]
    wreck = next((v for k, v in WRECKS.items() if m['id'].startswith(k)), None)

    owner = {}

    def houses(rects):
        """Houses side by side, each drawn whole and apart from its neighbours (those of other blocks too: the user's by hand)."""
        for rect in rects:
            k = len({*owner.values()}) + 1
            whole['r'] |= rect
            for t in rect:
                owner[t] = k
            for x, y in rect:
                for n, a, b in (((x + 1, y), (x, y), (x + 1, y)), ((x - 1, y), (x - 1, y), (x, y)), ((x, y - 1), (x, y), (x, y - 1)),
                                ((x, y + 1), (x, y + 1), (x, y))):
                    if n in owner and owner[n] != k:
                        cuts.append(((a[0] - 1, h - a[1]), (b[0] - 1, h - b[1])))

    for b in blocks:
        tiles = {tuple(t) for t in b['tiles']}
        kind = 'ruins' if b['kind'] == 'house' and ruined else b['kind']
        look = wreck
        three = next((v for k, v in WRECKS_3X3.items() if m['id'].startswith(k)), None)
        if not look and three and b['kind'] == 'house':
            # three by three, or two by three against the map's edge, carried past it (the user, 2026-11-28: "(2, 12) village 2x3 cut
            # off village ruins", "2x3 ruin house just cut off the map (1, 12)")
            bx, by = {t[0] for t in tiles}, {t[1] for t in tiles}
            grown = set(tiles)
            if len(tiles) == len(bx) * len(by) == 6 and len(bx) == 2 and (min(bx) == 1 or max(bx) == width):
                grown |= {(0 if min(bx) == 1 else width + 1, y) for y in by}
            if len(tiles) == len(bx) * len(by) == 6 and len(by) == 2 and (min(by) == 1 or max(by) == h):
                grown |= {(x, 0 if min(by) == 1 else h + 1) for x in bx}
            if len(grown) == 9 and len({t[0] for t in grown}) == 3 == len({t[1] for t in grown}):
                look, tiles = three, grown
        if look and b['kind'] == 'house':
            kind = 'wreck'
        if kind == 'ruins' and m['id'].startswith(BRICK_WALLS):
            kind = None
        if kind == 'house':
            tiles = past_edge(tiles, width, h)
        xs, ys = [t[0] for t in tiles], [t[1] for t in tiles]
        w, tall = max(xs) - min(xs) + 1, max(ys) - min(ys) + 1
        box = len(tiles) == w * tall
        if m['id'].startswith(CANAL_TOWNS) and kind in ('crates', 'stall'):
            kind = 'crates' if min(w, tall) == 1 else None
        if kind == 'wreck':
            # Its houses in ruins drawn whole over their boxes (WRECKS), each house the scene stands there, one the map's edge cuts
            # carried past it.
            rects = [past_edge({tuple(t) for t in hs}, width, h) for hs in b.get('houses') or []]
            if not rects or not tiles <= set().union(*rects):
                # (the scene's houses not the whole block: the block whole where it's a box, Chapter 6's at (5, 12))
                rects = [tiles] if box else split_rects(tiles)[0]
            for rect in rects:
                rx, ry = [t[0] for t in rect], [t[1] for t in rect]
                m['decorBoxes'] = (m.get('decorBoxes') or []) + [[min(rx), max(rx), min(ry), max(ry)]]
                m['decor'] = dict(m.get('decor') or {}, **{f'{x},{y}': look for x, y in rect if 1 <= x <= width and 1 <= y <= h})
            continue
        if kind == 'ruins':
            m['ruins'] = sorted(set(m.get('ruins', [])) | {f'{x},{y}' for x, y in tiles})
        elif kind == 'house' and scene_houses(b) and not (box and 2 <= w <= 6 and tall <= 4):
            # The houses as the scene stands them, each house model's own tiles (scripts/fe17_buildings.py --houses; the user, in the
            # game, 2026-11-27: Chapter 19's town had "way too many tiles for villages together, instead of where they should be split
            # to different houses"), one past the map's edge carried past it; what stands between them its crates, else the block's
            # own tiles.
            rects = []
            for hs in b['houses']:
                ht = {tuple(t) for t in hs}
                hx, hy = [t[0] for t in ht], [t[1] for t in ht]
                hw, hh = max(hx) - min(hx) + 1, max(hy) - min(hy) + 1
                if max(hw, hh) <= 6 and min(hw, hh) <= 4:
                    # One house, though a corner of its plan is open ground (Chapter 19's at (11, 17)): drawn as one, not parted.
                    rects.append(ht)
                    continue
                # A house too big to draw as one: its biggest rectangles.
                more, left = split_rects(ht)
                rects += more
                m['decor'] = dict(m.get('decor') or {}, **{f'{x},{y}': 'house' for x, y in left if 1 <= x <= width and 1 <= y <= h})
            houses(rects)
            m['decor'] = dict(m.get('decor') or {}, **{k: 'crates' for k, v in b['between'].items() if v == 'crates'})
            for k, v in b['between'].items():
                if v == 'stall':
                    x, y = map(int, k.split(','))
                    rows[h - y][x - 1] = 'XS'
        elif kind == 'house' and box and 2 <= w <= 6 and tall <= 4:
            houses([tiles])
        elif kind == 'house':
            # A block of several houses (and what stands between them) the scene shows as one: parted into houses, the biggest
            # rectangles first, each two to six wide (the user, Chapter 19's town: houses, not blocks of wall).
            rects, left = split_rects(tiles)
            # What's left over: a strip against the map's edge carried past it (a house the edge cuts), else a small house on its tile.
            for strip in parts(left):
                carried = past_edge(strip, width, h)
                cx, cy = [t[0] for t in carried], [t[1] for t in carried]
                cw, ch = max(cx) - min(cx) + 1, max(cy) - min(cy) + 1
                if carried != strip and len(carried) == cw * ch and 2 <= max(cw, ch) <= 6 and min(cw, ch) <= 4:
                    rects.append(carried)
                else:
                    m['decor'] = dict(m.get('decor') or {}, **{f'{x},{y}': 'house' for x, y in strip if 1 <= x <= width and 1 <= y <= h})
            houses(rects)
        elif kind == 'fort' and not m['id'].startswith(NO_FORTS) and (box or gated(tiles, w, tall)) and 3 <= w <= 6 and 2 <= tall <= 4:
            whole['c'] |= tiles
        elif kind == 'stall':
            for x, y in tiles:
                rows[h - y][x - 1] = 'XS'
        elif (kind == 'windmill' and box and (w, tall) == (2, 2)) or (kind == 'yurt' and box and (w, tall) == (3, 2)) or kind == 'crates':
            m['decor'] = dict(m.get('decor') or {}, **{f'{x},{y}': kind for x, y in tiles})
        elif kind == 'windmill' and box and (w, tall) == (2, 1) and max(ys) == h:
            # A windmill the map's top edge cuts (Floral Field 3's: the user, 2026-11-27, 'the bottom 2 tiles of the windmill like (1, 2)
            # (2, 2) are'): its bottom half on the map, drawn as the windmill's bottom tiles.
            m['decor'] = dict(m.get('decor') or {}, **{f'{x},{y}': 'windmill' for x, y in tiles})
        elif kind == 'windmill' and box and (w, tall) == (2, 1) and min(ys) == 1:
            # One the bottom edge cuts (Floral Field 2's: the user, 2026-11-28, "(10, 1) (9, 1) top 2 tiles of windmill"): its top half on
            # the map, its box running off it.
            m['decor'] = dict(m.get('decor') or {}, **{f'{x},{y}': 'windmill' for x, y in tiles})
            m['decorBoxes'] = (m.get('decorBoxes') or []) + [[min(xs), max(xs), 0, 1]]
        elif kind == 'windmill':
            # A windmill in its fenced yard (Paralogue 1's, the user: not a block of wall): the windmill over the yard's middle two by
            # two, the yard's other tiles its fences.
            cx, cy = sum(xs) / len(xs), sum(ys) / len(ys)
            fits = [(x, y) for x, y in tiles if {(x, y), (x + 1, y), (x, y + 1), (x + 1, y + 1)} <= tiles]
            if fits:
                x0, y0 = min(fits, key=lambda t: (t[0] + 0.5 - cx) ** 2 + (t[1] + 0.5 - cy) ** 2)
                mill = {(x0, y0), (x0 + 1, y0), (x0, y0 + 1), (x0 + 1, y0 + 1)}
                m['decor'] = dict(m.get('decor') or {}, **{f'{x},{y}': 'windmill' for x, y in mill})
                m['wallLooks'] = dict(m.get('wallLooks') or {}, **{f'{x},{y}': 'fence' for x, y in tiles - mill})
    used = set()
    for group, tiles in whole.items():
        if not tiles:
            continue
        # A ring of tiles round the map, for houses carried past its edge: each piece placed as if the house went on.
        marked = [['..'] * (width + 2)] + [['..'] + row[:] + ['..'] for row in rows] + [['..'] * (width + 2)]
        for x, y in tiles:
            marked[h - y + 1][x] = 'XB'
        placed = map_pieces.place([''.join(r) for r in marked], 'XB', group, {'XB'}, side_on=group == 'r',
                                  cuts=[((a[0] + 1, a[1] + 1), (b[0] + 1, b[1] + 1)) for a, b in cuts] if group == 'r' else ())
        for x, y in tiles:
            if 1 <= x <= width and 1 <= y <= h:
                rows[h - y][x - 1] = placed[h - y + 1][2 * x:2 * x + 2]
                used.add(rows[h - y][x - 1])
    if any('XS' in r for r in rows):
        placed = map_pieces.stalls([''.join(r) for r in rows], 'XS')
        rows = [[r[i:i + 2] for i in range(0, len(r), 2)] for r in placed]
        used |= {c for r in rows for c in r if c in ('o5', 'o6', 'o7', 'o8')}
    m['grid'] = [''.join(r) for r in rows]
    return used


# Its battle scenes are seen with no light and no grading, so their colours come out pale (the user: several maps looked bleached):
# each colour deepened as the game's own look has it, its highlights brought down toward the middle and its colour a little stronger
# (its chroma, so a pale colour brought down doesn't turn vivid: snow stays snow). The order of the map's colours is kept, so its
# walls stay darker than its floors.
HIGHLIGHT, KEEP, MORE_COLOUR = 0.55, 0.55, 1.2


def deepen(hexc):
    r, g, b = (int(hexc[i:i + 2], 16) / 255 for i in (1, 3, 5))
    h, lum, sat = colorsys.rgb_to_hls(r, g, b)
    chroma = sat * (1 - abs(2 * lum - 1)) * MORE_COLOUR
    if lum > HIGHLIGHT:
        lum = HIGHLIGHT + (lum - HIGHLIGHT) * KEEP
    room = 1 - abs(2 * lum - 1)
    r, g, b = colorsys.hls_to_rgb(h, lum, min(1.0, chroma / room) if room else 0)
    return '#%02x%02x%02x' % tuple(round(c * 255) for c in (r, g, b))


if __name__ == '__main__':
    main()
