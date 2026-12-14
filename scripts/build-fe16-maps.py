"""
Builds Three Houses' maps from the game's own files (scripts/fe16_data.py):
  src/data/fe16/fe16Terrain.ts      terrain Prt, Rsl, Avoid, healing and movement costs, from the game's own tables
  src/data/fe16/fe16Maps.ts         each battle's map, units by difficulty and house, reinforcements, objectives
  src/data/fe16/fe16ItemSources.ts  where each weapon turns up on the maps
Run:
    python scripts/build-fe16-maps.py

This first part is White Clouds: the Prologue and Chapters 1 to 11, which every house plays (Chapter 12 is where the routes part).
Formats are in data-raw/fe16/README.md. Coordinates: the grids count rows and columns from 0 at the top left; the app counts from
(1, 1) at the bottom left.
"""
import colorsys
import json
import os
import re
import struct
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fe16_data as D  # noqa: E402
import gba_maps as gm  # noqa: E402
from terrain_codes import encode  # noqa: E402

GROUND = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data-raw', 'fe16-ground.json')
# The colours the game itself shows, where its map was photographed in the emulator (each stage loaded through an auxiliary battle
# pointed at it, the battle camera read from memory with every shot, each tile's lit pixels off the screen, the median per tile and
# per code: data-raw/fe16-emu-fills.json; the user's call, 2026-11-23, as Engage's: the renders aren't the game's look).
EMU_FILLS = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data-raw', 'fe16-emu-fills.json')
# Water the photos give a colour that isn't blue (a river under its bank's shade) keeps the app's blue; the ground units walk and the
# walls kept a step apart (a wall at least 0.1 darker in value than every ground).
EMU_WATER = ('we', 'wl', 'tg')
EMU_GROUNDS, EMU_WALLS = ('ta', 't0', 't1', 'tw', 'ga', 'gb', 'te', 'td', 'tc', 'tb', 'ge', 'gf'), ('wa', 'wb', 'wt', 'wn', 'wx', 'w0', 'w1')


def photo_fills(rows, photo):
    """Each code's colour as the photos show its tiles (rows: the grid's codes from the top; photo: [column, row, r, g, b])."""
    by = {}
    for c, r, *rgb in photo:
        if r < len(rows) and c < len(rows[r]):
            by.setdefault(rows[r][c], []).append(rgb)
    out = {code: '#%02x%02x%02x' % tuple(int(round(v)) for v in np.median(np.array(cs, float), axis=0)) for code, cs in by.items()}
    # Water the photos don't show blue keeps the render's colour (emu_separate would drop it for the app's blue: card 3's lake).
    for code in EMU_WATER:
        if code in out:
            r, g, b = (int(out[code][i:i + 2], 16) for i in (1, 3, 5))
            if b - max(r, g) < 12:
                del out[code]
    return out


def lit_fill(rows, photo, code):
    """A code's colour from its lit tiles alone, the lighter half of them in the photos (Silver Snow 20's paths, half in the shadow of
    its buildings: the user, the stone tiles' colours)."""
    cs = np.array([rgb for c, r, *rgb in photo if r < len(rows) and c < len(rows[r]) and rows[r][c] == code], float)
    if not len(cs):
        return None
    lit = cs[cs.mean(1) >= np.median(cs.mean(1))]
    return '#%02x%02x%02x' % tuple(int(round(v)) for v in np.median(lit, axis=0))


def three_stones(rows, photo, refs):
    """A Floor's tiles (`t1`, rows from the top) parted into its three stones (`STONES`: its slate, grey and tan, each a code and the
    tile the user named): {(c, r): code} for each that changes."""
    col = {(c, r): rgb for c, r, *rgb in photo}
    h = len(rows)
    lum = lambda rgb: 0.299 * rgb[0] + 0.587 * rgb[1] + 0.114 * rgb[2]  # noqa: E731
    warm = lambda rgb: rgb[0] - rgb[2]  # noqa: E731
    (dark, dt), (grey, gt), (tan, tt) = refs
    d, g, t = (col[(x - 1, h - y)] for x, y in (dt, gt, tt))
    darkest, warmest = (lum(d) + (lum(g) + lum(t)) / 2) / 2, (warm(g) + warm(t)) / 2
    out = {}
    for r, row in enumerate(rows):
        for c, code in enumerate(row):
            if code != 't1' or (c, r) not in col:
                continue
            rgb = col[(c, r)]
            new = dark if lum(rgb) < darkest else tan if warm(rgb) > warmest else grey
            if new != code:
                out[c, r] = new
    return out


def _lab(rgb):
    """CIE Lab of an sRGB colour (0-255)."""
    v = np.array(rgb, float) / 255
    v = np.where(v > 0.04045, ((v + 0.055) / 1.055) ** 2.4, v / 12.92)
    x, y, z = (np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]]) @ v) / [0.9505, 1, 1.089]
    f = lambda t: np.cbrt(t) if t > 0.008856 else 7.787 * t + 16 / 116  # noqa: E731
    return 116 * f(y) - 16, 500 * (f(x) - f(y)), 200 * (f(y) - f(z))


def photo_split(rows, photo):
    """Where the photos show a ground kind as two clearly different grounds (the user: a town's stone paths among its dirt, 31's and
    34's), its tiles parted by colour: two groups by k-means on the photo's Lab colour (chroma weighed over lightness), kept only when
    their centres stand 12 apart (Delta E) with 8 chroma between them, at least 8 tiles each, most tiles of each beside another of
    their group. The greyer group is the plain's paving (`gb`), where near-neutral. {(c, r): code} for the tiles that change (rows
    from the top)."""
    col = {(c, r): rgb for c, r, *rgb in photo}
    out = {}
    # A Floor is stone and never dirt or grass, Grassland never paving (the user, 2026-11-25: 21-am's, 31-cf's palace and 34-cf's paths
    # came out dirt, 35-cf's grass outside its walls stone): only the Plain is parted here, and a Floor's stone paths by its own table
    # (`LIGHT_PATHS`).
    for code in ('ta',):
        tiles = [(c, r) for r in range(len(rows)) for c in range(len(rows[r])) if rows[r][c] == code and (c, r) in col]
        if len(tiles) < 16:
            continue
        lab = np.array([_lab(col[t]) for t in tiles])
        feat = np.c_[lab[:, 0] * 0.5, lab[:, 1], lab[:, 2]]
        cen = feat[[np.argmin(np.hypot(lab[:, 1], lab[:, 2])), np.argmax(np.hypot(lab[:, 1], lab[:, 2]))]].copy()
        for _ in range(20):
            lbl = np.argmin(((feat[:, None, :] - cen[None]) ** 2).sum(2), 1)
            if min((lbl == 0).sum(), (lbl == 1).sum()) == 0:
                break
            cen = np.array([feat[lbl == k].mean(0) for k in (0, 1)])
        if min((lbl == 0).sum(), (lbl == 1).sum()) < 8:
            continue
        mean_lab = [lab[lbl == k].mean(0) for k in (0, 1)]
        chroma = [float(np.hypot(m[1], m[2])) for m in mean_lab]
        if float(np.linalg.norm(mean_lab[0] - mean_lab[1])) < 12 or abs(chroma[0] - chroma[1]) < 8:
            continue
        group = {t: int(k) for t, k in zip(tiles, lbl)}
        coherent = all(np.mean([any(group.get((c + dc, r + dr)) == k for dc, dr in ((1, 0), (-1, 0), (0, 1), (0, -1)))
                                for (c, r), g in group.items() if g == k]) >= 0.6 for k in (0, 1))
        if not coherent:
            continue
        grey = int(np.argmin(chroma))
        # The greyer group is paving only when near-neutral (dull grass isn't stone: the mock battle's).
        changes = {} if chroma[grey] > 12 else {grey: 'gb'}
        for t, k in group.items():
            if changes.get(k):
                out[t] = changes[k]
    return out


def photo_dirt(rows, photo):
    """(x, y) of the grass and plain tiles the photos show as dirt: on a kind whose colour there reads green, a tile 25 degrees of hue
    or more toward yellow-brown (hue 15-55, saturation 0.15 or more), beside another such tile."""
    col = {(c, r): rgb for c, r, *rgb in photo}
    cand = set()
    for code in ('t0', 'ta'):
        tiles = [(c, r) for r in range(len(rows)) for c in range(len(rows[r])) if rows[r][c] == code and (c, r) in col]
        if len(tiles) < 6:
            continue
        hsv = {t: colorsys.rgb_to_hsv(*(v / 255 for v in col[t])) for t in tiles}
        mid = float(np.median([hsv[t][0] for t in tiles])) * 360
        if not 60 <= mid <= 170:
            continue
        for t in tiles:
            h, s, _ = hsv[t]
            if 15 <= h * 360 <= 55 and h * 360 <= mid - 25 and s >= 0.15:
                cand.add(t)
    keep = [(c, r) for c, r in cand if any((c + dc, r + dr) in cand for dc, dr in ((1, 0), (-1, 0), (0, 1), (0, -1)))]
    return [(c + 1, len(rows) - r) for c, r in keep]


def country_dirt(rows, top):
    """(x, y) of the open country's Plain tiles (`COUNTRY_PLAIN`) its top-down colours show as its dirt paths: where its grass and dirt
    both read one dry olive, a tile 8 or more lighter (L*) than the Plain's median, beside another such tile."""
    col = {(c, r): rgb[:3] for c, r, *rgb in top}
    tiles = [(c, r) for r in range(len(rows)) for c in range(len(rows[r])) if rows[r][c] == 'ta' and (c, r) in col]
    if len(tiles) < 16:
        return []
    light = {t: _lab(col[t])[0] for t in tiles}
    mid = float(np.median(list(light.values())))
    cand = {t for t, v in light.items() if v >= mid + 8}
    keep = [(c, r) for c, r in cand if any((c + dc, r + dr) in cand for dc, dr in ((1, 0), (-1, 0), (0, 1), (0, -1)))]
    return [(c + 1, len(rows) - r) for c, r in keep]


def emu_separate(fills, present=None):
    """`present`: the codes on the map (a colour kept for a code no tile has, from the render, must not set the walls' step)."""
    def rgb(c):
        return [int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)]

    def hexc(r, g, b):
        return '#%02x%02x%02x' % tuple(round(max(0, min(1, v)) * 255) for v in (r, g, b))
    for c in EMU_WATER:
        if c in fills:
            r, g, b = (int(fills[c][i:i + 2], 16) for i in (1, 3, 5))
            if b - max(r, g) < 12:   # whole numbers: 12/255 in floats dropped a river exactly 12 bluer (card 3's)
                del fills[c]
    grounds = [c for c in EMU_GROUNDS if c in fills and (present is None or c in present)]
    if not grounds:
        return
    low = min(colorsys.rgb_to_hsv(*rgb(fills[c]))[2] for c in grounds)
    for c in EMU_WALLS:
        if c in fills and (present is None or c in present):
            h, sat, v = colorsys.rgb_to_hsv(*rgb(fills[c]))
            if v > low - 0.1:
                fills[c] = hexc(*colorsys.hsv_to_rgb(h, sat, max(0, low - 0.1)))
# The user's notes on every map, 2026-11-25 (the second round). Each tile's colour in the photos' top-down mosaics (scratchpad emu/
# mosaics: every shot laid flat onto the field, 24 pixels a tile): the median of its middle, and the same half a tile north, where a
# roof over a building shows (the tilted battle camera draws a tall building that much further up the screen): [column, row from the
# top, r, g, b, r, g, b] by battle map.
EMU_TOP = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data-raw', 'fe16-emu-top.json')
# Breakable walls (fixed_stagedata.bin's +8, their HP: two kinds of Wall, 20 HP each): drawn as the walls round them with the crack of
# a wall you break over them (the user: one breakable overlay over the tile it is), previewed broken as the kind the grid gives them
# after (the tile's second byte).
BREAKABLE = (38, 95)
# Kinds a map draws in ruins rather than standing (the user: Verdant Wind 29's broken stones among its marsh), by battle map: the codes
# drawn so.
RUIN_STAGES = {21: ('wt',)}
# Maps whose houses are in ruins, drawn whole over their boxes as the roofs are (the user, 2026-11-26): 'caved', standing with each
# roof caved in, its rafters showing (decor 'ruin-<paint>': Crimson Flower 37's, "the houses are standing but all are in ruins", "a
# ruined house structure for them"); 'roofless', destroyed, the ring of their walls round the fallen roof's heaps (decor 'shell': the
# Chapel Ruins', Chapter 9's, "the ruins are also destroyed houses", as its photos show them).
RUINED_HOUSES = {25: 'caved', 9: 'roofless'}
# A map's roofs where the photos show no clear colour: its slate, else grey stone (the user: roofs as Fates' are, so the buildings
# stand out from the ground).
ROOF_DEFAULT = {13: 'slate', 26: 'slate'}
# A map whose roofs are all one, whatever the photos read: Verdant Wind 29's wooden palisade, Crimson Flower 31's and 34's red tiles,
# 32's grey slate and 35's brown (the user's third look: the other colours were the walls and grass the photos sampled), 37's ruined
# houses slate (the fires in its photos redden a few).
ROOF_PAINT = {21: 'brown', 12: 'red', 14: 'red', 16: 'grey', 23: 'brown', 25: 'slate'}
# Where the game's Plain is a town's paving (the user: Crimson Flower 31's road and paths, Silver Snow 22's, a63's and a64's city
# streets, a83's castle cobbles): its paving; 'grass', with its lawns (a64's (8, 9) and (7, 7)); ('road', x0, x1), its grey road
# those columns and the rest its tan stone paths (31's: the user, '(12, 6) to (14, 1) should be stone ... the path is a tan stone
# one'). Where it's the open country's (a62: grass and dirt only): grass, and the photos' dirt.
PAVED_PLAIN = {12: ('road', 12, 14), 18: 'one', 32: 'one', 33: 'grass', 35: 'one'}
COUNTRY_PLAIN = {36}
# Grass the photos show brown under a sunset (Crimson Flower 34: the user, the grass missing) drawn as grass, its hue turned green.
GREEN_GRASS = {14, 33, 36}
# Floor its grey stone paths cross (the user's third look: its courtyards tan, its paths grey-blue, in shade too): in the top-down
# colours, a Floor tile this light (L*) and this neutral (b* at most) is the path, `ge` with the Floor's numbers.
LIGHT_PATHS = {}
# A Floor of three stones, each tile the one its photo colour is nearest, by the tiles the user named as each (Silver Snow 20, the
# user's fourth look: (18, 20), (15, 20) and (16, 29) are its three main stones): dark slate `ge`, cool grey `gf` and warm tan `t1`,
# all with the Floor's numbers. A tile darker than halfway from the slate to the light stones is slate, else the warmer of the two
# (its red over its blue) halfway between them tan; shade darkens the light stones but leaves their warmth.
STONES = {17: (('ge', (18, 20)), ('gf', (15, 20)), ('t1', (16, 29)))}
# A Floor drawn as one stone after all, the one at the tile the user named (Silver Snow 20's stage, the user's fifth look, 2026-11-27:
# 'its not able to really pick it out well it seems, lets have it just keep it simple with (23, 18) this tile for all the ground tiles'):
# its stones sorted as STONES has them for that stone's colour, then every one of them drawn in it.
ONE_STONE = {17: (23, 18)}
# Fences drawn as wooden ones, bold as Radiant Dawn's (Protecting Garreg Mach's, on every route: the user, 2026-11-27, 'all the
# partition tiles are wood fence tiles like in fe 10 3-3').
WOOD_FENCES = {'fe16-14-ss', 'fe16-14-am', 'fe16-14-vw', 'fe16-34-cf'}
# Bridges and floors drawn as boards (`gi`, their own numbers): Verdant Wind 29's wooden platform (the user: a wood structure, no
# railings), Chapter 7's wooden stage that burns (the game's Floor that turns to fire: the user, the structure is wood).
BOARDS = {21: (10,), 7: (79,)}
# Stairs going up where a map draws the rest of its lone stairs going down (Silver Snow 24: the user).
STAIRS_UP = {'fe16-24-ss': [(13, 27), (13, 28), (5, 21), (21, 21)]}
# Tiles drawn as what the user saw there, their numbers kept (a77: (5, 17) a grave among the ruins, (15, 16) a stone, (12, 12) to
# (13, 13) one stone outcrop; Chapter 5's impassable (9, 14) and (13, 14) candlesticks).
TILE_DECOR = {29: {(5, 17): 'grave', (12, 12): 'outcrop', (13, 12): 'outcrop', (13, 13): 'outcrop', (15, 16): 'stones'},
              5: {(9, 14): 'candle', (13, 14): 'candle'}}
# Icons that stand on the ground round them: a photo's colour there is the HUD's or the icon's, not the ground's (the user: Chapter 2's
# chest on purple, a64's yellow strongholds, a82's fort).
ICON_ON_GROUND = ('oa', 'bb', 'ov', 'ox')
# Maps whose floors and walls the viewer's dark lift draws too close (the user: Chapters 5 and 6, Silver Snow 13, Crimson Flower 37;
# Chapters 4 and 11 the same), by battle map: every ground kept a clear step over the walls as drawn, and no wall the void (Shambhala's
# walls and odd items: the user, in the game, 2026-11-27, "the voids in lines are walls", "the odd items on the map are basically
# walls").
APART = {4, 5, 6, 11, 13, 20, 25}
# The user's third look (2026-11-26). Plain within these boxes (x0, x1, y0, y1) the stone the photos show, its paving `gb` with the
# Plain's numbers (Chapter 10's altar platform: the user, stone but for its pillars).
STONE_BOXES = {10: [(7, 13, 16, 20)]}
# A dirt path too dark at night to sort by colour, traced by eye on the photos (Chapter 3's: the user, more of the path through
# (15, 10)): by row, the columns it crosses, its grass and plain drawn as dirt.
DIRT_PATHS = {3: {13: (6, 10), 12: (7, 12), 11: (10, 13), 10: (12, 15), 9: (14, 17), 8: (16, 19), 7: (18, 21), 6: (20, 23),
                  5: (21, 24), 4: (23, 25)}}
# Its water one colour, the light all that changes, and its ground a clear step over it (Crimson Flower 36: the user, water and floor
# blended).
ONE_WATER = {24}
# Altars that are candle stands (Chapter 4's, lit in the photos: the user, candlesticks); one right over a pillar is that pillar's top.
ALTAR_CANDLES = {4}
# Ground the user set by hand: a82's lone Plain at (11, 20) the dirt round it (the user: not a stone tile).
GROUND_FIXES = {34: {(11, 20): 'ga'}}
# Icons set on the ground round them tile by tile: a fire orb, a ballista and stairs, whose colour in the photos is the HUD's or a
# carpet's (Silver Snow 24's, the user: their background).
STAND_ON_GROUND = ('og', 'of', 'tc')


def top_colours(top):
    """{(column, row): (rgb, north rgb)} from a stage's top-down colours."""
    return {(c, r): (rgb[:3], rgb[3:]) for c, r, *rgb in top}


def rectangles(tiles, cap=4):
    """A block of tiles parted into the rectangles its roofs cover: the largest that fits first, each at most `cap` tiles either way
    (a long row of houses several roofs). [(column, row, width, height)], rows from the top."""
    left, out = set(tiles), []
    while left:
        best = None
        for c, r in sorted(left, key=lambda t: (t[1], t[0])):
            w = 0
            while (c + w, r) in left:
                w += 1
            h = 0
            while True:
                ww = 0
                while ww < w and (c + ww, r + h) in left:
                    ww += 1
                if not ww:
                    break
                w, h = ww, h + 1
                if best is None or w * h > best[0]:
                    best = (w * h, c, r, w, h)
        _, c, r, w, h = best
        for dc in range(w):
            for dr in range(h):
                left.discard((c + dc, r + dr))
        # A rectangle wider or taller than `cap`: parted into near-equal roofs.
        nx, ny = -(-w // cap), -(-h // cap)
        xs = [c + w * i // nx for i in range(nx + 1)]
        ys = [r + h * j // ny for j in range(ny + 1)]
        out += [(xs[i], ys[j], xs[i + 1] - xs[i], ys[j + 1] - ys[j]) for i in range(nx) for j in range(ny)]
    return out


def roof_paint(rgbs, default):
    """A roof's paint by its colour in the photos: red tiles, tan or brown, green copper, slate; grey (or the map's own) where the
    photos show no clear colour."""
    md = np.median(np.array(rgbs, float), axis=0)
    h, l, s = colorsys.rgb_to_hls(*(md / 255))
    h *= 360
    if s < 0.12:
        return default
    if h >= 345 or h < 30:
        return 'red'
    if h < 62:
        return 'tan' if l >= 0.40 else 'brown'
    if h < 170:
        return 'green'
    if h < 260:
        return 'slate'
    return default


def plain_looks(rows, top, how):
    """{(c, r): code} for a paved map's Plain tiles (`PAVED_PLAIN`): its paving `gb`; on 'grass' a tile its top-down colours show
    yellow-green (b* 14 or more: a64's lawns among its grey cobbles) grass, `gg`; on ('road', x0, x1) its road those columns, the rest
    its tan stone paths, `gf`."""
    col = {(c, r): rgb[:3] for c, r, *rgb in top}
    out = {}
    for r in range(len(rows)):
        for c in range(len(rows[r])):
            if rows[r][c] not in ('ta', 'ga', 'gb'):
                continue
            out[(c, r)] = 'gb'
            if how == 'grass' and (c, r) in col and _lab(col[(c, r)])[2] >= 14:
                out[(c, r)] = 'gg'
            if isinstance(how, tuple) and not how[1] <= c + 1 <= how[2]:
                out[(c, r)] = 'gf'
    return out


def greener(hexc):
    """Grass the photos show brown (a sunset's light) as grass: its hue turned to a dry green, its lightness kept."""
    r, g, b = (int(hexc[i:i + 2], 16) / 255 for i in (1, 3, 5))
    h, l, s = colorsys.rgb_to_hls(r, g, b)
    if 55 <= h * 360 <= 170 and s >= 0.15:
        return hexc
    return '#%02x%02x%02x' % tuple(round(v * 255) for v in colorsys.hls_to_rgb(72 / 360, l, max(s, 0.28)))


def woody(hexc):
    """Boards the photos show weathered grey as wood (the user: Chapter 7's stage is wood, not stone): a wood's brown, its lightness kept
    under a light plank's."""
    r, g, b = (int(hexc[i:i + 2], 16) / 255 for i in (1, 3, 5))
    _, l, s = colorsys.rgb_to_hls(r, g, b)
    return '#%02x%02x%02x' % tuple(round(v * 255) for v in colorsys.hls_to_rgb(28 / 360, min(l, 0.5), max(s, 0.32)))


def apart(fills, present, below=None):
    """Every ground a clear step (0.1) over the walls as the viewer draws them (colours under 0.3 lightness lifted into 0.22-0.3:
    src/logic/mapFills.ts), and no wall the void (under 0.06: drawn black). `below`: the codes kept under the ground instead of the
    walls (a map's water, `one_water`)."""
    def hls(c):
        return colorsys.rgb_to_hls(*(int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)))

    def hexc(h, l, s):
        return '#%02x%02x%02x' % tuple(round(v * 255) for v in colorsys.hls_to_rgb(h, l, s))

    def drawn(l):
        return 0.22 + l * (0.08 / 0.3) if l < 0.3 else l
    walls = [c for c in (below or EMU_WALLS + ('w7',)) if c in fills and c in present]
    for c in walls:
        h, l, s = hls(fills[c])
        if l < 0.07:
            fills[c] = hexc(h, 0.07, s)
    if not walls:
        return
    top = max(drawn(hls(fills[c])[1]) for c in walls)
    for c in EMU_GROUNDS + ('ge', 'gf', 'gg', 'gi', 'b9', 'bo', 'bq'):
        if c in fills and c in present:
            h, l, s = hls(fills[c])
            if drawn(l) < top + 0.1:
                # Its chroma kept, not its saturation (a lighter colour at one saturation turns neon).
                to = top + 0.1
                fills[c] = hexc(h, to, min(1, s * (1 - abs(2 * l - 1)) / (1 - abs(2 * to - 1))))


def one_water(fills, rows, photo):
    """Every water kind on the map one colour, the median of all its water tiles in the photos (the app's blue where that isn't blue),
    and every ground a clear step over it as drawn (`apart`)."""
    col = {(c, r): rgb for c, r, *rgb in photo}
    tiles = [col[(c, r)] for r in range(len(rows)) for c in range(len(rows[r])) if rows[r][c] in EMU_WATER and (c, r) in col]
    present = {code for row in rows for code in row}
    if not tiles:
        return
    r, g, b = (int(round(v)) for v in np.median(np.array(tiles, float), axis=0))
    for c in EMU_WATER:
        fills.pop(c, None)
        if c in present and b - max(r, g) >= 12:
            fills[c] = '#%02x%02x%02x' % (r, g, b)
    apart(fills, present, below=tuple(c for c in EMU_WATER if c in fills))


# The houses its stages show razed, a ruin's walls (x0, y0, x1, y1 in map tiles): the Prologue's at (11, 13), the user's call.
RUINED = {'fe16-0': [(11, 13, 12, 14)]}

GAME, TITLE, SCRIPT = 'fe16', 'Three Houses', 'build-fe16-maps.py'
DIFFS = ['Normal', 'Hard', 'Maddening']
# The houses, their unit table in a battle's .bai and the routes its scripts test for them (Route 0 Silver Snow and 3 Crimson Flower
# are both the Black Eagles' until the end of Chapter 11, 1 Azure Moon the Blue Lions', 2 Verdant Wind the Golden Deer's).
HOUSES = [('be', 'Black Eagles', 0, (0, 3)), ('bl', 'Blue Lions', 1, (1,)), ('gd', 'Golden Deer', 2, (2,))]
STORY = list(range(12))
# The routes from Chapter 12 (fixed_flow.bin: each chapter's battle per route), in the same form: Crimson Flower and Silver Snow are
# the Black Eagles' (their unit table), Azure Moon the Blue Lions', Verdant Wind the Golden Deer's. Each route's leader fights beside
# Byleth (Silver Snow has none: Edelgard is the foe).
ROUTES = [('cf', 'Crimson Flower', 0, (D.CRIMSON_FLOWER,)), ('ss', 'Silver Snow', 0, (D.SILVER_SNOW,)),
          ('am', 'Azure Moon', 1, (D.AZURE_MOON,)), ('vw', 'Verdant Wind', 2, (D.VERDANT_WIND,))]
ROUTE_LORD = {'cf': 2, 'ss': None, 'am': 3, 'vw': 4, 'cs': None}
# Cindered Shadows (the DLC's side story: fixed_flow.bin section 5), its own route (the user's call), played on Normal and Hard; the
# scripts number it route 4, and none of its battles tests a route.
CINDERED = ('cs', 'Cindered Shadows', 0, (4,))
CS_DIFFS = DIFFS[:2]
# Who is in your army on each route from Chapter 12 (persons): the house's students, as Part II's scripts test them ('is recruited'),
# but for Silver Snow's Edelgard and Hubert, who leave the Black Eagles, and those who join on their own (`STORY_JOINS`): Flayn on every
# route but Crimson Flower, Seteth with her, Catherine, Cyril and Shamir on Silver Snow, Gilbert on Azure Moon. A student recruited from
# another house is an addition the maps show as a stand-in or a joiner 'if recruited'.
ROUTE_ARMY = {'cf': (2, 5, 6, 7, 8, 9, 10, 11), 'ss': (6, 7, 8, 9, 10, 11, 26, 27, 32, 33, 34),
              'am': (3, 12, 13, 14, 15, 16, 17, 18, 26, 27, 30), 'vw': (4, 19, 20, 21, 22, 23, 24, 25, 26, 27)}
PART_TWO = 12            # the first chapter whose battle the routes choose (fixed_flow.bin)
# The first chapter of Part II: the chapter change (0x3d8980) sets the Part II flag (+0x2449f of the game state, which the paralogue
# check 0x3f10c0 reads) for a scenario with bit 6 at +0x24, Chapter 13's on every route, and runs the time skip (0x3d91b0) as it does.
TIME_SKIP = 13
# Who joins your army without a recruit talk, read in the program (0x3d7720, run as each scenario ends): Flayn after scenario 6 in
# every house; after scenario 11, on Silver Snow (route 0) Catherine, Cyril, Shamir and Seteth, on Azure Moon and Verdant Wind (1 and 2)
# Seteth if Flayn is in your army, on Crimson Flower none; Gilbert at Azure Moon's time skip (0x3d91b0). {person: (the first chapter
# whose battle they're in, the routes they're in from Chapter 12)}: in White Clouds every house whose route is one of those.
STORY_JOINS = {27: (7, ('ss', 'am', 'vw')), 26: (PART_TWO, ('ss', 'am', 'vw')), 32: (PART_TWO, ('ss',)), 33: (PART_TWO, ('ss',)),
               34: (PART_TWO, ('ss',)), 30: (TIME_SKIP, ('am',))}
# Who leaves your army at the time skip (0x3d91b0), recruited from another house and alive: Ashe on Silver Snow and Verdant Wind, Lorenz
# on Silver Snow and Azure Moon (only the 'has joined' bit stays: Part II's battles test him 'recruited before the timeskip', not 'is
# recruited'); each fights you in Part II, Ashe in Ambush at Ailell and Lorenz in The Great Bridge Coup, where defeating him offers
# Persuade or Kill (PersuadeKill: text table 0 #483-485), and persuaded he rejoins. Crimson Flower keeps both.
LEFT_AT_TIMESKIP = {'ss': (14, 19), 'am': (19,), 'vw': (14,)}
# A unit of your route who leaves your army as Part II begins and may be lost for good there (0x3d7720, as scenario 12 ends): Dedue on
# Azure Moon is only away if War for the Weak (scenario 43) was cleared in Part I, and lost otherwise; The Great Bridge Coup brings him
# back on turn 2 unless he was lost (its events 49 and 50). {(route, person): (what keeps him, the chapter whose battle brings him back)}
LOST_UNLESS = {('am', 12): ('War for the Weak was cleared in Part I', 16)}
# The scenario byte with each route's lose condition (D.scenario: +41 the Black Eagles' and Silver Snow's, +42 Azure Moon's, +43
# Verdant Wind's, +44 Crimson Flower's).
DEFEAT_FIELD = {D.SILVER_SNOW: 41, D.AZURE_MOON: 42, D.VERDANT_WIND: 43, D.CRIMSON_FLOWER: 44, 4: 41}
# The teams a phase belongs to (StartOfTeamPhase2's argument, bsic's Team): yours, the foe's, the green army's, the third army's.
TEAM_PHASE = {0: 'your phase', 1: 'the enemy phase', 2: "the allied army's phase", 3: "the third army's phase"}
# Battles each house plays as its own: the mock battles (each house's unit table), the Rite of Rebirth (the Blue Lions' copy of one
# opening event places two more Myrmidons on Hard and Maddening) and the Holy Tomb (on the Black Eagles' route Edelgard is the foe's
# commander and no leader fights for you). In every other White Clouds battle the houses differ only in which leader fights beside
# Byleth, on the same tile (`shared_check`).
PER_HOUSE = (1, 4, 7, 11)
LORDS = {2: 'Edelgard', 3: 'Dimitri', 4: 'Claude'}
LEADER = 'Your house leader (Edelgard, Dimitri or Claude)'
# Each house's students, who join it at Chapter 1 (persons): the lord first. Byleth and the three lords fight from the Prologue.
STUDENTS = {
    'be': [2, 5, 6, 7, 8, 9, 10, 11], 'bl': [3, 12, 13, 14, 15, 16, 17, 18], 'gd': [4, 19, 20, 21, 22, 23, 24, 25],
}
PROLOGUE_ARMY = [0, 2, 3, 4]
# The faculty and knights the monastery's script lets you recruit (file 360's RecruitTalk events, `recruit_talks`), each from the first
# chapter its route and chapter checks let a house have them (`can_have`): Shamir from 5, Hanneman and Manuela from 8 and Alois from 11 in
# every house; Catherine from 4 and Cyril from 5 for the Blue Lions and the Golden Deer only, on the Black Eagles' side only on Silver
# Snow from Chapter 12 (where both join on their own), never on Crimson Flower.
RECRUITS = (32, 34, 33, 28, 29, 31)
# The Expansion Pass's recruits, by the monastery chapter their talk opens: the Ashen Wolves (Yuri, Balthus, Constance, Hapi) in the Abyss
# from Chapter 2 (the update's LO11_01: no chapter condition, the Abyss open from Chapter 2), Anna from Chapter 3 (LO11_00's event 3).
PASS_RECRUITS = {1040: 2, 1041: 2, 1042: 2, 1043: 2, 1046: 3}
PLAYER_SLOT = 299        # the person a slot you fill holds ("Player")
NO_ARMY = 4              # a unit record's army byte: 0 yours, 1 the foe, 2 green, 3 a third army, 4 none (never on the map)
# A unit record's rank (+33) of 4, 5 or 6 isn't a unit but a reinforcement point: from the turn it's placed, a copy of the record comes in
# every turn, every other turn or every third turn, until the script takes the point off the map. Read from the data against Fire
# Emblem Wiki: Chapter 8's two rank-6 Commoners come 'every third turn starting turn 1' (the wiki's 14 villagers at the start, not 16),
# Legend of the Lake's rank-6 groups, placed on turns 2, 3 and 4, repeat every third turn, Insurmountable's rank-5 Wyvern Riders (Normal)
# come on odd-numbered turns and its rank-4 ones (Hard) every turn, and Protecting Garreg Mach's two rank-5 Falcon Knights on odd turns.
# The loader gives them no level change (only ranks 1-3 have one).
POINT_EVERY = {4: 1, 5: 2, 6: 3}
NAMED_BELOW = 100        # persons 0-99 are people; 100 on are the generic soldiers, villagers and beasts
DLC_PEOPLE = 1000        # from 1000, the DLC's people (the Ashen Wolves, Aelfric, Jeritza, Anna)
# How many person records show each name (+18, a person number): a commander or sub-commander whose name only its own record shows is
# someone (the DLC paralogues' Myson, Baron Ochs, Duke Gerth; Cindered Shadows' Marcelle and Simone; Shambhala's Chilon), where a
# soldier's one record can carry an army's name for many ('Phantom Soldier').
NAME_SHARED = {}
for _r in D.persons():
    _n = struct.unpack_from('<H', _r, 18)[0]
    NAME_SHARED[_n] = NAME_SHARED.get(_n, 0) + 1


EMPTIED = -1   # Battle.granted: a start event's RemoveInventory, which empties the unit's items before what it's given


def is_person(u):
    """Whether a unit record's person is someone of their own, named on the map, rather than a generic unit named by its class."""
    p = u['person']
    if p is None:
        return False
    if p < NAMED_BELOW or p >= DLC_PEOPLE:
        return True
    # A commander or sub-commander (ranks 0-2); the rest (3) and the reinforcement points (4-6) are soldiers.
    return u['rank'] in (0, 1, 2) and p != PLAYER_SLOT and NAME_SHARED.get(struct.unpack_from('<H', D.persons()[p], 18)[0], 0) == 1
# The actions that place a unit (README, 'Spawns'): SpawnUnit130 where its record stands; SpawnUnit from a tile to its record's;
# SpawnSpooky (620: the record, x, y, facing, a flag) on the action's own tile, never the record's. The script interpreter (`0x5480c0`,
# codes 530-860 through the jump table at `0xd17610`) hands SpawnSpooky to `0x54cdf0`: its first step passes the action's x and y to
# `0xa6940`, which keeps them where the unit can stand there and otherwise takes the nearest tile it can (squares of widening radius),
# and moves the unit there (`0x952e0`, `0x9b2c0`), turned to the facing (0 keeps its own); the next shows it (`0xa75a0`) with an effect
# and a sound. A tile outside the playable area places no one.
SPAWNS = ('SpawnUnit', 'SpawnUnit130', 'SpawnSpooky')
# Events at the start of the battle: the map's load (10000, 10001), the battle's start (11500, 12000), their group heads (1999, 9999,
# 11499, 11999) and the checks after each action (2000), which the start's conditions also hold for.
START_TRIGGERS = {1999, 2000, 9999, 10000, 10001, 11499, 11500, 11999, 12000}
LOAD_TRIGGERS = START_TRIGGERS - {1999, 2000}   # those that run only as the battle starts
PHASE = {13000: 'your phase', 14000: 'the enemy phase'}
START_LEAVES = {'IsStartOfMap', 'IsStartOfBattle', 'StartOfBattleMaybe'}
# Event flags the White Clouds battles test, and what sets them: 61 is set in the monastery's Blue Sea Moon script (file 342) when
# the house's story step "The Goddess's Rite of Rebirth" (quests 42-44: text 14943 + quest) is marked 4.
FLAGS = {61: "\"The Goddess's Rite of Rebirth\" ended a certain way (event flag 61)",
         # Set by The Face Beneath's script (scenario 47) when Caspar (its record 2: DidBattle) fights the Death Knight and he falls
         # (TeamDidBattleAndDefeat: its events 43 and 53; 0 when he falls otherwise): the Enbarr Infiltration's Death Knight carries a
         # Brave Lance instead of the Scythe of Sariel, which The Face Beneath's closing scene gives (Fire Emblem Wiki: 'if Caspar
         # defeats the Death Knight').
         71: 'Caspar defeated the Death Knight in "The Face Beneath" (event flag 71)',
         # Set by The Face Beneath's script (its event 48) when the battle is won.
         62: 'you cleared "The Face Beneath" (event flag 62)'}

# Terrain kind (fixed_stagedata.bin) -> builder letter (terrain_codes.py's 'fe16'), by how the game treats each: its stats and cost
# category. No unit enters category 0; only fliers cross category 1 (drawn by look); 2 and 12 cost everyone 1; 10 is a floor that costs
# some monsters 3.
LETTER = {
    0: '#', 1: '.', 2: '.', 3: 'f', 6: 'w', 8: 'R', 9: 'C', 10: 'b', 12: 'O', 13: 'C', 14: 'l', 15: 'S', 16: 'C', 17: 'd', 19: 'r',
    20: '#', 24: 'D', 25: 'T', 34: '#', 37: 'C', 38: 'W', 40: 'H', 41: '#', 42: 'C', 43: 'z', 44: '#', 45: '#', 46: 'c', 47: '#',
    51: 'V', 52: 'o', 56: 'm', 57: 'q', 58: 'A', 59: 'P', 60: 'L', 63: '#', 65: 'C', 68: '#', 69: 'O', 77: 'x', 78: 'Q', 79: '.',
    87: 'C', 91: 'O', 93: '#', 95: 'W', 102: 'C', 106: 'e',
    # Part II and the side battles: desert and beach (Prt -2, Avoid -20, slow going), sea, lake and pond, a channel, lava, a
    # stronghold, the throne, a ship's deck (walkable) and hull, the ruins, churches and the opera hall only fliers cross, a swamp,
    # floor traps and craters that hurt, the fire orbs and onagers units fire, a shoal, a raised bridge, and what no unit enters
    # (statues, gates, masts, the Viskam's tiles).
    5: 's', 73: 's', 11: 'a', 71: 'a', 83: 'a', 86: 'w', 18: 'J', 21: 'M', 22: 'F', 28: 'Z', 35: 't', 48: 'b', 49: 'C', 74: 'C',
    84: 'C', 85: 'C', 50: 'X', 54: 'K', 55: 'K', 61: 'G', 67: 'U', 70: 'h', 72: 'Y', 64: '#', 66: '#', 75: '#', 89: '#', 98: '#',
    99: '#', 100: '#', 101: '#',
    # Cindered Shadows: a floor, a cavity only fliers cross, the Abyss's gate (a door), magic seals and statues no unit enters.
    27: 'O', 29: 'x', 107: 'd', 108: '#', 109: '#', 110: '#', 111: '#', 112: '#', 113: '#',
}
# The game names every kind of tile, and its walls, ramparts, houses and the rest play alike (only fliers cross them, or no one
# enters), so the letters above merge them; each is drawn as the thing it is (the user, 2026-11-25: on the open maps most 'cliffs'
# were walls and houses, and the floors grass or stone): kind -> (code, name), the code a look, the name one for all its kinds.
KIND_LOOK = {
    # only fliers cross
    9: ('wb', 'Cliff / mountain'), 37: ('wb', 'Cliff / mountain'),
    13: ('wx', 'Wall / rampart'), 16: ('wx', 'Wall / rampart'), 87: ('wx', 'Wall / rampart'), 102: ('wx', 'Wall / rampart'),
    42: ('w7', 'Building'), 65: ('w7', 'Building'), 84: ('w7', 'Building'), 85: ('w7', 'Building'),
    74: ('w1', 'Ruins'), 49: ('w9', 'Ship'),
    # no one enters
    41: ('w0', 'Tower'), 68: ('wg', 'Iron fence'),
    # the ground: Grassland grass, the Floor that plays as a plain the floor's stone, the Plain as its colour reads (`ta`)
    1: ('t0', 'Grassland'), 79: ('t1', 'Floor'),
}
# What stands on a wall's tile, drawn over it (`decor`): pillars, altars, coffins, a statue, a windmill, a gate. The Altar fliers
# cross is pillars (the user, Chapter 10's: the altar locations are pillars); the graves round the Holy Tomb are its dais's stone (the
# user, Chapter 11's), no icon.
KIND_DECOR = {34: 'pillar', 102: 'pillar', 63: 'altar', 87: 'pillar', 47: 'altar', 45: 'sarcophagus', 75: 'statue',
              93: 'windmill', 89: 'door'}
# Each tile's colour in the photos (h3colours.py in the emulator work: every tile's lit pixels across the shots, the median; by battle
# map, [column, row from the top, r, g, b]): each code's colour is the median of its own tiles (the user: the photos' grass, stone and
# walls, not one colour for all the ground).
EMU_TILES = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data-raw', 'fe16-emu-tiles.json')
LETTER_NAME = {
    '.': 'Plain', 'O': 'Floor', 'b': 'Bridge', 'S': 'Stairs', 'e': 'Wasteland', 'f': 'Forest', 'D': 'Thicket', 'T': 'Thicket',
    'A': 'Floor (Avo +40)', 'q': 'Cover', 'm': 'Wardwood', 'H': 'Healing tile +', 'J': 'Healing tile', 'P': 'Prayer stone', 'o': 'Burning floor',
    'w': 'River / channel', 'R': 'Rock', 'C': 'Cliff / mountain / wall / building', 'z': 'Valley', 'l': 'Fence', 'r': 'Rubble', 'x': 'Trench',
    '#': 'Wall', 'Q': 'Crest Stone', 'd': 'Door', 'c': 'Chest', 'L': 'Ballista', 'V': 'Lever', 'W': 'Breakable wall',
    's': 'Desert / beach', 'a': 'Sea / lake', 'M': 'Lava', 'F': 'Stronghold', 'Z': 'Swamp', 't': 'Throne', 'X': 'Floor trap',
    'K': 'Crater', 'G': 'Fire Orb', 'U': 'Onager', 'h': 'Shoal', 'Y': 'Raised bridge',
}
TERRAIN = D.terrain()
COSTS = D.move_costs()
CLASSES = D.classes()
DEFAULTS = D.default_weapons()
MONSTER_WEAPON = [r[4] | r[5] << 8 for r in D.table(D.CLASSDATA, 4)]   # by the class's byte +73 (fixed_classdata.bin section 4)
TIER_BONUS = [0, 1, 5, 8, 10, 10, 10]   # 0x1aa9168-0x1aa9198: level added for the default weapon, by the class tier (+69)
STEEL_FROM, SILVER_FROM = 19, 31        # 0x1a271a8, 0x1a271ac


def move_groups():
    """Movement types whose cost rows are the same, named after the classes that move that way."""
    by_row = {}
    for t in range(10):
        by_row.setdefault(tuple(COSTS[t]), []).append(t)
    names = {0: 'Infantry & armor', 2: 'Cavalry', 4: 'Mages', 5: 'Thieves & brawlers', 6: 'Fliers', 7: 'Beasts',
             8: 'Giant Crawlers', 9: 'Giant Wolves'}
    out = []
    for row, types in by_row.items():
        out.append((names[types[0]], types, list(row)))
    return out


GROUPS = move_groups()
CLASS_GROUP = {}
for _c, _r in enumerate(CLASSES):
    for _label, _types, _row in GROUPS:
        if _r[D.MOVE_TYPE] in _types:
            CLASS_GROUP[_c] = _label


# The unknown terrain (???): no unit enters it; Shambhala's rooms, which its script opens (script_rooms).
UNKNOWN = 66


def kind_code(kind):
    """A kind's code and numbers, as the map's tiles are encoded."""
    code, info = encode(GAME, LETTER[kind]), tile_info(kind)
    if kind in KIND_LOOK:
        code, info['name'] = KIND_LOOK[kind]
    return code, info


def script_rooms(b):
    """Each block of the unknown terrain the grid gives another kind after (a room the chapter's script opens), with the doors beside
    it: [(tiles, doors)], each tile (row from the top, column)."""
    cells = {(r, c) for r in range(b.h) for c in range(b.w) if b.rows[r][c][0] == UNKNOWN and b.rows[r][c][1] != UNKNOWN}
    out, seen = [], set()
    for start in sorted(cells):
        if start in seen:
            continue
        room, todo = set(), [start]
        while todo:
            p = todo.pop()
            if p in room or p not in cells:
                continue
            room.add(p)
            todo += [(p[0] + 1, p[1]), (p[0] - 1, p[1]), (p[0], p[1] + 1), (p[0], p[1] - 1)]
        seen |= room
        doors = sorted({(r + dr, c + dc) for r, c in room for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1))
                        if 0 <= r + dr < b.h and 0 <= c + dc < b.w and TERRAIN[b.rows[r + dr][c + dc][0]]['name'] == 'Door'})
        out.append((sorted(room), doors))
    return out


def tile_info(kind):
    t = TERRAIN[kind]
    move = {label: (None if row[t['cost']] == 0xFF else row[t['cost']]) for label, _, row in GROUPS}
    e = {'name': LETTER_NAME[LETTER[kind]], 'def': t['prt'], 'res': t['rsl'], 'avo': t['avo'], 'heal': 0, 'move': move}
    if t['heal'] > 0:
        e['heal'] = t['heal']
    elif t['heal'] < 0:
        e['note'] = f"Takes {-t['heal']}% of max HP at the start of each turn."
    return e


def class_name(c):
    return D.class_name(c)


def default_weapon(cls, level):
    """What a unit with no items is given (the unit tables' loader, `0x19e2f8`): a monster its class's weapon; anyone else whose class
    fights with a weapon (main type 0-4) that type's Iron, Steel or Silver one by its level plus its class tier's bonus."""
    rec = CLASSES[cls]
    if rec[0x49] <= 0x1d:
        return MONSTER_WEAPON[rec[0x49]]
    kind = rec[D.MAIN_WEAPON]
    if kind > 4:
        return None
    eff = level + TIER_BONUS[min(rec[D.CLASS_TIER], 6)]
    tier = 2 if eff >= SILVER_FROM else 1 if eff >= STEEL_FROM else 0
    return DEFAULTS[kind][tier] + 10


def inventory(u, level):
    """The unit's items as the loader gives them: the default weapon (or monster weapon) in the first slot, then each filled slot of
    the table replacing the item in its own slot or taking the first free one (`0x19e470`). The drop field (+18) names the slot that
    drops (2-7: slot 0-5), or, from 8, an item more (the field - 1) put in the first free slot and dropped (`0x1a0ef8`)."""
    inv = []
    cls = unit_class(u)
    if cls is not None:
        g = default_weapon(cls, level)
        if g is not None:
            inv.append([g, False])
    drop = u['drops'] - 2 if u['drops'] else None
    for k, raw in enumerate(u['items']):
        if raw:
            if k < len(inv):
                inv[k] = [raw - 1, k == drop]
            else:
                inv.append([raw - 1, k == drop])
        elif k == drop and k < len(inv):
            inv[k][1] = True
    if u['drops'] >= 8 and len(inv) < 6:
        inv.append([u['drops'] - 1, True])
    return inv


def item_name(g):
    return D.global_item_name(g)


# What a thief can take from a foe that's worth marking (`MapUnit.steal`). Steal (`0x175da4`: the action menu offers it to a unit with
# skill property 61, ability 159's) lists the foes on the four tiles beside the thief, of an army it fights, with lower Spd and an item
# `D.stealable` allows (`0xca560`): never a weapon or a spell, never a relic. Of those, an item that lasts (equipment works while it's
# equipped; an item by its kind, its record's +13: a seal, gold, a stat booster or a dragon sign, not a potion, torch, key or meal used
# up for a moment's effect) and that no shop keeps in regular stock (a limited offer, availability 2, isn't renewed: `D.shop_stock`).
LASTING_KINDS = {5: 'seal', 6: 'gold', 9: 'stat booster', 11: 'dragon sign'}
SHOP_STOCK = D.shop_stock()


def rare_steal(g):
    if not D.stealable(g):
        return False
    lasting = 600 <= g < 650 or D.item_record(g)[13] in LASTING_KINDS
    return lasting and not any(kind == 'regular' for _, kind in SHOP_STOCK.get(g, ()))


def _group(kind, vals):
    """Three-valued 'and' / 'or' (None: unknown). An empty group holds (Chapter 8's Tomas becomes Solon under an empty 'or')."""
    if not vals:
        return True
    if kind == 'and':
        return False if False in vals else None if None in vals else True
    return True if True in vals else None if None in vals else False


def holds(t, ctx):
    """A condition tree's truth at the start of the battle (None: it can't be known there)."""
    if t[0] in ('and', 'or'):
        return _group(t[0], [holds(c, ctx) for c in t[1]])
    name, args = t
    if name == 'Difficulty':
        # (negated, a difficulty, how it compares: 0 <, 1 <=, 2 ==, 3 >=, 4 >)
        d, v, cmp = ctx['diff'], args[1], args[2]
        res = [d < v, d <= v, d == v, d >= v, d > v][cmp]
        return not res if args[0] else res
    if name == 'Route':
        res = args[1] in ctx['routes']
        return (res if args[2] else not res) if not args[0] else not (res if args[2] else not res)
    if name in ('IsStartOfMap', 'IsStartOfBattle', 'StartOfBattleMaybe'):
        return ctx['start']
    if name in ('IsRecruited', 'WasRecruitedPreTimeskip'):
        # Whether a person is in your army (`recruited`: White Clouds' maps take none, Part II's the route's students, `ROUTE_ARMY`),
        # which Part II's battles test as recruited before the timeskip too. One who left at the time skip (`left`: the battle's
        # `LEFT_AT_TIMESKIP`) was recruited before it, but isn't now.
        res = args[1] in ctx.get('recruited', ()) and (name == 'WasRecruitedPreTimeskip' or args[1] not in ctx.get('left', ()))
        return not res if args[0] else res
    if name == 'CheckDeathStatus' and args[2] == 4:
        # (negated, a slot, 4): whether the unit's person was lost before this battle (Chapter 13's Seteth joins unless he was). The maps
        # take no one as lost.
        return bool(args[0])
    if name == 'CharacterRecruitedButDead':
        # A recruited student who has died: the battle places the stand-in as it does for one alive in your army. The maps show who
        # stands there without your army's losses.
        return bool(args[0])
    if name == 'HasOtherScriptRun':
        if args[1] in ctx['ran']:
            return bool(args[2])
        return None if args[1] in ctx['pending'] else not args[2]
    return None


class Battle:
    def __init__(self, s, house, extra=()):
        self.s = s
        self.scen = D.scenario(s)
        self.w, self.h, self.rows = D.grid(self.scen['map'])
        tabs = D.units(s)
        self.house = house
        # A battle whose units are each house's own (the scenario's +36 bit 0: the mock battles and To War at Gronder) starts from the
        # house's table, one Crimson Flower fights apart (+36 bit 1: Foreign Land and Sky) from table 1 on that route; every other
        # battle from table 0, its scripts placing the rest by slot.
        self.table = house[2] if self.scen['per_house'] else 1 if self.scen['cf_table'] and house[3] == (D.CRIMSON_FLOWER,) else 0
        self.tables = tabs
        # Who is in your army: the route's students from Chapter 12, no one in White Clouds' battles; who left it at the time skip.
        self.army = (ROUTE_ARMY.get(house[0], ()) if len(house[3]) == 1 and house in ROUTES else ()) + tuple(extra)
        self.left = LEFT_AT_TIMESKIP.get(house[0], ()) if house in ROUTES else ()
        # A switched-off event never runs (fe16_data.script): it isn't read at all; a wait for one never ends (`_simplify`).
        self.events = [e for e in D.script(s) if not e['off']]
        self.event_nums = {e['num'] for e in self.events}
        # Checks another check says better, rewritten (`_converted`).
        raw = self.events
        self.events = [dict(e, conditions=_converted(self, e['conditions'], raw), raw=e['conditions']) for e in raw]
        self.by_num = {e['num']: e for e in self.events}
        self._ends = None
        self.after = {}   # `_after`
        self._starts, self._described = {}, {}
        # Foes the script swaps for a unit of yours (ReplaceUnitBAI: the new record, the old): none in any battle. Its swaps across
        # armies are Chapter 9's beasts turning back into green students and green units turning on you (Chapter 8's Tomas into
        # Solon, Falling Short of Heaven's and Legend of the Lake's).
        self.joins = {a[1] for e in self.events for n, a in e['actions']
                      if n == 'ReplaceUnitBAI' and self.record(a[0])['army'] == 0 and self.record(a[1])['army'] in (1, 3)}
        self.loot = looting(self)
        self._grants = {}
        # Cindered Shadows is played on Normal and Hard.
        self.diffs = CS_DIFFS if s in D.flow(D.CINDERED_SHADOWS) else DIFFS

    def ends(self):
        """The end scene's events (`end_events`)."""
        if self._ends is None:
            self._ends = end_events(self)
        return self._ends

    def grants(self, diff):
        if diff not in self._grants:
            self._grants[diff] = self.granted(diff)
        return self._grants[diff]

    def app(self, x, y):
        return [x + 1, self.h - y]

    def recruit_checks(self):
        """The persons the start's events test 'is recruited' for whom your army doesn't hold (students another house can take)."""
        out = []
        for e in self.events:
            if e['trigger'][0] in START_TRIGGERS:
                out += [a[1] for n, a in _flat(e['conditions']) if n == 'IsRecruited' and a[1] not in self.army]
        return list(dict.fromkeys(out))

    def record(self, slot):
        return self.tables[slot // 100][slot % 100]

    def start(self, diff, recruited=()):
        """The units on the map when the battle starts, as {slot: [x, y]}, after the start's events: spawns, removals and walks
        (`recruited`: the students taken from other houses besides your army, whom the start replaces with stand-ins)."""
        key = (diff, tuple(recruited))
        if key not in self._starts:
            placed, ran = self._start(diff, recruited)
            self._starts[key] = (placed, ran, self.points)
        placed, ran, self.points = self._starts[key]
        return dict(placed), set(ran)

    def on_map(self, diff):
        """Who can be on the map on a difficulty: the start's units and points, and what later events can bring."""
        placed, ran = self.start(diff)
        course = {'diff': diff, 'routes': self.house[3], 'recruited': self.army, 'left': self.left}
        return set(placed) | set(self.points) | {a[1][0] for x in self.events if x['num'] not in ran and x['trigger'][0] not in LOAD_TRIGGERS
                                                 and on_course(x['conditions'], course) is not False
                                                 for a in x['actions'] if a[0] in SPAWNS}

    def context(self, diff):
        """What a time is read for on a difficulty (`describe`)."""
        placed, ran = self.start(diff)
        return {'diff': diff, 'routes': self.house[3], 'recruited': self.army, 'left': self.left, 'ran': ran, 'placed': self.on_map(diff)}

    def described(self, e, diff):
        """An event's time on a difficulty, its areas named by their corners (a unit's note can't outline them)."""
        key = (e['num'], diff)
        if key not in self._described:
            self._described[key] = describe(self, e, self.context(diff), corners=True)
        return self._described[key]

    def _start(self, diff, recruited=()):
        recruited = tuple(self.army) + tuple(recruited)
        placed = {}
        for u in self.tables[self.table]:
            if u['army'] in (0, 1, 2, 3) and not u['scripted'] and (u['person'] is not None or u['class'] is not None):
                placed[self.table * 100 + u['slot']] = (u['x'], u['y'])
        ran, done = set(), set()
        # A unit the map's load takes off (10000: Tales of the Red Canyon's Normal-only Giant Bird) is out of the battle: the opening
        # scene that hides the beasts and walks them back in (its RemoveFromMap and SpawnUnit) doesn't bring it back.
        out = set()
        starts = [e for e in self.events if e['trigger'][0] in START_TRIGGERS]
        changed = True
        while changed:
            changed = False
            for e in starts:
                if e['num'] in done:
                    continue
                ctx = {'diff': diff, 'routes': self.house[3], 'start': True, 'ran': ran, 'recruited': recruited, 'left': self.left,
                       'pending': {x['num'] for x in starts if x['num'] not in done}}
                v = holds(e['conditions'], ctx)
                if v is None:
                    continue
                done.add(e['num'])
                changed = True
                if not v:
                    continue
                ran.add(e['num'])
                for name, args in e['actions']:
                    if name in SPAWNS:
                        r = self.record(args[0])
                        # A unit of no army (4) never appears, whatever places it: Chapter 6 fields Fire Emblem Wiki's 26, 28 and 32
                        # foes only without its one.
                        if r['army'] != NO_ARMY and args[0] not in out:
                            if name == 'SpawnSpooky':
                                placed[args[0]] = (args[1], args[2])   # the action's tile (`SPAWNS`), moving a unit already there
                            else:
                                placed.setdefault(args[0], (r['x'], r['y']))
                    elif name == 'RemoveFromMap':
                        placed.pop(args[0], None)
                        if e['trigger'][0] in (10000, 10001):
                            out.add(args[0])
                    elif name == 'Walk' and args[0] in placed:
                        placed[args[0]] = (args[1], args[2])
                    elif name == 'Walk' and self.record(args[0])['army'] == 0:
                        # A unit of yours the opening walks onto the map (Chapter 2's house leader) stands where the walk ends.
                        placed[args[0]] = (args[1], args[2])
                    elif name == 'ReplaceUnitBAI' and args[1] in placed:
                        placed[args[0]] = placed.pop(args[1])
        # Reinforcement points (`POINT_EVERY`) send their copies in from the first turn: they aren't units at the start.
        self.points = {slot: tile for slot, tile in placed.items() if self.is_point(slot)}
        placed = {slot: tile for slot, tile in placed.items() if slot not in self.points}
        return placed, ran

    def granted(self, diff):
        """What the start's events hand units ({slot: [global item]}: GrantItem to a unit's slot, a foe's weapon by difficulty:
        Insurmountable's Steel Bows), in order, `EMPTIED` where one empties the unit's items first (RemoveInventory: The Battle of Garreg
        Mach's Maddening Cavalier loses its Crescent Sickle for a Silver Lance; Clash at the Imperial Capital's Hegemon Edelgard is
        given Crest of Flames Power (227) on Normal and Hard, (228) on Maddening)."""
        _, ran = self.start(diff)
        out = {}
        for e in self.events:
            if e['num'] in ran:
                for name, args in e['actions']:
                    if name == 'GrantItem' and args[0] and args[0] < 300:
                        out.setdefault(args[0], []).append(args[1])
                    elif name == 'RemoveInventory' and args[0] and args[0] < 300:
                        out[args[0]] = [EMPTIED]
        return out

    def is_point(self, slot):
        r = self.record(slot)
        return r['army'] != 0 and r['rank'] in POINT_EVERY


COURSE = ('Difficulty', 'Route', 'IsRecruited', 'WasRecruitedPreTimeskip', 'CharacterRecruitedButDead')


def can_run(b, e, ctx):
    """Whether an event can run on a difficulty, route and army: its own checks of them (`on_course`) and what it waits for (a wait for
    an event that never runs there, `_simplify`)."""
    return on_course(e['conditions'], ctx) is not False and _simplify(b, e['conditions'], ctx) is not False


def _top_and(t):
    """A condition's checks joined by 'and' at its top, as a list."""
    if t[0] != 'and':
        return [t]
    return [x for c in t[1] for x in _top_and(c)]


def superseded(b, e, ctx):
    """Whether an event never runs because an earlier one of the same kind always runs in its place: it waits for that one not to have
    run, and the other's checks are its own but for course checks of the other's that hold on this difficulty, route and army
    (`on_course`) and a wait of its own for this one. The Great Bridge Coup's events 28 and 29: with Lorenz in your army (Verdant Wind)
    the Alliance General's set comes, never Lorenz's own; The Battle of Garreg Mach's 67 and 72, 77 and 82: Silver Snow's Shamir and
    Catherine, yours already, never arrive as green units, a Knight of Seiros coming for each."""
    mine = _top_and(e['conditions'])
    for x in mine:
        if x[0] != 'HasOtherScriptRun' or x[1][0] or x[1][2]:
            continue
        other = b.by_num.get(x[1][1])
        if other is None or other['num'] >= e['num'] or other['trigger'][0] != e['trigger'][0]:
            continue
        if not any(on_course(y, ctx) is True for y in _top_and(other['conditions'])):
            continue    # only where the other's own checks of route and army are what decide it
        rest = sorted(repr(y) for y in mine if y != x)
        theirs = sorted(repr(y) for y in _top_and(other['conditions'])
                        if not (y[0] == 'HasOtherScriptRun' and y[1][1] == e['num']) and on_course(y, ctx) is not True)
        if on_course(other['conditions'], ctx) is not False and theirs == rest:
            return True
    return False


def on_course(t, ctx):
    """A condition tree's truth by its difficulty, route and army checks alone (None: something else decides it): whether an event can
    run on this difficulty and route, with your army as the maps take it, at all."""
    if t[0] in ('and', 'or'):
        return _group(t[0], [on_course(c, ctx) for c in t[1]])
    if t[0] == 'CheckDeathStatus' and t[1][2] == 4:
        return holds(t, ctx)
    return holds(t, ctx) if t[0] in COURSE else None


def unit_class(u):
    """The unit's class: its record's (+4, class + 1), or, where that's 0, its person's own (person record +26)."""
    if u['class'] is not None:
        return u['class']
    if u['person'] is not None:
        return D.persons()[u['person']][26]
    return None


def level_of(b, u, diff):
    if u['level']:
        return u['level']
    base = b.scen['levels'][diff]
    # A reinforcement point's copies come in two levels under the battle's, as the rest do (Fire Emblem Wiki: Chapter 8's repeating
    # Commoners Lv 15 of the battle's 17, Insurmountable's Wyvern Riders Lv 29 of 31).
    return max(1, base - {1: 1, 2: 1, 3: 2, 4: 2, 5: 2, 6: 2}.get(u['rank'], 0))


def unit_entry(b, slot, tile, diff, victory, came=None):
    """A unit as the map shows it, on a difficulty; `came`: the event that brings it in (None for a unit at the start)."""
    u = b.record(slot)
    person = u['person']
    generic = not is_person(u)
    cls = unit_class(u)
    lv = level_of(b, u, diff)
    inv = inventory(u, lv)
    # What the opening hands it goes in its first free slot, after emptying its items where the opening does (`EMPTIED`).
    for g in b.grants(diff).get(slot, []):
        if g == EMPTIED:
            inv = []
        elif len(inv) < 6 and g not in [x for x, _ in inv]:
            inv.append([g, False])
    army = u['army']
    commander = u['rank'] == 0 and army == 1
    kind = 'ally' if army == 2 else ('boss' if commander and victory in (1, 3, 8) else 'enemy' if generic else 'named')
    name = class_name(cls) if generic and cls is not None else D.person_shown_name(person)
    e = {'type': kind, 'name': name, 'tile': b.app(*tile)}
    if cls is not None and D.monster_size(cls) > 1:
        # A monster covers a square of tiles, its record's tile the square's top-left (the app's too: the square runs right and down).
        e['size'] = D.monster_size(cls)
    bars = D.monster_bars(cls) if cls is not None else 1
    if bars > 1:
        e['bars'] = bars   # its health bars: pips along the bottom of its marker
    note = f'Lv {lv}' if generic else f'Lv {lv} {class_name(cls)}'
    if army == 3:
        note += ' · third army (yellow in the game): fights you and the red army'
    if cls is not None and D.monster_bars(cls) > 1:
        note += f'; {D.monster_bars(cls)} health bars'
    loot = b.loot.get(slot)
    if loot:
        at = [f'({x}, {y})' for x, y in (b.app(*t) for t in loot['tiles'])]
        what = f"the {loot['thing']} at {at[0]}" if len(at) == 1 else \
            f"the {plural(loot['thing'])} at {', '.join(at[:-1])} and {at[-1]}"
        out = b.app(*loot['exit'])
        note += f'; takes {what}, then leaves the map at ({out[0]}, {out[1]})'
        e['looter'] = True
        e['goesTo'] = [b.app(*t) for t in loot['tiles']] + [out]
    else:
        ai = ai_words(b, slot, diff, came)
        if ai:
            note += f'; {ai}'
    e['note'] = note
    carries = [item_name(g) for g, _ in inv]
    if carries:
        e['carries'] = carries
    drops = [item_name(g) for g, d in inv if d]
    if drops:
        e['drops'] = drops
    # A thief steals from the red and third armies (`0xca560`), never from a foe the battle brings into your army (`b.joins`).
    steal = [n for n in dict.fromkeys(item_name(g) for g, d in inv if not d and rare_steal(g)) if n not in drops]
    if steal and army in (1, 3) and slot not in b.joins:
        e['steal'] = steal
    if generic:
        e['generic'] = True
    if army == 3:
        e['yellow'] = True
    return e, inv


# The units' AI (README, 'AI'). A unit's AI kind is its +0xf6, from its record's +31 (the loader, `0x1a0f3c`); the script sets it:
# SetMovementFlag (440, `0x549ce0` -> `0xa6fd0`) to a kind, MoveToUnitAI2 (370, `0x54bd90`) to kind 1 with five units to go for,
# MoveToUnitAI (690, `0x54d8b0`) to kind 18 with five to move with, MoveToRectangleAI (380, `0x54bf70`) and MoveToRectangleAI820
# (820, `0x54de10`) to kind 11 with a rectangle to head for, MoveToRectangleAI580 (580, `0x54cbf0`) to kind 10 (the looters'). The
# kinds are archive file 14's records (25 of 20 bytes, loaded at `0x3b59e4`): +0 how it attacks (0 never), +2 when it starts moving
# (`0x169b30`: 0 never, 1 at once, 2 once one of your units is within its reach), +3 the HP share at which it goes to heal
# (`0x16ab10`), +4 how it moves (`0x169098`, its cases through `0xcdb608`; 0 and 2 give it no Mov, `0x405180` in the stat getter
# `0xb0240`).
AI_KINDS = D.table(14, 0)
AI_ACTIONS = {'SetMovementFlag': None, 'MoveToUnitAI2': 1, 'MoveToUnitAI': 18, 'MoveToRectangleAI': 11, 'MoveToRectangleAI820': 11,
              'MoveToRectangleAI580': 10}


def _ai_targets(b, slot, targets, any_army):
    """The units an AI goes for (or moves with), first first: of its five targets (records of the battle's table, 300 none: the
    handlers keep each as its record, `slot % 100`), those that can be on the map, by name ('Claude', 'the green Commoner at (3, 4)',
    'your units' for the slots you fill), up to Byleth, who always is; going for one, only those of an army it fights, as the AI picks
    them (`0x16ac40`)."""
    me = b.record(slot)
    out = []
    for t in targets:
        if t == 300:
            continue
        r = b.tables[b.table][t % 100]
        if r['army'] == NO_ARMY or (r['person'] is None and r['class'] is None) or (not any_army and r['army'] == me['army']):
            continue
        if r['army'] == 0 and r['person'] in (None, PLAYER_SLOT):
            w = ('your units', None)
        elif is_person(r) or r['army'] == 0:
            w = (person_words(r), None)
        else:
            x, y = b.app(r['x'], r['y'])
            w = (f"{'green' if r['army'] == 2 else 'foe'} {class_name(unit_class(r))}", f'({x}, {y})')
        if w not in out:
            out.append(w)
        if r['army'] == 0 and r['person'] == 0:
            break
    # Generic units of one class in a row are said together ('the foe Heroes at (9, 16), (12, 19) and (13, 20)').
    runs = []
    for name, tile in out:
        if tile and runs and runs[-1][0] == name and runs[-1][1]:
            runs[-1][1].append(tile)
        else:
            runs.append([name, [tile] if tile else None])
    words = []
    for name, tiles in runs:
        if not tiles:
            words.append(name)
        elif len(tiles) == 1:
            words.append(f'the {name} at {tiles[0]}')
        else:
            side, cls = name.split(' ', 1)
            words.append(f"the {side} {plural(cls)} at {', '.join(tiles[:-1])} and {tiles[-1]}")
    return words


def _ai_pattern(b, slot, how, args, kind):
    """What an AI does that's its own, in words, or None for the plain ways (waiting until one of your units is in reach, or
    advancing on your army, attacking what it reaches). Read in the program: kind 1's targets (`0x16ac40`): the first of its five on
    the map and of an army it fights, attacked once it can reach it; until then, with the action's last argument set, it attacks
    what else it reaches (`0x16b780`) and otherwise moves toward it (`0x16dbf0`), without, it only moves toward it. Kind 18's
    (`0x16b170`): the first on the map, of any army, which it heals with a staff or spell once it has lost half its HP (`0x16e290`)
    and moves to stay beside. Kind 11 (`0x16c430`): the rectangle's tile it reaches soonest; MoveToRectangleAI's fifth argument lets
    it attack on the way (`0x16fa70`), without it never does; MoveToRectangleAI820 attacks only from inside the rectangle. A kind
    whose +4 leaves it no Mov holds its ground, attacking what comes into its weapon's reach, or, where it never starts moving or
    never attacks, does nothing (Chapter 9's students)."""
    if how == 'MoveToUnitAI2':
        names = _ai_targets(b, slot, args[1:6], False)
        return ('goes for ' + ', then '.join(names) + ('' if args[6] else ', attacking no one else')) if names else None
    if how == 'MoveToUnitAI':
        names = _ai_targets(b, slot, args[1:6], True)
        return ('moves with ' + ', then '.join(names)) if names else None
    if how in ('MoveToRectangleAI', 'MoveToRectangleAI820'):
        x1, x2 = sorted((args[1], args[3]))
        y1, y2 = sorted((args[2], args[4]))
        if not (0 <= x1 and x2 < b.w and 0 <= y1 and y2 < b.h):
            return None
        left, bottom, right, top = gm.rect_to_app((x1, y1, x2, y2), b.h)
        where = f'({left}, {bottom})' if (left, bottom) == (right, top) else f'the area from ({left}, {bottom}) to ({right}, {top})'
        return f'heads for {where}' + (', never attacking' if how == 'MoveToRectangleAI' and not args[5] else '')
    if how == 'MoveToRectangleAI580' or kind >= len(AI_KINDS):
        return None    # the looters' (`looting`)
    rec = AI_KINDS[kind]
    if rec[4] in (0, 2):
        return 'never moves or attacks' if not rec[0] or not rec[2] else 'holds its ground'
    return 'never attacks' if not rec[0] else None


def ai_words(b, slot, diff, came=None):
    """What a foe's or green unit's AI does, for its note, or None: its own way as it appears (its record's kind, what the start's
    events set, or the event that brings it in; an event at a phase's start that checks nothing else counts as at once), then up to
    two changes later events make ('holds its ground until Claude is defeated'; 'once Hilda is defeated, goes for Claude, then
    Byleth'), a time too long for the note said as 'an event in the chapter'. An arrival's later changes are those of the events that
    wait for it; the same AI said again is left out."""
    r = b.record(slot)
    if r['army'] in (0, NO_ARMY):
        return None
    ctx = {'diff': diff, 'routes': b.house[3], 'recruited': b.army, 'left': b.left}
    placed, ran = b.start(diff)
    ends = b.ends()

    def sets(e):
        st = None
        for name, args in e['actions']:
            if name in AI_ACTIONS and args[0] == slot:
                st = (name, args, args[1] if name == 'SetMovementFlag' else AI_ACTIONS[name])
        return st

    state = ('record', (), r['raw'][31])
    if came is None:
        for e in b.events:
            if e['num'] in ran and sets(e):
                state = sets(e)
        later = [e for e in b.events if e['num'] not in ran and e['num'] not in ends and e['trigger'][0] not in LOAD_TRIGGERS
                 and can_run(b, e, dict(ctx, ran=ran))]
        start_time = None
    else:
        # Every event that can bring it in on this difficulty (the routes' and difficulties' copies, its other ways in) says the same:
        # the first that sets its AI as it comes, then what the events waiting for any of them change.
        placers = [x for x in b.events if x['num'] not in ran and x['num'] not in ends and slot in _brings(b, x)
                   and can_run(b, x, dict(ctx, ran=ran))] or [next(x for x in b.events if x['num'] == came)]
        state = next((sets(x) for x in placers if sets(x)), state)
        after = set().union(*(_after(b, x['num']) for x in placers)) - {x['num'] for x in placers}
        later = [e for e in b.events if e['num'] in after and e['num'] not in ends and can_run(b, e, dict(ctx, ran=ran))]
        start_time = {t for t, once in (_ai_time(b.described(x, diff)) for x in placers) if t != 'After an event in the chapter'}
    # Set as it appears: by an event that runs as the one bringing it in does, at a phase's start with nothing else, or on turn 1 at
    # your phase or its own, before it first acts.
    first = ('Turn 1', 'Turn 1, your phase', f"Turn 1, {TEAM_PHASE.get(r['army'])}")
    base = _ai_pattern(b, slot, *state)
    timed = []    # (time, the time as a step before a later one, the AI it takes on)
    for e in later:
        st = sets(e)
        if not st:
            continue
        w = b.described(e, diff)
        text, once = _ai_time(w)
        if (start_time and text in start_time) or (not w['flags'] and not w['partial'] and (
                (w['once'] is None and w['text'].startswith(('At the start of', 'During'))) or w['text'] in first)):
            base = _ai_pattern(b, slot, *st)
        else:
            timed.append((text, once, _ai_pattern(b, slot, *st)))
    cur, changes, more = base, [], False
    for text, once, p in timed:
        if changes and changes[-1][0] == text and changes[-1][1] is not None:
            # Two events at one time (Saving Derdriu's Hilda on Maddening: a tile to head for, then holding it): the later stands.
            changes.pop()
            cur = changes[-1][2] if changes else base
        if p == cur:
            continue
        if len(changes) == AI_CHANGES:
            more = True
            break
        changes.append((text, once, p))
        cur = p
    # Each change with its time where the note has room, else after 'an event in the chapter'; one more than the note can hold ends
    # the last said with 'until an event in the chapter'.
    parts = [base] if base else []
    size = len(base or '')
    for text, once, p in changes:
        if p is None:
            if not parts:
                continue
            ways = [' until ' + once] if once else []
            ways.append(' until an event in the chapter')
        else:
            ways = [f'; {text[0].lower()}{text[1:]}, {p}'] if once is not None else []
            ways.append(f'; after an event in the chapter, {p}')
        piece = next((x for x in ways if size + len(x) <= AI_BUDGET), None)
        if piece is None:
            more = True
            break
        size += len(piece)
        if p is None:
            parts[-1] += piece
        else:
            parts.append(piece[2:])
    if more and parts and ' until ' not in parts[-1]:
        parts[-1] += ' until an event in the chapter'
    return '; '.join(parts) if parts else None


# A note says at most this many later changes of a unit's AI, in at most this many characters (a time that doesn't fit is 'an event
# in the chapter').
AI_CHANGES, AI_BUDGET = 2, 200


def _ai_time(w):
    """An event's time (`describe`) for a note: as a time ('on turn 3', 'at the enemy phase of turn 2, ...') and as a step ('once
    ...'), with the event flags it needs; one that checks something it can't say is 'an event in the chapter'."""
    if w['partial']:
        return 'After an event in the chapter', None
    flags = ''.join(', ' + f for f in flag_words(w['flags']))
    text = re.sub(r"^Turn (\d+), (your phase|the enemy phase|the allied army's phase|the third army's phase)", r'at \2 of turn \1',
                  w['text'])
    text = re.sub(r'^Turn (\d+)', r'on turn \1', text)
    return text + flags, (w['once'] + flags if w['once'] else None)


def _flat(t):
    if t[0] in ('and', 'or'):
        out = []
        for c in t[1]:
            out += _flat(c)
        return out
    return [t]


def end_events(b):
    """The events that end the battle (EndMission), those that run once it's won (DidCompleteMap: the rewards and the closing scene,
    Ambush in the Arena's Aelfric, Besieged in the Chapel Ruins' Dark Bishops) and every event that waits for one: the end scene, whose
    cast is never a unit on the battle map."""
    ends = {e['num'] for e in b.events if any(a[0] == 'EndMission' for a in e['actions'])
            or any(n == 'DidCompleteMap' and not a[0] for n, a in _flat(e['conditions']))}
    changed = True
    while changed:
        changed = False
        for e in b.events:
            if e['num'] in ends:
                continue
            if any(n == 'HasOtherScriptRun' and a[2] and a[1] in ends for n, a in _flat(e['conditions'])):
                ends.add(e['num'])
                changed = True
    return ends


# A check that always holds, and one that never does (a wait for an event the script doesn't have, `_simplify`).
ALWAYS, NEVER = ('HasOtherScriptRun', (0, -1, 0)), ('HasOtherScriptRun', (0, -1, 1))


def _person_slots(b, p):
    """The battle's records of a person (0 and 1 both Byleth, as `0xaaf70` takes them)."""
    want = {0, 1} if p in (0, 1) else {p}
    return [b.table * 100 + u['slot'] for u in b.tables[b.table] if u['person'] in want and u['army'] != NO_ARMY]


def _negated(t):
    """A condition tree negated: each leaf's first argument flipped (`0x545e00`), 'and' and 'or' swapped."""
    if t[0] in ('and', 'or'):
        return ('or' if t[0] == 'and' else 'and', [_negated(c) for c in t[1]])
    name, args = t
    if name == 'HasOtherScriptRun':
        return (name, (args[0], args[1], 0 if args[2] else 1))
    return (name, (0 if args[0] else 1,) + tuple(args[1:]))


def _converted(b, t, events):
    """A condition tree with the checks another check says better rewritten (README, 'Conditions read in the program'):
    IsCharacterIDSlain (60: negated, a person, a kind: `0x5460c0`, CheckDeathStatus of each unit of that person) and
    MovedCharacterIntoRectangle (420: negated, a person, the rectangle, outside: `0x54502c`, the unit of that person, `0xaaf70`) as those
    checks on the battle's records of that person; CheckFlag70 (20: negated, a bit, set or clear: `0x545a04`, the script's +0x1269a8) as
    waits for the events that set it (SetFlag70, 70: `0x548630`); CheckVariableValue (10: negated, a count, a value, how it compares:
    `0x5459a4`, the script's +0x126958) of a count nothing changes as what it holds, and of one events add 1 to (IncrementVariable, 50:
    `0x5485c8`, none run again by TargetScriptMaybe) as waits for them where it asks for none, any or all of them."""
    if t[0] in ('and', 'or'):
        return (t[0], [_converted(b, c, events) for c in t[1]])
    name, args = t
    if name in ('IsCharacterIDSlain', 'MovedCharacterIntoRectangle'):
        slots = _person_slots(b, args[1])
        if not slots:
            return t
        if name == 'IsCharacterIDSlain':
            leaves = [('CheckDeathStatus', (0, x, args[2])) for x in slots]
        else:
            leaves = [('MovedSpecificUnitInRectangle', (0, x) + tuple(args[2:])) for x in slots]
        tree = leaves[0] if len(leaves) == 1 else ('or', leaves)
        return _negated(tree) if args[0] else tree
    if name == 'HPPercentage' and args[2] == 0 and args[3] in (1, 2):
        return ('CheckDeathStatus', (args[0], args[1], 1))    # at 0% HP: at 0 HP (`0x5465b0`)
    if name == 'CheckFlag70':
        sets = [e['num'] for e in events if any(n == 'SetFlag70' and a[0] == args[1] and a[1] for n, a in e['actions'])]
        if any(n == 'SetFlag70' and a[0] == args[1] and not a[1] for e in events for n, a in e['actions']):
            return t    # cleared too: not read
        want = bool(args[2]) != bool(args[0])
        if not sets:
            return NEVER if want else ALWAYS
        leaves = [('HasOtherScriptRun', (0, x, 1 if want else 0)) for x in sets]
        return leaves[0] if len(leaves) == 1 else ('or' if want else 'and', leaves)
    if name == 'CheckVariableValue':
        var, value, cmp = args[1], args[2], args[3]
        adds = [e['num'] for e in events for n, a in e['actions'] if n == 'IncrementVariable' and a[0] == var]
        again = {a[0] for e in events for n, a in e['actions'] if n == 'TargetScriptMaybe'}
        if any(n in ('Unknown560',) and a[0] == var for e in events for n, a in e['actions']) or len(set(adds)) != len(adds) or \
                any(a[1] != 1 for e in events for n, a in e['actions'] if n == 'IncrementVariable' and a[0] == var) or set(adds) & again:
            return t
        k = len(adds)
        ok = {c for c in range(k + 1) if [c < value, c <= value, c == value, c >= value, c > value][cmp] != bool(args[0])}
        if ok == set(range(k + 1)):
            return ALWAYS
        if not ok:
            return NEVER
        if ok == {0}:
            return ('and', [('HasOtherScriptRun', (0, x, 0)) for x in adds])
        if ok == set(range(1, k + 1)):
            return ('or', [('HasOtherScriptRun', (0, x, 1)) for x in adds])
        if ok == {k}:
            return ('and', [('HasOtherScriptRun', (0, x, 1)) for x in adds])
        return t
    return t


def _defeat(name, args):
    """Whether a condition is a defeat: CheckDeathStatus (negated, a slot, kind) of kind 1, the unit at 0 HP, or of kind 0, the unit on
    the map with HP left, negated (`0x556860`: kind 0 on the map with HP left, 1 at 0 HP, 2 taken off the map, 3 no such unit, 4 lost
    before the battle; any condition's first argument negates it, `0x545e00`)."""
    return name == 'CheckDeathStatus' and ((args[2] == 1 and not args[0]) or (args[2] == 0 and args[0]))


def _left(name, args):
    """Whether a condition wants some of a team still on the map (CheckTeamSurvivors: more than none left): what stops an arrival that
    checks it, every one of them defeated (Besieged in the Chapel Ruins' beasts)."""
    if name != 'CheckTeamSurvivors':
        return False
    cmp, k = args[4], args[3]
    some = (k == 0 and cmp == 4) or (k == 1 and cmp == 3)
    none = k == 0 and cmp in (1, 2)
    return some if not args[0] else none


def _unused(name, args):
    """Whether a condition wants a tile not yet used (InteractedWithTerrain: negated, the tile, whether used): what stops an arrival
    that checks it, the chest opened or the thing used (Reclaiming the Capital's Thief, War for the Weak...)."""
    return name == 'InteractedWithTerrain' and bool(args[0]) == bool(args[2])


def _standing(name, args):
    """Whether a condition wants a unit still standing (kind 0, or kind 1 negated): what stops an arrival that checks it."""
    return name == 'CheckDeathStatus' and ((args[2] == 0 and not args[0]) or (args[2] == 1 and args[0]))


def _deaths(t):
    """The defeats a condition tree checks, as (kind, slots): 'all' for those it needs together, 'any' for one of those under an
    'or'."""
    if t[0] == 'or':
        slots = [a[1] for n, a in _flat(t) if _defeat(n, a)]
        return [('any', slots)] if slots else []
    if t[0] == 'and':
        out, mine = [], []
        for c in t[1]:
            if c[0] in ('and', 'or'):
                out += _deaths(c)
            elif _defeat(*c):
                mine.append(c[1][1])
        return ([('all', mine)] if mine else []) + out
    return [('all', [t[1][1]])] if _defeat(*t) else []


def _who_falls(b, kind, slots):
    """'Kostas is defeated', 'the foe Dark Mage at (12, 3) is defeated', 'either foe Thief at (4, 22) or (4, 21) is defeated'."""
    names, sides = [], []
    # (Two records of one unit on one tile, a house's or a difficulty's each, are said once.)
    keys = {}
    for slot in slots:
        u = b.record(slot)
        keys.setdefault((u['person'] if is_person(u) else unit_class(u), u['army'] == 2, u['x'], u['y']), slot)
    slots = list(keys.values())
    for slot in slots:
        u = b.record(slot)
        p = u['person']
        named = is_person(u)
        names.append((D.person_shown_name(p) if named else class_name(unit_class(u)), named, b.app(u['x'], u['y'])))
        # A green unit is said as one (Saving Derdriu's War Master standing in for Hilda), a red or third army's as a foe.
        sides.append('green' if u['army'] == 2 else 'foe')
    side = sides[0] if len(set(sides)) == 1 else 'foe'
    if len(names) > 4 and not any(named for _, named, _ in names):
        # A long list of generic foes (True Chivalry's nine) by class: 'any of 9 foes (2 Mercenaries, 4 Thieves...)'.
        count = {n: [x for x, _, _ in names].count(n) for n in dict.fromkeys(x for x, _, _ in names)}
        parts = [f'a{"n" if n[0] in "AEIOU" else ""} {n}' if k == 1 else f'{k} {plural(n)}' for n, k in count.items()]
        listed = parts[0] if len(parts) == 1 else ', '.join(parts[:-1]) + ' and ' + parts[-1]
        many = 'foes' if side == 'foe' else 'green units'
        return (f'any of {len(names)} {many} ({listed}) is defeated' if kind == 'any' else
                f'the {len(names)} {many} ({listed}) are defeated')
    if len({n for n, _, _ in names}) == 1 and not names[0][1]:
        cls, tiles = names[0][0], [f'({t[0]}, {t[1]})' for _, _, t in names]
        if len(names) == 1:
            return f'the {side} {cls} at {tiles[0]} is defeated'
        if kind == 'any':
            first = 'either' if len(names) == 2 else 'any'
            return f"{first} {side} {cls} at {', '.join(tiles[:-1])} or {tiles[-1]} is defeated"
        return f"the {len(names)} {side} {plural(cls)} at {', '.join(tiles[:-1])} and {tiles[-1]} are defeated"
    # One person in two records (the Enbarr Infiltration's two Death Knights, one per event flag) is said once, and generic units of
    # one army on one tile (Combat at Tailtean Plains' Paladin and the Altered Demonic Beast it becomes) as one.
    tiled = {}
    for (n, named, t), s in zip(names, sides):
        if not named:
            tiled.setdefault((s, tuple(t)), []).append(n)
    words = []
    for (n, named, t), s in zip(names, sides):
        if named:
            words.append(n)
        else:
            classes = list(dict.fromkeys(tiled[(s, tuple(t))]))
            words.append(f"the {s} {' or '.join(classes) if kind == 'any' else ' and '.join(classes)} at ({t[0]}, {t[1]})")
    words = list(dict.fromkeys(words))
    joined = words[0] if len(words) == 1 else ', '.join(words[:-1]) + (' or ' if kind == 'any' else ' and ') + words[-1]
    if kind == 'any' and len(words) > 1:
        return f'{joined} is defeated'
    return f'{joined} {"is" if len(words) == 1 else "are"} defeated'


def _used(b, n):
    """A gimmick record (fixed_gimmick.bin, `D.gimmick`) as the thing used: 'the Magic Seal at (1, 2) is used', the tile named by its
    terrain; None where the record isn't this battle's map's."""
    g = D.gimmick(n)
    if g['map'] != b.scen['map'] or not (0 <= g['x'] < b.w and 0 <= g['y'] < b.h):
        return None
    x, y = b.app(g['x'], g['y'])
    return f"the {D.text(5502 + b.rows[g['y']][g['x']][0])} at ({x}, {y}) is used", g['changed']


def _and_words(words):
    """'A', 'A and B', 'A, B and C'."""
    words = list(dict.fromkeys(words))
    return words[0] if len(words) == 1 else ', '.join(words[:-1]) + ' and ' + words[-1]


def _or_words(words):
    """'A', 'A or B', 'A, B or C'."""
    words = list(dict.fromkeys(words))
    return words[0] if len(words) == 1 else ', '.join(words[:-1]) + ' or ' + words[-1]


def _unit_words(b, slot):
    """A unit as a time names it: a person by name ('Ladislava', 'Byleth'), a slot you fill as 'one of your units', any other unit by
    its army, class and tile ('the foe Archer at (15, 18)', 'the green Commoner at (3, 4)'); None for a record of no unit."""
    u = b.record(slot)
    if u['army'] == 0 and u['person'] in (None, PLAYER_SLOT):
        return 'one of your units'
    if u['army'] == NO_ARMY or (u['person'] is None and u['class'] is None):
        return None
    if is_person(u) or u['army'] == 0:
        return person_words(u)
    x, y = b.app(u['x'], u['y'])
    return f"the {'green' if u['army'] == 2 else 'foe'} {class_name(unit_class(u))} at ({x}, {y})"


def person_words(u):
    """A named unit as a time or note names it: by its name, a monster's with 'the' ('the Black Beast', not 'The Wind Caller')."""
    name = D.person_shown_name(u['person'])
    cls = unit_class(u)
    return f'the {name}' if cls is not None and D.monster_size(cls) > 1 and not name.startswith('The ') else name


def _who_words(names):
    """Who enters an area, from (name, whether one of yours): 'one of your units', 'one of your units, or Jeralt,' (your units and
    someone else's), 'Byleth' or 'Hapi or Balthus' (named units alone); with a slot you fill, your named units are among your units
    (Black Market Scheme's Byleth, Hapi, Balthus and a fourth slot)."""
    names = [x if isinstance(x, tuple) else (x, x == 'one of your units') for x in names]
    names = [(n, own) for n, own in dict.fromkeys(names) if n]
    if any(n == 'one of your units' for n, _ in names):
        others = [n for n, own in names if not own]
        return 'one of your units' + (f', or {_or_words(others)},' if others else '')
    return _or_words([n for n, _ in names]) if names else 'one of your units'


def _corners(areas):
    """Areas named by their corners, for a time whose areas aren't the group's outlines: 'the area from (21, 16) to (29, 21)'."""
    rects = list(dict.fromkeys(tuple(a['rect']) for a in areas))
    return ' or '.join(f'({r[0]}, {r[1]})' if r[:2] == r[2:] else f"the area from ({r[0]}, {r[1]}) to ({r[2]}, {r[3]})"
                       for r in rects)


# The conditions of a moment (a phase's start, a unit's action ended, the battle's start): the event's trigger says them; the time
# names the phase alone.
MOMENT_LEAVES = {'IsStartOfEnemyPhase', 'IsStartOfPlayerPhase', 'StartOfTeamPhase2', 'StartOfTeamPhase', 'DidUnitsTurnEnd',
                 'IsStartOfMap', 'IsStartOfBattle', 'StartOfBattleMaybe'}
# Kinds of condition a time says the same way, so an 'or' of them is one clause ('either foe Thief at ... or ... is defeated', 'one of
# your units, or Jeralt, in the marked area'); an 'or' of different kinds is said as alternatives ('... or once ...').
# Who a team's area check names (MovedAnyUnitInRectangle: negated, the team, the rectangle).
TEAM_WHO = {0: 'one of your units', 1: 'a foe', 2: 'a green unit', 3: 'a unit of the third army'}
# The area checks of one tile.
ONE_TILE = ('MovedCharacterOnTile', 'MovedTeamIntoSpace', 'NonAshenWolvesOnTile')
# A team as one of its units, after 'no' or 'every'.
TEAM_NOUN = {0: 'unit of yours', 1: 'foe', 2: 'green unit', 3: 'unit of the third army'}
# A team's units, counted.
TEAM_PLURAL = {0: 'of your units', 1: 'foes', 2: 'green units', 3: 'units of the third army'}


def _person_name(p):
    """A person a check names by number ('Byleth' for 0 and 1), None for 101, anyone."""
    if p == 101:
        return None
    return 'Byleth' if p in (0, 1) else D.person_shown_name(p)


def _hp_words(cmp, n):
    """A unit's HP share against a number (HPPercentage's comparisons, 0 <, 1 <=, 2 ==, 3 >=, 4 >, 'ne' negated ==)."""
    if cmp == 'ne':
        return 'has HP left' if n == 0 else 'is below full HP' if n == 100 else f"isn't at {n}% HP"
    if n == 0 and cmp in (1, 2):
        return 'has no HP left'
    if n == 0 and cmp == 4:
        return 'has HP left'
    if n == 100 and cmp in (2, 3):
        return 'is at full HP'
    if n == 100 and cmp == 0:
        return 'is below full HP'
    return [f'is below {n}% HP', f'is at {n}% HP or less', f'is at {n}% HP', f'is at {n}% HP or more', f'is above {n}% HP'][cmp]
FAMILY = {'MovedAnyUnitInRectangle': 'area', 'MovedSpecificUnitInRectangle': 'area', 'MovedCharacterOnTile': 'area',
          'MovedTeamIntoSpace': 'area', 'MovedCharacterIntoRectangle': 'area', 'NonAshenWolvesOnTile': 'area', 'CheckDoorOpened': 'door',
          'TeamDidBattle': 'teambattle', 'TeamDidBattleAndDefeat': 'teambattle', 'HPPercentage': 'hp', 'HPPercentageCharacterID': 'hp',
          'IsAdjacentTo': 'adjacent', 'DidBattleCharacterIDs2': 'battle', 'DidBattleCharacterIDs': 'battle',
          'IsCharacterIDSlain': 'slain',
          'TeamMovedIntoRangeOf': 'range', 'UnitMovedIntoRangeOf': 'range', 'DidBattle': 'battle', 'DidBAIsBattle': 'battle',
          'TurnNumber': 'turn', 'CheckLeverActivated': 'used', 'InteractedWithTerrain': 'used'}


def _family(t):
    if t[0] in ('and', 'or'):
        return None
    if _defeat(*t):
        return 'defeat'
    if t[0] == 'MovedAnyUnitInRectangle' and t[1][0]:
        return 'empty'
    if t[0] in ('MovedSpecificUnitInRectangle', 'MovedCharacterIntoRectangle') and bool(t[1][0]) != bool(t[1][6]):
        return 'left'      # out of the rectangle: its seventh argument (`0x5451b8`), or negated
    if t[0] in ('MovedSpecificUnitInRectangle', 'MovedCharacterIntoRectangle') and t[1][0]:
        return 'area'      # negated and out of it: in it
    if t[0] == 'MovedAnyUnitInRectangle' and t[1][6]:
        return 'outside'   # a unit of the team out of it (`0x547360`): no words for it
    if t[0] in ONE_TILE and t[1][0]:
        return t[0]    # off a tile: no words for it
    if t[0] == 'HasOtherScriptRun':
        return 'event'
    if _standing(*t):
        return 'stands'    # (beside what an alternative checks: at the top, what stops the arrival)
    return FAMILY.get(t[0], t[0])


def _simplify(b, t, ctx=None, standing=()):
    """A condition tree with what can be known taken out, or True or False where that decides it: a wait for an event that never runs
    (switched off, or not in the script) is False, a check that one hasn't run True, and so for an event the battle's start ran
    (`ctx['ran']`); with `ctx`, the difficulty, route and army checks (`holds`); a defeat of a unit the arrival needs standing
    (`standing`) is False, the arrival can't come after it."""
    if t[0] in ('and', 'or'):
        kids = []
        for c in t[1]:
            k = _simplify(b, c, ctx, standing)
            kids += k[1] if isinstance(k, tuple) and k[0] == t[0] else [k]
        stop, keep = (False, True) if t[0] == 'and' else (True, False)
        if stop in kids:
            return stop
        kids = [k for k in kids if k is not keep]
        if not kids:
            return keep
        return kids[0] if len(kids) == 1 else (t[0], kids)
    name, args = t
    if name == 'HasOtherScriptRun':
        if args[1] not in b.event_nums:
            return not args[2]
        if ctx is not None and args[1] in ctx.get('ran', ()):
            return bool(args[2])
        if ctx is not None and 'diff' in ctx and on_course(b.by_num[args[1]]['conditions'], ctx) is False:
            return not args[2]    # an event this difficulty, route and army never run (Crimson Flower 12: Rhea's records by difficulty)
    if ctx is not None and (name in COURSE or (name == 'CheckDeathStatus' and args[2] == 4)):
        v = holds(t, ctx)    # (kind 4: lost before the battle, which the maps take no one as)
        if v is not None:
            return v
    if standing and _defeat(name, args) and args[1] in standing:
        return False
    if ctx is not None and 'placed' in ctx and name == 'CheckDeathStatus' and args[0] and args[2] == 0 and args[1] not in ctx['placed']:
        return True    # 'not on the map with HP left' of a unit the battle doesn't place (Reclaiming the Capital's Titanus on Normal)
    return t


def _tree(x):
    """A simplified tree as a tree: True an empty 'and', a leaf one in an 'and' (None for False)."""
    if x is True:
        return ('and', [])
    if x is False:
        return None
    return x if x[0] in ('and', 'or') else ('and', [x])


def _stops(t):
    """What stops an arrival, from the checks its condition makes alongside the rest ('and' all the way up): units it needs standing,
    as [('any', slots)] (one's defeat stops it) or ('all', slots) for an 'or' of them (only all of theirs does), and the events it
    needs not to have run."""
    units, events = [], []
    if t[0] == 'and':
        for c in t[1]:
            if c[0] == 'and':
                u, ev = _stops(c)
                units += u
                events += ev
            elif c[0] == 'or':
                if c[1] and all(k[0] not in ('and', 'or') and _standing(*k) for k in c[1]):
                    units.append(('all', [k[1][1] for k in c[1]]))
                elif c[1] and all(k[0] not in ('and', 'or') and _left(*k) for k in c[1]):
                    events.append(('left', tuple(k[1][1] for k in c[1])))
            elif _standing(*c):
                units.append(('any', [c[1][1]]))
            elif _left(*c):
                events.append(('left', (c[1][1],)))
            elif _unused(*c):
                events.append(('used', c[1][1]))
            elif c[0] == 'HasOtherScriptRun' and not c[1][2]:
                events.append(c[1][1])
    return units, events


def _body(t, top=True):
    """The tree with only what says the time: no moment, course or flag checks, no waits for earlier steps (`_chain`) and none of what
    stops it (`_stops`); True where nothing is left."""
    if t[0] not in ('and', 'or'):
        name, args = t
        if name in MOMENT_LEAVES or name in COURSE or name == 'CheckEventFlag':
            return True
        if top and (_standing(name, args) or _left(name, args) or _unused(name, args) or name == 'HasOtherScriptRun'):
            return True
        if name == 'HasOtherScriptRun' and not args[2]:
            return True
        return t
    if t[0] == 'and':
        # A unit standing and in an area (Black Market Scheme's fourth slot): the area says it.
        inside = {c[1][1] for c in t[1] if c[0] == 'MovedSpecificUnitInRectangle' and not c[1][0]}
        t = ('and', [c for c in t[1] if not (c[0] not in ('and', 'or') and _standing(*c) and c[1][1] in inside)])
    if t[0] == 'or':
        leaves = [c for c in t[1] if c[0] not in ('and', 'or')]
        if len(leaves) == len(t[1]) and all(c[0] == 'HasOtherScriptRun' and c[1][2] for c in leaves):
            return True    # the routes' copies of one step: `_chain` follows them
        if top and len(leaves) == len(t[1]) and (all(_standing(*c) for c in leaves) or all(_left(*c) for c in leaves)):
            return True    # units of which one must stand: what stops it
    kids = [_body(c, top and t[0] == 'and') for c in t[1]]
    if t[0] == 'or' and True in kids:
        kids = [k for k in kids if k is not True]   # an alternative the time can't say: the others say it
    kids = [k for k in kids if k is not True]
    if not kids:
        return True
    return kids[0] if len(kids) == 1 else (t[0], kids)


# The conditions a time read so far has no words for (`describe`'s 'partial': a unit's note doesn't say such a time).
_UNSAID = []


def _turn_since(b, a, ctx, seen):
    """What a turn counted from an event counts from (TurnNumber's fourth argument: the turn less script variable a[4], `0x544c68`,
    which action 560 sets to the turn as its event runs, `0x549670`): the words of the events that set it, None where it counts from the
    battle's start (a setter the start runs, or none that can run: the variable stays 0), '' where they can't be said."""
    cur = seen[-1] if seen else None
    later = _after(b, cur) if cur is not None else set()
    # (One that waits for this event can't have set it yet: Ambush in the Arena's waves, each counted from the one before.)
    setters = [x for x in b.events if x['num'] != cur and x['num'] not in later
               and any(n == 'Unknown560' and args[0] == a[4] for n, args in x['actions'])]
    if ctx is not None and 'diff' in ctx:
        setters = [x for x in setters if can_run(b, x, ctx)]
    if not setters or any(x['num'] in (ctx or {}).get('ran', ()) or x['trigger'][0] in LOAD_TRIGGERS for x in setters):
        return None
    # One that another setter waits for is overwritten by it (the third wave counts from the second).
    setters = [x for x in setters if not any(y is not x and x['num'] in _before(b, y['num']) for y in setters)]
    # An event that brings units is said as its group, once the groups are known (`resolve_arrivals`): 'Group 2 arrives'.
    words = [_arrival_token(b, x, 'arrives', ctx, seen) if _brings(b, x) else _event_once(b, x['num'], ctx, seen) for x in setters]
    words = [w for w in words if w]
    return _or_words(_compress(words)) if words else ''


# The mark of an arrival a time names by its group (`_turn_since`), the marks between its parts, and its end.
ARRIVAL, ARRIVAL_SEP, ARRIVAL_END = '\x00', '\x02', '\x01'


def _arrival_token(b, e, verb, ctx=None, seen=()):
    """An event that brings units, as its group once the groups are known ('Group 2 arrives', `resolve_arrivals`), else as what sets
    it off."""
    words = _event_once(b, e['num'], ctx, seen, named=False) or 'an earlier arrival'
    return f'{ARRIVAL}{e["num"]}{ARRIVAL_SEP}{verb}{ARRIVAL_SEP}{words}{ARRIVAL_END}'


def _as_arrival(b, e, steps):
    """An event that brings units, where turns are counted from it or its own time counts them from another arrival, as its group's
    arrival ('once Group 2 has arrived'): Ambush in the Arena's waves, each 4 turns after the one before or once every foe is defeated
    after it, the Death Knight after the third."""
    counted = any(n == 'Unknown560' for n, _ in e['actions'])    # turns are counted from it (`_turn_since`)
    if not steps or not _brings(b, e) or not (counted or any(ARRIVAL in (x.get('when') or '') + (x.get('once') or '') for x in steps)):
        return steps
    tok = _arrival_token(b, e, 'has arrived')
    return [{'when': f'Once {tok}', 'once': tok, 'areas': [], 'flags': [], 'stops': ([], []), 'num': e['num']}]


def _named_arrival(step, last):
    """Whether a step is the arrival a later one counts its turns from, said there as its group (`_turn_since`)."""
    return step.get('num') is not None and f"{ARRIVAL}{step['num']}{ARRIVAL_SEP}" in (last.get('when') or '')


def resolve_arrivals(text, labels):
    """A time with the arrivals it names said as their groups ('4 turns after Group 2 arrives'), one with no group as 'an earlier
    arrival'; 'Group 2 arrives or Group 3 arrives' as 'Group 2 or Group 3 arrives'."""
    if not isinstance(text, str) or ARRIVAL not in text:
        return text
    # (Innermost first: what sets an arrival off can name another.)
    mark = re.compile(f'{ARRIVAL}(\\d+){ARRIVAL_SEP}([^{ARRIVAL_SEP}]*){ARRIVAL_SEP}([^{ARRIVAL}{ARRIVAL_END}]*){ARRIVAL_END}')
    while ARRIVAL in text:
        new = mark.sub(lambda m: f'{labels[int(m.group(1))]} {m.group(2)}' if int(m.group(1)) in labels else m.group(3), text)
        if new == text:
            break
        text = new
    return re.sub(r'(Group \d+) arrives or (?=Group \d+ arrives)', r'\1 or ', text)


def _part(b, kind, leaves, phase, at, ctx, seen, any_=False):
    """One clause of a time from conditions of one kind: {'when', 'once', 'areas', 'main'} ('main' 0-2 for one that can open the
    sentence: a turn, units in an area). `any_`: the conditions are alternatives (an 'or''s), not all needed. What it can't say goes
    in `_UNSAID`."""
    if kind == 'turn':
        # TurnNumber (negated, the turn, how it compares: 2 that turn, 3 that turn or later). An event runs once, so 'turn N or later'
        # alone comes on turn N; beside another check it waits for both ('from turn 5, ... with one of your units in the area'). With
        # its fourth argument, turns counted from an event (`_turn_since`): '2 turns after Petra has entered (3, 10)'.
        n = leaves[0][1][1]
        since = _turn_since(b, leaves[0][1], ctx, seen) if leaves[0][1][3] else None
        if since == '':
            _UNSAID.append('TurnNumber')
        elif since:
            k = f"{n} turn{'s' if n != 1 else ''} after {since}" if n else f'the turn {since}'
            return {'when': k[0].upper() + k[1:] + (f', {phase}' if phase else ''),
                    'once': (f"{n} turn{'s have' if n != 1 else ' has'} passed since {since}" if n else k), 'areas': [], 'main': 0,
                    'from': None, 'since': since}
        return {'when': f'Turn {n}' + (f', {phase}' if phase else ''), 'once': f'turn {n} has come', 'areas': [], 'main': 0,
                'from': n if leaves[0][1][2] == 3 else None}
    if kind == 'area':
        # A unit's or a team's: a rectangle (negated, the unit or team, its corners), or one tile (MovedCharacterOnTile and
        # MovedTeamIntoSpace: negated, the unit or team, the tile).
        unit = ('MovedSpecificUnitInRectangle', 'MovedCharacterOnTile', 'MovedCharacterIntoRectangle')

        def rect(n, a):
            if n == 'NonAshenWolvesOnTile':
                return a[1], a[2], a[1], a[2]
            return (a[2], a[3], a[2], a[3]) if n in ONE_TILE else (a[2], a[3], a[4], a[5])

        def whose(n, a):
            # NonAshenWolvesOnTile (590: negated, x, y: `0x544a8c`): one of yours but the Ashen Wolves (persons 1040-1043).
            if n == 'NonAshenWolvesOnTile':
                return 'one of your units other than the Ashen Wolves', False
            if n == 'MovedCharacterIntoRectangle':
                return _person_name(a[1]) or 'a unit', False
            if n in unit:
                return _unit_words(b, a[1]), b.record(a[1])['army'] == 0
            return TEAM_WHO.get(a[1], 'one of your units'), a[1] == 0

        areas = [{'who': 'player' if (n in unit or n == 'NonAshenWolvesOnTile' or a[1] == 0) else 'enemy',
                  'rect': gm.rect_to_app(rect(n, a), b.h)} for n, a in leaves]
        who = _who_words([whose(n, a) for n, a in leaves])
        return {'when': f'{at} {phase} with {who} in {{area}}' if phase else f'As soon as {who} enters {{area}}',
                'once': f'{who} has been in {{area}} {at} {phase}' if phase else f'{who} has entered {{area}}', 'areas': areas,
                'main': 1}
    if kind == 'left':
        # A unit out of a rectangle (MovedSpecificUnitInRectangle's seventh argument, `0x5451b8`, or negated): it has left it (Black
        # Market Scheme's slots, Weathervanes of Fódlan's Annette and Gilbert: Fire Emblem Wiki's 'leave the southeast area').
        areas = [{'who': 'player', 'rect': gm.rect_to_app((a[2], a[3], a[4], a[5]), b.h)} for _, a in leaves]
        who = _who_words([(_person_name(a[1]) or 'a unit', False) if n == 'MovedCharacterIntoRectangle' else
                          (_unit_words(b, a[1]), b.record(a[1])['army'] == 0) for n, a in leaves])
        return {'when': f'{at} {phase} with {who} out of {{area}}' if phase else f'As soon as {who} leaves {{area}}',
                'once': f'{who} has been out of {{area}} {at} {phase}' if phase else f'{who} has left {{area}}', 'areas': areas,
                'main': 1}
    if kind == 'empty':
        # Negated: none of your units there (A Harrowing Escape's first checkpoint, all your units past the first gate).
        areas = [{'who': 'player', 'rect': gm.rect_to_app((a[2], a[3], a[4], a[5]), b.h)} for _, a in leaves]
        return {'when': 'once none of your units is left in {area}', 'once': 'none of your units is left in {area}', 'areas': areas,
                'main': 2}
    words = None
    if kind == 'defeat':
        slots = list(dict.fromkeys(a[1] for _, a in leaves))
        words = _who_falls(b, 'any' if any_ and len(slots) > 1 else 'all', slots)
    elif kind == 'door':
        # CheckDoorOpened: the tile as y x 1000 + x (`0x544ec0`).
        tiles = [b.app(a[1] % 1000, a[1] // 1000) for _, a in leaves]
        words = 'the door at ' + _or_words([f'({x}, {y})' for x, y in tiles]) + ' is opened'
    elif kind == 'used':
        found = []
        for n, a in leaves:
            if n == 'CheckLeverActivated' and not a[0]:
                thing = _used(b, a[1])
                if thing and thing[1]:
                    found.append(thing[0])
                    continue
            elif n == 'InteractedWithTerrain' and a[2]:
                # (negated, the tile as y x 100 + x, whether it's been used)
                x, y = a[1] % 100, a[1] // 100
                if 0 <= x < b.w and 0 <= y < b.h:
                    ax, ay = b.app(x, y)
                    thing = D.text(5502 + b.rows[y][x][0])
                    found.append(f"the chest at ({ax}, {ay}) is opened" if thing == 'Chest' else f"the {thing} at ({ax}, {ay}) is used")
                    continue
            _UNSAID.append(n)
        words = _or_words(found) if found else None
    elif kind == 'range':
        # TeamMovedIntoRangeOf (negated, a unit, a team, a distance, how it compares: `0x547200`, a unit of the team other than it that
        # many tiles away or nearer); UnitMovedIntoRangeOf (negated, a unit, another, a distance, 1 for farther: `0x547020`).
        # TeamMovedIntoRangeOf: any unit of the team so far from the unit, by its comparison (0 <, 1 <=, 2 ==, 3 >=, 4 >);
        # UnitMovedIntoRangeOf: both on the map, that near (`0x547020`), its fifth argument for farther. A record of no unit can't hold.
        near, other = {}, []
        for n, a in leaves:
            if n == 'TeamMovedIntoRangeOf':
                target = _unit_words(b, a[1])
                if not target:
                    continue
                cmp = a[4] if not a[0] else {0: 3, 1: 4, 2: 'ne', 3: 0, 4: 1}[a[4]]
                if cmp in (0, 1):
                    tiles = a[3] - (cmp == 0)
                    if not a[0]:
                        near.setdefault(tiles, ([], []))
                        near[tiles][0].append((TEAM_WHO.get(a[2], 'a unit'), a[2] == 0))
                        near[tiles][1].append(target)
                    else:
                        other.append(f"every {TEAM_NOUN.get(a[2], 'unit')} is within {tiles} tile{'s' if tiles != 1 else ''} of {target}")
                elif cmp in (3, 4):
                    tiles = a[3] + (cmp == 4)
                    if not a[0]:
                        other.append(f"{TEAM_WHO.get(a[2], 'a unit')} is {tiles} or more tiles from {target}")
                    else:
                        other.append(f"no {TEAM_NOUN.get(a[2], 'unit')} is within {tiles - 1} tile{'s' if tiles != 2 else ''} of {target}")
                elif cmp == 2:
                    other.append(f"{TEAM_WHO.get(a[2], 'a unit')} is {a[3]} tiles from {target}")
                else:
                    other.append(f"no {TEAM_NOUN.get(a[2], 'unit')} is {a[3]} tiles from {target}")
                continue
            who, target = _unit_words(b, a[1]), _unit_words(b, a[2])
            if not who or not target:
                continue
            if bool(a[4]) == bool(a[0]):
                near.setdefault(a[3], ([], []))
                near[a[3]][0].append((who, b.record(a[1])['army'] == 0))
                near[a[3]][1].append(target)
            else:
                other.append(f"{who} is more than {a[3]} tile{'s' if a[3] != 1 else ''} from {target}")
        found = [f"{_who_words(whos)} has come within {tiles} tile{'s' if tiles != 1 else ''} of {_or_words(_compress(targets))}"
                 for tiles, (whos, targets) in near.items()] + other
        words = _or_words(found) if found else None
    elif kind == 'battle':
        # DidBattle (360: `0x544e44`): the unit took part in the battle just fought, attacking or attacked; DidBAIsBattle (350: negated,
        # a unit, the one it fought, 300 for anyone). By person: DidBattleCharacterIDs2 (300: negated, a person, another, a third, either
        # way: `0x546830`, as the battle begins, the flags word's bit 1) and DidBattleCharacterIDs (330: negated, a person, another, a
        # third, whether the second fell, -, either way: `0x546b50`, once fought, bit 2); 101 anyone, 0 and 1 Byleth.
        mine = [(n, a) for n, a in leaves if n in ('DidBattle', 'DidBAIsBattle') and not a[0]]
        _UNSAID.extend(n for n, a in leaves if n in ('DidBattle', 'DidBAIsBattle') and a[0])
        who = [_unit_words(b, a[1]) for _, a in mine if a[1] != 300]
        # Every unit of an army the battle starts with, named one by one, is that army (Battle of the Eagle and Lion: 'a unit of the
        # third army has fought', each house's units listed).
        slots = {a[1] for _, a in mine if a[1] != 300}
        start = set(b.start(ctx['diff'])[0]) if ctx is not None and 'diff' in ctx else set()
        for army, words in ((1, 'a foe'), (2, 'a green unit'), (3, 'a unit of the third army')):
            ours = {x for x in start if b.record(x)['army'] == army}
            if len(ours) > 4 and ours <= slots and all(b.record(x)['army'] in (army, NO_ARMY) for x in slots):
                who = [words]
        foes = [_unit_words(b, a[2]) for n, a in mine if n == 'DidBAIsBattle' and a[2] != 300]
        found = []
        if any(who) and (len(who) == len(mine) or len(who) == 1 and len(slots) > 1):
            # (Your named units among your units are one of yours: 'one of your units'.)
            own = {_unit_words(b, x): b.record(x)['army'] == 0 for x in slots}
            w = f"{_who_words([(x, own.get(x, x == 'one of your units')) for x in who if x])} has fought"
            if foes and len(foes) == len([n for n, a in mine if n == 'DidBAIsBattle']):
                w += ' ' + _or_words(_compress([f for f in foes if f]))
            found.append(w)
        elif any(foes):
            # (anyone, a unit): that unit has fought (Chapter 2's and 3's foes).
            found.append(f"{_or_words(_compress([f for f in foes if f]))} has fought")
        for n, a in leaves:
            if n not in ('DidBattleCharacterIDs2', 'DidBattleCharacterIDs'):
                continue
            if a[0] or a[3] != 101:
                _UNSAID.append(n)
                continue
            one, two = _person_name(a[1]), _person_name(a[2])
            fell = n == 'DidBattleCharacterIDs' and a[4]
            if one and two:
                found.append(f"{one} {'has defeated' if fell else 'has fought'} {two}")
            elif one or two:
                found.append(f'{two} is defeated' if fell and two else f"{one or two} {'has defeated a unit' if fell else 'has fought'}")
        words = _or_words(found) if found else None
    elif kind == 'teambattle':
        # TeamDidBattle (450: negated, a team, another, whether the second's unit fell, either way: `0x547790`) and TeamDidBattleAndDefeat
        # (470: negated, a team, a unit, whether it fell, either way: `0x54443c`), of the battle just fought (the attacker the game's
        # +0x3b60, the one attacked +0x3ce0).
        found = []
        for n, a in leaves:
            if a[0]:
                _UNSAID.append(n)
                continue
            other = TEAM_WHO.get(a[2]) if n == 'TeamDidBattle' else _unit_words(b, a[2])
            if not other:
                continue
            verb = ('has defeated' if a[3] else 'has fought') if a[4] else ('has attacked and defeated' if a[3] else 'has attacked')
            found.append(f"{TEAM_WHO.get(a[1], 'a unit')} {verb} {other}")
        words = _or_words(found) if found else None
    elif kind == 'hp':
        # HPPercentage (90: negated, a unit, a share, how it compares: `0x5465b0`, HP x 100 / max HP, 100 only when full, else at most
        # 99); HPPercentageCharacterID (70: the same by person, `0x546180`).
        found = []
        for n, a in leaves:
            who = _unit_words(b, a[1]) if n == 'HPPercentage' else _person_name(a[1])
            if not who:
                continue
            cmp = a[3] if not a[0] else {0: 3, 1: 4, 2: 'ne', 3: 0, 4: 1}[a[3]]
            found.append(f'{who} {_hp_words(cmp, a[2])}')
        words = _or_words(found) if found else None
    elif kind == 'adjacent':
        # IsAdjacentTo (230: negated, a unit, another: `0x546f40`, both on the map, one tile apart).
        found = []
        for n, a in leaves:
            one, two = _unit_words(b, a[1]), _unit_words(b, a[2])
            if one and two:
                found.append(f"{one} {'is not' if a[0] else 'is'} beside {two}")
        words = _or_words(found) if found else None
    elif kind == 'stands':
        # A unit still on the map with HP left (CheckDeathStatus kind 0, or kind 1 negated) beside what an alternative checks.
        who = [w for w in (_unit_words(b, a[1]) for _, a in leaves) if w]
        if who:
            one = len(who) == 1 or any_
            return {'when': f"while {_or_words(who) if any_ else _and_words(who)} {'stands' if one else 'stand'}",
                    'once': f"{_or_words(who) if any_ else _and_words(who)} still {'stands' if one else 'stand'}", 'areas': [],
                    'main': 3}
        words = None
    elif kind == 'slain':
        # IsCharacterIDSlain (60) of a person the battle has no record of (`_converted` reads the rest as CheckDeathStatus).
        found = []
        for n, a in leaves:
            who = _person_name(a[1])
            if who and (a[2], bool(a[0])) in ((1, False), (0, True)):
                found.append(who)
            else:
                _UNSAID.append(n)
        words = f"{_or_words(found)} is defeated" if found else None
    elif kind == 'CheckTeamSurvivors':
        # (negated, a team, -, a number, how it compares: the team's units on the map, `0x5466c0`.)
        found = []
        for n, a in leaves:
            cmp = a[4] if not a[0] else {0: 3, 1: 4, 2: 'ne', 3: 0, 4: 1}[a[4]]
            k, team = a[3], a[1]
            if team not in TEAM_PLURAL:
                _UNSAID.append(n)
            elif k == 0 and cmp in (0, 1, 2) and team:
                found.append({1: 'every foe is defeated', 2: 'every green unit is defeated',
                              3: "every unit of the third army is defeated"}[team])
            elif k == 0 and cmp in (0, 1, 2):
                found.append('none of your units is left')
            else:
                count = {0: f'fewer than {k}', 1: f'at most {k}', 2: f'exactly {k}', 3: f'at least {k}', 4: f'more than {k}',
                         'ne': f'other than {k}'}[cmp]
                one = k == 1 and cmp in (1, 2)
                found.append(f"{count} {TEAM_PLURAL[team] if not one else TEAM_NOUN[team]} {'is' if one else 'are'} left")
        words = _or_words(found) if found else None
    elif kind == 'CheckVariableValue':
        found = []
        for n, a in leaves:
            counted = counter_words(b, a[1])
            if counted and not a[0] and a[3] in (2, 3):
                found.append(f'{a[2]} of the {counted[0]} {counted[1]} have fallen')
                continue
            # Otherwise what each event that adds 1 to the count waits for (To War at Gronder: Hubert's defeat and one more, or a
            # battle with Edelgard): '2 of these have happened: ...'.
            adds = [e for e in b.events if any(x == 'IncrementVariable' and y[0] == a[1] and y[1] == 1 for x, y in e['actions'])]
            items = list(dict.fromkeys(w for w in (_event_once(b, e['num'], ctx, seen) for e in adds
                                                   if ctx is None or can_run(b, e, ctx)) if w))
            how = {3: '', 4: 'more than ', 2: 'exactly '}.get(a[3]) if not a[0] else None
            mine = 'one of your units has '
            yours = list(dict.fromkeys(mine + w[len('Byleth has '):] if w.startswith('Byleth has ') else w for w in items))
            if how is not None and len(yours) == 1 and yours[0].startswith(mine) and len(adds) > 1:
                items = yours
                # Each of your units' own (A Harrowing Escape: so many of your units past the checkpoint).
                found.append(f"{how}{a[2]} of your units have {items[0][len(mine):]}")
            elif items and how is not None and len(items) == len([e for e in adds if ctx is None or can_run(b, e, ctx)]):
                found.append(f"{how}{a[2]} of these {'has' if a[2] == 1 and not how else 'have'} happened: {_or_words(items)}")
            else:
                _UNSAID.append(n)
        words = _or_words(found) if found else None
    elif kind == 'event':
        # (What the events waited for can't say is theirs: their own reading adds it.)
        found = [w for w in (_event_once(b, a[1], ctx, seen) for _, a in leaves) if w]
        words = _or_words(found) if found else None
    if words is None:
        if kind != 'event':
            _UNSAID.append(kind)
        return None
    return {'when': f'once {words}', 'once': words, 'areas': [], 'main': 3}


def _once_and(words):
    """A clause said twice in a row joined by 'and' said once ('A and A and B' as 'A and B'): steps that each wait for the same thing
    (To War at Gronder's waves, each after a battle with the third army)."""
    if not words or ARRIVAL in words:
        return words    # (an arrival named by its group is said whole)
    parts = words.split(' and ')
    keep = []
    for p in parts:
        if keep and (keep[-1] == p or keep[-1].endswith('once ' + p)):
            continue
        keep.append(p)
    return ' and '.join(keep)


def _event_once(b, num, ctx=None, seen=(), named=True):
    """What sets off another event, as a step before a later one ('the Magic Seal at (1, 2) is used'), its areas named by their
    corners; None where it can't be said."""
    other = next((x for x in b.events if x['num'] == num), None)
    if other is None or num in seen:
        return None
    steps, _, _ = _chain(b, other, seen, ctx)
    if named:
        steps = _as_arrival(b, other, steps)
    while len(steps) > 1 and steps[-1].get('bare'):
        steps = steps[:-1]    # a phase's start after what sets it off adds nothing to it (Battle of the Eagle and Lion's third army)
    if not steps or steps[-1]['once'] is None or steps[-1].get('bare'):
        return None
    return _once_and(steps[-1]['once'].replace('{area}', _corners(steps[-1]['areas'])))


def _clause(b, t, phase, at, ctx=None, seen=()):
    """A condition tree (its `_body`) as a time: {'when', 'once', 'areas', 'rank'}, its 'and' as one sentence ('Turn 3, once Bias
    is defeated'), an 'or' of different kinds as alternatives, a turn first, then an area, its first as the time and the others as
    'or once ...' ('At the start of the enemy phase with one of your units in the marked area or once the foe Golem at (16, 15) is
    defeated'); None where nothing in it can be said."""
    if t[0] not in ('and', 'or'):
        t = ('and', [t])
    if t[0] == 'or':
        fams, alts = {}, []
        for c in t[1]:
            f = _family(c)
            if f is None:
                alts.append(('tree', c))
            else:
                fams.setdefault(f, []).append(c)
        alts = [('leaves', x) for x in fams.items()] + alts
        said = []
        for form, x in alts:
            if form == 'tree':
                c = _clause(b, x, phase, at, ctx, seen)
            else:
                p = _part(b, x[0], x[1], phase, at, ctx, seen, any_=True)
                c = _sentence([p], phase, at) if p else None
            if c is not None:
                said.append(c)
        said = [c for k, c in enumerate(said) if c['once'] not in [x['once'] for x in said[:k]]]
        if not said:
            return None
        said.sort(key=lambda c: c['rank'])
        first, rest = said[0], said[1:]
        sep = ', or once ' if ', ' in first['when'] else ' or once '
        return {'when': first['when'] + ''.join(f"{sep}{c['once']}" for c in rest),
                'once': ' or '.join(c['once'] for c in said), 'areas': [a for c in said for a in c['areas']], 'rank': first['rank']}
    fams = {}
    for c in t[1]:
        if c[0] not in ('and', 'or'):
            fams.setdefault(_family(c), []).append(c)
    parts = []
    for f, ls in sorted(fams.items(), key=lambda kv: ORDER.index(kv[0]) if kv[0] in ORDER else len(ORDER)):
        p = _part(b, f, ls[:1] if f == 'turn' else ls, phase, at, ctx, seen)
        if p:
            parts.append(p)
    for c in t[1]:
        if c[0] in ('and', 'or'):
            sub = _clause(b, c, phase, at, ctx, seen)
            if sub is not None:
                parts.append({'when': f"once {sub['once']}", 'once': sub['once'], 'areas': sub['areas'], 'main': 3})
    return _sentence(parts, phase, at)


# The order of an 'and''s clauses: a turn or an area opens the sentence, then defeats, doors and the rest.
ORDER = ['turn', 'area', 'left', 'empty', 'defeat', 'slain', 'door', 'used', 'range', 'adjacent', 'hp', 'battle', 'teambattle',
         'stands']


def _sentence(parts, phase, at):
    """Clauses that all hold as one time: a turn or units in an area opens it ('Turn 3, the enemy phase'), the rest follow ('...,
    once Bias is defeated'); a phase opens one that has neither ('At the start of the enemy phase, once ...')."""
    if not parts:
        return None
    parts = sorted(parts, key=lambda p: p['main'])
    # Two units of the battle just fought (DidBattle each) fought each other: 'one of your units has fought a unit of the third army'.
    fought = [p for p in parts if p['main'] == 3 and not p['areas'] and re.fullmatch(r'.+ has fought', p['once'] or '')]
    if len(fought) == 2:
        one, two = (p['once'][:-len(' has fought')] for p in fought)
        if 'your units' in two and 'your units' not in one:
            one, two = two, one
        parts = [p for p in parts if p not in fought] + [{'when': f'once {one} has fought {two}', 'once': f'{one} has fought {two}',
                                                           'areas': [], 'main': 3}]
    # A turn counted from what another clause says (`_turn_since`) names it there, once (Assault on Enbarr: '2 turns after Dorothea or
    # the foe Warlock at (5, 17) is defeated').
    for p in list(parts):
        if not p.get('since'):
            continue
        for q in list(parts):
            if q is not p and q['once'] and q['once'].replace('{area}', _corners(q['areas'])) == p['since']:
                p['when'] = p['when'].replace(' after ' + p['since'], ' after ' + q['once'])
                p['once'] = p['once'].replace(' since ' + p['since'], ' since ' + q['once'])
                p['areas'] = q['areas'] + p['areas']
                parts.remove(q)
                break
    since = ''
    if len(parts) > 1 and parts[0].get('from'):
        # A turn or later beside something else: that thing from the turn on.
        since, parts = f", from turn {parts[0]['from']}", parts[1:]
    parts = [p for k, p in enumerate(parts) if p['once'] not in [x['once'] for x in parts[:k]]]
    whens = [parts[0]['when']] + [p['when'] if p['main'] == 3 else f"once {p['once']}" for p in parts[1:]]
    if parts[0]['main'] == 3 and phase:
        whens.insert(0, f'{at} {phase}')
    when = whens[0][0].upper() + whens[0][1:] + ''.join(', ' + w for w in whens[1:]) + since
    return {'when': when, 'once': ' and '.join(p['once'] for p in parts) + since.replace(',', ''),
            'areas': [a for p in parts for a in p['areas']], 'rank': min(p['main'] for p in parts)}


def _step(b, e, ctx=None, standing=(), seen=()):
    """One event's own condition (the events it waits for aside): {'when', 'once', 'areas', 'flags', 'stops'}, 'when' None where it
    adds nothing to its time. 'when' says it as the arrival's time, 'once' as a step before a later one; 'stops' are what it checks
    that would stop it (`_stops`). `standing`: units the arrival needs standing, whose defeat as an alternative can't lead to it."""
    t = _tree(_simplify(b, e['conditions'], ctx, standing))
    if t is None:
        return {'when': None, 'once': None, 'areas': [], 'flags': [], 'stops': ([], [])}
    phase = PHASE.get(e['trigger'][0])
    # StartOfTeamPhase (400, the 18000 events') tests another moment than a phase's start (the flags word's bit 12, fired by `0x18bf00`;
    # a phase's start is bit 7, `0x189e24`, which IsStartOfEnemyPhase and StartOfTeamPhase2 test): said as during the phase (README).
    at = 'at the start of'
    flags = []
    for name, args in _flat(t):
        if name == 'IsStartOfEnemyPhase':
            phase = 'the enemy phase'
        elif name == 'IsStartOfPlayerPhase':
            phase = 'your phase'
        elif name in ('StartOfTeamPhase2', 'StartOfTeamPhase') and not args[0] and args[1] in TEAM_PHASE:
            phase = TEAM_PHASE[args[1]]
            if name == 'StartOfTeamPhase':
                at = 'during'
        elif name == 'CheckEventFlag':
            # (negated, the flag, the value it's checked for): whether the event wants the flag set.
            flags.append((args[1], bool(args[2]) != bool(args[0])))
    stops = _stops(t)
    body = _body(t)
    c = None if body is True else _clause(b, body, phase, at, ctx, seen + (e['num'],))
    if c is None:
        if e['trigger'][0] in START_TRIGGERS or not phase:
            return {'when': None, 'once': None, 'areas': [], 'flags': flags, 'stops': stops}
        c = {'when': f'{at[0].upper()}{at[1:]} {phase}', 'once': f'{phase} has begun' if at == 'at the start of' else
             f'{phase} has come', 'areas': [], 'bare': True}
    return {'when': c['when'], 'once': c['once'], 'areas': c['areas'], 'flags': flags, 'stops': stops, 'bare': c.get('bare', False)}


def _root(t):
    """A condition tree without the single-child 'and's around it."""
    while t[0] == 'and' and len(t[1]) == 1 and t[1][0][0] in ('and', 'or'):
        t = t[1][0]
    return t


# Trigger kinds whose events run as a phase starts or ends, and the condition of a moment none of them runs at: each moment's own
# condition is found only under its kinds (IsStartOfEnemyPhase under 13999 and 14000, StartOfTeamPhase under 17999 and 18000,
# DidUnitsTurnEnd, a unit's action ended, under 1999 and 2000), but in one branch of The Great Bridge Coup's Acheron event (README).
PHASE_KINDS = {12999, 13000, 13999, 14000, 17999, 18000}
ACTION_MOMENT = 'DidUnitsTurnEnd'


def _pruned(e):
    """The event as its trigger lets it hold: of an 'or' at the root of its conditions, a branch that tests a moment the event never
    runs at is left out (The Great Bridge Coup's Acheron event, a phase start's: its other branch, after Ladislava's defeat or a
    battle with Ferdinand, wants a unit's action just ended)."""
    t = _root(e['conditions'])
    if t[0] != 'or' or e['trigger'][0] not in PHASE_KINDS:
        return e
    keep = [c for c in t[1] if ACTION_MOMENT not in {n for n, _ in _flat(c)}]
    if not keep or len(keep) == len(t[1]):
        return e
    return dict(e, conditions=('and', [('or', keep)] if len(keep) > 1 else [keep[0]]))


def _waits(t, alt=False):
    """The events a condition tree waits for (HasOtherScriptRun), as (event, whether only as one alternative: an 'or' above it that
    also checks something else, a defeat or an area; an 'or' of waits alone is the routes' copies of one step, Chapter 10's)."""
    if t[0] not in ('and', 'or'):
        name, args = t
        return [(args[1], alt)] if name == 'HasOtherScriptRun' and args[2] else []
    real = t[0] == 'or' and any(n not in COURSE and n != 'HasOtherScriptRun' for c in t[1] for n, _ in _flat(c))
    out = []
    for c in t[1]:
        out += _waits(c, alt or real)
    return out


def _only_defeats(t):
    """The defeats a condition tree checks, where it checks nothing else (None otherwise)."""
    leaves = _flat(t)
    if leaves and all(_defeat(n, a) for n, a in leaves):
        return [a[1] for _, a in leaves]
    return None


def _inline(t, trees):
    """The tree with each wait for an event in `trees` (one that checks nothing but defeats) as that event's own condition."""
    if t[0] in ('and', 'or'):
        return (t[0], [_inline(c, trees) for c in t[1]])
    name, args = t
    if name == 'HasOtherScriptRun' and args[2] and args[1] in trees:
        return trees[args[1]]
    return t


def _wait_groups(t):
    """The events a tree waits for as earlier steps: each it needs alongside the rest a group of one, an 'or' of waits alone a group of
    alternatives (the routes' copies of one step, or two ways to one: Ambush in the Arena's waves, each at an enemy phase from turn 4
    or once every foe is defeated). A wait under an 'or' that also checks something else is an alternative of this step (`_clause`)."""
    if t[0] not in ('and', 'or'):
        return [[t[1][1]]] if t[0] == 'HasOtherScriptRun' and t[1][2] else []
    if t[0] == 'or':
        if all(c[0] == 'HasOtherScriptRun' and c[1][2] for c in t[1]):
            return [[c[1][1] for c in t[1]]]
        return []
    out = []
    for c in t[1]:
        out += _wait_groups(c)
    return out


def _composed(steps):
    """A chain of steps as one ('At the start of the enemy phase, once one of your units has entered the marked areas'), a step that
    names a phase alone said only where nothing else is."""
    last, before = steps[-1], steps[:-1]
    before = [x for k, x in enumerate(before) if x['once'] not in [y['once'] for y in before[:k]] and x['once'] != last['once']
              and not _named_arrival(x, last)]
    said = [x for x in steps if not x.get('bare') and not _named_arrival(x, last)] or steps[-1:]
    said = [x for k, x in enumerate(said) if x['once'] not in [y['once'] for y in said[:k]]]
    return {'when': last['when'] + ''.join(f", once {x['once']}" for x in reversed(before)),
            'once': ' and '.join(x['once'] for x in said), 'areas': [a for x in steps for a in x['areas']], 'flags': [],
            'stops': ([], []), 'bare': all(x.get('bare') for x in steps)}


def _joined(steps_list, word):
    """Several ways to a time ('or'), or several things it needs ('and'), as one step: each way's chain said whole ('Turn 4, the enemy
    phase, or once every foe is defeated'; 'At the start of the enemy phase, once one of your units has entered the marked areas, or
    once Sylvain is defeated'). One way alone keeps its steps (areas numbered by step)."""
    ways = []
    for steps in steps_list:
        if _alike(steps[-1]['once']) not in [_alike(x[-1]['once']) for x in ways]:
            ways.append(steps)
    # A way that names a phase alone (an event of a phase's start that checks nothing else) joins nothing a way that says more.
    if any(not all(x.get('bare') for x in w) for w in ways):
        ways = [w for w in ways if not all(x.get('bare') for x in w)]
    else:
        ways = ways[:1]
    if len(ways) == 1:
        return ways[0]
    if word == 'and':
        # All of them needed: each step said once, whichever way names it (To War at Gronder's waves, each after a battle with the
        # third army).
        flat, said = [], set()
        for w in ways:
            for x in w:
                if not x.get('bare') and _alike(x['once']) not in said:
                    said.add(_alike(x['once']))
                    flat.append(x)
        if len(flat) == 1:
            return flat
        ways = [[x] for x in flat]
    steps = [_composed(w) for w in ways]
    first = steps[0]
    sep = (', or once ' if ', ' in first['when'] else ' or once ') if word == 'or' else ', once '
    return [{'when': first['when'] + ''.join(sep + x['once'] for x in steps[1:]),
             'once': f' {word} '.join(x['once'] for x in steps), 'areas': [a for x in steps for a in x['areas']], 'flags': [],
             'stops': ([], []), 'bare': False}]


def _chain(b, e, seen=(), ctx=None, standing=None):
    """The steps an event's arrival waits on, earliest first, each its own condition (`_step`), with the event flags and what stops
    it: an event waits for another (HasOtherScriptRun) that ran before it. Events at the battle's start lend only their flags; of
    several alternatives (an 'or' of waits) each that says something is said ('..., or once ...'), the routes' copies of one event
    once; several it needs are said together; an event that waits for the arrival of units whose defeat it checks needs nothing more
    said. An event checked only as one alternative of an 'or' isn't a step before it but one of its alternatives (`_clause`); one that
    checks nothing but defeats (Saving Derdriu: either of Hilda's two records; Crimson Flower's Chapter 12: Flayn's, Seteth's and
    Gilbert's) is said by those defeats. A unit the arrival needs standing (`_stops`) makes its defeat, as an earlier step's
    alternative, one that can't lead to it (Capturing Derdriu: turn 4 or Nader's defeat, then only while Nader stands); an earlier
    step that checks nothing but who stands runs at once, and what it checks then stops nothing."""
    e = _pruned(e)
    t = _tree(_simplify(b, e['conditions'], ctx))
    if t is None:
        return [], [], ([], [])
    trees = {}
    ways = {n for group in _wait_groups(t) if len(group) > 1 for n in group}
    for num, _ in _waits(t):
        other = next((x for x in b.events if x['num'] == num), None)
        if other is None or num in seen or num in ways:
            continue
        ot = _tree(_simplify(b, other['conditions'], ctx))
        if ot is not None and ot[1] and _only_defeats(ot):
            trees[num] = ot
    if trees:
        t = _tree(_simplify(b, _inline(t, trees), ctx))
    if t is not None and standing is None:
        standing = tuple(x for _, slots in _stops(t)[0] for x in slots)
    t = _tree(_simplify(b, t, ctx, standing)) if t is not None else None
    if t is None:
        return [], [], ([], [])
    e = dict(e, conditions=t)
    me = _step(b, e, ctx, standing, seen)
    units, events = me['stops']
    groups = _wait_groups(t)
    # A wait that each alternative of another already waits for is said through that one (Ambush in the Arena: the second wave after
    # the first, then 4 turns more or every foe defeated).
    groups = [g for g in groups if not any(h is not g and all(set(g) & _before(b, x) for x in h) for h in groups)]
    if seen and me['when'] is None and not groups:
        units, events = [], []
    elif seen and me['when'] is None:
        # A step that waits and checks nothing but who stands runs as what it waits for does: a unit that brings stands then (Crimson
        # Flower 12: Rhea, arrived on turn 11, before the Golems and the Pegasus Knights).
        brought = {x for group in groups for num in group for x in _brings(b, b.by_num[num]) if num in b.by_num}
        units = [(kind, slots) for kind, slots in units if not set(slots) <= brought]
    dead = {x for _, slots in _deaths(t) for x in slots}
    flags, befores = [], []
    for group in groups:
        ways = []
        for num in dict.fromkeys(group):
            other = next((x for x in b.events if x['num'] == num), None)
            if other is None or num in seen:
                continue
            if dead & {a[1][0] for a in other['actions'] if a[0] in SPAWNS}:
                continue
            sub, sub_flags, (sub_units, sub_events) = _chain(b, other, seen + (e['num'],), ctx, standing)
            sub = _as_arrival(b, other, sub)
            flags += sub_flags
            units, events = units + sub_units, events + sub_events
            if sub:
                ways.append(sub)
        if ways:
            befores.append(_joined(ways, 'or'))
    steps = _joined(befores, 'and') if befores else []
    flags += me['flags']
    if me['when'] is not None:
        steps = steps + [dict(me, num=e['num'])]
    elif steps:
        steps = steps[:-1] + [dict(steps[-1], num=e['num'])]    # what the event waits for is its time
    return steps, flags, (units, events)


def _compress(words):
    """'the Magic Seal at (1, 2) is used or the Magic Seal at (10, 1) is used' as 'the Magic Seal at (1, 2) or (10, 1) is used'."""
    out = []
    for w in dict.fromkeys(words):
        head, sep, rest = w.partition(' at (')
        tile, close, tail = rest.partition(')')
        prev = out[-1] if out else None
        if sep and close and prev and prev[0] == head and prev[2] == tail:
            prev[1].append(f'({tile})')
        else:
            out.append([head, [f'({tile})'] if sep and close else [], tail if sep and close else w])
    return [f"{h} at {_or_words(tiles)}{t}" if tiles else t for h, tiles, t in out]


def _brings(b, ev):
    """The units an event brings onto the map: those it spawns, and those of the script's own it walks in (`reinforcements`)."""
    return {a[1][0] for a in ev['actions'] if a[0] in SPAWNS or (a[0] == 'Walk' and b.record(a[1][0])['scripted'])}


def _after(b, num):
    """An event and every event that waits for it, all the way on."""
    if num not in b.after:
        out, todo = set(), [num]
        while todo:
            n = todo.pop()
            if n in out:
                continue
            out.add(n)
            todo += [x['num'] for x in b.events if any(nm == 'HasOtherScriptRun' and a[2] and a[1] == n
                                                       for nm, a in _flat(x['conditions']))]
        b.after[num] = out
    return b.after[num]


def _leads_to(b, num):
    """The units an event brings, and those of every event that waits for it, all the way on."""
    return {u for n in _after(b, num) for ev in b.events if ev['num'] == n for u in _brings(b, ev)}


def _before(b, num):
    """An event and every event it waits for, all the way back."""
    out, todo = set(), [num]
    while todo:
        n = todo.pop()
        if n in out:
            continue
        out.add(n)
        ev = next((x for x in b.events if x['num'] == n), None)
        if ev is not None:
            todo += [a[1] for nm, a in _flat(ev['conditions']) if nm == 'HasOtherScriptRun' and a[2]]
    return out


def _course_free(t):
    """A condition tree as a key, its difficulty, route and army checks left out: the same event for another difficulty or route."""
    if t[0] in ('and', 'or'):
        kids = [k for k in (_course_free(c) for c in t[1]) if k is not None]
        return json.dumps([t[0], kids])
    return None if t[0] in COURSE else json.dumps(t)


def _alike(words):
    """A time's words as what they name, whatever their order ('turn 4 has come or every foe is defeated')."""
    return frozenset(re.split(r' or | and |, ', words))


def _defeat_ways(b, e, ctx=None):
    """The group's other ways in (the events that bring any of the same units) that check nothing but defeats, besides moments, waits
    and who stands (`_body`), each as (whether all of them are needed, the units): Crimson Flower's Chapter 12, Rhea's 'once Flayn,
    Seteth and Gilbert are defeated'. An event waited for that checks nothing but defeats counts as those defeats (`_chain`)."""
    mine = _brings(b, e)
    out = []
    for x in b.events:
        if x['num'] == e['num'] or not mine & _brings(b, x):
            continue
        t = _tree(_simplify(b, x['conditions'], ctx))
        if t is None:
            continue
        trees = {}
        for num, _ in _waits(t):
            other = next((y for y in b.events if y['num'] == num), None)
            ot = _tree(_simplify(b, other['conditions'], ctx)) if other is not None else None
            if ot is not None and ot[1] and _only_defeats(ot):
                trees[num] = ot
        if trees:
            t = _tree(_simplify(b, _inline(t, trees), ctx))
        body = _body(t) if t is not None else True
        if body is True:
            continue
        body = body if body[0] in ('and', 'or') else ('and', [body])
        if _only_defeats(body):
            deaths = _deaths(body)
            if len(deaths) == 1:
                kind, slots = deaths[0]
                out.append((kind == 'all' or len(set(slots)) == 1, frozenset(slots)))
    return out


def _stop_words(b, e, stops, ctx=None, own=()):
    """What stops an arrival, in words ('Simone is defeated or the Magic Seal at (1, 2) or (10, 1) is used'), or None: a unit it needs
    standing (not one of yours), and another event it needs not to have run, said by what sets that event off (Search for the Chalice's
    Golems: a Magic Seal's group). What only says the group came another way is left out: defeats that are, as a set, another way in
    for it (`_defeat_ways`: Crimson Flower's Chapter 12, Rhea on turn 11 unless 'Gilbert, Flayn and Seteth' fall, the way 'once Flayn,
    Seteth and Gilbert are defeated'), an event that leads to placing any of the same units or follows one that does (said as its own
    time: the routes' and difficulties' copies, an earlier wave, Protecting Garreg Mach's Flayn after the group's other ways). So is
    one that in turn needs this arrival not to have come (two ways the chapter can go: Protecting Garreg Mach's groups, each the first
    of several to come), one that ends the battle, sets off as the arrival does (`own`) or at a phase alone, or can't be said."""
    units, events = stops
    anys = [x for kind, slots in units if kind == 'any' for x in slots]
    groups = [list(slots) for kind, slots in units if kind == 'all' and not set(slots) & set(anys)]
    ways = _defeat_ways(b, e, ctx)
    words = []
    for kind, slots in [('any', anys)] + [('all', g) for g in groups]:
        slots = [x for x in dict.fromkeys(slots) if b.record(x)['army'] not in (0, NO_ARMY)]
        if not slots or ((kind == 'all' or len(slots) == 1), frozenset(slots)) in ways:
            continue
        words.append(_who_falls(b, 'all' if kind == 'all' and len(slots) > 1 else 'any', slots))
    mine = _brings(b, e)
    same = {x['num'] for x in b.events if mine & _brings(b, x)} | {e['num']}
    ends = b.ends()
    related = _before(b, e['num']) | _after(b, e['num'])
    key = _course_free(e['conditions'])
    for x in b.events:
        if _course_free(x['conditions']) == key:
            related |= _after(b, x['num'])     # the same event for another difficulty or route
    own = [_alike(w) for w in own]
    for num in dict.fromkeys(events):
        if isinstance(num, tuple):
            if num[0] == 'left':
                teams = [TEAM_NOUN[t] for t in num[1] if t in TEAM_NOUN]
                if teams:
                    words.append(f"every {' and every '.join(teams)} {'is' if len(teams) == 1 else 'are'} defeated")
            else:
                x, y = num[1] % 100, num[1] // 100
                if 0 <= x < b.w and 0 <= y < b.h:
                    ax, ay = b.app(x, y)
                    thing = D.text(5502 + b.rows[y][x][0])
                    words.append(f"the chest at ({ax}, {ay}) is opened" if thing == 'Chest' else f"the {thing} at ({ax}, {ay}) is used")
            continue
        if num in ends or num == e['num'] or mine & _leads_to(b, num) or _before(b, num) & same:
            continue
        other = next((x for x in b.events if x['num'] == num), None)
        if other is None or any(n == 'HasOtherScriptRun' and not a[2] and a[1] in related for n, a in _flat(other['conditions'])):
            continue    # each needs the other not to have run: two ways the chapter can go, each said as its own group's time
        w = _event_once(b, num, ctx, (e['num'],))
        raw = _event_once(b, num, ctx, (e['num'],), named=False)    # (an arrival said as its group: set off as this one is?)
        if w and _alike(w) not in own and _alike(raw or w) not in own:
            words.append(w)
    return _or_words(_compress(words)) if words else None


def describe(b, e, ctx=None, corners=False):
    """When an event's units arrive: {'text', 'areas', 'flags'}, or None where nothing can be read. A chain of events reads from its
    last step back ('At the start of the enemy phase with one of your units in area 2, once one of your units has been in area 1 at
    the start of your phase'), its areas numbered by step where more than one step has some; 'unless', what stops it ('Simone is
    defeated', `_stop_words`); 'partial', whether it checks something it has no words for (`_UNSAID`). `ctx`: the difficulty, route and army it's read for ({'diff', 'routes', 'recruited', 'ran'})."""
    del _UNSAID[:]
    steps, flags, stops = _chain(b, e, ctx=ctx)
    partial = bool(_UNSAID)
    unless = _stop_words(b, e, stops, ctx, [x['once'].replace('{area}', _corners(x['areas'])) for x in steps])
    # A step that says what a later one does (Chapter 5: a scene, then the units' walks, then the Black Beast, each once Miklan is
    # defeated) is said once.
    keep, seen = [], set()
    for s in reversed(steps):
        key = (_alike(s['once']), json.dumps(s['areas'], sort_keys=True))
        if key not in seen:
            seen.add(key)
            keep.append(s)
    steps = keep[::-1]
    # A turn counted from an earlier step (`_turn_since`) names that step in it, its area outlined: said once (Foreign Land and Sky:
    # '2 turns after Petra has entered the marked area').
    if steps and steps[-1]['when']:
        last = steps[-1]
        steps = [x for x in steps[:-1] if not _named_arrival(x, last)] + [last]
        for x in list(steps[:-1]):
            if x.get('bare') or not x['once']:
                continue
            corner = x['once'].replace('{area}', _corners(x['areas']))
            for word in (' after ', ' since '):
                if word + corner in last['when'] or (last['once'] and word + corner in last['once']):
                    last['when'] = last['when'].replace(word + corner, word + x['once'])
                    last['once'] = last['once'].replace(word + corner, word + x['once']) if last['once'] else last['once']
            if x['once'] in last['when']:
                last['areas'] = x['areas'] + last['areas']
                steps.remove(x)
    if not steps:
        # An event of the battle's start that the start couldn't run waits on something the map can't know there (an event flag:
        # Chapter 4's groups, the Enbarr Infiltration's Death Knight); a check after each action (2000) that waits on a count or a
        # choice comes after an event in the chapter.
        leaves = {n for n, _ in _flat(e['conditions'])}
        if e['trigger'][0] in START_TRIGGERS and (e['trigger'][0] not in (1999, 2000) or leaves & START_LEAVES):
            return {'text': 'At the start of the battle', 'areas': [], 'flags': flags, 'unless': unless, 'once': None,
                    'partial': partial}
        return {'text': 'After an event in the chapter', 'areas': [], 'flags': flags, 'unless': unless, 'once': None,
                'partial': partial}
    with_areas = [s for s in steps if s['areas']]
    numbered = len(with_areas) > 1
    areas = []
    for k, s in enumerate(with_areas, 1):
        name = f'area {k}' if numbered else ('the marked areas' if len(s['areas']) > 1 else 'the marked area')
        if corners:
            name = _corners(s['areas'])
        s['when'] = s['when'].replace('{area}', name)
        s['once'] = s['once'].replace('{area}', name)
        areas += [{**a, 'step': k} if numbered else a for a in s['areas']]
    last, before = steps[-1], [s for s in steps[:-1] if not s.get('bare')]
    text = _once_and(last['when'] + ''.join(f', once {s["once"]}' for s in reversed(before)))
    once = _once_and(last['once'] + ''.join(f', once {s["once"]}' for s in reversed(before)))
    return {'text': text, 'areas': list({json.dumps(a, sort_keys=True): a for a in areas}.values()), 'flags': flags,
            'unless': unless, 'once': None if last.get('bare') and not before else once, 'partial': partial}


def when_text(w):
    """An arrival's time as the map says it (`describe`): the time, the event flags it needs, then what stops it ('Turn 3, the enemy
    phase, unless Simone is defeated first')."""
    if not w:
        return 'After an event in the chapter'
    return w['text'] + ''.join(', ' + f for f in flag_words(w['flags'])) + (f", unless {w['unless']} first" if w['unless'] else '')


def plural(name):
    if name.endswith('Hero'):
        return name + 'es'   # Heroes
    if name.endswith('y') and name[-2:-1] not in ('a', 'e', 'o', 'u'):
        return name[:-1] + 'ies'   # Mercenaries
    return name[:-1] + 'ves' if name.endswith('f') else name + 'es' if name.endswith(('s', 'sh', 'ch')) else name + 's'


def flag_words(flags):
    """What an event flag the battle tests means, where it's traced (data-raw/fe16/README.md)."""
    out = []
    for flag, wanted in dict.fromkeys(flags):
        what = FLAGS.get(flag, f'event flag {flag}')
        out.append(f'if {what}' if wanted else f'unless {what}')
    return out


def reinforcements(b, victory, joiners=None):
    """Groups from the events after the start that place units, per difficulty and merged (gba_maps.one_per_arrival). Units of yours
    an event brings in (Chapter 13's students, back for the reunion) go in `joiners` instead ({event: [joiner]}, from Normal's run)."""
    groups = []
    brought = {}    # {event: the units it brings, as (name, tile)}
    ends = end_events(b)
    spawned = {a[1][0] for e in b.events for a in e['actions'] if a[0] in SPAWNS}
    for d, dname in enumerate(b.diffs):
        placed, ran = b.start(d)
        on_map = b.on_map(d)
        # The start's reinforcement points: a copy each turn, every other turn or every third turn, from turn 1.
        for slot, tile in b.points.items():
            r = b.record(slot)
            u, inv = unit_entry(b, slot, tile, d, victory)
            u['difficulties'] = [dname]
            until, stop_areas = point_until(b, slot, ends, {'diff': d, 'routes': b.house[3], 'recruited': b.army, 'left': b.left})
            when = repeat_words(r['rank'], None) + until
            g = {'_event': ('point', r['rank'], when), 'when': {dname: when}, 'units': [u], '_inv': {dname: [(u, inv)]}}
            if stop_areas:
                g['areas'] = stop_areas
            groups.append(g)
        for e in b.events:
            if e['num'] in ran or e['num'] in ends:
                continue
            # What the event places, where: a spawn at the record's own tile (SpawnUnit walks it in from its own tile), SpawnSpooky at the
            # action's tile (`SPAWNS`: Acheron in The Great Bridge Coup); a Walk of a unit not on the map brings it in to where the walk
            # ends (Chapter 5's Black Beast, on Miklan's tile once he falls).
            at, entry = {}, {}
            for name, args in e['actions']:
                if name in ('SpawnUnit', 'SpawnUnit130') and args[0] not in placed:
                    r = b.record(args[0])
                    at.setdefault(args[0], (r['x'], r['y']))
                    if name == 'SpawnUnit':
                        entry.setdefault(args[0], (args[1], args[2]))
                elif name == 'SpawnSpooky' and args[0] not in placed:
                    at.setdefault(args[0], (args[1], args[2]))
                elif name == 'Walk' and args[0] not in placed and args[0] not in spawned and b.record(args[0])['scripted']:
                    at.setdefault(args[0], (args[1], args[2]))
            if not at:
                continue
            ctx = {'diff': d, 'routes': b.house[3], 'recruited': b.army, 'left': b.left}
            # A student another house's: the event runs only if you recruited them (`ROUTE_ARMY` holds your own).
            extra = list(dict.fromkeys(a[1] for n, a in _flat(e['conditions']) if n == 'IsRecruited' and a[1] not in b.army))
            only_if = []
            if on_course(e['conditions'], ctx) is False:
                if not extra or on_course(e['conditions'], dict(ctx, recruited=tuple(b.army) + tuple(extra))) is False:
                    continue
                only_if = extra
            if _simplify(b, e['conditions'], dict(ctx, recruited=tuple(b.army) + tuple(extra), ran=ran)) is False:
                continue    # it waits for an event that never runs on this difficulty, route and army
            if superseded(b, e, ctx):
                continue    # an earlier event always runs in its place here
            w = describe(b, e, dict(ctx, recruited=tuple(b.army) + tuple(extra), ran=ran, placed=on_map))
            if joiners is not None and d == 0:
                for slot, tile in at.items():
                    r = b.record(slot)
                    if r['army'] != 0 or r['person'] is None:
                        continue
                    j = {'name': D.person_shown_name(r['person']), 'tile': b.app(*tile), 'from': b.app(*entry.get(slot, tile)),
                         'group': f"j{e['num']}", 'when': when_text(w)}
                    if w and w['areas']:
                        j['areas'] = w['areas']
                    if only_if:
                        j['note'] = 'If ' + ' and '.join(D.person_shown_name(p) for p in only_if) +                             (' is' if len(only_if) == 1 else ' are') + ' in your army'
                    # One who comes back unless lost before the battle (it waits for an event testing that, kind 4), and is lost unless
                    # something kept him (`LOST_UNLESS`: Azure Moon's Dedue in The Great Bridge Coup).
                    lost = LOST_UNLESS.get((b.house[0], r['person'])) if b.house in ROUTES else None
                    if lost and any(x[0] == 'HasOtherScriptRun' and not x[1][0] and not x[1][2] and x[1][1] in b.by_num and any(
                            y[0] in ('CheckDeathStatus', 'IsCharacterIDSlain') and y[1][2] == 4 for y in _flat(b.by_num[x[1][1]]['raw']))
                            for x in _flat(e['raw'])):
                        j['note'] = f'If {lost[0]}'
                    joiners.setdefault(e['num'], []).append(j)
            if only_if:
                continue   # a foe an army without that student meets instead stands in for them (`standIn`), not as an arrival
            units = []
            for slot, tile in at.items():
                r = b.record(slot)
                if r['army'] in (0, NO_ARMY):
                    continue
                u, inv = unit_entry(b, slot, tile, d, victory, came=e['num'])
                u['difficulties'] = [dname]
                if b.is_point(slot):
                    # A reinforcement point the event places: its copies come from then on.
                    until, stop_areas = point_until(b, slot, ends, ctx)
                    when = repeat_words(r['rank'], w['text'] if w else 'After an event in the chapter') + until
                    g = {'_event': ('point', r['rank'], e['num']), 'when': {dname: when}, 'units': [u], '_inv': {dname: [(u, inv)]}}
                    areas = list(w['areas']) if w and w['areas'] else []
                    areas += [a for a in stop_areas if a not in areas]
                    if areas:
                        g['areas'] = areas
                    groups.append(g)
                    continue
                units.append((u, inv))
            if not units:
                continue
            when = when_text(w)
            brought.setdefault(e['num'], set()).update((u['name'], tuple(u['tile'])) for u, _ in units)
            g = {'_event': e['num'], 'when': {dname: when}, 'units': [u for u, _ in units], '_inv': {dname: units}}
            if w and w['areas']:
                g['areas'] = w['areas']
            groups.append(g)
    invs = [(g.pop('_inv'), g['_event']) for g in groups]
    merged = gm.one_per_arrival(groups, b.diffs)
    # Each event's group, for the times that count turns from an arrival (`resolve_arrivals`).
    b.arrival_labels = {}
    for num, keys in brought.items():
        g = next((g for g in merged if keys <= {(u['name'], tuple(u['tile'])) for u in g['units']}), None)
        if g:
            b.arrival_labels[num] = g['label']
    for g in merged:
        g['when'] = {d: _counted(w) for d, w in g['when'].items()} if isinstance(g.get('when'), dict) else _counted(g.get('when'))
    return merged, invs


def _resolved(x, labels):
    """A map's entry with every time and note that names an arrival said by its group (`resolve_arrivals`)."""
    if isinstance(x, str):
        return resolve_arrivals(x, labels)
    if isinstance(x, list):
        return [_resolved(v, labels) for v in x]
    if isinstance(x, dict):
        return {k: _resolved(v, labels) for k, v in x.items()}
    return x


def _counted(when):
    """A merged time whose events read alike (each of Search for the Chalice's Golems once the one before it on that tile falls) says
    it once, with how many times: '...; at the start of the enemy phase, once the foe Golem at (6, 2) is defeated (3 times)'."""
    if not isinstance(when, str):
        return when
    parts = when.split('; ')
    # What stops every one of them (Search for the Chalice's Golems: Simone's defeat, a Magic Seal used) is said once, at the end.
    tails = {p[p.index(', unless '):] if ', unless ' in p else '' for p in parts}
    tail = tails.pop() if len(parts) > 1 and len(tails) == 1 else ''
    parts = [p[:len(p) - len(tail)] for p in parts]
    count = {p: parts.count(p) for p in dict.fromkeys(parts)}
    return '; '.join(p if k == 1 else f'{p} ({k} times)' for p, k in count.items()) + tail


def objectives(b, victory, defeat):
    """The tiles the opening marks blue (MakeMapTilesBlue: a rectangle and whether to mark or clear it) where the battle's conditions
    name them: the defended locations a foe takes to win (Chapters 12 and 14, Insurmountable...), or the target destination a unit
    reaches (Rumored Nuptials' Ingrid, Foreign Land and Sky's Petra). The script marks other tiles blue too (Fort Merceus' gates, the
    onager Protecting Garreg Mach's Church Soldier makes for), which no condition names: those aren't objectives."""
    _, ran = b.start(0)
    rects = []
    for e in b.events:
        if e['num'] in ran:
            rects += [a[:4] for n, a in e['actions'] if n == 'MakeMapTilesBlue' and a[4]]
    if 'defended location' in defeat:
        kind, label = 'defend', 'Defended location (the enemy wins by reaching it)'
    elif 'target destination' in victory:
        who = victory.split(' get ')[-1].split(' to the target')[0] if ' get ' in victory else 'your units'
        kind, label = 'arrive', f"Target destination ({'all your units' if who.startswith('all of your units') else who})"
    else:
        return []
    out = []
    for x1, y1, x2, y2 in dict.fromkeys(rects):
        tiles = [b.app(x, y) for y in range(min(y1, y2), max(y1, y2) + 1) for x in range(min(x1, x2), max(x1, x2) + 1)]
        out.append({'type': kind, 'tiles': tiles, 'label': label})
    return out


def repeat_words(rank, first):
    """When a reinforcement point's copies come: from turn 1 ('Turn 1 and every other turn after'), or from the event that places it
    ('Turn 2, then every third turn after')."""
    every = POINT_EVERY[rank]
    if first is None:
        return 'Every turn' if every == 1 else f"Turn 1 and every {'other' if every == 2 else 'third'} turn after"
    return f"{first}, then every {'turn' if every == 1 else 'other turn' if every == 2 else 'third turn'} after"


def point_until(b, slot, ends, ctx):
    """What stops a reinforcement point: the events that take it off the map on this difficulty and route. One that waits only for
    another unit's defeat says whose ('until the foe Wyvern Lord at (30, 26) is defeated', Insurmountable); one that hangs on the
    chapter's other events (Protecting Garreg Mach's fire attack) is 'an event in the chapter'. (words, the areas it names: outlined on
    the map too, as every area a group's time names is)."""
    words, other, areas = [], False, []
    for e in b.events:
        if e['num'] in ends or not any(n == 'RemoveFromMap' and a[0] == slot for n, a in e['actions']):
            continue
        if on_course(e['conditions'], ctx) is False:
            continue
        waits = any(n == 'HasOtherScriptRun' and a[2] for n, a in _flat(e['conditions']))
        deaths = [x for _, slots in _deaths(e['conditions']) for x in slots]
        if not waits and deaths and slot not in deaths:
            step = _step(b, e)
            # An area that stops it is said by its corners, as the group's outlines may hold the areas that bring it in too, and is
            # outlined (Sword and Shield of Seiros: 'one of your units has entered the area from (21, 16) to (29, 21) or the foe Brigand
            # ... is defeated').
            rects = [a['rect'] for a in step['areas']]
            areas += [a for a in step['areas'] if a not in areas]
            where = ' or '.join(f'the area from ({r[0]}, {r[1]}) to ({r[2]}, {r[3]})' for r in rects)
            words.append(step['once'].replace('{area}', where))
        else:
            other = True
    if other:
        words.append('an event in the chapter stops them')
    return ((', until ' + ' or '.join(dict.fromkeys(words))) if words else ''), areas


def looting(b):
    """Units the script sends to take something from the map's tiles, then off the map: Chapter 11's Thieves and Brigands and the Crest
    Stones in the Holy Tomb's walls. MoveToRectangleAI580 sends a unit to work in an area; once the tiles it's after are taken
    (InteractedWithTerrain, the tile as y * 100 + x) MoveToRectangleAI sends it to one tile, and standing there (MovedCharacterOnTile)
    takes it off the map (RemoveFromMap) and adds to a count (IncrementVariable: the count, by how many). {slot: {'tiles', 'exit',
    'count', 'adds', 'thing'}}, the thing named by its tiles' terrain ('Crest Stone')."""
    out = {}
    for e in b.events:
        for name, args in e['actions']:
            if name == 'MoveToRectangleAI580':
                out.setdefault(args[0], {})
    for e in b.events:
        tiles = [a[1] for n, a in _flat(e['conditions']) if n == 'InteractedWithTerrain' and a[2]]
        for name, args in e['actions']:
            if name == 'MoveToRectangleAI' and args[0] in out and tiles and (args[1], args[2]) == (args[3], args[4]):
                out[args[0]].update(tiles=[(t % 100, t // 100) for t in tiles], exit=(args[1], args[2]))
    for e in b.events:
        on = [a for n, a in _flat(e['conditions']) if n == 'MovedCharacterOnTile' and a[1] in out]
        if on and any(a[0] == 'RemoveFromMap' and a[1][0] == on[0][1] for a in e['actions']):
            for name, args in e['actions']:
                if name == 'IncrementVariable':
                    out[on[0][1]].update(count=args[0], adds=args[1])
    out = {k: v for k, v in out.items() if 'tiles' in v}
    for v in out.values():
        kinds = {b.rows[y][x][0] for x, y in v['tiles']}
        assert len(kinds) == 1, kinds
        v['thing'] = D.text(5502 + kinds.pop())
        # What it adds to a count is how many of the tiles it takes: the count is of the things carried off (Chapter 11's Crest Stones;
        # a thief after a chest keeps no count).
        assert 'adds' not in v or v['adds'] == len(v['tiles']), v
    return out


def reward_words(b, e):
    """When a gift the battle's end gives holds: its checks on a count the script keeps ('if none of the 5 green Commoners fall'), on
    how many allies survive, or 'on a count the battle keeps' where the count is more than that; '' where it always holds."""
    t = e['raw']
    vars_ = list(dict.fromkeys(a[1] for n, a in _flat(t) if n == 'CheckVariableValue'))
    out = []
    for var in vars_:
        values = check_range(t, var)
        counted = counter_words(b, var)
        if values is not None and counted:
            n, what = counted
            words = range_words(values, n)
            if words:
                verb = 'falls' if words == '1' else 'fall'
                out.append(f'if {words} of the {n} {what} {verb}' if words != 'none' else f'if none of the {n} {what} fall')
                continue
        out.append('on a count the battle keeps')
    survivors = survivor_words(t)
    if survivors:
        out.append(survivors)
    return ', '.join(dict.fromkeys(out))


def talk_gift(b, e):
    """A gift that waits on a talk in the battle (CheckBattleDialogHappened, 550: record n of the battle's talk list, `D.battle_talks`,
    kind 1 a talk between two persons): (the talk in words, whether it can happen in this battle), or None for a gift that waits on no
    talk. It can where the event can run on some difficulty with this route and army (`can_run`) and both persons can be there:
    Byleth, your army as the maps take it, the leader beside Byleth, or a unit that difficulty can place (Ambush at Ailell's Rodrigue
    comes on Azure Moon alone: Fire Emblem Wiki gives his Sword of Moralta on that route only)."""
    talks = [a[1] for n, a in _flat(e['raw']) if n == 'CheckBattleDialogHappened' and not a[0]]
    if not talks:
        return None
    rows = D.battle_talks(b.s)
    lord = 2 + b.house[2] if b.house in HOUSES else ROUTE_LORD.get(b.house[0])
    pairs = [rows[n][1:] for n in talks if n < len(rows) and rows[n][0] == 1]
    assert len(pairs) == len(talks), (b.s, e['num'], talks)
    possible = False
    for d in range(len(b.diffs)):
        there = {0, 1, lord, *b.army} | {b.record(slot)['person'] for slot in b.on_map(d)}
        if can_run(b, e, b.context(d)) and all(p in there for pair in pairs for p in pair):
            possible = True
    name = lambda p: 'anyone' if p == 9999 else D.person_shown_name(p)  # noqa: E731
    return _and_words([f'{name(a)} talks with {name(c)}' for a, c in pairs]), possible


# Person checks: recruited (IsRecruited), recruited before the timeskip (WasRecruitedPreTimeskip), recruited and dead since
# (CharacterRecruitedButDead): a gift that needs one names the person.
RECRUIT_CHECKS = ('IsRecruited', 'WasRecruitedPreTimeskip', 'CharacterRecruitedButDead')
# A time's first word that isn't a name, lowered when it follows 'if'.
LOWER_FIRST = {'One', 'Every', 'Each', 'At', 'After', 'Turn', 'The', 'A', 'An', 'All', 'No', 'Any', 'Exactly'}


def _won(b, num):
    """Whether an event has run whenever the battle is won: one that ends it in victory (EndMission 0), one every such ending waits on
    (Foreign Land and Sky's closing talk, event 132), or one waiting only on those."""
    if not hasattr(b, '_won_cache'):
        def needs(e):
            # The events an event waits on through its 'and' checks alone.
            out, stack = set(), [e['conditions']]
            while stack:
                t = stack.pop()
                if t[0] == 'and':
                    stack += t[1]
                elif t[0] == 'HasOtherScriptRun' and t[1][2] and not t[1][0]:
                    out.add(t[1][1])
            return out
        wins = [e for e in b.events if any(n == 'EndMission' and not a[0] for n, a in e['actions'])]
        common = None
        for e in wins:
            chain, todo = {e['num']}, list(needs(e))
            while todo:
                k = todo.pop()
                if k not in chain and k in b.by_num:
                    chain.add(k)
                    todo += needs(b.by_num[k])
            common = chain if common is None else common & chain
        won = set(common or ())
        changed = True
        while changed:
            changed = False
            for e in b.events:
                leaves = _flat(e['conditions'])
                if e['num'] not in won and leaves and all((n == 'DidCompleteMap' and not a[0])
                                                          or (n == 'HasOtherScriptRun' and a[2] and not a[0] and a[1] in won)
                                                          for n, a in leaves):
                    won.add(e['num'])
                    changed = True
        b._won_cache = won
    return num in b._won_cache


def _recruit_event(b, num):
    """The person an opening event tests 'is recruited' for when that is all it checks (The Face Beneath's event 3 places Mercedes's
    stand-in), else None."""
    e = b.by_num.get(num)
    if e is None or e['trigger'][0] not in START_TRIGGERS:
        return None
    people = {a[1] for n, a in _flat(e['conditions']) if n in RECRUIT_CHECKS and not a[0]}
    rest = [n for n, a in _flat(e['conditions']) if n not in RECRUIT_CHECKS
            and n not in ('IsStartOfMap', 'StartOfBattleMaybe', 'IsStartOfBattle', 'HasOtherScriptRun')]
    return people.pop() if len(people) == 1 and not rest else None


def battalion_grants(b, part_two=False):
    """What the battle's end gives as battalions (GrantBattalion, action 700: a battalion's number in fixed_data.bin section 11): [(the
    battalion, when, in words)]. Each event's checks besides the battle being won (DidCompleteMap, the end scene's chain) are read as
    atoms: a person in your army (`RECRUIT_CHECKS`, or an opening event that tests only that), or an earlier event (worded as its
    time is, `describe`). Events giving the same battalion are one line: every combination of the atoms under which one of them runs
    (The Enbarr Infiltration gives the Macuil Evil Repelling Co. when Seteth and Flayn both reach the area, and when one of them does:
    'if Seteth ... or Flayn ...'). `part_two`: the battle is fought after the timeskip, where a check for being recruited before it
    is said."""
    ctx = b.context(0)
    grants = {}
    for e in b.events:
        for n, a in e['actions']:
            if n == 'GrantBattalion':
                grants.setdefault(a[0], []).append(e)
    out = []
    for bat, evs in grants.items():
        atoms, before = {}, set()

        def atom(leaf):
            n, a = leaf
            if n in RECRUIT_CHECKS:
                if n == 'WasRecruitedPreTimeskip':
                    before.add(a[1])
                return ('person', a[1]), not a[0]
            if n == 'HasOtherScriptRun':
                p = _recruit_event(b, a[1])
                if p is not None:
                    return ('person', p), bool(a[2]) != bool(a[0])
                return ('event', a[1]), bool(a[2]) != bool(a[0])
            return ('leaf', leaf), True

        def value(t, assign):
            if t[0] in ('and', 'or'):
                vals = [value(c, assign) for c in t[1]]
                return all(vals) if t[0] == 'and' else any(vals)
            n, a = t
            if n == 'DidCompleteMap' and not a[0]:
                return True
            if n == 'HasOtherScriptRun' and a[2] and not a[0] and _won(b, a[1]):
                return True
            key, positive = atom(t)
            return assign[key] == positive
        for e in evs:
            for leaf in _flat(e['conditions']):
                if (leaf[0] == 'DidCompleteMap' and not leaf[1][0]) or (leaf[0] == 'HasOtherScriptRun' and leaf[1][2] and not leaf[1][0]
                                                                        and _won(b, leaf[1][1])):
                    continue
                atoms.setdefault(atom(leaf)[0], None)
        keys = list(atoms)
        holds = []
        for bits in range(1 << len(keys)):
            assign = {k: bool(bits >> i & 1) for i, k in enumerate(keys)}
            if any(value(e['conditions'], assign) for e in evs):
                holds.append(assign)

        def say(key, positive):
            kind, x = key
            if kind == 'person':
                name = D.person_shown_name(x)
                if not positive:
                    return f'{name} is not in your army'
                return f'{name} joined your army before the timeskip' if part_two and x in before else f'{name} is in your army'
            if kind == 'event':
                w = describe(b, b.by_num[x], ctx, corners=True)
                if w is None or w['partial'] or not w['once']:
                    return None
                text = w['once']
                if text.split(' ')[0] in LOWER_FIRST:
                    text = text[0].lower() + text[1:]
                return text if positive else None
            return None
        words = None
        total = 1 << len(keys)
        if len(holds) == total:
            words = ''
        else:
            # A single check, every check, or any one of them.
            for k in keys:
                for pos in (True, False):
                    if words is None and all(h[k] == pos for h in holds) and len(holds) == total // 2:
                        words = say(k, pos)
            if words is None and len(holds) == 1 and all(holds[0][k] for k in keys):
                parts = [say(k, True) for k in keys]
                words = ' and '.join(dict.fromkeys(parts)) if None not in parts else None
            if words is None and len(holds) == total - 1 and all(any(h.values()) for h in holds):
                parts = [say(k, True) for k in keys]
                words = ' or '.join(dict.fromkeys(parts)) if None not in parts else None
            if words is None:
                # What the words can't say: a count the script keeps (War for the Weak: CountUnitsSlain, whose team isn't traced), or
                # another check (Assault on Enbarr's Dorothea, recruited, reaching the Opera's area).
                looked = [t for e in evs for t in _flat(e['raw'])]
                looked += [t for k in keys if k[0] == 'event' for t in _flat(b.by_num[k[1]]['raw'])]
                counted = any(n in ('CountUnitsSlain', 'CheckVariableValue') for n, _ in looked)
                words = 'on a count the battle keeps' if counted else 'on checks the battle makes'
        out.append((bat, ('if ' + words) if words and not words.startswith('on ') else words))
    return out


def count_words(conds, var, thing, total):
    """A gift's checks on a looting count, in words ('if no Crest Stone is carried off the map', 'if 1 to 10 Crest Stones are ...').
    CheckVariableValue: (negated, the count, a value, how it compares: 0 <, 1 <=, 2 ==, 3 >=, 4 >)."""
    lo, hi = 0, total
    for name, args in conds:
        if name != 'CheckVariableValue' or args[1] != var:
            continue
        assert not args[0], args
        v, cmp = args[2], args[3]
        if cmp == 2:
            lo = hi = v
        elif cmp in (0, 1):
            hi = min(hi, v - (cmp == 0))
        else:
            lo = max(lo, v + (cmp == 4))
    things = plural(thing)
    if hi == 0:
        return f'if no {thing} is carried off the map'
    if lo == hi:
        return f'if all {total} {things} are carried off the map' if lo == total else f'if {lo} {things} are carried off the map'
    if hi == total:
        return f'if {lo} or more {things} are carried off the map'
    return f'if {lo} to {hi} {things} are carried off the map'


def _no_unit(r):
    """Whether a record places no unit (no person and no class)."""
    return r['person'] is None and r['class'] is None


def counter_words(b, var):
    """What a count the battle's script keeps counts, where every event that adds to it waits only on one unit's defeat (True
    Chivalry's villagers): 'of the 5 Commoners (green) that fall'; None where it counts more than that."""
    slots = []
    for e in b.events:
        for name, args in e['actions']:
            if name != 'IncrementVariable' or args[0] != var:
                continue
            leaves = [x for x in _flat(e['conditions']) if x[0] != 'HasOtherScriptRun']
            # (Records of another house's table, or of no unit, aren't in this battle: To War at Gronder's, one per house; an event that
            # counts none of them never runs.)
            here = [x for x in leaves if not (_defeat(*x) and (x[1][1] // 100 != b.table or _no_unit(b.record(x[1][1]))))]
            if not here and leaves and all(_defeat(*x) for x in leaves):
                continue
            if len(here) != 1 or not _defeat(*here[0]) or args[1] != 1:
                return None
            slots.append(here[0][1][1])
    if not slots:
        return None
    units = [b.record(x) for x in slots]
    armies = {u['army'] for u in units}
    if len(armies) != 1:
        return None
    side = {1: 'foe ', 2: 'green ', 3: 'third army '}.get(armies.pop(), '')
    names = [D.person_shown_name(u['person']) if is_person(u) else
             class_name(unit_class(u)) for u in units]
    if len(set(names)) == 1:
        return len(slots), f'{side}{plural(names[0])}'
    # Of different kinds (Chapter 3's Catherine and two Myrmidons): named, as many of each.
    count = {n: names.count(n) for n in dict.fromkeys(names)}
    parts = [n if k == 1 else f'{k} {plural(n)}' for n, k in count.items()]
    return len(slots), f"{side}units ({', '.join(parts[:-1])} and {parts[-1]})"


def check_range(t, var):
    """The values of a count a condition tree accepts, as a set (CheckVariableValue: negated, the count, a value, how it compares:
    0 <, 1 <=, 2 ==, 3 >=, 4 >; an 'or' of them joins their sets), or None where it doesn't check the count."""
    if t[0] in ('and', 'or'):
        sets = [x for x in (check_range(c, var) for c in t[1]) if x is not None]
        if not sets:
            return None
        out = set(sets[0])
        for x in sets[1:]:
            out = out | x if t[0] == 'or' else out & x
        return out
    name, args = t
    if name != 'CheckVariableValue' or args[1] != var or args[0]:
        return None
    v, cmp = args[2], args[3]
    return {n for n in range(0, 100) if [n < v, n <= v, n == v, n >= v, n > v][cmp]}


def range_words(values, top):
    """'none', '1 or 2', '3 to 5', 'all 5'."""
    vals = sorted(n for n in values if n <= top)
    if not vals:
        return None
    lo, hi = vals[0], vals[-1]
    if hi == 0:
        return 'none'
    if lo == hi:
        return f'all {top}' if lo == top else str(lo)
    if hi == top and lo > 0:
        return f'{lo} or more'
    return f'{lo} or {hi}' if hi == lo + 1 else f'{lo} to {hi}'


def survivor_words(t):
    """A reward's check on how many of a team are left (CheckTeamSurvivors: negated, the team, -, a number, how it compares): 'if at
    least 4 green units survive'."""
    for name, args in _flat(t):
        if name == 'CheckTeamSurvivors' and not args[0] and args[1] in (0, 2):
            n, cmp = args[3], args[4]
            who = 'of your units' if args[1] == 0 else 'green units'
            word = {3: f'at least {n}', 4: f'more than {n}', 2: f'exactly {n}', 1: f'at most {n}', 0: f'fewer than {n}'}[cmp]
            return f'if {word} {who} survive'
    return None


def defeat_text(b, house):
    """The battle's lose condition, the route's own (`DEFEAT_FIELD`: the Black Eagles' house plays Silver Snow's until the routes
    part; Crimson Flower's falls back on it where it has none). A battle every house plays alike says it once for all three, the leader
    as 'your house leader (Edelgard, Dimitri or Claude)'."""
    texts = [clean(D.text(11906 + b.scen['raw'][41 + k])) for k in range(3)]
    if house is not None:
        v = b.scen['raw'][DEFEAT_FIELD[house[3][0]]] or b.scen['raw'][41]
        return clean(D.text(11906 + v))
    forms = {t.replace(LORDS[2 + k], '{lord}') for k, t in enumerate(texts)}
    assert len(forms) == 1, texts
    return forms.pop().replace('{lord}', 'your house leader (Edelgard, Dimitri or Claude)')


def shared_check(s):
    """A battle every house plays alike is one map: each house's start and arrivals are the same but for its leader (`LORDS`), who
    stands on the same tile."""
    seen = []
    for house in HOUSES:
        b = Battle(s, house)
        starts = []
        for d in range(len(DIFFS)):
            placed, _ = b.start(d)
            starts.append(sorted((-1 if b.record(slot)['person'] in LORDS and b.record(slot)['army'] == 0 else slot, tile)
                                 for slot, tile in placed.items()))
        rein, _ = reinforcements(b, b.scen['victory'])
        groups = sorted(json.dumps([g.get('when'), g.get('areas'), sorted(json.dumps(u, sort_keys=True) for u in g['units'])])
                        for g in rein)
        seen.append((json.dumps(starts), json.dumps(groups)))
    assert len(set(seen)) == 1, f'chapter {s} differs by house beyond its leader'


# The auxiliary battles (scenarios 61-85, the free days' Battle menu; 81-85 the Expansion Pass's): which part of the game offers each,
# from Fire Emblem Wiki's list of auxiliary battle maps by location (the days the game offers each on aren't traced: README). 'I' Part I
# only, 'II' Part II only, both otherwise. The battles fought against monsters alone are where rare monsters are sighted.
AUX = range(61, 86)
AUX_PART = {61: 'I', 72: 'II', 73: 'II', 74: 'II', 75: 'II', 76: 'II', 77: 'II', 79: 'II', 80: 'II', 84: 'II', 85: 'II'}
AUX_DLC = range(81, 86)
# The Rusted weapons a rare monster drops (Fire Emblem Wiki): the King of Fangs a sword or gauntlets, the King of Wings a sword or a
# bow, the King of Beasts a lance or an axe; each the one forged into a silver weapon, or once the one forged into a legendary one.
RARE_DROPS = {96: 'Fangs or Wings', 98: 'Fangs or Wings', 116: 'Fangs', 117: 'Fangs', 111: 'Wings', 113: 'Wings',
              101: 'Beasts', 103: 'Beasts', 106: 'Beasts', 108: 'Beasts'}
LEGENDARY_RUSTED = (98, 103, 108, 113, 117)


# The DLC's paralogues (their battles in the DLC's archive): when each can be fought, from Fire Emblem Wiki (no script read so far opens
# them: README), and what each needs. Black Market Scheme and A Cursed Relic in Chapters 7 or 8 to 11 for every house; The Secret
# Merchant in Chapters 9 to 11 for the Blue Lions and Golden Deer, 13 to 17 on Crimson Flower, never for the Black Eagles otherwise.
DLC_PARALOGUES = {
    93: ({r: (7, 11, []) for r in ('cf', 'ss', 'am', 'vw')}, 'Balthus or Hapi in your army'),
    94: ({r: (8, 11, []) for r in ('cf', 'ss', 'am', 'vw')}, 'Yuri or Constance in your army'),
    97: ({'cf': (13, 17, []), 'am': (9, 11, []), 'vw': (9, 11, [])}, 'Anna in your army (and Jeritza on Crimson Flower)'),
}


# The persons a paralogue is about who aren't units of yours: Rhea (Eternal Guardian) and Sothis (Tales of the Red Canyon).
NOT_IN_ARMY = (36, 37)
# DeathFlag (condition 1190: negated, a person, a kind, a value; `0x545754` -> `0x547d50`, the kinds by the table at `0xd171ac`) reads
# the person's status byte (+0xac of their unit in your army's list): kinds 0, 1 and 4 its death bits (2 and 3, set by `0x414700` with
# the chapter they fell in), kinds 2 and 3 bits 0 and 1, which a join sets (0x3d7720's `orr #3`) and a leave clears bit 0 of (the time
# skip, `0x3d91b0`; Dedue's departure, `0x68d870`): in your army. Dividing the World tests kinds 2 and 3 for Hilda.
DEATH_IN_ARMY = (2, 3)
SUPPORT_RANK = {1: 'C', 2: 'B', 3: 'A', 4: 'S'}
# The flags the paralogue script tests, where they're traced: Crimson Flower's Protecting Garreg Mach (its events 137 and 138, battle
# flags 0 and 1 set when Seteth and Flayn are defeated) sets 68 and 69.
PARALOGUE_FLAGS = {(68, 69): 'Seteth and Flayn both fell in Protecting Garreg Mach (Crimson Flower\'s Chapter 15)'}


def _script_holds(t, route, chapter):
    """The paralogue script's condition by its route and chapter checks (ChapterSelect: negated, a chapter, how it compares); None for
    anything else (a support, a flag)."""
    if t[0] in ('and', 'or'):
        return _group(t[0], [_script_holds(c, route, chapter) for c in t[1]])
    name, args = t
    if name == 'Route':
        res = args[1] == route
        return (res if args[2] else not res) if not args[0] else not (res if args[2] else not res)
    if name == 'ChapterSelect':
        v, cmp = args[1], args[2]
        res = [chapter < v, chapter <= v, chapter == v, chapter >= v, chapter > v][cmp]
        return not res if args[0] else res
    return None


_TALKS = {}


def recruit_talks():
    """{person: [the condition each recruit talk of the monastery's script is offered under]}: its RecruitTalk events (the person, then
    four text numbers), each with the checks of the group heads above it. The eighteen students of the other houses have no checks;
    Catherine, Cyril, Shamir, Hanneman, Manuela, Alois and Hilda have route and chapter checks; the lords, Hubert and Dedue have none."""
    if not _TALKS:
        events = D.parse_events(D.archive_file(D.PARALOGUE_SCRIPT))
        heads = {e['num']: e for e in events if e['trigger'][1] & 1}
        for e in events:
            if e['off']:
                continue
            conds, h = [e['conditions']], heads.get(e['trigger'][2])
            while h is not None:
                conds.append(h['conditions'])
                h = heads.get(h['trigger'][2])
            for name, args in e['actions']:
                if name == 'RecruitTalk':
                    _TALKS.setdefault(args[0], []).append(('and', conds))
    return _TALKS


HOUSE_OF = {'be': 'be', 'bl': 'bl', 'gd': 'gd', 'cf': 'be', 'ss': 'be', 'am': 'bl', 'vw': 'gd'}
# The route the monastery's script tests (Route): a house's in White Clouds (the Black Eagles' is Silver Snow's, 0), a route's own from
# Chapter 12.
ROUTE_NUMBER = {'be': D.SILVER_SNOW, 'bl': D.AZURE_MOON, 'gd': D.VERDANT_WIND, 'cf': D.CRIMSON_FLOWER, 'ss': D.SILVER_SNOW,
                'am': D.AZURE_MOON, 'vw': D.VERDANT_WIND}


def _route_number(key, chapter):
    return ROUTE_NUMBER[key if chapter >= PART_TWO else HOUSE_OF[key]]


def in_army(p, key, chapter):
    """Whether a person is surely in your army in the battle of `chapter` on a house or route (`key`): a house's own student in White
    Clouds, the route's army from Chapter 12 (`ROUTE_ARMY`), or one who has joined on their own by then (`STORY_JOINS`)."""
    if key not in HOUSE_OF:
        return False
    if chapter >= TIME_SKIP and (key, p) in LOST_UNLESS:
        return False    # away from the time skip, and perhaps lost (Dedue on Azure Moon)
    if chapter >= PART_TWO and key in ROUTE_ARMY:
        return p in ROUTE_ARMY[key]
    if p in STUDENTS[HOUSE_OF[key]]:
        return True
    first, routes = STORY_JOINS.get(p, (None, ()))
    return first is not None and first <= chapter and any(HOUSE_OF[r] == HOUSE_OF[key] for r in routes)


def can_have(p, key, chapter):
    """Whether a person can be in your army in the battle of `chapter` on a house or route: surely (`in_army`), or by a recruit talk of
    the monastery's script whose route and chapter checks hold by then (`recruit_talks`); never a student of another house no talk
    recruits (Dedue, Hubert, the lords). None where no file read says (the DLC's people), and for a battle of no house (Cindered
    Shadows)."""
    if key not in HOUSE_OF:
        return None
    if in_army(p, key, chapter):
        return True
    if (key, p) in LOST_UNLESS:
        return chapter >= LOST_UNLESS[(key, p)][1]    # back in that battle, if he wasn't lost
    talks = recruit_talks().get(p)
    if talks:
        return any(_script_holds(c, _route_number(key, ch), ch) for c in talks for ch in range(1, chapter + 1))
    if any(p in people for people in STUDENTS.values()):
        return False
    return None


def paralogue_windows():
    """When each paralogue can be fought on each route (the monastery script `D.PARALOGUE_SCRIPT`: SetParalogueAvailability opens or
    closes it, by the chapter the calendar is in, the route and, for some, a support or a flag). {scenario: {route key: (first chapter,
    last chapter, [what else it needs])}}: open from the first chapter a script opens it in until one closes it. A route counts as its
    house's until Chapter 12 (the scripts number the Black Eagles' as Silver Snow's, 0, until the routes part)."""
    events = D.parse_events(D.archive_file(D.PARALOGUE_SCRIPT))
    heads = {e['num']: e for e in events if e['trigger'][1] & 1}
    found = {}
    for e in events:
        conds, h = [e['conditions']], heads.get(e['trigger'][2])
        while h is not None:
            conds.append(h['conditions'])
            h = heads.get(h['trigger'][2])
        for name, args in e['actions']:
            if name == 'SetParalogueAvailability':
                found.setdefault(args[0], []).append((args[1], ('and', conds)))
    house_route = {'cf': D.SILVER_SNOW, 'ss': D.SILVER_SNOW, 'am': D.AZURE_MOON, 'vw': D.VERDANT_WIND}
    persons = dict(D.paralogues())
    out = {}
    for s, evs in found.items():
        people = [p for p in persons.get(s, ()) if p not in NOT_IN_ARMY]
        for key, label, _, (route,) in ROUTES:
            last = max(k for k, x in enumerate(D.flow(route)) if x is not None)
            at = lambda ch: route if ch >= PART_TWO else house_route[key]  # noqa: E731

            def manned(ch, c):
                """The paralogue check (0x3f10c0) wants its persons in your army, either of two before the time skip and both after
                it, and a DeathFlag of kind 2 or 3 (the person's in-army bits, `DEATH_IN_ARMY`) that person too: whether they can be,
                on this route by this chapter (`can_have`; what no file says counts as can)."""
                must = [a[1] for n, a in _flat(c) if n == 'DeathFlag' and a[2] in DEATH_IN_ARMY and a[3] and not a[0]]
                ok = [can_have(p, key, ch) is not False for p in people]
                some = all(ok) if ch >= TIME_SKIP else any(ok) or not ok
                return some and all(can_have(p, key, ch) is not False for p in must)
            opened = [ch for ch in range(last + 1)
                      if any(v and _script_holds(c, at(ch), ch) is not False and manned(ch, c) for v, c in evs)]
            if not opened:
                continue
            first = opened[0]
            closed = [ch for ch in range(first + 1, last + 1) if any(not v and _script_holds(c, at(ch), ch) for v, c in evs)]
            end = closed[0] - 1 if closed else last
            needs = []
            for v, c in evs:
                if v and _script_holds(c, at(first), first) is not False:
                    needs += [x for x in _flat(c) if x[0] not in ('Route', 'ChapterSelect')]
            out.setdefault(s, {})[key] = (first, end, list(dict.fromkeys(needs)))
    return out


def needs_words(needs, persons, routes, windows):
    """A paralogue's requirements in words: its persons in your army where a route's army may lack them (the paralogue check, 0x3f10c0:
    either of two before the time skip, both after it; a DeathFlag of kind 2 or 3 that person besides, `DEATH_IN_ARMY`), a support
    level, someone alive (DeathFlag's other kinds), a flag."""
    out = []
    people = [p for p in persons if p not in NOT_IN_ARMY]
    must = list(dict.fromkeys(a[1] for n, a in needs if n == 'DeathFlag' and a[2] in DEATH_IN_ARMY and a[3] and not a[0]))
    names = lambda ps: _and_words([D.person_shown_name(p) for p in ps])  # noqa: E731

    def lacking(p, at):
        """Whether a route may not have the person in your army at its chapter in `at` ({route: chapter})."""
        return any(not in_army(p, r, ch) for r, ch in at.items())
    early = {r: windows[r][0] for r in routes if windows[r][0] < TIME_SKIP}
    late = {r: max(windows[r][0], TIME_SKIP) for r in routes if windows[r][1] >= TIME_SKIP}
    said, either, words = [], False, ''
    if early:
        # Either person will do, unless a route always has one; a DeathFlag's person must be there besides (Dividing the World's Hilda,
        # one of its two, so she alone).
        said = [p for p in must if lacking(p, early)]
        either = bool(people) and not set(must) & set(people) and all(lacking(p, early) for p in people)
        words = ', '.join(x for x in (names(said) if said else '', _or_words([D.person_shown_name(p) for p in people]) if either else '')
                          if x)
    after = [p for p in dict.fromkeys(people + must) if lacking(p, late)] if late else []
    extra = [p for p in after if either or p not in said]
    if words and extra and not either:
        out.append(f'{words} in your army, and {names(extra)} too from Chapter {TIME_SKIP}')
    elif words and extra:
        out.append(f'{words} in your army, and from Chapter {TIME_SKIP} {names(after)}')
    elif words:
        out.append(f'{words} in your army')
    elif after:
        out.append(f'{names(after)} in your army' + (f' from Chapter {TIME_SKIP}' if early else ''))
    flags = []
    for name, args in needs:
        if name == 'Characters' and not args[0]:
            a, b = D.person_shown_name(args[1]), D.person_shown_name(args[2])
            out.append(f'{a} and {b} at support {SUPPORT_RANK.get(args[3], args[3])} or above')
        elif name == 'DeathFlag' and args[3] and args[2] not in DEATH_IN_ARMY:
            out.append(f'{D.person_shown_name(args[1])} alive')
        elif name == 'CheckEventFlag':
            flags.append(args[1])
    for key, words in PARALOGUE_FLAGS.items():
        if set(key) <= set(flags):
            out.append(f'unless {words}')
    out = list(dict.fromkeys(out))
    return out


def window_words(windows, routes):
    """'Can be fought in the months of Chapters 8 to 10' (every route alike), or each route's own range."""
    names = {key: label for key, label, _, _ in ROUTES}
    ranges = {r: windows[r][:2] for r in routes}
    span = lambda a, b: f'Chapter {a}' if a == b else f'Chapters {a} to {b}'  # noqa: E731
    if len(set(ranges.values())) == 1:
        a, b = next(iter(ranges.values()))
        return f'Can be fought in the month of {span(a, b)}' if a == b else f'Can be fought in the months of {span(a, b)}'
    parts = [f'{span(*ranges[r])} on {names[r]}' for r in routes]
    return 'Can be fought in the months of ' + ', '.join(parts[:-1]) + ' and ' + parts[-1]


def _signature(b):
    """A battle's units at the start and its arrivals, its leader as -1: what tells two routes' copies apart."""
    starts = []
    for d in range(len(DIFFS)):
        placed, _ = b.start(d)
        starts.append(sorted((-1 if b.record(slot)['person'] in LORDS and b.record(slot)['army'] == 0 else slot, tile)
                             for slot, tile in placed.items()))
    rein, _ = reinforcements(b, b.scen['victory'])
    return json.dumps([starts, sorted(json.dumps([g.get('when'), g.get('areas'), sorted(json.dumps(u, sort_keys=True)
                                                                                         for u in g['units'])]) for g in rein)])


def paralogue_plan():
    """Each paralogue the story has (38-60): the routes that can fight it, each fought as its house's battle where it opens in White
    Clouds, as its route's after; routes that fight it alike (but for their leader) share one map. The persons it's about count as in
    your army (the game opens a paralogue only with them)."""
    windows = paralogue_windows()
    for s, (w, _) in DLC_PARALOGUES.items():
        windows[s] = w
    persons = dict(D.paralogues())
    lines = {key: line for line in ROUTES for key in [line[0]]}
    house_of = {'cf': HOUSES[0], 'ss': HOUSES[0], 'am': HOUSES[1], 'vw': HOUSES[2]}
    out = []
    for s in sorted(windows):
        routes = list(windows[s])
        groups = {}
        for r in routes:
            line = house_of[r] if windows[s][r][0] < PART_TWO else lines[r]
            sig = _signature(Battle(s, line, persons.get(s, ())))
            groups.setdefault(sig, []).append(r)
        for keys in groups.values():
            line = house_of[keys[0]] if windows[s][keys[0]][0] < PART_TWO else lines[keys[0]]
            out.append({'s': s, 'keys': keys, 'line': line, 'windows': windows[s], 'persons': persons.get(s, ()),
                        'id': f'fe16-p{s}' if len(groups) == 1 else f'fe16-p{s}-{keys[0]}'})
    return out


def plan_lines(plan):
    """The houses or routes a shared paralogue is fought as: its house where it opens in White Clouds (Crimson Flower and Silver Snow
    are both the Black Eagles' there), its route after."""
    house_of = {'cf': HOUSES[0], 'ss': HOUSES[0], 'am': HOUSES[1], 'vw': HOUSES[2]}
    out = []
    for k in plan['keys']:
        line = house_of[k] if plan['windows'][k][0] < PART_TWO else next(x for x in ROUTES if x[0] == k)
        if line not in out:
            out.append(line)
    return out


def line_lord(line):
    """The leader beside Byleth for a house (White Clouds) or route (Silver Snow has none)."""
    if line in HOUSES:
        return LORDS[2 + line[2]]
    return LORDS.get(ROUTE_LORD[line[0]])


def random_foe(e, u):
    """An auxiliary battle's foe as the map shows it: where it stands, a monster or a soldier, nothing about its class or gear (the game
    picks them each time); its commander still drops what its record does."""
    monster = e.get('size') or e.get('bars')
    e['name'] = 'Random monster' if monster else 'Random foe'
    e['note'] = 'Class, level and items picked when the battle starts' + ('; its commander' if u['rank'] == 0 else '')
    e.pop('carries', None)
    e.pop('steal', None)
    drops = [d for d in e.get('drops', []) if d not in [D.weapon_label(w) for w in range(500)]]
    if drops:
        e['drops'] = drops
    else:
        e.pop('drops', None)
    if e['type'] in ('boss', 'named'):
        e['type'] = 'enemy'
    e['generic'] = True


def leader_words(lines):
    """Whoever leads beside Byleth for these houses or routes: one leader by name, else 'Your house leader (Edelgard, Dimitri or
    Claude)' for the houses, 'Your leader (Dimitri or Claude)' for routes."""
    names = list(dict.fromkeys(n for n in (line_lord(x) for x in lines) if n))
    if len(names) == 1:
        return names[0]
    who = 'Your house leader' if all(x in HOUSES for x in lines) else 'Your leader'
    return f"{who} ({', '.join(names[:-1])} or {names[-1]})"


def merged_defeat(b, lines):
    """A shared paralogue's lose condition: the houses' or routes' own where they agree, the leader as `leader_words` where only the
    leader differs, else each one's in turn."""
    texts = {x[1]: defeat_text(b, x) for x in lines}
    if len(set(texts.values())) == 1:
        return next(iter(texts.values()))
    forms = set()
    for x in lines:
        lord = line_lord(x)
        forms.add(texts[x[1]].replace(lord, '{lord}') if lord else texts[x[1]])
    if len(forms) == 1 and '{lord}' in next(iter(forms)):
        words = leader_words(lines)
        return forms.pop().replace('{lord}', words[0].lower() + words[1:])
    return '; '.join(f'{t} ({label})' for label, t in texts.items())


def recruited_words(p):
    """When a stand-in takes a student's place: the student recruited into your house before the battle (a stand-in's `when`, read
    after 'if')."""
    return f'you recruited {D.person_shown_name(p)} into your house before this battle'


def swapped_later(b, m, victory, keys=None):
    """A foe the script leaves out once you've recruited them, where no stand-in takes their tile at the start (`standIn`): the events
    that test the student recruited (`RECRUIT_CHECKS`) bring other foes instead, later or elsewhere (Verdant Wind's To War at Gronder: a
    Kingdom General for Ingrid in the third army's phase; Crimson Flower's Siege of Arianrhod: a Kingdom General beside Ingrid's tile),
    or take the student off the map. The student's note says so, on the map and among the reinforcements (the user's call: the map
    still shows the student, and says the battle may differ). Not for one no house or route fighting it can have recruited by then
    (`could_join`: Crimson Flower's Catherine, Verdant Wind's Dedue), nor one who left at the time skip (`LEFT_AT_TIMESKIP`), whom the
    battle never counts as recruited."""
    units = m['units'] + [u for g in m.get('reinforcements', []) for u in g['units']]
    tested = dict.fromkeys(a[1] for e in b.events for n, a in _flat(e['raw']) if n in RECRUIT_CHECKS and not a[0])
    for p in tested:
        if p in b.army or p in LORDS or p in (0, 1) or p in b.left or not could_join(p, keys):
            continue
        name = D.person_shown_name(p)
        mine = [u for u in units if u['name'] == name and u['type'] != 'ally' and not u.get('standIn')]
        if not mine or not any(b.record(x)['army'] in (1, 3) for x in _person_slots(b, p)):
            continue
        # What the events that test the student recruited bring, each foe once (several events bring the same record at different
        # moments or on different difficulties), and whether one takes the student off the map.
        brought, out, absent = {}, False, False
        slots = set(_person_slots(b, p))
        def positive(e):
            return any(n in RECRUIT_CHECKS and not a[0] and a[1] == p for n, a in _flat(e['raw']))
        for e in b.events:
            # Placed only while not recruited, by the check itself or by an event that waits for its recruited branch not to have run
            # (Verdant Wind's Gronder: Dedue, once event 17 hasn't run; that event's Fortress Knight is of no army, never placed).
            unless = any(n in RECRUIT_CHECKS and a[0] and a[1] == p for n, a in _flat(e['raw'])) or any(
                n == 'HasOtherScriptRun' and not a[0] and not a[2] and a[1] in b.by_num and positive(b.by_num[a[1]])
                for n, a in _flat(e['raw']))
            if unless and any(n in SPAWNS and a[0] in slots for n, a in e['actions']):
                absent = True
            if not positive(e):
                continue
            for n, a in e['actions']:
                r = b.record(a[0]) if n in SPAWNS or n == 'RemoveFromMap' else None
                if n in SPAWNS and r['army'] in (1, 3) and not is_person(r):
                    k = unit_entry(b, a[0], (r['x'], r['y']), 0, victory)[0]['name']
                    brought.setdefault(k, set()).add(a[0])
                elif n == 'RemoveFromMap' and r['person'] == p:
                    out = True
        # The foe on the student's own tile is the one in their place (Crimson Flower's Chapter 13: an Alliance General where Leonie
        # would stand, her escort coming either way); with none there, every foe the check brings.
        own = {(b.record(x)['x'], b.record(x)['y']) for x in _person_slots(b, p)}
        there = {k: {x for x in v if (b.record(x)['x'], b.record(x)['y']) in own} for k, v in brought.items()}
        there = {k: v for k, v in there.items() if v}
        brought = there or brought
        if brought:
            parts = [f"{len(v)} {plural(k)}" if len(v) > 1 else f"{'an' if k[0] in 'AEIOU' else 'a'} {k}" for k, v in brought.items()]
            single = len(parts) == 1 and len(next(iter(brought.values()))) == 1
            what = f"{_and_words(parts)} {'comes' if single else 'come'} in {name}'s place"
        elif out:
            what = f'{name} leaves the battle'
        elif absent:
            what = f"{name} isn't in it"
        else:
            continue
        words = f'if {recruited_words(p)}, {what}'
        for u in mine:
            if words not in u.get('note', ''):
                u['note'] = f"{u['note']}; {words}" if u.get('note') else words[0].upper() + words[1:]


def persuade_notes(b, m):
    """A foe whose defeat offers Persuade or Kill (PersuadeKill, action 660: the person, two talks; the menu's 'You can persuade ... to
    become your ally', text table 0 #483-485): its event runs once the unit is at 0 HP (CheckDeathStatus kind 1) if an opening event
    ran that tests the person recruited before the timeskip, and persuaded the person rejoins your army (Ambush at Ailell's Ashe, its
    events 11 and 29-31; The Great Bridge Coup's Lorenz, 11 and 77-80: `LEFT_AT_TIMESKIP`). The unit's note says so."""
    units = m['units'] + [u for g in m.get('reinforcements', []) for u in g['units']]
    for e in b.events:
        for n, a in e['actions']:
            if n != 'PersuadeKill':
                continue
            # Its checks and those of the events it waits on (Lorenz's comes after event 77, which waits for him to fall).
            p, leaves = a[0], list(_flat(e['raw']))
            waited = [b.by_num[x[1][1]] for x in leaves
                      if x[0] == 'HasOtherScriptRun' and not x[1][0] and x[1][2] and x[1][1] in b.by_num]
            near = leaves + [y for w in waited for y in _flat(w['raw'])]
            fallen = any(x[0] == 'CheckDeathStatus' and not x[1][0] and x[1][2] == 1 for x in near)
            before = any(x[0] == 'WasRecruitedPreTimeskip' and not x[1][0] and x[1][1] == p for x in near)
            if not (fallen and before):
                continue
            name = D.person_shown_name(p)
            words = f'if you recruited {name} before the time skip, once defeated {name} can be persuaded to become your ally again'
            for u in units:
                if u['name'] == name and u['type'] != 'ally' and words not in u.get('note', ''):
                    u['note'] = f"{u['note']}; {words}" if u.get('note') else words[0].upper() + words[1:]


def mid_battle_gear(b, map_id, source):
    """What an event after the start gives a foe (GrantItem to its slot: Hegemon Edelgard's Twin-Crest Power) or a foe it turns into
    (ReplaceUnitBAI, the new record's items: Combat at Tailtean Plains' Kingdom soldiers become Demonic Beasts with Lost Crest Stones), on
    each difficulty where the event can run: 'foe-later' and 'drop-later' lines, seen from the next chapter."""
    for d, dname in enumerate(b.diffs):
        _, ran = b.start(d)
        ctx = {'diff': d, 'routes': b.house[3], 'recruited': b.army, 'left': b.left}
        for e in b.events:
            if e['num'] in ran or not can_run(b, e, ctx):
                continue
            for name, args in e['actions']:
                if name == 'GrantItem' and 0 < args[0] < 300 and D.listed_item(args[1]):
                    r = b.record(args[0])
                    if r['army'] in (1, 3):
                        kind, verb = carried(args[1], 'foe-later')
                        source(item_name(args[1]), map_id, kind, f'{verb} {foe_words(r)}, mid-chapter', [dname])
                elif name == 'ReplaceUnitBAI':
                    r = b.record(args[0])
                    if r['army'] not in (1, 3):
                        continue
                    for g, dropping in inventory(r, level_of(b, r, d)):
                        if D.listed_item(g):
                            kind, verb = ('drop-later', 'Dropped by') if dropping else carried(g, 'foe-later')
                            source(item_name(g), map_id, kind, f'{verb} {foe_words(r)}, mid-chapter', [dname])


def carried(g, kind):
    """A foe's item it doesn't drop, as a source line's kind and first words: a thief's to steal where Steal can take it
    (`D.stealable`: equipment and items, never a weapon, a spell or the regalia), as 'steal' or 'steal-later'; else what shows who
    carries a foe-only item (`kind`, 'foe' or 'foe-later', which the writer keeps only where nothing else gives it)."""
    if D.stealable(g):
        return kind.replace('foe-generic', 'steal').replace('foe', 'steal'), 'Steal from'
    return kind, 'Carried by'


def foe_words(r):
    """A foe's record as a source line names it: its person, or 'a foe' and its class."""
    return D.person_shown_name(r['person']) if is_person(r) else f'a foe {class_name(unit_class(r))}'


def battle_list():
    """Every story battle once per way it's fought: White Clouds (the Prologue to Chapter 11) once, or once per house where the houses
    fight it differently (`PER_HOUSE`); from Chapter 12 each route's own battles (fixed_flow.bin), once per route that fights them."""
    out = []
    for s in STORY:
        own = s in PER_HOUSE
        for house in HOUSES if own else [HOUSES[0]]:
            out.append({'s': s, 'line': house, 'id': f'fe16-{s}' + (f'-{house[0]}' if own else ''), 'own': own, 'chapter': s,
                        'route': 'Story', 'shared': not own and s > 0})
    for route in ROUTES:
        for chapter, s in enumerate(D.flow(route[3][0])):
            if chapter >= PART_TWO and s is not None:
                out.append({'s': s, 'line': route, 'id': f'fe16-{s}-{route[0]}', 'own': True, 'chapter': chapter,
                            'route': route[1], 'shared': False})
    for chapter, s in enumerate(D.flow(D.CINDERED_SHADOWS)):
        if s is not None:
            out.append({'s': s, 'line': CINDERED, 'id': f'fe16-{s}-cs', 'own': True, 'chapter': chapter,
                        'route': 'Cindered Shadows', 'shared': False, 'cs': True})
    for s in AUX:
        part = AUX_PART.get(s)
        out.append({'s': s, 'line': HOUSES[0], 'id': f'fe16-a{s}', 'own': True, 'chapter': 13 if part == 'II' else 2,
                    'route': 'Auxiliary', 'shared': False, 'aux': part or 'both'})
    for plan in paralogue_plan():
        out.append({'s': plan['s'], 'line': plan['line'], 'id': plan['id'], 'own': len(plan['keys']) == 1,
                    'chapter': min(plan['windows'][k][0] for k in plan['keys']), 'route': 'Paralogue', 'shared': False,
                    'paralogue': plan})
    return out


def recruit_maps(p):
    """Where a recruit's gear counts from, as (map id, source kind): the first chapter each house can have them in White Clouds
    (`can_have`), one map where every house can from the same chapter; a Black Eagles' route's Chapter 12 where its house couldn't
    before (Silver Snow's Catherine and Cyril). A house's chapter whose battle every house fights (Cyril's 5) counts from the house's own
    chapter before it ('-later')."""
    firsts = {}
    for key, _, _, _ in HOUSES:
        first = next((c for c in range(1, PART_TWO) if can_have(p, key, c)), None)
        if first is not None:
            firsts[key] = first
    if len(firsts) == len(HOUSES) and len(set(firsts.values())) == 1:
        c = next(iter(firsts.values()))
        return [(f'fe16-{c}-{key}', 'kit') for key in firsts] if c in PER_HOUSE else [(f'fe16-{c}', 'kit')]
    out = []
    for key, c in firsts.items():
        if c in PER_HOUSE:
            out.append((f'fe16-{c}-{key}', 'kit'))
        else:
            assert c - 1 in PER_HOUSE, (p, key, c)
            out.append((f'fe16-{c - 1}-{key}', 'kit-later'))
    for key, _, _, (route,) in ROUTES:
        if HOUSE_OF[key] not in firsts and can_have(p, key, PART_TWO):
            out.append((f'fe16-{D.flow(route)[PART_TWO]}-{key}', 'kit'))
    return out


def map_keys(entry):
    """The houses or routes that fight a map, each with the last chapter it's fought in there: a White Clouds chapter every house plays
    by the three houses, a house's or route's own by it, a paralogue by its routes at their windows' ends. None for a battle of no house
    (Cindered Shadows, the auxiliary battles)."""
    plan = entry.get('paralogue')
    if plan:
        return [(k, plan['windows'][k][1]) for k in plan['keys']]
    if entry.get('aux') or entry.get('cs'):
        return None
    if entry['chapter'] < PART_TWO and not entry['own']:
        return [(h[0], entry['chapter']) for h in HOUSES]
    return [(entry['line'][0], entry['chapter'])]


def could_join(p, keys):
    """Whether a person can be in your army for one of the houses or routes that fight a map (`map_keys`, `can_have`): a stand-in for
    one who can't (Catherine before Chapter 4, Hilda for the Black Eagles in White Clouds, Dedue outside the Blue Lions) never comes."""
    return keys is None or any(can_have(p, k, ch) is not False for k, ch in keys)


DOWN_STAIRS = {'fe16-24-ss'}


def main():
    groups = GROUPS
    maps, sources, variants, used = [], {}, {}, {}

    held = {}   # (item, map id, kind, text) -> the difficulties the line holds on

    def source(name, map_id, kind, text, diffs=None):
        held.setdefault((name, map_id, kind, text), set()).update(diffs or DIFFS)

    opens = {}   # paralogue map id -> {route: the chapter it opens in}
    scen_ids = {}   # scenario -> the maps it's fought as

    for entry in battle_list():
        s, house, map_id, own, chapter = entry['s'], entry['line'], entry['id'], entry['own'], entry['chapter']
        part_two = chapter >= PART_TWO
        if entry['shared']:
            shared_check(s)
        plan = entry.get('paralogue')
        if True:
            b = Battle(s, house, plan['persons'] if plan else ())
            title = D.text(s)
            victory = b.scen['victory']
            m = {
                'id': map_id, 'route': entry['route'], 'chapter': chapter, 'title': title,
                'location': D.text(957 + b.scen['map']),
                'heading': 'Prologue' if chapter == 0 else f'Ch.{chapter}' + (f' ({house[1]})' if own and not part_two else ''),
                'width': b.w, 'height': b.h, 'grid': [], 'objectives': [], 'units': [], 'starts': [], 'objects': [],
                'changes': [], 'notes': [], 'lord': 'Byleth',
                'victory': clean(D.text(11906 + victory)),
                'defeat': merged_defeat(b, plan_lines(plan)) if plan else defeat_text(b, house if own else None),
            }
            if entry.get('aux'):
                m['heading'] = 'Auxiliary battle'
                part = {'I': 'Part I (White Clouds) only', 'II': 'Part II only', 'both': 'both parts'}[entry['aux']]
                m['notes'].append(f'Offered on free days (the Battle menu) during {part}' +
                                  (', with the Expansion Pass.' if s in AUX_DLC else '.'))
                m['notes'].append("Its foes' classes, levels and items are picked each time it starts; their levels follow your "
                                  'progress in the story.')
                if all(D.monster_size(unit_class(b.record(sl))) > 1 or b.record(sl)['army'] != 1 for sl in b.start(0)[0]):
                    m['notes'].append('On a rare monster sighting day its commander is a King of Fangs, Wings or Beasts, which drops a '
                                      'Rusted weapon.')
                    for w, kings in RARE_DROPS.items():
                        once = ', only once' if w in LEGENDARY_RUSTED else ''
                        source(D.weapon_label(w), map_id, 'drop', f'Dropped by a rare monster (King of {kings}) at random{once}')
                opens[map_id] = {label: m['chapter'] for _, label, _, _ in ROUTES}
            if plan:
                names = {key: label for key, label, _, _ in ROUTES}
                m['heading'] = 'Paralogue'
                m['availableIn'] = [names[k] for k in plan['keys']]
                m['notes'].append(window_words(plan['windows'], plan['keys']) + '.')
                needs = needs_words([n for k in plan['keys'] for n in plan['windows'][k][2]], plan['persons'], plan['keys'],
                                    plan['windows'])
                if s in DLC_PARALOGUES:
                    needs = [DLC_PARALOGUES[s][1]]
                    m['notes'].append('Comes with the Expansion Pass.')
                if needs:
                    m['notes'].append('Needs ' + '; '.join(needs) + '.')
                opens[map_id] = {names[k]: plan['windows'][k][0] for k in plan['keys']}
            m['objectives'] = objectives(b, m['victory'], m['defeat'])
            # Units per difficulty, merged.
            per_diff, forced, starts = [], {}, set()
            for d, dname in enumerate(b.diffs):
                placed, _ = b.start(d)
                units = []
                for slot, tile in sorted(placed.items()):
                    u = b.record(slot)
                    if u['army'] == 0:
                        if u['person'] in (None, PLAYER_SLOT):
                            starts.add(tuple(b.app(*tile)))
                        else:
                            if plan and u['person'] in LORDS and len(plan_lines(plan)) > 1:
                                who = leader_words(plan_lines(plan))
                            else:
                                who = LEADER if not own and s > 0 and u['person'] in LORDS else D.person_shown_name(u['person'])
                            forced[who] = b.app(*tile)
                        continue
                    e, inv = unit_entry(b, slot, tile, d, victory)
                    e['difficulties'] = [dname]
                    units.append(e)
                    if entry.get('aux'):
                        random_foe(e, u)
                        continue
                    who = e['name'] if not e.get('generic') else f"a foe {e['name']}" if u['army'] == 1 else f"a {e['name']}"
                    for g, dropping in inv:
                        if dropping and D.listed_item(g):
                            source(item_name(g), map_id, 'drop', f'Dropped by {who}', [dname])
                        elif D.listed_item(g) and u['army'] in (1, 3):
                            kind, verb = carried(g, 'foe-generic' if e.get('generic') else 'foe')
                            tail = '' if e.get('generic') or verb != 'Carried by' else ', a foe'
                            source(item_name(g), map_id, kind, f'{verb} {who}{tail}', [dname])
                per_diff.append(units)
            m['units'] = gm._merge_units(per_diff, b.diffs)
            if b.diffs != DIFFS:
                m['difficulties'] = list(b.diffs)
            # Stand-ins: a student another house can recruit is replaced, on the same tile, by a soldier of their class; not one no house
            # fighting it can have recruited by then (`could_join`).
            keys = map_keys(entry)
            for p in b.recruit_checks():
                if not could_join(p, keys):
                    continue
                base, _ = b.start(0)
                alt, _ = b.start(0, recruited=(p,))
                gone = [slot for slot in base if slot not in alt and b.record(slot)['person'] == p]
                new = [slot for slot in alt if slot not in base]
                for slot in gone:
                    tile = b.app(*base[slot])
                    sub = next((x for x in new if b.app(*alt[x]) == tile), None)
                    if sub is None:
                        continue
                    e, _ = unit_entry(b, sub, alt[sub], 0, victory)
                    for u in m['units']:
                        if u['tile'] == tile and u['name'] == D.person_shown_name(p):
                            u['standIn'] = {'type': e['type'], 'name': e['name'], 'note': e['note'], 'when': recruited_words(p),
                                            **({'generic': True} if e.get('generic') or e['type'] == 'enemy' else {})}
            joins = {}
            rein, invs = reinforcements(b, victory, joins)
            if joins:
                m['joiners'] = [j for js in joins.values() for j in js]
            if rein:
                for g in rein:
                    for u in g['units']:
                        if u.get('difficulties') == list(b.diffs):
                            u.pop('difficulties')
                m['reinforcements'] = rein
            swapped_later(b, m, victory, keys)
            persuade_notes(b, m)
            # Chests (`D.chests`, the .bai's records after the unit tables): each on a chest tile is on the map with what it holds, and a
            # source. Conflict in the Holy Tomb's twenty records stand on the Crest Stones in its walls, the looters' (`looting`).
            for c in D.chests(s, b.table):
                if b.rows[c['y']][c['x']][0] != D.CHEST_TERRAIN:
                    continue
                m['objects'].append({'type': 'chest', 'tile': b.app(c['x'], c['y']), 'contents': item_name(c['item'])})
                if D.listed_item(c['item']):
                    source(item_name(c['item']), map_id, 'chest', 'In a chest', list(b.diffs))
            scen_ids.setdefault(s, []).append(map_id)
            # What the battle's script gives (GrantItem: a slot, a global item number) once it's won; a gift that checks the count of
            # what looters carried off says how many (Chapter 11's Crest Stones), and the map's notes list every such reward.
            loot = next((v for v in b.loot.values() if 'count' in v), None)
            total = sum(v.get('adds', 0) for v in b.loot.values())
            rewards = []
            for e in b.events:
                gifts = [a[1][1] for a in e['actions'] if a[0] == 'GrantItem' and a[1][0] == 0]
                talk = talk_gift(b, e) if gifts else None
                if talk is not None:
                    # A gift a talk gives, mid-battle (Ambush at Ailell's Sword of Moralta, when Byleth talks with Rodrigue): only where
                    # both can be in the battle and the event can run (Rodrigue comes on Azure Moon alone).
                    words, possible = talk
                    if possible:
                        names = [item_name(g) for g in gifts]
                        m['notes'].append(f"When {words}: {', '.join(names[:-1]) + ' and ' + names[-1] if len(names) > 1 else names[0]}.")
                        for g in gifts:
                            if D.listed_item(g):
                                # A talk's gift mid-battle counts from the next chapter (the ruleset's talk-later).
                                source(item_name(g), map_id, 'event-later', f'Given when {words}', list(b.diffs))
                    continue
                conds = [c for c in _flat(e['raw']) if c[0] == 'CheckVariableValue']
                if loot and any(c[1][1] == loot['count'] for c in conds):
                    words = count_words(conds, loot['count'], loot['thing'], total)
                    names = [item_name(g) for g in gifts]
                    rewards.append(f"{words}, {', '.join(names[:-1]) + ' and ' + names[-1] if len(names) > 1 else names[0] if names else 'nothing'}")
                elif not gifts:
                    continue
                else:
                    words = reward_words(b, e)
                    if words:
                        names = [item_name(g) for g in gifts]
                        line = f"{words}, {', '.join(names[:-1]) + ' and ' + names[-1] if len(names) > 1 else names[0]}"
                        if line not in rewards:
                            rewards.append(line)
                for g in gifts:
                    if D.listed_item(g):
                        source(item_name(g), map_id, 'event-later', 'Given when the battle is won' + (f', {words}' if words else ''))
            if loot:
                kinds = [plural(k) for k in dict.fromkeys(class_name(unit_class(b.record(slot))) for slot in sorted(b.loot))]
                who = kinds[0] if len(kinds) == 1 else ', '.join(kinds[:-1]) + ' and ' + kinds[-1]
                m['notes'].append(f"{who} go for the {total} {plural(loot['thing'])} in the walls, then leave the map with them: tap one "
                                  'to see what it takes and where it leaves.')
            if rewards:
                m['notes'].append('When the battle is won: ' + '; '.join(rewards) + '.')
            # The battalions its end gives (`battalion_grants`), with what each needs.
            late = chapter >= PART_TWO or bool(plan and max(w[1] for w in plan['windows'].values()) >= PART_TWO)
            # 'the Gautier Knights', but "Holst's Chosen".
            bats = [("" if "'s " in D.battalion_label(x) else 'the ') + D.battalion_label(x) + (f", {words}" if words else '')
                    for x, words in battalion_grants(b, late)]
            if bats:
                m['notes'].append(f"Battalion{'s' if len(bats) > 1 else ''} given when the battle is won: {'; '.join(bats)}.")
            for per, _ in invs:
                for dname, units in per.items():
                    for u, inv in units:
                        who = u['name'] if not u.get('generic') else f"a foe {u['name']}"
                        for g, dropping in inv:
                            if dropping and D.listed_item(g):
                                source(item_name(g), map_id, 'drop-later', f'Dropped by {who}, arriving mid-chapter', [dname])
                            elif D.listed_item(g) and u['type'] != 'ally':
                                # What an arrival carries (the foe-only weapons' carriers: Rhea's Sword of Seiros, the Golems' Lance of
                                # Light, the Black Beast's Crest Stone; a thief's to steal), seen from the next chapter.
                                kind, verb = carried(g, 'foe-later')
                                source(item_name(g), map_id, kind, f'{verb} {who}, arriving mid-chapter', [dname])
            mid_battle_gear(b, map_id, source)
            for u in m['units']:
                if u.get('difficulties') == list(b.diffs):
                    u.pop('difficulties')
            # Your units' tiles: the slots you fill, Byleth's own and those the game places (each one a starting tile).
            if 'Byleth' in forced:
                m['corrinStart'] = forced.pop('Byleth')
                starts.add(tuple(m['corrinStart']))
            starts |= {tuple(t) for t in forced.values()}
            m['starts'] = sorted([list(t) for t in starts], key=lambda t: (-t[1], t[0]))
            m['forced'] = [{'name': n, 'tile': t} for n, t in forced.items()]
            # A leader the lose condition names but nothing places is one you must deploy, on a slot you choose.
            if entry.get('aux') or entry.get('cs'):
                leader = None
            elif plan:
                leader = leader_words(plan_lines(plan)) if any(line_lord(x) for x in plan_lines(plan)) else None
            elif part_two:
                lord = ROUTE_LORD[house[0]]
                leader = LORDS[lord] if lord else None
            else:
                leader = LEADER if not own else LORDS[2 + house[2]]
            named = leader is not None and (('your house leader' in m['defeat']) if not own and not plan else
                                            leader.lower() in m['defeat'].lower())
            if s > 0 and named and leader not in forced:
                m['forced'].append({'name': leader})
            if not m['forced']:
                del m['forced']
            # Terrain.
            codes, infos, decor = [], [], {}
            stage = b.scen['map']
            # Altars in rows and blocks are the stone they're built of, no icon on each (the user: Chapter 4's and 11's); a lone one
            # keeps its altar (Chapter 6's).
            altars = sum(k == 63 for row in b.rows for k, _ in row)
            for r in range(b.h):
                line = []
                for c in range(b.w):
                    kind = b.rows[r][c][0]
                    letter = LETTER[kind]
                    code = encode(GAME, letter)
                    info = tile_info(kind)
                    if kind in KIND_LOOK:
                        code, info['name'] = KIND_LOOK[kind]
                    if kind in BOARDS.get(stage, ()):
                        code = 'gi'
                    x, y = c + 1, b.h - r
                    if kind in KIND_DECOR and not (kind == 63 and altars > 1):
                        decor[f'{x},{y}'] = KIND_DECOR[kind]
                    if kind == 63 and stage in ALTAR_CANDLES:
                        below = b.rows[r + 1][c][0] if r + 1 < b.h else None
                        decor[f'{x},{y}'] = 'pillar' if below == 34 else 'candle'
                    if (x, y) in TILE_DECOR.get(stage, {}):
                        decor[f'{x},{y}'] = TILE_DECOR[stage][(x, y)]
                    if kind in BREAKABLE:
                        after = b.rows[r][c][1]
                        becomes, after_info = encode(GAME, LETTER[after]), tile_info(after)
                        if after in KIND_LOOK:
                            becomes, after_info['name'] = KIND_LOOK[after]
                        infos.append((becomes, after_info))
                        m['changes'].append({
                            'id': f'break-{x}-{y}', 'trigger': 'breakable', 'tile': {'default': [x, y]},
                            'usableBy': 'Any unit that can attack it',
                            'effect': f"A wall with {TERRAIN[kind]['hp']} HP: attack it down and it becomes "
                                      f"{TERRAIN[after]['name'].lower()}.",
                            'patch': [{'tile': [x, y], 'becomes': becomes}]})
                        m['breakablesAsWalls'] = True
                    if code == 'b9':
                        m['avoFloors'] = True
                    line.append(code)
                    infos.append((code, info))
                    variants.setdefault(code, {}).setdefault(json.dumps(info, sort_keys=True), [info, set()])[1].add(map_id)
                codes.append(''.join(line))
            # Rooms the chapter's script opens: each block of its unknown terrain (???) the grid gives another kind after a closed room
            # (`ws`), and each door beside it a change that opens the door and the room as the grid lays them after (Shambhala's three:
            # SC26's CheckDoorOpened events each run the room's SetupTerrainEffects; the user, in the game, 2026-11-27, "the voids in
            # blocks by doors are rooms that are able to be opened but only with the story scripts").
            rows_ = [[line[i:i + 2] for i in range(0, len(line), 2)] for line in codes]

            def note(code, info):
                infos.append((code, info))
                variants.setdefault(code, {}).setdefault(json.dumps(info, sort_keys=True), [info, set()])[1].add(map_id)
            for room, doors in script_rooms(b):
                patch = []
                for r, c in room:
                    rows_[r][c] = 'ws'
                    becomes, after_info = kind_code(b.rows[r][c][1])
                    note(becomes, after_info)
                    patch.append({'tile': [c + 1, b.h - r], 'becomes': becomes})
                note('ws', dict(tile_info(UNKNOWN), name='??? (a room the chapter opens)'))
                # Who stands in the room comes through its door (the script's Walk and spawns on CheckDoorOpened): showing them shows
                # the room open, through the door its time names first.
                inside = {(c + 1, b.h - r) for r, c in room}
                for g in m.get('reinforcements', []):
                    tiles = {tuple(u['tile']) for u in g['units'] if u.get('tile')}
                    when = ' '.join(g['when'].values()) if isinstance(g.get('when'), dict) else g.get('when') or ''
                    named = sorted((when.find(f'({c + 1}, {b.h - r})'), c + 1, b.h - r) for r, c in doors if f'({c + 1}, {b.h - r})' in when)
                    if tiles and tiles <= inside and named:
                        g['opens'] = f'room-{named[0][1]}-{named[0][2]}'
                for r, c in doors:
                    x, y = c + 1, b.h - r
                    becomes, after_info = kind_code(b.rows[r][c][1])
                    note(becomes, after_info)
                    others = [f'({c2 + 1}, {b.h - r2})' for r2, c2 in doors if (r2, c2) != (r, c)]
                    m['changes'].append({
                        'id': f'room-{x}-{y}', 'trigger': 'event', 'tile': {'default': [x, y]}, 'usableBy': '',
                        'effect': "A door: once it's opened" + (f" (or the one at {' or '.join(others)})" if others else '')
                                  + ", the chapter's script opens the room behind it.",
                        'patch': [{'tile': [x, y], 'becomes': becomes}] + patch})
            codes = [''.join(line) for line in rows_]
            m['grid'] = codes
            if decor:
                m['decor'] = decor
            m['_stage'] = b.scen['map']
            m = _resolved(m, getattr(b, 'arrival_labels', {}))
            used[map_id] = {}
            for code, info in infos:
                old = used[map_id].setdefault(code, info)
                assert old == info, (map_id, code, old, info)
            maps.append(m)
            print(map_id, title, f'{b.w}x{b.h}', len(m['units']), 'units', len(m['starts']), 'starts')

    info = {}
    for code, vs in variants.items():
        info[code] = json.loads(max(vs.items(), key=lambda kv: len(kv[1][1]))[0])
    for m in maps:
        over = {}
        for code, e in used[m['id']].items():
            if e != info[code]:
                over[code] = {k: v for k, v in e.items() if v != info[code].get(k)}
        if over:
            m['terrainOverrides'] = over
    # Each map's ground as its battle stage draws it (scripts/fe16_ground.py): its colours, and its plain's dirt (the plain's numbers).
    ground = json.load(open(GROUND, encoding='utf-8')) if os.path.exists(GROUND) else {}
    emu = json.load(open(EMU_FILLS, encoding='utf-8')) if os.path.exists(EMU_FILLS) else {}
    photos = json.load(open(EMU_TILES, encoding='utf-8')) if os.path.exists(EMU_TILES) else {}
    tops = json.load(open(EMU_TOP, encoding='utf-8')) if os.path.exists(EMU_TOP) else {}
    if any(g['dirt'] for g in ground.values()) or photos:
        info['ga'] = dict(info['ta'], name='Plain (dirt)')
    if photos:
        info['gb'] = dict(info['ta'], name='Plain (paving)')
    stage_of = {m['id']: m.pop('_stage', None) for m in maps}
    for m in maps:
        stage = stage_of[m['id']]
        g = ground.get(m['id'])
        photo = photos.get(str(stage))
        if not g and not photo:
            continue
        rows = [[r[i:i + 2] for i in range(0, len(r), 2)] for r in m['grid']]
        country = stage in COUNTRY_PLAIN
        if photo:
            # The photos' grounds: a town's Plain its paving (`PAVED_PLAIN`), elsewhere a Plain they show as two parted by colour.
            if stage in PAVED_PLAIN:
                for (c, r), new in plain_looks(rows, tops.get(str(stage), []), PAVED_PLAIN[stage]).items():
                    rows[r][c] = new
            elif not country:
                for (c, r), new in photo_split(rows, photo).items():
                    rows[r][c] = new
            # A Floor of three stones (`STONES`), by the per-tile photo colours.
            if stage in STONES:
                for (c, r), new in three_stones(rows, photo, STONES[stage]).items():
                    rows[r][c] = new
            # A Floor's lighter stone paths, by the top-down colours (`LIGHT_PATHS`).
            if stage in LIGHT_PATHS and str(stage) in tops:
                lightest, most_b = LIGHT_PATHS[stage]
                for (c, r), (rgb, _) in top_colours(tops[str(stage)]).items():
                    if r < len(rows) and c < len(rows[r]) and rows[r][c] == 't1':
                        lab = _lab(rgb)
                        if lab[0] >= lightest and lab[2] <= most_b:
                            rows[r][c] = 'ge'
            # Then the dirt: a grass or plain tile clearly browner than its kind's own colour there, beside another such tile. The
            # render's dirt on grassland and plain tiles stays (the mock battles' paths, which the photos show too; a Floor, its own
            # stone, never takes it: 37's), with the photos' own; the open country's by its own split (`country_dirt`).
            dirt = sorted(set(photo_dirt(rows, photo)) |
                          {(x, y) for x, y in (g['dirt'] if g else []) if rows[len(rows) - y][x - 1] in ('ta', 't0')})
            if country:
                dirt = sorted(set(dirt) | set(country_dirt(rows, tops.get(str(stage), []))))
        else:
            dirt = [(x, y) for x, y in g['dirt'] if rows[len(rows) - y][x - 1] == 'ta']
        for x, y in dirt:
            rows[len(rows) - y][x - 1] = 'ga'
        hh = len(rows)
        for y, (x0, x1) in DIRT_PATHS.get(stage, {}).items():
            for x in range(x0, x1 + 1):
                if rows[hh - y][x - 1] in ('t0', 'ta'):
                    rows[hh - y][x - 1] = 'ga'
        for x0, x1, y0, y1 in STONE_BOXES.get(stage, []):
            for y in range(y0, y1 + 1):
                for x in range(x0, x1 + 1):
                    if rows[hh - y][x - 1] in ('t0', 'ta', 'ga', 'gg'):
                        rows[hh - y][x - 1] = 'gb'
        for (x, y), code in GROUND_FIXES.get(stage, {}).items():
            rows[hh - y][x - 1] = code
        # The open country's Plain that isn't dirt is its grass (a62: the user, grass and dirt only).
        if country:
            rows = [['gg' if code == 'ta' else code for code in row] for row in rows]
        m['grid'] = [''.join(r) for r in rows]
        for base, looks in (('ta', {'ga', 'gb', 'gg'} | (set() if stage in STONES else {'gf'})),
                            ('t1', {'ge'} | ({'gf'} if stage in STONES else set()))):
            if base in m.get('terrainOverrides', {}):
                for look in {code for row in rows for code in row} & looks:
                    m['terrainOverrides'][look] = dict(m['terrainOverrides'][base])
        # A Floor's three stones named as floors, each its own (`STONES`).
        if stage in STONES:
            m.setdefault('terrainOverrides', {}).update({'ge': {'name': 'Floor (dark stone)'}, 'gf': {'name': 'Floor (gray stone)'}})
        m['fills'] = dict(g['fills']) if g else {}
        if photo:
            present = {code for row in rows for code in row}
            later = {p['becomes'] for c in m.get('changes', []) for p in c.get('patch', [])}
            m['fills'] = {k: v for k, v in m['fills'].items() if k in present or k in later}
            # the earlier per-code photo colours under the new ones (a river whose tiles' colour isn't quite blue keeps the one the
            # earlier pass found: card 3's)
            m['fills'].update({k: v for k, v in emu.get(m['id'], {}).items() if k in present or k in later})
            m['fills'].update(photo_fills(rows, photo))
            # A Floor's stone paths, and a night path traced by eye, in the colour of their lit tiles, not their shade's.
            for paths, code in ((LIGHT_PATHS, 'ge'), (DIRT_PATHS, 'ga')):
                if stage in paths and lit_fill(rows, photo, code):
                    m['fills'][code] = lit_fill(rows, photo, code)
            for code, _ in STONES.get(stage, ()):
                if lit_fill(rows, photo, code):
                    m['fills'][code] = lit_fill(rows, photo, code)
            # An icon on the ground stands on the ground round it, not the HUD's or its own colour in the photos.
            for code in ICON_ON_GROUND:
                m['fills'].pop(code, None)
            if stage in GREEN_GRASS:
                for code in ('t0', 'gg'):
                    if code in m['fills']:
                        m['fills'][code] = greener(m['fills'][code])
            if 'gi' in m['fills'] and stage in BOARDS:
                m['fills']['gi'] = woody(m['fills']['gi'])
            emu_separate(m['fills'], present)
            if stage in APART:
                apart(m['fills'], present)
            if stage in ONE_WATER:
                one_water(m['fills'], rows, photo)
            # A breakable wall with no wall round it is a plain wall's stones in its own colour.
            if 'wz' in m['fills'] and 'wa' not in present:
                m['fills']['wa'] = m['fills']['wz']
            # A Floor of three stones drawn as one, the one at the tile the user named (`ONE_STONE`).
            if stage in ONE_STONE:
                x, y = ONE_STONE[stage]
                keep = rows[len(rows) - y][x - 1]
                stones = {code for code, _ in STONES[stage]}
                assert keep in stones, (m['id'], keep)
                rows = [[keep if code in stones else code for code in row] for row in rows]
                m['grid'] = [''.join(r) for r in rows]
                for code in stones - {keep}:
                    m['fills'].pop(code, None)
                    m.get('terrainOverrides', {}).pop(code, None)
        elif m['id'] in emu:
            m['fills'].update(emu[m['id']])
            emu_separate(m['fills'])
    on_maps = {r[i:i + 2] for m in maps for r in m['grid'] for i in range(0, len(r), 2)}
    for code, base, name in (('gf', 'ta', 'Plain (stone path)'), ('gg', 'ta', 'Plain (grass)'), ('ge', 't1', 'Floor (stone path)')):
        if code in on_maps:
            info[code] = dict(info[base], name=name)
    # A house its stage shows razed, its walls standing as a ruin (the user, the Prologue's village at (11, 13)), and the buildings a
    # map's photos show in ruins (`RUIN_STAGES`): drawn in ruins. Every other building its roofs seen from above, each block parted
    # into the rectangles they cover, each roof's paint from the photos (the user: buildings blended into the ground; roofs as Fates'),
    # caved in or gone where a map's houses are in ruins (`RUINED_HOUSES`).
    for m in maps:
        stage = stage_of[m['id']]
        rows = [[r[i:i + 2] for i in range(0, len(r), 2)] for r in m['grid']]
        h = len(rows)
        if m['id'] in WOOD_FENCES:
            m['wallLooks'] = {**(m.get('wallLooks') or {}),
                              **{f'{c + 1},{h - r}': 'fence' for r, row in enumerate(rows) for c, code in enumerate(row) if code == 'wg'}}
            m['boldFences'] = True
        tiles = [f'{x},{y}' for x0, y0, x1, y1 in RUINED.get(m['id'], []) for y in range(y0, y1 + 1) for x in range(x0, x1 + 1)]
        tiles += [f'{c + 1},{h - r}' for r, row in enumerate(rows) for c, code in enumerate(row) if code in RUIN_STAGES.get(stage, ())]
        if tiles:
            m['ruins'] = list(dict.fromkeys(tiles))
            # its pieces varied tile to tile (the user: other rubble tiles to break it up, Chapter 9's and Crimson Flower 37's)
            m['variedRuins'] = True
        colours = top_colours(tops.get(str(stage), []))
        default = ROOF_DEFAULT.get(stage, 'grey')
        seen, boxes = set(m.get('ruins', [])), []
        for r, row in enumerate(rows):
            for c, code in enumerate(row):
                if code != 'w7' or f'{c + 1},{h - r}' in seen:
                    continue
                block, todo = [], [(c, r)]
                while todo:
                    t = todo.pop()
                    key = f'{t[0] + 1},{h - t[1]}'
                    if key in seen or not (0 <= t[1] < h and 0 <= t[0] < len(rows[t[1]])) or rows[t[1]][t[0]] != 'w7':
                        continue
                    seen.add(key)
                    block.append(t)
                    todo += [(t[0] + 1, t[1]), (t[0] - 1, t[1]), (t[0], t[1] + 1), (t[0], t[1] - 1)]
                for c0, r0, w, hh in rectangles(block):
                    cells = [(c0 + i, r0 + j) for i in range(w) for j in range(hh)]
                    north = [colours[t][1] for t in cells if t in colours]
                    here = [colours[t][0] for t in cells if t in colours]
                    paint = roof_paint(north, default) if north else default
                    if paint == default and here:
                        paint = roof_paint(here, default)
                    paint = ROOF_PAINT.get(stage, paint)
                    for cc, rr in cells:
                        m.setdefault('decor', {})[f'{cc + 1},{h - rr}'] = {'caved': f'ruin-{paint}', 'roofless': 'shell'}.get(
                            RUINED_HOUSES.get(stage), f'roof-{paint}')
                    boxes.append([c0 + 1, c0 + w, h - (r0 + hh - 1), h - r0])
        if boxes:
            m['decorBoxes'] = boxes
        # Rubble set in a map's walls is drawn as the walls round it, its numbers kept: it has no HP, nothing breaks it (Chapter 6's: the
        # user, walls?).
        def wallish(code):
            return code[0] == 'w' and code not in ('wj', 'wl', 'we')
        for r, row in enumerate(rows):
            for c, code in enumerate(row):
                if code != 'wj':
                    continue
                nb = [rows[r + dr][c + dc] for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1))
                      if 0 <= r + dr < h and 0 <= c + dc < len(row) and wallish(rows[r + dr][c + dc])]
                if len(nb) >= 2:
                    m.setdefault('looksAs', {})[f'{c + 1},{h - r}'] = max(sorted(set(nb)), key=nb.count)
        # A fire orb, a ballista and stairs stand on the ground round them, tile by tile: their colour in the photos is the HUD's or a
        # carpet's (`STAND_ON_GROUND`).
        grounds = EMU_GROUNDS + ('ge', 'gf', 'gg', 'gi', 'b9', 'bo', 'bq')
        for r, row in enumerate(rows):
            for c, code in enumerate(row):
                if code not in STAND_ON_GROUND:
                    continue
                nb = [rows[r + dr][c + dc] for dr in (-1, 0, 1) for dc in (-1, 0, 1)
                      if (dr or dc) and 0 <= r + dr < h and 0 <= c + dc < len(row)]
                ground = [n for n in nb if n in grounds and n not in STAND_ON_GROUND]
                if ground:
                    m.setdefault('standOn', {})[f'{c + 1},{h - r}'] = max(sorted(set(ground)), key=ground.count)
        # Its bridges each drawn whole, a rail along each side over the water (the user: Silver Snow 22's, a67's at (8, 13)).
        if any(code in ('tb', 'wo') for row in rows for code in row):
            m['wideBridges'] = True
    # Stairs going down: the lone stairs and pairs on the maps the user flagged (Silver Snow's Confrontation at the Palace: its rooms'
    # stairwells; its three-wide flights stay stairs), drawn as stairwells (`gl`, the stairs' numbers).
    for m in maps:
        if m['id'] not in DOWN_STAIRS:
            continue
        rows = [[r[i:i + 2] for i in range(0, len(r), 2)] for r in m['grid']]
        h, w = len(rows), len(rows[0])
        seen = set()
        for y in range(h):
            for x in range(w):
                if rows[y][x] != 'tc' or (x, y) in seen:
                    continue
                group, todo = [], [(x, y)]
                while todo:
                    c = todo.pop()
                    if c in seen or not (0 <= c[0] < w and 0 <= c[1] < h) or rows[c[1]][c[0]] != 'tc':
                        continue
                    seen.add(c)
                    group.append(c)
                    todo += [(c[0] + 1, c[1]), (c[0] - 1, c[1]), (c[0], c[1] + 1), (c[0], c[1] - 1)]
                # Those the user saw going up stay stairs (`STAIRS_UP`).
                up = {(sx - 1, h - sy) for sx, sy in STAIRS_UP.get(m['id'], [])}
                if len(group) <= 2 and not up & set(group):
                    for gx, gy in group:
                        rows[gy][gx] = 'gl'
        m['grid'] = [''.join(r) for r in rows]
        info.setdefault('gl', dict(info['tc'], name='Stairs going down'))
        if 'tc' in m.get('terrainOverrides', {}):
            m['terrainOverrides']['gl'] = dict(m['terrainOverrides']['tc'], name='Stairs going down')
    members = [(label, [c for c, g in CLASS_GROUP.items() if g == label and class_name(c)], row) for label, _, row in groups]
    gm.write_terrain(GAME, TITLE, SCRIPT, info, members, {c: class_name(c) for c in range(len(CLASSES))},
                     fliers='')
    # Starting gear (fixed_persondata.bin section 6): Byleth and the lords from the Prologue, each house's students from its Chapter 1.
    for p in PROLOGUE_ARMY:
        for g in D.starting_items(p):
            if D.listed_item(g):
                source(item_name(g), 'fe16-0', 'kit', f'Carried by {D.person_shown_name(p)} from the start')
    for key, people in STUDENTS.items():
        for p in people:
            if p in PROLOGUE_ARMY:
                continue
            for g in D.starting_items(p):
                if D.listed_item(g):
                    source(item_name(g), f'fe16-1-{key}', 'kit', f'Carried by {D.person_shown_name(p)} on joining')
    # The faculty and knights you can recruit (the monastery's script, file 360: each RecruitTalk's route and chapter checks) bring their
    # own gear (persondata section 6): Catherine her Thunderbrand from Chapter 4 for the Blue Lions and the Golden Deer, from Chapter 12
    # on Silver Snow.
    # Every join but the house's own students' at the start adds the person's join items too (`D.join_items`: the faculty's
    # Intermediate Seal, the Ashen Wolves' Abyssian Exam Pass, Anna's Large Bullion).
    for p in RECRUITS:
        for map_id, kind in recruit_maps(p):
            for g in D.starting_items(p) + D.join_items(p):
                if D.listed_item(g):
                    source(item_name(g), map_id, kind, f'Carried by {D.person_shown_name(p)} on joining')
    # Those who join on their own (`STORY_JOINS`, read in the program) bring their gear (persondata section 6) as they join: Flayn from
    # Chapter 7 in every house, Seteth from Chapter 12 on Silver Snow, Azure Moon and Verdant Wind, Gilbert at Azure Moon's time skip.
    # Catherine, Cyril and Shamir, recruits too, have their lines above.
    for p, (chapter, routes) in STORY_JOINS.items():
        if p in RECRUITS:
            continue
        if chapter < PART_TWO:
            houses = {HOUSE_OF[k] for k in routes} | ({'be'} if 'ss' in routes else set())
            join_maps = chapter_maps(chapter, houses=sorted(houses))
        else:
            join_maps = chapter_maps(chapter, keys=routes)
        for map_id in join_maps:
            for g in D.starting_items(p) + D.join_items(p):
                if D.listed_item(g):
                    source(item_name(g), map_id, 'kit', f'Carried by {D.person_shown_name(p)} on joining')
    # The Expansion Pass's recruits (its own monastery scripts: the Abyss's Ashen Wolves from Chapter 2, LO11_01; Anna from Chapter 3,
    # LO11_00, in every house) bring theirs too, behind the pass's switch (the line says 'the Expansion Pass').
    for p, chapter in PASS_RECRUITS.items():
        for g in D.starting_items(p) + D.join_items(p):
            if D.listed_item(g):
                source(item_name(g), f'fe16-{chapter}', 'kit', f'Carried by {D.person_shown_name(p)} on joining (the Expansion Pass)')
    # A student another house recruits (the monastery script's RecruitTalk: `can_have`) brings their join item, from the first chapter
    # that house can have them: Bullion from most nobles, a greenhouse booster from most commoners (their own gear is counted already,
    # in their house's Chapter 1).
    for own, people in STUDENTS.items():
        for p in people:
            for key, _, _, _ in HOUSES:
                first = next((c for c in range(1, PART_TWO) if key != own and can_have(p, key, c)), None)
                if first is None:
                    continue
                map_id = f'fe16-{first}-{key}' if first in PER_HOUSE else f'fe16-{first}'
                for g in D.join_items(p):
                    source(item_name(g), map_id, 'kit', f'Brought by {D.person_shown_name(p)}, recruited from another house')
    scene_gifts(source, scen_ids)
    quest_and_tournament_sources(source)
    # The monastery's armory (fixed_shopdata.bin section 0): open from Chapter 1 (after the Prologue), its stock by the shop's level
    # (+16, +17, +18: how many, 0xFF unlimited, 0 none), the level by the month (`level_maps`).
    shop_lines(sources, D.table(D.SHOPDATA, 0), "Sold at the monastery's armory", 16, timed=True)
    # The Abyss's Pagan Altar (the Expansion Pass; fixed_shopdata.bin section 9: +0 the renown, +8 the weapon, +12 availability, +15
    # to +17 its stock by level), read as the armory is: open from Chapter 1 on (Fire Emblem Wiki: the Blessed Lance 'Pagan Altar,
    # Chapter 1 onward'), what raises its level not traced.
    shop_lines(sources, D.table(D.SHOPDATA, 9), "Sold for renown at the Abyss's Pagan Altar (the Expansion Pass)", 15)
    # The armory's equipment and the item shop (sections 1 and 2: +8 u16 the equipment or item, +12 availability, +13 to +15 its stock
    # by level), the same way; the Pagan Altar's equipment and items (sections 10 and 11: +10 availability, +12 to +14 the stock).
    equipment = lambda r: struct.unpack_from('<H', r, 8)[0] + 600  # noqa: E731
    items = lambda r: struct.unpack_from('<H', r, 8)[0] + 1000  # noqa: E731
    shop_lines(sources, D.table(D.SHOPDATA, 1), "Sold at the monastery's armory", 13, timed=True, item=equipment)
    shop_lines(sources, D.table(D.SHOPDATA, 2), "Sold at the monastery's item shop", 13, timed=True, item=items)
    shop_lines(sources, D.table(D.SHOPDATA, 10), "Sold for renown at the Abyss's Pagan Altar (the Expansion Pass)", 12, item=equipment,
               avail_at=10)
    shop_lines(sources, D.table(D.SHOPDATA, 11), "Sold for renown at the Abyss's Pagan Altar (the Expansion Pass)", 12, item=items,
               avail_at=10)
    # Anna's shop (section 7: +4 the global item, +6 availability, +7 its one stock), open once the quest 'The Secret Shop' is done, in
    # every route's Chapter 15 (Fire Emblem Wiki's quest list: README, Unconfirmed).
    shop_lines(sources, D.table(D.SHOPDATA, 7), "Sold at Anna's shop", 7, item=lambda r: struct.unpack_from('<H', r, 4)[0], avail_at=6,
               levels=1, opens=chapter_maps(ANNA_SHOP))
    wiki_item_sources(sources)
    for (name, map_id, kind, text), ds in held.items():
        line = {'mapId': map_id, 'kind': kind, 'text': text}
        if len(ds) < len(DIFFS):
            line['difficulties'] = [d for d in DIFFS if d in ds]
        sources.setdefault(name, []).append(line)
    forging(sources, maps)
    for m in maps:
        outline_named_areas(m)
    gm.write_maps(GAME, TITLE, SCRIPT, maps)
    write_opens(opens)
    gm.write_sources(GAME, TITLE, SCRIPT, sources, diffs=DIFFS)


NAMED_AREA = re.compile(r'the area from \((\d+), (\d+)\) to \((\d+), (\d+)\)')


def outline_named_areas(m):
    """Every area a group's or joiner's time names by its corners ('Once 2 of your units have entered the area from (17, 16) to (24,
    20)', Cindered Shadows; a step another event sets off, Chapter 16's) is outlined on the map too, as the areas that bring a group in
    are: whose units enter it as the time says ('the foe ... has entered' a foe's, else yours)."""
    for g in m.get('reinforcements', []) + m.get('joiners', []):
        whens = g.get('when')
        texts = list(whens.values()) if isinstance(whens, dict) else [whens or '']
        areas = list(g.get('areas') or [])
        for text in texts:
            for hit in NAMED_AREA.finditer(text):
                before = text[:hit.start()]
                who = 'enemy' if before.rfind('the foe ') > max(before.rfind('your unit'), before.rfind('of yours')) else 'player'
                a = {'who': who, 'rect': [int(v) for v in hit.groups()]}
                if not any(x['rect'] == a['rect'] and x['who'] == who for x in areas):
                    areas.append(a)
        if areas:
            g['areas'] = areas


# The monastery's shops' level (fixed_lobby_common.bin, file 24, section 0: a record per month, 12 bytes): the shops' update
# (`0x3de7b0`) reads each chapter's month (fixed_flow.bin +25, through 0x3d8620) and raises the shops to the month's level, never
# lowering it (the guild's at +11, 0x3de9c4; the item shops' at +7, 0x3dedb8; the armory's +9, every month the same as the other two):
# 1 from the start, 2 from Chapter 8's month, 3 from Part II's second (Crimson Flower's Chapter 12, the other routes' Chapter 14).
MONTHS, ARMORY_LEVEL = 24, 9
LEVEL_ROUTES = {'cf': ('be', D.CRIMSON_FLOWER), 'ss': ('be', D.SILVER_SNOW), 'am': ('bl', D.AZURE_MOON), 'vw': ('gd', D.VERDANT_WIND)}


def level_maps(level):
    """The maps where the armory first reaches `level`, on each route: a White Clouds chapter (its house's own map where the chapter is
    one) or the route's own from Chapter 12."""
    months = D.table(MONTHS, 0)
    out = set()
    for key, (house, section) in LEVEL_ROUTES.items():
        flow, battles, held = D.table(D.FLOW, section), D.flow(section), 1
        for chapter in range(1, len(flow)):
            m = flow[chapter][25]
            held = max(held, months[m if m < len(months) else 0][ARMORY_LEVEL])
            if held >= level:
                if chapter < PART_TWO:
                    out.add(f'fe16-{chapter}-{house}' if chapter in PER_HOUSE else f'fe16-{chapter}')
                else:
                    out.add(f'fe16-{battles[chapter]}-{key}')
                break
    return sorted(out)


def shop_lines(sources, records, words, stock_at, timed=False, item=None, avail_at=12, levels=3, opens=None):
    """A shop's stock (a fixed_shopdata.bin section: `item(r)` the global item, +8 u16 a weapon by default; `avail_at` its
    availability; `levels` bytes from `stock_at` its stock at levels 1-3: how many, 0xFF unlimited, 0 none) as sources open from Chapter
    1: a line per level that stocks it ('once it reaches level 2'), the count where it's limited, up to the first level with unlimited
    stock. Regular stock (availability 1) is its level's count each month; a limited offer (2) gains on a raise only what the new level's
    count adds to the old one's (the shops' update, `0x3de7b0`: README), so it has a line only where that adds some, with what it adds.
    `timed`: the monastery's armory and item shop, whose levels 2 and 3 come with the months (`level_maps`); the Pagan Altar's levels
    aren't traced, so its lines stay from Chapter 1. `opens`: the maps a shop of one level opens at, where it isn't Chapter 1 (Anna's)."""
    item = item or (lambda r: struct.unpack_from('<H', r, 8)[0] + 10)
    for r in records:
        g = item(r)
        if not D.listed_item(g) or not r[avail_at] or (g < 600 and not 6 <= g - 10 < 500):
            continue
        name = item_name(g)
        before = 0
        for lv in range(levels):
            n = r[stock_at + lv]
            if r[avail_at] == D.LIMITED and n != 0xFF:
                n, before = max(0, n - before), max(before, n)
            if n == 0:
                continue
            text = words + ('' if lv == 0 else f' once it reaches level {lv + 1}')
            if opens:
                places = [(m, 'town-shop') for m in opens]
            elif lv == 0 or not timed:
                places = [('fe16-0', 'town-shop-later')]
            else:
                places = [(m, 'town-shop') for m in level_maps(lv + 1)]
            for map_id, kind in places:
                entry = {'mapId': map_id, 'kind': kind, 'text': text}
                if n != 0xFF:
                    entry['limited'] = n
                sources.setdefault(name, []).append(entry)
            if n == 0xFF:
                break   # unlimited from this level on: the higher levels add nothing


# The talk events that give weapons in the story (`D.event_grants`: opcode 95, in the scene after a battle), each with the maps it
# follows, persons who speak in it and the weapon it gives (checks that the file is the scene named), and what it waits on. The scene
# is told by its dialogue (nx/event/talk_event/text/ENG_U); which chapter plays it, and what it waits on, are Fire Emblem Wiki's
# (README, Unconfirmed).
STORY_SCENES = [
    # TALK_EV00_053, after Chapter 5: Rhea asks for the Lance of Ruin back; refused, Sylvain asks her for it and she hands it to him
    # (the grant's person, 15). Fire Emblem Wiki: 'given to the player if Sylvain has been recruited and they do not relinquish it
    # to Rhea'.
    (6394, ['fe16-5'], {15, 36}, 'Lance of Ruin',
     'at the end of the chapter, if he is in your army and you refuse to give the lance to Rhea'),
    # TALK_EV00_085, after the Battle of the Eagle and Lion: Rhea's award to the house (Rhea and Seteth speak). Fire Emblem Wiki: 'if
    # the player's army defeated at least 12 units'.
    (6426, ['fe16-7-be', 'fe16-7-bl', 'fe16-7-gd'], {36, 26}, 'Blessed Lance',
     'by Rhea at the end of the chapter, if your army defeated at least 12 units'),
    # TALK_EV01 (archive file 6511), Azure Moon: Rodrigue gives Areadbhar to Dimitri (the grant's person, 3); Fire Emblem Wiki's
    # Chapter 15.
    (6511, ['fe16-15-am'], {3, 50}, 'Areadbhar', 'by Rodrigue at the end of the chapter'),
    # TALK_EV01 (archive file 6559), Azure Moon: Claude leaves Failnaught with Dimitri's army; Fire Emblem Wiki's Chapter 19 (Saving
    # Derdriu, scenario 23).
    (6559, ['fe16-23-am'], {3, 4}, 'Failnaught', 'by Claude at the end of the chapter'),
]
# The paralogues' closing scenes: TALK_EV03_{2k + 1} after paralogue 38 + k (the persons the flow's paralogue table names speak in it,
# or in the scene before it, TALK_EV03_{2k}), and the DLC paralogues' (the update's TALK_EV06_001, _003 and _005, after The Secret
# Merchant, Black Market Scheme and A Cursed Relic: Anna, Balthus and Hapi, Yuri and Constance speak in them). A weapon the scene
# gives only on a condition (Fire Emblem Wiki's words; The Face Beneath's is the battle's own flag) says it.
# Eternal Guardian's (38) persons are Rhea alone (the flow's paralogue table), who isn't in its closing scene: Seteth hands over the
# Seiros Shield there (with the route's leader, and Gilbert).
SCENE_ALSO = {38: {26}}
DLC_SCENES = {'TALK_EV06_001.bin': (97, {1046}), 'TALK_EV06_003.bin': (93, {1041, 1043}), 'TALK_EV06_005.bin': (94, {1040, 1042})}
SCENE_IF = {
    # Fire Emblem Wiki: 'if it was not claimed in Chapter 5'.
    (46, 'Lance of Ruin'): "if Sylvain didn't take it in Chapter 5",
    # The Face Beneath's script sets flag 71 when Caspar (record 2) fights the Death Knight and the Death Knight falls (events 43
    # and 53); the scythe is handed over in Caspar's lines (Fire Emblem Wiki: 'if Caspar defeats the Death Knight').
    (47, 'Scythe of Sariel'): 'if Caspar defeated the Death Knight',
    # Death Toll's scene gives one of two sets (an Extra Large Bullion, a Short Axe, a Short Spear and a Killer Bow; a Bullion and a
    # Short Axe): Fire Emblem Wiki's 'Short Axe - if at least one merchant survived', the Short Spear and Killer Bow 'if all
    # merchants survived'.
    (55, 'Short Axe'): 'if a merchant survived',
    (55, 'Short Spear'): 'if every merchant survived',
    (55, 'Killer Bow'): 'if every merchant survived',
}
# Who joins a route with their own gear (persondata section 6, by the person's playable index: `D.starting_items`) where nothing
# read places them: Jeritza on Crimson Flower from Chapter 13 (Fire Emblem Wiki: 'automatically from the start').
JOINERS = [(1045, 'fe16-32-cf')]
# Ways no file read gives, from Fire Emblem Wiki (README, Unconfirmed): what the house leaders carry from Part II on their own routes,
# the Sword of the Creator's change in Chapter 10, Balthus's relic in Cindered Shadows (he holds it as Chapter 1's foe and is yours
# from Chapter 2, his record in Ambush in the Arena) and its scrap heap (each item the one the blacksmith forges into an Iron weapon).
WIKI_SOURCES = [
    ('Aymr', 'fe16-32-cf', 'kit', 'Carried by Edelgard from Part II'),
    ('Failnaught', 'fe16-13-vw', 'kit', 'Carried by Claude from Part II'),
    ('Sublime Creator Sword', 'fe16-10', 'event-later', "Byleth's Sword of the Creator becomes it once Kronya is defeated"),
    ('Vajra-Mushti', 'fe16-87-cs', 'kit', 'Carried by Balthus on joining'),
    ('Rusted Sword (Iron Sword)', 'fe16-87-cs', 'gift', 'Found in the scrap heap'),
    ('Rusted Lance (Iron Lance)', 'fe16-87-cs', 'gift', 'Found in the scrap heap'),
    ('Rusted Axe (Iron Axe)', 'fe16-89-cs', 'gift', 'Found in the scrap heap'),
    ('Rusted Gauntlets (Iron Gauntlets)', 'fe16-89-cs', 'gift', 'Found in the scrap heap'),
]


def scene_gifts(source, scen_ids):
    """The weapons the talk events give (`STORY_SCENES`, the paralogues' closing scenes), the joiners' gear (`JOINERS`) and what Fire
    Emblem Wiki alone gives (`WIKI_SOURCES`), as sources: a scene's 'Given at the end of the chapter' (or 'of the paralogue', on each
    map the paralogue is fought as) counts from the next chapter."""
    def gifts(f):
        return [(g, p) for g, p in D.event_grants(f) if D.listed_item(g)]
    for f, ids, speakers, weapon, words in STORY_SCENES:
        assert speakers <= D.event_speakers(f), (f, speakers)
        found = gifts(f)
        assert [item_name(g) for g, _ in found] == [weapon], (f, found)
        for g, p in found:
            to = f' to {D.person_shown_name(p)}' if p is not None else ''
            for map_id in ids:
                source(item_name(g), map_id, 'event-later', f'Given{to} {words}')
    persons = dict(D.paralogues())
    scenes = [(D.TALK_EV03 + 2 * k + 1, 38 + k) for k in range(23)] + [(f, s) for f, (s, _) in DLC_SCENES.items()]
    used = set()
    for f, s in scenes:
        found = gifts(f)
        if not found:
            continue
        # The scene is the paralogue's: one of its persons speaks in it or in the scene before (TALK_EV03), or the DLC's own.
        who = DLC_SCENES[f][1] if f in DLC_SCENES else set(persons.get(s, ())) | SCENE_ALSO.get(s, set())
        heard = D.event_speakers(f) | (D.event_speakers(f - 1) if isinstance(f, int) else set())
        assert who & heard, (f, s)
        for name in dict.fromkeys(item_name(g) for g, _ in found):   # Death Toll's Short Axe is in both its sets: one line
            cond = SCENE_IF.get((s, name))
            used.add((s, name))
            for map_id in scen_ids[s]:
                diffs = CS_DIFFS if s in D.DLC_SCENARIOS and s in D.flow(D.CINDERED_SHADOWS) else None
                source(name, map_id, 'event-later', 'Given at the end of the paralogue' + (f', {cond}' if cond else ''), diffs)
    assert set(SCENE_IF) <= used, set(SCENE_IF) - used
    for p, map_id in JOINERS:
        for g in D.starting_items(p):
            if D.listed_item(g):
                source(item_name(g), map_id, 'kit', f'Carried by {D.person_shown_name(p)} on joining')
    for name, map_id, kind, words in WIKI_SOURCES:
        assert name in {D.weapon_label(w) for w in range(500)}, name
        source(name, map_id, kind, words, CS_DIFFS if map_id.endswith('-cs') else None)


# Quests that give items (fixed_lobby_quest.bin, file 25, section 0: 151 records of 52 bytes, +4 the person who asks, +32 five u16
# rewards, global item numbers; the name text 12361 + the record; the records named Unused, Library Request and the like hold an Iron
# Sword as a placeholder and aren't named here). The table holds no month: each quest's chapter is Fire Emblem Wiki's quest list's.
QUEST_FILE, QUEST_NAME = 25, 12361
QUEST_CHAPTERS = {'Informal Introductions': 1, 'Troubling Rumors': 2, 'Bolstering Forces': 3, 'Words of Wisdom': 3, 'Only the Bold': 4,
                  'Maintaining Your Training': 5, 'No Stone Unturned': 6, "Catherine's Request": 8, "Shamir's Request": 8,
                  'Thieves at the Throat': 14, 'In Hiding': 4, 'Fishing Tournament': 7, 'Missing Students': 8,
                  # Not on Crimson Flower (Fire Emblem Wiki: 'Not available in the Black Eagles route if Byleth sides with Edelgard').
                  'Eagle Eye': (12, ['ss', 'am', 'vw'])}
# Balthus's quest, the Expansion Pass's (Fire Emblem Wiki: 'Paid DLC exclusive; added in version 1.2.0'), on every route.
PASS_QUESTS = {'Thieves at the Throat'}
# No Stone Unturned's three records, one asked by each house leader (+4): the Black Eagles', the Blue Lions', the Golden Deer's.
QUEST_HOUSE = {2: 'be', 3: 'bl', 4: 'gd'}
HOUSE_NAMES = {'be': 'the Black Eagles', 'bl': 'the Blue Lions', 'gd': 'the Golden Deer'}
# The Training Grounds' monthly tournaments, the prize for the first win in each (Fire Emblem Wiki's Arena page, 'List of tournaments':
# the tournament data isn't among the files read), by the chapter of its month: White Clouds' in every house, then each route's.
TOURNAMENTS = {
    None: {4: 'Steel Sword+', 5: 'Intermediate Seal', 6: 'Steel Axe+', 7: 'Intermediate Seal', 8: 'Steel Gauntlets+', 9: 'Silver Shield',
           10: 'Advanced Seal', 11: 'Advanced Seal'},
    'ss': {12: 'Silver Lance', 14: 'Silver Sword+', 15: 'Silver Lance+', 16: 'Silver Bow+', 17: 'Magic Staff', 18: 'Silver Axe+',
           20: 'Silver Gauntlets+', 21: 'Master Seal'},
    'am': {12: 'Silver Lance', 14: 'Silver Sword+', 15: 'Silver Lance+', 16: 'Silver Bow+', 17: 'Magic Staff', 18: 'Silver Axe+',
           19: 'Silver Gauntlets+', 20: 'Master Seal', 21: 'Master Seal'},
    'vw': {12: 'Silver Lance', 14: 'Silver Sword+', 15: 'Silver Lance+', 16: 'Silver Bow+', 17: 'Silver Axe+', 18: 'Silver Gauntlets+',
           19: 'Master Seal', 21: 'Master Seal', 22: 'Master Seal'},
    'cf': {13: 'Silver Sword+', 14: 'Silver Lance+', 15: 'Silver Bow+', 16: 'Silver Axe+', 17: 'Master Seal'},
}
# Chapter 7's fishing contest: a Steel Sword for beating Catherine (Fire Emblem Wiki's Steel Sword).
FISHING = (7, 'Steel Sword', 'Prize for beating Catherine in the fishing contest')


# Anna's shop opens with the quest 'The Secret Shop', in every route's Chapter 15 (Fire Emblem Wiki's quest list).
ANNA_SHOP = 15
# The greenhouse (open from Chapter 1, with the quest 'Green Thumb Beginnings'): the seeds whose harvest can hold each of the lesser
# stat boosters (Fire Emblem Wiki's item pages; the greenhouse's own table isn't read).
GREENHOUSE = {
    'Rocky Burdock': 'Mixed Herb, Angelica or Purple Flower Seeds', 'Premium Magic Herbs': 'Southern Fódlan or Yellow Flower Seeds',
    'Ailell Pomegranate': 'Morfis-Plum, Morfis or Green Flower Seeds', 'Speed Carrot': 'Nordsalat or Pale-Blue Flower Seeds',
    'Miracle Bean': 'Boa-Fruit or Mixed Fruit Seeds', 'Ambrosia': 'Root Vegetable or Eastern Fódlan Seeds',
    'White Verona': 'Vegetable or Red Flower Seeds', 'Golden Apple': 'Northern Fódlan, Albinean or White Flower Seeds',
    'Fruit of Life': 'Western Fódlan or Blue Flower Seeds',
}
# The Expansion Pass's quest 'A Peculiar Trend' (Anna, from Chapter 4; repeatable, for Trade Secrets): one of the nine stat boosters at
# random each time (Fire Emblem Wiki's quest list; the quest table holds no reward for it).
PECULIAR_TREND = ['Seraph Robe', 'Energy Drop', 'Spirit Dust', 'Secret Book', 'Speedwing', 'Goddess Icon', 'Giant Shell', 'Talisman',
                  'Black Pearl']
# What Fire Emblem Wiki alone gives (no file read so far): (item, map ids, kind, words, the Expansion Pass's).
WIKI_ITEMS = [
    # 'DLC Supplies: Byleth's bed, take the Sacred Items Set' and 'the Cindered Shadows Reward (only available if Chapter 7 of
    # Cindered Shadows was completed)': at the monastery, from Chapter 1.
    *[(n, ['fe16-0'], 'gift-later', "Taken from Byleth's bed, the Sacred Items Set", True)
      for n in ('Sacred Galewind Shoes', 'Sacred Floral Robe', 'Sacred Snowmelt Drop', 'Sacred Moonstone')],
    ('Chalice of Beginnings', ['fe16-0'], 'gift-later', "Taken from Byleth's bed once Cindered Shadows is cleared", True),
    # 'Automatically on Byleth's birthday' (the day picked at the start of the game), from your house.
    ('Black Eagle Pendant', ['fe16-1-be'], 'gift',
     "Given on Byleth's birthday (the day picked at the start), unless it falls in the Lone Moon and Byleth sides with the Church", False),
    ('Blue Lion Brooch', ['fe16-1-bl'], 'gift', "Given on Byleth's birthday (the day picked at the start)", False),
    ('Golden Deer Bracelet', ['fe16-1-gd'], 'gift', "Given on Byleth's birthday (the day picked at the start)", False),
    ('White Dragon Scarf', ['fe16-6'], 'event-later',
     "Given by Seteth at the end of the chapter, if Flayn was rescued in the Horsebow Moon's first week", False),
    ('White Dragon Scarf', 'ss12', 'gift', "Given on Byleth's birthday where it falls in the Lone Moon (in place of the Black Eagle Pendant)",
     False),
]


def wiki_item_sources(sources):
    """The greenhouse's boosters, A Peculiar Trend's and the other items only Fire Emblem Wiki gives (`WIKI_ITEMS`), as sources: the
    greenhouse and the quest's are chances (`random`), and the Expansion Pass's lines say so (its switch)."""
    def add(name, map_id, kind, text, **more):
        assert any(D.listed_item(g) and item_name(g) == name for g in range(600, 1200)), name
        sources.setdefault(name, []).append({'mapId': map_id, 'kind': kind, 'text': text, **more})
    for name, seeds in GREENHOUSE.items():
        for map_id in chapter_maps(1):
            add(name, map_id, 'garden', f'Sometimes harvested in the greenhouse, from {seeds}', random=True)
    for name in PECULIAR_TREND:
        for map_id in chapter_maps(4):
            add(name, map_id, 'quest', 'Reward for the quest "A Peculiar Trend", one of the nine stat boosters at random (the Expansion Pass)',
                random=True)
    for name, ids, kind, text, pass_ in WIKI_ITEMS:
        for map_id in (chapter_maps(12, keys=['ss']) if ids == 'ss12' else ids):
            add(name, map_id, kind, text + (' (the Expansion Pass)' if pass_ else ''))


def chapter_maps(chapter, keys=None, houses=None):
    """A chapter's maps on the routes `keys` (all four by default) or, in White Clouds, the houses `houses`: its house's own map where
    the chapter is one, else the shared one; from Chapter 12 each route's own."""
    if chapter < PART_TWO:
        hs = houses or ['be', 'bl', 'gd']
        return [f'fe16-{chapter}-{h}' for h in hs] if chapter in PER_HOUSE else [f'fe16-{chapter}']
    return [f'fe16-{D.flow(route)[chapter]}-{key}' for key, _, _, (route,) in ROUTES if keys is None or key in keys]


def quest_and_tournament_sources(source):
    """Quests' rewards (the quest table, chaptered from the wiki) and the tournaments' and fishing contest's prizes (the wiki's)."""
    for i, r in enumerate(D.table(QUEST_FILE, 0)):
        name = D.text(QUEST_NAME + i)
        if name not in QUEST_CHAPTERS:
            continue
        house = QUEST_HOUSE.get(r[4]) if name == 'No Stone Unturned' else None
        words = f'Reward for the quest "{name}"' + (f' (in {HOUSE_NAMES[house]})' if house else '') + \
            (' (the Expansion Pass)' if name in PASS_QUESTS else '')
        chapter, keys = QUEST_CHAPTERS[name] if isinstance(QUEST_CHAPTERS[name], tuple) else (QUEST_CHAPTERS[name], None)
        for g in struct.unpack_from('<5H', r, 32):
            if D.listed_item(g):
                for map_id in chapter_maps(chapter, keys=keys, houses=[house] if house else None):
                    source(item_name(g), map_id, 'quest', words)
    for key, prizes in TOURNAMENTS.items():
        for chapter, prize in prizes.items():
            assert item_name(next(g for g in range(10, 1400) if item_name(g) == prize)) == prize, prize
            for map_id in chapter_maps(chapter, keys=None if key is None else [key]):
                source(prize, map_id, 'reward', "Prize for first winning the month's tournament at the Training Grounds")
    chapter, prize, words = FISHING
    for map_id in chapter_maps(chapter):
        source(prize, map_id, 'reward', words)


# The blacksmith's forging (fixed_shopdata.bin section 4): a weapon, gold and a material make another weapon, from the professor level
# the record names (+10: an index in E, E+, D, D+ ... S+; Fire Emblem Wiki's forging table gives the same levels). The blacksmith opens
# with the quest "Forge the Way" in Chapter 5's month (Fire Emblem Wiki).
PROFESSOR_LEVELS = ['E', 'E+', 'D', 'D+', 'C', 'C+', 'B', 'B+', 'A', 'A+', 'S', 'S+']
FORGE_MATERIAL = 5056    # a material's name: text table 1's string at 5056 + its number (64 Smithing Stone .. 71 Venomstone)
FORGE_OPENS = 5          # the chapter the blacksmith opens in


def forging(sources, maps):
    """Each weapon the blacksmith forges, as a source where both it and the weapon it's forged from can be had: from Chapter 5, or
    from where the base weapon first turns up on each route, story or side list (a weapon forged from a forged one waits for that)."""
    chapter = {m['id']: m['chapter'] for m in maps}
    group = {m['id']: m['route'] if m['route'] != 'Story' else (m['id'].split('-')[2] if m['id'].count('-') > 1 else '')
             for m in maps}
    recipes = D.forge_list()
    for _ in range(4):   # forged from forged: Silver Sword+ from a Silver Sword forged from a Steel Sword
        for f in recipes:
            base, made = D.weapon_label(f['from']), D.weapon_label(f['made'])
            # Only a base you can have: what a foe carries and nothing gives you isn't one.
            have = [x for x in sources.get(base, []) if x['mapId'] in chapter and not x['kind'].startswith('foe')]
            if not have or f['from'] == f['made']:
                continue
            # 'a Steel Sword', 'an Iron Sword', but 'Iron Gauntlets', 'Rusted Gauntlets (Iron Gauntlets)', 'Killer Knuckles'.
            article = '' if base.split(' (')[0].endswith('s') else 'an ' if base[0] in 'AEIOU' else 'a '
            words = (f"Forged from {article}{base} at the blacksmith (professor level "
                     f"{PROFESSOR_LEVELS[f['level']]}): {f['price']:,} gold and {f['amount']} {D.text(FORGE_MATERIAL + f['material'])}")
            first = {}
            for x in have:
                key = group[x['mapId']]
                if key not in first or chapter[x['mapId']] < chapter[first[key]]:
                    first[key] = x['mapId']
            # Where the story has the base weapon, a side list's (a paralogue's, an auxiliary battle's) adds nothing.
            story = {k: v for k, v in first.items() if k not in ('Paralogue', 'Auxiliary')}
            for map_id in (story or first).values():
                # The main story's blacksmith opens in Chapter 5; Cindered Shadows, a story of its own, forges where it has the base
                # (its scrap heap's Rusted weapons from its Chapter 2).
                at = map_id if chapter[map_id] >= FORGE_OPENS or group[map_id] == CINDERED[1] else 'fe16-5'
                line = {'mapId': at, 'kind': 'forge', 'text': words}
                if line not in sources.setdefault(made, []):
                    sources[made].append(line)


def write_opens(opens):
    """src/data/fe16/fe16Opens.ts: the chapter each paralogue opens in, per route (the spoiler block opens it there)."""
    lines = [
        '/*',
        f' * GENERATED by scripts/{SCRIPT} from the monastery\'s paralogue script. Do not edit by hand.',
        ' */',
        '',
        '/** The chapter each paralogue opens in (its month, before the chapter\'s battle), per route. */',
        'export const FE16_OPENS: Record<string, Record<string, number>> = ' + json.dumps(opens, indent=2, ensure_ascii=False),
    ]
    gm.write(GAME, 'fe16Opens.ts', lines)


def clean(text):
    """The game's text without its colour codes, Byleth's name for its placeholder."""
    out = text.replace('\x1bS0', 'Byleth')
    while '\x1bC' in out:
        i = out.index('\x1bC')
        out = out[:i] + out[i + 3:]
    return out.replace('\x1bR', '').replace('\n', ' ').rstrip('.')


if __name__ == '__main__':
    main()
