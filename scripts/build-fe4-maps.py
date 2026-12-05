"""
Builds src/data/fe4/fe4Terrain.ts and src/data/fe4/fe4Maps.ts: Genealogy of the Holy War's chapter maps and terrain, read from the
user's own ROM (scripts/fe4_rom.py), with the game's own decompression routine run by scripts/fe4_cpu.py.

How the ROM keeps a chapter (found by tracing a chapter load in Mesen; details in data-raw/fe4/README.md):
  - a table of twelve 3-byte pointers at $88:9FC3 (Prologue, Chapters 1-10, the Final Chapter) leads to 27-byte chapter records;
  - a record holds the compressed map (a 64 x 64 grid of u16: the low 10 bits are a metatile, 16 x 16 pixels), the compressed
    metatile graphics, and the compressed terrain table (one byte per metatile: the terrain id);
  - byte 21 of the record is the width and byte 23 the height, each in units of 16 tiles (the Prologue is 64 x 32, the rest 64 x 64);
  - the terrain id indexes the movement cost table (15 movement types x 26 ids, $83:987D) and the avoid table ($83:9A25).

The English names (chapters, classes, characters, castles, items, terrain) are Lil' Nordion's (scripts/fe4_names.py); bosses are named
from Serenes Forest's boss and NPC tables, as the dialogue the patch shows spells them (not its unused older drafts), which needs a
network connection. Run:
    python scripts/build-fe4-maps.py
"""
import html
import json
import os
import re
import sys
import urllib.request
from html.parser import HTMLParser

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fe4_cpu import Cpu, rom_offset  # noqa: E402
from fe4_rom import ITEM_COUNT, R, item as rom_item, u16  # noqa: E402
from terrain_codes import encode_row  # noqa: E402
import fe4_art  # noqa: E402
import fe4_events as ev  # noqa: E402
import fe4_names as ln  # noqa: E402

import importlib.util  # noqa: E402


ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
OUT_DIR = os.path.join(ROOT, 'src', 'data', 'fe4')

CHAPTER_TABLE = 0x89FC3   # 12 x 3-byte SNES pointers to the chapter records
# $86:C6A2, which a Final Chapter scene calls (op 0x45): LDA #$002B (Julia), the weapon check ($84:FE8F), LDA #$005E (instance 94, a
# Lightning), JSL $84:F1F0 (give it).
JULIA_LIGHTNING_CODE = (bytes.fromhex('a92b00'), bytes.fromhex('228ffe84'), bytes.fromhex('a95e00'), bytes.fromhex('22f0f184'))
CLASSES = 0x38FCD         # 31 bytes each, 72 entries
MOVE_COSTS = 0x3987D      # u16 offsets from here: one row of 26 terrain ids per movement type
AVOID = 0x39A25           # one signed byte per terrain id: the walkers' table ($83:9A25)
AVOID_FLIERS = 0x39A3F    # the fliers' ($83:9A3F, picked by the class record's +0x1B through $83:9A21): 0 but on the Temple
STEPS = 0x6A91A           # $86:A91A: what a table cost costs, in tenths of a move ($86:A8C5; a move is Mov x 10 + 1, $84:9D61)
CHURCH_HEAL = 22          # $84:B094: a unit on a Church is healed to full as the turn starts; yours pay 5 gold an HP ($84:B0F0)
CHAPTER_DATA = 0x86C760   # 3-byte pointers to each chapter's data: [u16 locations][u16 map changes]...
GATE_BELOW = 2            # a castle is entered from its gate, two rows below its tile (the castle kind's record at $87:F453 + 6)
VILLAGE_STAGES = 0x7F0A4  # $87:F0A4: per village variant (its id & 3), a raided village's patch at each stage of its gold
# The chapters: id, number, heading. Their titles are the patch's (fe4_names.chapter_titles(), its turn record); the last chapter is
# the game's own Final Chapter (終章; the patch says Endgame), as the Roster names it (the user's call, 2026-11-26).
CHAPTERS = [
    ('fe4-prologue', 0, 'Prologue', ''),
    ('fe4-1', 1, 'Ch.1', ''),
    ('fe4-2', 2, 'Ch.2', ''),
    ('fe4-3', 3, 'Ch.3', ''),
    ('fe4-4', 4, 'Ch.4', ''),
    ('fe4-5', 5, 'Ch.5', ''),
    ('fe4-6', 6, 'Ch.6', ''),
    ('fe4-7', 7, 'Ch.7', ''),
    ('fe4-8', 8, 'Ch.8', ''),
    ('fe4-9', 9, 'Ch.9', 'For Whose Sake'),
    ('fe4-10', 10, 'Ch.10', 'Light and Dark'),
    ('fe4-final', 11, 'Final', ''),
]

# Terrain id -> (the builder's letter, the name Serenes Forest gives it). Ids the maps never use (10, 11, 16, 17, 19-21, 23) are
# left out; the build stops if one turns up.
# Each terrain id's letter (scripts/terrain_codes.py turns it into a code) and its name, the one Lil' Nordion draws in the terrain
# window (fe4_names.terrain_names(), checked against the drawn letters; filled in by main()).
TERRAIN = {
    0: ('C', ''), 1: ('D', ''), 2: ('C', ''), 3: ('.', ''), 4: ('f', ''), 5: ('a', ''), 6: ('w', ''), 7: ('m', ''), 8: ('s', ''), 9: ('N', ''),
    12: ('g', ''), 13: ('#', ''), 14: ('y', ''), 15: ('b', ''), 17: ('.', ''), 18: ('v', ''), 19: ('r', ''), 22: ('h', ''), 24: ('C', ''),
    25: ('R', ''),
}
# Terrain 17 is a gate with a plain's numbers and nothing else (Chapter 7's opening puts six on plain and road), so it's plain; Bragi
# Tower is a peak's (fliers only, and fliers get no Avoid from terrain); Ruins (19) are what a razed village's houses become.
# The movement types that have identical costs everywhere share one column on the page. (type numbers, the page's name)
MOVE_GROUPS = [
    ((0,), 'Knights'), ((1,), 'Promoted knights'), ((2,), 'Fliers'), ((3,), 'Swordfighters & archers'), ((4,), 'Armors'),
    ((5, 9), 'Soldiers & lords'), ((6,), 'Axe fighters'), ((7,), 'Barbarians & hunters'), ((8,), 'Pirates'),
    ((10, 14), 'Mages & priests'), ((11, 12), 'Thieves & civilians'),
]
SERENES = 'https://serenesforest.net/genealogy-of-the-holy-war/classes/base-stats/'
UNIT_LISTS = 0x1C000      # 57 u16 offsets (from here) to lists of 8-byte unit records, each ended by 0xFFFF
CHARACTERS = 0x38000 + 0x2DF5   # u16 count*2, then u16 offsets (from here) to each character's record, id 1 upward
# The lists each chapter's opening loads, as the game was seen loading them (python scripts/fe4_mesen.py lists 0 11): the build checks
# that reading the opening scripts gives the same. A chapter owns its opening lists and every list up to the next chapter's first one.
OPENING_LISTS = {0: [0], 1: [7, 2], 2: [8], 3: [13], 4: [18], 5: [24], 6: [30, 31], 7: [33, 34], 8: [37, 38], 9: [41, 42], 10: [46, 47], 11: [50]}
BOSS_PAGES = ['boss-data', 'npc-data']


def serenes_classes():
    """Serenes' class table: [(name, hp, str, mag, skl, spd, def, mdf, mov)] in its order."""
    req = urllib.request.Request(SERENES, headers={'User-Agent': 'Mozilla/5.0'})
    page = urllib.request.urlopen(req, timeout=60).read().decode('utf-8', 'replace')
    rows = []
    for r in re.findall(r'<tr.*?</tr>', page, flags=re.S):
        c = [html.unescape(re.sub(r'<.*?>', '', x)).strip() for x in re.findall(r'<t[dh].*?</t[dh]>', r, flags=re.S)]
        if len(c) == 10 and c[0] != 'Class':
            rows.append((c[0].rstrip(' *'), *[int(x) for x in c[1:9]]))
    return rows


SERENES_CLASSES = {}   # Serenes' class names by class id: its boss tables name classes this way


def class_names():
    """ROM class index -> English name, from Lil' Nordion's class table. Serenes' class table is in the ROM's order, Free Knight
    included, and is used to check the stats: the ROM keeps each class's
    base stats one 31-byte slot early (class i's stats sit in slot i-1; the first five knights share theirs, so only later classes
    show it), which this checks: Str, Mag, Skl, Spd, Def and Mdf of slot i-1 must equal Serenes' row i."""
    rows = serenes_classes()
    assert len(rows) == 72, len(rows)
    for i in range(1, 71):
        slot = CLASSES + (i - 1) * 31
        assert tuple(rows[i][2:8]) == tuple(R[slot + 0x19:slot + 0x1F]), ('class', i, rows[i])
    SERENES_CLASSES.update({i: rows[i][0] for i in range(72)})
    names = ln.class_names()
    return {i: names[i] for i in range(72)}


def chapter_headers():
    """Each chapter's script header, [chapter u16][opening script][event table] (3-byte pointers), found by their self-reference: the
    opening script follows the 8-byte header. Returns {chapter: (bank, opening script address)}."""
    found = {}
    for o in range(len(R) - 8):
        n = R[o]
        if n <= 11 and R[o + 1] == 0:
            p1 = R[o + 2] | R[o + 3] << 8
            b1 = R[o + 4]
            p2 = R[o + 5] | R[o + 6] << 8
            if R[o + 7] == b1 and b1 >= 0x80 and (b1 & 0x3F) == o >> 16 and p1 == (o & 0xFFFF) + 8 and p1 < p2 < p1 + 0x4000:
                found[n] = (b1, p1)
    assert sorted(found) == list(range(12)), sorted(found)
    return found


def inline_cmds(op, args):
    """The event commands an action runs, in order: the command itself (unless it runs a scene: 0x30), then the scene's inline event
    commands (scene ops 0x4A and 0x4D); a scene's walk (scene op 0x24 [unit u16][mode][x1][y1][x2][y2], mode 1 a unit walking onto
    the map) as ('walk', operands)."""
    out = [] if op == 0x30 else [(op, args)]
    for o, x in ev.action_scene((op, args)):
        if o in ev.INLINE_OPS and x:
            out.append((x[0], x[1:]))
        elif o == 0x24 and len(x) >= 7:
            out.append(('walk', x))
    return out


def chapter_events(chapter):
    """A chapter's events in the table's order: ('open', None, cmds, scene) for the opening script, ('trigger', t, cmds, scene) for
    each trigger, and ('block', [blocks], cmds, scene) for each run of block commands under one condition (the table lists them one at a
    time); `scene` is the raw scene commands they run (where units are put)."""
    bank, opening, _ = ev.chapter_headers()[chapter]
    script = ev.script(bank, opening)
    out = [('open', None, [c for _, op, a in script for c in inline_cmds(op, a)], [c for _, op, a in script for c in ev.action_scene((op, a))])]
    triggers, blocks = ev.event_table(chapter)
    for t in triggers:
        out.append(('trigger', t, inline_cmds(*t['action']) if t['action'] else [], ev.action_scene(t['action']) if t['action'] else []))
    for b in blocks:
        last = out[-1]
        if last[0] == 'block' and (last[1][0]['turn'], last[1][0]['flags']) == (b['turn'], b['flags']):
            last[1].append(b)
            last[2].extend(inline_cmds(b['op'], b['args']))
            last[3].extend(ev.action_scene((b['op'], b['args'])))
        else:
            out.append(('block', [b], inline_cmds(b['op'], b['args']), list(ev.action_scene((b['op'], b['args'])))))
    return out


def relation_set(cmds, army):
    """The relation to your army the last `4D [relation] [a] [b]` in cmds gives `army` (it's symmetric, $84:C1A5: either side may be
    yours), or None. Relations: 1 hostile, 2 friendly, 3 neither (it clears both bits, $84:C1DD)."""
    out = None
    for o, x in cmds:
        if o == 0x4D and len(x) >= 3 and (x[1], x[2]) in ((army, 0), (0, army)):
            out = x[0]
    return out


def army_relations(events):
    """{army: its relation to yours as it comes onto the map}: the opening's, and for an army an event creates (`4B [army] [def]`,
    $84:BBD2), that event's own; one no `4D` sets is neutral."""
    out = {}
    for _, _, cmds, _ in events:
        for o, x in cmds:
            if o == 0x4B and x[0] and x[0] not in out:
                r = relation_set(cmds, x[0])
                out[x[0]] = r if r is not None else 3
    return out


def character(i):
    """The character table's record for a unit id: 38 bytes for a named character (kind 0 playable, kind 2 named foe or NPC), 13 for a
    generic foe (kind 3), 12 for kind 1."""
    n = u16(CHARACTERS) // 2
    a = CHARACTERS + u16(CHARACTERS + 2 * (i - 1))
    return R[a:CHARACTERS + u16(CHARACTERS + 2 * i)] if i < n else R[a:a + 13]


def unit_lists():
    offsets = [u16(UNIT_LISTS + 2 * i) for i in range(57)]
    out = []
    for off in offsets:
        p, recs = UNIT_LISTS + off, []
        while u16(p) != 0xFFFF:
            recs.append(bytes(R[p:p + 8]))
            p += 8
        out.append(recs)
    return out


def opening_lists():
    """{chapter: [lists]} each chapter's opening loads, in order: `4A nn` in the opening script, or in a scene it runs (`30`)."""
    out = {}
    for chapter, (bank, opening, _) in ev.chapter_headers().items():
        found = []
        for _, op, a in ev.script(bank, opening):
            if op == 0x4A:
                found.append(a[0])
            found += ev.action_lists((op, a))
        out[chapter] = found
    assert out == OPENING_LISTS, out
    return out


def owned_lists():
    """{chapter: [list indexes]}: its opening lists and every list up to the next chapter's first."""
    firsts = [min(OPENING_LISTS[c]) for c in range(12)]
    assert firsts == sorted(firsts)
    return {c: list(range(firsts[c], firsts[c + 1] if c < 11 else 57)) for c in range(12)}


BOSS_CHAPTER = {'P': 0, 'F': 11}


def boss_rows():
    """Serenes' boss and NPC tables: [(chapter, name, class, level, source page)]."""
    rows = []
    for page in BOSS_PAGES:
        req = urllib.request.Request('https://serenesforest.net/genealogy-of-the-holy-war/characters/' + page + '/', headers={'User-Agent': 'Mozilla/5.0'})
        text = urllib.request.urlopen(req, timeout=60).read().decode('utf-8', 'replace')
        for r in re.findall(r'<tr.*?</tr>', text, flags=re.S):
            c = [html.unescape(re.sub(r'<.*?>', '', x)).strip() for x in re.findall(r'<t[dh].*?</t[dh]>', r, flags=re.S)]
            if len(c) >= 6 and c[0] != 'Ch' and c[3].isdigit():
                c[1] = c[1].replace('�', 'ä').replace('’', 'ä')  # Serenes' Deetäver loses its umlaut in the page's encoding
                ch = BOSS_CHAPTER.get(c[0]) if c[0] in BOSS_CHAPTER else int(c[0]) if c[0].isdigit() else None
                if ch is not None:
                    rows.append((ch, c[1], c[2], int(c[3]), page))
    return rows


# Serenes' item pages, only to read its boss item tables: its rows are in the ROM's order, each matched to the next ROM item with the
# same Mt, Hit, Wt, range, rank, price and uses, so a fan name ("Hell", "Yotsmungand") lands on the ROM's item.
BASE = 'https://serenesforest.net/genealogy-of-the-holy-war/inventory/'
PAGES = ['swords', 'lances', 'axes', 'bows', 'fire-thunder-wind', 'light-dark', 'staves']


class Rows(HTMLParser):
    """Every table row on a page, as a list of cell text."""

    def __init__(self):
        super().__init__()
        self.rows, self.row, self.cell = [], None, None

    def handle_starttag(self, tag, attrs):
        if tag == 'tr':
            self.row = []
        elif tag in ('td', 'th') and self.row is not None:
            self.cell = ''

    def handle_endtag(self, tag):
        if tag in ('td', 'th') and self.row is not None and self.cell is not None:
            self.row.append(' '.join(self.cell.split()))
            self.cell = None
        elif tag == 'tr' and self.row is not None:
            if self.row and self.row[0] != 'Icon':
                self.rows.append(self.row)
            self.row = None

    def handle_data(self, data):
        if self.cell is not None:
            self.cell += data


def page(name):
    req = urllib.request.Request(BASE + name + '/', headers={'User-Agent': 'Mozilla/5.0'})
    p = Rows()
    p.feed(urllib.request.urlopen(req, timeout=60).read().decode('utf-8', 'replace'))
    return p.rows


def serenes():
    """Serenes' rows in page order, minus the 'Broken X (*)' and 'Empty Book' rows (the ROM keeps those apart from the rest)."""
    out = []
    for name in PAGES:
        for r in page(name):
            if r[1].startswith('Empty Book') or (r[1].startswith('Broken') and r[6 if name != 'staves' else 3] == '*'):
                continue
            out.append((name, r))
    return out


def rng(text):
    a, _, b = text.partition('~')
    return (int(a), int(b or a))


def same(kind, r, it):
    """Whether a Serenes row describes this ROM item (the numbers the page and the table share)."""
    if kind == 'staves':
        return it['kind'] == 'staff' and str(it['rank']) == r[3] and (r[1].startswith('Broken') or str(it['price']) == r[4]) and str(it['uses']) == r[5] and it['range'] == rng(r[2])
    mt, wt, hit, rg, rank, worth, uses = r[2:9]
    broken = r[1].startswith('Broken')
    return (it['kind'] == 'weapon' and (str(it['mt']) == mt or not mt.isdigit()) and str(it['wt']) == wt and str(it['hit']) == hit and it['range'] == rng(rg)
            and str(it['rank']) == rank and (broken or str(it['price']) == worth) and str(it['uses']) == uses)


def match():
    """[(ROM item id, Serenes page, Serenes row, ROM item)] for every Serenes row, in the ROM's order."""
    rows = serenes()
    items = [rom_item(i) for i in range(ITEM_COUNT)]
    cursor, matched = 0, []
    for kind, r in rows:
        while cursor < len(items) and not same(kind, r, items[cursor]):
            cursor += 1
        assert cursor < len(items), ('no ROM item for', r)
        matched.append((cursor, kind, r, items[cursor]))
        cursor += 1
    return matched


def boss_items():
    """Serenes' boss and NPC item tables: {(chapter, name): [item names as Serenes writes them]}."""
    out = {}
    for page in BOSS_PAGES:
        req = urllib.request.Request('https://serenesforest.net/genealogy-of-the-holy-war/characters/' + page + '/', headers={'User-Agent': 'Mozilla/5.0'})
        text = urllib.request.urlopen(req, timeout=60).read().decode('utf-8', 'replace')
        for r in re.findall(r'<tr.*?</tr>', text, flags=re.S):
            c = [html.unescape(re.sub(r'<.*?>', '', x)).strip() for x in re.findall(r'<t[dh].*?</t[dh]>', r, flags=re.S)]
            if len(c) == 6 and c[0] != 'Ch' and not c[3].isdigit():
                ch = BOSS_CHAPTER.get(c[0]) if c[0] in BOSS_CHAPTER else int(c[0]) if c[0].isdigit() else None
                if ch is not None:
                    out[(ch, c[1].replace('\ufffd', 'ä'))] = [x.strip() for x in c[3].split(',') if x.strip()]
    return out


def ring_names():
    """Serenes' ring names, for the ROM's ring ids 0x6A upward (the page lists them in the table's order)."""
    req = urllib.request.Request('https://serenesforest.net/genealogy-of-the-holy-war/inventory/items/', headers={'User-Agent': 'Mozilla/5.0'})
    text = urllib.request.urlopen(req, timeout=60).read().decode('utf-8', 'replace')
    names = []
    for r in re.findall(r'<tr.*?</tr>', text, flags=re.S):
        c = [html.unescape(re.sub(r'<.*?>', '', x)).strip() for x in re.findall(r'<t[dh].*?</t[dh]>', r, flags=re.S)]
        if len(c) == 4 and c[1].endswith('Ring'):
            names.append(c[1])
    assert len(names) == 16, names
    return {0x6A + i: n for i, n in enumerate(names)}


NAME_CHART = 'https://serenesforest.net/genealogy-of-the-holy-war/general/name-chart/'
# Bosses whose name the patch's dialogue spells differently from Serenes (each read in context in the text the game shows: "You and
# Gerald are in charge", "Banba! Fódla! Ériu!", "Pisear, yer in charge o' the boys", "My apologies, Canut, but I'd like you to take
# charge of defending the castle", "Sounds like Sir Mousa's leading the charge", "Bishop Judas" at Galatia); the build checks that the
# patch shows each spelling (fe4_names.shown: its older drafts' Jabarro, Liza, Elliot, Pizare, Kanatz, Musar, Fotla and Eriu don't count).
BOSS_SPELLINGS = {
    'Gerrard': 'Gerald', 'Jacoban': 'Jacobi', 'Disler': 'Distler', 'Dobarl': 'Dobar', 'Maikov': 'Maykov', 'Morigan': 'Morrigan',
    'Muhammed': 'Muhammad', 'Papilion': 'Papilio', 'Pizarl': 'Pisear', 'Voltz': 'Völtz', 'Maybell': 'Meabel', 'Bleg': 'Breg',
    'Palmark': 'Polemarch', 'Rodan': 'Rodin', 'Vaha': 'Vaja', 'Coruta': 'Gortach', 'Vampa': 'Banba', 'Eliu': 'Ériu', 'Fetra': 'Fódla',
    'Deetäver': 'Díthorba', 'Maios': 'Myos', 'Magorn': 'Magon', 'Jabarro': 'Javarro', 'Liza': 'Raisa', 'Elliot': 'Eliot',
    'Kanatz': 'Canut', 'Musar': 'Mousa', 'Juda': 'Judas',
}
LORDS = {c: 'Sigurd' if c <= 5 else 'Seliph' for c in range(12)}   # the first generation's lord, then the second's (Lil' Nordion's names)
VILLAGE_GOLD = 0x7F453     # u16 offsets per location kind (0 castle, 2 village) to [gold u16][footprint]: what a village holds


def name_chart():
    """Serenes' name chart: {Japanese name: (the fan translation's name, which its pages use; the official one, where there is one)}."""
    req = urllib.request.Request(NAME_CHART, headers={'User-Agent': 'Mozilla/5.0'})
    text = urllib.request.urlopen(req, timeout=60).read().decode('utf-8', 'replace')
    out = {}
    for r in re.findall(r'<tr.*?</tr>', text, flags=re.S):
        c = [html.unescape(re.sub(r'<.*?>', '', x)).strip() for x in re.findall(r'<t[dh].*?</t[dh]>', r, flags=re.S)]
        if len(c) >= 5 and c[0] and c[0] != 'Japanese name':
            out[c[0]] = (c[3], c[4])
    return out


SUBSTITUTES = 0x69CA5   # $86:9CA5: from unit id 0x19 on, the id each counts as in a talk check ($86:9C95)


def substitute_ids():
    """{child id: substitute id}: the second generation's children (ids 0x32-0x3F) and the substitutes the game places when a child
    doesn't exist. The talk checks map a child to its substitute through this table ($86:9C95), so either answers a talk."""
    return {i: R[SUBSTITUTES + i - 0x19] for i in range(0x19, 0x40) if R[SUBSTITUTES + i - 0x19] != i}


def narration_names(chart, bosses):
    """{unit id: fan name}: the chapter openings' map tours name a character, then point the camera at its unit (`82 nn [unit u16]
    00`, nn even: Chapter 1's キンボイス, then `82 06 48 00`). Only the generic and named records (kinds 3 and 2), and only names of
    Serenes' boss and NPC tables."""
    known = {r[1] for r in bosses}
    out = {}
    for m in re.finditer(rb'\x82([\x02-\x1e])(.)(.)\x00', R, flags=re.S):
        ident = m.group(2)[0] | m.group(3)[0] << 8
        if m.group(1)[0] % 2 or not 1 <= ident < u16(CHARACTERS) // 2 or character(ident)[0] not in (2, 3):
            continue
        for run in reversed(re.findall(r'[ァ-ヴー]{2,}', ev.decode(R[max(0, m.start() - 40):m.start()]))[-2:]):
            if run in chart and chart[run][0] in known:
                out.setdefault(ident, chart[run][0])
                break
    return out


def names_list(names, pairs, children=()):
    """Names joined for a sentence, a child and the substitute standing in for them as 'Lester or Deimne'; also how many there are."""
    out, seen = [], set()
    for n in names:
        if n in seen:
            continue
        other = pairs.get(n)
        if other in names:
            out.append(f'{n} or {other}' if n in children else f'{other} or {n}')
            seen |= {n, other}
        else:
            out.append(n)
            seen.add(n)
    return (', '.join(out[:-1]) + ' and ' + out[-1]) if len(out) > 1 else out[0], len(out)


def village_gold():
    return u16(VILLAGE_GOLD + u16(VILLAGE_GOLD + 4))


def article(item):
    return ('an ' if item[0] in 'AEIOU' else 'a ') + item


def gift(type_, name):
    """An item handed over, in words: a holy weapon (rank 0xFF) by its name alone ('Tyrfing'), anything else with its article."""
    return name if rom_item(type_)['rank'] == '*' else article(name)


def build_units(heights, classes, tables, grids):
    """{chapter: (units, reinforcement groups, events)} from the unit lists and the event tables (scripts/fe4_events.py), with the
    armies' relations from each chapter's opening script. `events` holds the castles, villages, notes and the castle that wins."""
    cpu = Cpu()
    lists = unit_lists()
    opening = opening_lists()
    owned = owned_lists()
    items = ln.item_names()
    bosses = boss_rows()
    carried_by = boss_items()
    # Serenes' item names to the patch's: the rows matched to ROM ids by their numbers, the rest through the name chart below.
    item_en = {m[2][1].replace('’', "'"): items[m[0]] for m in match()}
    chart = name_chart()
    lnames = ln.character_names()
    # Serenes' (fan) names to the patch's: the playable ones through the ROM's own kana name list, the rest through the patch's text.
    fan_to_ln = {chart[ev.character_name(i)][0]: lnames[i] for i in range(len(lnames)) if ev.character_name(i) in chart}
    by_fan = {fan: official for fan, official in chart.values()}

    def english(fan):
        """A Serenes (fan) name as the patch spells it: its table for playable characters, its dialogue for the rest (the official
        name or Serenes' own, as the dialogue spells it, or BOSS_SPELLINGS); Serenes' when the dialogue never names them."""
        if fan in fan_to_ln:
            return fan_to_ln[fan]
        out = []
        for part in fan.split(' / '):
            if part in BOSS_SPELLINGS:
                assert ln.spelling(BOSS_SPELLINGS[part]) == BOSS_SPELLINGS[part], part
                out.append(BOSS_SPELLINGS[part])
            else:
                out.append(ln.spelling(by_fan.get(part), part) or part)
        return ' / '.join(out)

    places = ev.place_names()
    gold = village_gold()
    norm = lambda n: re.sub(r' \([MF]\)$', '', n)

    def item_name(instance):
        t = ev.instance_type(instance)
        return items.get(t, f'Item {t}')

    def playable(ident):
        """A playable character's English name, or None: kind 0 records hold the name index at +0x0F, kind 1 (the second
        generation's children) at +5."""
        t = character(ident)
        index = (t[0x0F] | t[0x10] << 8) if t[0] == 0 else (t[5] | t[6] << 8) if t[0] == 1 else None
        if index is None:
            return None
        return lnames[index]

    subs = substitute_ids()
    pairs = {}   # name -> the other of its pair
    for child, sub in subs.items():
        pairs[playable(child)], pairs[playable(sub)] = playable(sub), playable(child)
    child_of = {sub: child for child, sub in subs.items()}
    children = {playable(c) for c in subs}
    told = narration_names(chart, bosses)

    out = {}
    joined = set()   # the units whose own items have been counted: once, in the first chapter each joins you
    for chapter, (bank, y) in sorted(chapter_headers().items()):
        events = chapter_events(chapter)
        relation = army_relations(events)
        height = heights[chapter]
        width = 62
        rows = [r for r in bosses if r[0] == chapter]
        locs = {l[0]: l for l in ev.locations(chapter)}

        def info(rec):
            """(unit id, x, y, flag, army, template) for a record, or None for an empty one."""
            ident = rec[0] | rec[1] << 8
            return (ident, rec[2], rec[3], rec[4], rec[6], character(ident)) if ident else None

        def fields(t):
            """(class, level, carried item types) of a record. A generic foe's record (kind 3) holds two carried item types at +10 and
            the item instance it drops at +12; a named foe's or NPC's (kind 2) the same three at +0x23 (Hilda carries Bolganone and
            Hel and drops Bolganone). A playable character's are item instances (see the item sources below), not shown on the map."""
            kind = t[0]
            if kind == 3:
                return t[5], t[7], bytes(i for i in t[10:12] if i in items)
            if kind == 2:
                return t[9], t[10], bytes(i for i in t[0x23:0x25] if i in items)
            return (t[9], t[10], b'') if kind == 0 else (t[1], None, b'')

        def drop(t):
            """The item a foe drops when defeated, or None: an item instance (counted from 1) at +12 (kind 3) or +0x25 (kind 2)."""
            i = t[12] if t[0] == 3 else t[0x25] if t[0] == 2 and len(t) > 0x25 else 0xFF
            return items[ev.instance_type(i)] if 0 < i <= ev.INSTANCE_COUNT else None

        # A boss or named foe is a leader (flag 1, or 254 / 255) or a named record whose class and level are a row of Serenes'
        # boss table: the game keeps no name for them (its name table, $8D:920D, covers the 63 playable characters: $91:8D56 holds the
        # index under 0x3F). The opening narration's pointer at a unit names it first (Chapter 1's Kinbois is 0x48, not Genoa's
        # leader 0x5C). When more units fit a row than the table has names, only the flagged leaders take the name, else the one
        # given a battle quote of its own (trigger 0x0D [0][talker][FFFF][unit] showing text when anyone fights it: Chapter 2's Eliot,
        # 0x66, has one, the other Level 15 Duke Knight none), else the one holding a castle; a named record whose level isn't Serenes'
        # takes the chapter's one row of its class left (Eldigan: a Level 25 Paladin in Chapter 3's ROM, 23 on Serenes).
        castle_tiles = {(l[3], l[4]) for l in locs.values() if l[1] == 0}
        home_raw = (locs[0][3], locs[0][4])
        quoted = {t['args'][6] | t['args'][7] << 8 for t in ev.event_table(chapter)[0] if t['op'] == 0x0D and len(t['args']) >= 8}
        # A unit a scripted talk names is a character too (Chapter 10's Polemarch, who hands Seliph Tyrfing).
        spoken = {t['args'][i] | t['args'][i + 1] << 8 for t in ev.event_table(chapter)[0] if t['op'] in (0x04, 0x15, 0x16) for i in (0, 2)}
        candidates, names_for, name_of_id, used = {}, {}, {}, set()
        for k in owned[chapter]:
            for rec in lists[k]:
                d = info(rec)
                if d and d[4] in relation:
                    cls, level, _ = fields(d[5])
                    if d[0] in told:
                        names_for[(d[0], d[1], d[2])] = name_of_id[d[0]] = english(told[d[0]])
                        used.add(told[d[0]])
                    elif level is not None and d[5][0] != 0 and (d[5][0] != 3 or d[3] in (1, 254, 255) or (d[1], d[2]) in castle_tiles
                                                                 or d[0] in quoted | spoken):
                        candidates.setdefault((norm(SERENES_CLASSES.get(cls, '')), level), []).append(d)
        for key, found in candidates.items():
            row_names = sorted({r[1] for r in rows if r[3] == key[1] and norm(r[2]) == key[0] and r[1] not in fan_to_ln} - used)
            if not row_names:
                continue
            leaders = [d for d in found if d[3] == 1]
            heard = [d for d in found if d[0] in quoted]
            held_ = [d for d in found if (d[1], d[2]) in castle_tiles - {home_raw}]
            use = next((x for x in (found, leaders, heard, held_) if 0 < len(x) <= len(row_names)), [])
            used |= set(row_names) if use else set()
            for d in use:
                name = ' / '.join(row_names)
                if len(row_names) > 1:
                    # Several bosses share a class and level (Chapter 5's Barons): the one whose items Serenes lists is the one.
                    held = {items[i] for i in fields(d[5])[2]}
                    official = {fan: off for fan, off in chart.values()}
                    fits = [n for n in row_names if held & {item_en.get(x) or ln.spelling(official.get(x), x) or x for x in carried_by.get((chapter, n), [])}]
                    if len(fits) == 1:
                        name = fits[0]
                names_for[(d[0], d[1], d[2])] = english(name)
                name_of_id[d[0]] = english(name)
        by_class = {}
        for found in candidates.values():
            for d in found:
                if (d[0], d[1], d[2]) not in names_for and (d[5][0] == 2 or d[0] in spoken):
                    by_class.setdefault(norm(SERENES_CLASSES.get(fields(d[5])[0], '')), []).append(d)
        for cls_, found in by_class.items():
            left = sorted({r[1] for r in rows if norm(r[2]) == cls_ and r[1] not in fan_to_ln} - used)
            if len(left) == 1 and len({d[0] for d in found}) == 1:
                for d in found:
                    names_for[(d[0], d[1], d[2])] = name_of_id[d[0]] = english(left[0])
                used.add(left[0])

        def unit_name(ident):
            """Who a unit id is, for the event text: a playable character, a named foe of this chapter, a named record matching one
            row of Serenes' boss and NPC tables by class and level (this chapter's rows first, then the chapter's only row of that
            class: Eltshan is a Level 25 Paladin in the ROM, 23 on Serenes), or its class."""
            p = playable(ident)
            if p:
                return p
            if ident in name_of_id:
                return name_of_id[ident]
            t = character(ident)
            cls, level, _ = fields(t)
            klass = classes.get(cls, f'unit {ident:X}')
            sklass = SERENES_CLASSES.get(cls, klass)
            if t[0] in (2, 3):
                here = [r for r in bosses if r[0] == chapter]
                for found in ({r[1] for r in here if r[3] == level and norm(r[2]) == norm(sklass)},
                              {r[1] for r in bosses if r[3] == level and norm(r[2]) == norm(sklass)} if t[0] == 2 else set(),
                              {r[1] for r in here if norm(r[2]) == norm(sklass)}):
                    if len(found) == 1:
                        return english(found.pop())
            return 'the ' + klass

        def place(lid):
            kind, name, x, ly = locs[lid][1], locs[lid][2], locs[lid][3], locs[lid][4]
            return ln.place(places[name]) if kind == 0 else f'the village at ({x}, {height + 1 - ly})'

        def army(n):
            return 'your army' if n == 0 else {1: 'the enemy', 2: 'an allied army', 3: 'a neutral army'}.get(relation.get(n), f'army {n}')

        def phase(n):
            return 'your phase' if n == 0 else {1: 'the enemy phase', 2: 'the allied phase', 3: "a neutral army's phase"}.get(relation.get(n), f"army {n}'s phase")

        def make(rec, rel=None):
            """A unit as its army stands toward yours when it comes onto the map (`rel`; the army's starting relation by default)."""
            d = info(rec)
            if not d:
                return None
            ident, x, ty, flag, army_, t = d
            if army_ not in relation:
                return None  # your own army's placements aren't shown yet
            rel = relation[army_] if rel is None else rel
            cls, level, carried = fields(t)
            klass = classes.get(cls, f'Class {cls}')
            if rel != 1:
                named = playable(ident) or names_for.get((ident, x, ty))
                u = {'type': 'ally', 'name': named or klass, 'tile': [x, height + 1 - ty], '_army': army_, '_id': ident}
                if t[0] in (2, 3):
                    # What it carries and drops, should its army turn on yours (Chapter 2's Bishop and his Sleep Staff).
                    u['_carries'] = [items.get(i, f'Item {i}') for i in carried if i != 0xFF]
                    u['_drops'] = [x_ for x_ in [drop(t)] if x_]
                if not named:
                    u['generic'] = True
                if rel == 3:
                    u['neutral'] = True
                    u['note'] = 'Neutral to your army: it neither fights you nor helps you.'
                if named and level is not None:
                    u['note'] = ' '.join(x_ for x_ in (f'{klass}, Lv {level}.', u.get('note')) if x_)
                return u
            u = {'type': 'enemy', 'name': klass, 'tile': [x, height + 1 - ty], '_army': army_, '_id': ident}
            name = (playable(ident) if t[0] in (0, 1) else None) or names_for.get((ident, x, ty))
            # The skull is every castle's holder's: FE4 is won by seizing, and each castle a foe holds is one to take.
            holds = next((ln.place(places[l[2]]) for l in locs.values() if l[1] == 0 and (l[3], l[4]) == (x, ty) and l[0] != 0), None)
            if name:
                u['name'] = name
                u['type'] = 'boss' if holds and t[0] not in (0, 1) else 'named'
                u['note'] = f'{klass}, Lv {level}' if level is not None else klass
            elif level is not None:
                u['note'] = f'Lv {level}'
            if holds and t[0] not in (0, 1):
                u['type'] = 'boss'
                u['note'] = ' '.join(x_ for x_ in (u.get('note', '') + '.' if u.get('note') else None, f'Holds {holds}.') if x_)
            if carried:
                u['carries'] = [items.get(i, f'Item {i}') for i in carried if i != 0xFF]
            dropped = drop(t)
            if dropped:
                u['drops'] = [dropped]
            return u

        # Where each later list comes in: the events whose commands load it (0x4A) or place it swapping one id for another (0x4F
        # [list][flag][id][id]: Chapter 8's list 40, which nothing else loads), apart from a scene that ends the chapter (0x78: its cast
        # is no unit on the battle map, Chapter 5's Arvis and his men after Ida's talk); and how its armies stand toward yours then:
        # the event's own `4D` for the army, or the army's starting relation.
        def ends(cmds):
            return any(o == 0x78 for o, _ in cmds)

        # How each army stands toward yours as each event runs: the relations so far, carried through the blocks in the table's order
        # (turn and flag blocks follow one another; a trigger can fire at any time, so what it changes is said on the units instead),
        # with the event's own `4D`s on top (Chapter 5: Travant's army is made neutral before his wyverns come).
        state, state_at = dict(relation), {0: dict(relation)}
        made = {}
        for o, x in events[0][2]:
            if o == 0x4B and x[0]:
                made[x[0]] = made.get(x[0], -1) + 1
        made_at, latest = {0: dict(made)}, dict(made)
        for i_, e in enumerate(events[1:], 1):
            fresh = dict(made)
            for o, x in e[2]:
                if o == 0x4B and x[0]:
                    fresh[x[0]] = fresh.get(x[0], -1) + 1
                    latest[x[0]] = max(latest.get(x[0], 0), fresh[x[0]])
            made_at[i_] = fresh
            if e[0] == 'block':
                made = fresh
            snap = dict(state)
            for o, x in e[2]:
                if o == 0x4B and x[0] and x[0] not in snap:
                    snap[x[0]] = 3
            for a in {x[k_] for o, x in e[2] if o == 0x4D and len(x) >= 3 for k_ in (1, 2)} - {0}:
                r_ = relation_set(e[2], a)
                if r_ is not None:
                    snap[a] = r_
            state_at[i_] = snap
            if e[0] == 'block':
                state = snap
        index_of = {id(e): i_ for i_, e in enumerate(events)}

        arrive = {}   # list -> [(event, {army: relation})]
        for e in events[1:]:
            if ends(e[2]):
                continue
            for o, x in e[2]:
                if o in (0x4A, 0x4F) and x and x[0] in owned[chapter] and x[0] not in opening[chapter]:
                    rels = {a: state_at[index_of[id(e)]].get(a) for a in {r_[6] for r_ in lists[x[0]]}}
                    if all(ev_ is not e for ev_, _ in arrive.get(x[0], [])):
                        arrive.setdefault(x[0], []).append((e, rels))

        def hostile_part(k):
            rels = arrive[k][0][1]
            return [u for u in (make(r_, rels.get(r_[6])) for r_ in lists[k]) if u and u['type'] != 'ally']

        # A list placed with an id swap (`4F [list][byte][id][id]`) holds a substitute, swapped for the child it stands in for when
        # the child exists (Chapter 8's Asaello and Febail, Hawk and Ced): named as both, as the notes name them.
        swaps = {(x[0], x[2] | x[3] << 8): x[4] | x[5] << 8 for e in events for o, x in e[2] if o == 0x4F and len(x) >= 6}

        later = [k for k in owned[chapter] if k in arrive and hostile_part(k)]
        label_of = {k: f'Group {i + 1}' for i, k in enumerate(later)}

        def group(ls):
            """'Group 3 arrives' / 'Groups 3 and 4 arrive' for the lists a scene loads."""
            numbers = sorted(int(label_of[k].split()[1]) for k in ls if k in label_of)
            if not numbers:
                return None
            if len(numbers) == 1:
                return f'Group {numbers[0]} arrives'
            return 'Groups ' + ', '.join(map(str, numbers[:-1])) + f' and {numbers[-1]} arrive'

        def tile(x, ty):
            """A tile in the page's coordinates: inside the border, (1, 1) the bottom left."""
            return (x, height + 1 - ty)

        def inside(t_):
            """A tile moved onto the grid: a joiner walks in from the border (the Prologue's Quan from the east edge)."""
            return [min(max(t_[0], 1), width), min(max(t_[1], 1), height)]

        def either(ident, paired):
            """The ids a talk's id stands for: a child and its substitute both, when the trigger takes the pair as one (0x16 maps its
            own ids too, so either can be written)."""
            if not paired:
                return [ident]
            return [ident, subs[ident]] if ident in subs else [ident, child_of[ident]] if ident in child_of else [ident]

        def who_words(ids):
            return ' or '.join(playable(i) or unit_name(i) for i in sorted(ids, key=lambda i: i not in subs))   # the child first

        d = ev.Describer(chapter, unit_name, place, army, group, tile, phase, pair=lambda i: who_words(either(i, True)))

        def sentence(clause):
            return clause[0].upper() + clause[1:] + '.'

        def event_when(e):
            """When an event runs, as a clause ('when you seize Jungby', 'turn 3, at the start of the enemy phase'), or None; a phase is
            named by how its army stands toward yours as the event runs."""
            if e[0] == 'trigger':
                c = d.trigger(e[1])
                return 'when ' + c if c else None
            snap, kept = state_at[index_of[id(e)]], d.phase
            d.phase = lambda n: 'your phase' if n == 0 else {1: 'the enemy phase', 2: 'the allied phase', 3: "a neutral army's phase"}.get(
                snap.get(n), f"army {n}'s phase")
            try:
                c = d.when(e[1][0])
            finally:
                d.phase = kept
            if c and e[1][0]['turn'] is None:
                c = 'after ' + c  # a block on flags alone runs as soon as they're set
            return c

        # When each later group arrives: the events that load it (0x4A) or place it with a swap (0x4F).
        when = {}
        for e in events[1:]:
            c = event_when(e)
            for k in dict.fromkeys(x[0] for o, x in e[2] if o in (0x4A, 0x4F) and x):
                if c:
                    when.setdefault(k, []).append(c)

        units, groups, arrivals_ = [], [], []
        for k in owned[chapter]:
            if k in opening[chapter]:
                units += [u for u in map(make, lists[k]) if u]
                continue
            if k not in arrive:
                continue
            text = ' or '.join(dict.fromkeys(when[k])) if k in when else None
            said = sentence(text) if text else 'Arrives during the chapter; what triggers it has not been read yet.'
            rels = arrive[k][0][1]
            came = index_of[id(arrive[k][0][0])]
            made = [(r_, make(r_, rels.get(r_[6]))) for r_ in lists[k]]
            for r_, u in made:
                if u:
                    u['_came'] = came
                    ident = r_[0] | r_[1] << 8
                    if (k, ident) in swaps:
                        # The list holds the substitute's record; the game swaps in the child when the child was born ($84:8873).
                        child_id = swaps[(k, ident)]
                        if u['type'] == 'boss':
                            u['type'] = 'named'  # a substitute leads no one: its fall wins nothing
                        u['standIn'] = {'type': u['type'], 'name': unit_name(ident), 'note': (u.get('note') or '').rstrip('.'),
                                        'when': f"{playable(child_id)} wasn't born"}
                        u['name'] = playable(child_id)
                        u['note'] = classes.get(fields(character(child_id))[0], '')  # a child's record holds no level
            foes = [u for _, u in made if u and u['type'] != 'ally']
            if foes:
                g = {'id': f'list{k}', 'label': label_of[k], 'when': said, 'units': foes}
                # A group the game brings once a unit reaches an area (0x0B triggers setting the flags its block waits on) shows them.
                first, areas = arrive[k][0][0], []
                spots = [t_ for test, fl in (first[1][0]['flags'] if first[0] == 'block' else []) if test != 'clear' for f_ in fl
                         for kind_, t_ in d.setters.get(f_, []) if kind_ == 'trigger' and t_['op'] == 0x0B]
                if first[0] == 'trigger' and first[1]['op'] == 0x0B:
                    spots.append(first[1])
                for t_ in spots:
                    a_ = t_['args']
                    (x1, y1), (x2, y2) = tile(a_[2], a_[3]), tile(a_[4], a_[5])
                    area = {'who': 'player', 'rect': [min(x1, x2), min(y1, y2), max(x1, x2), max(y1, y2)]}
                    if area not in areas:
                        areas.append(area)
                if areas:
                    g['areas'] = areas
                groups.append(g)
            # Another army's units that arrive friendly or neutral to yours: drawn as arriving green (or neutral) units.
            for r_, u in made:
                if u and u['type'] == 'ally':
                    j = {'name': u['name'], 'tile': u['tile'], 'from': u['tile'], 'group': f'list{k}', 'when': said, 'ally': True}
                    for key in ('generic', 'neutral'):
                        if u.get(key):
                            j[key] = True
                    j['_army'], j['_came'] = u['_army'], came
                    for key in ('_id', '_drops', '_carries', 'standIn'):
                        if key in u:
                            j[key] = u[key]
                    note = (u.get('note') or '').replace('Neutral to your army: it neither fights you nor helps you.', '').strip()
                    if note:
                        j['note'] = note
                    arrivals_.append(j)
        # A unit a scene walks onto the map from off it (scene op 0x24, mode 1: Chapter 8's Ishtar on turn 5), as one of the army
        # whose phase it comes in.
        for e in events[1:]:
            if e[0] != 'block' or ends(e[2]) or not e[1][0]['turn']:
                continue
            for o, x in e[2]:
                if o == 'walk' and x[2] == 1:
                    ident = x[0] | x[1] << 8
                    army_ = e[1][0]['turn'][1][1]
                    rec = bytes([x[0], x[1], x[5], x[6], 0, 0, army_, 0])
                    u = make(rec, state_at[index_of[id(e)]].get(army_))
                    if u:
                        u['_came'] = index_of[id(e)]
                    if u and u['type'] == 'enemy' and not unit_name(ident).startswith('the '):
                        # Named as the game's text names the unit (Chapter 8's Ishtar).
                        level = fields(character(ident))[1]
                        u.update({'type': 'named', 'name': unit_name(ident), 'note': f"{u['name']}, Lv {level}"})
                    if u and u['type'] != 'ally':
                        c = d.when(e[1][0])
                        groups.append({'id': f'walk{ident}', 'label': f'Group {len(groups) + 1}',
                                       'when': sentence(c) if c else 'Arrives during the chapter.',
                                       'units': [{**u, 'from': inside(tile(x[3], x[4]))}]})

        # What visiting or entering gives (event triggers: 0x0A a unit, or anyone, visits a village or castle; 0x07 a unit enters a
        # castle), and the castle that wins: the one whose seizing runs the scene that ends the chapter (event command 0x78).
        visits, hidden = {}, []
        for t in d.triggers:
            a = t['args']
            gifts = [(who, item_name(i)) for who, i in ev.action_gifts(t['action'])]
            if not gifts:
                continue
            if t['op'] in (0x0A, 0x07):
                who, lid = a[0] | a[1] << 8, a[2] | a[3] << 8
                visits.setdefault(lid, []).append((None if who == 0xFFFF else unit_name(who), [g for _, g in gifts]))
            elif t['op'] == 0x0B:  # a unit reaching a spot: the hidden finds (Lex's Hero Axe, Arden's Pursuit Ring)
                who = a[0] | a[1] << 8
                (x1, y1), (x2, y2) = tile(a[2], a[3]), tile(a[4], a[5])
                hidden.append({'type': 'hidden', 'tile': [min(x1, x2), min(y1, y2)],
                               'area': [min(x1, x2), min(y1, y2), max(x1, x2), max(y1, y2)], 'contents': ', '.join(g for _, g in gifts),
                               'note': f"Found by {'anyone' if who == 0xFFFF else unit_name(who)} moving here."})
        end = None
        for t in d.triggers:
            ops = [x[0] for op, x in ev.action_scene(t['action']) if op in ev.INLINE_OPS and x]
            if t['op'] == 0x02 and 0x78 in ops and (t['args'][0] | t['args'][1] << 8) == 0:
                end = t['args'][2] | t['args'][3] << 8
        if end is None:  # Chapter 2: seizing Agusty sets a flag, and the block that waits on it ends the chapter
            for b in d.blocks:
                ops = [x[0] for op, x in ev.action_scene((b['op'], b['args'])) if op in ev.INLINE_OPS and x]
                if 0x78 in ops and len(b['flags']) == 1 and b['flags'][0][0] == 'set':
                    for kind, t in d.setters.get(b['flags'][0][1][0], []):
                        if kind == 'trigger' and t['op'] == 0x02:
                            end = t['args'][2] | t['args'][3] << 8
        assert end is not None, chapter

        # Who isn't on the map at the start: what a visit by them gives says so, for the spoiler block (Chapter 7's Laylea, the Final
        # Chapter's Julia).
        arriving_ids = {x[0] | x[1] << 8 for e in events[1:] for o, x in e[2] if o in (0x49, 0x53) and len(x) >= 2}
        arriving_ids |= {r_[0] | r_[1] << 8 for k in owned[chapter] if k not in opening[chapter] for r_ in lists[k]}
        arriving = {unit_name(i) for i in arriving_ids if i} - {unit_name(r_[0] | r_[1] << 8) for k in opening[chapter] for r_ in lists[k] if r_[0] | r_[1]}

        def visitor(who):
            return f'{who} (once {who} appears on the map)' if who in arriving else who

        objects, notes, map_changes = [], [], []
        for lid, (_, kind, name, x, ly) in sorted(locs.items()):
            gifts = visits.get(lid, [])
            if kind == 0:
                o = {'type': 'castle', 'tile': [x, height + 1 - ly], 'name': ln.place(places[name])}
                n = []
                if lid == 0:
                    n.append('Your home castle: the chapter is lost if the enemy seizes it.')
                if lid == end:
                    n.append(f'Seizing it with {LORDS[chapter]} wins the chapter.')
                for who, g in gifts:
                    n.append(f"{visitor(who) if who else 'Anyone'} entering it receives {' and '.join(g)}.")
                # A unit is in a castle only standing on its gate ($84:C983 sets the location from the kind's entrance, $87:EA87).
                n.append(f'Entered from its gate at ({x}, {height + 1 - ly - GATE_BELOW}).')
                o['note'] = ' '.join(n)
                objects.append(o)
            else:
                o = {'type': 'village', 'tile': [x, height + 1 - ly], 'reward': f'{gold} gold'}
                n = [f"Visited by {visitor(who)}: {', '.join(g)} as well." if who else f"Also gives {' and '.join(article(i) for i in g)}." for who, g in gifts]
                # A foe on its door raids 500 gold at a time ($84:CF33); the village is redrawn by what's left ($87:F030), the houses
                # falling to ruins. Said in its note, not previewed (the user's call: a raze is no map change to toggle).
                n.append(f"A foe standing on its door raids it for 500 gold at a time; as its {gold:,} gold runs out its houses fall "
                         'to ruins.')
                o['note'] = ' '.join(n)
                objects.append(o)

        # Talks that hand over an item or recruit someone (one line for a pair the game checks both ways round), and the playable
        # units the turn blocks bring in.
        later = set()
        for t in d.triggers:
            later |= {x[1] | x[2] << 8 for op, x in ev.action_scene(t['action']) if op in ev.INLINE_OPS and x[:1] == b'\x49'}
        for b in d.blocks:
            later |= {x[1] | x[2] << 8 for op, x in ev.action_scene((b['op'], b['args'])) if op in ev.INLINE_OPS and x[:1] == b'\x49'}
        later_names = {unit_name(i) for i in later}
        # Talks (event triggers 0x04, 0x15 and 0x16). 0x15 takes the talker's child or substitute as one, 0x16 both sides ($86:8828,
        # $86:8876 through $86:9C95): their ids are the substitutes'. A talk that does something goes on the unit talked to, and on the
        # talker when it's someone else's unit (the Prologue's Arvis), as the game's talk does it: who joins, for how much gold (0x55
        # takes it from the talker), what's handed over, an army that turns, who leaves the map, the chapter ending. Only a talk
        # between two of your own units stays a note.
        drawn = {}   # unit id -> the units of that id on the map that aren't yours
        for u in units + [x for g in groups for x in g['units']] + arrivals_:
            if u.get('_id'):
                drawn.setdefault(u['_id'], []).append(u)
        endings_on = {f_ for b_ in d.blocks if (b_['turn'], repr(b_['flags'])) in d.endings for test, fl in b_['flags'] if test != 'clear'
                      for f_ in fl}

        # When a talk is offered: while its talk-table entry's flag is clear (fe4_events.talk_table), the flag the trigger answering
        # the talk sets when it fires. An opening that sets the flag (event command 0x27) closes the talk at the start, and what clears
        # it again opens it: the opening itself under `46` checks (Chapter 9: Leif's talk with Altena only if Leif and Finn are in
        # your army), or an event later (fe4_events.flag_clearers: Chapter 1's Ayra once Genoa is seized).
        start_ops, clearers = ev.opening_flags(chapter), ev.flag_clearers(chapter)
        in_table = {e_['flag'] for e_ in ev.talk_table(chapter)}
        # Each entry and the trigger answering it share their flag, in every chapter (a talk on flag 0xFF has no entry: a link offers it).
        assert {t['flag'] for t in d.triggers if t['op'] in (0x04, 0x15, 0x16) and t['flag'] < 0x80} == in_table, chapter

        def in_army(ids_):
            names_ = [playable(i) or unit_name(i) for i in ids_]
            if len(names_) == 1:
                return f'{names_[0]} is in your army'
            return f"{', '.join(names_[:-1])} and {names_[-1]} are {'both' if len(names_) == 2 else 'all'} in your army"

        def cause(f_):
            """What sets flag f_, as a clause: a trigger by its own condition (Leif's talk with Altena, not the group its scene
            brings), anything else as the Describer puts it."""
            setters_ = d.setters.get(f_, [])
            if setters_ and all(k_ == 'trigger' for k_, _ in setters_):
                words_ = [d.trigger(t_) for _, t_ in setters_]
                if all(words_):
                    return ' or '.join(dict.fromkeys(words_))
            return d.flag(f_, 0)

        def talk_opens(flag, on):
            """When a talk opens, as words to follow its talker: '' for one open from the start, ' (only if ...)' for one the
            opening opens on `46` checks, ', once ...' for one an event opens. `on` is the unit the words are on, so a talk with it
            that the opening waits on is 'after Leif's talk'."""
            if flag not in in_table:
                return ''
            closed, checks = False, []
            for op_, f_, units_ in start_ops:
                if f_ == flag and not units_:
                    closed = op_ == 0x27
                elif f_ == flag and op_ == 0x28:
                    checks.append(units_)
            if not closed:
                return ''
            ways = [f'only if {in_army(u_)} as the chapter starts' for u_ in checks]
            for kind_, x_ in clearers.get(flag, []):
                if kind_ == 'trigger':
                    c_ = d.trigger(x_)
                    ways.append(f'once {c_}' if c_ else 'after an event in the chapter')
                    continue
                # A block's flags, its "not yet" tests aside (the block runs once); a phase start that waits on them follows them.
                parts_ = [] if x_['turn'] is None or x_['flags'] else None
                for test_, fl_ in x_['flags']:
                    if test_ != 'clear' and parts_ is not None:
                        words_ = [cause(f2) for f2 in fl_]
                        parts_ = None if None in words_ else parts_ + ([' or '.join(words_)] if test_ == 'any set' else words_)
                if not parts_:
                    c_ = d.when(x_)
                    ways.append(f'from {c_}' if c_ else 'after an event in the chapter')
                    continue
                talked_ = [p_[:-len(f' talks to {on}')] for p_ in parts_ if p_.endswith(f' talks to {on}')]
                rest_ = [p_ for p_ in parts_ if not p_.endswith(f' talks to {on}')]
                after_ = ' and '.join(f"{w_}'s talk" for w_ in talked_)
                ways.append(f"once {' and '.join(rest_)}" + (f' after {after_}' if after_ else '') if rest_ else f'after {after_}')
            if not ways:
                return ''
            text_ = ', or '.join(dict.fromkeys(ways))
            return f' ({text_})' if text_.startswith('only if') else f', {text_}'

        # Talks that share one flag close together: whichever is answered first sets it, and the game offers none of them again (their
        # talk-table entries wait on it). Chapter 6's four talks with Iuchar and Iucharba share flag 0x1D, so only one brother joins; a
        # child and the substitute standing in for them are one unit here (Chapter 8's Febail or Asaello).
        joined_by = {}
        for t in d.triggers:
            if t['op'] in (0x04, 0x15, 0x16) and t['action'] and t['flag'] < 0x80:
                for op_, x in ev.action_scene(t['action']):
                    if op_ in ev.INLINE_OPS and x[:1] == b'\x53' and len(x) >= 4 and x[3] == 0:
                        joined_by.setdefault(t['flag'], []).append(x[1] | x[2] << 8)
        rivals = {}
        for ids_ in joined_by.values():
            ids_ = sorted(i for i in set(ids_) if i not in child_of)
            for i in ids_ if len(ids_) > 1 else []:
                rivals[i] = ids_

        def only_one(ident):
            names_ = [unit_name(i) for i in rivals[ident]]
            why = "either closes the other's talk" if len(names_) == 2 else "any closes the others' talks"
            return f"Only one of {', '.join(names_[:-1])} and {names_[-1]} joins: talking to {why}"

        talks, talked, unsure = {}, {}, []
        for t in d.triggers:
            if t['op'] not in (0x04, 0x15, 0x16) or not t['action']:
                continue
            a = t['args']
            frm, to = a[0] | a[1] << 8, a[2] | a[3] << 8
            frm_ids, to_ids = either(frm, t['op'] in (0x15, 0x16)), either(to, t['op'] == 0x16)
            cmds = [x for op, x in ev.action_scene(t['action']) if op in ev.INLINE_OPS and x]
            joins = [x[1] | x[2] << 8 for x in cmds if x[0] == 0x53 and x[3] == 0]
            speaker = 'any of your units' if frm == 0xFFFF else who_words(frm_ids)
            target = who_words(to_ids)
            cost = sum(x[3] | x[4] << 8 for x in cmds if x[0] == 0x55 and len(x) >= 5 and (x[1] | x[2] << 8) == 0xFFFF)
            results, given = [], {}
            for who, i in ev.action_gifts(t['action']):
                given.setdefault(speaker if who == 0xFFFF else unit_name(who), []).append(gift(ev.instance_type(i), item_name(i)))
            branches = any(op in (0x03, 0x04, 0x05, 0x06) for op, _ in ev.action_scene(t['action']))
            for receiver, gifts in given.items():
                # Two gifts in a scene that branches are alternatives (Julia's Aura or Nosferatu, by whether Isaach is seized).
                results.append(f"{receiver} receives {(' or ' if branches else ' and ').join(gifts)}")
            army_of = {u_['_army'] for i in to_ids for u_ in drawn.get(i, []) if '_army' in u_}
            for x in cmds:
                if x[0] == 0x4D and len(x) >= 4 and 0 in (x[2], x[3]) and x[2] != x[3]:
                    turned = x[2] or x[3]
                    words = {1: 'hostile', 2: 'friendly', 3: 'neutral'}.get(x[1])
                    if words:
                        results.append(f"{'their' if turned in army_of else 'another'} army turns {words}")
            # A unit that joins is taken off the map as its playable record takes over (Chapter 2's Erinys): no departure.
            gone = [x[1] | x[2] << 8 for x in cmds if x[0] in (0x65, 0x66, 0x74) and len(x) >= 3 and not any(
                x[1] | x[2] << 8 in ids_ for ids_ in (to_ids, frm_ids) if any(j in ids_ for j in joins))]
            for i in dict.fromkeys(gone):
                n = gone.count(i)
                name = unit_name(i) if playable(i) or i in name_of_id or character(i)[0] == 2 else 'the ' + classes.get(fields(character(i))[0], 'unit')
                if i in to_ids or i in frm_ids:
                    results.append(f'{target if i in to_ids else speaker} leaves the map')
                elif name.startswith('the '):
                    results.append(f'{name.replace("the ", f"the {n} ", 1) + "s" if n > 1 else name} leave{"" if n > 1 else "s"} the map')
                else:
                    results.append(f'{name} leaves the map')
            # Event command 0x61 [unit u16][location] puts a unit inside a castle ($86:9559 -> $84:CCB4): Chapter 9's Altena, talked to
            # by Leif, withdraws into Thracia.
            for x in cmds:
                if x[0] == 0x61 and len(x) >= 4 and x[3] in locs and locs[x[3]][1] == 0:
                    i = x[1] | x[2] << 8
                    results.append(f"{target if i in to_ids else speaker if i in frm_ids else unit_name(i)} withdraws into {place(x[3])}")
            sets = {t['flag']} if t['flag'] < 0x80 else set()
            if t['action'][0] == 0x27:
                sets.add(t['action'][1][0])
            elif t['action'][0] == 0x30 and t['action'][1][0] < 0x80:
                sets.add(t['action'][1][0])
            # The chapter's ending is said on the unit; a note leaves it to "The chapter also ends ..." below.
            ends_here = bool(sets & endings_on or any(x[0] == 0x78 for x in cmds))
            if not (results or joins or ends_here):
                continue

            def joined_words(ids_):
                """Who else the talk recruits, as a result ('Hannibal joins your army'), leaving out the unit it's said on."""
                others_ = [unit_name(i) for i in dict.fromkeys(joins) if i not in ids_]
                if not others_:
                    return []
                text_, n_ = names_list(others_, pairs, children)
                return [f"{text_} join{'s' if n_ == 1 else ''} your army"]

            for ids, other in ((to_ids, speaker), (frm_ids, target)):
                said = joined_words(ids) + results + (['the chapter ends'] if ends_here else [])
                opens = talk_opens(t['flag'], target if ids is to_ids else speaker)
                for i in ids:
                    for u_ in drawn.get(i, []):
                        if any(j in ids for j in joins):
                            text = (f"Recruit: talk with {other}" + (f' for {cost:,} gold' if cost else '') + opens +
                                    ''.join(f'; {r}' for r in said))
                        else:
                            text = f"Talk with {other}{opens}: {'; '.join(said)}"
                        talked.setdefault(id(u_), (u_, []))[1].append(text)
                        if i in rivals:
                            talked[id(u_)][1].append(only_one(i))
            if any(drawn.get(i) for i in to_ids + frm_ids):
                continue
            results = joined_words([]) + results
            if not results:
                continue
            key = frozenset((speaker, target))
            prior = talks.get(key)
            arriving = [n for n in (speaker, target) if n in later_names]
            opener = prior[0] if prior else f"{speaker[0].upper() + speaker[1:]} talks to {target}" + (f" (once {arriving[0]} appears on the map)" if arriving else '')
            talks[key] = (opener, list(dict.fromkeys((prior[1] if prior else []) + results)))
        for u_, texts in talked.values():
            u_['talk'] = '. '.join(dict.fromkeys(texts))
            if 'standIn' in u_:
                u_['standIn']['talk'] = u_['talk']
        for opener, results in talks.values():
            notes.append(f"{opener}: {'; '.join(results)}.")

        def arena_win(e):
            """The unit an event waits on someone beating in the arena (a block on flags only arena wins set: trigger 0x1E), or None.
            Chapter 2's: beating Chulainn sets flag 0x1A, and its block's once-only triggers place him in whichever castle the unit
            that beat him enters (Evans, Nordion, Hochrhein, Infini, Makariy: scenes 0x4F and 0x5D-0x60)."""
            fl = [f_ for test, fl_ in (e[1][0]['flags'] if e[0] == 'block' else []) if test != 'clear' for f_ in fl_]
            setters_ = [x for f_ in fl for x in d.setters.get(f_, [])]
            if not setters_ or not all(k_ == 'trigger' and t_['op'] == 0x1E for k_, t_ in setters_):
                return None
            beaten = {t_['args'][4] | t_['args'][5] << 8 for _, t_ in setters_}
            return beaten.pop() if len(beaten) == 1 else None

        def arena_note(ident):
            """'Chulainn joins your army once one of your units beats him in the arena: he's the seventh and last match for a unit
            fighting with anything but a bow': his place in the arena's lists (fe4_events.arena), the first for a weapon whose
            minimum range is under 2, the second for 2 or more, which among the copies a unit of yours can own is only a bow's."""
            first, second = ev.arena(chapter)
            at = [lst.index(ident) for lst in (first, second) if ident in lst[:ev.ARENA_MATCHES]]
            assert len(set(at)) == 1, (chapter, ident, first, second)
            far = {rom_item(ev.instance_type(n_))['type'] for n_ in range(1, ev.INSTANCE_COUNT + 1)
                   if rom_item(ev.instance_type(n_))['kind'] == 'weapon' and rom_item(ev.instance_type(n_))['range'][0] >= 2}
            assert far == {'Bow'}, far
            which = '' if ident in first and ident in second else (' for a unit fighting with anything but a bow' if ident in first
                                                                    else ' for a unit fighting with a bow')
            nth = ['first', 'second', 'third', 'fourth', 'fifth', 'sixth', 'seventh'][at[0]]
            last = ' and last' if at[0] == ev.ARENA_MATCHES - 1 else ''
            t = character(ident)
            him, he = ('her', "she's") if t[0x12 if t[0] == 0 else 8] else ('him', "he's")   # its sex: +0x12, a child's +8
            return f"{unit_name(ident)} joins your army once one of your units beats {him} in the arena: {he} the {nth}{last} match{which}."

        for e in events[1:]:
            # Event command 0x49 puts a unit on the map: a playable character joins you; anyone else (Alvis, Julius) appears. One the
            # same scene takes off again (0x65) is its cast, and a scene that ends the chapter puts no one on the battle map.
            if ends(e[2]):
                continue
            gone = {x[0] | x[1] << 8 for o, x in e[2] if o == 0x65 and len(x) >= 2}
            placed = [x[0] | x[1] << 8 for o, x in e[2] if o == 0x49 and len(x) >= 2 and (x[0] | x[1] << 8) not in gone]
            c = event_when(e)
            if not c:
                # A named unit put on the map by an event that waits on a flag nothing in the chapter sets (Chapter 5's Ida).
                unset = [f_ for test, fl in (e[1][0]['flags'] if e[0] == 'block' else []) if test != 'clear' for f_ in fl if f_ not in d.setters]
                for i in placed:
                    if unset and not playable(i) and not unit_name(i).startswith('the '):
                        unsure.append(f'When {unit_name(i)} appears on the map: the event that places {unit_name(i)} waits on an event '
                                      'flag no script in the chapter sets.')
                continue
            joining = list(dict.fromkeys(unit_name(i) for i in placed if playable(i)))
            others = list(dict.fromkeys(unit_name(i) for i in placed if not playable(i) and not unit_name(i).startswith('the ')))
            if not (e[0] == 'trigger' and e[1]['op'] in (0x04, 0x15, 0x16)):
                joining += [unit_name(x[0] | x[1] << 8) for o, x in e[2] if o == 0x53 and len(x) > 2 and x[2] == 0]
                joining = list(dict.fromkeys(joining))
            won = arena_win(e)
            if won is not None and joining == [unit_name(won)]:
                notes.append(arena_note(won))
            elif joining:
                text, n = names_list(joining, pairs, children)
                notes.append(f"{text} join{'s' if n == 1 else ''} your army: {c}.")
            if others:
                text, n = names_list(others, pairs, children)
                notes.append(f"{text} appear{'s' if n == 1 else ''} on the map: {c}.")
        objects += hidden
        notes = list(dict.fromkeys(notes))

        # The scripted map changes (event command 0x5C applies each once its flag is set; the opening's are already made): what sets
        # the flag says when. Each change's "before" follows the ones listed ahead of it (the Prologue's bridge goes, then comes back).
        work = grids[chapter].copy()
        made_ = opening_changes(chapter)
        for flag, x, y, w, h, cells in change_list(chapter):
            if flag in made_:
                continue
            olds, news, patch_ = [], [], []
            for i, c in enumerate(cells):
                gx, gy = x + i % w, y + i // w
                if c & 0x8000 or not (1 <= gx <= width and 1 <= gy <= height):
                    continue
                old_id, new_id = int(work[gy, gx]), int(tables[chapter][c & 0x3FF])
                work[gy, gx] = new_id
                if TERRAIN[old_id][0] == TERRAIN[new_id][0]:
                    continue   # redrawn as what it was
                patch_.append({'tile': list(tile(gx, gy)), 'becomes': encode_row('fe4', TERRAIN[new_id][0])})
                olds.append(TERRAIN[old_id][1].lower())
                news.append(TERRAIN[new_id][1].lower())
            if not patch_:
                continue
            c = d.flag(flag, 0)
            when = ('On ' + c) if c and c.startswith('turn') else (c[0].upper() + c[1:]) if c and c.startswith(('at ', 'after ')) \
                else f'When {c}' if c else 'During the chapter'
            map_changes.append({'id': f'change-{flag:x}-{x}-{y}', 'trigger': 'event', 'tile': {'default': patch_[0]['tile']}, 'usableBy': '',
                            'effect': f"{when}: {' and '.join(dict.fromkeys(olds))} becomes {' and '.join(dict.fromkeys(news))}.",
                            'patch': patch_})

        # Where units are put: scene op 0x24 walks a unit `[unit u16][00][x1][y1][x2][y2]...` and the inline event command 0x50 sets
        # its tile `[unit u16][FF][x][y]`. Joiners come from the blocks and triggers whose scenes put a playable unit on the map
        # (event command 0x49); the starting units from the opening.
        def placements(scene_cmds, loads):
            """{unit id: (from tile, to tile)} for the units a scene puts somewhere, in the page's coordinates; `loads` are the unit lists
            loaded with it, whose records on your side give a tile too."""
            out = {}
            for op, a in scene_cmds:
                if op == 0x24 and len(a) >= 7:
                    out[a[0] | a[1] << 8] = (tile(a[3], a[4]), tile(a[5], a[6]))
                elif op in ev.INLINE_OPS and a[:1] == b'\x50' and len(a) >= 6 and (a[4], a[5]) != (0, 0):  # (0, 0): no tile given
                    t_ = tile(a[4], a[5])
                    out[a[1] | a[2] << 8] = (t_, t_)
            # A unit the lists loaded with it place on your side (Arden in the Prologue, Brigid in Chapter 3) stands where its record says.
            for k in loads:
                for r_ in lists[k]:
                    if r_[6] == 0 and (r_[0] | r_[1] << 8) not in out and (r_[0] | r_[1] << 8):
                        t_ = tile(r_[2], r_[3])
                        out[r_[0] | r_[1] << 8] = (t_, t_)
            return out

        def merge(entries):
            """[(name, ...rest, stand-in)]: a child and their substitute placed alike are one entry, the child's, with the substitute
            as its stand-in (the game places the substitute only when the child wasn't born); anyone else has None."""
            out = []
            for e_ in entries:
                twin = next((i_ for i_, o in enumerate(out) if pairs.get(e_[0]) == o[0] and o[1:-1] == tuple(e_[1:])), None)
                if twin is not None:
                    o = out[twin]
                    child, sub = (o[0], e_[0]) if o[0] in children else (e_[0], o[0])
                    out[twin] = (child,) + o[1:-1] + (sub,)
                else:
                    out.append(tuple(e_) + (None,))
            return out

        bank_, opening_, _ = ev.chapter_headers()[chapter]
        joiners = []
        for n_, e in enumerate(events[1:], 1):
            if ends(e[2]):
                continue
            gone = {x[0] | x[1] << 8 for o, x in e[2] if o == 0x65 and len(x) >= 2}
            placed = [x[0] | x[1] << 8 for o, x in e[2] if o == 0x49 and len(x) >= 2]
            moves = placements(e[3], [x[0] for o, x in e[2] if o in (0x4A, 0x4F) and x])
            c = event_when(e)
            # A unit the event places more than once is placed by alternatives, no one tile (Chapter 2's Chulainn walks out of
            # whichever castle the unit that beat him enters).
            here = [(playable(i), tuple(moves[i][1]), tuple(moves[i][0])) for i in placed if playable(i) and i in moves and i not in gone
                    and placed.count(i) == 1]
            for name, to, frm, sub in merge(here):
                if c:
                    joiners.append({'name': name, 'tile': list(to), 'from': inside(frm), 'group': f'event{n_}', 'when': sentence(c)})
                    if sub:
                        joiners[-1]['standIn'] = {'type': 'ally', 'name': sub, 'note': '', 'when': f"{name} wasn't born"}
        # Where items turn up this chapter, by item type: (type, kind, text). Kinds: shop (the home castle's stock: item instances
        # behind the castle record's pointer), village, castle, hidden, talk, and kit (what a unit carries when it joins you: the
        # item instances in its record, +0x23 for the first generation's records and +9 for the children's).
        found, found_pairs = [], []
        home = locs[0]
        type_of = {v: k for k, v in items.items()}

        def later(kind):
            """A source that counts from the next chapter: what joins, or is given, during or after the battle ('kit-later'); the last
            chapter has no next, so what it gives counts there."""
            return kind if chapter == 11 else f'{kind}-later'

        def gift_words(paths):
            """The flag tests a gift sits behind, in words (', before you seize Isaach'); '' when one way to it tests nothing, and ', on
            a condition' when a test can't be put into words."""
            ways_ = {frozenset(c) for c in paths}
            merged = True
            while merged:  # a test whose two answers both lead to the gift, other tests alike, says nothing
                merged = False
                for w_ in sorted(ways_, key=sorted):
                    for f_, v_ in sorted(w_):
                        twin = (w_ - {(f_, v_)}) | {(f_, not v_)}
                        if twin in ways_:
                            ways_ = (ways_ - {w_, twin}) | {w_ - {(f_, v_)}}
                            merged = True
                            break
                    if merged:
                        break
            if any(not c for c in ways_):
                return ''
            ways = []
            for conds in sorted(ways_, key=sorted):
                parts = []
                for (bank_n, f_), is_set in sorted(conds):
                    c = d.flag(f_, 0) if bank_n == chapter else None
                    if c is None:
                        return ', on a condition'
                    parts.append(('after ' if is_set else 'before ') + c)
                ways.append(' and '.join(parts))
            return ', ' + ' or '.join(dict.fromkeys(ways))

        def gifts_of(action):
            """[(unit id, instance, the gift's conditions in words)] for what an action's scene hands over."""
            by = {}
            for who, i, conds in ev.action_gift_paths(action):
                by.setdefault((who, i), []).append(conds)
            return [(who, i, gift_words(paths)) for (who, i), paths in by.items()]

        stock = {}
        for instance in ev.shop_stock(chapter):
            stock[ev.instance_type(instance)] = stock.get(ev.instance_type(instance), 0) + 1
        for type_, copies in stock.items():
            found.append((type_, 'shop', 'Sold at the home castle', copies))
        # Visits, castle entries and hidden finds are the map's own and count in the chapter; a talk's gift, or one an event during
        # the battle hands over, counts from the next (the home castle's shop open mid-chapter notwithstanding).
        for t in d.triggers:
            a = t['args']
            for who, i, cond in gifts_of(t['action']):
                kind = {0x0A: 'village', 0x07: 'castle', 0x0B: 'hidden'}.get(t['op'], 'talk' if t['op'] in (0x04, 0x15, 0x16) else 'event')
                if kind in ('village', 'castle'):
                    lid = a[2] | a[3] << 8
                    who_ = None if (a[0] | a[1] << 8) == 0xFFFF else unit_name(a[0] | a[1] << 8)
                    text = (f"Given at a village{' to ' + who_ if who_ else ''}" if kind == 'village' else
                            f"Given to {who_ or 'anyone'} entering {place(lid)}")
                elif kind == 'hidden':
                    (x1, y1) = tile(a[2], a[3])
                    text = f"Found by {unit_name(a[0] | a[1] << 8)} at ({x1}, {y1})"
                elif kind == 'talk':
                    # 0x15 takes the talker's child or substitute as one, 0x16 both sides ($86:8864 maps a child and its substitute to
                    # one unit, $86:9C95): the gift names both, as the kit lines do ('Patty or Daisy talks to Seliph').
                    frm = a[0] | a[1] << 8
                    talker = 'Anyone' if frm == 0xFFFF else who_words(either(frm, t['op'] in (0x15, 0x16)))
                    text = f"{talker} talks to {who_words(either(a[2] | a[3] << 8, t['op'] == 0x16))}"
                else:
                    c = d.trigger(t)
                    text = f"Given to {unit_name(who)} when {c}" if c and who != 0xFFFF else f"Given to {unit_name(who)} during the chapter"
                text += cond
                if kind == 'talk':
                    pair = {a[0] | a[1] << 8, a[2] | a[3] << 8}
                    if any(k == 'talk' and p == pair and it == ev.instance_type(i) and cond in tx for it, k, tx, p in found_pairs):
                        continue
                    found_pairs.append((ev.instance_type(i), kind, text, pair))
                found.append((ev.instance_type(i), later(kind) if kind in ('talk', 'event') else kind, text))
        # A block's gift (Chapter 9: Charlot's Berserk Staff once Galatia is seized and Charlot has spoken to Hannibal), and one an end
        # scene hands over (Chapter 2's Knight Ring), count from the next chapter.
        for e in events[1:]:
            if e[0] != 'block':
                continue
            for b_ in e[1]:
                for who, i, cond in gifts_of((b_['op'], b_['args'])):
                    c = 'at the end of the chapter' if ends(e[2]) else event_when(e)
                    c = ('on ' + c if c.startswith('turn') else c) if c else 'during the chapter'
                    found.append((ev.instance_type(i), later('event'), f'Given to {unit_name(who)} {c}{cond}'))
        # What a unit carries when it joins you: the item instances in its record (+0x23 for the first generation's records, +9 for
        # the children's), counted once, in the first chapter it joins. One the opening places, or a list the opening loads puts on
        # your side (Arden in the Prologue), counts there; one a trigger or block brings, from the next chapter.
        cmds_by_kind = [('kit', [(op, a) for _, op, a in ev.script(bank_, opening_)])]
        for _, op, a in ev.script(bank_, opening_):
            cmds_by_kind[0][1].extend((x[0], x[1:]) for o, x in ev.action_scene((op, a)) if o in ev.INLINE_OPS and x)
        cmds_by_kind[0][1].extend((0x4A, bytes([k])) for k in opening[chapter])
        for e in events[1:]:
            cmds_by_kind.append((later('kit'), [(o, x) for o, x in e[2] if o != 'walk' and not (ends(e[2]) and o in (0x4A, 0x4F))]))
        for kind, commands in cmds_by_kind:
            for op, a in commands:
                if op in (0x4A, 0x4F) and a:  # a list's records on your side join you with the list
                    idents = [r_[0] | r_[1] << 8 for r_ in lists[a[0]] if r_[6] == 0] if a[0] < len(lists) else []
                elif op == 0x49 or (op == 0x53 and len(a) > 2 and a[2] == 0):
                    idents = [a[0] | a[1] << 8]
                else:
                    continue
                for ident in idents:
                    if ident and playable(ident) and ident not in joined and ident in rivals:
                        # Only one of rivals joins (their talks share one flag): a copy is had only if its carrier joins, and an
                        # item each carries is one copy either way ("Carried by Iuchar or Iucharba on joining, whichever joins").
                        joined.update(rivals[ident])
                        carriers = {}
                        for m_ in rivals[ident]:
                            t = character(m_)
                            for i in (t[0x23:0x26] if t[0] == 0 else t[9:11]):
                                if i not in (0, 0xFF):
                                    carriers.setdefault(ev.instance_type(i), []).append(m_)
                        names_ = [playable(m_) for m_ in rivals[ident]]
                        for type_, ms in carriers.items():
                            if set(ms) == set(rivals[ident]):
                                text = f"Carried by {' or '.join(names_)} on joining, whichever joins"
                            else:
                                text = (f"Carried by {playable(ms[0])} on joining, if {playable(ms[0])} joins rather than "
                                        f"{' or '.join(n_ for n_ in names_ if n_ != playable(ms[0]))}")
                            found.append((type_, kind, text))
                    if ident and playable(ident) and ident not in joined:
                        joined.add(ident)
                        t = character(ident)
                        kit = t[0x23:0x26] if t[0] == 0 else t[9:11]
                        # A child and their substitute carry the same copies: one line for the pair.
                        pair_ = (ident, subs[ident]) if ident in subs else (child_of[ident], ident) if ident in child_of else None
                        who_ = f'{playable(pair_[0])} or {playable(pair_[1])}' if pair_ else playable(ident)
                        how = 'from the start' if who_ == LORDS[chapter] and kind == 'kit' else 'on joining'
                        for i in kit:
                            if i not in (0, 0xFF):
                                found.append((ev.instance_type(i), kind, f'Carried by {who_} {how}'))
        start_cmds = []
        for _, op, a in ev.script(bank_, opening_):
            start_cmds += ev.action_scene((op, a))
        # The second generation's openings also move Sigurd's id (a scene of the past), so he's left out from Chapter 6 on.
        starting = merge([(playable(i), tuple(to)) for i, (_, to) in placements(start_cmds, opening[chapter]).items()
                          if playable(i) and not (chapter >= 6 and playable(i) == 'Sigurd')])
        for e in events[1:]:
            if not ends(e[2]) or (e[0] == 'trigger' and e[1]['op'] == 0x02):
                continue
            setters = [x for test, fl in (e[1][0]['flags'] if e[0] == 'block' else []) for f_ in fl for x in d.setters.get(f_, [])]
            if setters and all(kind_ == 'trigger' and t_['op'] == 0x02 for kind_, t_ in setters):
                continue  # Chapter 2: seizing Agusty sets the flag the ending waits on
            c = event_when(e)
            if c:
                notes.append(f'The chapter also ends {c}.')

        # An army's stance toward yours that a later event changes (`4D`), on each of its units: "Turns hostile when ...".
        changes = []
        for n_, e in enumerate(events[1:], 1):
            if ends(e[2]):
                continue  # the scene that ends the chapter changes nothing on the battle map
            touched = {x[i_] for o, x in e[2] if o == 0x4D and len(x) >= 3 for i_ in (1, 2)} - {0}
            for a in sorted(touched):
                r_ = relation_set(e[2], a)
                if r_ is not None:
                    # A trigger can fire only while the units it names are on the map: it acts on the army's latest creation.
                    epoch = latest.get(a, 0) if e[0] == 'trigger' else made_at[n_].get(a, 0)
                    changes.append((n_, a, r_, e, epoch))
        # The blocks' changes come first, in their order, then the triggers' (which can fire at any time); changes to one stance in a
        # row are one sentence ("turns hostile after ..., or when Ethlyn is defeated").
        changes.sort(key=lambda c_: c_[3][0] == 'trigger')
        stance = {1: 'hostile', 2: 'friendly', 3: 'neutral'}
        for b in d.blocks:
            if b['op'] != 0x30:
                continue
            flow = ev.scene_flow(ev.scene_pointer(b['args'][1] | b['args'][2] << 8))
            if any(op == 0x45 and a[:3] == bytes.fromhex('a2c686') for op, a, _ in flow.values()):
                assert all(x in R[0x06C6A2:0x06C6A2 + 64] for x in JULIA_LIGHTNING_CODE), 'the routine at $86:C6A2'
                c = d.when(b)
                found.append((ev.instance_type(0x5E), later('event'),
                              f"Given to Julia {c + ', ' if c else ''}if she has no weapon she can attack with"))
        for u in units + [x for g in groups for x in g['units']] + arrivals_:
            a, came = u.pop('_army', None), u.get('_came', 0)
            cur = 3 if u.get('neutral') else 2 if u.get('ally') or u.get('type') == 'ally' else 1
            start = cur   # as it comes: an army hostile then, friendly or neutral later, still gives its foe lines
            own = made_at[came].get(a, 0)
            runs = []   # [relation, [whens]]
            for n_, a_, r_, e, epoch in changes:
                if a_ != a or n_ == came or epoch != own:
                    continue
                lists_ = list(dict.fromkeys(x[0] for o, x in e[2] if o in (0x4A, 0x4F) and x))
                arrives = group(lists_) if lists_ else None
                c = (f"when {arrives}" if arrives and e[0] == 'block' else event_when(e)) or 'during the chapter'
                if runs and runs[-1][0] == r_:
                    if c not in runs[-1][1]:
                        runs[-1][1].append(c)
                elif r_ != cur:
                    runs.append([r_, [c]])
                cur = r_
            if runs:
                text = '; '.join(f"turns {stance[r_]} {', or '.join(cs)}" for r_, cs in runs)
                u['note'] = ' '.join(x for x in (u.get('note') and u['note'].rstrip('.') + '.', text[0].upper() + text[1:] + '.') if x)
            u['_hostile'] = start == 1 or any(r_ == 1 for r_, _ in runs)

        # What foes carry and drop, from the units of every army hostile to yours when it comes or once it turns: one standing on the
        # map at the start counts in this chapter, one that arrives mid-chapter from the next ('-later'). What a foe carries is only
        # said where nothing else gives the weapon (main()). A unit the scripts take off the map on turn 1 that none of your units
        # can reach first gives nothing (the Prologue's Gandolf leaves on its enemy phase; his Skill Ring is his Chapter 1 drop).
        gone_early = {x[0] | x[1] << 8 for e in events[1:] if e[0] == 'block' and e[1][0]['turn'] and e[1][0]['turn'][1][0] == 1
                      for o, x in e[2] if o == 0x65 and len(x) >= 2}
        reach = max(R[CLASSES + i * 31 + 0x10] for i in range(72)) + 2   # the longest move, and a bow's or tome's range
        start_tiles = [t_ for _, t_, _ in starting] + [(home[3], height + 1 - home[4])]

        def foe_lines(u, tail, kind):
            if u.get('_id') in gone_early and min(abs(u['tile'][0] - x) + abs(u['tile'][1] - y) for x, y in start_tiles) > reach:
                return
            named = u.get('type', 'ally') in ('boss', 'named', 'ally') and not u.get('generic') and u.get('type') != 'enemy'
            for item in u.get('drops', u.get('_drops', [])):
                found.append((type_of[item], 'drop' + kind, f"Dropped by {u['name'] if named else 'a ' + u['name']}{tail}"))
            for item in dict.fromkeys(u.get('carries', u.get('_carries', []))):
                if item not in u.get('drops', u.get('_drops', [])):
                    found.append((type_of[item], 'foe' + kind, f"Carried by {u['name'] + ', a foe' if named else 'a foe ' + u['name']}{tail}"))

        for u in units:
            if u.pop('_hostile'):
                if u['type'] == 'ally' and u.get('_drops'):
                    u['drops'] = u['_drops']  # it drops it once its army has turned on yours
                foe_lines(u, '', '')
        for g in groups:
            for u in g['units']:
                if u.pop('_hostile'):
                    foe_lines(u, ', arriving mid-chapter', '-later')
        for j in arrivals_:
            if j.pop('_hostile'):
                if j.get('_drops'):
                    j['note'] = ' '.join(x for x in (j.get('note') and j['note'].rstrip('.') + '.', f"Drops {' and '.join(article(i) for i in j['_drops'])}.") if x)
                foe_lines(j, ', arriving mid-chapter', '-later')
        # Who leaves the map during the chapter (event commands 0x65 and 0x66, not the unit's own defeat, a scene's cast or the end),
        # and who withdraws after a battle (trigger 0x1A, "A fights B": kind 0x18, raised as a battle starts at $84:B981, runs 0x74).
        leaves = {}   # unit id -> [(the event's index, words)]
        for n_, e in enumerate(events[1:], 1):
            if ends(e[2]):
                continue
            if e[0] == 'trigger' and e[1]['op'] == 0x1A and e[1]['action'] and e[1]['action'][0] == 0x74:
                a_ = e[1]['args']
                foe_ = a_[2] | a_[3] << 8
                leaves.setdefault(a_[0] | a_[1] << 8, []).append((len(events), 'Withdraws after a battle' + ('' if foe_ == 0xFFFF else f' with {unit_name(foe_)}')))
                continue
            if e[0] == 'trigger' and e[1]['op'] in (0x04, 0x15, 0x16):
                talk_ = e[1]['args']
                c = f"when {unit_name(talk_[0] | talk_[1] << 8)} talks to {unit_name(talk_[2] | talk_[3] << 8)}"
            else:
                c = event_when(e)
                c = ('on ' + c if c and c.startswith('turn') else c) or 'during the chapter'
            placed_ = {x[0] | x[1] << 8 for o, x in e[2] if o == 0x49 and len(x) >= 2}
            own = (e[1]['args'][0] | e[1]['args'][1] << 8) if e[0] == 'trigger' and e[1]['op'] == 0x0F else None
            for o, x in e[2]:
                if o in (0x65, 0x66) and len(x) >= 2 and (x[0] | x[1] << 8) not in placed_ | {own}:
                    # A block's removal reaches only the units on the map by then (in the table's order, as the relations are read):
                    # Chapter 1's scene that takes off the Nordion messenger runs before Eldigan's Cavaliers, who share his id, arrive.
                    # A trigger can fire at any time.
                    leaves.setdefault(x[0] | x[1] << 8, []).append((n_ if e[0] == 'block' else len(events), f'Leaves the map {c}'))
        for u in units + [x for g in groups for x in g['units']] + arrivals_:
            said_ = [w for at, w in dict.fromkeys(leaves.get(u.get('_id'), [])) if at >= u.get('_came', 0)
                     and not (u.get('talk') and 'talks to' in w)]
            gone_ = [w[len('Leaves the map '):] for w in said_ if w.startswith('Leaves the map ')]
            fights = [w[len('Withdraws after a battle'):] for w in said_ if w.startswith('Withdraws after a battle')]
            said_ = (([f"Leaves the map {', or '.join(gone_)}"] if gone_ else []) +
                     (['Withdraws after a battle' + ('' if '' in fights else ' with ' + ' or '.join(f[len(' with '):] for f in fights))] if fights else []))
            if said_:
                u['note'] = ' '.join(x for x in (u.get('note'), ' '.join(w + '.' for w in said_)) if x)
        for u in units + [x for g in groups for x in g['units']] + arrivals_:
            for key in ('_id', '_drops', '_carries', '_came'):
                u.pop(key, None)
        joiners += arrivals_
        out[chapter] = (units, groups, {'objects': objects, 'notes': notes, 'end': end, 'found': found, 'joiners': joiners, 'unsure': unsure,
                                        'changes': map_changes,
                                        'starting': starting})
    return out


def change_list(chapter):
    """A chapter's scripted map changes (the chapter data's second u16, $81:B4A6): [(flag, x, y, w, h, cells)], each a patch of
    w x h metatiles (0x8000: left as it is) put at (x, y) from the top left by event command 0x5C ($86:9435 -> $86:C575) once its
    flag is set."""
    o = rom_offset(CHAPTER_DATA) + 3 * chapter
    p = int.from_bytes(R[o:o + 3], 'little')
    bank = p & 0xFF0000
    lst = u16(rom_offset(p) + 2)
    out = []
    if not lst:
        return out
    a = rom_offset(bank | lst)
    while u16(a) != 0xFFFF:
        e = R[a:a + 7]
        assert (e[0] | e[1] << 8) == chapter, (chapter, e.hex())
        q = rom_offset(bank | (e[5] | e[6] << 8))
        w, h = R[q], R[q + 1]
        out.append((e[2], e[3], e[4], w, h, [u16(q + 2 + 2 * i) for i in range(w * h)]))
        a += 7
    return out


def opening_changes(chapter):
    """The flags the opening sets before it applies the changes (`27 n`, then `5C`): Chapter 7 starts with its six gates."""
    bank, opening, _ = ev.chapter_headers()[chapter]
    flags, out = set(), set()
    for _, op, a in ev.script(bank, opening):
        if op == 0x27:
            flags.add(a[0])
        elif op == 0x5C:
            out |= flags
    return out


def razed_village(lid):
    """The tiles of a village's 3 x 2 footprint (from its top left) a raid leaves in ruins at its last stage ($87:F030: stage
    (gold - 1) / 500 of the variant its id & 3 picks; at 0 gold only the door is redrawn, $87:F096, still a village)."""
    base = u16(VILLAGE_STAGES + 2 * (lid & 3))
    q = rom_offset(0x870000 | u16(VILLAGE_STAGES + base))   # stage 0, the last before the gold runs out
    w, h = R[q], R[q + 1]
    assert (w, h) == (3, 2)
    return [(i % 3, i // 3, c) for i, c in enumerate(u16(q + 2 + 2 * i) for i in range(6)) if c != 0xFFFF]


def chapter_records():
    out = []
    for i in range(len(CHAPTERS)):
        p = int.from_bytes(R[CHAPTER_TABLE + 3 * i:CHAPTER_TABLE + 3 * i + 3], 'little')
        out.append(R[rom_offset(p):rom_offset(p) + 27])
    return out


def main():
    TERRAIN.update({i: (letter, ln.terrain_names()[i]) for i, (letter, _) in TERRAIN.items()})
    titles = ln.chapter_titles()
    # The patch heads the last chapter Endgame; the page calls it the game's Final Chapter (CHAPTERS above).
    assert [h.replace('Ch. ', 'Ch.').replace('Endgame', 'Final') for h, _ in titles] == [c[2] for c in CHAPTERS], titles
    CHAPTERS[:] = [(i, n, h, titles[n][1]) for i, n, h, _ in CHAPTERS]
    steps = [u16(STEPS + 2 * i) for i in range(8)]
    assert steps[:3] == [7, 10, 20], steps
    names = class_names()
    by_type = {}
    for i, n in names.items():
        by_type.setdefault(R[CLASSES + i * 31 + 0x12], []).append(n)
    costs = {t: list(R[MOVE_COSTS + u16(MOVE_COSTS + 2 * t):][:26]) for t in range(15)}
    avoid = [x - 256 if x > 127 else x for x in R[AVOID:AVOID + 26]]

    cpu = Cpu()
    maps = []
    used_ids = set()
    tables, before_grid, ids_on = {}, {}, {}
    for (map_id, number, heading, title), rec in zip(CHAPTERS, chapter_records()):
        grid64 = np.frombuffer(cpu.decompress(int.from_bytes(rec[0:3], 'little')), dtype='<u2').reshape(64, 64).copy()
        table = np.frombuffer(cpu.decompress(int.from_bytes(rec[24:27], 'little')), dtype='u1')
        width, height = rec[21] * 16, rec[23] * 16
        # The opening's own map changes are made before the battle (Chapter 7's gates).
        made = opening_changes(number)
        for flag, x, y, w, h, cells in change_list(number):
            if flag in made:
                for i, c in enumerate(cells):
                    if not c & 0x8000:
                        grid64[y + i // w, x + i % w] = c
        tables[number] = table
        before_grid[number] = table[grid64[:height, :width] & 0x3FF]
        used_ids |= {int(table[c & 0x3FF]) for _, _, _, _, _, cells in change_list(number) for c in cells if not c & 0x8000}
        used_ids |= {int(table[c & 0x3FF]) for lid in range(4) for _, _, c in razed_village(lid)}
        # Every movement search starts by filling the border with 0xFF ($86:AE80): columns 0 and 63 and the top and bottom rows (row
        # 31 in the Prologue), so no unit ever stands there. The page shows the grid inside it.
        terrain = table[grid64[1:height - 1, 1:width - 1] & 0x3FF]
        cells = grid64[1:height - 1, 1:width - 1]
        width, height = width - 2, height - 2
        used_ids |= set(np.unique(terrain).tolist())
        unknown = set(np.unique(terrain).tolist()) - set(TERRAIN)
        assert not unknown, (map_id, unknown)
        rows = [''.join(TERRAIN[t][0] for t in row) for row in terrain.tolist()]
        ids_on[map_id] = terrain
        maps.append({
            'id': map_id, 'route': 'Story', 'chapter': number, 'heading': heading, 'title': title, 'width': width, 'height': height,
            'grid': [encode_row('fe4', r) for r in rows], 'victory': '', 'defeat': '', 'objectives': [], 'units': [], 'starts': [],
            'objects': [], 'changes': [], 'notes': [],
            # Its ground, water and walls in its own colours, from its art (scripts/fe4_art.py).
            'fills': fe4_art.fills(number, cells.tolist(), [[r[2 * i:2 * i + 2] for i in range(width)] for r in
                                                            [encode_row('fe4', r) for r in rows]]),
        })

    units = build_units({i: m['height'] for i, m in enumerate(maps)}, names, tables, before_grid)
    for i, m in enumerate(maps):
        m['units'], groups, events = units[i]
        if groups:
            m['reinforcements'] = groups
        castles = {o['name']: o for o in events['objects'] if o['type'] == 'castle'}
        home = events['objects'][0]
        assert home['type'] == 'castle', m['id']
        final = next(o for o in events['objects'] if o['type'] == 'castle' and 'wins the chapter' in o.get('note', ''))
        lord = LORDS[CHAPTERS[i][1]]
        m['victory'] = f"Seize {final['name']} with {lord}"
        m['defeat'] = f"{lord} is defeated, or the enemy seizes {home['name']}"
        gate = [final['tile'][0], final['tile'][1] - GATE_BELOW]
        assert m['grid'][m['height'] - gate[1]][2 * (gate[0] - 1):2 * gate[0]] == encode_row('fe4', 'g'), (m['id'], gate)
        m['objectives'] = [{'type': 'seize', 'tiles': [gate], 'label': f"Seize {final['name']}"}]
        m['changes'] = events['changes']
        starting = events['starting']
        lord_tile = next((t for n, t, _ in starting if n == lord), None)
        if starting:
            # Those the opening places, and the home castle, where the rest (the lord too, when it isn't placed) start.
            m['starts'] = [list(t) for _, t, _ in starting] + ([] if lord_tile else [home['tile']])
            m['forced'] = [{'name': n, 'tile': list(t), **({'standIn': {'name': s_, 'when': f"{n} wasn't born"}} if s_ else {})}
                           for n, t, s_ in starting if n != lord]
        else:
            m['starts'] = [home['tile']]
        m['corrinStart'] = list(lord_tile) if lord_tile else home['tile']
        m['lord'] = lord
        if events['joiners']:
            m['joiners'] = events['joiners']
        # A village covers six tiles (x - 1 to x + 1 and the row above: the location kind's footprint at $87:F453), but it's visited
        # only from its door, the record's own tile ($84:C983 sets the unit's location from the kind's entrance, `00 00`).
        codes = [[row[2 * i:2 * i + 2] for i in range(m['width'])] for row in m['grid']]
        for o in events['objects']:
            if o['type'] == 'village':
                x0, y0 = o['tile']
                tiles = [(x, y) for y in (y0, y0 + 1) for x in (x0 - 1, x0, x0 + 1)]
                assert all(codes[m['height'] - y][x - 1] == 'oc' for x, y in tiles), (m['id'], o['tile'])
        # Drawn whole (the user's calls, the review of every map): a village as one, its door the tile you visit and the rest its
        # pieces (`va`-`vi`, the village's numbers) round a fenced yard, as the GBA games' are; a castle as one building over the
        # ramparts round it (`ca`-`ci`, the rampart's numbers), its keep on the castle tile and its gate below.
        for o in events['objects']:
            x0, y0 = o['tile']
            if o['type'] == 'village':
                for k, (x, y) in enumerate((x, y) for y in (y0 + 1, y0) for x in (x0 - 1, x0, x0 + 1)):
                    if (x, y) != (x0, y0):
                        codes[m['height'] - y][x - 1] = 'v' + 'abcghi'[k]
            elif o['type'] == 'castle':
                for dy, row in ((1, 'abc'), (0, 'def'), (-1, 'ghi')):
                    for dx, place in zip((-1, 0, 1), row):
                        x, y = x0 + dx, y0 + dy
                        if (dx, dy) != (0, 0) and 1 <= x <= m['width'] and 1 <= y <= m['height'] and codes[m['height'] - y][x - 1] == 'w0':
                            codes[m['height'] - y][x - 1] = 'c' + place
        m['grid'] = [''.join(row) for row in codes]
        m['objects'] = events['objects']
        start_note = (f"Your army starts in {home['name']}, your home castle." if not starting else
                      f"The rest of your army starts in {home['name']}, your home castle.")
        # Joiners with a tile are on the map; their join notes would say it twice.
        drawn = {j['name'] for j in events['joiners'] if not j.get('ally')}

        def said_elsewhere(n):
            if ' your army: ' not in n or 'talks to' in n:
                return False
            who = n.split(' your army: ')[0].rsplit(' join', 1)[0]
            names = [x.strip().split(' or ')[0] for part in who.split(' and ') for x in part.split(',') if x.strip()]
            return all(x in drawn for x in names)
        m['notes'] = [start_note] + [n for n in events['notes'] if not said_elsewhere(n)]
        if events['unsure']:
            m['unconfirmed'] = list(dict.fromkeys(events['unsure']))
        assert len(castles) == sum(1 for o in events['objects'] if o['type'] == 'castle'), m['id']

    # One terrain entry per code: ids that share a code (Peak and Cliff) must agree.
    info = {}
    for tid, (letter, name) in TERRAIN.items():
        if tid not in used_ids:
            continue
        code = encode_row('fe4', letter)
        move = {}
        for types, label in MOVE_GROUPS:
            col = {costs[t][tid] for t in types}
            assert len(col) == 1, (tid, label, col)
            c = col.pop()
            assert c == 0x80 or c < len(steps), (tid, c)
            move[label] = None if c == 0x80 else steps[c] / 10 if steps[c] % 10 else steps[c] // 10
        fliers_only = all(costs[t][tid] == 0x80 for t in range(15) if t != 2)
        assert not fliers_only or R[AVOID_FLIERS + tid] == 0, tid
        entry = {'name': name, 'def': 0, 'avo': 0 if fliers_only else avoid[tid], 'heal': 100 if tid == CHURCH_HEAL else 0, 'move': move}
        if code in info:
            assert {k: v for k, v in info[code].items() if k != 'name'} == {k: v for k, v in entry.items() if k != 'name'}, (code, tid)
            if name not in info[code]['name'].split(' / '):
                info[code]['name'] = info[code]['name'] + ' / ' + name
        else:
            info[code] = entry
    # A village's and a castle's pieces (drawn whole) work as the tiles they stand for: the village, the ramparts.
    for p in 'abcdefghi':
        if any(f'v{p}' in row[k:k + 2] for m in maps for row in m['grid'] for k in range(0, len(row), 2)):
            info['v' + p] = dict(info['oc'])
        if any(f'c{p}' in row[k:k + 2] for m in maps for row in m['grid'] for k in range(0, len(row), 2)):
            info['c' + p] = dict(info['w0'])
    info['ol']['note'] = ("The castle itself: no unit stands on it (the movement table gives it no cost). Units go in and out from its "
                          "gate, two tiles below, where the lord seizes it; a boss defends it from inside.")
    info['oj']['note'] = ('A unit standing here is healed to full as each turn starts: your army pays 5 gold per HP, as far as its gold '
                          'goes; other armies pay nothing.')

    for m in maps:
        terrain, present = ids_on[m['id']], {}
        for y_, row in enumerate(terrain.tolist()):
            for x_, tid in enumerate(row):
                code = encode_row('fe4', TERRAIN[tid][0])
                if ' / ' in info[code]['name']:
                    present.setdefault(code, {}).setdefault(TERRAIN[tid][1], []).append([x_ + 1, m['height'] - y_])
        overrides = {}
        for code, by_name in present.items():
            # The names this map has, the most common first: it's every tile's not listed (maps.ts terrainName).
            order = sorted(by_name, key=lambda n: (-len(by_name[n]), info[code]['name'].split(' / ').index(n)))
            overrides[code] = {'name': ' / '.join(order)}
            if len(order) > 1:
                overrides[code]['tileNames'] = {n: by_name[n] for n in order[1:]}
        if overrides:
            m['terrainOverrides'] = overrides

    examples = {}
    for types, label in MOVE_GROUPS:
        examples[label] = ', '.join(sorted({n for t in types for n in by_type.get(t, [])}))

    lines = [
        "import type { TerrainInfo } from '../maps/fatesTerrain'",
        "import type { TerrainCode } from '../maps/terrainCodes'",
        '',
        '/*',
        " * GENERATED by scripts/build-fe4-maps.py from Genealogy of the Holy War's movement cost and avoid tables. Do not edit by hand.",
        ' */',
        '',
        "/** Movement types the game gives different costs: classes in a group pay the same on every terrain. */",
        'export const FE4_MOVE_CLASSES = ' + json.dumps([label for _, label in MOVE_GROUPS]) + ' as const',
        '',
        'export const FE4_MOVE_CLASS_EXAMPLES: Record<string, string> = ' + json.dumps(examples, indent=2, ensure_ascii=False),
        '',
        '/** Avoid and movement cost (null = can\'t enter) by terrain code. Terrain gives no Def: the battle reads the tile for Avoid alone. */',
        'export const FE4_TERRAIN: Partial<Record<TerrainCode, TerrainInfo>> = {',
    ]
    for code, entry in info.items():
        lines.append(f'  {code}: {json.dumps(entry, ensure_ascii=False)},')
    lines.append('}')
    with open(os.path.join(OUT_DIR, 'fe4Terrain.ts'), 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(lines) + '\n')

    lines = [
        "import type { ChapterMap } from '../maps/types'",
        "import { FE4_TERRAIN } from './fe4Terrain'",
        '',
        '/*',
        " * GENERATED by scripts/build-fe4-maps.py from Genealogy of the Holy War's own chapter records. Do not edit by hand.",
        ' */',
        '',
        'const RAW = [',
    ]
    lines += ['  ' + json.dumps(m, ensure_ascii=False) + ',' for m in maps]
    lines += [']', '', 'export const FE4_MAPS: ChapterMap[] = (RAW as unknown as ChapterMap[]).map((m) => ({ ...m, terrain: FE4_TERRAIN }))']
    with open(os.path.join(OUT_DIR, 'fe4Maps.ts'), 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(lines) + '\n')
    # Where each item turns up, by chapter: read by the weapon page for the spoiler block and its source lines.
    item_names = ln.item_names()
    sources = {}
    for i, m in enumerate(maps):
        for itype, kind, text, *copies in units[i][2]['found']:
            entry = {'mapId': m['id'], 'kind': kind, 'text': text, **({'limited': copies[0]} if copies else {})}
            lst = sources.setdefault(item_names[itype], [])
            if entry not in lst:
                lst.append(entry)
    # What a foe carries is only said where nothing else gives the item: a foe holds item types, not one of the 140 copies the game
    # tracks ($83:F489), and Steal takes only gold ($84:EAD9), so a weapon no copy exists of is the foes' alone.
    for name, lst in sources.items():
        if any(not s_['kind'].startswith('foe') for s_ in lst):
            lst[:] = [s_ for s_ in lst if not s_['kind'].startswith('foe')]
    lines = [
        '/*',
        " * GENERATED by scripts/build-fe4-maps.py from Genealogy of the Holy War's event scripts and shop lists. Do not edit by hand.",
        ' */',
        '',
        "/** Where an item turns up: the chapter (a map id), how (the home castle's shop, a village, entering a castle, a hidden find,",
        " * a talk, an event, what a unit carries when it joins, or what a foe drops or carries), and in words. A kind ending in '-later'",
        " * counts from the next chapter: a unit that arrives mid-chapter, a talk's or an event's gift, a recruit's own items. */",
        "export interface Fe4ItemSource {",
        "  mapId: string",
        "  kind: 'shop' | 'village' | 'castle' | 'hidden' | 'talk' | 'talk-later' | 'event' | 'event-later' | 'kit' | 'kit-later' | 'foe' | 'foe-later' | 'drop' | 'drop-later'",
        "  text: string",
        "  /** A shop line: how many copies its list holds (the game sells copies, one each). */",
        "  limited?: number",
        "}",
        '',
        'export const FE4_ITEM_SOURCES: Record<string, Fe4ItemSource[]> = ' + json.dumps(sources, indent=2, ensure_ascii=False),
    ]
    with open(os.path.join(OUT_DIR, 'fe4ItemSources.ts'), 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(lines) + '\n')
    print('wrote', len(maps), 'maps;', len(info), 'terrain codes;', sorted(used_ids))
    for i, m in enumerate(maps):
        print(i, m['heading'], 'units', len(m['units']), 'groups', len(m.get('reinforcements', [])), 'named', [u['name'] for u in m['units'] if u['type'] in ('boss', 'named')])


if __name__ == '__main__':
    main()
