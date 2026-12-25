"""
Builds The Sacred Stones' maps from the user's (U) ROM (scripts/gba_rom.py, scripts/fe8_events.py):
  src/data/fe8/fe8Terrain.ts      terrain stats and movement costs by movement type
  src/data/fe8/fe8Maps.ts         every chapter of the story, Eirika's and Ephraim's routes, the Tower of Valni and the Lagdou Ruins:
                                  terrain, units, reinforcements, joiners, chests, villages, shops
  src/data/fe8/fe8ItemSources.ts  where each item turns up, by chapter (the weapon page and the spoiler block)
Run:
    python scripts/build-fe8-maps.py

What is read where (data-raw/fe8/README.md has the formats):
  - Chapter records, 0x94 bytes at 0x8B0890: the map at +8 (an index into the pointer table at 0x8B363C), map changes at +0xB, the
    fog vision at +0xC, the generic enemies' level changes by difficulty at +0x14, the title at +0x70 (text id), the event data at
    +0x74, the goal at +0x88, the character to protect at +0x8E.
  - A chapter's start: the opening scene, played for the route and difficulty; where it calls the preparations screen, your army's
    group gives the deploy tiles. Then every turn-1 event on your phase runs. Units end on the tile the scripted moves leave them.
  - Every later turn, talk, area and location event that loads units is a reinforcement, with when it fires.
Chapter titles and goals are the game's own text.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fe8_events as fe  # noqa: E402
import gba_ai  # noqa: E402
import gba_bosses  # noqa: E402
import gba_doors  # noqa: E402
import gba_ground  # noqa: E402
import gba_walls  # noqa: E402
import gba_maps as gm  # noqa: E402
from gba_rom import rom  # noqa: E402
from terrain_codes import encode  # noqa: E402

GAME, TITLE, SCRIPT = 'fe8', 'The Sacred Stones', 'build-fe8-maps.py'
r = rom('fe8')
R = r.R
AI = gba_ai.Ai('fe8', R)
NAMES = r.character_names()
CLASSES = r.class_names()
# The items the game gives one name told apart (gba_rom.SAME_NAME: the Torch staff, 0x56, is 'Torch (staff)', the one-use Torch 0x70
# the villages and vendors give; the five-use Chest Key), so a line can't go to the wrong one.
ITEMS = r.item_names_apart()

EIRIKA, EPHRAIM = 1, 15
# The story as the chapter records list it, with the headings the game shows (the records' titles have no numbers): everyone plays
# the Prologue to Chapter 8 (5x is Ephraim's, between 5 and 6), then Eirika's route or Ephraim's. The order is the end scripts'
# (0x2A); the routes' Chapter 11 maps (entries 61, 62) come in through the world map.
SHARED = [(0, 'Prologue'), (1, 'Ch.1'), (2, 'Ch.2'), (3, 'Ch.3'), (4, 'Ch.4'), (6, 'Ch.5'), (5, 'Ch.5x'), (7, 'Ch.6'), (8, 'Ch.7'),
          (9, 'Ch.8')]
ROUTE_TAIL = ['Ch.9', 'Ch.10', 'Ch.11', 'Ch.12', 'Ch.13', 'Ch.14', 'Ch.15', 'Ch.16', 'Ch.17', 'Ch.18', 'Ch.19', 'Ch.20', 'Final',
              'Final pt 2']
EIRIKA_ROUTE = list(zip([10, 11, 61, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22], ROUTE_TAIL))
EPHRAIM_ROUTE = list(zip([23, 24, 62, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35], ROUTE_TAIL))
TOWER = [(36 + i, f'Tower {i + 1}') for i in range(8)]
RUINS = [(46 + i, f'Ruins {i + 1}') for i in range(10)]
DIFFS = ['Easy', 'Normal', 'Hard']

MOVE_NAMES = {1: 'Lords, heroes & thieves', 3: 'Paladins & great lords', 5: 'Cavaliers', 9: 'Armors', 72: 'Fliers',
              15: 'Infantry', 29: 'Rangers & dogs', 37: 'Mages & priests', 63: 'Fighters', 65: 'Brigands',
              66: 'Pirates', 67: 'Berserkers', 91: 'Mauthe Doogs & Tarvos', 102: 'Demon King'}
PHASE = {0x00: 'your phase', 0x40: "the other army's phase", 0x80: 'enemy phase'}
SHOP = {0x16: 'Armory', 0x17: 'Vendor', 0x18: 'Secret shop'}
# Location commands (the byte at +0xA of a location event).
VISIT, SEIZE, CHEST, DOOR = 0x10, 0x11, 0x14, 0x12
# Classes the difficulty's level change leaves alone (0x0800F818, 0x08017BFC: the two Gorgon Egg classes).
NO_LEVEL_CHANGE = {0x34, 0x62}


# Decor over tiles, by map and app tile (the user's calls).
DECOR = {'fe8-eirika-9': {(22, 1): 'barrel', (22, 5): 'barrel'}}

def char_record(c):
    return r.character_record(c)


def is_boss(c):
    """The boss flag: bit 0x8000 of the abilities (+0x28), set on each chapter's boss."""
    return bool(r.u32(char_record(c) + 0x28) & 0x8000)


def has_portrait(c):
    return r.u16(char_record(c) + 6) != 0


_ARMY = None


def personal(c):
    """A character the game names as a person: a name no army shares (gba_bosses.army_names), on a unit with a portrait or a
    boss's (Morva and Fomortiis have none)."""
    global _ARMY
    if _ARMY is None:
        _ARMY = gba_bosses.army_names({x: NAMES.get(x) for x in range(1, 0x100)}, has_portrait)
    return NAMES.get(c) not in _ARMY and (has_portrait(c) or is_boss(c))


def class_of(u):
    return u['class'] or R[char_record(u['char']) + 5]


def level_of(u):
    return u['level'] if u['level'] is not None else R[char_record(u['char']) + 0xB]


def item_name(i):
    return ITEMS.get(i, f'item {i:#x}')


def drops(u):
    """The item a foe drops: its last, when its record's tile has the drop bit (bit 13, 0x2000: the unit's state gets 0x1000 as it's
    made, 0x08017CC4)."""
    return u['items'][-1:] if u.get('drop') else []


def unit_ranks(u):
    """A unit's weapon ranks, by type: the higher of its character's (+0x14) and its class's (+0x2C)."""
    c, k = char_record(u['char']), r.cfg['classes'] + 84 * class_of(u)
    return [max(R[c + 0x14 + t], R[k + 0x2C + t]) for t in range(8)]


def drop_after_use(u):
    """(the item it drops instead, the item it uses first) for a dropping foe whose last item is a weapon or staff it can use: the
    drop is the last item when it falls (0x0803292E, through 0x08018D34), and the AI moves the item it uses to the first slot
    (EquipUnitItemSlot 0x08016BC0, from 0x0803A0CA and 0x0803A332), so the item before it becomes the last (the audit, 2026-12-05:
    Chapter 15's Berserker drops its Dragon Axe once it has thrown its Hand Axe)."""
    if not u.get('drop') or len(u['items']) < 2:
        return None
    last = r.item(u['items'][-1])
    if not last['attributes'] & 0x05 or last['type'] > 7 or unit_ranks(u)[last['type']] < max(1, last['rank']):
        return None
    return u['items'][-2], u['items'][-1]


# The random monsters' classes and items (LoadUnit 0x08017AC4, the audit, 2026-12-05): a random monster's record class (+1) is a pool
# (0x08078324: 12 bytes at 0x088D2060, five classes and their weights), its level the record's, 2 to 4 off it by weights (0x080782EC).
# Its two items come from its class's record (0x08078350: 0x20 bytes at 0x088D2440 up to class 0xFF: the class, five first-item sets,
# five second-item sets, their weights, then each set's row of item chances at 0x088D22C7), each set five items at 0x088D21C8; a
# weighted pick is a random 0-99 against the running total of the weights (0x080782A8), none where they fall short, and a second set
# of 0 is none. It drops its second item, unless it has none or its first is a poison weapon (0x08017B28-0x08017B4C).
MONSTER_POOLS, MONSTER_ITEMS, MONSTER_SETS, MONSTER_CHANCES = 0x8D2060, 0x8D2440, 0x8D21C8, 0x8D22C7
# A random monster's possible drop on the maps fought again (the Tower of Valni, the Lagdou Ruins, the skirmishes: the user's words,
# 2026-12-05), and on a story map (the Final Chapter's every-turn monsters).
REPEATABLE_DROP = 'Potential drop from a repeatable map'
RANDOM_DROP = 'Potential drop from a random monster'


def random_drop_words(m):
    return REPEATABLE_DROP if m['route'] in ('Extra', 'Skirmish') else RANDOM_DROP


def pool_classes(pool):
    b = MONSTER_POOLS + 12 * pool
    return [R[b + k] for k in range(5) if R[b + 5 + k]]


def monster_item_record(c):
    o = MONSTER_ITEMS
    while R[o] != 0xFF:
        if R[o] == c:
            return o
        o += 0x20
    return None


def monster_items(c, second):
    """Every item a random monster of class c can get as its first (or second) item."""
    o = monster_item_record(c)
    if o is None:
        return set()
    sets, weights, rows = (6, 0x10, 0x1A) if second else (1, 0xB, 0x15)
    out = set()
    for k in range(5):
        s = R[o + sets + k]
        if R[o + weights + k] and s:
            row = MONSTER_CHANCES + 5 * R[o + rows + k]
            out |= {R[MONSTER_SETS + 5 * s + j] for j in range(5) if R[row + j]}
    return out


def monster_drops(pool):
    """What a random monster of a pool can drop: its class's second items, where its first item can be one that isn't poison."""
    out = set()
    for c in pool_classes(pool):
        if any(r.item(i)['weapon_effect'] != 1 for i in monster_items(c, False)):
            out |= monster_items(c, True)
    return sorted(out)


def levels(entry, u):
    """A unit's level by difficulty: an enemy whose character id is above 0x3B (the generic ones and the bosses) loses the chapter's
    Easy or Normal amount of levels or gains its Hard amount as it's made (0x0800F80A; the record's +0x14 nibbles: Easy, Hard,
    Normal), not below 1."""
    lv = level_of(u)
    if u['side'] != 'enemy' or u['char'] <= 0x3B or class_of(u) in NO_LEVEL_CHANGE:
        return {d: lv for d in DIFFS}
    b = R[r.chapter(entry) + 0x14], R[r.chapter(entry) + 0x15]
    return {'Easy': max(1, lv - (b[0] & 0xF)), 'Normal': max(1, lv - (b[1] & 0xF)), 'Hard': lv + (b[0] >> 4)}


def promoted_generic(u):
    """A unit the game levels with the promoted foes' bonus (0x08018120): one not yours whose record has the level bit, a generic
    (above 0x3F and no boss: the others are levelled another way, 0x08017C36) in a promoted class or as a promoted character
    (abilities +0x28, 0x100). A random monster's class is picked as it's made, so its record says nothing of it."""
    if u.get('monster'):
        return False
    a = r.u32(char_record(u['char']) + 0x28) | r.u32(r.cfg['classes'] + 84 * class_of(u) + 0x28)
    return bool(u.get('autolevel') and u['side'] != 'player' and u['char'] > 0x3F and not a & 0x8000 and a & 0x100)


def hard_note(ch, m):
    """Hard's growth the shown level doesn't count: a promoted generic the game levels gets 19 extra levels' worth of its class's
    growth instead of 9 (0x08037B44), in HP, Str, Skl, Spd, Def, Res and Lck (0x08017FC4)."""
    who = ' or '.join({'enemy': 'foe', 'npc': 'green unit'}[x] for x in ('enemy', 'npc') if x in ch.promoted_sides)
    if who:
        m.setdefault('notesOn', []).append({
            'note': (f"On Hard, a promoted generic {who} the game levels gets 19 extra levels' worth of its class's growth in HP, Str, "
                     "Skl, Spd, Def, Res and Lck rather than Easy's and Normal's 9; its shown level doesn't count them."),
            'difficulties': ['Hard']})


def level_text(entry, u):
    lv = levels(entry, u)
    others = [f'{d} {lv[d]}' for d in ('Easy', 'Hard') if lv[d] != lv['Normal']]
    return f"Lv {lv['Normal']}" + (f" ({', '.join(others)})" if others else '')


def map_changes(entry):
    """The chapter's map changes: id -> (x, y, w, h, tiles) from the top-left (scripts/gba_doors.py)."""
    i = R[r.chapter(entry) + 0xB]
    return gba_doors.read_changes(R, r.pointer(i) if i else None)


ROOF = 34


def changes_of(ch):
    """[(event, [change ids])]: what the chapter's scripts change on the map besides its doors, chests and villages closing
    themselves; an end scene's (one that goes to the next chapter) only stages it."""
    out = []
    for e in ch.turns + ch.talks + ch.misc + ch.locations:
        if not r.is_ptr(e['ptr']) or e['type'] in (6, 7, 8, 10) or (e['type'] == 5 and e['b'][2] in (VISIT, 0x20)):
            continue
        if Chapter.is_opening(e):
            continue
        try:
            run = ch.run(e['ptr'], 'Normal', **({'turn': e['b'][0]} if e['type'] == 2 else {}))
        except (AssertionError, RuntimeError, IndexError, KeyError):
            continue
        if run.next_chapter:
            continue
        at = (e['b'][0], e['b'][1]) if 5 <= e['type'] <= 10 else None
        cids = [c for c in dict.fromkeys(ch.change_ids(run, at)) if c is not None]
        if cids:
            e['ops'] = [op for op in ch.change_ops(run, at) if op is not None]
            out.append((e, cids))
    return out


class Chapter:
    def __init__(self, entry, mode, height):
        self.entry, self.mode, self.h = entry, mode, height
        self.away = set()
        self.ev = fe.events_of(entry)
        self.turns = fe.event_list(self.ev['turn'])
        self.talks = fe.event_list(self.ev['talk'])
        self.locations = fe.event_list(self.ev['location'])
        self.misc = fe.event_list(self.ev['misc'])
        self.changes = map_changes(entry)
        self.promoted_sides = set()  # the sides of the promoted generics the game levels on Hard (hard_note)

    def leveled(self, u):
        if promoted_generic(u):
            self.promoted_sides.add(u['side'])

    def world(self, difficulty='Normal', **kw):
        return fe.World(mode=self.mode, difficulty=difficulty, away=self.away, **kw)

    def run(self, ptr, difficulty='Normal', **kw):
        return fe.Run(self.world(difficulty, **kw), chapter=self.entry).run(ptr)

    def change_id(self, ref, at=None):
        """The id a map change reference names: by id, by tile, or the event's own (the one at its tile `at`). None: no change."""
        kind, v = ref
        if kind == 'id':
            return v if v in self.changes else None
        xy = v if kind == 'tile' else at
        return gba_doors.change_at(self.changes, xy) if xy else None

    def change_ids(self, run, at=None):
        """A run's map changes as ids, as they stand at its end: by id, by tile, or undone (0x2721)."""
        out = []
        for ref in run.map_changes:
            if ref[0] == 'undo':
                cid = self.change_id(ref[1], at)
                if cid in out:
                    out.remove(cid)
            else:
                out.append(self.change_id(ref, at))
        return out

    def change_ops(self, run, at=None):
        """A run's map changes, after its undoes of changes an earlier script made, as ('undo', id) (Phantom Ship's turn 2 undoes
        the opening's ship): for in_turn_order."""
        made = self.change_ids(run, at)
        undone = [self.change_id(ref[1], at) for ref in run.map_changes if ref[0] == 'undo']
        return [('undo', cid) for cid in dict.fromkeys(undone) if cid is not None and cid not in made] + made

    def opening(self, difficulty):
        run = fe.Run(self.world(difficulty), chapter=self.entry)
        run.run(self.ev['opening'])
        if run.prep:
            # The preparations screen: your army deploys on its group's tiles (the same group on every difficulty), the units the
            # opening put on the map before it with it; those the opening places after it stay where it leaves them (Tana in
            # Ephraim's Chapter 9; Eirika, Innes and Saleh in Ephraim's 15, 0x089FC890).
            run.units = [u for u in run.units if u['side'] != 'player' or u.get('after_prep')]
            run.load(self.ev['army'], army=True)
        for e in self.turns:
            if self.is_opening(e) and fe.ROM.is_ptr(e['ptr']):
                run.run(e['ptr'])
        return run

    @staticmethod
    def is_opening(e):
        b = e['b']
        return e['type'] == 2 and b[0] == 1 and b[1] in (0, 1) and (b[2] | b[3] << 8) == 0


def turn_text(e):
    first, last, phase = e['b'][0], e['b'][1], e['b'][2] | e['b'][3] << 8
    p = PHASE.get(phase, 'any phase')
    if last == 255:
        return f'Every turn from {first}, {p}' if first > 1 else f'Every turn, {p}'
    if last > first:
        return f'Every turn from {first} to {last}, {p}'
    return f'Turn {first}, {p}'


def unit_entry(entry, u, h, talk=None):
    if u.get('monster'):
        # A random monster (bit 12 of the record's tile): its class, level and items are picked as it's made (0x08017ACC), so only
        # where it stands is the record's.
        note = 'Class, level and items picked at random as the map loads'
        if u.get('optional'):
            note += '; may not appear at all'
        return {'type': 'enemy', 'name': 'Random monster', 'tile': gm.to_app(u['tile'], h), 'note': note}
    c = u['char']
    cls = CLASSES.get(class_of(u), '?')
    name = NAMES.get(c, '?')
    items = [item_name(i) for i in u['items']]
    if u['side'] == 'enemy':
        kind = 'boss' if is_boss(c) else 'named' if personal(c) else 'enemy'
    else:
        kind = 'ally'
    # A generic boss (The Sacred Stones' boss monsters, 'Monster' by name) goes by its class, as any other generic does.
    named = personal(c) and kind != 'enemy'
    lv = level_text(entry, u)
    out = {'type': kind, 'name': name if named else cls, 'tile': gm.to_app(u['tile'], h), 'note': f'{lv} {cls}' if named else lv}
    if kind == 'boss':
        out['_char'] = c  # which skull stays is settled once the whole map is in (gba_bosses.settle)
    if kind == 'ally' and not named:
        out['generic'] = True
    if items:
        out['carries'] = items
    if u['side'] == 'enemy' and drops(u):
        out['drops'] = [item_name(i) for i in drops(u)]
    if u['side'] == 'enemy':
        out['_take'] = gm.stealable(u['items'], drops(u), lambda i: r.item(i)['type'])
    if talk:
        out['talk'] = talk
    # What its movement AI does (scripts/gba_ai.py), said once the map's villages and chests are in (gba_ai.settle).
    ai = gba_ai.of(AI, u, r.u32(char_record(c) + 0x28) | r.u32(r.cfg['classes'] + 84 * class_of(u) + 0x28))
    if ai:
        out['_ai'] = ai
    return out


def talk_recruits(ch, e):
    """Whether a talk recruits its second character: its script changes that character's side to yours (0x34 variant 2)."""
    run = ch.run(e['ptr'], active=e['b'][0] or None)
    return e['b'][1] in run.recruits, run


# The shared script a talk calls to offer a recruit for gold, with the character in s3 and the price in s4 (Rennac in Chapter 14):
# it asks (a yes in s12), compares your gold (0x19 variant 8) with s4, then makes the character yours (0x34 variant 2) and takes the
# price (0x37 variant 2: gold less s3, set from s4; 0x080105F8). Its branch is the script at 0x089EEB00.
PAY_TO_RECRUIT = 0x089EEAAC


def recruit_price(ch, e):
    """The gold a talk asks to recruit its second character through PAY_TO_RECRUIT, or None."""
    slots = {}
    for _, cmd, sub, args in fe.script(e['ptr']):
        if cmd == 0x05 and len(args) >= 3:
            slots[args[0]] = args[1] | args[2] << 16
        elif cmd == 0x0A and len(args) >= 3 and (args[1] | args[2] << 16) == PAY_TO_RECRUIT and slots.get(3) == e['b'][1]:
            return slots.get(4)
    return None


def talks_of(ch):
    """{name: 'Recruit: talk with Eirika or Ephraim'} from the talk events."""
    found = {}
    for e in ch.talks:
        if e['type'] != 3 or not r.is_ptr(e['ptr']):
            continue
        a, b = e['b'][0], e['b'][1]
        recruits, run = talk_recruits(ch, e)
        t = found.setdefault(NAMES.get(b, '?'), {'recruit': [], 'talk': [], 'gives': []})
        who = NAMES.get(a, '?') if a else 'anyone'
        price = recruit_price(ch, e)
        if recruits:
            t['recruit'].append(who)
        elif price is not None:
            t['recruit'].append(f'{who} for {price:,} gold')
        else:
            t['talk'].append(who)
            t['gives'] += [item_name(i) for i, _ in run.items]
    out = {}
    for name, t in found.items():
        if t['recruit']:
            ways = list(dict.fromkeys(t['recruit']))
            plain, paid = [w for w in ways if ' for ' not in w], [w for w in ways if ' for ' in w]
            out[name] = 'Recruit: talk with ' + (' or '.join(plain) + ''.join(f', or with {w}' for w in paid) if plain else ', or with '.join(paid))
        else:
            out[name] = 'Talk with ' + ' or '.join(dict.fromkeys(t['talk'])) + (f" (gives {', '.join(t['gives'])})" if t['gives'] else '')
    return out


def spread(units, m):
    """Units that end on a tile another unit already holds go to the nearest free tile (by steps, then top to bottom, left to
    right): the game moves them off; which tile it picks isn't simulated. True when any moved."""
    taken, moved = set(), False
    for u in units:
        if u['tile'] in taken and not u['army']:
            x0, y0 = u['tile']
            free = sorted((abs(x - x0) + abs(y - y0), y, x) for x in range(m['width']) for y in range(m['height'])
                          if (x, y) not in taken)
            u['tile'] = (free[0][2], free[0][1])
            moved = True
        taken.add(u['tile'])
    return moved


def hands_to_tutorial(ptr):
    """Whether a script, through its calls (0x0A, the script in s2 where it says 0xFFFFFFFF), makes a script the chapter's tutorial
    step (0x0B variant 1, 0x08083DD8): Easy's Prologue opening does, and ends, leaving the rest to the tutorial."""
    seen = set()

    def walk(p, slots):
        if (p, slots.get(2)) in seen or not r.is_ptr(p):
            return False
        seen.add((p, slots.get(2)))
        slots = dict(slots)  # a call shares the caller's slots
        for _, cmd, sub, args in fe.script(p):
            if cmd == 0x05 and len(args) >= 3:
                slots[args[0]] = args[1] | args[2] << 16
            elif cmd == 0x0B and sub == 1:
                return True
            elif cmd == 0x0A and len(args) >= 3:
                target = args[1] | args[2] << 16
                if walk(slots.get(2, 0) if target == 0xFFFFFFFF else target, slots):
                    return True
        return False
    return walk(ptr, {})


def lord_of(mode):
    return EPHRAIM if mode == 'Ephraim' else EIRIKA


def build_units(ch, m, source):
    h = m['height']
    talks = talks_of(ch)
    for e in ch.talks:
        if e['type'] == 3 and r.is_ptr(e['ptr']):
            recruits, run = talk_recruits(ch, e)
            for i, _ in run.items:
                # A gift a talk hands over mid-battle is yours from the next chapter.
                source(i, m['id'], 'talk-later', f"{NAMES.get(e['b'][0], 'Anyone')} talks to {NAMES.get(e['b'][1], '?')}")
    runs = {d: ch.opening(d) for d in DIFFS}
    # What the opening hands over before the battle is yours from this chapter (the Prologue's Rapier, given to Eirika: 0x37 in the
    # script at 0x089EF060). On Easy the Prologue's opening hands the rest to its tutorial (hands_to_tutorial) and ends; the tutorial's
    # scripts reach the same script, so Easy has Normal's gifts.
    for d, run in runs.items():
        items = run.items or (runs['Normal'].items if d == 'Easy' and hands_to_tutorial(ch.ev['opening']) else [])
        for i, who in items:
            source(i, m['id'], 'gift', f"Given to {NAMES.get(who, 'your army')} at the start of the chapter", ds=[d])
    ch.closed = set()
    for cid in ch.change_ids(runs['Normal']):
        if cid is not None:
            # Only the tiles the change sets (a 0 leaves one as it is), so a change beside a village doesn't close it.
            x, y, w, hh, tiles = ch.changes[cid]
            ch.closed |= {(x + k % w, y + k // w) for k, t in enumerate(tiles) if t}
    placed = {}
    moved = False
    for d, run in runs.items():
        moved |= spread(run.units, m)
        seen = {}
        for u in run.units:
            key = (u['char'], class_of(u), u['tile'], tuple(u['items']), u['side'], u['army'])
            seen[key] = seen.get(key, 0) + 1
            placed.setdefault(key + (seen[key],), (u, []))[1].append(d)
            if d == 'Hard':
                ch.leveled(u)
    if moved:
        m.setdefault('unconfirmed', []).append(
            "A unit whose tile was taken when it arrived is shown on the nearest free tile; the game picks its own free tile, which "
            "may differ.")
    lord_id = m['lordId']
    army = [(u, ds) for u, ds in placed.values() if u['army']]
    lord = next((u for u, _ in placed.values() if u['char'] == lord_id and u['side'] == 'player'), None)
    if army:
        m['starts'] = [gm.to_app(u['tile'], h) for u, _ in dict(((u['tile'], (u, ds)) for u, ds in army)).values()]
    if lord:
        m['corrinStart'] = gm.to_app(lord['tile'], h)
        if not army:
            m['starts'] = [m['corrinStart']]
    forced = []
    # A unit the opening scene loads as yours joins here, even when it leaves the map before the battle; not a cutscene's (a load's
    # variant 1, as Ewan, Cormag and Myrrh in the scenes of the routes' Chapters 10 and 11), nor one the same run deletes again (0x34
    # variants 13-15: Chapter 19's Knight, an army's 'Rausten' with no portrait, struck down in its opening scene, 0x089F8524), nor a
    # character an army's name stands for.
    for d, run in runs.items():
        for (_, grp, in_army), variant in zip(run.loads, run.variants):
            if in_army or variant == 1:
                continue
            for g in grp:
                if g['side'] == 'player' and g['char'] not in run.deleted and personal(g['char']):
                    for i in g['items']:
                        source(i, m['id'], 'kit', f"Carried by {NAMES.get(g['char'], '?')} on joining", who=g['char'], ds=[d])
    prep = runs['Normal'].prep
    for u, ds in placed.values():
        if u['army']:
            continue
        if u['side'] == 'player':
            # Forced: what a chapter without preparations places, and what one with them places after the screen.
            if u['char'] != lord_id and (not prep or u.get('after_prep')):
                f = {'name': NAMES.get(u['char'], '?'), 'tile': gm.to_app(u['tile'], h)}
                # On the difficulties it stands there on, where not all (Chapter 3: Easy's opening moves Neimi, 0x089F12E0).
                if len(ds) < len(DIFFS):
                    f['difficulties'] = ds
                if f not in forced:
                    forced.append(f)
            for i in u['items']:
                source(i, m['id'], 'kit', f"Carried by {NAMES.get(u['char'], '?')} on joining", who=u['char'], ds=ds)
            continue
        e = unit_entry(ch.entry, u, h, talks.get(NAMES.get(u['char'], '?')))
        if m['victory'] == f"Defeat {e['name']}" or (e['name'] in m['victory'] and is_boss(u['char'])):
            e['type'] = 'boss'
            e['_char'] = u['char']
        if len(ds) < len(DIFFS):
            e['difficulties'] = ds
        m['units'].append(e)
        if (e.get('talk') or '').startswith('Recruit'):
            # A foe a talk recruits joins mid-battle: what it carries is yours from the next chapter.
            for i in u['items']:
                source(i, m['id'], 'kit-later', f"Carried by {NAMES.get(u['char'], '?')} on joining", who=u['char'], ds=ds)
        elif e['type'] in ('boss', 'named') and u['side'] == 'enemy' and personal(u['char']):
            for i in drops(u):
                source(i, m['id'], 'drop', f"Dropped by {e['name']}", ds=ds)
            for i in u['items']:
                source(i, m['id'], 'foe', f"Carried by {e['name']}, a foe", ds=ds)
        elif u['side'] == 'enemy' and not u.get('monster'):
            for i in drops(u):
                source(i, m['id'], 'drop', f"Dropped by a foe {CLASSES.get(class_of(u), '?')}", ds=ds)
            for i in u['items']:
                source(i, m['id'], 'foe-generic', f"Carried by a foe {CLASSES.get(class_of(u), '?')}", ds=ds)
        elif u['side'] == 'enemy':
            for i in monster_drops(u['class']):
                source(i, m['id'], 'drop', random_drop_words(m), ds=ds, random=True)
        if u['side'] == 'enemy' and not u.get('monster') and drop_after_use(u):
            # The item before its last, once it has used the last (drop_after_use).
            instead, used = drop_after_use(u)
            who = e['name'] if e['type'] in ('boss', 'named') and personal(u['char']) else f"a foe {CLASSES.get(class_of(u), '?')}"
            source(instead, m['id'], 'drop', f'Dropped by {who}, once it has used its {item_name(used)}', ds=ds)
            e['note'] = f"{e['note']}; drops its {item_name(instead)} instead once it has used its {item_name(used)}"
    if forced:
        m['forced'] = forced
    build_arrivals(ch, m, source, talks)


# What an area's script calls first to say who may set it off; either one otherwise clears the event's flag and ends, so the
# area waits for the next unit (the scripts at 0x089EE1D4).
SIDE_CHECK = 0x089EE1B8   # the acting unit's side (0x33 variant 5) is the one in s2: 0 yours
CHAR_CHECK = 0x089EE19C   # the acting unit's character (0x2E variant 1, 0x0800FD28) is the one in s2


def area_who(e):
    """Who sets an area event off. The check after each action (0x08084330, run for your units and the AI's) reads the acting
    unit's tile alone (0x08083AA4), so any unit stopping there does, unless the script first calls SIDE_CHECK or CHAR_CHECK with
    s2 set (0x05): one of your units, or one character (Eirika in Chapter 1)."""
    if not r.is_ptr(e['ptr']):
        return 'a unit of any army'
    slot2 = None
    for _, cmd, sub, args in fe.script(e['ptr'])[:10]:
        if cmd == 0x05 and args and args[0] == 2 and len(args) >= 3:
            slot2 = args[1] | args[2] << 16
        elif cmd == 0x0A and len(args) >= 3 and slot2 is not None:
            target = args[1] | args[2] << 16
            if target == SIDE_CHECK:
                return 'one of your units' if slot2 == 0 else 'a unit of any army'
            if target == CHAR_CHECK:
                return NAMES.get(slot2, '?')
    return 'a unit of any army'


def place(ch, e):
    """'the village at (4, 19)': what a location event's tile is (byte 10: SEIZE, VISIT, 0x20 a village's gate, DOOR, CHEST)."""
    x, y, cmd = e['b'][0] + 1, ch.h - e['b'][1], e['b'][2]
    kind = ('seize point' if cmd == SEIZE else 'door' if e['type'] == 8 else 'chest' if e['type'] == 7 else
            'shop' if e['type'] == 10 else 'village')
    return f'the {kind} at ({x}, {y})'


def visited(ch, e):
    """'Eirika seizes the seize point at (4, 19)', 'the village at (4, 19) is visited', 'the door at (4, 19) is opened'."""
    if e['b'][2] == SEIZE:
        return f"{NAMES[lord_of(ch.mode)]} seizes {place(ch, e)}"
    return f"{place(ch, e)} is {'opened' if e['type'] in (7, 8) else 'visited'}"


def script_cmds(ptr, seen=None):
    """A script's commands with those of the scripts it calls (0x0A)."""
    seen = seen if seen is not None else set()
    if ptr in seen or not r.is_ptr(ptr):
        return []
    seen.add(ptr)
    out = []
    for c in fe.script(ptr):
        out.append(c)
        if c[1] == 0x0A and len(c[3]) >= 3 and r.is_ptr(c[3][1] | c[3][2] << 16):
            out += script_cmds(c[3][1] | c[3][2] << 16, seen)
    return out


def flag_events(ch, flag):
    """The events that set a flag: those whose own flag it is (set as each fires), then those whose script sets it (0x02 variant 9)."""
    every = ch.turns + ch.talks + ch.locations + ch.misc
    own = [e for e in every if e['flag'] == flag and e['type'] != 1]
    return own + [e for e in every if e not in own and r.is_ptr(e['ptr'])
                  and any(c[1] == 0x02 and c[2] == 9 and c[3] and c[3][0] == flag for c in script_cmds(e['ptr']))]


def describe_flag(ch, flag):
    for e in flag_events(ch, flag):
        if e['type'] == 2:
            return turn_text(e)
        if e['type'] == 3:
            return f"once {NAMES.get(e['b'][0], 'anyone')} talks to {NAMES.get(e['b'][1], '?')}"
        if 5 <= e['type'] <= 10:
            return f'once {visited(ch, e)}'
        if e['type'] == 11:
            return f'once {area_who(e)} stops in the marked area'
    return None


def change_words(ch, e, patch, letters):
    """'Turn 2, your phase: the map changes.' An area's is named by its tiles."""
    when, areas = arrival_of(ch, e)
    if areas and e['type'] == 11:
        lo, b, hi, t = areas[0]['rect']
        when = f"As soon as {area_who(e)} stops in the area at ({lo}, {b})" + (f"\u2013({hi}, {t})" if (lo, b) != (hi, t) else '')
    what = gba_doors.what_opens([letters[y][x] for (x, y), _ in patch], [c for _, c in patch])
    return f'{when}: {what}.'


def event_marker(e, patch, h, letters):
    """Where an event's change is marked: the changed tile nearest its area, else its middle; one in a closed room where it's set
    off (`gba_doors.set_off_at`)."""
    tiles = [t for t, _ in patch]
    if e['type'] == 11:
        x1, y1, x2, y2 = e['b'][:4]
        cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
    else:
        cx, cy = sum(x for x, _ in tiles) / len(tiles), sum(y for _, y in tiles) / len(tiles)
    best = min(tiles, key=lambda t: ((t[0] - cx) ** 2 + (t[1] - cy) ** 2, t[1], t[0]))
    return gm.to_app(gba_doors.set_off_at(e, best, letters), h)


def arrival_of(ch, e):
    t = e['type']
    if t == 2:
        return turn_text(e), None
    if t == 1 and (e['b'][0] | e['b'][1] << 8) in (0, 0x64):
        what = standing_condition(ch, e)
        return (what[0].upper() + what[1:] if what else 'After an event in the chapter'), None
    if t == 1:
        flag = e['b'][0] | e['b'][1] << 8
        # A flag the chapter's areas set as they fire: those areas bring the group.
        setters = [x for x in flag_events(ch, flag) if x['type'] == 11]
        if setters:
            areas = [{'who': 'player', 'rect': gm.rect_to_app(tuple(x['b'][:4]), ch.h)} for x in setters]
            where = 'a marked area' if len(setters) > 1 else 'the marked area'
            return f'As soon as {area_who(setters[0])} stops in {where}', areas
        what = describe_flag(ch, flag)
        if what and what.startswith('once '):
            what = 'when ' + what[len('once '):]
        return (what[0].upper() + what[1:] if what else 'After an event in the chapter'), None
    if t == 3:
        return f"When {NAMES.get(e['b'][0], 'anyone')} talks to {NAMES.get(e['b'][1], '?')}", None
    if t == 11:
        x1, y1, x2, y2 = e['b'][:4]
        return f'As soon as {area_who(e)} stops in the marked area', [{'who': 'player', 'rect': gm.rect_to_app((x1, y1, x2, y2), ch.h)}]
    if t in (5, 6):
        return f'When {visited(ch, e)}', None
    return 'During the chapter', None


def gone_text(ch, c):
    """'the Elder Bael and 3 random monsters': the units of a character on the map at the start, named as the map shows them."""
    units = [u for u in ch.opening('Normal').units if u['char'] == c]
    fixed = [u for u in units if not u.get('monster')]
    names = [NAMES.get(c, '?') if personal(c) else f"the {CLASSES.get(class_of(u), '?')}" for u in fixed]
    names = list(dict.fromkeys(names))
    random = len(units) - len(fixed)
    if random:
        names.append(f"{random} random monster{'s' if random > 1 else ''}")
    return ' and '.join(names) if names else NAMES.get(c, '?')


def standing_condition(ch, e):
    """An event that waits on no flag (0 or 0x64) and clears its own flag to wait again until its script's check passes: what that
    check is, or None. The Tower's floor 7: 'once the Elder Bael and 3 random monsters are defeated' (0x33 variant 0 asks whether a
    character is on the map; 0x0C goes on where the answer, s12, is 0)."""
    cmds = fe.script(e['ptr']) if r.is_ptr(e['ptr']) else []
    if len(cmds) > 1 and cmds[0][1] == 0x33 and cmds[0][2] == 0 and cmds[1][1] == 0x0C and cmds[1][2] == 0 \
            and cmds[1][3][1:] == [0xC, 0x0]:
        units = gone_text(ch, cmds[0][3][0])
        return f"once {units} {'are' if ' and ' in units or units[0].isdigit() else 'is'} defeated"
    return None


def armed_by(ch, flag):
    """An event whose flag the opening sets can't fire (an event runs only while its flag is clear) until another event clears the
    flag (0x02 variant 1): that event, or None."""
    for e in ch.turns + ch.talks + ch.misc + ch.locations:
        if r.is_ptr(e['ptr']) and e['type'] in (1, 2, 3, 11) or (e['type'] in (5, 6) and e['b'][2] == VISIT):
            if r.is_ptr(e['ptr']) and any(cmd == 0x02 and sub == 1 and args[0] == flag for _, cmd, sub, args in fe.script(e['ptr'])):
                return e
    return None


def build_arrivals(ch, m, source, talks):
    h = m['height']
    groups, joiners = [], []
    start_flags = set(ch.opening('Normal').world.flags)
    events = [e for e in ch.turns if not Chapter.is_opening(e)]
    events += [e for e in ch.talks + ch.misc if e['type'] in (1, 3, 11)]
    events += [e for e in ch.locations if e['type'] in (5, 6) and e['b'][2] == VISIT]
    n = 0
    for e in events:
        if not r.is_ptr(e['ptr']):
            continue
        on = {}
        for d in DIFFS:
            kw = {'turn': e['b'][0]} if e['type'] == 2 else {}
            if e['type'] == 3:
                kw['active'] = e['b'][0] or None
            on[d] = ch.run(e['ptr'], d, **kw)
        if not any(run.loads for run in on.values()):
            continue
        # A script that goes on to the next chapter is the chapter's end: whoever it places is that scene's cast, not a unit on
        # the battle map (Chapter 4's Eirika, L'Arachel and Dozla; Lyon in Chapter 18 and the Final).
        if all(run.next_chapter for run in on.values()):
            continue
        when, areas = arrival_of(ch, e)
        if e['flag'] and e['flag'] in start_flags:
            trigger = armed_by(ch, e['flag'])
            if not trigger:
                continue
            # The group comes on its own time once the event that clears its flag has run (the Tower's floor 7: every turn, once
            # the Elder Bael and its random monsters are defeated).
            own, (when, areas) = when, arrival_of(ch, trigger)
            if e['type'] == 2 and when[:4] in ('Once', 'When'):
                when = f'{own}, {when[0].lower()}{when[1:]}'
        # One group per difficulty where they differ; one where they're the same.
        by_units = {}
        for d, run in on.items():
            key = tuple((u['char'], class_of(u), u['tile'], u['side']) for u in run.units)
            by_units.setdefault(key, (run, []))[1].append(d)
        for run, ds in by_units.values():
            only = ds if len(ds) < len(DIFFS) else None
            foes = [u for u in run.units if u['side'] == 'enemy']
            friends = [u for u in run.units if u['side'] != 'enemy']
            # What each unit carries and drops on each of the group's difficulties, as (item, difficulty): the same units can hold
            # other items on another one, so it's read from each difficulty's own run.
            carried, dropped = {}, {}
            for d in ds:
                for u, v in zip(run.units, on[d].units):
                    carried.setdefault(id(u), []).extend((i, d) for i in v['items'])
                    dropped.setdefault(id(u), []).extend((i, d) for i in drops(v))
                    if d == 'Hard':
                        ch.leveled(v)
            if foes:
                n += 1
                g = {'id': f'g{n}', 'label': f'Group {n}', 'when': ({d: when for d in only} if only else when),
                     'units': [{**unit_entry(ch.entry, u, h, talks.get(NAMES.get(u['char'], '?'))), 'from': gm.to_app(u['start'], h)}
                               for u in foes]}
                if areas:
                    g['areas'] = areas
                if only:
                    for u in g['units']:
                        u['difficulties'] = only
                g['_event'] = e['at']  # one group per arrival (gba_maps.one_per_arrival)
                groups.append(g)
                for u, entry in zip(foes, g['units']):
                    if u.get('monster'):
                        # On a map fought again one row with its floor's own monsters; on a story map seen from the next chapter.
                        kind = 'drop' if random_drop_words(m) == REPEATABLE_DROP else 'drop-later'
                        for d in ds:
                            for i in monster_drops(u['class']):
                                source(i, m['id'], kind, random_drop_words(m), ds=[d], random=True)
                        continue
                    if (entry.get('talk') or '').startswith('Recruit'):
                        for i, d in carried[id(u)]:
                            source(i, m['id'], 'kit-later', f"Carried by {entry['name']} on joining", who=u['char'], ds=[d])
                    elif entry['type'] in ('boss', 'named') and personal(u['char']):
                        for i, d in dropped[id(u)]:
                            source(i, m['id'], 'drop-later', f"Dropped by {entry['name']}, a foe arriving mid-chapter", ds=[d])
                        for i, d in carried[id(u)]:
                            source(i, m['id'], 'foe-later', f"Carried by {entry['name']}, a foe arriving mid-chapter", ds=[d])
                    else:
                        cls = CLASSES.get(class_of(u), '?')
                        for i, d in dropped[id(u)]:
                            source(i, m['id'], 'drop-later', f"Dropped by a foe {cls} arriving mid-chapter", ds=[d])
                        for i, d in carried[id(u)]:
                            source(i, m['id'], 'foe-later-generic', f"Carried by a foe {cls} arriving mid-chapter", ds=[d])
            for u in friends:
                if u['army']:
                    continue
                named = has_portrait(u['char'])
                j = {'name': NAMES.get(u['char'], '?') if named else CLASSES.get(class_of(u), '?'), 'tile': gm.to_app(u['tile'], h),
                     'from': gm.to_app(u['start'], h), 'group': f"e{e['at']:x}", 'when': ({d: when for d in only} if only else when)}
                if areas:
                    j['areas'] = areas
                if u['side'] == 'npc':
                    j['ally'] = True
                    if not named:
                        j['generic'] = True
                    if NAMES.get(u['char']) in talks:
                        j['talk'] = talks[NAMES.get(u['char'])]
                        if j['talk'].startswith('Recruit'):
                            for i, d in carried[id(u)]:
                                source(i, m['id'], 'kit-later', f"Carried by {j['name']} on joining", who=u['char'], ds=[d])
                    ai = gba_ai.of(AI, u, r.u32(char_record(u['char']) + 0x28) | r.u32(r.cfg['classes'] + 84 * class_of(u) + 0x28))
                    if ai:
                        j['_ai'] = ai
                else:
                    for i, d in carried[id(u)]:
                        source(i, m['id'], 'kit-later', f"Carried by {NAMES.get(u['char'], '?')} on joining", who=u['char'], ds=[d])
                if j not in joiners:
                    joiners.append(j)
    if groups:
        m['reinforcements'] = gm.one_per_arrival(groups, DIFFS)
    if joiners:
        m['joiners'] = joiners


def reward_of(ch, ptr):
    """What a village or house gives, from its script: items, gold. Visitors the script tells apart (0x33 variant 4) get their own."""
    base = ch.run(ptr)
    whos = sorted({args[0] for _, cmd, sub, args in fe.script(ptr) if cmd == 0x33 and sub == 4 and args[0] < 0x100})

    def words(run):
        return ', '.join([item_name(i) for i, _ in run.items] + [f'{g} gold' for g in run.gold])

    plain = words(base)
    special = {}
    runs = {c: ch.run(ptr, active=c) for c in whos}
    for c, run in runs.items():
        w = words(run)
        if w != plain:
            special.setdefault(w, []).append(NAMES.get(c, '?'))
    if not special:
        return plain, [i for i, _ in base.items], base
    parts = [f"{w} if visited by {' or '.join(names)}" for w, names in special.items()]
    items = [i for i, _ in base.items] + [i for run in runs.values() for i, _ in run.items]
    return '; '.join(parts) + (f'; anyone else: {plain}' if plain else ''), items, base


def end_condition(ch, item):
    """What an end script asks before a reward, in words: the characters whose death loses it (each checked character is tried
    dead in turn, 0x33 variant 2), and how many of the other army's units it needs left (0x19 variant 5 compared with a slot it
    set)."""
    cmds = [c for p in script_tree(ch.ev['end']) for c in fe.script(p)]
    checked = list(dict.fromkeys(args[0] for _, cmd, sub, args in cmds if cmd == 0x33 and sub == 2))
    needed = [c for c in checked if item not in [i for i, _ in ch.run(ch.ev['end'], best=True, dead={c}).items]]
    parts = []
    if needed:
        counts = {}
        for c in needed:
            counts[NAMES.get(c, '?')] = counts.get(NAMES.get(c, '?'), 0) + 1
        words = [f"all {NUMBER[k]} '{n}' units" if k > 1 else n for n, k in counts.items()]
        parts.append((', '.join(words[:-1]) + ' and ' + words[-1] if len(words) > 1 else words[0]) + ' survive')
    if any(cmd == 0x19 and sub == 5 for _, cmd, sub, _ in cmds):
        sets = {args[0]: args[1] for _, cmd, sub, args in cmds if cmd == 0x05}
        need = next((sets.get(args[2]) for _, cmd, sub, args in cmds if cmd == 0x0C and sub == 5 and args[2] in sets), None)
        parts.append(f"at least {need} of the other army's units are left" if need else "enough of the other army's units are left")
    return ' and '.join(parts) or 'a condition in the end scene is met'


# The shared script the desert's buried items call (0x089EE61C): the finder's class (0x33 variant 7) is a Thief (0x0D) or a Rogue
# (0x33), or a random number below 100 (0x04) is at most the Luck the caller read (s2); then it gives the item in s3.
DIG = 0x089EE61C

NUMBER = {2: 'two', 3: 'three', 4: 'four', 5: 'five', 6: 'six'}


def script_tree(ptr, seen=None):
    """A script and the chapter's own scripts it calls (the shared helpers in 0x0859xxxx / 0x089Exxxx aren't followed)."""
    seen = seen if seen is not None else []
    if ptr in seen or not r.is_ptr(ptr):
        return seen
    seen.append(ptr)
    for _, cmd, _, args in fe.script(ptr):
        if cmd == 0x0A and len(args) > 2:
            q = args[1] | args[2] << 16
            if 0x089F0000 <= q < 0x08A10000:
                script_tree(q, seen)
    return seen


def build_locations(ch, m, source):
    h = m['height']
    seize, seen = [], set()
    grid = r.grid(ch.entry)
    # The map with every one of its changes made: a chest in a room under its roof (Eirika's Chapter 14's six, on roof tiles until
    # their doors open) is reached once a change lifts the roof.
    tiles, terrain_of = r.tiles(ch.entry)
    opened = [[terrain_of(t) for t in row] for row in tiles]
    gba_doors.apply(ch.changes, opened, terrain_of, list(ch.changes))

    def wall(g, x, y):
        return gm.GAME_TERRAIN[GAME][g[y][x]][0] == '#'
    for e in ch.locations:
        x, y, cmd = e['b'][0], e['b'][1], e['b'][2]
        key = (e['type'], x, y, cmd)
        if key in seen:
            continue
        if y >= len(grid) or x >= len(grid[0]) or (wall(grid, x, y) and wall(opened, x, y)):
            # On a tile no unit can enter, whatever opens (Tower of Valni 1's armory and vendor in its walled-off corner): never
            # reached.
            continue
        seen.add(key)
        tile = gm.to_app((x, y), h)
        t = e['type']
        if t == 5 and cmd == SEIZE:
            seize.append(tile)
        elif t == 7:
            item, amount = e['ptr'] & 0xFFFF, e['ptr'] >> 16
            if item == fe.GOLD_ITEM:
                contents = f'{amount} gold'
            else:
                contents = item_name(item)
                source(item, m['id'], 'chest', 'In a chest')
            m['objects'].append({'type': 'chest', 'tile': tile, 'contents': contents})
        elif t == 5 and cmd == CHEST and r.is_ptr(e['ptr']):
            # A random chest (the Tower's and the Ruins'): a u16 list, the item in the low byte and its chance in the high byte, ended by
            # 0; the chest opener rolls 0-99 against the running total (0x08084246).
            o, picks = r.off(e['ptr']), []
            while r.u16(o):
                picks.append((r.u16(o) & 0xFF, r.u16(o) >> 8))
                o += 2
            assert sum(c for _, c in picks) == 100, (m['id'], picks)
            m['objects'].append({'type': 'chest', 'tile': tile, 'contents': ', '.join(f'{item_name(i)} ({c}%)' for i, c in picks),
                                 'note': "Its item is picked at random as it's opened, by these chances."})
            for i, c in picks:
                source(i, m['id'], 'chest', f'Sometimes in a chest ({c}%)', random=True)
        elif t == 8:
            m['objects'].append({'type': 'door', 'tile': tile})
        elif t == 10 and cmd in SHOP:
            o, stock = r.off(e['ptr']), []
            while r.u16(o):
                stock.append(r.u16(o))
                o += 2
            m['objects'].append({'type': 'shop', 'tile': tile, 'kind': SHOP[cmd], 'stock': [item_name(i) for i in stock]})
            for i in stock:
                source(i, m['id'], 'shop', f"Sold at the {SHOP[cmd].lower()}")
        elif t in (5, 6) and cmd == VISIT and r.is_ptr(e['ptr']):
            if {(x, y), (x, y - 1)} & getattr(ch, 'closed', set()):
                continue
            reward, items, run = reward_of(ch, e['ptr'])
            joins = [NAMES.get(u['char'], '?') for _, grp, _ in run.loads for u in grp if u['side'] == 'player']
            if t == 5 and not reward and not joins:
                continue
            o = {'type': 'village', 'tile': tile, 'reward': reward}
            notes = ([f"{' and '.join(joins)} {'joins' if len(joins) == 1 else 'join'} your army."] if joins else [])
            if t == 5:
                notes.append('(A house.)')
            if notes:
                o['note'] = ' '.join(notes)
            m['objects'].append(o)
            for i in items:
                source(i, m['id'], 'village', 'Given at a village' if t == 6 else 'Given at a house')
    if seize:
        v = m['victory'].lower()
        what = 'the throne' if 'throne' in v else 'the gate'
        m['objectives'].append({'type': 'seize', 'tiles': seize, 'label': f"Seize {what} with {NAMES[m['lordId']]}"})
    # Hidden items: area events whose script gives one.
    for e in ch.misc:
        if e['type'] != 11 or not r.is_ptr(e['ptr']):
            continue
        run = ch.run(e['ptr'])
        gives = [i for i, _ in run.items]
        if not gives:
            continue
        area = gm.rect_to_app(tuple(e['b'][:4]), h)
        finders = sorted({NAMES.get(args[0], '?') for _, cmd, sub, args in fe.script(e['ptr']) if cmd == 0x33 and sub == 4
                          and args[0] < 0x100})
        o = {'type': 'hidden', 'tile': [(area[0] + area[2]) // 2, (area[1] + area[3]) // 2], 'area': area,
             'contents': ', '.join(item_name(i) for i in gives)}
        if finders:
            o['note'] = f"Found only by {' or '.join(finders)}, by stopping in the area."
        calls = {args[1] | args[2] << 16 for _, cmd, _, args in fe.script(e['ptr']) if cmd == 0x0A and len(args) > 2}
        if DIG in calls:
            o['note'] = ('Found by one of your units stopping in the area: always by a Thief or a Rogue, by anyone else when a random '
                         "number from 0 to 99 is at most the unit's Luck.")
        m['objects'].append(o)
        for i in gives:
            source(i, m['id'], 'hidden', 'Hidden in the area')
    # The end of the chapter: gifts the end script hands over, and who joins there. A gift the script gives only in the best case
    # (everyone it asks about alive, enough of the other army left) says on what, read from the script's own checks.
    end = ch.run(ch.ev['end'])
    best = ch.run(ch.ev['end'], best=True)
    # A gift whose script asks whether its unit is alive (0x33 variant 2) and gives it to another otherwise says so (Eirika's Chapter
    # 14: Audhulma and Excalibur to Joshua, else to Eirika, 0x089F5FB8).
    checked = list(dict.fromkeys(args[0] for p in script_tree(ch.ev['end']) for _, cmd, sub, args in fe.script(p)
                                 if cmd == 0x33 and sub == 2))
    for i, who in end.items:
        text = f'Given to {NAMES.get(who, "your army")} at the end of the chapter'
        if who in checked:
            alt = [w for j, w in ch.run(ch.ev['end'], dead={who}).items if j == i and w != who]
            if alt:
                text += f" (to {NAMES.get(alt[0], 'your army')} if {NAMES.get(who)} isn't alive)"
        source(i, m['id'], 'event-later', text)
    extra = [(i, who) for i, who in best.items if (i, who) not in end.items]
    if extra:
        for i, who in extra:
            cond = end_condition(ch, i)
            text = f'Given to {NAMES.get(who, "your army")} at the end of the chapter if {cond}'
            source(i, m['id'], 'event-later', text)
            m['notes'].append(f'{item_name(i)}: {text[0].lower() + text[1:]}.')
    # Who joins there: the end's loads for yours, and those an end scene makes while another map is up (0x25: Knoll at the end of
    # Ephraim's Chapter 14, 0x089FC414, on map 0x46), a cutscene's variant 1 left out.
    offmap = [(ptr, grp, None) for ptr, grp, v in end.offmap if v != 1]
    for _, grp, _ in end.loads + offmap:
        for u in grp:
            if u['side'] == 'player' and personal(u['char']):
                for i in u['items']:
                    source(i, m['id'], 'kit-later', f"Carried by {NAMES.get(u['char'], '?')}, who joins at the end of the chapter",
                           who=u['char'])


WM_NODES = 0x2060B0
WM_NODE_COUNT = 29
WM_SHOPS = ((0xC, 'armory'), (0x10, 'vendor'), (0x14, 'secret shop'))


def world_map_shops():
    """The world map's towns (0x20-byte nodes at 0x2060B0, the decomp's GMapNodeData): name (+0x1C), the chapter played there on
    Eirika's and Ephraim's routes (+4, +5), and u16 item lists for an armory, a vendor and a secret shop (+0xC, +0x10, +0x14)."""
    out = []
    for k in range(WM_NODE_COUNT):
        b = WM_NODES + 0x20 * k
        shops = []
        for at, kind in WM_SHOPS:
            p = r.u32(b + at)
            if p:
                o, stock = r.off(p), []
                while r.u16(o):
                    stock.append(r.u16(o))
                    o += 2
                shops.append((kind, stock))
        if shops:
            out.append({'name': r.text(r.u16(b + 0x1C)), 'chapters': {'Eirika': R[b + 4], 'Ephraim': R[b + 5]}, 'shops': shops})
    return out


def skirmish_locations():
    """[(node name, chapter entry, routes)]: the world map's nodes whose chapter has skirmish line-ups (the event data's +0x30-+0x44),
    one per chapter, with the routes that play it there (Narube River and Neleras Peak have a chapter, and line-ups, on each)."""
    out = {}
    for k in range(WM_NODE_COUNT):
        b = WM_NODES + 0x20 * k
        for route, at in (('Eirika', 4), ('Ephraim', 5)):
            e = R[b + at]
            if e >= 0x4F or e in (44, 45, 58):
                continue
            if fe.events_of(e)['skirmish_enemies'][0]:
                out.setdefault((r.text(r.u16(b + 0x1C)), e), []).append(route)
    return [(name, e, routes) for (name, e), routes in out.items()]


RUINS_GROUND = 37  # the ruins a destroyed village, house or shop leaves (not 55, the Ruins that village events stand on)
DESTROYED = {'Village': 'villages', 'House': 'houses', 'Arena': 'arena', 'Armory': 'armory', 'Vendor': 'vendor'}
SKIRMISH_OPENING_AT = 0x1540C  # the literal 0x080153FC loads: the opening a skirmish plays in place of the chapter's (+0x48)


def skirmish_setup(entry):
    """What the skirmish's opening does on the chapter's map: (the change ids it makes, in order; the fog's vision it sets, or None;
    the share of monsters it places, as [(percent of the group's bit-14 units, percent of the time)]). A skirmish plays one opening
    at every location, 0x089FFC30, where a story chapter plays its own (0x080153FC). It queues each location's chapter with a
    script and calls a lookup (0x089FFC0C) that runs the one for this chapter: that script calls 0x089EE84C with five weights on
    the queue, which picks one of five shares by them (0x04: a random 0-99) for the unit loader (0x2B variant 1: the share of a
    group's bit-14 units 0x0800F914 places, rounded), then queues the map changes to make; back in the opening, 0x27 with 0xFFFD
    makes every change in the queue in order (0x0800F2D4), a later one over an earlier one, and 0x2C variant 3 loads the line-up
    (0x080833B0). A 0x29 sets the fog's vision (0x0800BAA8). Setting s13, the queue's length, empties it."""
    opening = fe.script(fe.u32(SKIRMISH_OPENING_AT))
    pushed, s1 = [], None
    for _, cmd, var, args in opening:
        if cmd == 0x05 and args[0] == 1:
            s1 = args[1] | args[2] << 16
        elif cmd == 0x07 and var == 1:
            pushed.append(s1)
        elif cmd == 0x0A:
            break
    assert [0xFFFD] in [args for _, cmd, var, args in opening if cmd == 0x27 and var == 0]
    scripts = dict(zip(pushed[::2], pushed[1::2]))
    if entry not in scripts:
        return [], None, []
    queue, vision, shares = [], None, []
    for _, cmd, var, args in fe.script(scripts[entry]):
        if cmd == 0x05 and args[0] == 13:
            queue = []
        elif cmd == 0x05 and args[0] == 1:
            s1 = args[1] | args[2] << 16
        elif cmd == 0x07 and var == 1:
            queue.append(s1)
        elif cmd == 0x29:
            vision = args[0]
        elif cmd == 0x0A:
            called = fe.script(args[1] | args[2] << 16)
            if any(c == 0x2B and v == 1 for _, c, v, _ in called):
                # The share picker: the weights on the queue, the shares it queues itself after emptying it; it empties it again.
                values, own = [], None
                for _, c, v, a in called:
                    if c == 0x05 and a[0] == 13:
                        own = []
                    elif c == 0x05 and a[0] == 1:
                        s1 = a[1] | a[2] << 16
                    elif c == 0x07 and v == 1 and own is not None:
                        own.append(s1)
                    elif c == 0x2B:
                        values = own
                shares = list(zip(values, queue))
                queue = []
    return queue, vision, shares


def destroyed(entry, grid, terrain_of, made):
    """The chapter's map destroyed, as the skirmish's opening leaves it (the user, in the game: like Fates' scout maps): the changes
    it makes, in order (`skirmish_setup`). They're the chapter's changes the story never makes, houses and shops to ruins, with its
    villages' ruins and broken snags; a village's closed gate, under its ruins, isn't made. Returns the words for it, or None where
    it makes none."""
    changes = map_changes(entry)
    names = r.terrain_names()
    ruined, snags, doors = [], False, False
    for cid in made:
        x, y, w, h, ts = changes[cid]
        before = {names[grid[y + j][x + i]] for j in range(h) for i in range(w) if y + j < len(grid) and x + i < len(grid[0])}
        after = {terrain_of(t) for t in ts if t}
        if RUINS_GROUND in after:
            ruined += [DESTROYED[n] for n in before if n in DESTROYED and DESTROYED[n] not in ruined]
        snags |= 'Snag' in before
        doors |= 'Door' in before
    gba_doors.apply(changes, grid, terrain_of, made)
    if not made:
        return None
    parts = []
    if ruined:
        order = [v for v in DESTROYED.values() if v in ruined]
        own = [f'the {x}' if x in ('arena', 'armory', 'vendor') else f'its {x}' for x in order]
        parts.append((', '.join(own[:-1]) + ' and ' + own[-1] if len(own) > 1 else own[0]) + ' lie in ruins')
    if snags:
        parts.append('its snags are cleared to bridges')
    if doors:
        parts.append('its doors are open')
    return ("The chapter's map destroyed, as the skirmish's opening leaves it: " + ', '.join(parts[:-1]) +
            (' and ' if len(parts) > 1 else '') + parts[-1] + '.')


def share_words(shares):
    """The share of the monsters that may not appear a skirmish places, in words."""
    words = []
    for k, (share, weight) in enumerate(shares):
        what = 'none' if share == 0 else 'all of them' if share == 100 else f'{share}% of them'
        words.append(f"{what} ({weight}%{' of the time' if k == 0 else ''})")
    return ', '.join(words[:-1]) + ' or ' + words[-1]


def skirmish_maps(used_terrain, source):
    """The world map's skirmishes: at a node whose chapter has them, the monsters fight on that chapter's map, destroyed. The world
    map keeps one index for the battle (0x03005280 + 0xC9, by its +0xCC), which picks your deploy tiles (the event data's +0x30, +0x34,
    +0x38: 0x08083348) and the enemies (+0x3C, +0x40, +0x44: 0x080833B0) alike, so each line-up is a map. In a skirmish (0x080BD068
    gives 2: the node's battle isn't its story's) the opening and ending scenes don't play (0x080153E4, 0x08083290), no village,
    chest, door or shop event runs (0x080840C4 skips them), and fog comes half the time (0x08030E54: vision 3 or none)."""
    out = []
    for name, entry, routes in skirmish_locations():
        ev = fe.events_of(entry)
        tiles, terrain_of = r.tiles(entry)
        grid = [[terrain_of(t) for t in row] for row in tiles]
        h, w = len(grid), len(grid[0])
        made, vision, shares = skirmish_setup(entry)
        after = [row[:] for row in tiles]
        gba_doors.apply(map_changes(entry), after, lambda t: t, made)
        state = destroyed(entry, grid, terrain_of, made)
        for row in grid:
            used_terrain |= set(row)
        letters = [[gm.GAME_TERRAIN[GAME][t][0] for t in row] for row in grid]
        gba_walls.theme(GAME, R[r.chapter(entry) + 4], entry, after, grid, letters)
        # The ground as its art shows it, tile by tile (scripts/gba_ground.py's looks).
        gba_ground.looks(GAME, R[r.chapter(entry) + 4], chapter_art(entry), after, grid, letters)
        slug = name.lower().replace("'", '').replace(' ', '-')
        suffix = '' if len(routes) == 2 else f'-{routes[0].lower()}'
        for k in range(3):
            army = fe.unit_group(ev['skirmish_army'][k])
            units = []
            map_id = f'fe8-skirmish-{slug}{suffix}-{k + 1}'
            for u in fe.unit_group(ev['skirmish_enemies'][k]):
                u = dict(u, tile=u['end'])
                e = unit_entry(entry, u, h)
                if u.get('monster'):
                    for i in monster_drops(u['class']):
                        source(i, map_id, 'drop', REPEATABLE_DROP, random=True)
                for key in ('_ai', '_char'):
                    e.pop(key, None)
                if e['type'] == 'boss':
                    # A rout: the monster that leads the line-up is no chapter boss.
                    e['type'] = 'named' if NAMES.get(u['char']) and personal(u['char']) else 'enemy'
                if u.get('optional') and not u.get('monster'):
                    # A random monster's note says it already.
                    e['note'] = '; '.join(x for x in (e.get('note'), 'may not appear at all') if x)
                units.append(e)
            maybe = any(u.get('optional') for u in fe.unit_group(ev['skirmish_enemies'][k]))
            out.append({
                'id': map_id, 'route': 'Skirmish', 'availableIn': routes,
                'chapter': 0, 'title': f'{name}, line-up {k + 1}', 'width': w, 'height': h,
                'grid': [''.join(encode(GAME, c) for c in row) for row in letters], 'skirmishOf': str(entry),
                'fills': ground_fills(entry, tiles, terrain_of, letters),
                'victory': 'Rout the enemy', 'defeat': 'The lord of your route (Eirika or Ephraim) is defeated', 'objectives': [],
                'units': units, 'starts': [gm.to_app(u['end'], h) for u in army], 'objects': [], 'changes': [],
                'notes': [
                    "A skirmish: when the world map's monsters reach here, they fight on the chapter's map, in one of three line-ups "
                    '(the world map picks one; your deploy tiles go with it). An optional map to fight again for experience.',
                    state or "The chapter's map as it is: it has nothing to destroy.",
                    *([f'Of the monsters that may not appear, the game places a share it picks as the map loads: '
                       f'{share_words(shares)}, which ones at random.'] if maybe and shares else []),
                    "No village, chest, door or shop does anything, and the chapter's opening and ending scenes don't play.",
                    "No fog of war: the skirmish's opening turns it off." if vision == 0 else
                    'Fog of war comes half the time (vision 3).',
                ],
                'unconfirmed': ['When the world map starts sending monsters.'],
                '_place': name, '_destroyed': bool(state),
                **gm.art_looks(GAME, R[r.chapter(entry) + 4], after, grid),
            })
    return out


def chapter_art(entry):
    return gba_ground.art(R, r.lz77, r.pointer, r.chapter(entry), 4)


def ground_fills(entry, tiles, terrain_of, letters):
    """A map's own colours for its ground and water, from its art (scripts/gba_ground.py), each look its own."""
    return gba_ground.fills(chapter_art(entry), tiles, terrain_of,
                            lambda t: encode(GAME, gm.GAME_TERRAIN[GAME][t][0]) if t in gm.GAME_TERRAIN[GAME] else None,
                            [[encode(GAME, c) for c in row] for row in letters])


# When the Tower of Valni's and the Lagdou Ruins' floors open. Every visit starts on floor 1 (the node's chapter, +4 / +5: 0x24, 0x2E;
# 0x080BB5B0), and each floor's end asks 'Proceed to next floor?' (0x089EE920): yes goes on to the next floor, no back to the world
# map. A Tower floor's end first checks a flag (0x089EE8F0, the flag in s2): until it's set, the army goes back to the world map
# without the question. The story's end scripts set them: 0x71 at Chapter 9's end, 0x72 at 10's, up to 0x77 at 15's (both routes'),
# so floor 2 opens once Chapter 9 is cleared, floor 7 once Chapter 14 is (not 15, as Fire Emblem Wiki has it) and floor 8 once
# Chapter 15 is. The Ruins' floors check nothing. When the two nodes appear on the world map isn't read (the world map's own
# scripts): Fire Emblem Wiki's, the Tower once Chapter 8 is cleared, the Ruins once Chapter 19 is.
TOWER_FLAG_CHECK, NEXT_FLOOR = 0x089EE8F0, 0x089EE920
TOWER_OPENS, RUINS_OPENS = 'Ch.8', 'Ch.19'
FLOOR_ORDINAL = {1: '1st', 2: '2nd', 3: '3rd'}


def floor_flags():
    """{Tower floor entry: the flag its end checks before going on}, from the end scripts (s2 set before the call)."""
    out = {}
    for entry, _ in TOWER:
        s2 = None
        for _, cmd, _, args in fe.script(fe.events_of(entry)['end']):
            if cmd == 0x05 and args[0] == 2:
                s2 = args[1] | args[2] << 16
            elif cmd == 0x0A and (args[1] | args[2] << 16) == TOWER_FLAG_CHECK:
                out[entry] = s2
    return out


def flag_chapters():
    """{flag: the heading of the story chapter whose end script sets it (0x02 variant 9), the same on both routes}."""
    out = {}
    for entry, _, route, _, heading in story():
        if route not in ('Eirika', 'Ephraim'):
            continue
        for p in script_tree(fe.events_of(entry)['end']):
            for _, cmd, sub, args in fe.script(p):
                if cmd == 0x02 and sub == 9 and 0x71 <= args[0] <= 0x77:
                    assert out.get(args[0], heading) == heading, (hex(args[0]), heading)
                    out[args[0]] = heading
    return out


def floor_openings():
    """{map id: (the heading of the chapter once cleared it opens, its note)} for the Tower's and the Ruins' floors."""
    flags, chapters = floor_flags(), flag_chapters()
    out = {}
    for k, (entry, head) in enumerate(TOWER):
        mid = f"fe8-{head.lower().replace(' ', '-')}"
        if k == 0:
            out[mid] = (TOWER_OPENS, f"The Tower of Valni opens on the world map once Chapter {TOWER_OPENS[3:]} is cleared. Every visit "
                                     "starts on this floor; each floor's end asks whether to go on to the next, once that floor is open.")
        else:
            ch = chapters[flags[TOWER[k - 1][0]]]
            out[mid] = (ch, f"Opens once Chapter {ch[3:]} is cleared: the {FLOOR_ORDINAL.get(k, f'{k}th')} floor's end goes on to it "
                            "only from then (until then, back to the world map).")
    for k, (entry, head) in enumerate(RUINS):
        mid = f"fe8-{head.lower().replace(' ', '-')}"
        out[mid] = (RUINS_OPENS, f"The Lagdou Ruins open on the world map once Chapter {RUINS_OPENS[3:]} is cleared. Every visit starts "
                                 "on the 1st floor; each floor's end asks whether to go on to the next." if k == 0 else
                    f"Opens with the Ruins, once Chapter {RUINS_OPENS[3:]} is cleared: reached from the "
                    f"{FLOOR_ORDINAL.get(k, f'{k}th')} floor, whose end asks whether to go on.")
    return out


# The postgame's recruits (the audit, 2026-12-05): once the game is complete (the play state's +0x14 bit 4), a routine (0x08037D68)
# walks a table (0x080D8018: a flag, then a unit group) and loads the unit of each flag that's set, with its items (LoadUnit),
# unless it's already yours. The flags of six come from the floors' end scripts (0x089EE184: set while the play state's +0x14 bit
# 0x20 is, after the story); the other four's aren't set by any script, so their conditions are Serenes Forest's (its recruitment
# page, as the Roster has them).
POSTGAME_TABLE, POSTGAME_FLAG_SETTER = 0x0D8018, 0x089EE184
POSTGAME_OTHER = {
    0x6B: ('fe8-ruins-10', 'once 200 or more foes are defeated in one run of the Lagdou Ruins'),
    0x6C: ('fe8-tower-8', 'once 200 or more foes are defeated in one run of the Tower of Valni'),
    0x6F: ('fe8-tower-8', "once the Tower of Valni's 8th floor is cleared three times"),
    0x70: ('fe8-ruins-10', "once the Lagdou Ruins' 10th floor is cleared three times"),
}


def postgame_recruits():
    """[(map id, character, items, the condition in words)]."""
    by_flag = {}
    for entry, head in TOWER + RUINS:
        s2 = None
        for _, cmd, _, args in fe.script(fe.events_of(entry)['end']):
            if cmd == 0x05 and args[0] == 2:
                s2 = args[1] | args[2] << 16
            elif cmd == 0x0A and (args[1] | args[2] << 16) == POSTGAME_FLAG_SETTER:
                by_flag[s2] = (f"fe8-{head.lower().replace(' ', '-')}", 'once this floor is cleared')
    out, k = [], 0
    while r.u16(POSTGAME_TABLE + 8 * k):
        flag = r.u16(POSTGAME_TABLE + 8 * k)
        u = fe.unit_group(r.u32(POSTGAME_TABLE + 8 * k + 4))[0]
        map_id, when = by_flag.get(flag) or POSTGAME_OTHER[flag]
        out.append((map_id, u['char'], u['items'], when))
        k += 1
    assert len(out) == 10 and set(POSTGAME_OTHER) <= {r.u16(POSTGAME_TABLE + 8 * j) for j in range(k)}
    return out


def story():
    """(entry, map id, route, mode, heading) for every map: the shared chapters, Eirika's route, Ephraim's, then the side maps."""
    out = []
    for entry, head in SHARED:
        out.append((entry, f"fe8-{head.replace('Ch.', '').lower()}", 'Shared', 'Ephraim' if entry == 5 else 'Prologue', head))
    for route, chapters in (('Eirika', EIRIKA_ROUTE), ('Ephraim', EPHRAIM_ROUTE)):
        for entry, head in chapters:
            tail = head.replace('Ch.', '').replace(' pt 2', '-2').lower()
            out.append((entry, f'fe8-{route.lower()}-{tail}', route, route, head))
    for entry, head in TOWER + RUINS:
        out.append((entry, f"fe8-{head.lower().replace(' ', '-')}", 'Extra', 'Ephraim', head))
    return out


def main():
    maps, sources = [], {}
    used_terrain = set()
    # A unit's items count once per route: when it first joins (the shared chapters count for both routes).
    joined = {'Shared': set()}
    joining = {}
    held = {}  # (item, map id, kind, words) -> the difficulties the line holds on

    def source(item, map_id, kind, words, who=None, ds=None, random=False):
        """`ds`: the difficulties of the placed unit the line comes from (None: all three, as for anything else); `random`: a chance,
        not a fixed place (a random chest, a random monster's drop)."""
        if who is not None:
            if who in joined[route]:
                return
            if joining.setdefault(who, (kind, words)) != (kind, words):
                return
        entry = {'mapId': map_id, 'kind': kind, 'text': words, **({'random': True} if random else {})}
        lst = sources.setdefault(item_name(item), [])
        if entry not in lst:
            lst.append(entry)
        held.setdefault((item_name(item), map_id, kind, words), set()).update(DIFFS if ds is None else ds)

    for entry, map_id, route, mode, heading in story():
        joined.setdefault(route, set(joined['Shared']))
        joining = {}
        tiles, terrain_of = r.tiles(entry)
        grid = [[terrain_of(t) for t in row] for row in tiles]
        h, w = len(grid), len(grid[0])
        rec = r.chapter(entry)
        lord = lord_of(mode)
        protect = R[rec + 0x8E]
        # The lords who lose the game: the route's, and the other twin where the chapter puts them on its map as yours (not
        # confirmed: the game-over check wasn't traced); the character the chapter record says to protect (+0x8E).
        twin = EPHRAIM if lord == EIRIKA else EIRIKA
        ch0 = Chapter(entry, mode, h)
        ch0.away = set(range(1, 0x40)) - joined[route]
        # The map as the battle starts: the opening's map changes made (Ephraim's Chapter 11 puts the phantom ship on the sea),
        # then each door and each other script's change previewed; a room under its roof is closed until one opens it.
        # Walls by kind (scripts/gba_walls.py): a map change's tile on its own, the map's with its neighbours.
        tileset = R[r.chapter(entry) + 4]
        letter_of = lambda t: gba_walls.letter(GAME, tileset, entry, t, terrain_of(t), gm.GAME_TERRAIN[GAME][terrain_of(t)][0])  # noqa: E731
        opened = [c for c in ch0.change_ids(ch0.opening('Normal')) if c is not None]
        gba_doors.apply(ch0.changes, grid, terrain_of, opened)
        after = [row[:] for row in tiles]
        gba_doors.apply(ch0.changes, after, lambda t: t, opened)
        letters = [[gm.GAME_TERRAIN[GAME][t][0] for t in row] for row in grid]
        gba_walls.theme(GAME, tileset, entry, after, grid, letters)
        # The ground as its art shows it, tile by tile (scripts/gba_ground.py's looks).
        gba_ground.looks(GAME, tileset, chapter_art(entry), after, grid, letters)
        doors = {}
        for e in ch0.locations:
            if e['type'] == 8:
                cid = gba_doors.change_at(ch0.changes, (e['b'][0], e['b'][1]))
                if cid is not None:
                    doors.setdefault((e['b'][0], e['b'][1]), [cid])
        events = changes_of(ch0)
        # Cracked walls and snags: the chapter record's wall HP (+0x2C), 20 for a snag.
        broken = gba_doors.breakables(ch0.changes, grid, R[r.chapter(entry) + 0x2C])
        cracks = [(('break', xy), [gba_doors.change_at(ch0.changes, xy)]) for xy, _, _ in broken]
        previews = gba_doors.previews(ch0.changes, letters, letter_of,
                                      list(doors.items()) + [(id(e), c) for e, c in events] + cracks,
                                      lambda xy: grid[xy[1]][xy[0]] == ROOF)
        # A turn's change is made on the map as the turns before left it.
        timed = [(id(e), (e['b'][0], gba_doors.PHASE_ORDER.get(e['b'][2] | e['b'][3] << 8, 3)), e['ops']) for e, c in events
                 if e['type'] == 2]
        before = gba_doors.in_turn_order(ch0.changes, letters, letter_of, timed, previews,
                                         gba_doors.map_letters(ch0.changes, letters, letter_of, tiles, opened))
        for cid in set(opened) | {c for cs in doors.values() for c in cs} | {c for _, cs in events + cracks for c in cs}:
            used_terrain |= {terrain_of(t) for t in ch0.changes[cid][4] if t}
        for row in grid:
            used_terrain |= set(row)
        unknown = {t for row in grid for t in row} - set(gm.TERRAIN)
        assert not unknown, (map_id, unknown)
        here = {u['char'] for u in ch0.opening('Normal').units if u['side'] == 'player' and not u['army']}
        here |= {u['char'] for _, grp, army in ch0.opening('Normal').loads for u in grp if army and u is grp[0]}
        losers = [NAMES[lord]] + ([NAMES[twin]] if twin in here else [])
        if protect:
            losers.append(NAMES.get(protect, '?'))
        defeat = ' or '.join(losers) + ' is defeated'
        if route == 'Extra':
            defeat = 'The lord of your route (Eirika or Ephraim) is defeated'
        m = {
            'id': map_id, 'route': route, 'chapter': 0 if heading == 'Prologue' else int(''.join(ch for ch in heading if ch.isdigit()) or 21),
            'heading': heading, 'title': r.text(r.u16(rec + 0x70)), 'width': w, 'height': h,
            'grid': [''.join(encode(GAME, c) for c in row) for row in letters],
            # Its ground's and water's own colours, from its art.
            'fills': ground_fills(entry, tiles, terrain_of, letters),
            # Fog: the army's sight at the start (the record's vision).
            **({'fog': True, 'vision': R[rec + 0xC]} if R[rec + 0xC] else {}),
            'victory': r.text(r.u16(rec + 0x88)), 'defeat': defeat, 'objectives': [], 'units': [], 'starts': [], 'objects': [],
            'changes': [], 'notes': [], 'lord': NAMES[lord], 'lordId': lord,
        }
        for door in doors:
            patch = previews[door]
            others = [t for t, _ in patch if t != door and letters[t[1]][t[0]] == 'd']
            m['changes'].append(gba_doors.door_change(gm.to_app(door, h), [(gm.to_app(t, h), encode(GAME, c)) for t, c in patch],
                                                      [gm.to_app(t, h) for t in others]))
        for xy, hp, kind in broken:
            patch = previews[('break', xy)]
            if patch:
                m['changes'].append(gba_doors.breakable_change(gm.to_app(xy, h), hp, kind,
                                                               [(gm.to_app(t, h), encode(GAME, c)) for t, c in patch]))
        closings = {}
        for e, _ in events:
            patch = previews[id(e)]
            # A script that only closes a village says so in the village's note (a turn's), not as a change.
            if gba_doors.only_closes_villages(before.get(id(e), letters), patch):
                if e['type'] == 2:
                    closings.update({tuple(gm.to_app(t, h)): turn_text(e) for t, _ in patch})
                continue
            if patch:
                m['changes'].append(gba_doors.event_change(event_marker(e, patch, h, letters),
                                                           [(gm.to_app(t, h), encode(GAME, c)) for t, c in patch],
                                                           change_words(ch0, e, patch, before.get(id(e), letters)),
                                                           e['b'][0] if id(e) in before else None))
        gba_doors.unique_ids(m['changes'])
        ch = Chapter(entry, mode, h)
        ch.away = set(range(1, 0x40)) - joined[route]
        build_units(ch, m, source)
        build_locations(ch, m, source)
        hard_note(ch, m)
        # The traps: ballistae, fire tiles, gas vents and arrow launchers, and the extra ones on Hard (Ruins 9's fire tiles).
        traps = (gm.trap_objects(gm.trap_records(r, ch.ev['traps']), h, item_name)
                 + gm.trap_objects(gm.trap_records(r, ch.ev['traps_hard']), h, item_name, ['Hard']))
        m['objects'] += traps
        if gm.trap_unconfirmed(traps):
            m.setdefault('unconfirmed', []).append(gm.trap_unconfirmed(traps))
        # Only the chapter's own boss keeps the skull: one whose death doesn't set the boss's flag here (Selena where Beran is the
        # boss, Pablo arriving in Aias's chapter) is a named foe, a generic one a plain foe.
        gba_bosses.settle(m, gba_bosses.boss_down('fe8', R, entry), lambda c: not personal(c))
        # Looters and the units that leave the map, with the exits they head for.
        gba_ai.settle(m, AI, entry, lambda xy: gm.to_app(xy, h))
        gba_doors.note_closings(m, closings)
        # Who the opening has joined: its loads for yours but a cutscene's (variant 1: Myrrh on Ephraim's Chapter 11's ship, who
        # joins in 16), whose units stay yours (not deleted again).
        loaded = {g['char'] for d in DIFFS for run in [ch.opening(d)] for (_, grp, in_army), v in zip(run.loads, run.variants)
                  if not in_army and v != 1 for g in grp if g['side'] == 'player' and g['char'] not in run.deleted}
        joined[route] |= set(joining) | loaded
        del m['lordId']
        # What the art shows on a tile its terrain doesn't say (the user's calls): the rope coils on Chapter 9's ship, its sides in the
        # game's grid, drawn as barrels (the user: a barrel will do).
        for (x, y), kind in DECOR.get(map_id, {}).items():
            m.setdefault('decor', {})[f'{x},{y}'] = kind
        # Its fences as its art draws them, and its villages as the buildings in them.
        gm.art_looks(GAME, tileset, after, grid, m)
        if route == 'Extra':
            opens_after, note = floor_openings()[map_id]
            m['opensAfter'] = opens_after
            m['notes'].insert(0, note)
        maps.append(m)
        print(map_id, m['title'], f'{w}x{h}', len(m['units']), 'units', len(m.get('reinforcements', [])), 'groups')

    # The postgame's recruits, each with the gear its record gives (postgame_recruits): yours after the story, so a line counts from the
    # story's last chapter at the earliest (`afterStory`), not from the floor's next chapter.
    for map_id, c, items, when in postgame_recruits():
        for i in items:
            entry_ = {'mapId': map_id, 'kind': 'kit', 'text': f'Carried by {NAMES[c]}, who joins after the story {when}',
                      'afterStory': True}
            lst = sources.setdefault(item_name(i), [])
            if entry_ not in lst:
                lst.append(entry_)

    # The world map's town shops: open from the chapter after the one played there (not confirmed), on each route that passes
    # through the town, for the rest of the game.
    ids = {(route, entry): map_id for entry, map_id, route, _, _ in story()}
    for town in world_map_shops():
        for route in ('Eirika', 'Ephraim'):
            entry = town['chapters'][route]
            map_id = ids.get(('Shared', entry)) or ids.get((route, entry))
            if not map_id:
                continue
            for kind, stock in town['shops']:
                words = f"Sold at the {kind} in {town['name']} (world map)" + (', with a Member Card' if kind == 'secret shop' else '')
                for i in stock:
                    entry_ = {'mapId': map_id, 'kind': 'town-shop-later', 'text': words}
                    lst = sources.setdefault(item_name(i), [])
                    if entry_ not in lst:
                        lst.append(entry_)

    # The world map's skirmishes, each listed from the chapter that's played at its node, which says its destroyed version is there.
    ids_by_entry = {(route, entry): map_id for entry, map_id, route, _, _ in story()}
    by_id = {mp['id']: mp for mp in maps}
    for sk in skirmish_maps(used_terrain, source):
        entry = int(sk.pop('skirmishOf'))
        place, ruined = sk.pop('_place'), sk.pop('_destroyed')
        # Melkaen Coast's chapter (57) is a skirmish's alone: no story chapter is played there.
        base = next((ids_by_entry[(rt, entry)] for rt in ('Shared', *sk['availableIn']) if (rt, entry) in ids_by_entry), None)
        if base:
            sk['skirmishOf'] = base
            note = (f"Its {'destroyed ' if ruined else ''}map is fought on again when the world map's monsters reach {place}: a side "
                    'map, in three line-ups.')
            if note not in by_id[base]['notes']:
                by_id[base]['notes'].append(note)
        maps.append(sk)
    groups = gm.move_groups(r, MOVE_NAMES)
    assert gm.flier_rows_are_zero(r, 72)
    info = gm.terrain_table(r, GAME, used_terrain, groups)
    gm.add_closed_rooms(info, GAME, maps, groups)
    gm.write_terrain(GAME, TITLE, SCRIPT, info, groups, CLASSES)
    gm.mark_walled_in(maps, info)
    # What a thief can take from each foe that nothing sells (gba_maps.mark_steals): the world map's towns sell too.
    gm.mark_steals(maps, item_name, lambda i: R[r.cfg['items'] + 36 * i + gm.USE_EFFECT], GAME,
                   [item_name(i) for town in world_map_shops() for kind, stock in town['shops'] if kind != 'secret shop' for i in stock])
    gm.write_maps(GAME, TITLE, SCRIPT, maps)
    gm.mark_difficulties(sources, held, {m['id']: DIFFS for m in maps})
    gm.write_sources(GAME, TITLE, SCRIPT, sources, diffs=DIFFS)


if __name__ == '__main__':
    main()
