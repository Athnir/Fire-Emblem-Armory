"""
Builds src/data/fe17/fe17Weapons.ts: Fire Emblem Engage's weapons, read from the game's own item table (item.xml, sheet アイテム) and
named from its English text (scripts/fe17_data.py; data-raw/fe17/README.md). Run:
    python scripts/build-fe17-items.py

A weapon's effects are skills it carries (EquipSids, GiveSids), read from the skill table's own actions: effectiveness (Efficacy,
its EfficacyValue the multiplier: 3), striking twice (行動回数 x2), Smash (吹き飛ばし: pushes the foe back, no follow-up), no
follow-up, never missing, halving or ignoring the foe's defences, Arts' attack ((Str + Mag) / 2). A weapon flagged ReverseAttribute
(App.ItemData.Flags 65536) deals the other kind of damage: the magic swords, lances, axes, bows and knives fight against Res. Staves
have uses; every other weapon never breaks (Endurance 255).
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fe17_data as D  # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src', 'data', 'fe17', 'fe17Weapons.ts')
REFINE_OUT = os.path.join(os.path.dirname(OUT), 'fe17Refine.ts')
SMITHY = 'AID_錬成屋'
CATEGORIES = {1: 'Sword', 2: 'Lance', 3: 'Axe', 4: 'Bow', 5: 'Knife', 6: 'Tome', 7: 'Staff', 8: 'Arts', 9: 'Special'}
REVERSE_ATTRIBUTE = 65536
ONLY_ENEMY = 16
ENGAGE = 128
ENGRAVABLE = {1, 2, 3, 4, 5, 6, 8, 9}
BLAST = 'SID_弾丸装備'
# Effectiveness skills (each skill's Efficacy bit) -> the weapon page's targets.
EFFICACY = {2: 'horseback', 4: 'armour', 8: 'flying', 16: 'dragon', 64: 'corrupted'}
STAT_FIELDS = [('Enhance.Hp', 'hp'), ('Enhance.Str', 'str'), ('Enhance.Tech', 'dex'), ('Enhance.Quick', 'spd'),
               ('Enhance.Luck', 'lck'), ('Enhance.Def', 'def'), ('Enhance.Magic', 'mag'), ('Enhance.Mdef', 'res'),
               ('Enhance.Phys', 'bld'), ('Enhance.Move', 'mov'), ('Avoid', 'avo'), ('Secure', 'ddg')]


# App.SkillData.Flags ForceLateOrder: its user strikes after the foe.
FORCE_LATE = 4194304
# App.ItemData.Flags: Rarity (the sell menu greys it out: App.ShopSellMenuItem.BuildAttribute, App.Transporter.IsRare), CanUse (eaten
# or drunk from the item menu: the sweets), InvertInteract (turns the triangle around: the triangle sheet's reversed sword row).
RARITY, CAN_USE, INVERT = 1, 4, 2048
# item.xml EquipCondition: a skill the wielder must hold. Among your units only these persons hold the persons' ones (person.xml
# CommonSids: Alear, Veyle, Nel, Rafal; the others holding them are foes' records), and the classes' come with the class (job.xml Skills).
YOUR_PERSONS = ('PID_リュール', 'PID_ヴェイル', 'PID_エル', 'PID_ラファール')
# Statuses a weapon's skill gives the foe (their BadState bits), in words.
STATUSES = {'SID_移動不可': 'freezes', 'SID_沈黙': 'silences', 'SID_気絶': 'breaks', 'SID_毒': 'poisons', 'SID_劇毒': 'inflicts deadly poison on'}
# What the Mystical breath (Tiki's) does by the wielder's unit type (skill.xml's type columns: CooperationSkill ... DragonSkill).
BREATH_TYPES = [('HeavySkill', 'Armored'), ('FlySkill', 'Flying'), ('MagicSkill', 'Mystical'), ('DragonSkill', 'Dragon')]
STAT_WORDS = {'Hp': 'max HP', 'Str': 'Str', 'Tech': 'Dex', 'Quick': 'Spd', 'Luck': 'Lck', 'Def': 'Def', 'Magic': 'Mag', 'Mdef': 'Res',
              'Phys': 'Bld', 'Move': 'Mov'}


def acts_of(s):
    return list(zip(D.flag_list(s['ActNames']), D.flag_list(s['ActOperations']), D.flag_list(s['ActValues'])))


def starts(s):
    """A skill whose Stand is 1 acts only when its user starts the fight (the Offence stand)."""
    return s.get('Stand') == '1'


def breath_rules(s, skills):
    """Tiki's breaths (SID_チキ_ブレス): a form per unit type, each striking the foes around the target after combat when its user
    starts the fight, for Str + Mt - half their Def (Mag and Res for the Mystical one; 70% for the Flying one), laying fire (TID_炎上)
    or fog (TID_霧) on the area or freezing the foes hit (the Armored one)."""
    def effects(x):
        out = []
        if x.get('OverlapTerrain') == 'TID_炎上':
            out.append('sets the area on fire')
        if x.get('OverlapTerrain') == 'TID_霧':
            out.append('lays fog over the area')
        if 'SID_移動不可' in D.flag_list(x.get('GiveSids', '')):
            out.append('freezes the foes it hits')
        if any(skills.get(y, {}).get('ActValues', '').startswith('0.7') for y in D.flag_list(x.get('SyncSids', ''))):
            out.append('deals 70% of the damage')
        if '魔力' in x.get('AroundValue', ''):
            out.append("uses Mag against the foes' Res")
        return out
    plain = skills[s['CooperationSkill']]
    out = ["When its user starts the fight, it strikes last, and after combat it strikes the foes around the target for Str + Mt "
           "minus half their Def" + (f", and {' and '.join(effects(plain))}" if effects(plain) else '')]
    for col, kind in BREATH_TYPES:
        x = skills.get(s[col])
        if x is not None and x['Sid'] != plain['Sid']:
            out.append(f"Wielded by {'an' if kind[0] in 'AEIOU' else 'a'} {kind} unit, the area strike {' and '.join(effects(x)) or 'is the same'}")
    return out


def skill_rules(sids, skills, give=False, seen=None):
    """What a weapon's skills do, in words, from their actions (and those of the skills each syncs with: SyncSids); a skill whose
    actions aren't read by the skill's own English help, if it has one."""
    out, effective = [], []
    seen = set() if seen is None else seen
    for sid in sids:
        s = skills.get(sid)
        if s is None or sid in seen:
            continue
        seen.add(sid)
        acts = acts_of(s)
        cond = s.get('Condition', '')
        first = acts[0] if acts else ('', '', '')
        when = 'when its user starts the fight' if starts(s) else ''
        words = None
        if s.get('Efficacy') and s['Efficacy'] != '0':
            effective.append(EFFICACY[int(s['Efficacy'])])
        elif s.get('CooperationSkill') and 'チキ_ブレス' in s['CooperationSkill']:
            out += breath_rules(s, skills)
            continue
        elif ('行動回数', '*', '2') in acts:
            words = 'Strikes twice when its user starts the fight'
        elif first[0] == '吹き飛ばし率':
            late = ' it strikes last and' if int(s['Flag'] or 0) & FORCE_LATE else ' it'
            words = f'Smash: when its user starts the fight,{late} pushes the foe back a tile'
        elif acts == [('手番回数', '=', 'min(手番回数, 1)')]:
            words = 'No follow-up attack'
        elif first == ('攻撃結果', '=', 'ヒット'):
            words = 'Always hits during Let Fly' if '全弾発射中' in cond else 'Never misses'
        elif acts == [('命中率', '=', '100')] and '全弾発射中' in cond:
            words = None   # said by 'Always hits during Let Fly'
        elif acts == [('必殺率', '=', '0')] and '全弾発射中' in cond:
            words = 'No critical hits during Let Fly'
        elif acts == [('命中率', '=', '100'), ('必殺率', '=', '0')]:
            words = 'Hit is always 100, Crit 0'
        elif acts == [('相手の防御力', '=', '0')]:
            words = "Ignores the foe's Def and Res"
        elif first[0] == '相手の守備' and first[2].startswith('cond'):
            words = "Halves the foe's Def (or Res, against magic)"
        elif first[0] == 'ユニット攻撃力':
            v = first[2]
            words = {'(力+魔力)/2': "Its user's attack is (Str + Mag) / 2", '力 * 0.5': "Its user's attack is Str / 2",
                     '技': "Its user's attack is Dex", '力': "Its user's attack is Str", '0': "Its user's attack is 0: only its Mt counts"}.get(v)
        elif first[0] == '命中値' and first[1] == '=' and '技+力+体格' in first[2]:
            words = "Its hit is its user's Dex + Str + Bld + half its Lck + its Hit and the support bonus, 10 less for each tile past 3"
        elif first[0] == '回復' and 'ダメージ' in first[2]:
            words = 'Heals its user by half the damage it deals'
        elif first[0] == '威力' and first[1] == '+' and first[2] in ('魔力 / 3', '速さ / 3'):
            words = f"Mt + a third of its user's {'Mag' if first[2].startswith('魔力') else 'Spd'}"
        elif first == ('武器攻撃力', '*', '1.5'):
            words = f'Mt x1.5 {when}'.strip()
        elif first[0] == '武器攻撃力' and first[1] == '+' and 'リベラシオン改_対象' in cond:
            words = f"Mt +{first[2]} against Fell Xenologue's final foe"
        elif first[0] == '回避値' and first[1] == '+':
            words = f'Avo +{first[2]} {when}'.strip()
        elif first == ('取得経験', '*', '2'):
            words = 'Doubles the EXP its user earns'
        elif first[0] == '攻撃属性' and first[2].startswith('comp('):
            words = "Strikes the lower of the foe's Def and Res"
        elif first == ('エンゲージカウント', '+', '1') and '相手の生存 == 0' in cond:
            words = "Fills its user's engage meter by 1 when its user starts the fight and defeats the foe"
        elif s.get('AroundName') == '相手のエンゲージカウント' and '相手の生存 == 0' in cond:
            words = "Fills the adjacent allies' engage meters by 1 when its user starts the fight and defeats the foe"
        elif acts == [('相手の手番回数', '=', '0')]:
            words = f"The foe can't counterattack {when}".strip()
        elif 'SID_増強無効化' in D.flag_list(s.get('GiveSids', '')):
            words = "After combat, the foe's stat bonuses are nullified for a turn"
        elif first[0] == '相手のダメージ' and first[1] == '+' and '相手の魔防 - 相手の守備' in first[2]:
            words = "Adds the foe's Res minus its Def to the damage, where that's above 0"
        elif first == ('攻撃速度', '+', '5'):
            words = 'Attack speed +5'
        elif first == ('相手の威力', '+', '5') and not give:
            words = "Foes' attacks against its user deal 5 more damage"
        elif sid == 'SID_牙呪':
            words = "When its user starts the fight and hits, the foe's max HP falls by 5 after combat (to -20 at most)"
        elif any(skills.get(g, {}).get('OverlapTerrain') == 'TID_瘴気' for g in D.flag_list(s.get('GiveSids', ''))):
            words = "Leaves miasma on the foe's tile"
        elif any(g in STATUSES for g in D.flag_list(s.get('GiveSids', ''))) and s.get('Timing') == '11':
            what = next(STATUSES[g] for g in D.flag_list(s['GiveSids']) if g in STATUSES)
            chance = 'a 50% chance it ' if 'スキル確率(50)' in cond else ''
            always = ' (always during Let Fly)' if '全弾発射中' in cond else ''
            words = f'{chance}{what} the foe it hits{always}'
            words = f'{when[0].upper() + when[1:]}, {words}' if when else words[0].upper() + words[1:]
        elif sid in STATUSES and give:
            words = f'{STATUSES[sid][0].upper() + STATUSES[sid][1:]} the foe it hits'
        elif s.get('Timing') == '27' and D.flag_list(s.get('GiveSids', '')):
            words = phase_start_words(s, skills)
        elif s['Help'] and D.text(s['Help']):
            words = ' '.join(D.text(s['Help']).split())
        if words:
            out.append(words)
        # The skills it syncs with act with it (SID_スマッシュ's no follow-up, the blasts' hit and Let Fly rules).
        sync_rules, sync_eff = skill_rules(D.flag_list(s.get('SyncSids', '')), skills, give, seen)
        out += [r for r in sync_rules if r not in out]
        effective += sync_eff
    return out, effective


def phase_start_words(s, skills):
    """The Order of Heroes weapons' skills (Timing 27: at the start of the phase): a condition on its user's HP, what the skill it gives
    does for the turn."""
    import re
    m = re.match(r'HP\*100 <= MaxHP \* (\d+)', s.get('Condition', ''))
    when = f"At the start of its user's phase, with its HP at {m.group(1)}% or less" if m else "At the start of its user's phase"
    eff = skills.get(D.flag_list(s['GiveSids'])[0], {})
    acts = acts_of(eff) if eff else []
    if acts and acts[0][0] == '攻撃力':
        sign = '-' if acts[0][1] == '-' else '+'
        target = 'adjacent foes get' if int(s['Flag'] or 0) & 16384 and sign == '-' else 'it gets'
        return f'{when}: {target} Atk {sign}{acts[0][2]} for the turn'
    move = eff.get('EnhanceValue.Move') if eff else None
    if move not in (None, '', '0'):
        return f'{when}: Mov +{move} for the turn'
    return None


def staff_effect(r, skills):
    """A staff's effect from its UseType (App.ItemData's use types), its Power (the healing), its Distance (Warp, Rewarp, Illume) and
    the area flag (App.ItemData.Flags RangeTarget, 524288: every ally in range)."""
    use, power, dist = int(r['UseType'] or 0), int(r['Power'] or 0), int(r['Distance'] or 0)
    area = int(r['Flag'] or 0) & 524288
    rng = int(r['RangeO'] or 0)
    if use == 2:
        return (f'Restores HP to every ally within {rng} spaces; healing power {power}.' if area
                else f"Restores an ally's HP; healing power {power}.")
    if use == 3:
        return f'Restores HP and cures status effects for every ally within {rng} spaces; healing power {power}.'
    words = {
        18: "Cures an ally's status effects.",
        5: f'Moves an adjacent ally up to {dist} spaces away.',
        8: f'Moves its user up to {dist} spaces away.',
        6: 'Brings an ally in range to a space beside its user.',
        27: 'Brings a foe in range to a space beside its user.',
        16: f'Lights a {dist}-space radius around its user, one space less each turn.',
        9: "The foe can't move for a turn.",
        11: "The foe can't use tomes or staves for a turn.",
        26: 'Makes one space impassable for a turn.',
        29: 'Breaks the foe.',
        7: "Fills every ally's engage meter.",
    }.get(use)
    if use == 31:
        given = skill_rules(D.flag_list(r['GiveSids']) or ['SID_マジックシールド'], skills)[0]
        return f'Allies within {rng} spaces deal back half the magic damage they take, for a turn.'
    return words


def surge_words(r):
    """The Enchanter's Weapon Surge or Item Surge with this item (AddTarget, AddSids, AddHelp: an Expansion Pass class)."""
    help_text = D.text(r['AddHelp']) if r['AddHelp'] else None
    return ' '.join(help_text.split()) if help_text else None


def equip_rule(cond, kind):
    """Who may use an item with an equip condition: your units whose person records hold the skill, or the classes that have it."""
    if not cond:
        return None
    persons = [D.text(p['Name']) for p in D.rows('person') if p['Pid'] in YOUR_PERSONS and cond in D.flag_list(p['CommonSids'])]
    jobs = sorted({D.text(j['Name']) for j in D.rows('job') if cond in D.flag_list(j['Skills']) and j['Name']})
    verb = 'fire it' if kind == 9 and 'Mage Cannoneer' in jobs else 'wield it'
    if persons:
        return f"Only {', '.join(persons[:-1]) + ' and ' + persons[-1] if len(persons) > 1 else persons[0]} can {verb}"
    if jobs:
        return f"Only {'an' if jobs[0][0] in 'AEIOU' else 'a'} {' or '.join(jobs)} can {verb}"
    return None


def main():
    skills = {r['Sid']: r for r in D.rows('skill')}
    weapons = []
    for n, r in enumerate(D.rows('item')):
        kind = int(r['Kind'] or 0)
        if kind not in CATEGORIES or not r['Name']:
            continue
        name = D.item_label(r['Iid'])
        if not name:
            continue
        flags = int(r['Flag'] or 0)
        rules, effective = skill_rules(D.flag_list(r['EquipSids']) + D.flag_list(r['PassiveSids']), skills)
        # A staff's own status is its effect (Freeze, Silence), not a rule.
        given, _ = skill_rules(D.flag_list(r['GiveSids']), skills, give=True) if kind != 7 else ([], [])
        if flags & ENGAGE:
            # App.ItemData.Flags Engage: an emblem's weapon, in its user's hands only while engaged with that emblem.
            rules.insert(0, 'An engage weapon: wielded only while engaged with its emblem')
        who = equip_rule(r['EquipCondition'], kind)
        if who:
            rules.insert(0, who)
        if flags & INVERT:
            rules.append('Turns the triangle around: beats lances and loses to axes')
        if flags & CAN_USE and kind != 7:
            rules.append("Can be eaten from the item menu instead, restoring its user's HP; eaten, it's gone (its help text)")
        lo, hi = int(r['RangeI'] or 0), int(r['RangeO'] or 0)
        w = {
            'id': f'fe17-{n}', 'name': name, 'romId': n, 'iid': r['Iid'], 'category': CATEGORIES[kind],
            'rank': r['WeaponLevel'] or '', 'range': str(lo) if lo == hi else f'{lo}-{hi}',
            'mt': int(r['Power'] or 0), 'hit': int(r['Hit'] or 0), 'crit': int(r['Critical'] or 0), 'wt': int(r['Weight'] or 0),
            'uses': int(r['Endurance']) if kind == 7 and int(r['Endurance'] or 255) != 255 else None,
            # An engage weapon is never in a unit's items, so never sold: no price.
            'worth': None if flags & ENGAGE else int(r['Price'] or 0), 'effective': effective, 'rules': rules + given,
        }
        # Hit 255 with a never-miss skill (Surge, Elsurge: SID_必中): it never misses, so no number (the user's call, 2026-12-14).
        if w['hit'] == 255 and 'Never misses' in w['rules']:
            del w['hit']
        if kind == 7:
            del w['crit']
            effect = staff_effect(r, skills)
            if effect:
                w['effect'] = effect
            if int(r['Hit'] or 100) < 100 and int(r['UseType'] or 0) in (9, 11, 27, 29):
                # The interference staves (calculator.xml 妨害杖命中値計算 against 妨害杖回避値計算).
                w['rules'].append(f"Hits at its user's Mag + Dex + {r['Hit']} against the foe's (Res x 3 + Lck) / 2 + its terrain's Avo")
            if r['RodExp'] not in ('', '0'):
                w['exp'] = int(r['RodExp'])
        if flags & REVERSE_ATTRIBUTE and kind not in (6, 7):
            w['magic'] = True
        if flags & RARITY and not flags & ENGAGE:
            w['unsellable'] = True
        surge = surge_words(r)
        if surge and int(r['AddTarget'] or 0) == 3:
            w['surge'] = surge
        stats = {key: int(r[f]) for f, key in STAT_FIELDS if r[f] not in ('', '0')}
        if stats:
            w['stats'] = stats
        if flags & ONLY_ENEMY:
            w['onlyEnemy'] = True
        if flags & ENGAGE:
            w['engage'] = True
        if any(r['Iid'][4:].startswith(e + '_') for e in D._emblems()):
            # An emblem's weapon by its id (IID_マルス_レイピア): the engage weapons and the copies foes' emblems carry (..._通常).
            w['emblem'] = True
        elif kind in ENGRAVABLE and r['EquipCondition'] != BLAST:
            # App.UnitItem.CanEngrave: the item's m_IsWeapon (App.ItemData.OnBuild: kinds 1-6, 8 and 9; never a staff) and not
            # IsBullet (Flags 0x8000000, which OnBuild sets for the Mage Cannoneers' blasts). An engage weapon is never in a unit's items.
            w['engrave'] = True
        if r['EquipCondition'] == BLAST:
            w['blast'] = True
        weapons.append(w)
    write_refine(weapons)
    lines = ["import type { ChapterWeapon } from '../../components/ChapterWeapons'", '', '/*',
             " * GENERATED by scripts/build-fe17-items.py from Fire Emblem Engage's own item table (item.xml), named from its English text.",
             ' * Do not edit by hand.', ' */',
             'export const FE17_WEAPONS: (ChapterWeapon & { iid: string; onlyEnemy?: true; engage?: true; emblem?: true; engrave?: true; '
             'blast?: true; surge?: string })[] = [']
    lines += ['  ' + json.dumps(w, ensure_ascii=False) + ',' for w in weapons]
    lines.append(']')
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(lines) + '\n')
    print(f'wrote {OUT}: {len(weapons)} weapons')
    write_items(skills)


ITEMS_OUT = os.path.join(os.path.dirname(OUT), 'fe17Items.ts')
# item.xml's non-weapon items (Kind 10) the Items tab lists, by their use type: healing and curing, the stat boosters (21: their
# Enhance numbers added for good), the tonics (22: for the battle), the SP books (42), the seals (23, 24) and the Expansion Pass's two
# class items (40, 41). Left out: meals (the packed meals, ingredients, gifts), fishing rods, ores, engage weapon materials, Bond
# Fragments, gold and the key items (Kind 13: the Pact Ring, the Time Crystal, the Silver Card).
ITEM_USES = {2: 'Consumable', 30: 'Consumable', 31: 'Consumable', 19: 'Consumable', 22: 'Consumable', 42: 'Consumable',
             21: 'Stat booster', 23: 'Seal', 24: 'Seal', 40: 'Seal', 41: 'Seal'}
MEALS = 131072   # App.ItemData.Flags: the packed meals (お弁当), which the Items rule leaves out with every meal
PASS_SEALS = {40: 'Enchanter', 41: 'Mage Cannoneer'}


def item_effect(r, skills):
    use, power = int(r['UseType'] or 0), int(r['Power'] or 0)
    stats = [(STAT_WORDS[f.split('.')[1]], int(r[f])) for f in r if f.startswith('Enhance.') and r[f] not in ('', '0')]
    if use == 2:
        return f'Restores {power} HP.'
    if use == 30:
        return f'Restores {power} HP and cures poison.'
    if use == 31:
        s = skills.get('SID_聖水効果', {})
        res, life = s.get('EnhanceValue.Mdef', '7'), s.get('Life', '7')
        return f"Raises its user's Res by {res}, 1 less each turn ({life} turns)."
    if use == 19:
        return 'Lights a 7-space radius around its user, one space less each turn (its help text).'
    if use == 21:
        return ' '.join(f"Raises its user's {w} by {v} for good." for w, v in stats)
    if use == 22:
        return ' '.join(f"Raises its user's {w} by {v} until the end of the battle." for w, v in stats)
    if use == 42:
        return f'Gives its user {power * 10:,} SP.'
    if use == 23:
        return "Changes its user into an advanced class (its help text)."
    if use == 24:
        return ('Changes its user into another class of the same tier, or sets its level in its class back from the top to 1 '
                '(its help text).')
    if use in PASS_SEALS:
        return (f'Changes its user into the {PASS_SEALS[use]} class: from a base or special class at Lv 10 or more, from an advanced '
                'class at any level.')
    return None


def write_items(skills):
    out = []
    for n, r in enumerate(D.rows('item')):
        if r['Kind'] != '10' or not r['Name']:
            continue
        use = int(r['UseType'] or 0)
        if use not in ITEM_USES or int(r['Flag'] or 0) & MEALS:
            continue
        name = D.text(r['Name'])
        e = {'id': f'fe17-item-{n}', 'name': name, 'romId': n, 'iid': r['Iid'], 'category': ITEM_USES[use], 'rank': '', 'range': '',
             'rules': [], 'uses': int(r['Endurance']) if int(r['Endurance'] or 255) != 255 else None, 'worth': int(r['Price'] or 0),
             'effect': item_effect(r, skills)}
        surge = surge_words(r)
        if surge:
            e['surge'] = surge
        if use in PASS_SEALS:
            e['pass'] = True
        out.append(e)
    lines = ["import type { ChapterWeapon } from '../../components/ChapterWeapons'", '', '/*',
             " * GENERATED by scripts/build-fe17-items.py from Fire Emblem Engage's own item table (item.xml). Do not edit by hand.", ' */',
             'export const FE17_ITEMS: (ChapterWeapon & { iid: string; surge?: string; pass?: true })[] = [']
    lines += ['  ' + json.dumps(e, ensure_ascii=False) + ',' for e in out]
    lines.append(']')
    with open(ITEMS_OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(lines) + '\n')
    print(f'wrote {ITEMS_OUT}: {len(out)} items')


def write_refine(weapons):
    """Each weapon's refining (item.xml sheet 錬成: a weapon's `RID_` table, the item's id with IID_ for RID_, App.ItemRefineData.Iid2Rid):
    five levels, each its Mt, Wt, Hit and Crit added in all at that level (App.UnitItem.GetPower adds the level's row to the item's)
    and the ore and gold the step to it costs (the next level's row: App.UnitItem.GetNextRefineData). The smithy opens once the
    chapter its facility names is cleared (hubarea.xml), so from the next."""
    tables, rid = {}, None
    for r in D.rows('item', '錬成'):
        if r['Rid']:
            rid = r['Rid']
            tables[rid] = []
            continue
        tables[rid].append(r)
    out = {}
    for w in weapons:
        rows = tables.get('RID_' + w['iid'][4:])
        if not rows:
            continue
        out[w['id']] = [{'mt': w['mt'] + int(r['Power'] or 0), 'hit': w.get('hit', 0) + int(r['Hit'] or 0),
                         'crit': w.get('crit', 0) + int(r['Critical'] or 0), 'wt': w['wt'] + int(r['Weight'] or 0),
                         'iron': int(r['Iron'] or 0), 'steel': int(r['Steel'] or 0), 'silver': int(r['Silver'] or 0),
                         'gold': int(r['Price'] or 0)} for r in rows]
    opens = next(r['ConditionCID'] for r in D.rows('hubarea', 1) if r['AID'] == SMITHY).replace('CID_', '')
    story = ['M%03d' % k for k in range(27)]
    at = 'fe17-' + story[story.index(opens) + 1].lower()
    lines = ['/*', " * GENERATED by scripts/build-fe17-items.py from Fire Emblem Engage's refining table (item.xml, sheet 錬成). Do not edit by",
             ' * hand.', ' */', '',
             "/** The chapter the Somniel's smithy is first open before: its facility opens once the chapter before is cleared (hubarea.xml). */",
             f"export const FE17_SMITHY_OPENS = '{at}'", '',
             '/** Each refinable weapon (by id): its five levels, the stats it has at each and the ore and gold the step to it costs. */',
             'export const FE17_REFINE: Record<string, { mt: number; hit: number; crit: number; wt: number; iron: number; steel: number; '
             'silver: number; gold: number }[]> = {']
    lines += [f"  '{k}': {json.dumps(v)}," for k, v in out.items()]
    lines.append('}')
    with open(REFINE_OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(lines) + '\n')
    print(f'wrote {REFINE_OUT}: {len(out)} refinable weapons, smithy from {at}')


if __name__ == '__main__':
    main()
