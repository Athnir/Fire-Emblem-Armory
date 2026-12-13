"""
Builds src/data/weapons/gameItems.ts from the game's item table (GameData.bin): every weapon's Mt, Hit,
Crit, Avoid, Dodge, range, weapon rank, prices, stat changes and what it's effective against, keyed by
its English name, so the app's weapon data can be checked against (and filled from) the game itself.

Needs the dumped game files in data-raw/fates/romfs/ (git-ignored). Run:
    python scripts/build-fates-items.py
"""
import json
import os
import re
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fates_items as I  # noqa: E402
from fates_maps import ROOT, text_for  # noqa: E402

OUT = os.path.join(ROOT, 'src', 'data', 'weapons', 'gameItems.ts')

# Weapon experience needed for each rank.
RANKS = [(251, 'S'), (161, 'A'), (96, 'B'), (51, 'C'), (21, 'D'), (1, 'E')]
# Bits of the effectiveness byte (+0x2C).
EFFECTIVE_BITS = {1: 'flying', 2: 'dragon', 4: 'beast', 8: 'armour', 16: 'monster'}
# Weapon-type targets, named only in the item's description ("Effective against swords/katana").
EFFECTIVE_WORDS = {'swords': 'sword', 'spears': 'lance', 'lances': 'lance', 'axes': 'axe', 'tomes': 'tome'}
# The item type byte (+0x10): Nohr's line then Hoshido's, in pairs; stones, breaths, fists, rocks and saws are all 'Other'.
CATEGORIES = {2: 'Sword', 3: 'Katana', 4: 'Lance', 5: 'Naginata', 6: 'Axe', 7: 'Club', 8: 'Dagger', 9: 'Shuriken', 10: 'Bow',
              11: 'Yumi', 12: 'Tome', 13: 'Scroll', 14: 'Staff', 15: 'Rod'}
STATS = ['hp', 'str', 'mag', 'skl', 'spd', 'lck', 'def', 'res']


def signed(b):
    return b - 256 if b > 127 else b


def main():
    text = text_for()
    flags = I.flag_names()
    items, others = {}, {}
    for path in I.files():
        read_items(path, text, flags, items, others)
    write(items)
    write_others(others, text, flags)


def read_items(path, text, flags, items, others):
    for iid, r, fl in I.records(path):
        u32 = lambda o: struct.unpack_from('<I', r, o)[0]  # noqa: E731
        # Anankos's two breaths are numbered ids with one name between them ('IID_透魔竜のブレス１' / '２': Dragon Breath); Conquest 27's
        # Entrap ('IID_ドロー（B027）') takes the plain one's name (MIID_ドロー).
        name = text.get('M' + iid) or text.get('M' + re.sub(r'[０-９]+$', '', iid)) or text.get('M' + re.sub(r'（.+）$', '', iid))
        wexp = r[20]
        if name and not wexp:
            others.setdefault(name, (iid, r, fl))  # not a weapon (no rank needed): the Items tab's
        if not name or not wexp:
            continue
        help_text = ' '.join(text.get('MIID_H_' + iid[4:], '').split())
        effective = [v for bit, v in EFFECTIVE_BITS.items() if r[44] & bit]
        lower = help_text.lower()
        if 'effective against' in lower:
            after = lower.split('effective against', 1)[1].split('.')[0]
            effective += [v for w, v in EFFECTIVE_WORDS.items() if w in after and v not in effective]
        stats = {k: signed(r[54 + i - 6]) for i, k in enumerate(STATS)}
        if '（青銅）' in iid:
            name += ' (Bronze form)'  # Kiragi's Fujin Yumi in Heirs of Fate shares the real one's name
        if '真ガングレリ' in iid:
            name += ' (reward)'  # The game names it Ganglari like Chapter 2's: a My Castle rank reward, far stronger
        if iid == 'IID_透魔竜のブレス１':
            name += ' (1-3)'  # The short-range breath (Mt 30, range 1-3); the other is Mt 20 at 1-5, the one the head uses
        name += I.SUFFIX.get(iid, '')  # Conquest 27's map-wide Entrap, apart from the one the Staff Store sells
        if any(it['iid'] == iid for it in items.values()):
            continue
        items[name] = {
            'iid': iid,
            'category': CATEGORIES.get(r[16], 'Other'),
            'mt': r[23], 'hit': r[24], 'crit': signed(r[26]), 'avoid': signed(r[28]), 'dodge': signed(r[30]),
            'range': [r[32], r[33]],
            # Effective Spd for follow-ups: for your own (+0x22), and when the foe checks whether it doubles you (+0x23).
            'followUpSpd': signed(r[34]), 'guardSpd': signed(r[35]),
            'rank': next(letter for need, letter in RANKS if wexp >= need),
            'buy': u32(36), 'sell': u32(40),
            'uses': r[22] or None,
            'effective': effective,
            'weakVsOthers': 'weak against' in lower,
            # One flag (ISID_必殺奥義禁止) bars both critical hits and offensive skills (0x347de8 sets the crit rate to 0).
            'noCritOrSkills': I.has(fl, flags, 'ISID_必殺奥義禁止'),
            # ISID_追撃禁止: no follow-up attack; ISID_魔法武器: magic damage whatever its type (0x5290d0); ISID_外せない: can't be
            # traded or taken off.
            'noFollowUp': I.has(fl, flags, 'ISID_追撃禁止'),
            'magicFlag': I.has(fl, flags, 'ISID_魔法武器'),
            'cannotTrade': I.has(fl, flags, 'ISID_外せない'),
            # +0x40: the forge class, which table the Smithy's Mt, Hit and Crit getters read (0x53b4cc, 0x53b2bc, 0x53ad80): 0 the
            # crit weapons' table, 1 the others'. Only the Bronze Axe differs from its no-crit flag (class 0, no crits).
            'forgeClass': r[64],
            'stats': {k: v for k, v in stats.items() if v},
            'help': help_text,
            # My Castle's ally gifts (+0x50 Hoshido's pool, +0x51 Nohr's): the gate the highest cleared chapter's progress must
            # reach, -1 when it isn't in that pool. Scouting maps' glinting spots draw from the same pools.
            'allyGift': {pool: signed(r[off]) for pool, off in (('Hoshido', 0x50), ('Nohr', 0x51)) if signed(r[off]) >= 0},
            # The Lottery's rank for it (1-5, 0 = not a prize): +0x56 in the Dawn Lottery, +0x57 in the Dusk Lottery.
            'lottery': {lot: r[off] for lot, off in (('Dawn', 0x56), ('Dusk', 0x57)) if r[off]},
            # The amounts its effect works with (+0x38, HP to Res in the game's stat order), read by what the effect is: a dagger's
            # or shuriken's on-hit debuff, a Blessed weapon's heal each turn, the Cupid Bow's 20% for the foe, a Yato's bonuses.
            'amounts': {k: signed(r[0x38 + i]) for i, k in enumerate(STATS) if r[0x38 + i]},
        }


def write(items):
    lines = [
        '/*',
        " * GENERATED by scripts/build-fates-items.py from the game's item table. Do not edit by hand.",
        ' */',
        'export interface GameItem {',
        '  iid: string',
        "  /** The weapon type the item table gives it ('Sword', 'Katana', ... or 'Other' for stones, breaths, fists, rocks and saws). */",
        '  category: string',
        '  mt: number',
        '  hit: number',
        '  crit: number',
        '  avoid: number',
        '  dodge: number',
        '  range: [number, number]',
        '  /** Effective Spd for making your own follow-up attacks (Steel weapons -3, Parallel Falchion +3). */',
        '  followUpSpd: number',
        '  /** Effective Spd when the foe checks whether it can follow up on you (Javelin -5: "weak to follow-ups"). */',
        '  guardSpd: number',
        "  rank: 'E' | 'D' | 'C' | 'B' | 'A' | 'S'",
        '  /** Shop prices as the game lists them (0 = never sold). */',
        '  buy: number',
        '  sell: number',
        '  /** Staves / rods only. */',
        '  uses?: number',
        "  /** What it's effective against: flying, dragon, beast, armour, monster, or a weapon type. */",
        '  effective: string[]',
        '  /** It has a penalty against everything it isn\'t effective against. */',
        '  weakVsOthers: boolean',
        "  /** Can't land critical hits or trigger offensive skills (one flag in the game covers both: ISID_必殺奥義禁止). */",
        '  noCritOrSkills: boolean',
        '  /** Never makes a follow-up attack (ISID_追撃禁止). */',
        '  noFollowUp: boolean',
        "  /** Deals magic damage whatever its type (ISID_魔法武器; tomes, scrolls and staves are magic by type). */",
        '  magicFlag: boolean',
        "  /** Can't be traded or taken off (ISID_外せない). */",
        '  cannotTrade: boolean',
        "  /** The Smithy's forge table its Mt, Hit and Crit come from: 0 the crit weapons', 1 the others' (record +0x40). */",
        '  forgeClass: number',
        '  /** Stat changes while equipped. */',
        '  stats: Partial<Record<string, number>>',
        "  /** The game's own description. */",
        '  help: string',
        "  /** My Castle's ally gifts: the progress gate in each pool it's in (Hoshido's for Birthright, Nohr's for Conquest, both for Revelation). */",
        "  allyGift?: Partial<Record<'Hoshido' | 'Nohr', number>>",
        "  /** Its rank among the Lottery's prizes (1-5): the Dawn Lottery is Birthright's and Revelation's, the Dusk Lottery Conquest's and Revelation's. */",
        "  lottery?: Partial<Record<'Dawn' | 'Dusk', number>>",
        "  /** The amounts its effect works with, by stat (HP to Res): a dagger's or shuriken's on-hit debuff, a Blessed weapon's heal each",
        "   * turn, the Cupid Bow's 20% of the foe's HP, a Yato's bonuses. What they mean depends on the effect. */",
        '  amounts?: Partial<Record<string, number>>',
        '}',
        '',
        'export const GAME_ITEMS: Record<string, GameItem> = {',
    ]
    for name, it in items.items():
        fields = [f"iid: {json.dumps(it['iid'], ensure_ascii=False)}", f"category: '{it['category']}'", f"mt: {it['mt']}", f"hit: {it['hit']}",
                  f"crit: {it['crit']}", f"avoid: {it['avoid']}", f"dodge: {it['dodge']}",
                  f"range: [{it['range'][0]}, {it['range'][1]}]", f"followUpSpd: {it['followUpSpd']}", f"guardSpd: {it['guardSpd']}", f"rank: '{it['rank']}'",
                  f"buy: {it['buy']}", f"sell: {it['sell']}"]
        if it['uses']:
            fields.append(f"uses: {it['uses']}")
        fields += [f"effective: {json.dumps(it['effective'])}", f"weakVsOthers: {'true' if it['weakVsOthers'] else 'false'}",
                   f"noCritOrSkills: {'true' if it['noCritOrSkills'] else 'false'}",
                   f"noFollowUp: {'true' if it['noFollowUp'] else 'false'}", f"magicFlag: {'true' if it['magicFlag'] else 'false'}",
                   f"cannotTrade: {'true' if it['cannotTrade'] else 'false'}", f"forgeClass: {it['forgeClass']}",
                   'stats: {' + ', '.join(f' {k}: {v}' for k, v in it['stats'].items()) + (' }' if it['stats'] else '}'),
                   f"help: {json.dumps(it['help'], ensure_ascii=False)}"]
        for key in ('allyGift', 'lottery', 'amounts'):
            if it[key]:
                fields.append(f'{key}: {{ ' + ', '.join(f'{k}: {v}' for k, v in it[key].items()) + ' }')
        lines.append(f'  {json.dumps(name, ensure_ascii=False)}: {{ ' + ', '.join(fields) + ' },')
    lines.append('}')
    open(OUT, 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
    print('wrote', OUT, len(items), 'weapons')


ITEMS_OUT = os.path.join(ROOT, 'src', 'data', 'weapons', 'fatesItems.ts')
STAT_NAMES = {'hp': 'HP', 'str': 'Str', 'mag': 'Mag', 'skl': 'Skl', 'spd': 'Spd', 'lck': 'Lck', 'def': 'Def', 'res': 'Res'}
# The Items tab's categories, by what using it does (its IUID, +0x13).
CATEGORY = {'heal': 'Consumable', 'heal adjacent': 'Consumable', 'heal + chapter boost': 'Consumable', 'chapter boost': 'Consumable',
            'support': 'Consumable', 'shout': 'Consumable', 'dragon vein': 'Consumable', 'boost': 'Stat booster',
            'weapon rank': 'Stat booster', 'class change': 'Promotion item'}


def stat_list(stats):
    return ', '.join(stats[:-1]) + (' and ' if len(stats) > 1 else '') + stats[-1]


def item_effect(name, r, fl, flags, help_text):
    """What the item does, from the use routine (0x3d7b94, by its IUID name) and the record's amounts (+0x38, HP to Res)."""
    use = I.IUID[r[0x13]] if r[0x13] < len(I.IUID) else 'none'
    amounts = {k: I.signed(r[0x38 + i]) for i, k in enumerate(I.STATS)}
    hp = amounts['hp']
    if use == 'heal':
        return f'Restores {hp} HP to its user.'
    if use == 'heal adjacent':
        return f'Restores {hp} HP to each ally next to its user.'
    # A chapter-long tonic (章強化): the routine sets one flag per stat the record marks (unit +0x28, bits 8-15), so a second of the
    # same tonic adds nothing; the amounts (HP +5, Lck +4, the rest +2) are the game's own text, the flag's reader not traced.
    tonic = {'hp': 5, 'lck': 4}
    if use in ('chapter boost', 'heal + chapter boost'):
        marked = [k for k in I.STATS if amounts[k] and not (use == 'heal + chapter boost' and k == 'hp')]
        by = {}
        for k in marked:
            by.setdefault(tonic.get(k, 2), []).append('max HP' if k == 'hp' else STAT_NAMES[k])
        parts = [f'{stat_list(v)} +{n}' for n, v in by.items()]
        heal = f'Restores {hp} HP and grants its user ' if use == 'heal + chapter boost' else 'Grants its user '
        return heal + ' and '.join(parts) + ' for the rest of the chapter; another of the same adds nothing.'
    if use == 'boost':
        mov = I.signed(r[0x2e])
        if mov:
            # +0x2e: Mov, added to unit +0x12c and held at 2 in all.
            return f'Raises Mov by {mov} for good, at most +2 in all from Boots.'
        gains = [f"{'max HP' if k == 'hp' else STAT_NAMES[k]} by {v}" for k, v in amounts.items() if v]
        if len(gains) == 7 and not hp and len({v for v in amounts.values() if v}) == 1:
            gains = [f"every stat but HP by {amounts['str']}"]  # Dragon Herbs: its HP amount is 0, whatever its text says
        # 0x3d7d98: each stat gains its amount, held at the unit's maximum (0x533808), which the item doesn't raise.
        return f"Raises {stat_list(gains)} for good, held at its user's maximum (the item doesn't raise the maximum)."
    if use == 'weapon rank':
        # 0x3d7e80: each weapon type the unit has experience in steps up to the next rank's threshold, up to the class's limit.
        return 'Raises each weapon rank its user has by one, up to the highest its class allows.'
    if use == 'support':
        # 0x3d3de0: one support point between the user and its pair-up partner.
        return 'Gives its user and the unit paired up with it 1 support point, where they can support.'
    if use == 'dragon vein':
        # 0x3d80e8: sets the unit's Dragon Vein flag for good.
        return 'Lets its user use Dragon Veins, for good.'
    if I.has(fl, flags, 'ISID_所持強化'):
        held = [STAT_NAMES[k] for k, v in amounts.items() if v]
        values = {v for v in amounts.values() if v}
        if len(held) == 7 and values == {1}:
            return 'Every stat but HP +1 while carried.'
        return f'{stat_list(held)} +{values.pop()} while carried.'
    return help_text


def write_others(others, text, flags):
    """The Items tab's items: every non-weapon item but the skill scrolls (the Roster's), the gold bags (gold the moment they're
    picked up: ISID_即換金) and the Obstacle (a map piece)."""
    rows = []
    for name, (iid, r, fl) in others.items():
        use = I.IUID[r[0x13]] if r[0x13] < len(I.IUID) else 'none'
        if use == 'skill' or I.has(fl, flags, 'ISID_即換金') or iid in ('IID_無し', 'IID_障害物'):
            continue
        help_text = ' '.join(text.get('MIID_H_' + iid[4:], '').split())
        category = ('Key' if I.has(fl, flags, 'ISID_宝箱鍵') or I.has(fl, flags, 'ISID_扉鍵')
                    else 'Held item' if I.has(fl, flags, 'ISID_所持強化')
                    else 'Treasure' if use == 'none' else CATEGORY.get(use, 'Consumable'))
        buy, sell = struct.unpack_from('<2I', r, 0x24)
        row = {
            'id': re.sub(r'[^a-z0-9]+', '-', name.lower()).strip('-'), 'name': name, 'iid': iid, 'category': category, 'rank': '',
            'range': '', **({'uses': r[22]} if r[22] else {}), 'worth': buy or None, 'sell': sell,
            'effect': item_effect(name, r, fl, flags, help_text),
            'allyGift': {pool: I.signed(r[off]) for pool, off in (('Hoshido', 0x50), ('Nohr', 0x51)) if I.signed(r[off]) >= 0},
            'lottery': {lot: r[off] for lot, off in (('Dawn', 0x56), ('Dusk', 0x57)) if r[off]},
        }
        rows.append(row)
    lines = [
        "import type { ChapterWeapon } from '../../components/ChapterWeapons'",
        '',
        '/*',
        " * GENERATED by scripts/build-fates-items.py from the game's item table. Do not edit by hand.",
        ' */',
        '',
        "/** An item for the Items tab, with what My Castle's allies and Lottery Shop do with it (as a weapon's GameItem has). */",
        'export interface FatesItem extends ChapterWeapon {',
        '  iid: string',
        "  allyGift: Partial<Record<'Hoshido' | 'Nohr', number>>",
        "  lottery: Partial<Record<'Dawn' | 'Dusk', number>>",
        '}',
        '',
        'export const FATES_ITEMS: FatesItem[] = [',
    ]
    for row in rows:
        lines.append('  ' + json.dumps(row, ensure_ascii=False) + ',')
    lines.append(']')
    open(ITEMS_OUT, 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
    print('wrote', ITEMS_OUT, len(rows), 'items')


if __name__ == '__main__':
    main()
