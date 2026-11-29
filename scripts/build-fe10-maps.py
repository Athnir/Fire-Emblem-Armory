"""
Builds Radiant Dawn's maps from the game's own files:

- src/data/fe10/fe10Terrain.ts: the terrain table (Def, Avoid, healing and the cost for each movement
  group), from FE10Data.cms.
- src/data/fe10/fe10Maps.ts: each chapter's terrain grid (zmap/bmapPPNN/map.cmp), its units (dispos_*.bin)
  and, from the chapter script (Scripts/CPPNN.cmb): who starts where, reinforcements and when they come,
  chests, villages, doors, buried treasure, goals and talks. The win and lose conditions come from the
  chapter table in FE10Data.cms.

Difficulties: Easy, Normal and Hard, as the game names them. The placement files are dispos_n (Easy) and
dispos_h (Normal and Hard); the scripts test only Normal(), which is true on Easy alone (the Japanese
release's Normal), and the *SetMode helpers take a flag for each difficulty. Hard adds the chapter record's
levels to the auto-levelled foes.

Coordinates: the game counts from the top-left corner (0, 0); the app counts from the bottom-left (1, 1),
so (x, y) becomes (x + 1, height - y). Each map is cut to the playable grid its own file stores (border()).
Formats are in data-raw/fe10/README.md.
Run:  python scripts/build-fe10-maps.py
"""
import copy
import importlib.util
import json
import os
import re
import struct
import sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fe9_cmb  # noqa: E402
from fe10_files import FE10, GameData, read_text  # noqa: E402
from fe9_files import lz10, unpack  # noqa: E402
from terrain_codes import encode, encode_map  # noqa: E402
import map_pieces  # noqa: E402
import tellius_minimaps  # noqa: E402

fe9_cmb.FE9 = FE10
Script = fe9_cmb.Script
# Path of Radiance's map builder: the shared readers and the cropping.
_spec = importlib.util.spec_from_file_location('fe9maps', os.path.join(HERE, 'build-fe9-maps.py'))
fe9maps = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(fe9maps)
Reloc, crop_to, flag_tests, expand = fe9maps.Reloc, fe9maps.crop_to, fe9maps.flag_tests, fe9maps.expand

ROOT = os.path.join(HERE, '..')
OUT_DIR = os.path.join(ROOT, 'src', 'data', 'fe10')

# The game's terrain names (without their variant digits) -> the app's map letters. Terrains that share a
# letter must share their stats (checked below).
LETTERS = {
    # The ground, each kind as itself (they work alike).
    '平地': 'G', '訪問': 'G', '雪原': 'Z', '石畳': 'U', '洞窟': 'V', '船': 'D', '床': 'T', 'スイッチ': 'T', '台座': '{', '財宝': '*',
    '階段': 'S', '橋': 'b', '橋蓋': 'b',
    '制圧': 't', '到達': 't', '離脱': 't', '防衛': 't',
    '茂み': 'f', '深い茂み': 'f', '葦': 'f', '光の茂み': 'H', '回復': 'H',
    '川': 'w', '浅瀬': 'w', '湿地': 'P', '沼': 'M', '砂地': 's', '砂漠': 's',
    '海岸': 'W', '山道': 'W', '荒地': 'W', '段差': 'E', '低い崖': 'E',
    '海': 'a', '湖': 'a', '水路': 'a', '池': 'u', '堀': 'u',
    '崖': 'C', '岩': 'O', '溶岩': '~', '落石': 'C', '雪山': 'n',
    '木': 'k', 'ヤシ': 'k', 'サボテン': 'k', '枯れ木': 'k', '倒木': 'k', '森': 'k', '樹海': 'k',
    # Buildings by what they are: houses and the town's shops and stores (drawn as their village's pieces), roofs, props (crates,
    # barrels, carts), ruins; the rest (tents, camps, shrines, animals, statues, torches) a plain building.
    **{n: '%' for n in ('民家', '酒場', '厩', '倉庫', '武器屋', '道具屋', '拠点')},
    '屋根': '7', '樽': '=', '荷物': '&', '小物': '+', '馬車': '+', '市場': '$', '遺跡': '1', '廃墟': '1',
    '収容所': '^', '監視塔': '|',
    **{n: 'B' for n in ('テント', '祠', '古井戸', 'ダミー', '花壇', '焚き火', '馬', 'ロバ', '牛', '石像', '噴水', 'たいまつ')},
    **{n: 'l' for n in ('柵', '射柵', '土嚢', '壊れる土嚢', '外壁', '外射壁', '壊れる外壁', '壊れる外射壁', '外柱', '外扉')},
    '穴': 'x', '奈落': 'X', '滝': 'X', '空': 'R', '雲': 'J', '回復壷': 'I',
    # The Tower's floors (the Endgame): healing, Def, Def x2 and Res.
    '回復床': 'h', '防御床': 'A', '防御床２倍': 'q', '魔防床': 'm', '防御床３': 'y',
    '宝箱': 'c', '投石器': 'L', 'アーチ': 'L',
    # Walls by what they are: a castle's (its halls, keeps, forts, mansions), a temple's; the rest a plain wall.
    **{n: '0' for n in ('室内壁', '室内射壁', '城', '砦', '館')}, '神殿': '3',
    '教会': '!',
    **{n: '#' for n in ('移動不可', '未設定', '塔', '風車', '灯台', '闘技場', '進入禁止', '壊れる壁', '壊れる射壁')},
    # A pillar no one can enter is a wall: the pillar icon is kept for ones a unit can stand on (Fates').
    '柱': '0', '扉': 'd',
}
# The app's name for each letter on Radiant Dawn's maps.
LETTER_NAMES = {
    '.': 'Plain / floor', 'S': 'Stairs', 'b': 'Bridge', 't': 'Goal tile', 'f': 'Thicket', 'H': 'Healing thicket',
    'w': 'River / shallows', 'P': 'Wetland', 'M': 'Swamp', 's': 'Sand / desert', 'W': 'Mountain path / wasteland',
    'E': 'Ledge / low cliff', 'a': 'Sea / lake', 'u': 'Pond / moat', 'C': 'Cliff', 'O': 'Rock', 'n': 'Snowy peak',
    'k': 'Tree / forest', 'B': 'Building / object', 'l': 'Fence / outer wall', 'x': 'Hole', 'X': 'Abyss / waterfall', 'c': 'Chest',
    'L': 'Ballista', 'R': 'Sky', 'J': 'Cloud', 'I': 'Healing jar', 'N': 'Beside a healing jar',
    'h': 'Healing floor', 'A': 'Defense floor', 'q': 'Strong defense floor', 'm': 'Resistance floor',
    'y': 'Defense floor (Avo +15)', 'o': 'Burning ground', '#': 'Wall / structure', 'p': 'Pillar', 'd': 'Door', 'v': 'Village',
    'G': 'Plain', 'T': 'Floor', 'U': 'Paving', 'Z': 'Snowfield', 'D': 'Deck', 'V': 'Cave floor', '0': 'Castle wall', '1': 'Ruins',
    '3': 'Temple wall', '7': 'Roof', '=': 'Barrels', '&': 'Crates', '+': 'Odds and ends', '$': 'Market stall',
    '%': 'House / building', '~': 'Lava', '!': 'Church', '^': 'Prison camp', '|': 'Watchtower', '*': 'Treasure (gold piles)',
    '5': 'Sandstone wall', 'Q': 'Roof (closed room)',
    '{': 'Pedestal (a wooden platform)', '}': 'Floor (carpet)', ']': 'Floor (another level)',
}
# Each laguz strike family's race, by its tribe's plain class (the class's own name in the game's text): the royals' Great forms
# go with their tribe, as the user settled. The black dragons' two families, which the game names alike ('Breath') and neither
# Great, go by their classes: Dheginsea's Dragon King and Kurthnaga's Dragon Prince.
STRIKE_RACE = {'IID_LIONFANG': 'JID_LION', 'IID_KINGFANG': 'JID_LION', 'IID_TIGERFANG': 'JID_TIGER', 'IID_NAIL': 'JID_CAT',
               'IID_WOLFFANG': 'JID_WOLF', 'IID_KINGFANG_W': 'JID_WOLF', 'IID_CLAW': 'JID_HAWK', 'IID_KINGCLAW': 'JID_HAWK',
               'IID_BEAK': 'JID_CROW', 'IID_KINGBEAK': 'JID_CROW', 'IID_REDBREATH': 'JID_REDDRAGON',
               'IID_WHITEBREATH': 'JID_WHITEDRAGON', 'IID_BLACKBREATH': 'JID_DRAGONKING', 'IID_BLACKBREATH_K': 'JID_DRAGONPRINCE'}
# Movement groups: the game's movement types that share every terrain cost, named as players know them.
GROUP_NAMES = {0: 'Infantry', 4: 'Armour', 5: 'Generals', 6: 'Mages & priests', 8: 'Cavalry', 9: 'Paladins & Valkyries',
               10: 'Fliers', 11: 'Thieves', 13: 'Bandits', 14: 'Beast laguz', 16: 'Beast laguz (Mov 9 classes)',
               15: 'Dragon laguz', 17: 'Dragon laguz (Mov 6 classes)', 21: 'Rafiel', 22: 'Black Knight'}
# The difficulties and the placement file each reads. The new-game menu sets the difficulty byte to 0 on Easy, 1 on Normal and
# 2 on Hard, and DisposRank, InstantDisposRank and JoinRank complete a group's name with '_n' on 0 and '_h' on 1 and 2 (main.dol
# 0x8010de10): Normal and Hard share dispos_h, and there's no '_m'.
DIFFS = {'Easy': 'n', 'Normal': 'h', 'Hard': 'h'}
# What the scripts' difficulty tests return on each difficulty (main.dol 0x8009940c-0x800994b0): Normal() is true on Easy only
# (the Japanese release's Normal), Hard() on Normal, Maniac() on Hard, and Easy() on a byte of 3, which is never set.
TRUE_ON = {'Normal': {'Easy'}, 'Hard': {'Normal'}, 'Maniac': {'Hard'}, 'Easy': set()}
# The *SetMode helpers (startup.cmb handlers 523-528) take a group and a flag for each difficulty, `DisposSetMode(group, Easy,
# Normal, Hard)`, and place the group (DisposRank and the rest) only on a difficulty whose flag is set.
SET_MODE = ('Easy', 'Normal', 'Hard')
DISPOS_CALLS = ('Dispos', 'DisposRank', 'InstantDispos', 'InstantDisposRank', 'InstantDisposFirstRank', 'DisposContinueRank',
                'DisposFirstRank', 'DisposAsynchronousRank', 'InstantDisposContinueRank',
                'DisposSetMode', 'DisposWarpRank', 'DisposAsynchronous', 'EvArrayDispos',
                'DisposWarp', 'DisposContinue', 'DisposContinueAsync', 'DisposFirst', 'InstantDisposFirst')
PHASE = {0: 'player phase', 1: 'enemy phase', 2: 'ally phase'}

# The ground's kinds that work as plain ground (each drawn as itself): plain, floor, paving, snowfield, deck, cave floor.
PLAIN = set('GTUZDV')
# Tiles the user found to be buildings in-game where the map files have open ground (game coordinates).
TILE_FIXES = {'0102': {(5, 5): '%', (6, 5): '%'}}
# Fog of war: the scripts turn it on with SetSight(1) (Part 1 Ch.9, Part 3's Prologue); these two set it some
# other way, not yet found in the files, and fireemblemwod.com reports their fog.
FOG_PER_WOD = {'0203', '0302'}
# and this one Fire Emblem Wiki gives (its weather, 'Fog of war', every difficulty): Part 3 Ch.6 (the user, 2026-11-28, 'im fairly
# certian that the map, a reason to fight, has fog'; their note 'we can darken the map to the same level of 2-2', its veil).
FOG_PER_WIKI = {'0307'}
# Part 1 Ch.6's two maps share one map file, so each keeps the part of its grid that fireemblemwod.com's overviews give
# (game coordinates, 0-based from the top left: x0, x1, y0, y1). Every other map's grid is its file's own (border()).
SECTIONS = {('0107', 1): (12, 37, 26, 43), ('0107', 2): (1, 28, 1, 22)}


def closed_rooms(mp, folder, roofed):
    """The rooms a closed roof model lays its roof over as the battle starts (Part 1 Ch.7's cells, Part 4 Ch.4's treasure
    rooms): a list of sets of game cells, each the cells of one model instance whose roof layer is 屋根 (`roofed`) over a floor.
    As Path of Radiance's mapbuilddesc, `mapdesc` describes each model (36-byte records: +0x18 its flags, +0x1c its name, +0x20
    its size), and a model flagged 0x800 or 0x1000 but not 0x10 is laid over the map while it's closed (doors, lattices and the
    `rf` roofs); `mapinst` places them (20-byte records: +1 x, +2 y, +3 its turn, +7 the model, +8 the cells it covers, signed
    x0, y0, x1, y1). A roof no model covers is a building's own (the floor layer has 屋根 too) and never lifts."""
    d0, d1 = mp.named[f'{folder}:mapdesc'], mp.named[f'{folder}:mapinst']
    end = min(o for o, _ in mp.tables if o > d1)
    if (d1 - d0) % 36 or (end - d1) % 20:
        raise SystemExit(f'{folder}: mapdesc or mapinst is not whole records')
    flags = [struct.unpack_from('>I', mp.data, o + 0x18)[0] for o in range(d0, d1, 36)]
    rooms = []
    for o in range(d1, end, 20):
        model = mp.data[o + 7]
        if model >= len(flags) or not flags[model] & 0x1800 or flags[model] & 0x10:
            continue
        x0, y0, x1, y1 = struct.unpack_from('4b', mp.data, o + 8)
        cells = {(x, y) for y in range(y0, y1 + 1) for x in range(x0, x1 + 1)} & roofed
        if cells:
            rooms.append(cells)
    return rooms


def border(mp, folder):
    """The playable grid a map file stores (game coordinates, 0-based from the top left: x0, x1, y0, y1): its border width
    in from every edge. `mapdata` byte 17 is the width, which the loader keeps at the map's +0xb0 (main.dol 0x8013625c);
    0x8011337c sets the grid's limits to [width, size - width) both ways, 0x801135c0 bars the outer side of every tile
    along them, and the move search (0x801166b8) never steps past them, so no unit enters or leaves the grid."""
    o = mp.named[f'{folder}:mapdata']
    w, h, b = mp.data[o + 2], mp.data[o + 3], mp.data[o + 17]
    return (b, w - 1 - b, b, h - 1 - b)


# Floors whose look goes by their level (the height of the tile's corners, to the nearest 1000), the user's calls against the minimaps:
# Part 1 Ch.7's floor at height 0 is a lighter stone than its other (a floor of its own, `ge`, coloured from the minimap). By chapter
# code. Part 4 Ch.4's carpets are its floor's flagstones (the user, 2026-11-23: no carpets, they are the floor's colour).
FLOOR_LEVELS = {'0108': {0: ']'}}
# A rectangle's floor drawn as another look, or back to the plain floor (`T`), in app coordinates.
FLOOR_RECTS = {}


def corner_heights(mp, folder, top_walk):
    """{(x, y): its four corner heights (top-left, top-right, bottom-left, bottom-right)} as the map loads, and the test for a step
    between two corners. The loader (main.dol 0x80137bc8) takes each tile's from its `uniquepanel` record's first four words and
    0x80138000 the roof layer's (`roofpanel`) over them; then 0x80113428 opens every side and 0x80113c74 closes those between two
    tiles whose shared corners differ by a fifth of the map's unit or more (the unit `mapdata`'s float at +8), before the edge
    tables load (0x80136c34), as in Path of Radiance. Opening a door loads the map again, so the roof layer's heights count only
    on the tiles a unit walks under it (`top_walk`)."""
    w, h = mp.data[2], mp.data[3]
    o = mp.named[f'{folder}:mapdata']
    unit = struct.unpack_from('>f', mp.data, o + 8)[0]
    pi, up = mp.named[f'{folder}:panelindex'], mp.named[f'{folder}:uniquepanel']
    ri, rp = mp.named.get(f'{folder}:roofindex'), mp.named.get(f'{folder}:roofpanel')

    def at(x, y):
        if (x, y) in top_walk:
            return struct.unpack_from('>4h', mp.data, rp + 12 * struct.unpack_from('>H', mp.data, ri + 2 * (y * w + x))[0])
        return struct.unpack_from('>4h', mp.data, up + 12 * struct.unpack_from('>H', mp.data, pi + 2 * (y * w + x))[0])
    return {(x, y): at(x, y) for y in range(h) for x in range(w)}, lambda a, b: (a - b) ** 2 >= 0.04 * unit * unit


def models_on(mp, folder):
    """{(x, y): the names of the models placed over the tile} (mapinst's 20-byte records: +7 the model, +8 the cells it covers)."""
    d0, d1 = mp.named[f'{folder}:mapdesc'], mp.named[f'{folder}:mapinst']
    end = min(o for o, _ in mp.tables if o > d1)
    descs = [mp.string(o + 0x1c) or '' for o in range(d0, d1, 36)]
    on = defaultdict(list)
    for o in range(d1, end, 20):
        model = mp.data[o + 7]
        x0, y0, x1, y1 = struct.unpack_from('4b', mp.data, o + 8)
        if model < len(descs):
            for cy in range(y0, y1 + 1):
                for cx in range(x0, x1 + 1):
                    on[(cx, cy)].append(descs[model])
    return on


def house_models(mp, folder, kinds=r'(house|roof|prsn|chrc)'):
    """{(x, y): the house placed over the tile, by its mapinst record's number} for the house, roof, prison and church models
    (the smallest where several cover it): what parts a rooftop town's roofs into its houses (`map_pieces.ROOFTOPS`). `kinds`: the
    models' names to take (the markets', `mrkt`)."""
    d0, d1 = mp.named[f'{folder}:mapdesc'], mp.named[f'{folder}:mapinst']
    end = min(o for o, _ in mp.tables if o > d1)
    descs = [mp.string(o + 0x1c) or '' for o in range(d0, d1, 36)]
    best = {}
    for k, o in enumerate(range(d1, end, 20)):
        model = mp.data[o + 7]
        if model >= len(descs) or not re.match(kinds, descs[model]):
            continue
        x0, y0, x1, y1 = struct.unpack_from('4b', mp.data, o + 8)
        area = (x1 - x0 + 1) * (y1 - y0 + 1)
        for cy in range(y0, y1 + 1):
            for cx in range(x0, x1 + 1):
                if (cx, cy) not in best or area < best[(cx, cy)][0]:
                    best[(cx, cy)] = (area, k)
    return {p: k for p, (_, k) in best.items()}


def edge_masks(mp, folder):
    """{(x, y): (sides a ground unit may cross, sides no unit may cross)} for the tiles the edge tables name; every other tile
    is open all round. The loader (main.dol 0x80136c34) reads each table as 2 bytes, a u16 count and (x, y, sides) triples:
    `maplink`'s byte becomes the tile's side mask, its low nibble the sides a ground unit may cross (0x8 up, 0x4 down, 0x1
    left, 0x2 right, in the game's top-down coordinates) and its high nibble the sides no unit may cross; `maplinkAbs`'s sides
    are open or shut to everyone. Movement (0x80115848) checks the side a unit leaves by: a ground unit's open sides, a flier's
    (SID_FLY, 0x801153dc) shut ones only. `maplinkAt` fills a third set that ordinary movement never reads, so it's left out."""
    out = {}
    for name in ('maplink', 'maplinkAbs'):
        o = mp.named.get(f'{folder}:{name}')
        if o is None:
            continue
        for k in range(struct.unpack_from('>H', mp.data, o + 2)[0]):
            x, y, v = mp.data[o + 4 + 3 * k:o + 7 + 3 * k]
            out[(x, y)] = (v & 0xF, v >> 4) if name == 'maplink' else (v & 0xF, ~v & 0xF)
    return out


_AI_TARGETS = None


def ai_targets():
    """Where each AI sequence sends its unit: {sequence: (x, y)}. The sequences are named tables in
    Cp/cp_data.cms; one that moves its unit to a tile holds it at +92 (x, y as two halves). Part 3 Ch.3's
    SEQ_0304_HORSEMOVE_1..4 each send a horse to its own exit, not the nearest."""
    global _AI_TARGETS
    if _AI_TARGETS is None:
        r = Reloc(lz10(open(os.path.join(FE10, 'Cp', 'cp_data.cms'), 'rb').read()))
        _AI_TARGETS = {name: struct.unpack_from('>2H', r.data, o + 92) for o, name in r.tables
                       if name.startswith('SEQ_') and o + 96 <= len(r.data)}
    return _AI_TARGETS


# Numbered variants are the same terrain (床２, 防御床２), except these, whose stats differ (Endgame (4)'s 防御床３
# gives Avo +15 as well as Def +10).
KEEP_NUMBER = {'防御床３'}


def strip_digits(name):
    return name if name in KEEP_NUMBER else name.rstrip('０１２３４５６７８９')


def map_files(folder, name):
    return unpack(lz10(open(os.path.join(FE10, 'zmap', folder, name + '.cmp'), 'rb').read()))


def clean(text):
    # Text codes: #X3A, #X35 ...
    return re.sub(r'#X[0-9A-F]{2}|#x', '', text) if text else text


class Game:
    def __init__(self):
        self.g = GameData()
        self.text = read_text()
        g, t = self.g, self.text
        self.items = {g.string(g.u32(o)): t.get(g.string(g.u32(o + 4))) for o in g.records('IID_', 'MIID_')}
        jobs = g.records('JID_', 'MJID_')
        self.classes = {g.string(g.u32(o)): t.get(g.string(g.u32(o + 4))) for o in jobs}
        self.move_type = {g.string(g.u32(o)): g.d[o + 52] for o in jobs}
        # The highest level a class reaches: 40 where its skill list (the count at +0x35, the list from +0x40) holds
        # SID_ANIMALIZE, the laguz, and 20 for the rest (main.dol 0x8010a7d4 sets it as JobData loads).
        def class_skills(o):
            return {g.string(g.u32(o + 0x40 + 4 * k)) for k in range(g.d[o + 0x35])}
        self.level_cap = {g.string(g.u32(o)): 40 if 'SID_ANIMALIZE' in class_skills(o) else 20 for o in jobs}
        pids = g.records('PID_', 'MPID_')
        shared = Counter(g.string(g.u32(o + 4)) for o in pids)
        faces = defaultdict(set)
        for o in pids:
            # By name: a character's cutscene double (MPID_SOTHE_EV) shares their portrait and name.
            mpid = g.string(g.u32(o + 4))
            faces[g.string(g.u32(o + 12))].add(t.get(mpid) or mpid)
        self.people = {}
        for o, nxt in zip(pids, pids[1:] + [pids[-1] + 200]):
            mpid, face = g.string(g.u32(o + 4)), g.string(g.u32(o + 12))
            skills = [s for s in (g.string(g.u32(x)) for x in range(o + 28, min(nxt, o + 48), 4)) if (s or '').startswith('SID_')]
            own_face = face == 'FID_' + mpid[5:]
            self.people[g.string(g.u32(o))] = {
                'name': t.get(mpid) or mpid,
                # A character has a name label of their own (MNPID_), or is a boss, or has a portrait named for
                # them under a name at most a cutscene double shares (Pugo). Begnion's soldiers share one name.
                'generic': not (g.u32(o + 8) or 'SID_BOSS' in skills or (own_face and shared[mpid] <= 2)),
                'boss': 'SID_BOSS' in skills,
                # The commander, whose death loses the chapter (Micaiah); others get it for one chapter.
                'hero': 'SID_HERO' in skills,
            }
        self._green_names(pids)
        self.strikes = self._strikes(jobs)
        self.terrain = self._terrain()
        self.chapters = self._chapters()

    def _strikes(self, jobs):
        """{JID: (IID, name)}: each laguz class's own attack, the item JobData names at +0x1c (the loader keeps it at the
        runtime class's +0x1c, main.dol 0x8010a2fc); herons have none. A strike comes in forms that share its name and need
        rank A, S or SS (IID_NAIL1, 2 and 3); each family is listed once, from the lowest form a class starts with, and named
        by its race (STRIKE_RACE): 'Claw (Cat)', and the royals' Great forms 'Great Talon (Hawk)', as the user asked."""
        g = self.g
        own = {}
        for o in jobs:
            iid = g.string(g.u32(o + 0x1c)) if g.u32(o + 0x1c) else ''
            if iid.startswith('IID_'):
                own[g.string(g.u32(o))] = iid
        names = {g.string(g.u32(o)): self.text.get(g.string(g.u32(o + 4))) for o in g.records('IID_', 'MIID_')}
        first = {}  # family -> the lowest form a class starts with
        for iid in own.values():
            family, tier = re.fullmatch(r'(IID_\w+?)(\d)', iid).groups()
            first[family] = min(first.get(family, iid), iid, key=lambda x: int(x[-1]))
        assert set(first) == set(STRIKE_RACE), set(first) ^ set(STRIKE_RACE)
        out = {}
        for jid, iid in own.items():
            family = re.sub(r'\d$', '', iid)
            out[jid] = (first[family], f'{names[first[family]]} ({self.classes[STRIKE_RACE[family]]})')
        return out

    def _green_names(self, pids):
        """Which green (other army) units are named, so get the person icon rather than a plain green dot. Not
        the test for foes: Aimee's portrait is the shop's and Kurth's is FID_KURTHf, so they'd count as
        generic, while the Gallia laguz have a portrait under their army's name, so they'd count as named."""
        g = self.g
        info, shared, names_by_face = {}, Counter(), defaultdict(set)
        for o in pids:
            p, mpid, face = g.string(g.u32(o)), g.string(g.u32(o + 4)), g.string(g.u32(o + 12))
            info[p] = (mpid, face)
            shared[mpid] += 1
            # Cutscene and versus-mode copies share a character's portrait under another name: not counted.
            if not p.endswith('_EV') and '_EV' not in mpid and not p.startswith('PID_VS_'):
                names_by_face[face].add(mpid)
        for p, (mpid, face) in info.items():
            c, m = re.sub(r'_EV\w*$', '', re.sub(r'^PID_(DJ_)?', '', p)), mpid[5:]
            if re.search(r'MAP\d', p):
                named = False  # made for one chapter (Part 3 Ch.3's horses, the prisoners)
            elif c != m and c.startswith(m) and not re.fullmatch(r'_?\d+', c[len(m):]):
                named = False  # an army's name plus a class (GALIA_TIGER, CRIMEASOLDIER)
                # Generic as a foe too: Part 3 Ch.6's Gallia laguz are common enemies, not named ones.
                self.people[p]['generic'] = True
                self.people[p]['army'] = True
            elif len(names_by_face[face]) > 1:
                named = False  # an army's portrait, shared by its soldiers' names (Crimea, Daein)
                self.people[p]['army'] = True
            else:
                # A named character, or one with a name of their own few share (Aimee, Kurth; not 'Boy').
                named = not self.people[p]['generic'] or (c == m and shared[mpid] <= 2)
            self.people[p]['green_named'] = named
        # An army's soldiers can be named for their country with a portrait of their own (Phoenicis' hawks, Kilvas'
        # ravens): a PID placed 3 or more times in one group is a soldier, never a character (who's in a group at
        # most twice, as alternatives).
        for folder in os.listdir(os.path.join(FE10, 'zmap')):
            for diff in 'nhc':
                for us in dispos(folder, diff).values():
                    for p, n in Counter(u['pid'] for u in us).items():
                        if n >= 3 and p in self.people:
                            self.people[p]['generic'] = True
                            self.people[p]['green_named'] = False
                            # Named for their country, unless made for one chapter under a role's name (the prisoners).
                            self.people[p]['army'] = not re.search(r'MAP\d', p)

    def _terrain(self):
        """{game terrain name: 44-byte record}: ground Avoid, Def, Res; fliers' Avoid, Def, Res; heal %; a flag
        byte; three pointers; then the cost for each of 24 movement types (255 = can't enter)."""
        g, out = self.g, {}
        o = next(x for x in range(0x20, len(g.d) - 16, 4) if g.string(g.u32(x)) == '移動不可' and (g.string(g.u32(x + 4)) or '').startswith('MT_'))
        while (g.string(g.u32(o + 4)) or '').startswith('MT_'):
            p = 0x20 + g.u32(o + 8)
            out[g.string(g.u32(o))] = g.d[p:p + 44]
            o += 16
        return out

    def _chapters(self):
        """The chapter table: MCT label, map folder, script, then three blocks of 32 bytes (Easy, Normal,
        Hard), each with the win condition at +0 and the lose conditions at +12 to +24. Each record starts 4
        bytes before its label, with the chapter's id ('C0101'): main.dol's offsets count from there."""
        g, t = self.g, self.text
        out = {}
        for o in range(0x20, len(g.d) - 180, 4):
            mct, folder = g.string(g.u32(o)) or '', g.string(g.u32(o + 4)) or ''
            # MCT0407a to MCT0407e are the Endgame's five maps (the Tower). The lmap01-12 records ('dummy', with no
            # script on the disc) and the tutorials aren't battles.
            if not (re.fullmatch(r'MCT\d{4}[a-e]?', mct) and folder.startswith('bmap')):
                continue

            def label(k):
                return g.string(g.u32(o + k)) if g.u32(o + k) else None
            blocks = []
            for b in (32, 64, 96):
                win = clean(t.get(label(b), label(b)))
                # A second way to win at +4 (Part 2's Endgame, Part 3 Ch.5 and Ch.13: 'Defeat boss').
                if label(b + 4):
                    alt = clean(t.get(label(b + 4), label(b + 4)))
                    win += ', or ' + ('defeat the boss' if alt == 'Defeat boss' else alt[0].lower() + alt[1:])
                loses = [clean(t.get(label(b + k), label(b + k))) for k in (12, 16, 20, 24) if label(b + k)]
                blocks.append((win, loses))
            # +136 is 0 on the maps with no preparations screen (Part 1's Prologue to Ch.2, Part 2's Prologue to
            # Ch.2), where the game deploys your units itself.
            out[mct[3:]] = {'folder': folder, 'script': label(8), 'part': int(mct[3:5]), 'blocks': blocks,
                            'prep': bool(g.d[o + 136]),
                            # Levels added to the auto-levelled foes (the record's +0x85-+0x88, for difficulty bytes 3, 0, 1
                            # and 2: main.dol 0x80092c84): 2 on Hard in every story chapter, none on Easy or Normal.
                            'level_bonus': {'Easy': g.d[o - 4 + 0x86], 'Normal': g.d[o - 4 + 0x87], 'Hard': g.d[o - 4 + 0x88]},
                            'title': t.get(mct + '_2', t[mct]), 'heading': t.get(mct + '_3', '')}
        return out


def build_terrain(game):
    """FE10_TERRAIN by letter, and the movement groups."""
    used = {n: r for n, r in game.terrain.items()}
    by_cost = defaultdict(list)
    for mt in range(24):
        by_cost[tuple(r[20 + mt] for r in used.values())].append(mt)
    groups = []  # (name, representative movement type, example classes)
    for types in by_cost.values():
        name = next((GROUP_NAMES[m] for m in types if m in GROUP_NAMES), None)
        if name is None:
            continue
        examples = sorted({c for j, c in game.classes.items() if c and game.move_type.get(j) in types and j != 'JID_DEBUG'})
        groups.append((name, types[0], examples))
    order = list(GROUP_NAMES.values())
    groups.sort(key=lambda gr: order.index(gr[0]))
    table = {}
    for name, r in game.terrain.items():
        letter = LETTERS.get(strip_digits(name))
        if not letter:
            continue
        move = {gname: (None if r[20 + mt] == 255 else r[20 + mt]) for gname, mt, _ in groups}
        entry = {'name': LETTER_NAMES[letter], 'def': r[1], 'avo': r[0], 'heal': r[6], 'move': move}
        if r[2]:
            entry['note'] = f'Res +{r[2]}.'
        if (r[3], r[4]) != (0, 0):
            entry['note'] = (entry.get('note', '') + ' Fliers get its bonus too.').strip()
        # Byte 7 bit 0x01: no unit may end its move there (main.dol 0x80067d74 refuses it before it looks at who's on the
        # tile, and placement, dropping a carried unit and the AI check it too), though a unit whose cost allows can cross.
        if r[7] & 1 and any(v is not None for v in move.values()):
            others = [v for g, v in move.items() if g != 'Fliers']
            stop = ('Fliers can fly over it, but no unit can stop on it.' if all(v is None for v in others)
                    else 'Units can cross it, but none can stop on it.')
            entry['note'] = (entry.get('note', '') + ' ' + stop).strip()
        if letter in table:
            a = table[letter]
            impassable = all(v is None for v in a['move'].values() if v is not None) or all(
                a['move'][gname] is None for gname, _, _ in groups if gname != 'Fliers')
            if (a['move'], a['def'], a['avo'], a.get('note')) != (move, entry['def'], entry['avo'], entry.get('note')) or (
                    a['heal'] != entry['heal'] and not impassable):
                raise SystemExit(f'{name} differs from the other terrain on letter {letter!r}')
        else:
            table[letter] = entry
    table['v'] = {**table['G'], 'name': LETTER_NAMES['v']}
    # A sandy map's castle walls are sandstone (sandy_map).
    table['5'] = {**table['0'], 'name': LETTER_NAMES['5']}
    # A floor's carpet and a floor's second level (FLOOR_LEVELS): the floor's stats.
    table['}'] = {**table['T'], 'name': LETTER_NAMES['}']}
    table[']'] = {**table['T'], 'name': LETTER_NAMES[']']}
    # A healing jar heals a unit directly beside it, not diagonally (main.dol 0x800544e4: at the start of the
    # turn the game checks the 4 tiles around the unit for terrain flagged 0x40, and heals by that terrain's %).
    jar = table['I']
    jar['note'] = (f"Heals {jar['heal']}% of max HP at the start of the turn to a unit directly beside it (not diagonally). "
                   + jar.get('note', '')).strip()
    # Floor the chapter script sets burning (Part 3 Ch.8's `SetLava(x, y, 1, 100, 10)`): 10 damage to a unit that
    # starts its turn there.
    table['o'] = {**table['G'], 'name': LETTER_NAMES['o'], 'note': 'A unit that starts its turn here takes 10 damage.'}
    table['N'] = {**table['G'], 'name': LETTER_NAMES['N'], 'heal': jar['heal'],
                  'note': f"A healing jar beside it heals {jar['heal']}% of max HP at the start of the turn, in place of this tile's own healing."}
    # Height (main.dol 0x8002ad94 compares the two units' tiles; 0x8002f388, 0x8002f6f0): the unit on higher ground
    # gets +2 attack and +50 Hit, the one below -50 Hit.
    table['E']['note'] = (table['E'].get('note', '') + ' Height counts: a unit attacking from higher ground gets +2 attack and '
                          '+50 Hit, and one below it -50 Hit.').strip()
    # A room under its roof until a door into it opens (closed_rooms): no unit enters it, fliers included, until then.
    table['Q'] = {'name': LETTER_NAMES['Q'], 'def': 0, 'avo': 0, 'heal': 0, 'move': {g: None for g, _, _ in groups},
                  'note': 'A room under its roof: no unit can enter it, fliers included, until a door into it opens.'}
    if 'L' in table:
        # The machine itself: only fliers cross it (and can't stop there); a bow user fires it from the tile beside it.
        table['L']['note'] = ('The machine itself. ' + table['L'].get('note', 'No unit can enter it.')
                              + ' A bow user fires it from the marked tile beside it.')
    return table, groups


# Items a unit uses up at once (the item table has no effect field to tell them apart): the keys, healing and curing items, the
# Torch, the Laguz and Wild Stones, the Frey Bomb and the Shine Barrier. The rest last: stat boosters, crowns and seals, skill
# scrolls, gems and Coins, the Laguz Gem, the guards.
MOMENTARY_ITEMS = {'IID_TREASUREKEY', 'IID_DOORKEY', 'IID_HERB', 'IID_VULNERARY', 'IID_CONCOCTION', 'IID_ELIXIR', 'IID_OLIVI',
                   'IID_HOLYWATER', 'IID_DETOXDRUG', 'IID_PANAX', 'IID_JACKLIGHT', 'IID_CHANGESTONE', 'IID_CHANGESTONE1',
                   'IID_HALFCHANGE', 'IID_FREYRBOMB', 'IID_SHINEBARRIER'}
_STEAL = []


def steal_rules():
    """(stocked, offered, items, sealed, proof): what a thief and the shops need, read once with build-fe10-items.py's readers.
    Stocked: a base's shop keeps it in stock. Offered: stocked, bargained (one to buy) or offered at the forge. Items: the IIDs that
    aren't weapons. Sealed: flagged sealsteal. Proof: the units nothing can be stolen from (Ashera)."""
    if not _STEAL:
        spec = importlib.util.spec_from_file_location('items10', os.path.join(os.path.dirname(__file__), 'build-fe10-items.py'))
        it = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(it)
        g = GameData()
        text = read_text()
        shop, _ = it.availability(text, it.stock(False))
        bargain, _ = it.availability(text, it.stock(True))
        forge, _ = it.availability(text, it.forge_bases)
        sealed = {g.string(g.u32(o)) for o in g.records('IID_', 'MIID_')
                  if 'sealsteal' in (g.string(g.u32(o + 0x38 + 4 * i)) for i in range(g.d[o + 0x35]))}
        items = {g.string(g.u32(o)) for o in g.records('IID_', 'MIID_') if g.string(g.u32(o + 12)) == 'item'}
        _STEAL.extend([set(shop), set(shop) | set(bargain) | set(forge), items, sealed, it.STEAL_PROOF])
    return _STEAL


def dispos(folder, diff):
    """All groups in a placement file: {group: [unit]}. Units are 104 bytes: a 2-byte ID and 2 bytes of flags, PID,
    JID, a pointer, then where the unit comes from (x, y) and where it stands (x, y), level, side (0 player, 1 enemy,
    2 other armies), the affinity, 7 item slots ('/D' drops, '/L' can't be taken), 5 skills and the AI."""
    path = os.path.join(FE10, 'zmap', folder, f'dispos_{diff}.bin')
    if not os.path.exists(path):
        return {}
    r = Reloc(open(path, 'rb').read())
    out = {}
    for o, group in r.tables:
        count, p, units = r.data[o], o + 4, []
        for _ in range(count):
            raw = r.data[p:p + 104]
            slots = [r.string(p + 36 + 4 * k) for k in range(7)]
            units.append({
                'group': group, 'pid': r.string(p + 4), 'jid': r.string(p + 8),
                'from': (raw[12], raw[13]), 'at': (raw[14], raw[15]), 'level': raw[16], 'side': raw[17],
                # Flags bit 0: auto-levelled, its stats rolled from growths as it's placed (main.dol 0x8011d880 calls
                # 0x8011f70c); such a foe gains the chapter's level bonus for the difficulty.
                'auto': bool(raw[3] & 1),
                'items': [s.split('/')[0] for s in slots if s],
                'drops': [s.split('/')[0] for s in slots if s and 'D' in s.split('/')[1:]],
                # '/L': locked to the unit, so it can't be disarmed of it (Ike's Ragnell in Part 3 Ch.13).
                'locked': [s.split('/')[0] for s in slots if s and 'L' in s.split('/')[1:]],
                'skills': [s for s in (r.string(p + 64 + 4 * k) for k in range(5)) if s],
                'ai': [s for s in (r.string(p + 84 + 4 * k) for k in range(5)) if s],
            })
            p += 104
        out[group] = units
    return out


def if_alive(script):
    """Groups placed only when a character is gone: {group: (PID, group placed while they're there, why)}.
    Part 3 Ch.6 places Lethe if she's alive, else Kezhda on her tile: `UnitCheckLiveByPID(PID) ; jz ;
    InstantDisposRank(alive group) ; jmp ; InstantDisposRank(other group)`. Part 3 Ch.7 places Jill and Zihark
    while they're still in Micaiah's army (`UnitGetForceByPID(PID) == 8`; recruiting them moves them to army 0),
    else a Dragonmaster and a Swordmaster on their tiles. `why` is 'died' or 'left'."""
    out = {}
    for h in script.handlers():
        ops = [(op, a) for _, op, a in script.disasm(h) if op in ('str', 'call', 'jz', 'jmp')]
        for k in range(len(ops) - 6):
            (o0, pid), (o1, fn), (o2, _), (o3, g1), (o4, f1), (o5, _), (o6, g2) = ops[k:k + 7]
            if (o0, o1, o2, o3, o5, o6) == ('str', 'call', 'jz', 'str', 'jmp', 'str') and fn in ('UnitCheckLiveByPID/1', 'UnitGetForceByPID/1')                     and f1.split('/')[0] in DISPOS_CALLS and k + 7 < len(ops) and ops[k + 7][1].split('/')[0] in DISPOS_CALLS:
                out[g2] = (pid, g1, 'died' if fn == 'UnitCheckLiveByPID/1' else 'left')
    return out


# For each chapter, everyone who could have died in an earlier one without losing it, with where and on which
# side: {chapter: {PID: [(heading, side)]}} (filled in by main()).
DIED_BEFORE = {}


def deaths_allowed(game, codes):
    """{chapter: PIDs who could die in some earlier chapter without losing}, in story order. A character can die in
    a chapter they're placed in (on any side, outside the cutscenes) unless every difficulty loses on it: a lose
    condition naming them or 'Any ally dies' (for your side), or a death event that ends the game. Sothe can't
    before Part 3 Ch.7, where he fights Ike as an enemy and only gets a death quote."""
    out, seen, rosters = {}, defaultdict(list), {}
    for code in codes:
        out[code] = {pid: list(where) for pid, where in seen.items()}
        ch = game.chapters[code]
        try:
            script = Script(ch['script'] + '.cmb')
        except Exception:
            continue
        placed, leader, slots = {}, None, 0
        for d in ('n', 'h'):
            for g, us in dispos(ch['folder'], d).items():
                if re.search(r'_(op|ed|ev)\d*_', g + '_'):
                    continue
                for u in us:
                    placed.setdefault(u['pid'], u['side'])
                    if 'mikata' in g and u['side'] == 0:
                        leader = leader or u['pid']
                        slots += d == 'h'
        # With a preparations screen, anyone already in this leader's army can be fielded, not only who the
        # placement file lists (Tauroneo in Part 1 Ch.7), when there's room for more than the leader (Part 1 Ch.9 has
        # one slot, Micaiah's).
        army = rosters.setdefault(leader, set())
        army |= {pid for pid, side in placed.items() if side == 0}
        if ch['prep'] and slots > 1:
            for pid in army:
                placed.setdefault(pid, 0)
        safe = {script.string(h['args'][0]) for h in script.handlers() if h['kind'] == 11
                and any(op == 'str' and a == 'gf_gameover' for _, op, a in script.disasm(h))}
        for pid, side in placed.items():
            name = game.people.get(pid, {}).get('name')
            loses = [any((x == 'Any ally dies' and side == 0) or (x == 'Other unit dies' and side in (2, 3))
                         or (name and re.search(rf'\b{re.escape(name)}\b', x)) for x in ls) for _, ls in ch['blocks']]
            if pid in game.people and not game.people[pid]['generic'] and pid not in safe and not all(loses):
                seen[pid].append((f"{ch['part']}-{ch['heading'].replace('Ch.', '')}", side))
    return out


def alive_gates(script):
    """Groups placed only while someone lives: {group: PID or the IsAlive function's name}. The check sits right
    before the placement in the handler's own code (`UnitCheckLiveByPID(PID) ; jz ; Dispos(group)`, or Part 4
    Ch.2's `PelleasIsAlive() ; jz ; DisposRank(group)`), not in a handler it calls. A check stored away first
    (Part 4 Ch.4 keeps who of Tormod, Muarim and Vika live, and places their group whoever it is) isn't one."""
    out = {}
    for h in script.handlers():
        ops = [(op, a) for _, op, a in script.disasm(h) if op != 'pop']
        for k in range(len(ops) - 3):
            (o0, f0), (o1, _), (o2, g), (o3, f3) = ops[k:k + 4]
            if (o0, o1, o2, o3) == ('call', 'jz', 'str', 'call') and f3.split('/')[0] in DISPOS_CALLS:
                fn = f0.split('/')[0]
                if fn == 'UnitCheckLiveByPID' and k and ops[k - 1][0] == 'str':
                    out[g] = ops[k - 1][1]
                elif fn.endswith('IsAlive'):
                    out[g] = fn[:-len('IsAlive')]
    return out


def calls10(script, hs, h, alive=None, depth=0, env=None):
    """A handler's calls with their arguments and the difficulties that reach them: [(name, [args],
    difficulties)]. Radiant Dawn's scripts branch on `if (Normal()) {...}` (Easy only, TRUE_ON) and call other
    handlers by number (op 0x37, `-> hN`), which are followed; each is listed as ('->', [N], ...). A *SetMode
    call reaches only the difficulties its flags name (SET_MODE). Arguments are literals, or what a variable
    holds: ('unit', PID) from UnitGetByPID, ('pos', x, y) from UnitGetByPos."""
    alive = frozenset(DIFFS) if alive is None else alive
    env = {} if env is None else env
    dis = script.disasm(h)
    stack, out, blocks = [], [], []
    pcs = [pc for pc, _, _ in dis]

    def pop():
        return stack.pop() if stack else ('?',)
    for k, (pc, op, a) in enumerate(dis):
        while blocks and pc >= blocks[-1][0]:
            alive = blocks.pop()[1]
        if op == 'call' and a.endswith('/0') and a[:-2] in TRUE_ON:
            j = k + 1
            negate = j < len(dis) and dis[j][1] == 'op29'
            j += negate
            if j < len(dis) and dis[j][1] == 'jz':
                end = dis[j][2]
                true = TRUE_ON[a[:-2]]
                inside = (alive - true) if negate else (alive & true)
                last = max((i for i, x in enumerate(pcs) if x < end), default=j)
                if dis[last][1] == 'jmp' and dis[last][2] > end:
                    # `if (Normal()) {...} else {...}`: the block jumps over its else, which runs on the other
                    # difficulties (Part 1 Ch.8's turn 2: z06_n on Easy, else z03_h).
                    blocks.append((dis[last][2], alive))
                    blocks.append((end, alive - inside))
                else:
                    after = alive - inside if dis[last][1] == 'ret' else alive
                    blocks.append((end, after))
                alive = inside
        if op in ('str', 'int'):
            stack.append(a)
        elif op == 'var':
            stack.append(env.get(a, ('?',)))
        elif op == 'load':
            stack.append(('addr', a))
        elif op in ('ref', 'index'):
            stack.append(('?',))
        elif op == '?47':  # store
            value, addr = pop(), pop()
            if isinstance(addr, tuple) and addr[0] == 'addr':
                env[addr[1]] = value
        elif op == 'op27':  # negate
            v = pop()
            stack.append(-v if isinstance(v, int) else ('?',))
        elif op in ('op29', 'deref'):
            pop()
            stack.append(('?',))
        elif op.startswith('op') and op not in ('op29', 'op27'):
            pop(), pop()
            stack.append(('?',))
        elif op == 'pop':
            pop()
        elif op == 'call':
            fn, argc = a.split('/')
            argc = int(argc)
            args = stack[len(stack) - argc:] if argc else []
            del stack[len(stack) - argc:]
            if fn.endswith('SetMode') and len(args) == 4 and all(isinstance(x, int) for x in args[1:]):
                out.append((fn, args, alive & frozenset(d for d, on in zip(SET_MODE, args[1:]) if on)))
            else:
                out.append((fn, args, alive))
            stack.append(('unit', args[0]) if fn == 'UnitGetByPID' and args else
                         ('pos', args[0], args[1]) if fn == 'UnitGetByPos' and len(args) == 2 else ('?',))
        elif op == 'stmt' and depth < 8:
            idx = int(a, 16)
            if idx < len(hs) and idx != h['i']:
                # What's on the stack is the call's arguments, the callee's variables 00, 01, ... (Endgame (5)
                # passes each turn's group of spirits to the handler that warps them in).
                params = {f'{i:02x}': v for i, v in enumerate(stack)}
                del stack[:]
                out.append(('->', [idx], alive))
                out += calls10(script, hs, hs[idx], alive, depth + 1, params)
                stack.append(('?',))
    return out


STEP = {'2': (0, 1), '8': (0, -1), '4': (-1, 0), '6': (1, 0)}


def stage(units, cs):
    """Where the units stand once the openings have walked them about: [(unit, (x, y))], leaving out anyone
    sent off the map."""
    placed = [[u, tuple(u['at'])] for u in units]

    def find(ref):
        if isinstance(ref, tuple) and ref[0] == 'unit':
            return next((p for p in placed if p[0]['pid'] == ref[1]), None)
        if isinstance(ref, tuple) and ref[0] == 'pos':
            return next((p for p in placed if p[1] == (ref[1], ref[2])), None)
        if isinstance(ref, str):
            return next((p for p in placed if p[0]['pid'] == ref), None)
        return None
    for fn, a, _ in cs:
        if not a:
            continue
        who = find(a[0])
        if who is None:
            continue
        if fn in ('UnitMovePos', 'UnitMovePosDir', 'UnitSetPos', 'UnitSetPosDir', 'UnitMovePosHold', 'UnitMovePosByPID',
                  'UnitSetPosDirByPID') and len(a) >= 3 and isinstance(a[1], int) and isinstance(a[2], int):
            who[1] = (a[1], a[2])
        elif fn.startswith('UnitMoveRoute') and len(a) >= 2 and isinstance(a[1], str):
            nums = [int(n) for n in re.findall(r'-?\d+', a[1])]
            if len(nums) >= 2:
                who[1] = (nums[-2], nums[-1])
        elif fn in ('UnitMoveDir', 'UnitMoveDirByPID') and len(a) >= 2 and isinstance(a[1], str):
            x, y = who[1]
            for c in a[1]:
                dx, dy = STEP.get(c, (0, 0))
                x, y = x + dx, y + dy
            who[1] = (x, y)
        elif fn in ('UnitEscape', 'UnitEscapeByPID', 'UnitDeadEscape'):
            placed.remove(who)
    return placed


def is_scene(fn, a, folder):
    """A cutscene starts: REventStart(map, 1), or on another map. REventStart(map, 0) on this one (or '')
    sets up the battle itself."""
    if fn == 'EventMapLoad':
        return True
    return len(a) < 2 or a[1] != 0 or a[0] not in ('', folder)


def scenes_removed(cs, folder):
    """The calls outside cutscenes."""
    out, scene = [], False
    for c in cs:
        if c[0] in ('REventStart', 'REventStart2', 'EventMapLoad'):
            scene = is_scene(c[0], c[1], folder)
        elif c[0] in ('REventEnd', 'EventMapFree'):
            scene = False
        elif not scene:
            out.append(c)
    return out


def battle_calls(cs, folder):
    """What the openings do once the battle map is up: from its MapLoad (or REventStart(map, 0)) on, outside
    cutscenes."""
    out, started, scene = [], False, False
    for c in cs:
        fn, a = c[0], c[1]
        if fn in ('REventStart', 'REventStart2', 'EventMapLoad'):
            scene = is_scene(fn, a, folder)
            started = started or not scene
            continue
        if fn in ('REventEnd', 'EventMapFree'):
            scene = False
            continue
        if fn == 'MapLoad' and a == [folder]:
            started = True
        if started and not scene:
            out.append(c)
    return out


def join_turns(texts):
    """'Turn 9, player phase' and 'Turn 10, player phase' -> 'Turns 9 and 10, player phase'."""
    turns = [re.fullmatch(r'Turn (\d+), (.+)', t) for t in texts]
    if len(texts) > 1 and all(turns) and len({m.group(2) for m in turns}) == 1:
        ns = sorted(int(m.group(1)) for m in turns)
        return f"Turns {', '.join(map(str, ns[:-1]))} and {ns[-1]}, {turns[0].group(2)}"
    return ' or '.join(texts)


def level_text(levels):
    """A unit's level from its level on each difficulty it's on: one number where they agree, else Normal's with the others'
    beside it, as the app's noteOn() reads it ({'Normal': 4, 'Hard': 6} -> '4 (Hard 6)')."""
    first = levels['Normal'] if 'Normal' in levels else next(levels[d] for d in DIFFS if d in levels)
    others = [f'{d} {levels[d]}' for d in DIFFS if d in levels and levels[d] != first]
    return f"{first} ({', '.join(others)})" if others else str(first)


def goals(ch):
    """The win and lose conditions in plain words, noting where Easy differs."""
    (ew, el), (nw, nl), (hw, hl) = ch['blocks']
    fix = {'Rout enemy': 'Rout the enemy', 'Defeat boss': 'Defeat the boss'}

    def win_text(w):
        w = fix.get(w, w)
        m = re.match(r'Escape in (\d+) turns', w)
        if m:
            return f'Escape within {m.group(1)} turns'
        m = re.match(r'Rout in (\d+) turns', w)
        if m:
            return f'Rout the enemy within {m.group(1)} turns'
        m = re.match(r'Turn (\d+): (.+)', w)
        return f'{m.group(2)} by turn {m.group(1)}' if m else w
    win = win_text(nw) if nw == hw else f'{win_text(nw)} (Normal); {win_text(hw)} (Hard)'
    if ew and ew != nw:
        a, b = win_text(nw), win_text(ew)
        # Only the numbers differ: just give Easy's.
        easy_numbers = ', '.join(re.findall(r'\d+', b))
        win += (f' ({easy_numbers} on Easy)' if re.sub(r'\d+', '#', a) == re.sub(r'\d+', '#', b)
                else f' ({b[0].lower() + b[1:]} on Easy)')

    def lose_text(ls):
        out = []
        for x in ls:
            m = re.match(r'(\d+) turns complete', x)
            out.append(f'Take more than {m.group(1)} turns' if m else x)
        return ', or '.join(x if i == 0 or not re.match(r'(Any|Take|All|Other|Enemy) ', x) else x[0].lower() + x[1:]
                            for i, x in enumerate(out))
    lose = lose_text(nl)
    if lose_text(el) != lose:
        lose += f' (Easy: {lose_text(el)})'
    return win, lose


def recruit_fee(script, hs, h, depth=0):
    """What a recruiting talk costs, or None: (gold, whether the unit leaves the map without it). Part 4 Ch.5's talks with Volke
    call handler 38, which sets a variable to 3000 (`load 02 ; int 3000 ; store`), plays the refusal and sends him off the map
    (UnitRunAway, UnitEscape) if BMGetMoney() is less (op 0x31: <, as 0x34 is >=, the kill counts' test), and otherwise takes
    the gold (BMSetMoney) and hands him over. Handlers a talk calls (op 0x37) are followed."""
    dis = script.disasm(h)
    env = {}
    for k, (_, op, a) in enumerate(dis):
        if op == 'load' and k + 2 < len(dis) and dis[k + 1][1] == 'int' and dis[k + 2][1] == '?47':
            env[a] = dis[k + 1][2]
        elif op == 'call' and a == 'BMGetMoney/0' and k + 2 < len(dis) and dis[k + 2][1] == 'op31':
            nxt = dis[k + 1]
            gold = nxt[2] if nxt[1] == 'int' else env.get(nxt[2]) if nxt[1] == 'var' else None
            fns = {x for _, o, x in dis if o == 'call'}
            if isinstance(gold, int) and 'BMSetMoney/1' in fns:
                return gold, bool({'UnitEscape/1', 'UnitRunAway/1'} & fns)
        elif op == 'stmt' and depth < 8 and int(a, 16) < len(hs) and int(a, 16) != h['i']:
            got = recruit_fee(script, hs, hs[int(a, 16)], depth + 1)
            if got:
                return got
    return None


def area_finders(script, h):
    """Who an area event answers to when it asks MindGetMe() which unit stopped there (Part 4 Ch.3's Stefan, C0404 handler 3,
    `switch (MindGetMe())` over units looked up by PID, op 0x2f: ==): [(PID, the PID a Path of Radiance save must hold, or
    None)] for each case that does something (calls a handler, sets a flag). A case under `IsInheritFE8Data() &&
    FE8UnitCheckExistsByPID(pid)` needs a save from Path of Radiance in which that unit joined; anyone else gets nothing."""
    dis = script.disasm(h)
    me, env, cases = None, {}, []
    for k, (_, op, a) in enumerate(dis):
        if op == 'load' and k + 2 < len(dis) and dis[k + 1][1:] == ('call', 'MindGetMe/0') and dis[k + 2][1] == '?47':
            me = a
        elif (op == 'load' and k + 3 < len(dis) and dis[k + 1][1] == 'str' and dis[k + 2][1:] == ('call', 'UnitGetByPID/1')
              and dis[k + 3][1] == '?47'):
            env[a] = dis[k + 1][2]
        elif (op == 'op2f' and me is not None and k >= 2 and dis[k - 1][1] == 'var' and dis[k - 1][2] in env
              and dis[k - 2][1] == '?44'):
            cases.append([env[dis[k - 1][2]], None, False])  # ?44 keeps the switch's value (MindGetMe) for the next case
        elif cases and op == 'call' and a == 'FE8UnitCheckExistsByPID/1' and dis[k - 1][1] == 'str':
            cases[-1][1] = dis[k - 1][2]
        elif cases and (op == 'stmt' or (op == 'call' and a == 'set/1')):
            cases[-1][2] = True
    return [(pid, needs) for pid, needs, acts in cases if acts]


def kill_goal(script):
    """'Defeat enemies' maps' kill count, from the every-action check that ends the chapter (Part 3 Ch.6:
    `Normal() ? GetNumDiedEnemies() >= 36 : ... >= 46`): (count, Easy's count), or None."""
    for h in script.handlers():
        ops = script.disasm(h)
        if h['kind'] != 7 or not any(op == 'call' and a == 'GetNumDiedEnemies/0' for _, op, a in ops):
            continue
        ns = [ops[k + 1][2] for k in range(len(ops) - 1)
              if ops[k][1:] == ('call', 'GetNumDiedEnemies/0') and ops[k + 1][1] == 'int']
        if len(ns) == 2 and any(op == 'call' and a == 'Normal/0' for _, op, a in ops):
            return ns[1], ns[0]
        if len(ns) == 1:
            return ns[0], ns[0]
    return None


def deaths_goal(script):
    """A chapter that also ends once enough units have died, every side counted together (Part 3's Endgame: an
    every-action check calls a handler adding up GetNumDiedPlayers, ...Enemies, ...Thirds and ...Brothers, then
    ends the chapter at 80)."""
    hs = script.handlers()
    for h in hs:
        ops = script.disasm(h)
        if h['kind'] != 7:
            continue
        for k in range(len(ops) - 2):
            if ops[k][1] == 'stmt' and ops[k + 1][1] == 'int' and ops[k + 2][1] == 'op34':
                callee = next((x for x in hs if x['i'] == int(str(ops[k][2]), 16)), None)
                fns = {a for _, op, a in script.disasm(callee) if op == 'call'} if callee else set()
                if {'GetNumDiedPlayers/0', 'GetNumDiedEnemies/0'} <= fns                         and any(op == 'str' and a == 'gf_complete' for _, op, a in ops[k:]):
                    return ops[k + 1][2]
    return None


def scripted_moves(script):
    """What turn events do to named units by hand (Part 3 Ch.13, turn 11: Rafiel steps in, Nailah transforms,
    picks her up and carries her to (16, 29), then makes for Micaiah): {PID: {'turn', 'to', 'carries', 'seq'}}.
    A unit is fetched into a variable (`load n ; str PID ; UnitGetByPID ; store`), then moved with
    `UnitMovePos(var, x, y)` or picks another up with `UnitRescue(var, var)`; `UnitQueryPID(unit, PID)` before
    `UnitSetCpMoveSeq` gives it new orders."""
    out = defaultdict(dict)
    for h in script.handlers():
        if h['kind'] != 3:
            continue
        ops = script.disasm(h)
        turn, var = h['args'][0], {}
        for k, (_, op, a) in enumerate(ops):
            if op == 'call' and a == 'UnitGetByPID/1' and k >= 2 and ops[k - 2][1] == 'load' and ops[k - 1][1] == 'str':
                var[ops[k - 2][2]] = ops[k - 1][2]
            elif op == 'call' and a == 'UnitMovePos/3' and k >= 3 and ops[k - 3][1] == 'var' and ops[k - 3][2] in var                     and ops[k - 2][1] == ops[k - 1][1] == 'int':
                out[var[ops[k - 3][2]]].update(turn=turn, to=(ops[k - 2][2], ops[k - 1][2]))
            elif op == 'call' and a == 'UnitRescue/2' and k >= 2 and ops[k - 2][2] in var and ops[k - 1][2] in var:
                out[var[ops[k - 2][2]]]['carries'] = var[ops[k - 1][2]]
            elif op == 'call' and a == 'UnitSetCpMoveSeq/2' and ops[k - 1][1] == 'str':
                pid = next((ops[j - 1][2] for j in range(k - 1, 0, -1)
                            if ops[j][1:] == ('call', 'UnitQueryPID/2') and ops[j - 1][1] == 'str'), None)
                if pid:
                    out[pid].setdefault('seq', ops[k - 1][2])
    return out


def build_chapter(game, terrain, code, section=None):
    ch = game.chapters[code]
    folder = ch['folder']
    script = Script(ch['script'] + '.cmb')
    hs = script.handlers()
    hcalls = {h['i']: calls10(script, hs, h) for h in hs}
    ground = {k for k, info in terrain.items() if info['move']['Infantry'] is not None}

    # Terrain.
    mp = Reloc(map_files(folder, 'map')['map.bin'])
    w, h = mp.data[2], mp.data[3]
    pi, up = mp.named[f'{folder}:panelindex'], mp.named[f'{folder}:uniquepanel']

    ri, rp = mp.named.get(f'{folder}:roofindex'), mp.named.get(f'{folder}:roofpanel')

    def panel(x, y):
        # The roof layer (roofindex into roofpanel's 12-byte records) has the terrain where a roof covers the
        # ground: a house or church over paving is a building. A plain roof (屋根) is lifted when a unit goes in
        # (Part 1 Ch.7's cells), so the floor under it counts.
        idx = struct.unpack_from('>H', mp.data, pi + 2 * (y * w + x))[0]
        roof = struct.unpack_from('>H', mp.data, ri + 2 * (y * w + x))[0] if ri is not None else 0
        ground = strip_digits(mp.string(up + 12 * idx + 8))
        top = strip_digits(mp.string(rp + 12 * roof + 8) or '') if roof else ''
        if top == '屋根' and ground != '屋根':
            roofed.append((x, y))
        if top:
            under[(x, y)] = ground
        prop_names[(x, y)] = ground if top in ('', '屋根') else top
        return prop_names[(x, y)]
    W, H = w, h
    play = SECTIONS[(code, section)] if section else border(mp, folder)
    roofed, under, prop_names = [], {}, {}
    grid = [[LETTERS[panel(x, y)] for x in range(w)] for y in range(h)]
    for (x, y), letter in TILE_FIXES.get(code, {}).items():
        grid[y][x] = letter
    # A room under its roof is closed to everyone, and what's in it unseen, until a door into it opens (the user's call, as the
    # GBA games' and Path of Radiance's rooms); `room_under` keeps what's under each roof for the door that opens it.
    rooms = closed_rooms(mp, f'bmap{code}', set(roofed))
    room_under = {}
    for room in rooms:
        for x, y in room:
            room_under[(x, y)] = grid[y][x]
            grid[y][x] = 'Q'
    roofed = [c for c in roofed if c not in room_under]
    # Heights: the roof layer's where a unit walks on it, the ground's elsewhere (a room's floor once its door opens).
    hts, step = corner_heights(mp, folder, {c for c in under if grid[c[1]][c[0]] in ground})
    for (x, y), c in hts.items():
        level = round(sum(c) / 4 / 1000) * 1000
        if grid[y][x] == 'T' and level in FLOOR_LEVELS.get(code, {}):
            grid[y][x] = FLOOR_LEVELS[code][level]
    for (ax, ay, bx, by), letter in FLOOR_RECTS.get(code, []):
        for Y in range(ay, by + 1):
            for X in range(ax, bx + 1):
                gx, gy = play[0] + X - 1, play[3] - (Y - 1)
                if grid[gy][gx] in ('T', '}', ']'):
                    grid[gy][gx] = letter
    # A ship's stairs: deck tiles whose own corners climb a step from one side to the other. The game calls them Ship, but
    # their sides along the climb are steps, so a ground unit takes them only up or down: drawn as stairs (the same stats).
    for (x, y), c in hts.items():
        if grid[y][x] == 'D' and (step(c[0], c[1]) or step(c[2], c[3]) or step(c[0], c[2]) or step(c[1], c[3])):
            grid[y][x] = 'S'
    # Burning floor, set up as the map loads (Part 3 Ch.8): SetLava(x, y, shown, 100, damage). Those that do no
    # damage are only scenery.
    for hh in hs:
        ops = script.disasm(hh)
        for k, (_, op, a) in enumerate(ops):
            if op == 'call' and a == 'SetLava/5' and all(o[1] == 'int' for o in ops[k - 5:k]):
                x, y, _, _, dmg = (o[2] for o in ops[k - 5:k])
                if dmg:
                    if dmg != 10 or grid[y][x] not in PLAIN:
                        raise SystemExit(f'{code}: SetLava at ({x}, {y}) does {dmg} on {grid[y][x]!r}')
                    grid[y][x] = 'o'
    for y in range(h):
        for x in range(w):
            if grid[y][x] == 'I':
                for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                    if 0 <= nx < w and 0 <= ny < h and grid[ny][nx] in PLAIN:
                        grid[ny][nx] = 'N'
    # Clouds (Part 2's Prologue): they drift one tile left each phase, wrapping round the whole map, so the
    # map keeps the full pattern (fireemblemwod.com: one tile per player phase and per enemy phase).
    cloud_rows = [''.join('#' if grid[y][x] == 'J' else '.' for x in range(w)) for y in range(h)] if any('J' in r for r in grid) else None

    def tile(p):
        return [p[0] + 1, H - p[1]]

    def on_map(p):
        return 0 <= p[0] < W and 0 <= p[1] < H

    def rect(ax, ay, bx, by):
        return [tile((ax, by))[0], tile((ax, by))[1], tile((bx, ay))[0], tile((bx, ay))[1]]

    # Which section a handler belongs to (Part 1 Ch.6's two maps: the script tests 'セクションＢ').
    def section_of(hh):
        for f, want in flag_tests(script, hh):
            if f == 'セクションＢ':
                return 2 if want else 1
        return None

    def in_section(hh):
        return not section or section_of(hh) in (None, section)

    # Tile events.
    objects, objectives = [], []
    goal_tiles = defaultdict(list)
    torches, changes = [], []
    arson = defaultdict(list)
    for hh in hs:
        if hh['kind'] != 5 or len(hh['args']) < 3:
            continue
        x, y, sub = hh['args'][:3]
        if not on_map((x, y)):
            continue
        cs = hcalls[hh['i']]
        got = [a[0] for fn, a, _ in cs if fn == 'MindGetItem' and a]
        gold = [a[0] for fn, a, _ in cs if fn == 'MindGetMoney' and a]
        reward = ', '.join(game.items.get(i, i) for i in got) or (f'{gold[0]} gold' if gold else '')
        if sub == 12:
            objects.append({'type': 'chest', 'tile': tile((x, y)), 'contents': reward})
            # A chest in a closed room stays under the roof until a door opens.
            if (x, y) in room_under:
                room_under[(x, y)] = 'c'
            else:
                grid[y][x] = 'c'
        elif sub == 9:
            village = {'type': 'village', 'tile': tile((x, y)), 'reward': reward}
            # Visitors who get nothing (Part 3 Ch.1: Oscar, Boyd or Rolf hear their own talk and no Seraph Robe):
            # `UnitQueryPID(me, PID) ; jz` leads to clearing the variable tested right before the item is given.
            ops = script.disasm(hh)
            gate = next((ops[k - 3][2] for k in range(3, len(ops)) if ops[k][1:] == ('call', 'MindGetItem/1')
                         and ops[k - 2][1] == 'jz' and ops[k - 3][1] == 'var'), None)
            denied, later = [], False
            for k in range(1, len(ops) - 1):
                if ops[k][1:] == ('call', 'UnitQueryPID/2') and ops[k - 1][1] == 'str':
                    branch = ops[k + 1:next((j for j in range(k + 1, len(ops)) if ops[j][1] == 'jmp'), len(ops))]
                    if any(b[1:] == ('load', gate) and c[1:] == ('int', 0) for b, c in zip(branch, branch[1:])):
                        denied.append(game.people.get(ops[k - 1][2], {}).get('name', ops[k - 1][2]))
                        # A game-wide flag set there carries on to a later chapter (the brothers' base talk in Ch.2).
                        later |= any(b[1] == 'str' and str(b[2]).startswith('G_') and c[1:] == ('call', 'set/1')
                                     for b, c in zip(branch, branch[1:]))
            if denied:
                village['note'] = (f"Visited by {', '.join(denied[:-1])} or {denied[-1]}, it gives nothing: they get a talk "
                                   'of their own instead' + (', which leads to a base conversation later.' if later else '.'))
            objects.append(village)
            grid[y][x] = 'v'
        elif sub == 11:
            grid[y][x] = 'd'
        elif sub == 55 and any(fn == 'SetBomber' for fn, _, _ in cs):
            # A house an arsonist sets alight (BuildEventFlame: BuildInstTorch, then SetBomber); event 59 on the
            # same tile puts it out. The tiles of one house share a flag.
            flag = next((a[0] for fn, a, _ in cs if fn == 'set' and a), (x, y))
            arson[flag].append((x, y))
        elif sub == 55:
            radius = next((a[2] for fn, a, _ in cs if fn == 'BuildInstTorch' and len(a) == 4 and isinstance(a[2], int)), 0)
            torches.append(((x, y), radius))
            t = tile((x, y))
            changes.append({'id': f'torch-{t[0]}-{t[1]}', 'trigger': 'torch', 'tile': {'default': t}, 'radius': radius,
                            'usableBy': 'a unit next to it',
                            'effect': f'Lights every tile within {radius} of it, lifting the fog there.'})
        elif sub in (13, 14, 42, 45):
            # Easy hides an escape or goal tile it doesn't use (BuildInstHide).
            goal_tiles[sub].append((x, y))
    for pts in arson.values():
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        objects.append({'type': 'fire', 'tile': tile((min(xs), min(ys))),
                        'area': [min(xs) + 1, H - max(ys), max(xs) + 1, H - min(ys)]})
    # A village a bandit can destroy: tile event 38 on the same tile (BuildDestruction).
    destroyable = {tuple(tile(hh['args'][:2])) for hh in hs if hh['kind'] == 5 and len(hh['args']) > 2 and hh['args'][2] == 38}
    for o in objects:
        if o['type'] == 'village' and tuple(o['tile']) in destroyable:
            o['note'] = 'Bandits can destroy it before you visit.'
    hidden_on_easy = {(a[0], a[1]) for hh in hs for fn, a, alive in hcalls[hh['i']] if fn == 'BuildInstHide' and len(a) == 2
                      and alive == {'Easy'}}
    # A tile-45 exit whose event loses the chapter: where an enemy carries off a captive (Leanne, Part 2's Prologue).
    captive_exits = {(hh['args'][0], hh['args'][1]) for hh in hs if hh['kind'] == 5 and len(hh['args']) > 2 and hh['args'][2] == 45
                     and any(fn == 'set' and a == ['gf_gameover'] for fn, a, _ in hcalls[hh['i']])}
    labels = {13: ('seize', 'Seize'), 14: ('escape', 'Escape'), 42: ('arrive', 'Arrive'), 45: ('escape', 'Where units leave the map')}
    # Who leaves by a tile-45 exit: units whose AI escapes (in the placement file, or switched to
    # SEQ_ESCAPEMOVE by the script for someone it names).
    escapers, looters = [], False

    def plural(word):
        return word[:-1] + 'ves' if word.endswith('f') else word + 's'

    def who(pid, jid):
        p_ = game.people[pid]
        if not p_['generic']:
            return p_['name']
        cls = plural(game.classes.get(jid, jid))
        return cls if p_['name'] in cls else f"{p_['name']} {cls}"
    for src in [dispos(folder, c) for c in ('n', 'h', 'c')]:
        for us in src.values():
            for u in us:
                if any('ESCAPE' in a for a in u['ai']) and u['pid'] in game.people:
                    looters = looters or any('LOOTER' in a for a in u['ai'])
                    escapers.append(who(u['pid'], u['jid']))
    for hh in hs:
        cs = hcalls[hh['i']]
        for k, (fn, a, _) in enumerate(cs):
            if fn == 'UnitSetCpMoveSeq' and any('ESCAPE' in str(x) for x in a):
                pid = next((x for f2, b, _ in reversed(cs[:k]) if f2 in ('UnitGetByPID', 'UnitQueryPID')
                            for x in b if isinstance(x, str) and x.startswith('PID_')), None)
                jid = next((u['jid'] for c_ in ('n', 'h', 'c') for us in dispos(folder, c_).values() for u in us if u['pid'] == pid), None)
                if pid in game.people:
                    escapers.append(who(pid, jid))
    escapers = list(dict.fromkeys(escapers))
    # Areas a named kind of unit flees through (UnitQueryPID, then UnitEscape): Part 3 Ch.3's horses.
    fleeing = defaultdict(list)
    for hh in hs:
        if hh['kind'] != 4:
            continue
        cs = hcalls[hh['i']]
        pid = next((x for fn, a, _ in cs if fn == 'UnitQueryPID' for x in a if isinstance(x, str) and x.startswith('PID_')), None)
        if pid in game.people and any(fn == 'UnitEscape' for fn, _, _ in cs):
            ax, ay, bx, by = hh['args'][:4]
            fleeing[pid].append([(x, y) for x in range(ax, bx + 1) for y in range(ay, by + 1)])
    for pid, areas in fleeing.items():
        jid = next((u['jid'] for c_ in ('n', 'h', 'c') for us in dispos(folder, c_).values() for u in us if u['pid'] == pid), None)
        objectives.append({'type': 'escape', 'tiles': [tile(p) for a in areas for p in a],
                           'label': f'Where the {who(pid, jid)} flee (each makes for its own exit, not the nearest: tap one to see which)'})

    # Green units a turn event sends to the nearest fire (Part 3 Ch.9's Crimean knights): {PID: turn}.
    to_fires = {}
    for hh in hs:
        if hh['kind'] == 3 and hh['args'] and hh['args'][0]:
            cs = hcalls[hh['i']]
            for k, (fn, a, _) in enumerate(cs):
                if fn == 'UnitSetCpMoveSeq' and any('TORCHMOVE' in str(x) for x in a):
                    pid = next((x for f2, b, _ in reversed(cs[:k]) if f2 == 'UnitQueryPID' for x in b if str(x).startswith('PID_')), None)
                    if pid:
                        to_fires.setdefault(pid, hh['args'][0])
    # Units an every-action event walks off the map once the enemy is down to a few (Part 3 Ch.10's Valtome):
    # {(x, y): how many enemies are left then}. The count is the number the handler stores before comparing.
    walk_off = {}
    for hh in hs:
        cs = hcalls[hh['i']]
        if hh['kind'] == 7 and any(fn == 'ForceGetCount' for fn, _, _ in cs) and any(fn == 'UnitEscape' for fn, _, _ in cs):
            ops = script.disasm(hh)
            n = next((ops[k + 1][2] for k in range(len(ops) - 2) if ops[k][1] == 'load' and ops[k + 1][1] == 'int'
                      and ops[k + 2][1] == '?47'), None)
            for fn, a, _ in cs:
                if fn == 'UnitGetByPos' and len(a) >= 2 and isinstance(a[-1], int):
                    walk_off[tuple(a[-2:])] = n

    def heads_for(u):
        """The flee area a unit's AI sends it to, when it has one."""
        for seq in u['ai']:
            to = ai_targets().get(seq)
            for area in fleeing.get(u['pid'], []):
                if to in area:
                    return [tile(p) for p in area]
        return None
    for sub, pts in goal_tiles.items():
        kind, label = labels[sub]
        if sub == 45 and all(p in captive_exits for p in pts):
            label = 'Where an enemy carrying a captive escapes (you lose)'
        elif sub == 45 and escapers:
            plural = len(escapers) > 1 or escapers[0].endswith('s')
            label = f"Where {' and '.join(escapers)} {'escape' if plural else 'escapes'}" + (" with what they've looted" if looters else '')
        if any(p in hidden_on_easy for p in pts):
            label += ' (not on Easy)'
        objectives.append({'type': kind, 'tiles': [tile(p) for p in pts], 'label': label})
    for hh in hs:
        if hh['kind'] == 4 and len(hh['args']) >= 5 and hh['args'][4] == 1 and any(fn == 'set' and a == ['gf_gameover'] for fn, a, _ in hcalls[hh['i']]):
            ax, ay, bx, by = hh['args'][:4]
            easy = all('Easy' not in alive for fn, a, alive in hcalls[hh['i']] if fn == 'set' and a == ['gf_gameover'])
            objectives.append({'type': 'defend', 'tiles': [tile((x, y)) for x in range(ax, bx + 1) for y in range(ay, by + 1)],
                               'label': 'Defend (the enemy wins by reaching it)' + (' (not on Easy)' if easy else '')})

    for hh in hs:
        for fn, a, alive in hcalls[hh['i']]:
            if fn == 'SetTerrName' and len(a) == 3 and a[2] == '到達' and on_map((a[0], a[1])) and in_section(hh):
                if not any(o['type'] == 'arrive' for o in objectives):
                    objectives.append({'type': 'arrive', 'tiles': [tile((a[0], a[1]))], 'label': 'Arrive'})
                continue
            if fn == 'SetTerrName' and len(a) == 3 and a[2] == '防衛' and on_map((a[0], a[1])) and in_section(hh):
                if any(o['type'] == 'defend' and tile((a[0], a[1])) in o['tiles'] for o in objectives):
                    continue
                objectives.append({'type': 'defend', 'tiles': [tile((a[0], a[1]))],
                                   'label': 'Defend (the enemy wins by reaching it)' + ('' if 'Easy' in alive else ' (not on Easy)')})

    # Buried treasure (GetRndTreasure, in startup.cmb): one of your units that stops in the area may dig it up.
    # The script rolls 0-100 against a stat of the unit's own.
    for hh in hs:
        got = [a[0] for fn, a, _ in hcalls[hh['i']] if fn == 'GetRndTreasure' and a]
        if hh['kind'] == 4 and got and in_section(hh):
            ax, ay, bx, by = hh['args'][:4]
            objects.append({'type': 'hidden', 'tile': tile(((ax + bx) // 2, (ay + by) // 2)), 'area': rect(ax, ay, bx, by),
                            'contents': ', '.join(game.items.get(i, i) for i in got)})

    def room_patch(door):
        """The closed rooms a door opens (those it stands beside or in), as the tiles they become."""
        dx_, dy_ = door
        near = {(dx_ + 1, dy_), (dx_ - 1, dy_), (dx_, dy_ + 1), (dx_, dy_ - 1), door}
        return [{'tile': tile(c), 'becomes': room_under[c]} for room in rooms if room & near for c in sorted(room)]

    # Ballistae and breakable walls and doors.
    for hh in hs:
        for fn, a, _ in hcalls[hh['i']]:
            if fn == 'SetShooter' and len(a) == 4 and on_map((a[0], a[1])) and not any(
                    o['type'] == 'ballista' and o['tile'] == tile((a[0], a[1])) for o in objects):
                dx, dy = fe9maps.FACING[a[2]]
                objects.append({'type': 'ballista', 'tile': tile((a[0], a[1])), 'machine': tile((a[0] + dx, a[1] + dy)),
                                'weapon': game.items.get(a[3], a[3])})
            elif fn == 'SetFragile' and len(a) == 3 and on_map((a[0], a[1])):
                t = tile((a[0], a[1]))
                if any(c['id'] == f'break-{t[0]}-{t[1]}' for c in changes):
                    continue
                door = grid[a[1]][a[0]] == 'd'
                # It becomes what the floor layer has under the wall (the roof layer holds the wall itself).
                becomes = LETTERS.get(under.get((a[0], a[1]), ''), 'G')
                room = room_patch((a[0], a[1])) if door else []
                changes.append({'id': f'break-{t[0]}-{t[1]}', 'trigger': 'breakable', 'tile': {'default': t},
                                'usableBy': 'Any unit that can attack it',
                                'effect': f'{a[2]} HP. ' + ('A door: open it with a key, or attack it down.' if door
                                                            else f"Attack it down and it becomes {LETTER_NAMES[becomes].lower()}.")
                                + (' The room behind it opens.' if room else ''),
                                'patch': [{'tile': t, 'becomes': becomes}] + room})
    # Pits (SetPit: Part 3 Ch.11's bridge, as Path of Radiance's Ch.23): a trap lid over a hole (穴 under the bridge's lid, 橋蓋). The
    # Fire Emblem Wiki: a ground unit that steps on one, even passing over it, falls in and is paralysed for a turn, and once it
    # climbs out the pit stays open (a hole only fliers cross); foes and partner units never step on one.
    # Rocks (SetRock: the tile behind the rock, the side it rolls off to, and its path, spelled out in the call as numpad steps: Part 3
    # Ch.12's three, 落石 on the cliff's edge): pushed, a rock rolls its path and hits every unit in it for 10 damage (the Fire Emblem
    # Wiki); the rock's tile becomes what's under it.
    rocks = 0
    for hh in hs:
        for fn, a, _ in hcalls[hh['i']]:
            if fn == 'SetPit' and len(a) == 2 and on_map((a[0], a[1])):
                t = tile((a[0], a[1]))
                if any(c['id'] == f'pit-{t[0]}-{t[1]}' for c in changes):
                    continue
                changes.append({'id': f'pit-{t[0]}-{t[1]}', 'trigger': 'trap', 'tile': {'default': t}, 'usableBy': '', 'group': 'pits',
                                'effect': 'A hidden pit: a ground unit that steps on it, even passing over, falls in and is paralysed '
                                          'for a turn, and once it climbs out the pit stays open (a hole only fliers can cross). Foes '
                                          'and partner units never step on it.',
                                'patch': [{'tile': t, 'becomes': LETTERS.get(under.get((a[0], a[1]), ''), 'x')}]})
            elif fn == 'SetRock' and len(a) == 4 and isinstance(a[3], str) and on_map((a[0], a[1])):
                dx, dy = fe9maps.FACING[a[2]]
                steps = [(a[0] + dx, a[1] + dy)]
                for c in a[3]:
                    sx, sy = STEP[c]
                    steps.append((steps[-1][0] + sx, steps[-1][1] + sy))
                rock = steps[0]
                if any(c['trigger'] == 'boulder' and c['tile']['default'] == tile(rock) for c in changes):
                    continue
                rocks += 1
                changes.append({'id': f'boulder-{rocks}', 'trigger': 'boulder', 'tile': {'default': tile(rock)}, 'usableBy': '',
                                'path': [tile(p) for p in steps if on_map(p)],
                                'patch': [{'tile': tile(rock), 'becomes': LETTERS.get(under.get(rock, ''), 'G')}],
                                'effect': 'Pushed, it rolls down the marked path, and any unit it rolls over takes 10 damage.'})
    # A locked door into a closed room that can't be attacked down: opening it (a key or a thief: the door's event, kind 5 with
    # command 11) opens the room behind it.
    for hh in hs:
        if hh['kind'] == 5 and len(hh['args']) > 2 and hh['args'][2] == 11 and on_map(hh['args'][:2]):
            door = tuple(hh['args'][:2])
            t = tile(door)
            room = room_patch(door)
            if room and not any(c['tile']['default'] == t for c in changes):
                becomes = LETTERS.get(under.get(door, ''), 'T')
                changes.append({'id': f'door-{t[0]}-{t[1]}', 'trigger': 'event', 'tile': {'default': t}, 'usableBy': '',
                                'effect': 'A locked door: open it with a key or a thief, and the room behind it opens.',
                                'patch': [{'tile': t, 'becomes': becomes}] + room})

    # A door tile nothing opens (no door event on it, kind 5 with command 11, and no HP to attack it down) is part of the
    # door's frame and stays shut: a wall (Part 2 Ch.3's gate, three door tiles with only the middle one breakable: the user).
    openable = {tuple(hh['args'][:2]) for hh in hs if hh['kind'] == 5 and len(hh['args']) > 2 and hh['args'][2] == 11}
    openable |= {(a[0], a[1]) for hh in hs for fn, a, _ in hcalls[hh['i']] if fn == 'SetFragile' and len(a) == 3}
    for y in range(h):
        for x in range(w):
            if grid[y][x] == 'd' and (x, y) not in openable:
                grid[y][x] = '0'

    # Fences: the edge tables' sides a ground unit can't cross, between two tiles of the grid it could otherwise walk (now,
    # or once a door opens or a wall breaks). Radiant Dawn's mostly keep units from running along a ledge, and every one is
    # shut from both sides. Fliers cross them, except where a side is shut to everyone.
    broken = {(p['tile'][0] - 1, H - p['tile'][1]): p['becomes'] for c in changes if c['trigger'] == 'breakable' for p in c['patch']}

    def walkable(p):
        return (play[0] <= p[0] <= play[1] and play[2] <= p[1] <= play[3]
                and (grid[p[1]][p[0]] in ground or grid[p[1]][p[0]] in 'dc' or broken.get(p) in ground
                     or room_under.get(p) in ground))
    walls = []
    # The steps between heights first (a ship's decks, a ledge's drop), then the edge tables, which replace a named tile's.
    links = {p: (exits, 0, True) for p, exits in fe9maps.step_exits(hts, step).items()}
    links.update({p: (exits, shut, False) for p, (exits, shut) in edge_masks(mp, folder).items()})
    for (ax, ay), (exits, shut, is_step) in sorted(links.items()):
        for (dx, dy), bit in fe9maps.EXIT.items():
            b = (ax + dx, ay + dy)
            if exits & bit or not walkable((ax, ay)) or not walkable(b):
                continue
            # One entry per edge: a tile's east or south side.
            here, side = ((ax, ay), 'e' if dx else 's') if (dx, dy) in ((1, 0), (0, 1)) else (b, 'e' if dx else 's')
            if not any(x['tile'] == tile(here) and x['side'] == side for x in walls):
                walls.append({'tile': tile(here), 'side': side, **({'all': True} if shut & bit else {}), **({'step': True} if is_step else {})})

    placement = {c: dispos(folder, c) for c in set(DIFFS.values())}
    common = dispos(folder, 'c')
    bonus = ch['level_bonus']

    def load(names, diff):
        """The units a script's group names place on one difficulty: a '_c' group, one difficulty's own ('_n'
        Easy's, '_h' Normal's and Hard's), or a base name the game completes for the difficulty being played. The
        auto-levelled foes gain the chapter's level bonus for the difficulty (2 on Hard), up to their class's highest
        level (main.dol 0x8011f70c: army 1 only)."""
        code_, picked = DIFFS[diff], []
        for a in names:
            if a.endswith('_c'):
                key = ('c', a)
            elif re.search(r'_[nhm]$', a):
                if not a.endswith('_' + code_):
                    continue
                key = (code_, a)
            else:
                key = (code_, f'{a}_{code_}')
            if key not in picked:
                picked.append(key)
        units = [u for src, g in picked for u in (common if src == 'c' else placement[src]).get(g, [])]
        if bonus.get(diff):
            units = [{**u, 'level': min(game.level_cap.get(u['jid'], 20), u['level'] + bonus[diff])} if u['side'] == 1 and u['auto']
                     else u for u in units]
        return units

    # The battle's setup: what the openings (Opening0, 1, 2; a second section has its own) do once the map is up.
    openings = [hh for hh in hs if hh['name'].startswith('Opening')]
    second = [hh for hh in openings if any(fn == 'set' and a == ['セクションＢ'] for fn, a, _ in hcalls[hh['i']])]
    if section == 2:
        openings = second
    elif section == 1:
        openings = [hh for hh in openings if hh not in second]
    start_calls = battle_calls([c for hh in openings for c in hcalls[hh['i']]], folder)
    start_groups = [a[0] for fn, a, _ in start_calls if fn in DISPOS_CALLS and a and isinstance(a[0], str) and a[0].startswith(folder + '_')]
    mikata = [g for g in start_groups if 'mikata' in g]
    sally = [a[0] for fn, a, _ in start_calls if fn in ('SallySetByGroupRank', 'SallyAddByGroupRank') and a]
    forced_pids = [a[0] for fn, a, _ in start_calls if fn == 'UnitForcedSallyByPID' and a]
    players = {u['pid'] for d in DIFFS for u in load(mikata + sally, d)}

    # Talks: who can talk to whom, and whether the talk recruits: it hands the unit over by PID, or the unit UnitGetByPID
    # looked up (Volke's talks in Part 4 Ch.5 call handler 38: UnitTransferToForce(UnitGetByPID('PID_VOLKE'), 0)).
    talks = defaultdict(lambda: {'recruit': [], 'talk': [], 'fee': None})
    for hh in hs:
        if hh['kind'] != 8 or len(hh['args']) < 2:
            continue
        a, b = (script.string(x) for x in hh['args'][:2])
        moved = {x[0] for fn, x, _ in hcalls[hh['i']] if fn == 'UnitTransferToForceByPID' and x}
        moved |= {x[0][1] for fn, x, _ in hcalls[hh['i']] if fn == 'UnitTransferToForce' and len(x) == 2 and x[1] == 0
                  and isinstance(x[0], tuple) and x[0][0] == 'unit'}
        fee = recruit_fee(script, hs, hh)
        for speaker, target in ((a, b), (b, a)):
            if speaker not in game.people or speaker in moved:
                continue
            name = game.people[speaker]['name']
            kind = 'recruit' if target in moved else 'talk'
            if name not in talks[target][kind]:
                talks[target][kind].append(name)
            if kind == 'recruit' and fee:
                talks[target]['fee'] = fee

    def talk_text(pid):
        t = talks.get(pid)
        if not t:
            return None
        others = [x for x in t['talk'] if x not in t['recruit']]
        if t['recruit']:
            price = ''
            if t['fee']:
                # As the other games word a recruit for gold ("Recruit: talk with any of your units for 10,000 gold").
                gold, leaves = t['fee']
                who = game.people.get(pid, {}).get('name', pid)
                price = (f" for {gold:,} gold; with less, {who} refuses" + (' and leaves the map for good' if leaves else ''))
            return (f"Recruit: talk with {' or '.join(t['recruit'])}" + price
                    + (f" (also talks with {', '.join(others)})" if others else ''))
        return f"Talk with {' or '.join(others)}" if others else None

    partners = set()  # the PIDs of the partner units (army 3) on the map or arriving

    def to_unit(u, diff_list):
        person = game.people.get(u['pid'], {'name': u['pid'], 'generic': True, 'boss': False})
        cls = game.classes.get(u['jid'], u['jid'])
        boss = person['boss'] or 'SID_BOSS' in u['skills']
        kind = 'ally' if u['side'] in (2, 3) else 'boss' if boss else 'enemy' if person['generic'] else 'named'
        # A laguz's own attack comes with its class, ahead of what it carries (as Path of Radiance's maps show it).
        gear = ', '.join(([game.strikes[u['jid']][1]] if u['jid'] in game.strikes else []) + [game.items.get(i, i) for i in u['items']])
        # A common foe, or a green or yellow soldier named only for its army ('Crimea', 'Daein'), goes by its class.
        by_class = person['generic'] and (kind == 'enemy' or (kind == 'ally' and person.get('army')))
        unit = {'type': kind, 'name': cls if by_class else person['name'], 'tile': tile(u['at']),
                'note': f"Lv {u.get('level_text', u['level'])} {cls}" + (f': {gear}' if gear else '')}
        if kind == 'ally' and not person.get('green_named'):
            unit['generic'] = True  # a plain green dot: the person icon is for named green units
        if u['side'] == 3:
            unit['yellow'] = True  # the Partner army (army 3), which the lord's Direct command gives general orders to
            partners.add(u['pid'])
            if person.get('green_named'):
                unit['note'] += ". A partner unit; doesn't join your army here."
        if any('ARSON' in a for a in u['ai']):
            unit['looter'] = 'fire'
            unit['note'] += '. Never attacks: makes for the nearest house and sets it alight.'
        elif any(a.startswith('SEQ_LOOTERMOVE') for a in u['ai']):
            # A looter (SEQ_LOOTERMOVE, as in Path of Radiance) goes for the villages and chests; one whose routine escapes
            # leaves by an exit after (tile event 45).
            unit['looter'] = True
            what = ' and '.join(k for k in ('villages', 'chests') if any(o['type'] == k[:-1] for o in objects)) or 'villages and chests'
            exits = [p for p in goal_tiles.get(45, []) if p not in captive_exits]
            if any('ESCAPE' in a for a in u['ai']) and exits:
                unit['note'] += f'. Goes for the {what}, then leaves the map by an exit.'
                unit['goesTo'] = [tile(p) for p in exits]
            else:
                unit['note'] += f'. Goes for the {what}, razing what it reaches.'
        if u['side'] in (2, 3) and u['pid'] in to_fires:
            unit['note'] += f". From turn {to_fires[u['pid']]}, makes for the nearest fire to put it out."
        if tuple(u['at']) in walk_off:
            n = walk_off[tuple(u['at'])]
            unit['note'] += ((". Doesn't fight: walks" if any('NOATTACK' in a for a in u['ai']) else '. Walks') + ' off the map once '
                             + (f'{n} or fewer enemies are left' if n else 'the enemy is nearly beaten')
                             + ", so the rout doesn't need them.")
            if kind == 'boss':
                unit['type'] = 'named'
        if 'SID_IMMORTAL' in u['skills']:
            unit['note'] += ' (has the hidden skill Immortal)'
        if u['drops']:
            unit['drops'] = [game.items.get(i, i) for i in u['drops']]
        if u['locked']:
            unit['locked'] = [game.items.get(i, i) for i in u['locked']]
        if talk_text(u['pid']):
            unit['talk'] = talk_text(u['pid'])
        # What a thief can take that's rare and the foe doesn't drop: anything but a locked slot ('/L'), a sealsteal item, or what
        # Ashera holds. Rare: an item that lasts (a stat booster, a crown, a skill scroll, a gem) no shop keeps in stock (one a
        # bargain offers once is still rare), or a weapon no shop, bargain or forge offers. A foe a talk recruits brings its items.
        if kind != 'ally' and not (unit.get('talk') or '').startswith('Recruit'):
            stocked, offered, items, sealed, proof = steal_rules()
            rest, rare = list(u['drops']) + list(u['locked']), []
            for i in u['items']:
                if i in rest:
                    rest.remove(i)
                elif u['pid'] in proof or i in sealed or i in MOMENTARY_ITEMS:
                    continue
                elif i not in (stocked if i in items else offered):
                    rare.append(game.items.get(i, i))
            if rare:
                unit['steal'] = list(dict.fromkeys(rare))
        if heads_for(u):
            unit['goesTo'] = heads_for(u)
        if diff_list is not None:
            unit['difficulties'] = diff_list
        return unit

    def merge(per_diff, arriving=False):
        """Each unit once, in Normal's order and then the others': one placed alike on every difficulty unmarked, one on some
        marked with those. A unit that differs between difficulties only by level is one entry with its Normal level and the
        others beside it (level_text): 'Lv 4 (Hard 6)'. What it can't be disarmed of counts (Ike's Ragnell in Part 3 Ch.13 is
        locked on Easy only), and so does where an arriving unit comes in from."""
        def same(u):
            key = (u['pid'], u['jid'], u['at'], tuple(u['items']), tuple(u['drops']), tuple(u['locked']))
            return key + (u['from'],) if arriving else key
        # The k-th unit with the same placement on one difficulty is the k-th on another.
        order, slots = [], {}
        for d in ['Normal'] + [x for x in DIFFS if x != 'Normal']:
            seen = Counter()
            for u in per_diff[d]:
                k = (same(u), seen[same(u)])
                seen[same(u)] += 1
                if k not in slots:
                    slots[k] = {}
                    order.append(k)
                slots[k][d] = u
        out = []
        for k in order:
            on = slots[k]
            diffs = [d for d in DIFFS if d in on]
            first = on.get('Normal') or on[diffs[0]]
            lv = level_text({d: on[d]['level'] for d in diffs})
            u = {**first, 'level_text': lv} if lv != str(first['level']) else first
            out.append((u, None if len(diffs) == len(DIFFS) else diffs))
        return out

    # Groups placed only if someone died earlier stay off the map; who'd stand there goes in a note instead.
    every_stand_in = if_alive(script)
    start_stand_ins = [g for g in start_groups if g in every_stand_in]
    start_groups = [g for g in start_groups if g not in every_stand_in]
    # A stand-in for someone who can't have gone yet never appears (Part 3 Ch.7's Lance General for Sothe): it stays
    # off the map, and isn't offered.
    instead = {g: v for g, v in every_stand_in.items() if v[0] in DIED_BEFORE.get(code, {v[0]: []}) or v[2] == 'left'}
    stand_ins = {d: load([g for g in start_stand_ins if g in instead], d) for d in DIFFS}
    # Everyone the openings place, where they stand once the openings have walked them into place.
    staged = {d: [{**u, 'at': at} for u, at in stage(load(start_groups, d), start_calls)] for d in DIFFS}

    def starting(d):
        return [u for u in staged[d] if on_map(u['at']) and u['side'] != 0]

    merged = merge({d: starting(d) for d in DIFFS})
    units = [to_unit(u, dl) for u, dl in merged]
    def gone(pid, why):
        nm = game.people[pid]['name']
        if why == 'left':
            return f"{nm} is no longer in Micaiah's army (died, or joined Ike's side)"
        where = DIED_BEFORE.get(code, {}).get(pid, [])
        # The only chances were fighting them as a foe (Sothe: Ike's side beating him in Part 3 Ch.7).
        if where and all(side == 1 for _, side in where):
            return f"{nm} has died earlier (only possible by beating {nm} as a foe in {' or '.join(h for h, _ in where)})"
        return f'{nm} has died earlier'

    def stand_in(alts):
        """The unit placed instead, from its raw entries per difficulty ({difficulty: unit}): Normal's, with the others'
        levels beside its own."""
        s = alts.get('Normal') or next(iter(alts.values()))
        unit = to_unit({**s, 'level_text': level_text({d: a['level'] for d, a in alts.items()})}, None)
        return {k: v for k, v in unit.items() if k in ('type', 'name', 'note', 'generic', 'drops', 'steal')}

    for g, (pid, _, why) in instead.items():
        for u in units:
            # Who stands on this unit's tile instead, on each difficulty it's on.
            alts = {d: s for d in (u.get('difficulties') or DIFFS) for s in stand_ins[d]
                    if re.sub(r'_[nhc]$', '', s['group']) == g and tile(s['at']) == u['tile']}
            if not alts:
                continue
            s = alts.get('Normal') or next(iter(alts.values()))
            alt = game.people.get(s['pid'], {'name': s['pid'], 'generic': True})
            cls = game.classes.get(s['jid'], s['jid'])
            lv = f"Lv {level_text({d: a['level'] for d, a in alts.items()})}"
            who_ = f'a {cls} ({lv})' if alt['generic'] else f"{alt['name']} ({lv} {cls})"
            u['note'] += f" If {gone(pid, why)}, {who_} stands here instead."
            u['standIn'] = {**stand_in(alts), 'when': gone(pid, why)}

    # Your units: the deployment slots, and who the game places on a tile itself. Before the base opens there's
    # no preparations screen, so everyone the game places is fixed.
    yours = [u for u in staged['Normal'] if on_map(u['at']) and u['side'] == 0]
    starts = [tile(u['at']) for u in yours]
    named_slots = [u for u in yours if u['pid'] in game.people and not game.people[u['pid']]['generic']]
    # The commander: whoever the setup gives SID_HERO for the chapter (Part 2's), or who has it already (Micaiah).
    # Only your own side's: Part 3 Ch.12 gives it to Sigrun, the enemy's commander.
    given = [c[1][0][1] for c in start_calls if c[0] in ('UnitTstSkill', 'UnitAddSkill') and 'SID_HERO' in c[1]
             and isinstance(c[1][0], tuple) and c[1][0][0] == 'unit' and c[1][0][1] in players]
    hero = given[0] if given else next((u['pid'] for u in named_slots if game.people[u['pid']]['hero']), None)
    # With a preparations screen, the game still places whoever it names, and anyone it sets down outside the
    # deployment slots (the Black Knight in Part 1 Ch.9).
    sally_groups = {re.sub(r'_[nhc]$', '', g) for g in sally}
    fixed_pids = forced_pids + [u['pid'] for u in named_slots if re.sub(r'_[nhc]$', '', u['group']) not in sally_groups]         if ch['prep'] else [u['pid'] for u in named_slots]
    forced = []
    for pid in dict.fromkeys(fixed_pids):
        u = next((u for u in named_slots if u['pid'] == pid), None)
        if pid in game.people and pid != hero:
            forced.append({'name': game.people[pid]['name'], **({'tile': tile(u['at'])} if u else {})})
    lord_pid = next((u for u in named_slots if u['pid'] == hero), None)

    # Flags set by area triggers, turns, door openings and the enemy-count check.
    flag_when = defaultdict(list)
    for hh in hs:
        for fn, a, _ in hcalls[hh['i']]:
            if fn != 'set' or not a or not isinstance(a[0], str) or a[0].startswith('gf_'):
                continue
            if hh['kind'] == 4:
                ax, ay, bx, by, who = hh['args'][:5]
                flag_when[a[0]].append(('After a unit enters the marked area', [{'who': 'enemy' if who == 1 else 'player', 'rect': rect(ax, ay, bx, by)}]))
            elif hh['kind'] == 5 and hh['args'][2] == 11:
                x, y = hh['args'][:2]
                flag_when[a[0]].append((f'After the door at ({tile((x, y))[0]}, {tile((x, y))[1]}) is opened', [{'who': 'player', 'rect': rect(x, y, x, y)}]))
            elif hh['kind'] == 7 and any(f == 'ForceGetCount' for f, _, _ in hcalls[hh['i']]):
                flag_when[a[0]].append(('Once every other enemy is defeated', []))
            elif hh['kind'] == 3 and hh['args'] and hh['args'][0]:
                flag_when[a[0]].append((f"Turn {hh['args'][0]}, {PHASE.get(hh['args'][2], 'turn start')}", []))

    def when(hh):
        """The handler's trigger as a sentence, plus any areas."""
        if hh['kind'] == 4:
            ax, ay, bx, by, who = hh['args'][:5]
            areas = [{'who': 'enemy' if who == 1 else 'player', 'rect': rect(ax, ay, bx, by)}]
            # An area that asks who stopped there answers only them (Stefan's tile in Part 4 Ch.3: Micaiah, or Lethe or
            # Mordecai with a Path of Radiance save in which he joined; anyone else gets nothing).
            finders = area_finders(script, hh)
            if finders:
                name = lambda p: game.people.get(p, {}).get('name', p)  # noqa: E731
                anyone = [name(p) for p, needs in finders if not needs]
                saved = [(name(p), needs) for p, needs in finders if needs]
                where = 'the marked tile' if (ax, ay) == (bx, by) else 'the marked area'
                text = f"When {' or '.join(anyone)} stops on {where}" if anyone else f'When a unit stops on {where}'
                if saved:
                    text += (f" ({' or '.join(n for n, _ in saved)}{' too' if anyone else ''}, only with a Path of Radiance save "
                             f"in which {' and '.join(dict.fromkeys(name(x) for _, x in saved))} joined)")
                return text, areas
            return 'When a unit enters the marked area', areas
        if hh['kind'] == 5 and hh['args'][2] == 11:
            x, y = hh['args'][:2]
            return f'When the door at ({tile((x, y))[0]}, {tile((x, y))[1]}) is opened', [{'who': 'player', 'rect': rect(x, y, x, y)}]
        if hh['kind'] == 11:
            pid = script.string(hh['args'][0])
            return f"When {game.people.get(pid, {}).get('name', pid)} is defeated", []
        if hh['kind'] in (3, 7):
            first, last_, phase = (list(hh['args']) + [0, 0, 0])[:3] if hh['kind'] == 3 else (0, 0, 0)
            ph = PHASE.get(phase, 'turn start')
            if first:
                return (f'Turn {first}, {ph}' if first == last_ else f'Turns {first}–{last_}, {ph}'), []
            for f, want in flag_tests(script, hh):
                if want and f in flag_when:
                    texts = [t for t, _ in flag_when[f]]
                    areas = [a for _, ar in flag_when[f] for a in ar]
                    return ' or '.join(dict.fromkeys(texts)), areas
        return 'When an event in the chapter sets it off', []

    # Named units a turn or death event sends off the map (Part 4 Ch.3: Lekain warps out on turn 6's enemy phase,
    # or once Numida falls). The rout doesn't need them.
    leaves = defaultdict(list)
    for hh in hs:
        if hh['kind'] not in (3, 11) or hh['name'].startswith('Opening') or not in_section(hh):
            continue
        cs = hcalls[hh['i']]
        for k, (fn, a, _) in enumerate(cs):
            if fn in ('UnitWarpOut', 'UnitEscape'):
                pid = next((x for f2, b, _ in reversed(cs[:k]) if f2 == 'UnitGetByPID' for x in b if str(x).startswith('PID_')), None)
                t = when(hh)[0]
                if hh['kind'] == 11 and script.string(hh['args'][0]) == pid:
                    t = 'SELF'  # their own death event: beaten, they leave instead of dying
                if pid in game.people and not game.people[pid]['generic'] and t not in leaves[pid]:
                    leaves[pid].append(t)
    rout = bool(re.search(r'Rout|Defeat enemies', goals(ch)[0]))
    for pid, texts in leaves.items():
        parts = [('on t' + t[1:]) if t.startswith('Turn') else (t[0].lower() + t[1:]) for t in texts if t != 'SELF']
        for u in units:
            if u['name'] == game.people[pid]['name'] and u['type'] in ('boss', 'named'):
                if parts:
                    u['note'] += f". Leaves the map {' or '.join(parts)}" + (", so the rout doesn't need them." if rout else '.')
                if 'SELF' in texts:
                    u['note'] += " Can't be killed: when beaten, warps away instead."
                if rout:
                    u['type'] = 'named'

    # Reinforcements and arrivals: every group a trigger places, with the difficulties that reach it.
    arrivals = defaultdict(list)  # group base -> [(when, areas, difficulties)]
    gates = alive_gates(script)
    leaving = defaultdict(set)  # group base -> PIDs the same event sends off again (Sothe's walk-on in Part 1 Ch.2)
    setup_like = {hh['i'] for hh in hs if hh['name'].startswith('Opening')}
    for hh in hs:
        if hh['i'] in setup_like or hh['kind'] in (0, 1, 14, 256, 512, 1024) or not in_section(hh):
            continue
        calls = scenes_removed(hcalls[hh['i']], folder)
        for k, (fn, a, alive) in enumerate(calls):
            if fn in DISPOS_CALLS and a and isinstance(a[0], str) and a[0].startswith(folder + '_') and alive:
                base = re.sub(r'_[nhc]$', '', a[0])
                if a[0] in start_groups or base in start_groups or base in every_stand_in:
                    continue
                text, ar = when(hh)
                # Only on a second or later playthrough (GameGetRound), and only if a flag an earlier chapter sets
                # is on (Endgame (5)'s Lehran: Endgame (2) sets it, from what happened in 1-11 and 3-7).
                if any(f2 == 'GameGetRound' for f2, _, _ in hcalls[hh['i']]):
                    text += ', only on a second or later playthrough'
                    if any(want and f not in flag_when for f, want in flag_tests(script, hh)):
                        text += ', and only if events earlier in the game set it up'
                # Placed only if someone lives (Pelleas in Part 4 Ch.2).
                pid = gates.get(a[0]) or gates.get(base)
                if pid:
                    nm = game.people.get(pid, {}).get('name') or next(
                        (p['name'] for p in game.people.values() if p['name'].lower() == pid.lower()), pid)
                    text += f', if {nm} is still alive'
                    if not pid.startswith('PID_'):
                        # A survival the game keeps itself (PelleasIsAlive): Part 3's Endgame choice to spare him
                        # is only offered on a second or later playthrough.
                        text += ' (only possible on a second or later playthrough)'
                arrivals[base].append(((text, ar), alive, a[0]))
                leaving[base] |= {x[0] for f2, x, _ in hcalls[hh['i']] if f2 == 'UnitEscapeByPID' and x}

    carried = {}
    for base in list(arrivals):
        if base.endswith('_child'):
            carried[base[:-len('_child')]] = [game.people.get(u['pid'], {'name': u['pid']})['name'] for u in load([base], 'Normal')]
            del arrivals[base]
    reinforcements, joiners = [], []
    moves = scripted_moves(script)
    for base, events in arrivals.items():
        per_diff_texts, areas = defaultdict(list), []
        for (text, ar), alive, _ in events:
            for d in alive:
                if text not in per_diff_texts[d]:
                    per_diff_texts[d].append(text)
            areas += [x for x in ar if x not in areas]
        per_diff_when = {d: join_turns(per_diff_texts[d]) for d in DIFFS if d in per_diff_texts}
        names = sorted({n for _, _, n in events})
        per = {d: [u for u in load(names, d) if u['side'] == 1 and on_map(u['at'])] if d in per_diff_when else [] for d in DIFFS}
        whens = set(per_diff_when.values())
        # One sentence when every difficulty agrees; otherwise one per difficulty that gets the group at all.
        when_ = next(iter(whens)) if len(whens) == 1 and set(per_diff_when) == set(DIFFS) else dict(per_diff_when)
        for u in load(names, 'Normal') or load(names, 'Easy'):
            if u['side'] in (0, 2, 3) and on_map(u['at']) and (u['side'] == 0 or u['pid'] not in players) and u['pid'] not in leaving[base]:
                person = game.people.get(u['pid'], {'name': u['pid'], 'generic': True})
                j = {'name': game.classes.get(u['jid'], u['jid']) if person['generic'] else person['name'], 'tile': tile(u['at']),
                     'from': tile(u['from']), 'group': base[len(folder) + 1:],
                     'when': when_}
                if u['side'] != 0:
                    j['ally'] = True
                    if not person.get('green_named'):
                        j['generic'] = True
                    if u['side'] == 3:
                        j['yellow'] = True
                        partners.add(u['pid'])
                if areas:
                    j['areas'] = copy.deepcopy(areas)
                if talk_text(u['pid']):
                    j['talk'] = talk_text(u['pid'])
                if carried.get(base) and not any(k['group'] == j['group'] for k in joiners):
                    j['note'] = f"Carrying {' and '.join(carried[base])}"
                if j.get('yellow') and not j.get('generic'):
                    j['note'] = (j['note'] + '. ' if j.get('note') else '') + "A partner unit; doesn't join your army here."
                # Placed off the playable grid, then walked onto it by a later turn event (Part 3 Ch.13's Nailah,
                # carrying Rafiel): they show where the event leaves them, coming in from the nearest edge.
                bounds = play
                mv = moves.get(u['pid'], {})
                if 'to' in mv and not (bounds[0] <= u['at'][0] <= bounds[1] and bounds[2] <= u['at'][1] <= bounds[3]):
                    if any(m2.get('carries') == u['pid'] for m2 in moves.values()):
                        continue
                    j['tile'] = tile(mv['to'])
                    j['from'] = tile((min(max(u['at'][0], bounds[0]), bounds[1]), min(max(u['at'][1], bounds[2]), bounds[3])))
                    what = f"carries {game.people[mv['carries']]['name']} in" if mv.get('carries') in game.people else 'comes in'
                    j['note'] = (f"Arrives just off the map. On turn {mv['turn']}, {j['name']} {what} to here"
                                 + (f", then heads for {game.people[t]['name']}" if (t := next(
                                     (p for p in game.people if mv.get('seq', '').endswith('_TO_' + p[4:])), None)) else '')
                                 + '.')
                    if mv.get('carries') in game.people:
                        carried_talk = talk_text(mv['carries'])
                        if carried_talk and not j.get('talk'):
                            j['talk'] = carried_talk
                joiners.append(j)
        if not any(per.values()):
            continue
        # Who comes instead if this group's character died earlier (Part 3 Ch.13: Titania, or two Tigers).
        swap = ''
        for g2, (pid, g1, why) in instead.items():
            if g1 == base:
                cls = Counter(game.classes.get(u['jid'], u['jid']) for u in load([g2], 'Normal') or load([g2], 'Easy'))
                swap = (f" If {gone(pid, why)}, "
                        + ' and '.join(f"{'a' if n == 1 else n} {c if n == 1 else plural(c)}" for c, n in cls.items())
                        + (' comes' if sum(cls.values()) == 1 else ' come') + ' instead.')
        us = []
        for u, dl in merge(per, arriving=True):
            unit = to_unit(u, dl)
            if u['from'] != u['at']:
                unit['from'] = tile(u['from'])
            if swap and u['pid'] in {pid for pid, g1, _ in instead.values() if g1 == base}:
                unit['note'] += swap
                pid, why = next((p, w) for p, g1, w in instead.values() if g1 == base and p == u['pid'])
                alts = {d: a for d in (dl or DIFFS) for g2, (p, g1, _) in instead.items() if p == pid and g1 == base
                        for a in load([g2], d) if a['at'] == u['at']}
                if alts:
                    unit['standIn'] = {**stand_in(alts), 'when': gone(pid, why)}
            us.append(unit)
        group = {'id': base, 'label': '', 'units': us, 'when': when_}
        if areas:
            group['areas'] = copy.deepcopy(areas)
        reinforcements.append(group)

    def first_turn(g):
        m_ = re.match(r'Turns? (\d+)', g['when'] if isinstance(g['when'], str) else g['when'].get('Normal', ''))
        return int(m_.group(1)) if m_ else 99
    reinforcements.sort(key=first_turn)
    for i, g in enumerate(reinforcements):
        g['label'] = f'Group {i + 1}'
    joiners = [j for i, j in enumerate(joiners) if not any((k['name'], k['tile']) == (j['name'], j['tile']) for k in joiners[:i])]

    win, lose = goals(ch)
    kills = kill_goal(script) if win.startswith('Defeat enemies') else None
    if kills:
        win = f'Defeat {kills[0]} enemies' + (f' ({kills[1]} on Easy)' if kills[1] != kills[0] else '') + win[len('Defeat enemies'):]
    died = deaths_goal(script)
    if died:
        win += f', or until {died} units have died (every side counted together)'
    if re.search(r'[Bb]oss', win) and not any(u['type'] == 'boss' for u in units):
        named = [u for u in units if u['type'] == 'named']
        if len({u['name'] for u in named}) == 1:
            for u in named:
                u['type'] = 'boss'
    for hh in hs:
        if hh['i'] in setup_like or not in_section(hh):
            continue
        cs = hcalls[hh['i']]
        for fn, a, _ in cs:
            if fn == 'BMSetLoseTerm' and len(a) >= 2 and isinstance(a[-1], str) and game.text.get(a[-1]):
                # Added by the event that brings that unit in (Tibarn in Part 3 Ch.11), or partway through.
                arrives = any(f2 in DISPOS_CALLS for f2, _, _ in cs)
                extra = f", or {game.text[a[-1]]}" + (' (after arriving)' if arrives else ' (from partway through)')
                lose = lose.replace(' (Easy:', extra + ' (Easy:', 1)[:-1] + extra + ')' if '(Easy:' in lose else lose + extra
    if section == 2:
        terms = [a[1] for fn, a, _ in start_calls if fn == 'BMSetWinTerm' and len(a) == 2]
        if terms:
            win = {'Rout enemy': 'Rout the enemy', 'Defeat boss': 'Defeat the boss'}.get(game.text.get(terms[0]), game.text.get(terms[0]))
    notes = []
    if any(o['type'] == 'hidden' for o in objects):
        notes.append('Buried treasure (the marked areas): one of your units that stops there may dig it up. fireemblemwod.com gives '
                     'the chance as Skill %, +60 for the Thief line, and more or less with biorhythm.')
    part = ch['part']
    heading = ch['heading'].replace('Ch.', '')
    heading = f"{part}-{heading}" if heading[:1].isdigit() else f"{part}-{heading}"
    m = {
        'id': 'fe10-' + re.sub(r'[^a-z0-9]+', '-', heading.lower()).strip('-') + (f'-{section}' if section else ''),
        'route': 'Story', 'chapter': 0, 'heading': heading,
        # The game's titles (MCTppnn_2), the Endgame's five numbered as the game numbers them: 'Endgame (1)', 'Rebirth (1)'
        # (e_common.m MCT0407a-e; one naming in both apps, the user's call, 2026-11-26).
        'title': ch['title'] + (f' (part {section} of 2)' if section else ''),
        'width': W, 'height': H,
        'grid': [''.join(r) for r in grid],
        'victory': win, 'defeat': lose, 'objectives': objectives, 'units': units, 'starts': starts,
        'objects': objects, 'changes': changes, 'notes': notes,
    }
    if walls:
        m['walls'] = walls
    # Each prop tile's look, from the model on it (fe9maps.prop_kind).
    on = models_on(mp, f'bmap{code}')
    props = {f'{tile(p)[0]},{tile(p)[1]}': k for p in ((x, y) for y in range(H) for x in range(W))
             if prop_names.get(p) == '小物' and (k := fe9maps.prop_kind(on.get(p, [])))}
    if props:
        m['props'] = props
    # Fences, sandbags and outer walls are one terrain here (their numbers are the same), and pillars are castle walls: each drawn as
    # the game names it (the user's review: sandbags and low stone walls, not a fence; a pillar, not a castle's bricks).
    looks = {f'{tile(p)[0]},{tile(p)[1]}': WALL_LOOKS[prop_names[p]] for p in ((x, y) for y in range(H) for x in range(W))
             if prop_names.get(p) in WALL_LOOKS}
    if looks:
        m['wallLooks'] = looks
    # An army's tents (テント, a building no ground unit enters), drawn whole by tents() once the map is encoded.
    tents = {f'{tile(p)[0]},{tile(p)[1]}': 'tent' for p in ((x, y) for y in range(H) for x in range(W))
             if prop_names.get(p) == 'テント' and grid[p[1]][p[0]] == 'B'}
    if tents:
        m['tents'] = tents
    # A rooftop town's houses, by the game's models, for map_pieces.town (which drops them from the output).
    if m['id'] in map_pieces.ROOFTOPS:
        m['houseModels'] = {f'{tile(p)[0]},{tile(p)[1]}': k for p, k in house_models(mp, f'bmap{code}').items()
                            if 0 <= p[0] < W and 0 <= p[1] < H}
        m['marketModels'] = {f'{tile(p)[0]},{tile(p)[1]}': k for p, k in house_models(mp, f'bmap{code}', r'mrkt').items()
                             if 0 <= p[0] < W and 0 <= p[1] < H}
    # Partner units (army 3, yellow): the lord's Direct command (a unit command, MMM_DEMAND) gives them all general orders (its
    # screen opens army 3, main.dol 0x80052088; the user, in the game: the chapter's lord directs every yellow unit). No chapter
    # hands one over to your army (UnitTransferToForceByPID(pid, 0)); one that did would need saying when.
    if partners:
        joins = {a[0] for hh in hs for fn, a, _ in hcalls[hh['i']] if fn == 'UnitTransferToForceByPID' and len(a) == 2 and a[1] == 0}
        assert not partners & joins, (code, partners & joins)
        m['notes'].append("Yellow units are partner units: they fight beside you under the game's control, and the lord's "
                          "Direct command gives them all general orders. None of them joins your army in this chapter.")
    if hero in game.people:
        m['lord'] = game.people[hero]['name']
    if lord_pid:
        m['corrinStart'] = tile(lord_pid['at'])
    if code.startswith('0407'):
        # The Tower (fireemblemwod.com's Endgame preparations): seven must go in, but only Ike and Micaiah must be
        # fielded on each floor; the files place the rest of the seven on Endgame (1) too.
        forced = [f for f in forced if f['name'] == 'Micaiah']
        m['notes'].append('The Tower team: Ike, Micaiah, Sothe, Sanaki, Kurthnaga, Ena and one heron (Rafiel, Reyson or '
                          'Leanne) must go in, with 10 more of your choice. Only Ike and Micaiah must be fielded on each '
                          'floor.')
    if forced:
        m['forced'] = forced
    if reinforcements:
        m['reinforcements'] = reinforcements
    if joiners:
        m['joiners'] = joiners
    gx0, gx1, gy0, gy1 = play
    m = crop_to(m, gx0 + 1, gx1 + 1, H - gy1, H - gy0)

    def app(x, y):
        return [x - gx0 + 1, gy1 - y + 1]
    # Which way each ledge climbs (the user: its chevrons point the way the height's advantage lies): toward the highest ground units
    # walk beside it, by the tiles' corner heights (another ledge or a wall only where nothing else is beside it).
    ledge_up = {}
    for (x, y), c in hts.items():
        if grid[y][x] != 'E' or not (gx0 <= x <= gx1 and gy0 <= y <= gy1):
            continue
        beside = {d: (sum(hts[(x + dx, y + dy)]) / 4, grid[y + dy][x + dx]) for d, (dx, dy) in
                  (('n', (0, -1)), ('s', (0, 1)), ('w', (-1, 0)), ('e', (1, 0))) if (x + dx, y + dy) in hts}
        walk = {d: ht for d, (ht, letter) in beside.items() if letter in ground and letter != 'E'}
        heights = walk or {d: ht for d, (ht, _) in beside.items()}
        ax, ay = app(x, y)
        ledge_up[f'{ax},{ay}'] = max(heights, key=heights.get)
    if ledge_up:
        m['ledgeUp'] = ledge_up
    fogged = code in FOG_PER_WOD or code in FOG_PER_WIKI or any(fn == 'SetSight' and a and a[-1] == 1 for fn, a, _ in start_calls)
    if code in FOG_PER_WIKI:
        m.setdefault('unconfirmed', []).append("Fog of war isn't flagged in the files for this map: Fire Emblem Wiki gives it (its "
                                               "weather, 'Fog of war'), on every difficulty as far as it says.")
    # Torches the setup lights as the map loads (BuildInstTorch(x, y, radius, 0)) start lit.
    for fn, a, _ in start_calls:
        if fn == 'BuildInstTorch' and len(a) == 4 and isinstance(a[0], int):
            for c in m['changes']:
                if c['trigger'] == 'torch' and c['tile']['default'] == app(a[0], a[1]):
                    c['lit'] = True
    # Torches whose flags all win the chapter when set (Part 3 Ch.3's).
    torch_flags = {f for hh in hs if hh['kind'] == 5 and len(hh['args']) > 2 and hh['args'][2] == 55
                   for fn, a, _ in hcalls[hh['i']] if fn == 'set' and a for f in a[:1]}
    to_win = torch_flags and any(torch_flags <= {f for f, want in flag_tests(script, hh) if want}
                                 and any(fn == 'set' and a == ['gf_complete'] for fn, a, _ in hcalls[hh['i']]) for hh in hs)
    if to_win:
        # Each set of supplies is a few tiles whose events set the same flag: lighting any one burns the set.
        sets = defaultdict(list)
        for hh in hs:
            if hh['kind'] == 5 and len(hh['args']) > 2 and hh['args'][2] == 55:
                flag = next(a[0] for fn, a, _ in hcalls[hh['i']] if fn == 'set' and a)
                sets[flag].append(app(hh['args'][0], hh['args'][1]))
        m['changes'] = [c for c in m['changes'] if c['trigger'] != 'torch']
        for k, flag in enumerate(sorted(sets)):
            m['objectives'].append({'type': 'burn', 'tiles': sets[flag],
                                    'label': f'Supplies to burn (set {k + 1} of {len(sets)}): a unit next to them can set them alight. '
                                             'Burning every set wins the chapter.'})
    if not fogged and not to_win and any(c['trigger'] == 'torch' and c.get('lit') for c in m['changes']):
        # Torches only matter in fog, and these are lit as the map loads (Part 4 Ch.1): a fog map the files
        # don't flag the way SetSight does, like Part 2 Ch.2 and Part 3 Ch.1.
        fogged = True
        m.setdefault('unconfirmed', []).append("Fog of war isn't flagged in the files for this map: it's inferred from the "
                                               'torches lit as it loads, since torches only matter in fog.')
    if fogged:
        # Your units see 3 tiles around each (fireemblemwod.com): the map shows what the army sees from its starting tiles.
        m['fog'] = True
        m['vision'] = 3
    if not fogged:
        for c in m['changes']:
            if c['trigger'] == 'torch' and not to_win:
                c['effect'] = f"Lights the tiles within {c['radius']} of it."
    elif torches and not to_win:
        # Shade everything the lit torches don't reach.
        reach = ' or '.join(str(r) for r in sorted({r for _, r in torches}, reverse=True))
        m['notes'].append('Fog of war: the shaded tiles are hidden until one of your units, or a lit torch, sees them. '
                          f'A unit next to a torch can light it, and it lights the tiles within {reach} of it'
                          + (" (each torch's own reach)." if ' or ' in reach else '.'))
    else:
        m['notes'].append('Fog of war: you only see what your units can see (fireemblemwod.com: 3 tiles around each).')
    # A Summoner (Part 4 Ch.5's Izuka) calls up laguz with his class's own skill, not the script.
    for nm in dict.fromkeys(u['name'] for u in m['units'] if re.match(r'Lv \d+(?: \([^)]*\))? Summoner', u['note'])):
        m.setdefault('unconfirmed', []).append(
            f"{nm} is a Summoner and can call up laguz around himself each turn; which ones and how many isn't read "
            'from the files yet.')
    caps = set()
    for hh in hs:
        ops = script.disasm(hh)
        for k in range(len(ops) - 1):
            if ops[k][1] == 'call' and ops[k][2] == 'UnitGetBelongCount/1' and ops[k + 1][1] == 'int' \
                    and any(op == 'call' and str(a).startswith('DisposWarp') for _, op, a in ops[k:]):
                caps.add(ops[k + 1][2])
    if caps:
        m.setdefault('unconfirmed', []).append(
            f"The waves only warp in while the enemy has fewer than {min(caps)} units on the map (read from the script; "
            'the exact comparison is unchecked).')
    if any(c['trigger'] == 'boulder' for c in m['changes']):
        m.setdefault('unconfirmed', []).append(
            "Which units can push the boulders, and from where, isn't read from the program yet: the script names the tile behind "
            'each rock (the Fire Emblem Wiki: they fall when a unit pushes them).')
    if any(c['trigger'] == 'trap' for c in m['changes']):
        m.setdefault('unconfirmed', []).append(
            "The pits' effect is the Fire Emblem Wiki's, not yet read from the program.")
    if any(o['type'] == 'fire' for o in m['objects']):
        m['notes'].append("A burning house doesn't spread or hurt the units beside it, and the fires don't change how the "
                          'chapter is won or lost.')
    # Every roof over a floor is a closed room's (closed_rooms); one no model lifts would be a new case to look into.
    inside = [(x, y) for x, y in roofed if gx0 <= x <= gx1 and gy0 <= y <= gy1]
    if inside:
        raise SystemExit(f'{code}: a roof over a floor no model lifts at {inside[:5]}')
    if cloud_rows:
        turns = re.search(r'(\d+) turns', m['victory'])
        m['clouds'] = {'pattern': cloud_rows[gy0:gy1 + 1], 'left': gx0, 'turns': int(turns.group(1)) if turns else 10}
        m.setdefault('unconfirmed', []).append('The clouds drift one tile left on each player and enemy phase '
                                               '(fireemblemwod.com); whether they also move on the ally phase is unchecked.')
    return m



# Tiles drawn as the user saw them in the game, after the map's crop (app coordinates; the review of 2026-11-23): Part 1 Ch.7's outer
# pillar a pillar as Part 1's Endgame's, not a low wall with a cap; Part 2 Ch.3's fences with no model of an outer wall or sandbags
# wooden fences (wooden walls archers shoot over), not a grey block; Part 3 Ch.12's horse and carriage (its 馬 and 馬車) over their
# two tiles.
WALL_LOOK_FIXES = {'fe10-1-7': {(14, 9): 'pillar'}}
# Part 3 Ch.3's camp fences too (the user: 'we can make these fences').
BARE_FENCES = {'fe10-2-3': 'fence', 'fe10-3-3': 'fence'}
# Part 3 Ch.12's horse and carriage swapped from the game's tiles (its 馬 on (1, 4), its 馬車 on (2, 4)), the horse on the right (the
# user), and the horse turned to face right (`mirror`, app coordinates x0, x1, y0, y1), the carriage as drawn.
DECOR_FIXES = {'fe10-3-12': {(1, 4): 'carriage', (2, 4): 'horse'}}
MIRROR = {'fe10-3-12': [(2, 2, 4, 4)]}
# Night maps whose trees and odds and ends are drawn in shade (`night`), as Path of Radiance's: Part 3 Ch.6 (the user).
NIGHT_MAPS = {'fe10-3-6'}
# The user's colours (the review of every map, 2026-11-23): the map's wall colour, its outer walls' too, a step darker than its paving
# (Part 1 Ch.3: they blended); Part 2 Ch.3's cliffs grey rock, the app's rock's grey (the user: the capture's colour is their grassy
# tops); and the Tower's abyss and its walls beyond the floor the void, black (Endgame (1), (3) and (5): the user).
# Part 3 Ch.6's shallows a muddy riverbed, as the wiki's bigger capture of the map shows them (the user: 'mostly dirt'), the map at
# night as dark as Part 2 Ch.2 (the user): its grass, mud and rock at that map's ground's and walls' lightness, its trees in shade.
# Part 3 Ch.7's river a muddy riverbed too, a clear step darker than its dirt (the user, in the game, 2026-11-26: all dirt, the river
# and the dirt told apart).
FILL_FIXES = {'fe10-1-3': {'w0': '#665f53'}, 'fe10-2-3': {'wb': '#7d7468'},
              'fe10-3-6': {'tg': '#5e594a', 't0': '#637944', 'wb': '#514438'}, 'fe10-3-7': {'tg': '#6a604c'},
              'fe10-4-endgame-1': {'wv': '#000000'}, 'fe10-4-endgame-3': {'wv': '#000000'}, 'fe10-4-endgame-5': {'wa': '#000000'}}


# Maps whose plain is all one ground in the game, every plain tile drawn as it (plain's stats), where the dark minimaps couldn't show
# it (the user, in the game, 2026-11-26): Part 3 Ch.1's a town's cobbles (`gb`), Part 3 Ch.7's dirt (`ga`).
PLAIN_AS = {'fe10-3-1': 'gb', 'fe10-3-7': 'ga'}
PLAIN_NAMES = {'ga': 'Plain (dirt)', 'gb': 'Plain (paving)'}


def plain_as(m, terrain):
    """An encoded map's plain as the ground the user saw in the game (PLAIN_AS), map changes and overrides too."""
    code = PLAIN_AS.get(m['id'])
    if not code:
        return m
    m['grid'] = [''.join(code if r[i:i + 2] == 't0' else r[i:i + 2] for i in range(0, len(r), 2)) for r in m['grid']]
    for c in m.get('changes', []):
        for p in c.get('patch', []):
            if p.get('becomes') == 't0':
                p['becomes'] = code
    over = m.get('terrainOverrides', {})
    if 't0' in over:
        over[code] = over.pop('t0')
    terrain.setdefault(code, {**terrain['t0'], 'name': PLAIN_NAMES[code]})
    return m


def look_fixes(m):
    """A map with the tiles the user saw drawn wrong set as the game draws them (WALL_LOOK_FIXES, BARE_FENCES, DECOR_FIXES, MIRROR,
    FILL_FIXES)."""
    h = m['height']
    for (x, y), look in WALL_LOOK_FIXES.get(m['id'], {}).items():
        m.setdefault('wallLooks', {})[f'{x},{y}'] = look
    if m['id'] in BARE_FENCES:
        looks = m.setdefault('wallLooks', {})
        for y, r in enumerate(m['grid']):
            for i in range(0, len(r), 2):
                if r[i:i + 2] == 'wg':
                    looks.setdefault(f'{i // 2 + 1},{h - y}', BARE_FENCES[m['id']])
    for (x, y), kind in DECOR_FIXES.get(m['id'], {}).items():
        m.setdefault('decor', {})[f'{x},{y}'] = kind
    if m['id'] in MIRROR:
        m['mirror'] = [list(box) for box in MIRROR[m['id']]]
    if m['id'] in NIGHT_MAPS:
        m['night'] = True
    # Its wooden fences bolder, so they show on the ground (the user: Part 3 Ch.3's).
    if 'fence' in (m.get('wallLooks') or {}).values():
        m['boldFences'] = True
    for code, colour in FILL_FIXES.get(m['id'], {}).items():
        if colour is None:
            m.get('fills', {}).pop(code, None)
        else:
            m.setdefault('fills', {})[code] = colour
    # A torch stands on the ground round it, its object tile (`oe`) drawn on the ground most of its neighbours are (`standOn`: the
    # user, in the game, 2026-11-26: Part 3 Ch.1's on its cobbles, not a block of stone).
    code_at = {(i // 2 + 1, h - y): r[i:i + 2] for y, r in enumerate(m['grid']) for i in range(0, len(r), 2)}
    for c in m.get('changes', []):
        x, y = c['tile']['default'] if c.get('trigger') == 'torch' else (0, 0)
        if code_at.get((x, y)) == 'oe':
            beside = Counter(code_at.get((x + dx, y + dy)) for dx in (-1, 0, 1) for dy in (-1, 0, 1))
            beside = [k for k, _ in beside.most_common() if k in TORCH_GROUND]
            if beside:
                m.setdefault('standOn', {})[f'{x},{y}'] = beside[0]
    return m


# The ground a torch's tile can be drawn on: the walkable ground's codes.
TORCH_GROUND = {'t0', 't1', 't2', 't3', 't4', 't7', 'ga', 'gb', 'gc', 'gd', 'ge'}


# What a wall tile sharing its numbers with other kinds is drawn as, by the game's terrain name (`wallLooks`).
WALL_LOOKS = {'土嚢': 'sandbags', '壊れる土嚢': 'sandbags', '外壁': 'wall', '外射壁': 'wall', '壊れる外壁': 'wall', '壊れる外射壁': 'wall',
              '外柱': 'wall', '柱': 'pillar'}


def tents(m):
    """An encoded map with its tents (`tents`, dropped from the output) drawn whole, each block of them a tent's pieces (`ua`-`ui`, the
    building's numbers: the user's review, tents with their door mats, not blocks). Returns the piece codes used."""
    marks = m.pop('tents', None)
    if not marks:
        return set()
    h = m['height']
    rows = [[r[i:i + 2] for i in range(0, len(r), 2)] for r in m['grid']]
    for k in marks:
        x, y = (int(v) for v in k.split(','))
        rows[h - y][x - 1] = 'XB'
    placed = map_pieces.place([''.join(r) for r in rows], 'XB', 'u', {'XB'})
    m['grid'] = placed
    if m['id'] in TENT_DOORS:
        for (x, y), side in TENT_DOORS[m['id']].items():
            assert placed[h - y][2 * (x - 1):2 * x] == 'ue', (m['id'], x, y)
        m['tentDoors'] = {f'{x},{y}': side for (x, y), side in TENT_DOORS[m['id']].items()}
    return {r[i:i + 2] for r in placed for i in range(0, len(r), 2) if r[i] == 'u'}


# Tents turned side-on, their doors in their sides, where the game's units come out of a tent's side (the user's call, Part 3 Ch.3: its
# visit and its reinforcements stand beside the tent, not before it), by the tent's middle tile.
TENT_DOORS = {'fe10-3-3': {(3, 8): 'e', (9, 17): 'e', (13, 9): 'w'}}


def sandy_map(m):
    """A built (not yet encoded) map with more sand than grass or snow drawn in sandstone (the user's call: a sandy ruin reads tan):
    its castle walls sandstone, its floors and paving their sandy colours."""
    letters = [c for row in m['grid'] for c in row]
    sand = sum(letters.count(c) for c in 's*')
    if sand <= sum(letters.count(c) for c in 'GZ'):
        return m
    m['grid'] = [row.replace('0', '5') for row in m['grid']]
    for c in m.get('changes', []):
        for p in c.get('patch', []):
            if p['becomes'] == '0':
                p['becomes'] = '5'
    m['fills'] = {**m.get('fills', {}), 't1': '#c8b48c', 't4': '#c2ad86'}
    return m

def main():
    game = Game()
    terrain, groups = build_terrain(game)
    maps = []
    chapters = sorted(c for c in game.chapters if c[:2] in ('01', '02', '03', '04') and game.chapters[c]['folder'] == f'bmap{c}')
    DIED_BEFORE.update(deaths_allowed(game, chapters))
    for code in chapters:
        for section in ((1, 2) if code == '0107' else (None,)):
            m = build_chapter(game, terrain, code, section)
            m['chapter'] = len(maps) + 1
            maps.append(m)
            print(f"{m['heading']}: {m['width']}x{m['height']}, {len(m['units'])} units, {len(m.get('reinforcements', []))} groups, "
                  f"{len(m.get('joiners', []))} joiners, {len(m['objects'])} objects, {len(m.get('walls', []))} fences, "
                  f"{len(m['changes'])} changes")

    os.makedirs(OUT_DIR, exist_ok=True)
    with open(os.path.join(OUT_DIR, 'fe10Terrain.ts'), 'w', encoding='utf-8') as f:
        f.write("import type { TerrainInfo } from '../maps/fatesTerrain'\nimport type { TerrainCode } from '../maps/terrainCodes'\n\n")
        f.write('/*\n * GENERATED by scripts/build-fe10-maps.py from the terrain table in FE10Data.cms. Do not edit by hand.\n */\n\n')
        f.write("/** Radiant Dawn's movement groups: classes in a group pay the same cost on every terrain. */\n")
        f.write(f'export const FE10_MOVE_CLASSES = {json.dumps([g[0] for g in groups], ensure_ascii=False)} as const\n\n')
        f.write('export const FE10_MOVE_CLASS_EXAMPLES: Record<string, string> = {\n')
        for name, _, ex in groups:
            f.write(f"  {json.dumps(name, ensure_ascii=False)}: {json.dumps(', '.join(ex), ensure_ascii=False)},\n")
        f.write('}\n\n/** Def, Avoid, healing (% of max HP each turn) and movement cost (null = can\'t enter) by terrain code. */\n')
        f.write('export const FE10_TERRAIN: Partial<Record<TerrainCode, TerrainInfo>> = {\n')
        coded = {encode('fe10', letter): info for letter, info in terrain.items()}
        encoded = [look_fixes(plain_as(map_pieces.barriers(map_pieces.stone_crossing(tellius_minimaps.apply(map_pieces.town(
            encode_map('fe10', sandy_map(m)), coded), coded), coded), coded), coded)) for m in maps]
        # A tent drawn whole works as the building it is, named a tent.
        for code in sorted(set().union(*(tents(m) for m in encoded))):
            coded[code] = dict(coded['oe'], name='Tent')
        for code, info in coded.items():
            f.write(f"  {code}: {json.dumps(info, ensure_ascii=False)},\n")
        f.write('}\n')
    with open(os.path.join(OUT_DIR, 'fe10Maps.ts'), 'w', encoding='utf-8') as f:
        f.write("import type { ChapterMap } from '../maps/types'\nimport { FE10_TERRAIN } from './fe10Terrain'\n\n")
        f.write('/*\n * GENERATED by scripts/build-fe10-maps.py from the game\'s own map, placement and script files.\n')
        f.write(' * Do not edit by hand.\n */\n\nconst RAW = [\n')
        for m in encoded:
            f.write('  ' + json.dumps(m, ensure_ascii=False) + ',\n')
        f.write(']\n\nexport const FE10_MAPS: ChapterMap[] = (RAW as unknown as ChapterMap[]).map((m) => ({ ...m, terrain: FE10_TERRAIN }))\n')


if __name__ == '__main__':
    main()
