"""
Builds src/data/fe10/fe10Weapons.ts from Radiant Dawn's own item table (FE10Data.cms, ItemData) and
English text (Mess/e_common.m): every weapon's rank, Mt, Hit, Crit, Wt, range, uses, worth, weapon EXP,
stat bonuses, what it's effective against and its special rules, and which bases'
shops sell it (regular stock, and one-off bargains). Listed: weapons you can get (sold, found, dropped,
stolen or carried by someone who joins you), the cards (items that attack), each laguz class's own attack,
and a foe's own weapon a unit the battle places carries (Ashera's Judge; the spirits' Fire, Thunder and Wind Tails in the Endgame:
the user's call, 2026-12-09, foe-only). Not the maps' fixed ballistae or the attacks the endgame bosses' AI makes on the spot.
Run:  python scripts/build-fe10-items.py
"""
import json
import os
import re
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fe10_files import FE10, GameData, read_dispos, read_shop, read_text  # noqa: E402
import fe9_cmb  # noqa: E402
import fe10_cmb  # noqa: E402

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
OUT = os.path.join(ROOT, 'src', 'data', 'fe10', 'fe10Weapons.ts')
ITEMS_OUT = os.path.join(ROOT, 'src', 'data', 'fe10', 'fe10Items.ts')

CATEGORY = {'sword': 'Sword', 'lance': 'Lance', 'axe': 'Axe', 'bow': 'Bow', 'ballista': 'Crossbow', 'knife': 'Knife',
            'flame': 'Fire', 'thunder': 'Thunder', 'wind': 'Wind', 'light': 'Light', 'dark': 'Dark', 'rod': 'Staff',
            'card': 'Card', 'blow': 'Strike'}
# The cards (the game's own type name, MIK_GOHU) are items that attack: the loader flags their type as an item and a card
# (0x20 | 0x80 of the runtime item's second flag word, main.dol 0x8010feac), so they're never equipped (0x8012b0a4), and their
# type counts as magic (0x80110758): the attack adds Mag, against Res. What the code does with them besides:
CARD_RULES = [
    # 0x801c8380: the card command is refused to a unit with SID_MAGE, which only the magic classes' JobData has.
    "Magic users can't use it (the mage, sage, priest and cleric lines, Valkyries, Druids, Summoners, the Empress and the "
    'Chancellor); anyone else can, herons included',
    # 0x8002ea20 (from both battle setups): a card's target has its weapon cleared, so it can't fight back.
    "The target can't counter",
    # 0x8002a958 / 0x8002a970: the triangle is skipped when either side's item is a card.
    'No weapon triangle for either side',
]
# A weapon's second type (record +16) decides its damage: the attack routine adds Mag rather than Str, and the target defends
# with Res rather than Def, when 0x80110758 calls it magic (main.dol 0x8002f474, 0x8002f2d8): fire, thunder, wind, light, dark,
# card, elemental and neutral. On a weapon whose own type isn't magic, only the white dragons' Breath ('neutral') and Ashera's
# Judge have one.
MAGIC = {'flame': 'fire', 'thunder': 'thunder', 'wind': 'wind', 'light': 'light', 'dark': 'dark', 'neutral': 'neutral'}
# What a weapon is effective against (its SFXC_ targets). SFXC_DOORBREAK (every axe) isn't a unit type.
TARGETS = {'SFXC_FLY': 'flying', 'SFXC_ARMOR': 'armour', 'SFXC_KNIGHT': 'horseback', 'SFXC_BEAST': 'beast',
           'SFXC_DRAGON': 'dragon', 'SFXC_ALIZE': 'laguz', 'SFXC_BIRD': 'bird'}
# Personal weapons: the eqA-eqI flags, and who has the matching SID_EQ_ skill in PersonData.
# finalonly is the same for SID_FINALBOSS (main.dol 0x8012b028), which only Ashera's PersonData has.
OWNERS = {'eqA': 'Ike', 'eqB': 'Mist', 'eqC': 'Elincia (and Renning)', 'eqD': 'Micaiah', 'eqE': 'Sanaki',
          'eqF': 'Sephiran (Lehran)', 'eqG': 'Edward', 'eqH': 'Leonardo', 'eqI': 'Nolan', 'finalonly': 'Ashera'}
# Rule flags, as the app words them. Flags not listed here don't change how the weapon plays, or the
# range already shows it (the wind swords' shock wave reaches 1-2).
RULES = {
    # Brave weapons only became attack-only in Fates (Fire Emblem Wiki, "Brave weapon").
    'twice': 'Strikes twice in a row, when attacking and when countering',
    'poison': 'Poisons on contact',
    'crit0': "Can't land critical hits",
    'resire': 'Restores HP equal to the damage dealt',
    # The battle setup (main.dol 0x8002e910, the defender first) clears the defender's weapon when either side's is longfar: it can't
    # be countered and can't counter, as in Path of Radiance (the audit, 2026-12-05).
    'longfar': "Can't be countered, and can't counter",
    'absolutehit': 'Always hits',
    'sealsteal': "Can't be stolen",
    'valuable': "Can't be sold",
}
# Not a weapon anyone carries: a placeholder. (The spirits' Tails are in their slots, so they're listed foe-only.)
LEFT_OUT = re.compile(r'^IID_SPRT_')
# The wielder's 18 mastery skills are taken off before each battle (main.dol 0x8003065c) with a crossbow or a staff equipped
# (0x800276d4, 0x80027740) or a siege tome (longfar: 0x80027984, 0x800279a4), always; and at 2 tiles or more with any weapon that's
# neither a bow nor a tome (0x800279f8, 0x80027a40). The stormsw and magsw test (0x80027a74) adds nothing to the last.
MASTERY = ('Aether, Astra, Impale, Colossus, Deadeye, Luna, Eclipse, Bane, Lethality, Flare, Corona, Sol, Stun, Roar, Rend, Savage, '
           'Tear and Ire')
TOMES = {'Fire', 'Thunder', 'Wind', 'Light', 'Dark'}
# The staves' equipped effects (the audit, 2026-12-05): a staff can be the equipped item, so its stat block counts (the stat routines
# take the equipped slot of type mask 0x11: 0x801243f4 and on). Its 'healing' flag heals the holder at the start of each turn
# (0x800546dc) by a fixed amount per staff (the table at 0x801c875c); 'rest' cures all its conditions, 'curesilence' its silence,
# 'curesleep' its sleep (0x80055590); the Torch staff adds 2 to its holder's vision (0x801243ac).
STAFF_HEALS = {'IID_LIVE': 5, 'IID_RELIVE': 15, 'IID_RECOVER': 25, 'IID_REBLOW': 20, 'IID_RESERVE': 30, 'IID_REWARP': 20,
               'IID_MATRONA': 20, 'IID_GODDESSROD': 30}
STAFF_CURES = {'rest': "While equipped, cures its holder's conditions at the start of each turn",
               'curesilence': "While equipped, cures its holder's silence at the start of each turn",
               'curesleep': "While equipped, cures its holder's sleep at the start of each turn"}
TORCH_STAFF = 'IID_TORCH'
STATS = ['hp', 'str', 'mag', 'skl', 'spd', 'lck', 'def', 'res']
RANK = {'*': 'SS', 'S': 'S', 'A': 'A', 'B': 'B', 'C': 'C', 'D': 'D', 'E': 'E'}
DIFFICULTIES = {'normal': 'n', 'hard': 'h'}
ROMAN = {'I': 1, 'II': 2, 'III': 3, 'IV': 4}


def chapter_label(text, code):
    """'0305' -> ('Part 3', 'Ch.4'); '0407b' -> ('Part 4', 'Endgame (2)')."""
    return f"Part {ROMAN[text[f'MCT{code}_0_2']]}", text[f'MCT{code}_3']


def chapter_id(text, code):
    """'0305' -> 'fe10-3-4': the map page's id for a chapter code, so the app can tell when a chapter is reached.
    Part 1 Ch.6 is two maps ('fe10-1-6-1' and '-2'); a first appearance there counts from the first."""
    label = text[f'MCT{code}_3'].replace('Ch.', '')
    cid = 'fe10-' + re.sub(r'[^a-z0-9]+', '-', f'{int(code[:2])}-{label}'.lower()).strip('-')
    return cid + '-1' if code == '0107' else cid


def availability(text, entries):
    """({IID: {'normal': 'Part 3: Ch.4-6, 8 · Part 4: Prologue-Ch.2', 'hard': ...}}, {IID: {'normal': ['0304', ...],
    'hard': [...]}}) for the bases whose tables list each item, as the text the app shows and
    as chapter codes.
    `entries(shop, table)` picks the IIDs a table offers."""
    out, at = {}, {}
    for key, code in DIFFICULTIES.items():
        shop = read_shop(code)
        bases = [name.split('_C')[1] for name in shop if name.startswith('WSHOP_ITEMS_C') and name != 'WSHOP_ITEMS_C0000'
                 and any(isinstance(x, str) for x in shop[name] + shop.get(name.replace('WSHOP', 'ISHOP'), []))]
        bases.sort()
        offered = {}
        for b in bases:
            for iid in entries(shop, b):
                if b not in offered.setdefault(iid, []):
                    offered[iid].append(b)
        for iid, chapters in offered.items():
            at.setdefault(iid, {})[key] = list(chapters)
            parts = {}
            for c in chapters:
                parts.setdefault(c[:2], []).append(c)
            out_parts = []
            for p, cs in parts.items():
                own = [b for b in bases if b[:2] == p]
                runs, start = [], 0
                for i in range(1, len(cs) + 1):
                    if i == len(cs) or own.index(cs[i]) != own.index(cs[i - 1]) + 1:
                        first, last = chapter_label(text, cs[start])[1], chapter_label(text, cs[i - 1])[1]
                        both = first.startswith('Ch.') and last.startswith('Ch.')
                        runs.append(first if first == last else f"{first}–{last[3:] if both else last}")
                        start = i
                out_parts.append(f"{chapter_label(text, cs[0])[0]}: {', '.join(runs)}")
            out.setdefault(iid, {})[key] = ' · '.join(out_parts)
    return ({iid: {key: d.get(key, '') for key in DIFFICULTIES} for iid, d in out.items()},
            {iid: {key: d.get(key, []) for key in DIFFICULTIES} for iid, d in at.items()})


def stock(bargain):
    """The armory's and item shop's entries for one base: (IID, flag) pairs, the flag set on a one-off
    bargain (Serenes Forest's Bargains lists match)."""
    def entries(shop, b):
        out = []
        for table in (f'WSHOP_ITEMS_C{b}', f'ISHOP_ITEMS_C{b}'):
            rows = shop.get(table, [])
            out += [rows[i] for i in range(0, len(rows) - 1, 2) if isinstance(rows[i], str) and bool(rows[i + 1]) == bargain]
        return out
    return entries


def forge_bases(shop, b):
    """The base weapons the forge offers at one base: FSHOP_ITEMS_Cppnn is a grid of (weapon type,
    material, IID or 0) triples (MIK_SW, MDV_IRN -> IID_IRONSWORD)."""
    rows = shop.get(f'FSHOP_ITEMS_C{b}', [])
    return [rows[i + 2] for i in range(0, len(rows) - 2, 3) if isinstance(rows[i + 2], str)]


def forge_cards(text):
    """FSHOP_CARD_DATA: a count, then (name label, bonus word, odds word) for each card a Coin can draw.
    The bonus bytes are Mt, Hit, Crit and extra Coins; the odds word's top byte is the chance in %."""
    rows = read_shop('n')['FSHOP_CARD_DATA']
    out = []
    for i in range(rows[0]):
        label, bonus, odds = rows[1 + 3 * i: 4 + 3 * i]
        mt, hit, crit, coins = bonus.to_bytes(4, 'big')
        out.append({'name': text[label], 'mt': mt, 'hit': hit, 'crit': crit, 'coins': coins, 'chance': odds >> 24})
    return out


# The test and tutorial maps aren't part of the game.
REAL_MAP = re.compile(r'^(bmap0[1-4]|emap0[1-4])')
# Script calls that hand an item over: chests and villages (MindGetItem), gifts and rewards, dig spots.
GIVES = ('MindGetItem', 'UnitGetItemShowing', 'UnitGetItemShowingSub', 'UnitAddItem', 'GetRndTreasure', 'NetuzoWeapon')


# Units nothing can be stolen from: Ashera, whose Judge is hers alone.
STEAL_PROOF = {'PID_ASTARTE'}


def obtainable(shop, bargain, forge, sealed):
    """(every IID you can get, every IID a battle's units carry, every IID any placement file holds). You can get what's sold (shop, bargain, forge), handed over
    by a chapter script (treasure, villages, gifts), dropped by a foe ('/D' in its slot), brought by someone who joins your
    army (kit()), or stolen from a foe once disarmed. A weapon can't be stolen when it's flagged sealsteal (`sealed`: Rewarp,
    Elsleep) or locked to its unit ('/L' in its slot: Sephiran's Creiddylad). Only units the battle places count, not a
    cutscene's cast or a roster's preset gear."""
    import importlib.util
    fe9_cmb.FE9 = FE10
    spec = importlib.util.spec_from_file_location('maps', os.path.join(os.path.dirname(__file__), 'build-fe9-maps.py'))
    maps = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(maps)
    got = set(shop) | set(bargain) | set(forge) | set(kit())
    for name in os.listdir(os.path.join(FE10, 'Scripts')):
        if re.match(r'C0[1-4]', name):
            script = fe9_cmb.Script(name)
            for h in script.handlers():
                got |= {a for fn, args in maps.calls(script, h) if fn in GIVES for a in args if isinstance(a, str) and a.startswith('IID_')}
    # A foe's drops and what it can be disarmed of: only units the battle places (not a cutscene's cast, nor a roster's
    # preset gear: a unit of yours brings only what kit() counts).
    maps10 = maps_reader()
    # What the battle's units carry at all, and what any placement file holds (a cutscene's cast, a roster, a test map too).
    carried = set()
    anywhere = {item.partition('/')[0] for folder in os.listdir(os.path.join(FE10, 'zmap')) for diff in 'nhc'
                for _, _, items in read_dispos(folder, diff) for item in items}
    for code in story_codes():
        groups = battle_groups(maps, maps10, code)
        for diff in 'nhc':
            for group, pid, items in read_dispos(f'bmap{code}', diff):
                if ROSTER.match(group) or not ({group, re.sub(r'_[nhm]$', '', group)} & set(groups)):
                    continue
                for item in items:
                    base, _, mark = item.partition('/')
                    marks = mark.split('/')
                    carried.add(base)
                    stealable = 'L' not in marks and base not in sealed and pid not in STEAL_PROOF
                    if 'D' in marks or stealable:
                        got.add(base)
    # A foe-only weapon no unit the battle places carries is left out (main()): only a cutscene's cast holds it (the Slim
    # Lance), or no file does and the endgame bosses' AI makes it for an attack (Lekain's silence wave).
    return got, carried, anywhere


# What a chapter script hands over, as the player sees it (see build-fe9-items.py). Handler kind 14 is a base
# conversation; kinds 4 and 5 are chests, villages and random treasure. A chapter's opening can hand an item over
# quietly (UnitAddItem); anywhere else UnitAddItem fills a unit's own kit, which isn't a gift.
SHOWN = ('MindGetItem', 'UnitGetItemShowing', 'UnitGetItemShowingSub')
BASE_CONVERSATION = 14
MAP_EVENTS = (4, 5)


def story_codes():
    """The story's chapter codes in the order they're played: '0101' ... '0406', then the endgame's '0407a'-'0407e'."""
    return sorted(m.group(1) for f in os.listdir(os.path.join(FE10, 'zmap')) if (m := re.fullmatch(r'bmap(0[1-4]\d\d|0407[a-e])', f)))


def script_reader():
    """Path of Radiance's script reader (build-fe9-maps.py), pointed at Radiant Dawn's files."""
    import importlib.util
    fe9_cmb.FE9 = FE10
    spec = importlib.util.spec_from_file_location('maps', os.path.join(os.path.dirname(__file__), 'build-fe9-maps.py'))
    maps = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(maps)
    return maps


def maps_reader():
    """Radiant Dawn's maps generator (build-fe10-maps.py): its placement reader (each unit's side) and cutscene filter."""
    import importlib.util
    spec = importlib.util.spec_from_file_location('maps10', os.path.join(os.path.dirname(__file__), 'build-fe10-maps.py'))
    maps10 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(maps10)
    return maps10


def is_placement(fn):
    """A call that puts a group on the map (Dispos, InstantDisposRank, DisposContinueRank and the rest) or adds it to your army."""
    return fn.startswith(('Dispos', 'InstantDispos')) or fn in GROUP_JOINS


def battle_groups(maps, maps10, code):
    """{group name: placed before the battle (an opening, a base conversation)} for what the chapter's script places outside
    its cutscenes, by base name (without the difficulty's _n / _h). A cutscene's own cast (Part 1 Ch.1's Daein soldiers, the
    endgame's opening scene) isn't on the battle map."""
    path = os.path.join(FE10, 'Scripts', f'C{code}.cmb')
    if not os.path.exists(path):
        return {}
    script, out = fe9_cmb.Script(f'C{code}.cmb'), {}
    for h in script.handlers():
        if h['i'] in maps.callees(script):
            continue
        at_base = h['name'].startswith('Opening') or h['kind'] == BASE_CONVERSATION
        for fn, a in maps10.scenes_removed(maps.calls(script, h), f'bmap{code}'):
            if is_placement(fn) and a and isinstance(a[0], str):
                out[a[0]] = out.get(a[0], False) or at_base
    return out


def given():
    """({IID: [chapter codes]}, {IID: [...]}): what base conversations give (Jill's Brave Axe, Tarvos), and what the
    chapters' own scripts hand over outside the chests and villages (Ragnell, Amiti, the tomes Part 4 Ch.4's opening gives
    Tormod). A gift before the battle (a base conversation, an opening) is that chapter's; one at its end or from an event
    during it is the next chapter's. A handler another one calls is read through its caller."""
    maps = script_reader()
    codes = story_codes()
    base, gift = {}, {}
    for k, code in enumerate(codes):
        if not os.path.exists(os.path.join(FE10, 'Scripts', f'C{code}.cmb')):
            continue
        script = fe9_cmb.Script(f'C{code}.cmb')
        for h in script.handlers():
            if h['kind'] in MAP_EVENTS or h['i'] in maps.callees(script):
                continue
            into = base if h['kind'] == BASE_CONVERSATION else gift
            at = code if h['kind'] == BASE_CONVERSATION or h['name'].startswith('Opening') else codes[min(k + 1, len(codes) - 1)]
            for fn, args in maps.calls(script, h):
                for a in args if fn in SHOWN or (fn == 'UnitAddItem' and h['name'].startswith('Opening')) else ():
                    if isinstance(a, str) and a.startswith('IID_') and at not in into.setdefault(a, []):
                        into[a].append(at)
    return base, gift


# A chapter's own roster of your units: bmapPPCC_mikata_n / _h / _c and its lettered or numbered variants (a_mikata, mikata2).
# The opening's and the ending's scene casts (_op01_mikata_c, _ed01_mikata_c) only stage a scene.
ROSTER = re.compile(r'bmap\d{4}[a-e]?_(?:[a-e]_)?mikata\d?_[nhc]$')
# Calls that add a group's units to your army: a base conversation's recruits (Meg, Volug), Tormod's group.
GROUP_JOINS = ('JoinRank', 'Join', 'SallyAddByGroupRank')
# Your army is team 5 while a chapter is set up, and 0 is your side on the map (the other teams: fe10_cmb.team_moves).
ARMY = (0, 5)
# A scene's cast: the opening's, the ending's and an event's groups, and the cutscene maps' (emap).
SCENE_CAST = re.compile(r'_(op|ed|ev)\d*_|emap')


def kit():
    """{IID: [chapter codes]}: the gear each of your units brings, counted once, in the chapter it first joins your army, in
    story order. The chapter's own roster (ROSTER), a group a join call adds to your army (GROUP_JOINS: to team 5, or with -1,
    which keeps each record's own side, a unit of side 0: main.dol 0x8010c9c8), a group the battle places on your side, a unit
    an opening hands over, or one the startup script's team moves bring into your army in an opening (TEAM_..._OP,
    TeamTransferPID to team 5: Mordecai, Lethe and Lyre from team 9 in Part 3 Ch.4's) are yours from that chapter; one a talk or
    the chapter's end hands over (UnitTransferToForceByPID(pid, 0), or UnitTransferToForce on the unit UnitGetByPID looked up:
    Volke's talk in Part 4 Ch.5) or a team move at the end brings in (TEAM_..._ED: Fiona after Part 1 Ch.6) is yours from the
    next, the first base it's at, with what it carries in the chapter's battle (not a scene's cast). Later rosters only place a
    unit you already have, carrying what it carries. The endgame's five maps (bmap0407a-e) keep their letter."""
    KIT_WHO.clear()  # kit() runs twice (obtainable() too): filled afresh each time
    maps, maps10 = script_reader(), maps_reader()
    codes = story_codes()
    strikes = class_strikes()
    teams = fe10_cmb.team_moves(fe10_cmb.Script('startup.cmb'))
    first = {}  # PID -> (chapter code, items)
    for k, code in enumerate(codes):
        placed = [u for diff in 'nhc' for u in read_dispos(f'bmap{code}', diff)]
        side = {(g, u['pid']): u['side'] for diff in 'nhc' for g, us in maps10.dispos(f'bmap{code}', diff).items() for u in us}
        jid_of = {u['pid']: u['jid'] for diff in 'nhc' for us in maps10.dispos(f'bmap{code}', diff).values() for u in us}

        def own(pid, items):
            """A unit's items, and a laguz's own attack, which comes with its class (Lethe's Claw, Tibarn's Great Talon)."""
            return items + ([strikes[jid_of[pid]][0]] if jid_of.get(pid) in strikes else [])

        def gear(pid):
            """What a unit handed over carries: its placement in the chapter's battle, before a scene's cast's."""
            rows = sorted(((g, items) for g, p, items in placed if p == pid), key=lambda r: bool(SCENE_CAST.search(r[0] + '_')))
            return rows[0][1] if rows else []
        before = [(pid, items) for group, pid, items in placed if ROSTER.match(group)]
        during = []
        # A group the battle places on your side outside the rosters joins you (Lehran in Endgame (5)).
        for name, at_base in battle_groups(maps, maps10, code).items():
            for group, pid, items in placed:
                if not ROSTER.match(group) and (re.sub(r'_[nhm]$', '', group) == name or group == name) and side.get((group, pid)) == 0:
                    (before if at_base else during).append((pid, items))
        if os.path.exists(os.path.join(FE10, 'Scripts', f'C{code}.cmb')):
            script = fe9_cmb.Script(f'C{code}.cmb')
            hs = script.handlers()
            for h in hs:
                if h['i'] in maps.callees(script):
                    continue
                at_base = h['name'].startswith('Opening') or h['kind'] == BASE_CONVERSATION
                # Read with the maps' reader, which keeps what UnitGetByPID returns and the negated team (-1).
                cs = maps10.calls10(script, hs, h)
                for fn, a, _ in maps10.scenes_removed(cs, f'bmap{code}'):
                    if fn in GROUP_JOINS and a and isinstance(a[0], str):
                        # Into your army only: a join to team 5 adds the group whatever its sides (a base conversation's
                        # recruits); -1 keeps each record's own side (Skrimir's and Tibarn's in Part 3's Endgame are 10 and
                        # 9, the armies not being played); SallyAddByGroupRank adds the group's units of side 0 (Tormod's).
                        team = a[1] if len(a) > 1 else None
                        for group, pid, items in placed:
                            if (re.sub(r'_[nhm]$', '', group) == a[0] or group == a[0]) and (
                                    team == 5 or (team in (-1, None) and side.get((group, pid)) == 0)):
                                (before if at_base else during).append((pid, items))
                    elif fn == 'UnitTransferToForceByPID' and len(a) == 2 and a[1] == 0 and isinstance(a[0], str):
                        (before if at_base else during).append((a[0], gear(a[0])))
                # Moves into your army, cutscenes or not: a unit looked up by PID and handed over (Volke's talk calls the
                # handler that does UnitTransferToForce(UnitGetByPID('PID_VOLKE'), 0)), and the startup script's team moves
                # (TEAM_ functions, TeamTransferPID), at the chapter's start or, from an end handler, the next.
                for fn, a, _ in cs:
                    if fn == 'UnitTransferToForce' and len(a) == 2 and a[1] == 0 and isinstance(a[0], tuple) and a[0][0] == 'unit':
                        (before if at_base else during).append((a[0][1], gear(a[0][1])))
                    elif fn.startswith('TEAM_') or (fn == 'TeamTransferPID' and len(a) == 2 and isinstance(a[0], str)):
                        moves = teams.get(fn, []) if fn.startswith('TEAM_') else [(a[0], None, a[1])]
                        for pid, _, to in moves:
                            if pid and to in ARMY:
                                (during if h['kind'] == 1 else before).append((pid, gear(pid)))
        for pid, items in before:
            first.setdefault(pid, (code, own(pid, items)))
        for pid, items in during:
            first.setdefault(pid, (codes[min(k + 1, len(codes) - 1)], own(pid, items)))
    out = {}
    for pid, (code, items) in first.items():
        for item in items:
            iid = item.partition('/')[0]
            if code not in out.setdefault(iid, []):
                out[iid].append(code)
            KIT_WHO.setdefault(iid, []).append((code, pid))
    return out


KIT_WHO = {}  # IID -> [(chapter code, PID)]: who brings it, filled by kit()
_STRIKES = {}


def class_strikes():
    """{JID: (IID, name)}: each laguz class's own attack and the name it's listed under (build-fe10-maps.py's
    Game.strikes, so the weapon page and the map's gear agree)."""
    if not _STRIKES:
        _STRIKES.update(maps_reader().Game().strikes)
    return _STRIKES


def kit_chapter(text, code):
    """'0305' -> 'fe10-3-4'; the endgame's '0407c' -> 'fe10-4-endgame-3'."""
    return f'fe10-4-endgame-{ord(code[4]) - 96}' if len(code) == 5 else chapter_id(text, code)


# --- The Items tab (the user's calls, 2026-12-06; the audit reached Radiant Dawn 2026-12-09) ---
# Every item that isn't a weapon (record +12 'item'), by its record and the code where it was traced; otherwise its help text says
# what it does (marked so). Left out: the skill scrolls and the Satori Sign, which teaches the mastery skill (the Roster's skills), and
# the leftovers whose help text is the game's own placeholder ("IF THIS APPEARS IT'S A BUG"), which nothing gives.
ITEM_STATS = ['hp', 'str', 'mag', 'skl', 'spd', 'lck', 'def', 'res', 'mov', 'con']
STAT_WORDS = {'hp': 'max HP', 'str': 'Str', 'mag': 'Mag', 'skl': 'Skl', 'spd': 'Spd', 'lck': 'Lck', 'def': 'Def', 'res': 'Res',
              'mov': 'Mov', 'con': 'Con'}
SKILL_ITEM = 'An item that allows you to acquire the skill'
PLACEHOLDER = "IF THIS APPEARS IT'S A BUG"
ITEMS_LEFT_OUT = {'IID_SATORISIGN'}
# A script's gift that needs saying more of (the rule: who it goes to, and on what), by (IID, the chapter given() counts it from);
# None where it isn't yours. Endgame (4)'s ending gives Sanaki the Rudol Gem after UnitCheckLiveByPID('PID_SANAKI') (C0407d.cmb);
# Part 3 Endgame's Opening2 gives Skrimir a Laguz Stone while his army isn't yours (his group joins team 10), and he brings his
# own when he joins in Part 4.
GIFT_TEXT = {('IID_RUDOLGEM', '0407e'): 'Given to Sanaki by the story, if Sanaki is alive', ('IID_CHANGESTONE', '0315'): None}
# What the consumables heal (main.dol 0x801c8858: Herb 10, Vulnerary 20, Concoction 40, Elixir 120, more than any unit's HP).
HEALS = {'IID_HERB': 10, 'IID_VULNERARY': 20, 'IID_CONCOCTION': 40}
# What the rest do, by IID: (category, effect). Where the code was traced, its address; else the help text's words.
ITEM_EFFECTS = {
    'IID_ELIXIR': ('Consumable', 'Restores all HP: 120, more than any unit has (0x801c8858).'),
    'IID_OLIVI': ('Consumable', "Adds 15 to a laguz's transformation gauge (its help text)."),
    'IID_HOLYWATER': ('Consumable', "Raises its user's Res for a while (its help text)."),
    'IID_DETOXDRUG': ('Consumable', 'Cures poison (its help text).'),
    'IID_PANAX': ('Consumable', "Cures all of its user's conditions (its help text)."),
    'IID_JACKLIGHT': ('Consumable', 'Lights up an area of the fog for a while (its help text).'),
    'IID_SHINEBARRIER': ('Consumable', 'Puts up a magic barrier on one tile, which no one can pass (its help text).'),
    'IID_CHANGESTONE': ('Consumable', "Fills a laguz's transformation gauge, so it can transform; laguz only (its help text)."),
    'IID_CHANGESTONE1': ('Consumable', "Fills a laguz's transformation gauge, so it can transform; laguz only (its help text)."),
    'IID_HALFCHANGE': ('Consumable', "Fills a laguz's transformation gauge, so it can transform; laguz only (its help text)."),
    'IID_CHANGEGEM': ('Consumable', 'Keeps a laguz transformed for the whole battle; laguz only (its help text).'),
    'IID_MARTIALART': ('Stat booster', "Raises the rank of its user's equipped weapon by one grade; beorc only (its help text)."),
    'IID_MASTERPROOF': ('Promotion item', 'Promotes a beorc unit of Lv 10 or more in an unpromoted class (its help text).'),
    'IID_MASTERCROWN': ('Promotion item', 'Promotes a beorc unit of Lv 10 or more in a promoted class to its third tier (its help '
                                          'text).'),
    'IID_HOLYCROWN': ('Promotion item', 'Promotes Mist at Lv 10 or more in her promoted class; Mist only (its help text).'),
    'IID_TREASUREKEY': ('Key', 'Opens a chest (its help text).'),
    'IID_DOORKEY': ('Key', 'Opens a door (its help text).'),
    'IID_SILVERCARD': ('Held item', 'Makes everything at the shops half price, but earns no training points (its help text).'),
    'IID_COIN': ('Treasure', "Sold for its price, or spent at the base's forge, where each Coin draws a card that adds to the weapon "
                             'being forged (the forge on Weapons & forging lists the cards).'),
    'IID_RUDOLGEM': ('Held item', "While held, raises its holder's Def by 10 (its stat block)."),
}


def items(text, shop_at, bargain_at, base_at, gift_at):
    """[ChapterWeapon], {name: [ItemSource]}: the Items tab's items, and their base shop and bargain lines (by difficulty), base
    conversations' and scripts' gifts and recruits' gear."""
    g = GameData()
    people = {g.string(g.u32(o)): text.get(g.string(g.u32(o + 4))) for o in g.records('PID_', 'MPID_')}
    out, lines = [], {}
    diffs = {'normal': ['Easy', 'Normal'], 'hard': ['Hard']}
    names = {}
    for o in g.records('IID_', 'MIID_'):
        iid = g.string(g.u32(o))
        kind = g.string(g.u32(o + 12))
        name = text.get(g.string(g.u32(o + 4)))
        desc = ' '.join(text.get(g.string(g.u32(o + 8)) or '', '').split())
        if kind != 'item' or not name or iid in ITEMS_LEFT_OUT or desc.startswith(SKILL_ITEM):
            continue
        given_ = any(iid in d for d in (shop_at, bargain_at, base_at, gift_at, KIT_WHO))
        if desc.startswith(PLACEHOLDER) or name == 'dummy':
            assert not given_, iid  # a leftover nothing gives
            continue
        n_attr, n_target, has_stats = g.d[o + 0x35], g.d[o + 0x36], g.d[o + 0x37]
        flags = [g.string(g.u32(o + 0x38 + 4 * i)) for i in range(n_attr)]
        p = o + 0x38 + 4 * n_attr + 4 * n_target
        block = g.d[p:p + 10] if has_stats & 1 else bytes(10)
        stats = {k: (block[i] - 256 if block[i] > 127 else block[i]) for i, k in enumerate(ITEM_STATS) if block[i]}
        price, = struct.unpack_from('>H', g.d, o + 0x26)
        uses = g.d[o + 0x2c]
        if stats and iid not in ITEM_EFFECTS:
            # A stat booster (the item's stat block, +0x22 in memory): HP to Res are added for good and held at the class's caps
            # (0x801282f0, then 0x80127dec), and it can't be used when it would raise none of them (0x801c7110); Mov and Con go to
            # the unit's own bonuses (+0x116, +0x115: 0x80128374), Mov held at 20 in all (0x80123780, 0x801c7404).
            category = 'Stat booster'
            (k, v), = stats.items()
            cap = {'mov': ', up to 20 Mov in all', 'con': ''}.get(k, ", up to the class's cap")
            effect = f'Raises {STAT_WORDS[k]} by {v} for good{cap} (0x801282f0, 0x80128374).'
            stats = {}
        elif iid in HEALS:
            category, effect = 'Consumable', f'Restores {HEALS[iid]} HP (0x801c8858).'
        elif iid in ITEM_EFFECTS:
            category, effect = ITEM_EFFECTS[iid]
            if iid != 'IID_RUDOLGEM':
                stats = {}
        elif 'gemstone' in desc:
            category, effect = 'Treasure', 'Has no use but its price.'
        else:
            raise AssertionError(f'{iid} ({name}) has no effect read')
        if name in names:
            # Two items the game names alike (the Laguz Stone of 3 uses and of 1): the second says its uses.
            name = f'{name} ({uses} use{"s" if uses != 1 else ""})'
        names[name] = iid
        rules = [RULES[f] for f in flags if f in ('valuable', 'sealsteal')]
        out.append({
            'id': iid[4:].lower(), 'name': name, 'category': category, 'rank': '', 'range': '',
            'uses': None if 'infinity' in flags or category == 'Held item' else uses,
            'worth': None if 'valuable' in flags else price * (uses or 1) or None, 'effect': effect,
            'rules': rules, **({'stats': stats} if stats else {}),
        })
        own = lines.setdefault(name, [])
        for at, kind_, text_, extra in ((shop_at, 'shop', "Sold at the base's shop", {}),
                                        (bargain_at, 'shop', "A bargain at the base's shop (limited stock, one to buy)",
                                         {'limited': 1})):
            for key, codes in at.get(iid, {}).items():
                for c in codes:
                    other = [d for d in at[iid] if d != key and c in at[iid][d]]
                    line = {'mapId': kit_chapter(text, c), 'kind': kind_, 'text': text_, **extra}
                    if not other:
                        line['difficulties'] = diffs[key]
                    if line not in own and {**line, 'difficulties': diffs[key]} not in own:
                        own.append(line)
        for c in base_at.get(iid, []):
            own.append({'mapId': kit_chapter(text, c), 'kind': 'gift', 'text': 'Given in a base conversation'})
        for c in gift_at.get(iid, []):
            words = GIFT_TEXT.get((iid, c), 'Given by the story')
            if words:
                own.append({'mapId': kit_chapter(text, c), 'kind': 'gift', 'text': words})
        for c, pid in sorted(KIT_WHO.get(iid, [])):
            own.append({'mapId': kit_chapter(text, c), 'kind': 'kit', 'text': f'Carried by {people.get(pid) or pid} on joining'})
        if not own:
            del lines[name]
    return out, lines


def main():
    g = GameData()
    text = read_text()
    shop, shop_at = availability(text, stock(False))
    bargain, bargain_at = availability(text, stock(True))
    forge, forge_at = availability(text, forge_bases)
    # Only what you can get: not the map's own ballistae, nor a foe's weapon locked to it (Rewarp).
    sealed = set()
    for o in g.records('IID_', 'MIID_'):
        n_attr = g.d[o + 0x35]
        if 'sealsteal' in (g.string(g.u32(o + 0x38 + 4 * i)) for i in range(n_attr)):
            sealed.add(g.string(g.u32(o)))
    got, carried, anywhere = obtainable(shop, bargain, forge, sealed)
    base_at, gift_at = given()
    kit_at = kit()
    # The laguz classes' own attacks, and the higher forms of each (one name, a higher rank: IID_NAIL1, 2 and 3), which are
    # listed with the class's own rather than on their own.
    strike_names = dict(class_strikes().values())
    forms = {}
    for o in g.records('IID_', 'MIID_'):
        m_ = re.fullmatch(r'(IID_\w+?)(\d)', g.string(g.u32(o)))
        if m_ and g.string(g.u32(o + 12)) == 'blow':
            mt, hit, crit = g.d[o + 0x28], g.d[o + 0x29], g.d[o + 0x2a]
            forms.setdefault(m_.group(1), {})[int(m_.group(2))] = (RANK.get(g.string(g.u32(o + 20))), mt, hit, crit)
    # Names the game gives a weapon and an item both ('Torch': the staff and the item that lights fog): the weapon's gets its kind
    # added, as Path of Radiance's does, so the item's drops and buried spot can't land on the staff (the audit, 2026-12-05).
    item_names = {text.get(g.string(g.u32(o + 4))) for o in g.records('IID_', 'MIID_') if g.string(g.u32(o + 12)) == 'item'}
    weapons = []
    for o in g.records('IID_', 'MIID_'):
        iid = g.string(g.u32(o))
        name = text.get(g.string(g.u32(o + 4)))
        kind = g.string(g.u32(o + 12))
        category = CATEGORY.get(kind)
        if category and category != 'Strike' and name in item_names:
            name = f'{name} ({category.lower()})'
        if not name or name == 'dummy' or not category or LEFT_OUT.search(iid):
            continue
        of_class = category == 'Strike' and iid in strike_names
        if of_class:
            name = strike_names[iid]
        foe_only = iid not in got
        if foe_only and not of_class and iid not in carried:
            # No unit the battle places has it in its slots: a strike's higher form (listed with the class's own), Vortex,
            # what only a cutscene's cast holds (codes-only: the Slim Lance), and the attacks the endgame bosses' AI makes on
            # the spot from an IID (main.dol 0x80049fb0-0x8004a380: Ashera's map-wide attacks and silence and paralysis
            # waves, Sephiran's and Dheginsea's map-wide attacks, Lekain's silence wave), which the game names Judge.
            continue
        r = g.d[o:o + 0x38]
        rank = g.string(g.u32(o + 20)) if g.u32(o + 20) else ''
        price, = struct.unpack_from('>H', r, 0x26)
        mt, hit, crit, wt, uses, wex, rmin, rmax = r[0x28:0x30]
        n_attr, n_target, has_stats = r[0x35], r[0x36], r[0x37]
        p = o + 0x38
        flags = [g.string(g.u32(p + 4 * i)) for i in range(n_attr)]
        if foe_only and 'longfar' in flags:
            continue  # the maps' fixed siege machines (ballistae, the onager, Ashera's Judge) aren't weapons anyone carries
        p += 4 * n_attr
        targets = [g.string(g.u32(p + 4 * i)) for i in range(n_target)]
        p += 4 * n_target
        # Stat bonuses while equipped, a staff's too (the audit, 2026-12-05).
        block = g.d[p:p + 12] if has_stats & 1 else bytes(12)
        owner = next((OWNERS[f] for f in flags if f in OWNERS), None)
        rules = ([f'{owner} only'] if owner else []) + [RULES[f] for f in flags if f in RULES]
        if 'expandrange' in flags:
            # Only Marksmen have SID_EXPANDRANGEO_1: one tile further with a bow that has this flag. Longbows
            # and crossbows don't, so theirs stays as it is.
            rules.append(f'A Marksman can fire it at {rmin}-{rmax + 1} range')
        if category == 'Card':
            rules = CARD_RULES + rules
        if category == 'Crossbow':
            # main.dol 0x8002f430: a crossbow's attack skips the wielder's Str; SID_EQBALLISTA (Warriors,
            # Reavers, Snipers, Marksmen) is what lets a class use one.
            rules = ['Warriors, Reavers, Snipers and Marksmen only, no weapon rank needed',
                     "Damage is its Mt alone: the wielder's Str isn't added"] + rules
        if category == 'Staff':
            # A staff's rule is what it does, in the game's own words ("Restores HP to an adjacent ally").
            what = ' '.join(text.get(g.string(g.u32(o + 8)) or '', '').split())
            rules += [what] if what else []
            if 'healing' in flags:
                rules.append(f'While equipped, heals its holder {STAFF_HEALS[iid]} HP at the start of each turn')
            rules += [STAFF_CURES[f] for f in flags if f in STAFF_CURES]
            if iid == TORCH_STAFF:
                rules.append("While equipped, adds 2 to its holder's vision")
        # Mastery skills (MASTERY): never with a crossbow, a staff or a siege tome; at 2 range with any other weapon that reaches it
        # and isn't a bow or a tome.
        if category in ('Crossbow', 'Staff') or 'longfar' in flags:
            rules.append(f"The wielder's mastery skills ({MASTERY}) never activate")
        elif category not in TOMES and category not in ('Bow', 'Card') and rmax >= 2:
            rules.append(f"At 2 range the wielder's mastery skills ({MASTERY}) can't activate")
        if of_class:
            # The class's own (JobData +0x1c), not an item in a unit's slots; its higher forms share its name.
            family, tier = re.fullmatch(r'(IID_\w+?)(\d)', iid).groups()
            rules = ["A laguz's own attack, which comes with its class: it isn't one of the unit's items"] + [
                f"Rank {r_} form: Mt {m_}, Hit {h_}" + (f', Crit {c_}' if c_ else '')
                for t_, (r_, m_, h_, c_) in sorted(forms[family].items()) if t_ > int(tier)] + rules
        w = {
            'id': iid[4:].lower(),
            'name': name,
            'category': category,
            # 'N' is no rank needed: someone's own weapon, or a crossbow.
            'rank': RANK.get(rank) or ('Prf' if owner else '—'),
            'mt': mt, 'hit': hit, 'crit': crit, 'wt': wt,
            # A staff whose range reaches 255 goes from 1 to half the wielder's Mag.
            'range': f'{rmin}' if rmin == rmax else f"{rmin}-{'Mag/2' if rmax == 255 else rmax}",
            'uses': None if 'infinity' in flags else uses,
            # No strike can be sold (a laguz's own isn't an item; Ashera's Judge is valuable), and theirs share one
            # placeholder price and uses (10 and 46): no price.
            'worth': 0 if category == 'Strike' else price * uses,
            'wex': wex,
            'stats': {k: (block[i] - 256 if block[i] > 127 else block[i]) for i, k in enumerate(STATS) if block[i]},
            'effective': [TARGETS[t] for t in targets if t in TARGETS],
            'rules': rules,
            'flags': flags,
        }
        if of_class:
            w['ofClass'] = True  # every unit of the class has it
        kind2 = g.string(g.u32(o + 16)) or ''
        if kind2 in MAGIC and kind not in MAGIC:
            # A weapon that isn't a tome but deals magic damage and counts as that magic in the triangle (main.dol 0x8002a994
            # reads the second type too): the white dragons' Breath, Ashera's Judge (light).
            w['magic'] = MAGIC[kind2]
        if foe_only:
            # Nothing gives it to the player: a foe's own weapon. The app lists it, marked as not available.
            w['foeOnly'] = True
        if iid in shop:
            w['shop'] = shop[iid]
            w['shopAt'] = {k: [chapter_id(text, c) for c in v] for k, v in shop_at[iid].items()}
        if iid in bargain:
            w['bargain'] = bargain[iid]
            w['bargainAt'] = {k: [chapter_id(text, c) for c in v] for k, v in bargain_at[iid].items()}
        if iid in forge:
            # Which bases' forge offers it as a base weapon, by difficulty.
            w['forge'] = forge[iid]
            w['forgeAt'] = {k: [chapter_id(text, c) for c in v] for k, v in forge_at[iid].items()}
        # What the spoiler block lists in a chapter, besides the base's stock: a base conversation's gift, a script's gift.
        if iid in base_at:
            w['baseAt'] = [chapter_id(text, c) for c in base_at[iid]]
        if iid in gift_at:
            w['giftAt'] = [chapter_id(text, c) for c in gift_at[iid]]
        if iid in kit_at:
            w['kitAt'] = [kit_chapter(text, c) for c in sorted(kit_at[iid])]
        weapons.append(w)

    order = ['Sword', 'Lance', 'Axe', 'Bow', 'Crossbow', 'Knife', 'Fire', 'Thunder', 'Wind', 'Light', 'Dark', 'Staff', 'Card',
             'Strike']
    weapons.sort(key=lambda w: order.index(w['category']))
    lines = [
        "import type { TelliusWeapon } from '../fe9/types'",
        '',
        '/*',
        " * GENERATED by scripts/build-fe10-items.py from Radiant Dawn's own item table, text and shop files.",
        ' * Do not edit by hand.',
        ' */',
        'export const FE10_WEAPONS: TelliusWeapon[] = [',
    ]
    for w in weapons:
        lines.append('  ' + json.dumps(w, ensure_ascii=False) + ',')
    lines.append(']')
    lines += ['', "/** What a Coin can add to a forged weapon: the card drawn, its bonus and its chance in %. */",
              'export const FE10_FORGE_CARDS = ' + json.dumps(forge_cards(text), ensure_ascii=False)]
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    open(OUT, 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
    print('wrote', OUT, len(weapons), 'weapons')

    item_list, item_lines = items(text, shop_at, bargain_at, base_at, gift_at)
    item_file = [
        "import type { ChapterWeapon, ItemSource } from '../../components/ChapterWeapons'",
        '',
        '/*',
        " * GENERATED by scripts/build-fe10-items.py from Radiant Dawn's own item table, shops and scripts. Do not edit by hand.",
        " * The Items tab: every item that isn't a weapon; its lines from the base shops and bargains, gifts and recruits' gear (the",
        " * maps' chests, villages and drops are added from the map data: src/data/fe10/fe10ItemList.ts).",
        ' */',
        'export const FE10_ITEMS: ChapterWeapon[] = [',
        *[f'  {json.dumps(w, ensure_ascii=False)},' for w in item_list],
        ']',
        '',
        'export const FE10_ITEM_LINES: Record<string, ItemSource[]> = {',
        *[f'  {json.dumps(k, ensure_ascii=False)}: {json.dumps(v, ensure_ascii=False)},' for k, v in item_lines.items()],
        '}',
    ]
    open(ITEMS_OUT, 'w', encoding='utf-8', newline='\n').write('\n'.join(item_file) + '\n')
    print('wrote', ITEMS_OUT, len(item_list), 'items')


if __name__ == '__main__':
    main()
