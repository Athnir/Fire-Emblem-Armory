"""
Shadow Dragon's weapons, tomes, staves and dragonstones, from the game's own item table (data/database's Item, `scripts/fe11_data.py`)
and its English text: writes src/data/fe11/fe11Weapons.ts.

Read in the game's code (`data-raw/fe11/README.md`): an effective weapon adds its Mt twice more (x3, overlay 00 at 0x21c7954; an
Iote's Shield the defender carries cancels what it covers); a magic weapon's attack uses Magic (0x2038348) and is fought against
Resistance (overlay 00 0x21c6cd8); who may use an item is the equip check's (arm9 0x203c834, `locks`); a devil weapon turns on its
wielder when a 0-99 roll is under 21 - Lck / 2 (overlay 00 0x21c9430); an item with +0x27 0x08 never wears out (arm9 0x203e09c); a
healing staff heals its HP plus half the user's Magic (arm9 0x2038e3c). Names are the game's own, abbreviations included ('Silv.
Sword'). The ballistae are items a Ballistician carries (the equip check lets only a class with the ballistician bit use one), so
they're listed. Left out: the unarmed slot and anything that isn't a weapon, tome, staff, dragonstone or ballista. Which of these the
player can get is decided by their sources (scripts/build-fe11-maps.py).

    python scripts/build-fe11-items.py
"""
import json
import os
import re
import struct

import fe11_data as D
from fe13_bin import Bin

OUT = os.path.join(os.path.dirname(__file__), '..', 'src', 'data', 'fe11', 'fe11Weapons.ts')
ITEMS_OUT = os.path.join(os.path.dirname(__file__), '..', 'src', 'data', 'fe11', 'fe11Items.ts')
LISTED = {'Sword', 'Lance', 'Axe', 'Bow', 'Tome', 'Staff', 'Stone', 'Ballista'}
BRAVE, MAGIC, USABLE, HEALS, DEVIL, SIEGE = 0x02, 0x04, 0x01, 0x20, 0x40, 0x08
IMHULLU_SHIELD, STARLIGHT, NO_MAGIC = 0x04, 0x08, 0x10
# The class a dragonstone's user fights as (arm9 0x2038fe4, by the stone's subtype: the JIDs at 0x20d4914 on), called as a battle is
# set up (overlay 00 0x21c82dc): its kinds are what effectiveness checks.
STONE_CLASS = {11: 'JID_FIREDRAGON', 12: 'JID_EARTHDRAGON', 13: 'JID_MAGICDRAGON', 14: 'JID_GODDESSDRAGON_F'}


def online_shop():
    """The IIDs the online shop can sell (overlay 03's onlineshop::OnlineShop and GoodsDownload: every item it names). It took
    Nintendo Wi-Fi Connection, now closed, so it's no source (the user's call, 2026-12-05); an item it sold says so."""
    ov = open(os.path.join(D.ROM, 'overlay', '03_021e3560.bin'), 'rb').read()
    return set(m.group().decode() for m in re.finditer(rb'IID_[A-Z0-9_]+', ov))


ONLINE = online_shop()
ONLINE_RULE = "Also sold at the online shop, over Nintendo Wi-Fi Connection (closed): not counted here"


def slug(name):
    return re.sub(r'[^a-z0-9]+', '-', name.lower().replace("'", '')).strip('-')


def targets(raw):
    """The +0x2c bits as the weapon page's targets. Dragons are split: 0x01 is every dragon but Medeus (the Earth Dragon, whose
    class has 0x02 instead), so Wyrmslayer and Dragonpike miss him and Falchion (0x03) doesn't."""
    bits = raw[0x2c]
    out = []
    if bits & 0x03 == 0x03:
        out.append('fe11-dragons-all')
    elif bits & 0x01:
        out.append('fe11-dragons')
    for bit, t in ((0x04, 'armour'), (0x08, 'fe11-ballistician'), (0x10, 'horseback'), (0x20, 'flying'), (0x40, 'manakete')):
        if bits & bit:
            out.append(t)
    return out


# The equip check (arm9 0x203c834) reads the item's +0x2a lock bits against the unit's attributes (arm9 0x203c810: the person's +0x24,
# the class's +0x38 and the placement's +0x0c, or'd): each of these bits asks for one attribute; 0x0200 asks for the class's archer
# kind (+0x36 0x80); 0x0400 turns away a woman (attribute 0x01) and 0x0800 asks for one. 0x0001 and 0x0002 let Linde (attribute
# 0x100) and Merric (0x80) use the item from rank E, whatever rank it needs.
NEEDS = {0x0004: 0x02, 0x0008: 0x04, 0x0010: 0x08, 0x0020: 0x20, 0x0040: 0x40, 0x0080: 0x10, 0x0100: 0x200}
FROM_E = {0x0001: 0x100, 0x0002: 0x80}
ARCHER, WOMEN, NO_WOMEN = 0x0200, 0x0800, 0x0400


def and_list(names):
    return names[0] if len(names) == 1 else ', '.join(names[:-1]) + ' and ' + names[-1]


def placement_attrs():
    """{PID: the attributes its placements give it} (the placement records' +0x0c: 0x02 on every one of Marth's)."""
    out = {}
    P = D.persons()
    for f in sorted(os.listdir(os.path.join(D.ROM, 'dispos'))):
        b = Bin(open(os.path.join(D.ROM, 'dispos', f), 'rb').read())
        o = 0
        while True:
            n, rec, cnt = struct.unpack_from('<3I', b.d, 0x20 + o)
            if not n and not rec:
                break
            for k in range(cnt):
                r = b.d[0x20 + rec + k * 80:0x20 + rec + k * 80 + 80]
                v = struct.unpack_from('<I', r, 0x0c)[0]
                if v:
                    pid = P[struct.unpack_from('<H', r, 0)[0]]['pid']
                    out[pid] = out.get(pid, 0) | v
            o += 12
    return out


PLACED = placement_attrs()


def who_has(attr):
    """The named people with an attribute, from their records or their placements."""
    return list(dict.fromkeys(p['name'] for p in D.persons() if p['named'] and p['pid'] and not p['pid'].endswith('_FALSE')
                              and (p['attrs'] | PLACED.get(p['pid'], 0)) & attr))


def locks(it):
    """Who may use the item, in words, from its lock bits."""
    bits = struct.unpack_from('<H', it['raw'], 0x2a)[0] & 0x3fff
    out = []
    # The equip check's first test (arm9 0x203c834): a dragonstone needs a class of the manakete kind (+0x36 0x40), a ballista one of
    # the ballistician kind (0x08). A stone a person rule narrows (the Earthstone, the Divinestone) says only that.
    if it['kind'] == 6 and not bits & 0x3ff:
        out.append('Manaketes only')
    if it['kind'] == 7:
        out.append('Ballisticians only')
    for bit, attr in NEEDS.items():
        if bits & bit:
            out.append(and_list(who_has(attr)) + ' only')
    if bits & ARCHER:
        classes = dict.fromkeys(j['name'] + 's' for j in D.jobs() if j['kinds'] & 0x80)
        out.append(and_list(list(classes)) + ' only')
    if bits & WOMEN:
        out.append('Women only')
    if bits & NO_WOMEN:
        out.append('Men only')
    for bit, attr in FROM_E.items():
        if bits & bit:
            out.append(f'{and_list(who_has(attr))} can use it from rank E')
    return out


def weapon(it):
    kind = D.KINDS[it['kind']]
    w = {'id': slug(it['name']), 'name': it['name'], 'romId': it['index'], 'category': kind, 'rank': D.rank_of(it['exp'])}
    lo, hi = it['min'], it['max']
    # 0xfe: Mag / 2; 0xff: any distance (arm9 0x2038e0c returns it as it is).
    w['range'] = 'Any' if hi == 0xFF else f'{lo}–Mag/2' if hi == 0xFE else '—' if not hi else (str(lo) if lo == hi else f'{lo}–{hi}')
    # +0x27 0x08: it never wears out (arm9 0x203e09c skips the use).
    w['uses'] = None if it['raw'][0x27] & 0x08 else it['uses']
    w['worth'] = it['per_use'] * it['uses']
    if kind != 'Staff':
        w.update(mt=it['mt'], hit=it['hit'], crit=it['crit'])
    w['wt'] = it['wt']
    w['effective'] = targets(it['raw'])
    rules = locks(it)
    if it['flags'] & BRAVE:
        rules.append('Strikes twice in a row')
    if it['flags'] & MAGIC and kind not in ('Tome', 'Staff'):
        w['magic'] = True
        rules.append("Its attack uses the wielder's Magic, against the foe's Resistance")
    if it['flags'] & SIEGE:
        # Overlay 00 0x21c8488-0x21c84cc, as a battle is set up: an attack with one can't be countered and its wielder never strikes
        # twice; a defender holding one doesn't counter.
        rules.append("The foe can't counter it, it never counters, and its wielder never strikes twice with it")
    if it['flags'] & DEVIL:
        rules.append("May turn on its wielder: a strike hits the wielder instead when a 0-99 roll is under 21 minus half the wielder's "
                     'Luck (rounded down)')
    if it['flags2'] & IMHULLU_SHIELD:
        # The battle weapon's flags (overlay 00 0x21c7ab0, copied at 0x21c83f0): only while it's equipped (the audit, 2026-12-05).
        rules.append('While it is equipped, no attack hurts its wielder unless it is made with Starlight')
    if it['flags2'] & NO_MAGIC:
        # +0x24 0x1000 on the battle weapon (overlay 00 0x21c7b14-0x21c7b50): a foe's magic weapon (arm9 0x2038348: a tome, a staff,
        # or +0x24 0x04) deals it no damage (0x21c7da0).
        rules.append('While it is equipped, no magic weapon hurts its wielder')
    if kind == 'Stone' and it['sub'] in STONE_CLASS:
        cls = next(j['name'] for j in D.jobs() if j['jid'] == STONE_CLASS[it['sub']])
        rules.append(f"Its user fights as the {cls} class, which takes the Manakete's place in the battle")
    if it['flags2'] & STARLIGHT:
        rules.append("The only magic that can break Imhullu's shield")
    if it['flags'] & USABLE and kind != 'Staff':
        if it['hp']:
            rules.append('Can be used to restore ' + ('all HP' if it['hp'] >= 99 else f"{it['hp']} HP"))
        raised = [f'{k.capitalize()} +{v}' for k, v in it['stats'].items() if v]
        if it['sub'] == 3:
            # Subtype 3 (Pure Water's): the temporary Res bonus (unit +0x91, arm9 0x20388cc), 1 less each turn (overlay 00 0x21a88bc).
            rules.append(f"Can be used to raise its user's Res by {it['stats']['res']}, 1 less each turn")
        elif raised:
            rules.append('Can be used to raise ' + ', '.join(raised))
    if it['iid'] in ONLINE:
        rules.append(ONLINE_RULE)
    if kind == 'Staff' and it['flags'] & HEALS:
        rules.append(f"Heals {it['hp']} HP plus half the user's Magic (rounded down)")
    w['rules'] = rules
    if kind == 'Staff':
        w['effect'] = staff_effect(it)
    return w


def staff_effect(it):
    """What a staff does: its help text, or (Barrier, Hammerne and Aum, whose help text the game draws with special glyphs the text
    file can't spell) what its record says."""
    help_ = (it['help'] or '').replace('\n', ' ')
    if help_ and help_.isascii():
        return help_
    if it['iid'] == 'IID_MAGICSHIELD':
        # Subtype 3: the temporary Res bonus (unit +0x91, arm9 0x2038dd0), 1 less each turn (overlay 00 0x21a88bc).
        return f"Raises an adjacent ally's Resistance by {it['stats']['res']}, 1 less each turn."
    if it['iid'] == 'IID_HAMMARNE':
        # Its target check (arm9 0x2038f94): any item but a plain one (kind 8) or another Hammerne, with uses, not at full uses.
        return "Restores an adjacent ally's weapon, tome, staff, dragonstone or ballista (not another Hammerne) to its full uses."
    if it['iid'] == 'IID_OM':
        return 'Brings a fallen ally back to life.'
    return ''


# --- The Items tab (the user's calls, 2026-12-06; the audit reached Shadow Dragon 2026-12-09) ---
# Every item of kind 8 but the unarmed slot and the foes' undroppable Door Key (IID_DOORKEY_NODROP, +0x27 0x04: the same key).
# What each does is the code's where it was traced: the use routine (arm9 0x2038708) by subtype, 0 heals the item's HP (+0x1c) held at
# max HP, 1 adds the stat block for good, HP to Res held at the class's caps (0x2038768, 0x203c6c0), Mov to the unit's own bonus
# (+0x6d), 2 the Arms Scroll (0x2038860: the equipped weapon type's experience up to the next rank's), 3 Pure Water's temporary Res
# bonus (+0x91), 4 the Torch's light (+0x92 = twice its HP byte: 10), the two last falling by 1 each turn (overlay 00 0x21a88bc);
# promotion (0x2038650: Lv 10 or more, a class with a promotion, +0x40; +0x28 0x04, the Elysian Whip, only a female Pegasus Knight,
# JID_PEGASUSKNIGHT_F, to the class's other promotion, +0x3c); the Geosphere (overlay 00 0x21ce79c: every unit of armies 0 and 1, its
# user too, loses the orb's Mt, 13, its HP brought to 0 if it has that or less; not Medeus, attribute 0x10, nor a unit with Imhullu
# equipped); the Starsphere (+0x24 0x10000000: no item of its holder's loses a use, arm9 0x203e09c); the Lightsphere (0x10000: no
# terrain bonus for its holder's foe, overlay 00 0x21c6d84); the Iote's Shield (subtype 6, overlay 00 0x21c79d4: the effectiveness
# its +0x2c covers taken off weapons against its holder); the keys' +0x26 bits (0x08 chests, 0x10 doors, 0x20 drawbridges: the Fire
# Emblem a chest key that never wears out, +0x27 0x08); the cards by their help text.
ITEMS_LEFT_OUT = {'IID_NULL', 'IID_DOORKEY_NODROP'}
SUB_HEAL, SUB_BOOST, SUB_SCROLL, SUB_RES, SUB_TORCH, SUB_PROMOTE, SUB_IOTE, SUB_GEO = 0, 1, 2, 3, 4, 5, 6, 10
STAT_WORDS = {'str': 'Str', 'mag': 'Mag', 'skl': 'Skl', 'spd': 'Spd', 'lck': 'Lck', 'def': 'Def', 'res': 'Res'}
KEY_BITS = ((0x10, 'a door'), (0x08, 'a chest'), (0x20, 'a drawbridge'))


def item(it):
    """An item of kind 8 as the Items tab's entry."""
    r, sub = it['raw'], it['sub']
    flags = struct.unpack_from('<I', r, 0x24)[0]
    keys = [w for bit, w in KEY_BITS if r[0x26] & bit]
    uses = None if not it['uses'] or r[0x27] & 0x08 else it['uses']
    rules = []
    if sub == SUB_HEAL and it['hp']:
        category, effect = 'Consumable', f"Restores {it['hp']} HP, up to its user's max HP."
    elif sub == SUB_BOOST:
        category = 'Stat booster'
        if it['hp']:
            effect = f"Raises max HP by {it['hp']} for good, up to the class's cap."
        elif r[0x1b]:
            effect = f'Raises Mov by {r[0x1b]} for good.'
        else:
            (k, v), = [(k, v) for k, v in it['stats'].items() if v]
            effect = f"Raises {STAT_WORDS[k]} by {v} for good, up to the class's cap."
    elif sub == SUB_SCROLL:
        category, effect = 'Stat booster', "Raises its user's rank in its equipped weapon's type by one."
    elif sub == SUB_RES:
        category = 'Consumable'
        effect = f"Raises its user's Res by {it['stats']['res']}, 1 less each turn; used again, it sets the bonus back to {it['stats']['res']}."
    elif sub == SUB_TORCH:
        category = 'Consumable'
        effect = f"Lights up the fog round its user; the light lessens each turn (its help text) and is gone after {2 * it['hp']} turns."
    elif sub == SUB_PROMOTE:
        category = 'Promotion item'
        if r[0x28] & 0x04:
            effect = 'Promotes a Pegasus Knight of Lv 10 or more to Falcoknight.'
        else:
            effect = 'Promotes a unit of Lv 10 or more whose class has a promotion (a Pegasus Knight to Dracoknight).'
    elif sub == SUB_IOTE:
        category = 'Held item'
        effect = "While held, weapons effective against fliers aren't effective against its holder."
    elif sub == SUB_GEO:
        category = 'Consumable'
        effect = (f"Every unit of your army and the enemy's, its user too, loses {it['mt']} HP, brought to 0 if it has {it['mt']} or "
                  'less; not Medeus, nor a unit with Imhullu equipped.')
    elif keys:
        category = 'Key'
        effect = 'Opens ' + and_list(keys).replace(' and ', ' or ') + '.'
        if it['iid'] == 'IID_FIREEMBLEM':
            effect = 'Opens a chest, and never wears out.'
    elif flags & 0x10000000:
        category = 'Held item'
        effect = ("While held, its holder's items don't lose uses. With the Lightsphere, Marth trades it for Starlight at Chapter 22's "
                  'village.')
    elif flags & 0x10000:
        category = 'Held item'
        effect = ("While held, the foe its holder fights gets no terrain bonus. With the Starsphere, Marth trades it for Starlight at "
                  "Chapter 22's village.")
    elif r[0x26] & 0x80:
        category, effect = 'Held item', 'While held, everything at the shops is half price (its help text).'
    elif r[0x27] & 0x01:
        category, effect = 'Held item', 'While held, its holder can buy at the secret shops (its help text).'
    elif it['per_use'] and not it['uses']:
        category, effect = 'Treasure', 'Has no use but its price.'
    else:
        raise AssertionError(f"{it['iid']} ({it['name']}) has no effect read")
    if it['iid'] in ONLINE:
        rules.append(ONLINE_RULE)
    return {'id': slug(it['name']), 'name': it['name'], 'romId': it['index'], 'category': category, 'rank': '', 'range': '',
            'uses': uses, 'worth': (it['per_use'] * (it['uses'] or 1)) or None, 'effect': effect, 'rules': rules}


def main():
    out = []
    for it in D.items():
        kind = D.KINDS.get(it['kind'])
        if kind not in LISTED or not it['name'] or it['iid'] == 'IID_NULL':
            continue
        # Falchion and Imhullu have false copies (IID_FALCHION_FALSE, IID_MAFU_FALSE: Chapter 23's doubles of Gharnef carry them),
        # never yours; the weaker Falchion Chapter 24x's end gives (IID_FALCHION_TINY: Mt 7, Hit 90, Wt 9) is an item of its own under
        # the same name, so it's "Falchion (24x)".
        if it['iid'].endswith('_FALSE'):
            continue
        if it['iid'].endswith('_TINY'):
            it = dict(it, name=it['name'] + ' (24x)')
        out.append(weapon(it))
    body = ',\n'.join('  ' + json.dumps(w, ensure_ascii=False) for w in out)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write("import type { ChapterWeapon } from '../../components/ChapterWeapons'\n\n/*\n * GENERATED by scripts/build-fe11-items.py from"
                " Shadow Dragon's own item table (data/database), named from its English text.\n * Do not edit by hand.\n */\n"
                'export const FE11_WEAPONS: ChapterWeapon[] = [\n' + body + ',\n]\n')
    print(len(out), 'weapons')
    items_ = [item(it) for it in D.items() if it['kind'] == 8 and it['iid'] not in ITEMS_LEFT_OUT]
    with open(ITEMS_OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write("import type { ChapterWeapon } from '../../components/ChapterWeapons'\n\n/*\n * GENERATED by scripts/build-fe11-items.py from"
                " Shadow Dragon's own item table (data/database) and the code that uses each item.\n * Do not edit by hand.\n */\n"
                'export const FE11_ITEMS: ChapterWeapon[] = [\n' + ',\n'.join('  ' + json.dumps(w, ensure_ascii=False) for w in items_)
                + ',\n]\n')
    print(len(items_), 'items')


if __name__ == '__main__':
    main()
