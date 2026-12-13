"""
Echoes: Shadows of Valentia's downloadable content, which isn't in the user's files (no DLC owned): transcribed from Fire Emblem Wiki
(fireemblemwiki.org: "Downloadable content in Fire Emblem Echoes: Shadows of Valentia", each weapon's page and each DLC map's page).
Replace with the game's own DLC files once they can be read.

Each weapon: its base stats, its forge stars as the wiki gives them (each star's totals and its "worth": the weapon's mark value plus
every star's cost so far, which matches the cartridge's own forge lists for the Steel Lance and the Blessed Lance), the combat arts it
teaches by their English names with the SP the wiki gives (scripts/build-fe15-items.py takes each art's numbers from the cartridge's
Skill.bin and checks the SP against its mastery), and the passive skills it grants. The three arts no cartridge table has are here
in full. Where each turns up: `REWARDS`; what the two treasure dungeons' pots and foes can give: `DUNGEON_ITEMS`.
"""

# The DLC is played from the world map's Connect menu, which first opens in Act 1 (Prima Games' and Twinfinite's guides).
OPENS_AT = 'fe15-1-1'

# name: category, range, (Mt, Wt, Hit, Crit), worth in (silver, gold) marks, stars [(Mt, Wt, Hit, Crit, worth)], arts [(name, SP)],
# passive skills, stat bonuses.
WEAPONS = {
    "Fernand's Lance": dict(category='Lance', range='1', base=(3, 1, 90, 0), worth=(20, 0),
                            stars=[(4, 1, 90, 0, (50, 0)), (5, 1, 90, 0, (120, 0)), (5, 1, 90, 5, (240, 0)), (6, 1, 90, 5, (240, 1)),
                                   (9, 1, 90, 15, (240, 3))],
                            arts=[('Longearche', 20), ('Penetrate', 10), ('Windsweep', 25)]),
    "Clair's Lance": dict(category='Lance', range='1', base=(2, 0, 90, 0), worth=(50, 0),
                          stars=[(3, 0, 90, 0, (50, 1)), (4, 0, 90, 0, (50, 2)), (5, 0, 90, 0, (50, 3)), (7, -1, 100, 0, (50, 5))],
                          arts=[('Mistdancer', 20)], passive=['Anti-Terrors'], stats={'res': 5}),
    "Clive's Lance": dict(category='Lance', range='1', base=(5, 2, 80, 0), worth=(30, 0),
                          stars=[(6, 2, 80, 0, (80, 0)), (7, 2, 80, 0, (200, 0)), (8, 2, 80, 0, (400, 0)), (9, 2, 80, 0, (400, 1)),
                                 (10, 2, 85, 0, (400, 3)), (13, 2, 90, 0, (400, 6))],
                          arts=[('Wrath Strike', 10), ('Armorcrush', 15), ('Lunge', 10)]),
    "Trainee's Lance": dict(category='Lance', range='1', base=(2, 0, 100, 0), worth=(20, 0),
                            stars=[(3, 0, 100, 0, (40, 0)), (4, 0, 100, 0, (90, 0)), (4, 0, 110, 0, (180, 0)), (5, 0, 110, 0, (320, 0)),
                                   (8, 0, 120, 0, (320, 1))],
                            arts=[('Solo Triangle Attack', 20)]),
    'Wayward Lance': dict(category='Lance', range='1', base=(3, 2, 70, 20), worth=(30, 0),
                          stars=[(4, 2, 70, 20, (60, 0)), (5, 2, 70, 20, (130, 0)), (6, 2, 70, 20, (250, 0)), (7, 2, 70, 20, (430, 0)),
                                 (10, 1, 70, 30, (430, 2))],
                          arts=[('Heaven or Hell', 20)]),
    "Python's Bow": dict(category='Bow', range='2–3', base=(2, 3, 80, 0), worth=(20, 0),
                         stars=[(3, 3, 80, 0, (60, 0)), (4, 3, 80, 0, (150, 0)), (5, 3, 80, 5, (300, 0)), (7, 3, 80, 10, (300, 2)),
                                (9, 3, 80, 20, (300, 4))],
                         arts=[('Curved Shot', 15), ('Heavy Draw', 20), ('Encloser', 20)], passive=['Anti-Fliers']),
    "Warrior's Sword": dict(category='Sword', range='1', base=(6, 2, 80, 20), worth=(30, 0),
                            stars=[(7, 2, 80, 20, (60, 0)), (7, 2, 85, 20, (130, 0)), (8, 2, 85, 20, (250, 0)), (10, 2, 100, 20, (250, 2))],
                            arts=[('Armor Disruptor', 15)]),
    "Lukas's Shield": dict(category='Shield', range='', wt=3, worth=(20, 0), stats={'def': 5},
                           arts=[('Swap', 5), ('Shove', 10), ('Defensive', 15)]),
}

# The arts only the DLC weapons teach (Fire Emblem Wiki's pages; `effect` is the game's help text the wiki quotes, or for Solo
# Triangle Attack, whose help text says nothing of what it does, the wiki's note).
NEW_ARTS = {
    'Armor Disruptor': {'name': 'Armor Disruptor', 'mastery': 15, 'hp': 5, 'mt': 5, 'hit': 30, 'crit': 10, 'effective': ['armour'],
                        'effect': 'Effective against armored units. Increases hit rate.'},
    'Heaven or Hell': {'name': 'Heaven or Hell', 'mastery': 20, 'hp': 4, 'hit': -30, 'crit': 30, 'strikes': 2,
                       'effect': 'Deals two strikes which either yield criticals or miss.'},
    'Solo Triangle Attack': {'name': 'Solo Triangle Attack', 'mastery': 20, 'hp': 5, 'strikes': 3, 'effect': 'Strikes three times.'},
}

# Where each turns up: (pack, DLC map, how). All once only (the first clear or recruitment).
REWARDS = {
    "Fernand's Lance": ('Rise of the Deliverance', 'Battle of Zofia Harbor', 'clear it with no casualties'),
    "Python's Bow": ('Rise of the Deliverance', 'Outpost Rescue', 'clear it with every ally rescued'),
    "Clair's Lance": ('Rise of the Deliverance', 'Flight from the Ruins', 'clear it'),
    "Clive's Lance": ('Rise of the Deliverance', 'Siege of Zofia Castle', 'clear it with no casualties'),
    "Lukas's Shield": ('Rise of the Deliverance', 'Siege of Zofia Castle', 'clear it with no casualties'),
    "Trainee's Lance": ('Cipher Companions', 'Cipher Legends I', 'given when Emma is recruited at its end'),
    'Wayward Lance': ('Cipher Companions', 'Cipher Legends I', 'given when Randal is recruited at its end'),
    "Warrior's Sword": ('Cipher Companions', 'Cipher Legends II', 'given when Yuzu is recruited at its end'),
}

# The two treasure dungeons (DLC maps played again and again): their pots, small, medium and large, each give a random item, and some
# of their foes carry one in place of their own (Fire Emblem Wiki's dungeon pages, which give no list).
DUNGEONS = {'astral': ('The Astral Temple', 'Fledgling Warriors'), 'sanctum': ('The Inner Sanctum', 'Undaunted Heroes')}
# The weapons each can give, from each weapon's page on Fire Emblem Wiki: the chance in a small, a medium and a large pot (None: never
# in it), and True where some of the dungeon's foes may carry it. The Blessed Bow is in the drop table at 0% (its page), so not here.
DUNGEON_ITEMS = {
    'Angel Ring': {'astral': (None, 0.08, None), 'sanctum': (None, 0.08, 0.78)},
    'Blessed Lance': {'astral': (0.66, 1.66, None), 'sanctum': (0.66, 1.66, 2.28)},
    'Blessed Ring': {'astral': (0.66, 1.66, None), 'sanctum': (0.66, 1.66, 2.28)},
    'Blessed Sword': {'astral': (0.66, 1.66, None), 'sanctum': (0.66, 1.66, 2.28)},
    'Brave Sword': {'astral': (0.66, 1.66, None), 'sanctum': (0.66, 1.66, 2.28)},
    'Coral Ring': {'astral': (0.66, 1.66, None), 'sanctum': (0.66, 1.66, 2.28)},
    'Devil Axe': {'astral': (None, 0.08, None), 'sanctum': (None, 0.08, 0.78)},
    'Dracoshield': {'sanctum': (None, None, 0.13)},
    'Emperor Lance': {'astral': (0.07, 0.66, None), 'sanctum': (0.07, 0.66, 1.63)},
    'Emperor Shield': {'astral': (0.07, 0.66, None), 'sanctum': (0.07, 0.66, 1.63)},
    'Gradivus': {'sanctum': (None, None, 0.13)},
    'Grimoire Ring': {'astral': (None, 0.08, None), 'sanctum': (None, 0.08, 0.78)},
    'Hexlock Shield': {'astral': (None, 0.08, None), 'sanctum': (None, 0.08, 0.78)},
    'Ilwoon': {'astral': (None, 0.08, None), 'sanctum': (None, 0.08, 0.78)},
    'Iron Bow': {'astral': (5.11, None, None), 'sanctum': (5.11, None, None)},
    'Iron Lance': {'astral': (5.11, None, None, True), 'sanctum': (5.11, None, None)},
    'Iron Shield': {'astral': (2.55, None, None, True), 'sanctum': (2.55, None, None)},
    'Iron Sword': {'astral': (5.11, None, None, True), 'sanctum': (5.11, None, None)},
    'Javelin': {'astral': (1.82, 2.82, None), 'sanctum': (1.82, 2.82, None)},
    'Killer Bow': {'astral': (None, 0.08, None), 'sanctum': (None, 0.08, 0.78)},
    'Ladyblade': {'astral': (0.07, 0.66, None), 'sanctum': (0.07, 0.66, 1.63)},
    'Leather Shield': {'astral': (5.11, None, None, True), 'sanctum': (5.11, None, None)},
    'Lightning Sword': {'astral': (0.66, 1.66, None), 'sanctum': (0.66, 1.66, 2.28)},
    'Longbow': {'astral': (0.07, 0.66, None), 'sanctum': (0.07, 0.66, 1.63)},
    'Mage Ring': {'astral': (None, 0.08, None), 'sanctum': (None, 0.08, 0.78)},
    'Mercurius': {'sanctum': (None, None, 0.13)},
    'Parthia': {'sanctum': (None, None, 0.13)},
    'Prayer Ring': {'astral': (0.07, 0.66, None), 'sanctum': (0.07, 0.66, 1.63)},
    'Radiant Bow': {'astral': (None, 0.08, None), 'sanctum': (None, 0.08, 0.78)},
    'Rapier': {'astral': (None, 0.08, None), 'sanctum': (None, 0.08, 0.78)},
    'Rhomphaia': {'astral': (None, 0.08, None), 'sanctum': (None, 0.08, 0.78)},
    'Ridersbane': {'astral': (0.66, 1.66, None), 'sanctum': (0.66, 1.66, 2.28, True)},
    'Saunion': {'astral': (None, 0.08, None), 'sanctum': (None, 0.08, 0.78)},
    'Shadow Sword': {'astral': (3.65, 5.65, None), 'sanctum': (3.65, 5.65, None)},
    'Silver Bow': {'astral': (0.07, 0.66, None), 'sanctum': (0.07, 0.66, 1.63)},
    'Silver Lance': {'astral': (0.07, 0.66, None), 'sanctum': (0.07, 0.66, 1.63)},
    'Silver Sword': {'astral': (0.07, 0.66, None), 'sanctum': (0.07, 0.66, 1.63)},
    'Speed Ring': {'astral': (None, 0.08, None), 'sanctum': (None, 0.08, 0.78)},
    'Splitting Axe': {'astral': (2.55, None, None, True), 'sanctum': (2.55, None, None)},
    'Steel Bow': {'astral': (3.65, 5.65, None), 'sanctum': (3.65, 5.65, None, True)},
    'Steel Lance': {'astral': (3.65, 5.65, None), 'sanctum': (3.65, 5.65, None, True)},
    'Steel Shield': {'astral': (3.65, 5.65, None), 'sanctum': (3.65, 5.65, None, True)},
    'Steel Sword': {'astral': (3.65, 5.65, None), 'sanctum': (3.65, 5.65, None, True)},
    'Zweihänder': {'astral': (0.07, 0.66, None), 'sanctum': (0.07, 0.66, 1.63)},
}

# The DLC's items the Items tab lists (Fire Emblem Wiki's DLC page, "Items"): the twelve Star Shards, each raising its holder's growths
# while equipped (the cartridge's level-up adds an equipped item's third stat set to the growths, 0x356238), which the two treasure
# dungeons' pots give at random (the wiki gives no chances), and the Star Jacinth, the Inner Sanctum's hermit's for all twelve and a
# Black Pearl. Growths in percent, by stat: HP, Atk, Skl, Spd, Lck, Def, Res.
_ALL = lambda n, res: {'hp': n, 'str': n, 'skl': n, 'spd': n, 'lck': n, 'def': n, 'res': res}  # noqa: E731
DLC_ITEMS = {
    'Aries Shard': {'lck': 40},
    'Taurus Shard': _ALL(5, 2),
    'Gemini Shard': {'str': 25, 'skl': -5, 'def': 20},
    'Cancer Shard': {'str': -10, 'def': 50},
    'Leo Shard': {'str': 50, 'def': -10},
    'Virgo Shard': {'str': 10, 'skl': 10, 'def': -10, 'res': 5},
    'Libra Shard': {'hp': -10, 'str': 5, 'skl': 5, 'spd': 40, 'lck': 10, 'res': -2},
    'Scorpio Shard': {'str': 20, 'skl': 20, 'spd': 10, 'lck': -10},
    'Sagittarius Shard': {'hp': -10, 'skl': 40, 'spd': -10},
    'Capricorn Shard': {'hp': 20, 'str': 15, 'skl': 5, 'spd': -10, 'def': 1},
    'Aquarius Shard': {'str': 15, 'skl': 15, 'spd': 10},
    'Pisces Shard': {'hp': 10, 'lck': 10, 'def': 10, 'res': 2},
    'Star Jacinth': _ALL(30, 5),
}
STAR_JACINTH = ('sanctum', 'given by its hermit for all twelve Star Shards and a Black Pearl')

# Mila's Bounty 1 to 5: free chapters sent by SpotPass, each a servant of Mila's gift (no battle). SpotPass closed with the 3DS's
# online services on April 8, 2024 (Nintendo's announcement), so, as Shadow Dragon's online shop, they're never a source: an item they
# gave that the game has another way to get says so (the Boots, the Taurus Shard); the Pitchfork, the Talisman and the Gold Purse they
# alone gave aren't listed.
SPOTPASS = {'Boots': 1, 'Taurus Shard': 3}
