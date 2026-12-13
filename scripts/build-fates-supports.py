"""
Builds src/data/supports/fatesSupports.ts: what each Fates character gives the unit they support.

- Tag Team (fighting next to them): Hit / Avoid / Crit / Dodge per support level.
- Pair Up (paired with them): stats per support level, plus their class's pair-up stats.

Read from GameData.bin (the second audit, 2026-12-13, found them there): a person record (0x98 bytes from its PID pointer) points to
its Tag Team table at +0x14 (5 levels, No support to S, of Hit, Crit, Avoid and Dodge) and its Pair Up table at +0x18 (5 levels of
HP to Res, the No-support level empty); a class record's +0x34 holds its pair-up stats (Mov, then Str to Res). The 47 adults with
tables of their own are the people whose Tag Team table isn't the default one every child, the Avatar's chapter records and the
bosses share (PID_無し's: Hit +10 at No support only). The Avatar's 56 boon and bane tables aren't stored: the program builds them
(not traced), so those alone still come from Serenes Forest's support bonus and pair-up pages (needs a network connection). Run:
    python scripts/build-fates-supports.py
"""
import html
import json
import os
import re
import struct
import sys
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fates_lz import decompress  # noqa: E402
from fates_maps import RAW, text_for  # noqa: E402

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
OUT = os.path.join(ROOT, 'src', 'data', 'supports', 'fatesSupports.ts')
SITE = 'https://serenesforest.net/fire-emblem-fates/'
TAG_PAGES = ['hoshidan-characters', 'nohrian-characters', 'revelation', 'other-characters']
PAIR_PAGES = ['hoshidan-characters', 'nohrian-characters', 'other-characters']
CLASS_PAGES = ['hoshidan-classes', 'nohrian-classes', 'other-classes']
COMBAT = {'Hit rate': 'hit', 'Hit': 'hit', 'Avoid': 'avoid', 'Critical': 'crit', 'Dodge': 'dodge'}
STATS = {'Str': 'str', 'Mag': 'mag', 'Skl': 'skl', 'Spd': 'spd', 'Lck': 'lck', 'Def': 'def', 'Res': 'res', 'Mov': 'mov'}
BANES = ['Sickly', 'Weak', 'Dull', 'Clumsy', 'Slow', 'Unlucky', 'Fragile', 'Excitable']
BOONS = ['Robust', 'Strong', 'Clever', 'Deft', 'Quick', 'Lucky', 'Sturdy', 'Calm']
# Tag Team tables for the Avatar come in four bane groups, rows in four boon groups.
TAG_BANE_GROUPS = [['Sickly', 'Clumsy'], ['Weak', 'Dull'], ['Slow', 'Fragile'], ['Unlucky', 'Excitable']]
TAG_BOON_GROUPS = [['Robust', 'Deft'], ['Strong', 'Clever'], ['Quick', 'Sturdy'], ['Lucky', 'Calm']]


def fetch(path):
    req = urllib.request.Request(SITE + path + '/', headers={'User-Agent': 'Mozilla/5.0'})
    return urllib.request.urlopen(req, timeout=30).read().decode('utf-8', 'replace')


def tables(page):
    out = []
    for tb in re.findall(r'<table.*?</table>', page, re.S):
        rows = [[html.unescape(re.sub(r'<[^>]+>', '', c)).strip() for c in re.findall(r'<t[dh][^>]*>(.*?)</t[dh]>', r, re.S)]
                for r in re.findall(r'<tr.*?</tr>', tb, re.S)]
        if rows and rows[0] and rows[0][0] != 'Navigation' and rows[0][0] != 'Page':
            out.append(rows)
    return out


def bonus(cell, names):
    """'Hit rate +5, Critical +3' -> {'hit': 5, 'crit': 3}; '–' -> {}."""
    out = {}
    for name, n in re.findall(r'([A-Za-z ]+?)\s*\+(\d+)', cell):
        key = names.get(name.strip())
        if key:
            out[key] = out.get(key, 0) + int(n)
    return out


def names_in(cell):
    # Serenes' Revelation table runs two names together ("Oboro Hinata"); split them back.
    cell = cell.replace('Oboro Hinata', 'Oboro, Hinata')
    return [n.strip() for n in re.split(r',|\n', cell) if n.strip()]


# The classes a partner can be in, as the game names them (the Supports tab's class picker): the classes of the player's units and
# the DLC's, those two genders share under two names joined ('Monk, Shrine Maiden'), their pair-up stats checked equal.
CLASS_NAMES = [
    'Hoshido Noble', 'Samurai', 'Swordmaster', 'Master of Arms', 'Oni Savage', 'Oni Chieftain', 'Blacksmith', 'Spear Fighter',
    'Spear Master', 'Basara', 'Diviner', 'Onmyoji', 'Monk, Shrine Maiden', 'Great Master', 'Priestess', 'Sky Knight',
    'Falcon Knight', 'Kinshi Knight', 'Archer', 'Sniper', 'Ninja', 'Master Ninja', 'Mechanist', 'Apothecary', 'Merchant', 'Kitsune',
    'Nine-Tails', 'Songstress', 'Villager', 'Nohr Prince(ss)', 'Nohr Noble', 'Cavalier', 'Paladin', 'Great Knight', 'Knight',
    'General', 'Fighter', 'Berserker', 'Mercenary', 'Hero', 'Bow Knight', 'Outlaw', 'Adventurer', 'Wyvern Rider', 'Wyvern Lord',
    'Malig Knight', 'Dark Mage', 'Sorcerer', 'Dark Knight', 'Troubadour', 'Strategist', 'Maid, Butler', 'Wolfskin', 'Wolfssegner',
    'Dread Fighter', 'Dark Falcon', 'Ballistician', 'Witch', 'Lodestar', 'Vanguard', 'Great Lord', 'Grandmaster',
]
# 'Nohr Prince(ss)': the game's two names for the one class.
CLASS_ALIASES = {'Nohr Prince(ss)': ['Nohr Prince', 'Nohr Princess']}
B = 0x20  # GameData.bin's pointers count from its header's end
PERSON = 0x98
STAT_ORDER = ['hp', 'str', 'mag', 'skl', 'spd', 'lck', 'def', 'res']


def _s(d, ptr):
    if not 0 < ptr < len(d) - B:
        return ''
    try:
        return d[B + ptr:d.find(b'\0', B + ptr)].decode('shift_jis')
    except UnicodeDecodeError:
        return ''


def game_tables():
    """From GameData.bin: ({name: Tag Team levels}, {name: Pair Up levels C-S}, {class: pair-up stats})."""
    text = text_for()
    jobs = sorted(os.path.join(dp, f) for dp, _, fs in os.walk(os.path.join(RAW, 'dlc')) for f in fs
                  if os.path.basename(dp) == 'Job' and f.endswith('.bin.lz'))
    d = decompress(open(os.path.join(RAW, 'GameData.bin.lz'), 'rb').read())
    u32 = lambda o: struct.unpack_from('<I', d, o)[0]  # noqa: E731
    sg = lambda b: b - 256 if b > 127 else b  # noqa: E731
    o = next(o for o in range(B, len(d) - 4, 4) if _s(d, u32(o)).startswith('PID_'))
    people = []
    while _s(d, u32(o)).startswith('PID_'):
        people.append(o)
        o += PERSON
    default = next(u32(o + 0x14) for o in people if _s(d, u32(o)) == 'PID_無し')
    tag, pair = {}, {}
    for o in people:
        pid = _s(d, u32(o))
        # A person's own record (not a chapter's copy, a prisoner's, a castle bond unit's or the Avatar's) with a table of its own.
        if re.match(r'PID_([A-Z]\d{3}_|捕獲|絆|プレイヤー)', pid) or u32(o + 0x14) == default:
            continue
        name = text[_s(d, u32(o + 0x0c))]
        tt, pt = B + u32(o + 0x14), B + u32(o + 0x18)
        tag[name] = [{k: sg(d[tt + 4 * lv + i]) for i, k in enumerate(['hit', 'crit', 'avoid', 'dodge']) if d[tt + 4 * lv + i]}
                     for lv in range(5)]
        pair[name] = [{k: sg(d[pt + 8 * lv + i]) for i, k in enumerate(STAT_ORDER) if d[pt + 8 * lv + i]} for lv in range(1, 5)]
        assert not any(d[pt:pt + 8]), (name, 'pair up at No support')
    # Classes: a JID record with its name (MJID) 8 bytes on, its pair-up stats at +0x34; the DLC's classes in their packs' Job files.
    by_name = {}
    for dd in [d] + [decompress(open(p, 'rb').read()) for p in jobs]:
        for o in range(B, len(dd) - 0x40, 4):
            jid = _s(dd, struct.unpack_from('<I', dd, o)[0])
            mjid = _s(dd, struct.unpack_from('<I', dd, o + 8)[0]) if jid.startswith('JID_') else ''
            if mjid.startswith('MJID_') and mjid in text:
                stats = {k: sg(b) for k, b in zip(['mov'] + STAT_ORDER[1:], dd[o + 0x34:o + 0x3c]) if b}
                by_name.setdefault(text[mjid], []).append(stats)
    classes = {}
    for c in CLASS_NAMES:
        found = [x for n in CLASS_ALIASES.get(c, c.split(', ')) for x in by_name.get(n, [])]
        assert found and all(x == found[0] for x in found), (c, found)
        classes[c] = found[0]
    return tag, pair, classes


def main():
    tag, pair, classes = game_tables()
    tag_avatar = {}
    for p in TAG_PAGES[:1]:
        ts = tables(fetch(p + '/supports/support-bonus'))
        if p == 'hoshidan-characters':
            boon_tables = [t for t in ts if t[0][0] == 'Boon']
            for gi, t in enumerate(boon_tables):
                for row in t[1:]:
                    gj = next(i for i, g in enumerate(TAG_BOON_GROUPS) if row[0].startswith(g[0]))
                    for bane in TAG_BANE_GROUPS[gi]:
                        for boon in TAG_BOON_GROUPS[gj]:
                            tag_avatar.setdefault(boon, {})[bane] = [bonus(c, COMBAT) for c in row[1:6]]
    pair_avatar = {}
    for p in PAIR_PAGES[:1]:
        ts = tables(fetch(p + '/pair-up-stats'))
        for t in ts:
            if t[0][0] == 'Boon':
                dash = next(r[0] for r in t[1:] if r[1] in ('–', '-'))
                bane = BANES[BOONS.index(dash.split()[0])]
                for row in t[1:]:
                    if row[1] in ('–', '-'):
                        continue
                    pair_avatar.setdefault(row[0].split()[0], {})[bane] = [bonus(c, STATS) for c in row[1:5]]

    def ts_obj(d):
        return '{ ' + ', '.join(f'{k}: {v}' for k, v in d.items()) + ' }' if d else '{}'

    lines = [
        "import type { CombatBonus, StatBonus } from './types'",
        '',
        '/*',
        " * GENERATED by scripts/build-fates-supports.py from GameData.bin's person and class records (the Avatar's boon and bane",
        " * tables from Serenes Forest's support bonus and pair-up pages: the program builds them). Do not edit by hand.",
        ' *',
        ' * Each level lists only what that level adds; the totals are cumulative (S = No + C + B + A + S).',
        ' */',
        '',
        '/** Fighting next to this unit (Tag Team): No support, C, B, A, S. */',
        'export const FATES_TAG_TEAM: Record<string, CombatBonus[]> = {',
    ]
    for n, levels in sorted(tag.items()):
        lines.append(f'  {json.dumps(n)}: [' + ', '.join(ts_obj(x) for x in levels) + '],')
    lines += ['}', '', "/** The Avatar's Tag Team bonuses, by boon then bane. */",
              'export const FATES_TAG_TEAM_AVATAR: Record<string, Record<string, CombatBonus[]>> = {']
    for boon, by in tag_avatar.items():
        lines.append(f'  {boon}: {{ ' + ', '.join(f'{bane}: [' + ', '.join(ts_obj(x) for x in lv) + ']' for bane, lv in by.items()) + ' },')
    lines += ['}', '', '/** Paired up with this unit: the stats each support level adds (C, B, A, S), on top of their class. */',
              'export const FATES_PAIR_UP: Record<string, StatBonus[]> = {']
    for n, levels in sorted(pair.items()):
        lines.append(f'  {json.dumps(n)}: [' + ', '.join(ts_obj(x) for x in levels) + '],')
    lines += ['}', '', "/** The Avatar's Pair Up stats per support level, by boon then bane. */",
              'export const FATES_PAIR_UP_AVATAR: Record<string, Record<string, StatBonus[]>> = {']
    for boon, by in pair_avatar.items():
        lines.append(f'  {boon}: {{ ' + ', '.join(f'{bane}: [' + ', '.join(ts_obj(x) for x in lv) + ']' for bane, lv in by.items()) + ' },')
    lines += ['}', '', "/** Each class's Pair Up stats: what the partner's class adds to the lead. */",
              'export const FATES_CLASS_PAIR_UP: Record<string, StatBonus> = {']
    for c, d in classes.items():
        lines.append(f'  {json.dumps(c)}: {ts_obj(d)},')
    lines.append('}')
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    open(OUT, 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
    print('wrote', OUT, len(tag), 'tag team,', len(pair), 'pair up,', len(classes), 'classes,',
          len(tag_avatar), 'boons for the Avatar')


if __name__ == '__main__':
    main()
