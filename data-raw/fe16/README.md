# Fire Emblem: Three Houses (FE16) game files

Read from the user's own dumps in `Documents\FE Games\Switch dumps\NSP` (nxdumptool, from their console, keys in `~/.switch`): the
cartridge's base game (`[010055D009F78000][v0][BASE]`), the 1.2.0 update (`[010055D009F78800][v327680][UPD]`) and the six DLC
packages (`[010055D009F7900n][DLC]`). `scripts/fe16_extract.py` copies what the Armory reads into `data-raw/fe16/romfs/` and
`data-raw/fe16/dlc/` (git-ignored, never committed). Only data built from them is in the repo.

Field names follow the Three Houses Research Team's templates and tools (github.com/three-houses-research-team: `010-binary-templates`,
`bsic`), each checked against the files here; what they leave unknown is read in the program (`romfs/main.bin`, the update's `main`
NSO decompressed and relocated, loaded at 0).

## Containers

- **The update's RomFS** is a patch (NCA section crypt type 4, BKTR) over the base game's: a relocation table says which ranges of the
  merged image are the update's own and which the base's, and a subsection table gives each range of the update's data its counter
  generation (`scripts/switch_nsp.py`'s `patched_reader`). The merged image passes the RomFS's own SHA-256 hash tree (master hash and
  sampled data blocks).
- **The archive**: `DATA0.bin` indexes `DATA1.bin` in 32-byte records (u64 offset, u64 size, u64 stored size, u64 compressed); files
  go by number. A compressed file is Koei's chunked zlib: u32 chunk size (0x10000), u32 chunk count, u32 total, a u32 stored size per
  chunk, then from the next 0x80 boundary each chunk as u32 length + zlib stream (or, when compression wouldn't shrink it, the chunk as
  it is, its stored size its own length), each on a 0x80 boundary.
- **The update's files**: `patch4/INFO0.bin` lists the archive files it replaces (0x120-byte records: u64 number, u64 size, u64 stored
  size, u64 compressed, then the path of the replacement, `rom:/patch1/...` to `rom:/patch4/...`); `INFO1.bin` the files it adds
  (0x118 bytes: the same without the number); `INFO2.bin` the two counts. The paths name the files: 0 `msgdata.bin`, 6
  `fixed_data.bin`, 10 `fixed_stagedata.bin`, 11 `fixed_classdata.bin`, 12 `fixed_persondata.bin`, 22 `fixed_scenario.bin`, 30
  `fixed_shopdata.bin`, 83 on `common/scenario/bmap/SC00_00.bai`, 6341 on `nx/event/talk_event/script/TALK_EV00_000.bin` (the talk
  events), 8845 on `nx/event/talk_scinario/dat/SC00_00_B.dat` (the battles' talk lists)... (`romfs/<n>.bin` is file n as the game
  reads it, the update's copy where it has one.) The talk events the update adds (INFO1's TALK_EV05, Cindered Shadows', and
  TALK_EV06, the DLC paralogues') are copied as `romfs/TALK_EVxx_nnn.bin`; some INFO1 paths name a file no patch folder holds.
- **DLC**: each package has its own DATA0/DATA1, numbered 0-1059 on their own (not the base game's numbers); each number is filled by
  one package.
- **Data files** (`fe16_data.py`): u32 section count, then (u32 offset, u32 size) per section. A table section opens with 0x40 bytes:
  u32 magic 0x16121900, u32 record count, u32 record size; its records follow.
- **Text** (file 0): the same container, one section per language (0 Japanese, 1 English as the US release has it, 2 English (EU), ...),
  each four Koei `XL` tables: 'XL', u16 version, u16 size (low 16 bits), u16 columns, u16 count, u16 entry size, u32 header size, u32 -,
  then a u32 offset per string from the header's end, UTF-8 NUL-terminated. Table 1 (15397 strings) holds the names: person p at
  1157 + p, class c at 3453 + c, map m (the battle maps) at 957 + m, weapon w at 3756 + w and its description at 4256 + w, terrain t at
  5502 + t, and the global items from 1400 (the gifts, bait, seeds and ores) at 5056 + (item - 1400): 1464 Smithing Stone to 1471
  Venomstone, the forge's materials 64-71, so a chest's 1469 is Umbral Steel.

## Tables

- **Weapons** (`fixed_data.bin` section 0, 500 x 24 bytes): +2 / +3 its two effects' values, +4 an extra effect, +5 type (0 sword,
  1 lance, 2 axe, 3 bow, 4 gauntlets; crest stones and monster weapons too), +6 rank, +7 max range, +8 model, +9 crest (86 none), +10
  min range, +11 uses, +12 status it inflicts (96 none; 6 poison on the Venin weapons), +13 icon, +14 effective against (bits:
  1 infantry, 2 armour, 4 cavalry, 8 fliers, 16 dragons, 32 monsters), +15 0x40 broken, 0x80 crest stone, +16 Mt, +17 Hit, +18 Crit,
  +19 Wt, +20 / +21 two effects, +22 0x01 magic, 0x02 against Res, 0x04 leaves 1 HP, 0x08 not fliers, 0x10 no follow-up, 0x20 strikes
  twice (brave weapons and gauntlets), 0x40 / 0x80 relic. Weapon 0 is Unarmed; 1-5 the broken weapons; 6 the Iron Sword.
  Item numbers elsewhere are global: a weapon is its number + 10 (a person's starting items), + 11 in a unit's slots (0 there is empty).
- **Equipment and items** (`fixed_data.bin` section 5, 50 x 24 bytes, global 600 on; section 6, 200 x 24, global 1000 on; the program's
  lookup `0x40c420` finds a global number's record in sections 0, 5 and 6): +5 the record's type (0-4 the weapon kinds, 5-7 the spells
  in section 1, 8 equipment, 9 an item, 11 a meal), +13 its kind, the icon it shows (equipment: 0 shield, 1 ring, 2 staff, 3 gem;
  items: 4 potion, 5 seal, 6 gold, 7 torch, 8 key, 9 stat booster, 11 dragon sign, 12 and 13 meals), +22 flags (0x40 the regalia's
  icon: the relics, the Seiros and Ochain Shields, the Caduceus and Circe Staves, the house leaders' tokens, the dragon signs, the
  Crest Stone; 0x80 with it on the Crest relics: the Aegis Shield, Thyrsus, Rafail Gem, their Dark copies, the Fetters of Dromi). A
  number in none of the tables (the gifts and ores, 1400 on) gets the weapon table's first record (Unarmed).
- **Classes** (`fixed_classdata.bin` section 0, 100 x 118): +69 the class's tier (0 Noble and Commoner, 1 beginner, 2 intermediate,
  3 advanced, 4 master, 6 unique), +77 movement type, +78 the movement type dismounted, +79 its main weapon type (0 sword, 1 lance,
  2 axe, 3 bow, 4 gauntlets, 5 reason, 6 faith, 7 dark magic).
- **Persons** (`fixed_persondata.bin` section 0, 1201 x 80): +18 u16 the name shown (a person number: generic foes share names, person
  164's is 112, "Thief"), +26 its class, +32 its playable index (255 none: 0-36 are persons 0-36, 38-41 the Ashen Wolves 1040-1043,
  42 Aelfric 1044, 43 Jeritza 1045, 44 Anna 1046). Section 6 (45 x 14): the playable characters' starting items by that index (u16 -,
  then six global item numbers): Byleth an Iron Sword and a Vulnerary (1000), Edelgard an Iron Axe, Dimitri an Iron Lance, Claude an
  Iron Bow; record 43 is Jeritza's Scythe of Sariel, Silver Sword and Dark Seal (Fire Emblem Wiki's inventory for him), not person
  43's (Kostas).
- **Scenarios** (`fixed_scenario.bin` section 0, 100 x 46): +14 0-2, +15 chapter (23 a paralogue, 24 an auxiliary battle, 25 DLC),
  +31 the victory condition, +32 map (a battle map number), +33-35 the foes' level on Normal, Hard and Maddening, +36 bit 0 the
  battle's units are each house's own (set on the two mock battles and To War at Gronder, the only battles whose three unit tables
  differ, and on two unused stubs), +40-44 the defeat conditions (text 11906 + n): +41 the Black Eagles' (Silver Snow's from Chapter
  12), +42 the Blue Lions' (Azure Moon's), +43 the Golden Deer's (Verdant Wind's), +44 Crimson Flower's, 0 where that route never fights
  the battle; +40 a version without Byleth's fall. Scenario 0 is the Prologue, 1-11 Chapters 1-11 (all houses), 12-30 the other routes'
  Part II, 31-37 Crimson Flower's, 38-60 the paralogues, 61-85 the auxiliary battles, 86-99 the DLC's. The battle's title is text table
  1's string of the same number ("A Skirmish at Dawn").
- **The story's flow** (`fixed_flow.bin`, file 7): sections 0-3 are the routes as the scripts number them (0 Silver Snow, 1 Azure
  Moon, 2 Verdant Wind, 3 Crimson Flower), section 5 Cindered Shadows; 23 records of 40 bytes, record k chapter k, its +30 the battle
  fought (a scenario; 0xFF none). Crimson Flower plays 31-37 as Chapters 12-18; Silver Snow 12, 13, 14, 15, 16, 20, 22, 24, 26 and 28
  as 12-21 (its record 22 is empty: 21 chapters); Azure Moon 12-17, 21, 23, 25, 27 and 30 as 12-22; Verdant Wind 12-17, 20, 22, 24, 26
  and 29. Each route's chapters match Fire Emblem Wiki's route pages. Section 4 lists the paralogues (10 bytes: +2 and +4 the persons
  it's about, +8 the scenario).
  Section 1 (11 x 3): by weapon type (0 sword .. 4 gauntlets), the weapons a unit with no items is given: Iron, Steel, Silver.
- **Shops** (`fixed_shopdata.bin`, file 30, 13 sections; `fe16_data.shop_stock`). Each stock record names an item, its availability
  (0 not sold, 1 regular stock, 2 limited) and how many the shop holds at each of its levels (0xFF unlimited). The shops' update
  (`0x3de7b0`, which raises the level by the story's progress: the record `0x3d8620` returns names, at +0x19, one whose +9 is the
  level) sets a regular record's stock to its level's amount every time it runs and adds to a limited one only what a higher level
  brings (the armory at `0x3decd8`, the equipment and item shops in `0x3dcc50`: availability +0xc, stock by level from +0x10 and
  +0xd): a limited offer is a one-off, as Fire Emblem Wiki's marketplace page has it ('renewed each month for every item not listed
  as limited'). The shops counted, and how:
  - Section 0 the monastery's armory, weapons (20 bytes: +0 price, +8 u16 weapon, +12 availability, +16-18 stock by level); section 1
    its equipment (16 bytes: +8 u16 equipment, +12 availability, +13-15 stock): regular Leather, Iron and Steel Shields, a limited
    Silver Shield (its other records stock nothing at any level).
  - Section 2 the item shop (16 bytes, as section 1, global 1000 on): regular Vulnerary, Concoction, Antitoxin, Pure Water, Torch,
    Door and Chest Keys, Beginner, Intermediate and Advanced Seals; limited Elixirs and Master Seals (5 each).
  - Section 7 Anna's shop (8 bytes: +0 price, +4 the global item, +6 availability, +7 stock): regular Elixirs, Master Seals and Silver
    Shields; limited (one each) the nine stat boosters, the Hexlock Shield and the Accuracy, Critical, Evasion, Speed, Goddess and
    Prayer Rings. Every record matches Fire Emblem Wiki's item pages ('Anna's Shop (Limited: 1)', Master Seals unlimited).
  - Sections 9-11 the Abyss's Pagan Altar (the Expansion Pass; renown, not gold): weapons (20 bytes: +0 renown, +8 u16 weapon, +12
    availability, +15-17 stock; the weapon page's sources, read as the armory's are: Brave weapons, Killer and Venin weapons, the
    Blessed Lance and Bow, Devil weapons, Dragon Claws, the forged + weapons...), equipment and items (16 bytes: +4 renown, +8 u16, +10
    availability, +12-14 stock): regular
    Beginner, Intermediate and Advanced Seals, Door, Chest and Master Keys and Abyssian Exam Passes; limited Master Seals, the
    Talisman and Hexlock Shields, the six rings, Magic and Healing Staves. They match the wiki's Abyss page (Pagan Altar: 'Limited: 1'
    for the equipment, 'Limited: 5' for the Master Seals).
  - Section 6 the traveling merchants (6 bytes: +0 the global item, +2 0 the southern, 1 the eastern, 2 the dark merchant, +4
    availability, +5 stock) and section 12 (6 bytes, their first 30 goods again: +2 stock, +4 availability): gifts, seeds and ores
    only (global 1400 on), nothing a foe holds.
  - Cindered Shadows' marketplace in the Abyss sells the monastery's level-2 stock (the wiki's Abyss page); no table of its own was
    found, and it adds nothing.
  Section 3 is the Battalion Guild (below), 4 the forge, 5 not items (four groups of ten levels), 8 the Abyss's undertakings (renown 500
  to 6,000, the last two from Chapter 13).
- **Battalions** (`fixed_data.bin` section 11, 200 x 44; names at text 9096 + b): +6 u16 endurance, +8 Mag at level 1 and +9 its gain
  per level (tenths), +10 Phys, +11 Hit, +12 Crit, +13 Avo (+14 the same in every record), +15 Prot, +16 Res at level 1 (signed), +19
  to +25 the gains per level of Phys, Hit, Crit, Avo (twice), Prot and Res (tenths), +36 Cha (no gain), +38 the Authority rank it needs
  (0 E to 4 A), +39 its gambit, +40 its kind (bits 1 infantry, 2 armored, 4 cavalry, 8 flying; 0x40 / 0x80 the soldiers' models).
  +17, +18 and +26 to +35 are 0 in every record. A stat at level L is level 1's plus (L - 1) x the gain, the fraction dropped: every
  record's level 1 and level 5 match Serenes Forest's tables (Jeralt's Mercenaries' Avoid 5, 7, 10, 12, 15, Fire Emblem Wiki's own
  example), but for three names the game uses twice (Gaspard Knights, Reaper Knights, Duscur Infantry), where Serenes lists the
  second record (the foes' copy, `fe16_data.battalion_label`: 'Reaper Knights (143)'), and the foes' Phantasmal Wyvern Co. (Prot 2,
  Res 0 in the file; Serenes swaps them).
- **Gambits** (`fixed_data.bin` section 3, 80 x 24 in a weapon's layout; names at text 6614 + g, help text at 6914 + g): +7 max range,
  +10 min range, +12 a status it gives (96 none), +14 effective against (the weapons' bits), +16 Mt, +17 Hit, +22 bit 0 magic (against
  Rsl). Section 8 (80 x 13): +6 what it is (0-4 attacks of kinds, 5 support, 6 healing: Resonant White Magic), +7 uses, +10 its area's
  shape (1 the four tiles around the target, 2 a triangle, 3 a line of two, 5 the twelve tiles within two of the target, 6 a line of
  four, 7 three across, 8 five across and two deep, 12 three across and two deep). Every Mt, Hit, range and use count is Fire Emblem
  Wiki's (its gambit pages); Battleground Café, a support in the data (+6 5: allies gain Str +4), the wiki draws with the attack icon.
  Section 4 (60 x 24) is the combat arts (global 7000 on; the gambits are 6000 on, `0x40c420`).
- **The Battalion Guild** (`fixed_shopdata.bin` section 3, 200 x 20): +0 price, +4 a fifth of it (not shown), +8 u16 the battalion, +12
  a quest or event it waits for (0xFF in every record: none, `0x407c60`), +13 2 (limited), +15 the routes whose guild offers it, +16-18
  how many at the guild's levels 1-3. The menu (`0x244350`, `0x2d6500`) shows a record when +15 holds bit 1 << the route the scripts
  number (0 Silver Snow, 1 Azure Moon, 2 Verdant Wind, 3 Crimson Flower; in White Clouds the house's, the Black Eagles' 0; route 4,
  Cindered Shadows, skips the check). The guild's level is the month's (`fixed_lobby_common.bin`, file 24, section 0: 100 x 12, +11),
  the month being each chapter's (`fixed_flow.bin` +25; 255 and anything from 100 read as month 0), raised when a month's is higher
  and never lowered (`0x3de7b0`): 0 for Chapters 1-2, 1 from Chapter 3, 2 from Chapter 8, 3 from month 13 on (Crimson Flower's
  Chapter 12, the other routes' Chapter 14). On a raise a limited record gains only what the new level's column adds to the old one's
  (`0x3dea04`); every sold record is limited with one at its first level and the same after, so each battalion is hired once. Records
  with no stock (+16-18 0) aren't sold: the quest and paralogue battalions. Matches Fire Emblem Wiki's battalion pages (Church of
  Seiros Soldiers from Chapter 3, Seiros Brawlers from Chapter 8, the Holy Knights of Seiros and the Macuil Evil Repelling Co. from
  Chapter 14 on Silver Snow, Azure Moon and Verdant Wind, the Blue Lion Knights from Azure Moon's 14), but for the Church of Seiros
  Soldiers' 'another one is available starting Chapter 8', which the code doesn't give (its column stays 1).
- **Terrain** (`fixed_stagedata.bin` section 0, 128 x 14): +4 Prt, +5 Rsl, +6 Avoid (signed), +7 HP healed per turn in percent (signed:
  a loss), +8 a breakable's HP, +10 its cost category (a column of section 1: 16 movement types x 16 categories, 255 impassable).
- **Map objects** (`fixed_gimmick.bin`, file 16, section 0: 100 x 7 bytes; `fe16_data.gimmick`): +0/+1 and +4/+5 a tile as y, x (rows from
  the top), +2 the battle map, +3 a kind, +6 bit 0 whether the record asks for the tile changed. The scripts' CheckLeverActivated (510:
  negated, a record) is true when the record's map is the battle's and its tile (+5, +4) has its changed state (the program's tile +0x24
  bit 0) as +6 bit 0 asks (`0x544878`): Search for the Chalice's 84 and 85 are its western (grid (0, 28)) and central (9, 29) Magic Seals,
  terrain 108, as Fire Emblem Wiki has them ('Upon using the Spellbreak Key on the western Magic Seal').

## Battles

- **Grids** (archive files 365 on: map m is 365 + m): u16 0, u16 0xFE17, then the playable area's bounds as u8 x1, y1, x2, y2 in
  half-tiles (the size is (x2 - x1) / 2 by (y2 - y1) / 2), then 32 x 32 tiles of two bytes, rows from the top: the terrain at the
  start, and the terrain after the tile changes (a door opened, a wall broken, a bridge laid).
- **Chests and doors** (`SCxx_yy.bai`, `fe16_data.chests`): the header's bytes 4-6 count 4-byte records after each unit table (x, y,
  a state, 0: every one stands on a door, the Abyss's gates or a raised bridge), byte 7 the chests, 8-byte records after a table's
  4-byte ones: u16 the global item + 1, u8 x, u8 y (the grid's, rows from the top), u8 0, u8 0 or 16, u16 0. A battle whose tables
  are each house's own (+36 bit 0) has chests after every table, each house's (To War at Gronder: a Lampos Shield, the Blue Lions'
  Umbral Steel), any other after table 0 alone; every file's length checks out that way. Every chest record stands on a chest tile
  (terrain 46) but Conflict in the Holy Tomb's twenty, on the Crest Stones in its walls (the looters', below). They match Fire
  Emblem Wiki's chests: Chapter 13's Cursed Ashiya Sword and Axe of Ukonvasara, the Bow of Zoltan in The Great Bridge Coup (Crimson
  Flower), Stand Strong at Shambhala and Assault on Enbarr, the Axe of Zoltan in The Enbarr Infiltration.
- **Units** (`SCxx_yy.bai`, the first of each scenario's two files from 83): u32 0x2717, two u32, then three u32 offsets (from 0x18)
  of three tables of 100 records of 44 bytes, one per house (Black Eagles, Blue Lions, Golden Deer): +0 u16 person + 1, +4 u16 class
  + 1, +6 six u16 item slots (global + 1), +18 u16 which slots drop, +20 five abilities + 1, +25 x, +26 y, +27 facing, +28 a fixed level
  (0: the scenario's), +29 army (0 yours, 1 enemy, 2 green, 3 a third army, 4 none), +30 1 placed only by the script, +31 movement,
  +33 rank (0 the commander, 1 or 2 a sub-commander, 3 the rest), +34 battalion
  + 1, +35 its level, +36 / +37 two spells + 1, +38 a combat art, +39 gender. A script names a unit as table x 100 + record.
  A unit of no army (4) never appears, even where an event places it: Chapter 6 fields Fire Emblem Wiki's 26, 28 and 32 foes only
  without its one, and Chapter 1's two extra Player slots are of no army. The battles every house shares keep everything in table 0
  (the other two are blank), each house's leader a record of its own placed by the house's route.
- **Monsters cover a square of tiles**: a class whose +73 indexes the monster table (`fixed_classdata.bin` section 4, 80-byte rows:
  +4 its weapon, +52 its health bars, +56 its size less one) covers that many tiles on a side, its unit's tile the square's top-left (in
  the grid's own rows from the top: the square runs right and down). The size matches Fire Emblem Wiki's for every monster checked
  (Demonic Beast and Giant Crawler 2, the Immaculate One 3, the Hegemon Husk 1, 'taking up only one space'), and with the tile as
  the top-left every monster any battle places stands on ground it can enter (196 of size 2, 7 of size 3); every other corner fails.
  The health bars match Fire Emblem Wiki's for every monster checked (the Experimental Demonic Beast and Giant Wolf two, the Demonic
  Beast three, the Immaculate One four); the app draws them as pips along the bottom of the monster's marker.
- **Scripts** (`SCxx_yy.bsi`, the second): u32 magic, u32, u32 event count, ..., the event offsets from 0x38. Each event: number, a
  trigger (u32 kind and three parameters: 2000 a check after each action, 12000 the battle's start, 13000 your phase's start, 14000 any
  team's phase's start, 15000 a unit selected, 18000 the moment condition 400 tests (`Moments`)...), then conditions and actions, each a
  u32 code and its u32 arguments (`bsic`'s list; every battle script parses
  to its event's own counts). The difficulty is a condition (140: negated, 0 Normal / 1 Hard / 2 Maddening, how it compares: 0 <,
  1 <=, 2 ==, 3 >=, 4 >): the Prologue spawns Kostas and six Ruffians on Normal, and other records on Hard and Maddening. Counts kept
  by the script (CheckVariableValue) compare the same way.
- **The trigger's first parameter is a bit field**: 1 a group head (its events name it as their second parameter), 2 switched off. A
  switched-off event never runs, nor does an event in a switched-off group (each carries the bit too). Read from the data: left out,
  the battles field what Fire Emblem Wiki counts (Chapter 9's 4, 5 and 7 Demonic Beasts, where a switched-off opening event would
  place all nine; Chapter 1's five units of yours, where one would add two Player slots on Normal), and a condition inside one is the
  one `bsic` names 'RivalryoftheHousesUnused'. The check in the program isn't found yet.
- **Reinforcement points**: a unit record of rank 4, 5 or 6 isn't a unit but a point that sends a copy of itself every turn, every
  other turn or every third turn from the turn it's placed, until the script takes it off the map. Read from the data against Fire
  Emblem Wiki, not traced in the program (the loader gives these ranks no level change): Chapter 8's two rank-6 Commoners come 'every
  third turn starting turn 1' (the wiki's 14 villagers at the start, not the files' 16), Legend of the Lake's rank-6 soldiers, placed on
  turns 2, 3 and 4, repeat every third turn, Insurmountable's rank-5 Wyvern Riders come on odd-numbered turns on Normal and its rank-4
  ones every turn on Hard, and Protecting Garreg Mach's two rank-5 Falcon Knights come on odd turns until the fire attack. The copies
  come in two levels under the battle's (the wiki: Chapter 8's Lv 15 of 17, Insurmountable's Lv 29 of 31).
- **Who is in your army**: from Chapter 12 the scripts test 'is recruited' for the route's own students too (Chapter 13 brings each
  route's students back only if recruited), so the maps take each route's house students as in your army (Silver Snow's without
  Edelgard and Hubert) and show a student another house could have taken as a stand-in. CheckDeathStatus (negated, a slot, 4) asks
  whether the unit's person was lost before the battle (Chapter 13's Seteth joins unless he was): the maps take no one as lost.
  Who joins without a talk is the program's (0x3d7720, as a scenario ends): Flayn every house after scenario 6; after scenario 11
  Catherine, Cyril, Shamir and Seteth on Silver Snow, Seteth on Azure Moon and Verdant Wind if Flayn is yours, none on Crimson
  Flower; Gilbert at Azure Moon's time skip (0x3d91b0); Dedue leaves Azure Moon after scenario 12, only away if War for the Weak (scenario 43)
  was cleared, else lost, and The Great Bridge Coup brings him back on turn 2 unless he was lost (its events 49 and 50). The routes'
  armies (`ROUTE_ARMY`) hold them. At the time skip (0x3d91b0) a recruited Ashe leaves Silver Snow and Verdant Wind, a recruited
  Lorenz Silver Snow and Azure Moon (only the 'has joined' bit stays, so the battles test them 'recruited before the timeskip', not
  'is recruited': `LEFT_AT_TIMESKIP`); Ambush at Ailell and The Great Bridge Coup fight them, and defeating one runs PersuadeKill (the
  person, two talks: the menu's 'You can persuade ... to become your ally', text table 0 #483-485), which brings him back persuaded.
  A stand-in for someone no house fighting the map can have by then never comes (`can_have`), and of two events of one kind where the
  later waits for the earlier not to have run, the later never runs where the earlier's own route and army checks hold (`superseded`:
  Silver Snow's Chapter 12 sends a Knight of Seiros for Shamir and for Catherine, never them; Verdant Wind's Chapter 16 the Alliance
  General's set, never Lorenz's).
- **Recruit talks** (file 360's RecruitTalk events: the person, then four text numbers; `recruit_talks`): the eighteen students of
  the other houses under no checks; Catherine on Silver Snow (route 0) from Chapter 12, or from Chapter 4 for the Blue Lions and the
  Golden Deer (1 and 2); Cyril the same from Chapter 5; Shamir from 5, Hanneman and Manuela from 8, Alois from 11 for every house;
  Hilda for the Blue Lions, or on Silver Snow from Chapter 12. The lords, Hubert and Dedue have none, so no other house takes them.
  DeathFlag (condition 1190: negated, a person, a kind, a value; `0x545754` -> `0x547d50`, the kinds by
  the table at `0xd171ac`) reads the person's status byte (+0xac of their unit in your army's list): kinds 0, 1 and 4 its death
  bits, kinds 2 and 3 bits 0 and 1, which a join sets and a leave clears bit 0 of: in your army.
- **Blue tiles** (MakeMapTilesBlue: a rectangle and whether to mark or clear it): the opening marks the defended locations a foe takes
  to win (Chapters 12 and 14) and the destinations a unit is sent to (Rumored Nuptials' Ingrid); the maps draw them as objectives where
  the battle's conditions name them. Other blue tiles (Fort Merceus' gates, the onager Protecting Garreg Mach's Church Soldier makes for)
  aren't objectives.
- **Paralogues** (scenarios 38-60): the monastery's script (archive file 360) opens and closes each one with
  SetParalogueAvailability (the scenario, 1 or 0), by the chapter the calendar is in (ChapterSelect: negated, a chapter, how it
  compares), the route (the Black Eagles count as Silver Snow, 0, until the routes part) and, for some, a support (Characters: negated,
  two persons, a level, how it compares: Eternal Guardian's Byleth and Rhea, Weathervanes of Fódlan's Annette and Gilbert, Forgotten
  Hero's Byleth and Marianne, each at C), someone in your army (DeathFlag kinds 2 and 3: Dividing the World's Hilda) or flags (Legend
  of the Lake on Crimson Flower: 68 and 69, set when Seteth and Flayn fall in its Chapter 15). The flow's paralogue table (section 4)
  names the persons each is about, whom the check at 0x3f10c0 wants in your army: either of two before the time skip, both after it.
  A paralogue opens on a route from the first chapter its script opens it in where they can be yours (`can_have`): Dividing the World
  for the Blue Lions and the Golden Deer from Chapter 10, on Silver Snow from 12 (Hilda's talk), never on Crimson Flower. The maps
  count them in your army. Every route that fights one alike shares its map; Foreign Land and Sky's scenario sets
  +36 bit 1, and Crimson Flower fights its second unit table (the Church's army). Each paralogue's starting foes match Fire Emblem
  Wiki's on every difficulty.
- **The DLC's battles** (scenarios 86-99) are in the DLC's own archive: scenario s's .bai is DLC file 483 + 2s, its .bsi the next
  (Cindered Shadows' first, A Skirmish in Abyss, is DLC file 655); the base game's files at those numbers are of another kind. The
  maps Cindered Shadows adds (38 the Cathedral, 39 the Abyss, 40 the Underground Arena, 41 Beneath Garreg Mach) have their grids in
  the DLC archive too (file 427 + the map; the base game's 403-405 are 32,408-byte placeholders and its 406 is empty). Cindered
  Shadows' chapters are `fixed_flow.bin` section 5 (record k chapter k: 86-89 Chapters 1-4, none in 5, 90-92 Chapters 6-8), played on
  Normal and Hard (Fire Emblem Wiki's DLC page gives no Maddening, though some of its scripts test it); each battle's starting foes
  match the wiki on both. The DLC's paralogues: Black Market Scheme (93: Balthus and Hapi), A Cursed Relic (94: Yuri and Constance)
  and The Secret Merchant (97: Anna); no script read so far opens them, so their windows are the wiki's. Scenarios 95, 96, 98 and 99
  have no title (98's lose conditions name Jeritza) and aren't built.
- **Who's named**: a person under 100, from 1000 (the DLC's people: the Ashen Wolves, Aelfric, Jeritza, Anna), or a commander or
  sub-commander (ranks 0-2) whose shown name (+18) no other person record shows (Myson, Chilon, Baron Ochs, Verdant Wind's last
  battle's ten ancient heroes, Hegemon Edelgard); every other unit goes by its class.
- **Auxiliary battles** (scenarios 61-85; 81-85 the Expansion Pass's): each has ten 'Player' slots (seven or five in the Expansion
  Pass's) and fifteen foes, four monsters where monsters alone fight. The unit loader works their foes' levels out from your
  progress (`0x19e05c`: scenarios 61-80 and 81-85 take a level from a routine of their own), and Fire Emblem Wiki has their classes
  and items change each time they start, so the maps draw them as random foes where they stand; their commander keeps its record's
  Bullion. Which part of the game offers each is the wiki's list of auxiliary battle maps by location (Part I only: the Outskirts;
  Part II only: Gronder Field, the Chapel Ruins, Zanado, the Rhodos Coast, Ailell, the Tailtean Plains, the Sealed Forest and Conand
  Tower; both: the rest); the spoiler block opens them at Chapter 2, those of Part II at Chapter 13. The rare monster sightings'
  drops are the wiki's too: the King of Fangs a Rusted Sword or Gauntlets, the King of Wings a Rusted Sword or Bow, the King of
  Beasts a Rusted Lance or Axe, each the one forged into a silver weapon, or once the one forged into a legendary weapon (records 96,
  98, 116, 117, 111, 113, 101, 103, 106 and 108).
- **Rewards**: GrantItem to slot 0 is what the battle's end gives you; to a unit's slot, at the start, a foe's weapon by difficulty
  (Insurmountable's Steel Bows), shown with what it carries. A reward that checks a count the script keeps says what it counts where
  every addition waits on one unit's fall (True Chivalry's five villagers); the rest say 'on a count the battle keeps'. One that waits
  on a talk (CheckBattleDialogHappened, 550: negated, n) is given when the talk happens, mid-battle: n is a record of the battle's
  talk list (`nx/event/talk_scinario/dat/SCxx_yy_B.dat`, archive file 8845 + s for scenarios 0-80, `fe16_data.battle_talks`: u32
  count, 28-byte records, u32 kind (1 a talk, 0 a battle quote), u32 a person, u32 another (9999 anyone), four u32 0). Ambush at
  Ailell's Sword of Moralta waits on record 6, Byleth's talk with Rodrigue (person 50), whom event 35 brings on turn 6 on Azure Moon
  alone (Route 1): it's that route's only (Fire Emblem Wiki: 'Chapter 15 mission, Azure Moon, Byleth talks with Rodrigue'); its
  Energy Drop and Concoction wait on Byleth's talk with Judith, on Silver Snow and Verdant Wind.
- **Talk events** (`nx/event/talk_event/script/TALK_EVgg_nnn.bin`, archive files 6341 on: TALK_EV00 000-143 are 6341-6484, TALK_EV01
  6485 on (it skips some numbers; INFO0 names TALK_EV01_055 6538), TALK_EV03 000-045 6621-6666; `fe16_data.talk_event`): the scenes
  between battles, u32 count, 12 bytes, then 48-byte commands, a u32 opcode and eleven i32 arguments. Read against their dialogue (each
  event's text file, `nx/event/talk_event/text/ENG_U`, archive 9553 on: u32 1, u32 1, u32 the offset table, u32 its size, u32 the
  count, then UTF-8 strings): opcode 3 says a line (the speaker, a person; the line's number in the text file), 147 shows an item
  obtained (the global item), 95 adds it (the global item, then a person the scene hands it to: Sylvain 15 for Chapter 5's Lance of
  Ruin, Dimitri 3 for Areadbhar; 0 or -1 the convoy). TALK_EV03_{2k} plays before paralogue 38 + k and TALK_EV03_{2k + 1} after it, in
  scenario order: the persons the flow's paralogue table names for each speak in one or the other (but Eternal Guardian's Rhea), and
  the texts match (TALK_EV03_017: Sylvain on his father's reward; TALK_EV03_029: Leonie's free bow). The update's TALK_EV06_001,
  _003 and _005 follow The Secret Merchant, Black Market Scheme and A Cursed Relic (Anna; Balthus and Hapi; Yuri and Constance speak).
  The weapons they give (`STORY_SCENES`, `scene_gifts` in `build-fe16-maps.py`): Chapter 5's (TALK_EV00_053) Lance of Ruin to Sylvain,
  after Rhea asks for it back and is refused; the Blessed Lance Rhea awards after the Battle of the Eagle and Lion (TALK_EV00_085);
  on Azure Moon, Areadbhar, which Rodrigue gives Dimitri (file 6511), and Failnaught, which Claude leaves after Derdriu (6559); and the
  paralogues': the Sword of Begalta (The Sleeping Sand Legend), the Lance of Ruin (The Forgotten), the Scythe of Sariel (The Face
  Beneath, in Caspar's lines), the Crusher (Weathervanes of Fódlan), Lúin (Rumored Nuptials), The Inexhaustible (Legend of the Lake),
  a Short Axe, Short Spear and Killer Bow in one of two sets (Death Toll), Blutgang (Forgotten Hero), Freikugel (Dividing the World),
  the Spear of Assal (An Ocean View) and Vajra-Mushti (Black Market Scheme). How a scene chooses its branches isn't decoded (Death
  Toll's two sets, The Face Beneath's Caspar): the conditions are Unconfirmed, below. One support conversation's script (archive 6880,
  in TALK_SE01) gives a Sword of Zoltan.
- **The opening's removals**: a unit the map's load takes off (trigger 10000) is out of the battle: the opening scene that hides the
  beasts and walks them back in (Tales of the Red Canyon's) doesn't bring it back (the wiki's 6 foes on Normal).
- **Phases**: an event at a phase's start names the team (StartOfTeamPhase2: 0 yours, 1 the foe, 2 the green army, 3 the third army).
- **Moments**: `0x554920` runs the events for moment n (0-10), setting bit n + 5 of a flags word (the script system's +0x127060) while
  they run; the conditions test these bits and the team whose phase it is (+0x3d42 of the map): IsStartOfPlayerPhase (180),
  IsStartOfEnemyPhase (190) and StartOfTeamPhase2 (410) bit 7, moment 2, fired as a phase begins (`0x189e24`, after moments 0 and 1);
  StartOfTeamPhase (400) bit 12, moment 7, fired by another routine (`0x18bf00`); DidUnitsTurnEnd (540) bit 11, moment 6. The
  runner (`0x550e9c`) walks a list of events and never reads their trigger kind: each kind is a moment's list. In the data each moment's
  condition appears only under its kinds (IsStartOfEnemyPhase under 13999 and 14000, StartOfTeamPhase under 17999 and 18000,
  DidUnitsTurnEnd under 1999 and 2000, besides a few events of kinds 0, 5000 (the lose checks) and 0xFFFFFFFF), but in one branch of
  The Great Bridge Coup's Acheron event (below).
  The maps say condition 400 as during that team's phase.
- **The battle won**: DidCompleteMap (480) holds once the battle's victory is reached; the events it opens are the rewards and the
  closing scene (Ambush in the Arena's Aelfric, Besieged in the Chapel Ruins' Dark Bishops, placed off the grid), never a unit on the map.
- **Doors**: CheckDoorOpened (380) takes a tile, y x 1000 + x (`0x544ec0`), and holds once its terrain is no longer a closed door (17, 72
  or 107).
- **Spawns**: SpawnUnit130 places a record where the record stands; SpawnUnit (600: the record, x, y, facing) brings it in from that
  tile to its own (the Prologue's bandits, Chapter 5's Rogues; `0x5496e0` keeps x x 1000 + y x 10 + facing in the unit's +0xd0 and flags
  it for the spawn). A Walk (140) of a unit not yet on the map, which nothing spawns, puts it where the walk ends: Chapter 2's house
  leader, walked onto (12, 27) of the grid at the start, and Chapter 5's Black Beast, walked onto Miklan's tile once he falls (the battle
  ends when it does).
- **SpawnSpooky** (620: the record, x, y, facing, a flag) puts the unit on the action's own tile, not its record's. The script interpreter
  (`0x5480c0`, x1 the action) sends codes 530-860 through the jump table at `0xd17610` (index code - 530); 620's entry, `0x5497a0`, calls
  `0x54cdf0` and moves on 6 words. That runs in steps (the interpreter's step count at +0x20 of the script state): the first passes the
  action's x and y to `0xa6940`, which fails on a tile outside the playable area (+0x3b18 to +0x3b24 of the map: nothing is placed), keeps
  the tile where the unit can stand on it (`0x9c910`, each tile a large monster covers through `0xae1d0`: its terrain enterable for the
  class's movement type, no other unit on it) and otherwise takes the first tile that passes in squares of widening radius (1 to 31, rows
  from the top, left to right), then moves the unit there (`0x952e0`, `0x9b2c0`) and turns it by the facing (0 keeps its own); the next
  shows it (`0xa75a0`) with an effect, and, where the flag is set, calls `0x98a70`. Every tile a battle names is one its
  unit can stand on and no unit holds at the start, so the maps draw it there. It places: Chapter 10's soldiers and Experimental Demonic
  Beasts once Kronya falls (7, or 9 on Hard and Maddening: with Solon's walk-in, Fire Emblem Wiki's +10 and +13); The Great Bridge Coup's
  Acheron, three Armored Knights and two Paladins (Silver Snow, Azure Moon and Verdant Wind; Acheron at grid (27, 10), his record at
  (28, 10)); Saving Derdriu's Fortress Knights and Heroes once Hilda or the War Master standing in for her falls, and two Falcon Knights
  more on Hard and Maddening (the wiki's tiles, which are the script's); Crimson Flower's Chapter 12 two Golems with Rhea's soldiers (the
  wiki's 12 and 16) and Chapter 14 Nader and two Wyvern Lords with the first enemy phase's landing; Cindered Shadows' Giant Crawler (A
  Skirmish in Abyss), the Magic Seals' groups, the Assassins and the Golems from the southern border (Search for the Chalice), the
  Guardian Golem and the third army's Warlock and Assassin (A Harrowing Escape) and the Verrat beside the Umbral Beast (A Beast in the
  Cathedral). Chapter 6's (the Flame Emperor), Ambush in the Arena's (Aelfric) and Besieged in the Chapel Ruins' (the Dark Bishops) are
  end scenes.
- **Search for the Chalice's Golems**: one on turn 3 (grid (5, 28)) and one on turn 4 ((13, 28)), each at the start of the enemy phase,
  then another on its tile at the start of an enemy phase once the one before it falls: two from each tile on Normal, four on Hard. Each
  event also checks that Simone (record 34) stands and that neither the western nor the central Magic Seal's event (11, 16) has run: what
  stops them ('unless Simone is defeated or the Magic Seal at (10, 1) or (1, 2) is used first'). Fire Emblem Wiki has a Golem on every
  odd and every even turn, endlessly, one at a time.
- **Timing words** (`build-fe16-maps.py`'s `_clause`, `_chain`, `describe`): the time follows the condition tree, read for the
  difficulty, route and army (`_simplify`; a wait for a switched-off event never ends, so The Great Bridge Coup's Lorenz group comes only
  by event 14). What an 'and' needs is said together ('Turn 3, once Bias is defeated'); an 'or' of different kinds is said as alternatives,
  a turn first, then an area, the rest as 'or once ...' ('As soon as one of your units enters the marked area or once the door at (22, 13)
  is opened': Chapter 6's warp nexus); an 'or' of one kind is one clause ('either foe Thief ... or ... is defeated', 'one of your units,
  or Jeralt,'). An event waited for that checks nothing but defeats is said by its defeats, together where they're all needed (Crimson
  Flower's Chapter 12: Rhea 'once Flayn, Seteth and Gilbert are defeated'), as alternatives where one is enough (Saving Derdriu: Hilda's
  two records); an 'or' of waits alone is several ways to one step, each said whole (Ambush in the Arena's waves: 'Turn 4, the enemy
  phase, or once every foe is defeated'); one wait under an 'or' with other checks is that alternative, said by what sets that event off.
  A negated area check is 'once none of your units is left in' it (A Harrowing Escape's first checkpoint); a green unit's defeat names it
  as green; TurnNumber's comparison 3 ('that turn or later') beside another check reads 'from turn N' (Hunting by Daybreak's second
  joiners). Conditions read in the program for this: CheckDeathStatus (80, `0x5462f0` -> `0x556860`: kind 0 the unit on the map with HP
  left, 1 at 0 HP, 2 off the map (+0xd6 bit 5), 3 no such unit, 4 lost before the battle), any condition's first argument negating it
  (`0x545e00`), so a negated kind 0 is a defeat (or a unit the difficulty never places: Reclaiming the Capital's Titanus, Hard and
  Maddening's) and a kind 0 or a negated kind 1 a unit that must stand; TeamMovedIntoRangeOf (280, `0x547200`: a unit of the team other
  than the target that many tiles from it, by Manhattan distance, compared as its fifth argument says); UnitMovedIntoRangeOf (240,
  `0x547020`: two units that many tiles apart or nearer, its fifth argument for farther); DidBattle (360, `0x544e44`: the unit in the
  battle just fought, attacking or attacked); TurnNumber (220, `0x544c68`: the turn, or with its fourth argument the turn less script
  variable n, the fifth, compared as its third says); MovedCharacterOnTile (100: negated, a unit, x, y) and MovedTeamIntoSpace (310:
  negated, a team, x, y) are an area of one tile (Foreign Land and Sky: 'once Petra has entered the marked area', the western fort,
  Fire Emblem Wiki's 'two turns after Petra waits on the western stronghold'). MovedSpecificUnitInRectangle's seventh argument
  (`0x5451b8`) asks for the unit out of the rectangle (94 checks): 'as soon as ... leaves' it (Black Market Scheme: Fire Emblem Wiki's
  'after the player unit southeast of the church leaves their starting area'; Weathervanes of Fódlan's Annette and Gilbert 'leave the
  southeast area'); MovedAnyUnitInRectangle's (`0x547360`) for a unit of the team out of it, which has no words (2 checks).
- **Every other condition the battles use, read in the program** (the condition switch at `0x544330`: codes 0-30 by the table at
  `0xd16354`, 50-140 at `0xd163d0`, 170-450 at `0xd1653c`, 470-590 at `0xd169a0`), with words (`_part`) or rewritten as one that has
  them (`_converted`):
  - TurnNumber's fourth argument counts turns from an event: action 560 (`0x549670`, bsic's Unknown560) stores the turn counter (the
    battle's +0x3d40, set to 0 as the battle is set up, `0x93a40`, and raised by 1 as each turn begins, `0x188694`) in the script
    variable its argument names, and TurnNumber compares the turn less that variable (`0x544c68`). So 'turn N' there is N turns after
    the event that stored it ('2 turns after Petra has entered the marked area': Foreign Land and Sky, Fire Emblem Wiki's 'two turns
    after Petra waits on the western stronghold'; Combat at Tailtean Plains' Dedue 'fifteen turns after the first wave'; Assault on
    Enbarr's Mortal Savants, 'three turns after defeating Dorothea' as the wiki counts). A variable no event that can run before it
    stores is 0: the turn itself (an event that waits for this one, or one another storing event overwrites, isn't counted from). An
    event that stores it and brings units is said as its group ('4 turns after Group 1 arrives', 'once Group 2 has arrived': Ambush in the
    Arena's waves, each 4 turns after the one before or once every foe is defeated after it, the Death Knight after the third).
  - TeamDidBattle (450: negated, a team, another, whether the second's unit fell, either way: `0x547790`) and TeamDidBattleAndDefeat
    (470: negated, a team, a unit, whether it fell, either way: `0x54443c`), of the battle just fought (the attacker the game's +0x3b60,
    the one attacked +0x3ce0): 'one of your units has fought a foe' (Battle of the Eagle and Lion's third army: Fire Emblem Wiki's 'if any
    of the Black Eagles are provoked by a player unit'), 'a green unit has defeated the foe Warrior at (1, 4)' (War for the Weak). Two
    DidBattle checks of one battle say who fought whom, and every unit of an army the battle starts with, listed one by one, is that
    army ('2 turns after one of your units has fought a unit of the third army': the Black Eagles, 'two turns after any of the Golden
    Deer are provoked').
  - TeamMovedIntoRangeOf (280: negated, a unit, a team, a distance, how it compares: `0x547200`, any unit of the team that far, 0 <, 1 <=,
    2 ==, 3 >=, 4 >), now for any team and comparison ('a foe has come within 3 tiles of the green Commoner at (14, 10)', 'a foe is 4 or
    more tiles from ...': True Chivalry's villagers and the Kingdom Soldiers who stay with them); UnitMovedIntoRangeOf (240: both units
    on the map, `0x547020`) farther than ('is more than 3 tiles from'); a record of no unit is no unit to be near.
  - HPPercentage (90: negated, a unit, a share, how it compares: `0x5465b0`, HP x 100 / max HP, 100 only when full) and
    HPPercentageCharacterID (70, by person): 'is at 50% HP or less'; a share of 0 is at 0 HP, a defeat (negated: one that stands).
  - IsAdjacentTo (230: `0x546f40`, both on the map one tile apart): 'is beside'. IsCharacterIDSlain (60: `0x5460c0`, CheckDeathStatus of
    each unit of a person) and MovedCharacterIntoRectangle (420: `0x54502c`, the unit of a person, `0xaaf70`, 0 and 1 both Byleth) as
    those checks on the battle's records of the person. DidBattleCharacterIDs2 (300: `0x546830`) and DidBattleCharacterIDs (330:
    `0x546b50`, its fifth argument for a defeat) by person: 'Edelgard has defeated Metodey' (Besieged in the Chapel Ruins).
    NonAshenWolvesOnTile (590: `0x544a8c`): 'one of your units other than the Ashen Wolves' (persons 1040-1043) on the tile.
  - CheckFlag70 (20: a bit of the script's +0x1269a8, `0x545a04`) as waits for the events that set it (SetFlag70, 70: `0x548630`), where
    none clears it. CheckVariableValue (10: `0x5459a4`) of a count nothing changes as what it holds; of one events add 1 to
    (IncrementVariable, 50: `0x5485c8`), asking for none, any or all of them, as those events not run, one run or all run (Tales of the
    Red Canyon's Giant Bird 'once ... has fought'); otherwise what each adds for ('2 of these have happened: Hubert is defeated, ...
    or Edelgard has fought': To War at Gronder, Fire Emblem Wiki's 'after Hubert is defeated, and a female Fortress Knight, a Demonic Beast,
    or Petra is defeated or Edelgard is provoked'), or so many of your units ('Once 2 of your units have entered ...': A Harrowing
    Escape's checkpoint). A record of another house's table, or of no unit, counts for nothing.
  - CheckTeamSurvivors (120: the team's units on the map) for any count ('at most 1 foe is left'); one that wants some of a team left,
    and InteractedWithTerrain asking for a tile not yet used, are what stops an arrival ('unless every unit of the third army and every
    foe are defeated first': Besieged in the Chapel Ruins; 'unless the chest at (17, 13) is opened first': Assault on Enbarr's
    Assassins). A unit standing beside what an alternative checks is 'while ... stands'. CheckDeathStatus of kind 4 (lost before the
    battle) is no one's (`holds`).
  - A wait for an event the difficulty, route and army never run can't be a way in (`_simplify`, `can_run`): Crimson Flower 12's Rhea is
    record 20 on Normal and 85 on Hard and Maddening, so the Golems' and the Pegasus Knights' arrival after hers is hers on that
    difficulty, and her turn-11 way's stop reaches them ('Turn 11, unless Gilbert, Flayn and Seteth are defeated first', Fire Emblem
    Wiki's 'if not all three are defeated'); an arrival none of whose ways can run on a difficulty isn't one there (the paralogues' and
    Part II's other-house versions of your students, the duplicates 'At the start of the battle' of units the start places). A step that
    waits and checks nothing but who stands, the units it waits for brought, stops nothing by them; a wait that each alternative of
    another already waits for is said through it.
- **What stops a one-off arrival** (`_stops`, `_stop_words`): its event (or a step before it, where that step checks something besides
  who stands) needs a unit standing, or another event not yet run: said as 'unless ... first' ('Turn 2, the enemy phase, unless the foe
  Warrior at (3, 20) is defeated first': Besieged in the Chapel Ruins, Fire Emblem Wiki's 'All reinforcements are halted if the Thief
  Leader is defeated'). A defeat that would set off an earlier step the arrival needs that unit standing for can't lead to it, so it isn't
  said (Capturing Derdriu's Wyvern Lord: 'turn 4, your phase, unless Nader is defeated first'). Left out: one of yours that must stand;
  what only says the group came another way: defeats that, as a set, are another way in for the same units (`_defeat_ways`: Crimson
  Flower's Chapter 12, Rhea's turn-11 way stopped by 'Gilbert, Flayn and Seteth' falling, her other way 'once Flayn, Seteth and Gilbert
  are defeated'), another event that brings any of the same units, leads to one that does or follows one that does (the same group's
  other way in, said as its own time: Protecting Garreg Mach's area way, stopped by Flayn's later events, each after the group's
  defeats or turn 12); one that needs this arrival, a step of it, or its copy for another difficulty not to have run (two ways the
  chapter can go, each the group that comes first: Protecting Garreg Mach's), the end scene's, one that names a phase alone, and what
  can't be said. A reinforcement point's copies say what stops them (`point_until`) instead.
- **Looting** (Chapter 11): MoveToRectangleAI580 sends a unit to work in an area; once the tiles it's after are taken
  (InteractedWithTerrain, the tile as y x 100 + x), MoveToRectangleAI sends it to one tile, where MovedCharacterOnTile takes it off
  the map and adds the number of its tiles to a count. The tiles are the Crest Stones in the Holy Tomb's walls (terrain 78), the
  count the stones carried off; the gifts when the battle is won check it.
- **Unit AI** (`build-fe16-maps.py`'s `_ai_pattern`, `ai_words`): a unit's AI kind is its +0xf6, loaded from the .bai record's +31
  (`0x1a0f3c`); the kinds are archive file 14's 25 records of 20 bytes (loaded at `0x3b59e4`): +0 whether it attacks (0 never), +2
  when it starts moving (`0x169b30`, a jump table at `0xcdb63c`: 0 never, 1 at once, 2 once one of your units is within its reach,
  4 from the turn in +6, 5 within reach and the checks of +6 to +8, 7 once a unit is in the rectangle of +6 to +9; the kinds use 0, 1,
  2 and 5), +3 the HP share at which it goes to heal (`0x16ab10`), +4 how it moves (`0x169098`, its cases through `0xcdb608`; 0 and 2
  give it no Mov: `0x405180` in the stat getter `0xb0240`). The script sets it: SetMovementFlag (440: `0x549ce0` -> `0xa6fd0`) to a
  kind; MoveToUnitAI2 (370: `0x54bd90`) to kind 1 with five units to go for (+0xf7 to +0xfb, each the record `slot % 100` of the
  battle's table: 300 none), the last argument whether it attacks what else it reaches on the way; MoveToUnitAI (690: `0x54d8b0`) to
  kind 18 with five to move with; MoveToRectangleAI (380: `0x54bf70`) and MoveToRectangleAI820 (820: `0x54de10`) to kind 11 with a
  rectangle; MoveToRectangleAI580 (580: `0x54cbf0`) to kind 10, the looters'. Read in the AI's think routine (`0x168d60`): kind 1
  (`0x16ac40`) takes the first of its five that is on the map and of an army it fights, attacks it once it can reach it, and until then
  attacks what else it reaches (`0x16b780`) or, with the last argument 0, only moves toward it (`0x16dbf0`); kind 18 (`0x16b170`) the
  first on the map of any army, which it heals with a staff or spell once it has lost half its HP (`0x16e290`), moving to stay beside it;
  kind 11 (`0x16c430`) the rectangle's tile it reaches soonest, attacking on the way with MoveToRectangleAI's fifth argument
  (`0x16fa70`) and never without it, MoveToRectangleAI820 attacking only from inside the rectangle.
- **What a unit's note says of its AI**: the way it acts as it appears (its record's kind, what the start's events set, or the event
  that brings it in; an event at a phase's start that checks nothing else, or on turn 1 at your phase or its own, counts as at once),
  then up to two changes later events make, each with its time ('holds its ground until Claude is defeated'; 'once Hilda is defeated,
  goes for Claude, then Byleth'), in at most 200 characters: a time that doesn't fit, or checks something no words are written for
  (`_UNSAID`: now only the few conditions under Unconfirmed), is 'after an event in the chapter', and a
  third change ends the last said with 'until an event in the chapter'. The plain ways (waiting until a unit is in reach, or advancing
  on your army) aren't said: 'holds its ground' (a kind with no Mov that attacks: what comes into its weapon's reach), 'never moves or
  attacks', 'never attacks', 'goes for' (kind 1's targets, 'attacking no one else' without the last argument; a unit of yours by name,
  'your units' for the slots you fill, up to Byleth, who is always there), 'moves with' (kind 18's), 'heads for' (kind 11's rectangle,
  'never attacking' without the fifth argument). A looter keeps its own words (Looting). An arrival's changes are those of the events
  that wait for any event that brings it. Checked against Fire Emblem Wiki's notes: An Inevitable Encounter (Kostas 'begins moving after
  the first four Ruffians are defeated', Jeralt 'immobile until all enemies but Kostas and his nearby Thieves are defeated'), Saving
  Derdriu (Lord Arundel 'ignores combat and moves northeast' once a unit enters the northern area), Weathervanes of Fódlan ('attacks
  only Annette'), The Forgotten and Land of the Golden Deer (the Thieves 'immobile until turn 4 / turn 3, at which point he prioritizes
  escaping'), Oil and Water, Death Toll, True Chivalry (the Kingdom Soldiers stay with their villagers).

## Mechanics read in the program

- **Hit** is two numbers (`0x5bb8a0`): the battle's random number (an LCG, x * 1103515245 + 12345, its own seed at `0x21c9a84`) taken
  twice, each (x >> 16) mod 100, a hit when their average, rounded down, is below the hit chance; the chance (`0xd9560`) is clamped to
  0-100 first, as the forecast shows it. The modulo makes 0-35 a little likelier than 36-99 (656 and 655 in 65,536), which raises the
  true hit by up to 0.04 points (a displayed 50 hits 50.54% of the time): counted over every state of the generator (all 2^32), the
  same to four decimals as two independent numbers with those weights. **Crit** is one number (`rand(100)`, `0x5bb810`), a crit when
  it's below the crit chance; a crit triples the damage (`0xdc1ec`).
- **Supports** (`scripts/build-fe16-supports.py`): `0xd9330` adds, for each of the up to three allies in a Linked Attack and the
  attacker's adjutant (`0xd91a0`: the battle unit's partner slots), the pair's bonuses by level: from the pair's own record where the
  support table holds one (`fixed_persondata.bin` section 9: 23 pairs, u16 + u16 persons, then five stats by five levels), else the
  partner's own record (section 8: one per playable character, all alike). The level is the support rank through `0xcea420` (C and C+
  1, B and B+ 2, A and A+ 3, S 4; a pair that can support but has no rank yet 0); a pair that can't support adds nothing
  (`0x41c040`). The stats go to the battle unit's +0xcc, +0xb8, +0xbc, +0xb4 and +0xb0: the hit routine (`0xd9560`) adds +0xb4 (hit),
  the attack sum (`0xd9140`) +0xb0 (attack), +0xbc is avoid, and +0xb8 (crit) and +0xcc are 0 in every record. Hit and avoid +3, +5,
  +7, +10, +15 by level; the 23 pairs' attack +0, +1, +2, +3, +5. A gambit's allies add the program's Gambit Boost instead (attack +1
  to +5, hit +5 to +25: `0x1aa83f8`-`0x1aa8440`). All of it is Fire Emblem Wiki's table. Which allies join (those that could attack the
  target, earlier-deployed first: the wiki) isn't traced.

- **Placing a unit** (`0x19e0..`, the unit tables' loader): its level is the scenario's for the difficulty, one lower for a
  sub-commander (rank 1 or 2) and two lower for the rest (rank 3), at least 1 (units of some persons take another level). A unit
  with no items (all six slots empty) whose class's main weapon type is physical (0-4) is given that type's default weapon from
  `fixed_scenario.bin` section 1: Iron, or Steel once its level plus its class tier's bonus (`0x1aa9170` on: +1 beginner, +5
  intermediate, +8 advanced, +10 master and above) reaches 19, Silver from 31 (`0x1a271a8`, `0x1a271ac`). The Prologue's Ruffians
  (level 1, a beginner class) get the Iron Sword, as Fire Emblem Wiki has them.

- **Steal** (the Thief's ability 159, whose +10 is skill property 61): the action menu (`0x175da4`) asks `0x15dd50` whether the unit
  has property 61 (its five ability slots, its class's and the rest), then lists the targets (`0xca560`): a unit on one of the four
  tiles beside the thief (`0xcba720`), of an army a unit of yours or the green army fights (1, the foe, or 3, the third army), visible
  (`0x9cce0`: not hidden in fog), whose Spd (stat 3 through `0xb0240`; the stats run Str, Mag, Dex, Spd, Lck, Def, Res, Mov, Cha, as
  the stat boosters' +17 has them) is lower than the thief's, strictly, and that holds an item `0x40cb80` allows. The command opens the
  trade screen in steal mode (`0x17dbc0` calls `0x5f34a0` with the flag at +0x415d, 'Select an item to steal.'), whose item list
  (`0x5ef740`) lets the thief take only what `0x40cb80` allows: an item whose record's type (+5) is 8 or more (equipment, an item, a
  meal: never a weapon or a spell, broken or not) and whose +22 lacks 0x40 (no relic or other regalia). Steal never takes a weapon
  (Fire Emblem Wiki: 'Cannot steal weapons or regalia equipment').

- **Effectiveness** (`0xd99a0`, called by the damage routine): the weapon's effectiveness (`0x402840`: byte +14 low, byte +15 high)
  against the defender's class type bits (class +81: 1 infantry, 2 armour, 4 cavalry, 8 fliers, 16 dragons, 32 monsters; checked
  one type at a time by `0x412d50`), less what the defender nullifies (`0xdd6e0`): a match in +14 is level 2, a match in +15's low
  bits level 1. The attack (`0xc3e70`, at `0xc404c`) multiplies the weapon's Mt by 3.0 at level 2 and 2.0 at level 1 (the larger of
  the weapon's and the second source's, never both), truncated. No weapon sets +15's low bits: effective weapons triple Mt.

- **Who can equip a battalion** (`0x3dd8f0`, the check the battalion menu asks, the reason in its third argument): its rank (+38) x 2
  no higher than the unit's Authority level (+0x8f: E 0, E+ 1, D 2 ... A 8), and, for a unit whose class flies (class +81 bit 3), a
  flying battalion (+40 bit 3); any other unit takes any kind. The list's order (`0x4188f0`) puts first what passes the same two
  tests. The icon (`0x5cfe24`) is picked by rank (E-D, C-B, A) and kind (`0x416c10`: 0 infantry, 1 armored, 2 cavalry, 3 flying).
- **A gambit's area** (`0x41e4e0`: the set, the shape, the target's x and y, the user's x and y, a facing, a bounds check): it empties
  the set, then by the shape (a jump table at `0xce9f18`, shapes 1-14) adds tiles through `0xae740` (x, y and the check; the tile's
  record is the battle grid's `[[0x1aa7cc8]] + y x 0x600 + x x 0x30`, added with `0x5be760`). Shape 1 is `0xad640` (the four tiles
  around the target), 5 `0x98ed0` (the twelve of the table at `0xcdc648`), 2 `0xb1f30` (rows of the tables at `0xcdc648` and `0xcdc6a8`
  by the side the user stands on); the rest are written out, each by whether the user is further off along x or y and on which side.
  `scripts/fe16_code.py` runs it (an AArch64 interpreter over the program's bytes, capstone decoding, stopping at any instruction it
  doesn't know) for a target straight ahead of the user at the gambit's shortest range: shapes 1, 3 and 5 leave the target out (the
  primary target, which the app adds), the others hold it. Every area's size and shape is Fire Emblem Wiki's area picture's (line 2,
  triangle 5x3 widest beside the user, target 2 radius...).

## Map art (`scripts/fe16_art_extract.py`, `fe16_art.py`, `fe16_g1m.py`, `fe16_ground.py`)

`fe16_art_extract.py` copies each base-game stage's art into `romfs/art` (git-ignored, about 5 GB). Stage s is the battle map's number:
- **Its terrain**, archive file 2391 + s: seven parts (u32 count, (offset, size) pairs: layer textures, a KFTK0820 block, the stage's
  shadow map, a weight mask, a shader block, GRASS models, cloud shadows). The KFTK block's header (+0x14) points at a G1T of six
  layer-weight maps, a G1T of one texture, the terrain's colour baked from above (1024 x 1024), and a `_MHK0100` heightmap (+0x10 u16
  cells across and down, 128; f32 the cell, 500 units; f32 the lowest and highest heights; then (cells + 1)^2 u32 heights, each a
  fraction of that range: Joschuka's fmt_g1m reads it so). The heightfield covers world x and z from 0 to 64000, the colour map's
  row 0 at z 0: the battlefield the stage's models leave as a hole.
- **Its models**, file 882 + s, or for the twelve stages the program's bitmask 0x14a8e2141 picks (`0x59db20`) the nine files from
  985 + 9s (`0x59dc50`): eight groups, each nine slots of MDLK0001 packs of G1Ms (`0x59df20`, `0x59d760`); each group's textures are
  file 1377 + 8s + the group (`0x59c0d0`).
- **The world**: a tile is 1000 units, the battle area at the grid file's bounds x 500 (from 15000): grid tile (column c, row r from the
  top) covers x from 500 x1 + 1000c and z from 500 y1 + 1000r. Checked by the colour map's forests falling on map 1's forest tiles.

`fe16_art.py` draws a stage from above: the heightfield in its colour map, then the stage's models over it, the highest surface winning
up to 3000 units over the battle ground's middle height (the stages set backdrops over the field far above it for the tilted battle
camera: Garreg Mach's cathedral over the mock battle's northern rows, Zanado's canopies). Props modelled at the origin (trees, rocks,
placed by data not found) are left out. `fe16_ground.py` renders each stage (cached in `romfs/art-cache`) and writes
`data-raw/fe16-ground.json`: each map's colour per code (the median of its tiles, softened as the others' are) and its plain's dirt
(`art_ground.dirt_by_hue`), its walls kept a step darker than its floors (`tellius_minimaps.contrast` on the plain, floor, wasteland
and sand against walls, cliffs, rock and valleys: the Abyss's came out alike); water keeps the app's blue unless its colour is blue.
`build-fe16-maps.py` applies it (dirt is `ga`, the plain's numbers). On a few town and stone maps the dirt sort catches paving
(Arianrhod, Fodlan's Throat).

**Cindered Shadows' stages** (38-41: the Cathedral, the Abyss, the Underground Arena, Beneath Garreg Mach) are the DLC's. The program
picks their own bases for stages 38 on (`sub w8, w21, #0x26; cmp w8, #0x16`): the terrain 0x8a90 + s (`0x5b0c94`), the models
0x89b4 + s (`0x59c46c`), the textures 0x88c0 + 8s + the group (`0x59c0d0`); a number from 0x8997 on is the DLC archive's file, that
number less 0x8997 (the model loader, `0x59daf8`). So stage 38's terrain is DLC file 287, its models 67, its textures 89 on, all in
the first DLC package; `fe16_art_extract.py` copies them as `romfs/art/dlc-<n>.bin`. Their grids are DLC file 427 + the map.

**The game's own colours** (`data-raw/fe16-emu-fills.json`, applied over the render's by `build-fe16-maps.py`, walls kept a step under
the ground and water only where blue) come from photographs taken in the emulator (Eden, the user's own dump and save): the battle
table (fixed_scenario.bin section 0) sits in memory as the file has it, so an auxiliary battle's map byte (+32: scenario 62, Battle in
the Mountains) pointed at another stage loads that stage when the battle is deployed again (the monastery's battle list shows the
new stage's location; quitting Battle Prep spends no activity points). The battle camera's record holds the eye, the target (the
cursor's tile centre: x = 500 x1 + 1000c + 500), the view rows and the projection (near 64, far 60000, fovy 0.6981 rad, aspect 16:9,
the frame 1920 x 1080); the prep map view, zoomed out, looks north from 13,000 units, 41 degrees down. Every shot is taken with the
camera read from memory, every tile corner projected onto it at its heightfield's height (the grid laid this way fits the game's own
tile overlay), and each tile's middle (its quad shrunk to 56%) sampled: its lit pixels (the 35th to 95th percentile of brightness), the
interface's yellow, blue and red left out, the median per tile over the shots and per code over the tiles inside a patch of their code.
The tiles a shot misses (hidden, under a unit or the interface) are covered by the next. Scratch tools (not in the repo): h3redir,
h3run, h3colours, h3cam2.

**The top-down colours** (`data-raw/fe16-emu-top.json`): the same shots laid flat onto the field (the mosaics, 24 pixels a tile,
blended by closeness), each tile's middle 16 x 16 pixels, the darkest fifth left out, the median: `[column, row from the top, r, g, b,
r, g, b]` by stage, the second colour the same window 12 pixels (half a tile) north, where the tilted camera draws the roof over a
building's tiles. `build-fe16-maps.py` reads a roof's paint from the north colours of its tiles (the tiles' own where those read no
clear colour), Silver Snow 20's light stone paths, a64's lawns and a62's dirt from the tiles' own. Scratch tool: r3h/top.py.

## What the app builds

- `scripts/build-fe16-items.py`: the weapons (fixed_data.bin section 0), with crest stones and other monster weapons as Monster.
  The Rusted weapons (records 94-117: Mt 0, Hit 30, five of each kind named alike) are named for what the blacksmith forges each
  into: the forge list is `fixed_shopdata.bin` section 4 (12 bytes: +0 price, +4 the weapon forged from, +6 the material, +8 the
  weapon made, +10 the professor level, +11 how much material). What a weapon does is read in the program (the second audit,
  2026-12-14):
  - The relics (+22 0x80): after each combat a unit with no Crest at all (both its person's crest bytes, +0x2c/+0x2d, are 86: the
    check `0x422ad0`) loses 10 HP, never below 1 (`0x15d770`: min(10, HP - 1), the 10 at `0x1a2720c`), the Sword of the Creator and
    the Sublime Creator Sword spared (`0x40cc90`: globals 0x48 and 0xbf); the equipped equipment's relic flag deals the same, once
    more (`0x15d850`). A relic's combat art (section 7: +0 u16 the global item it needs, the name text 6014 + the art) needs its
    Crest, major or minor (`0x40ee50` through `0x40ef60`, which counts a held Dragon Sign of it too); the Creator swords' arts are
    Byleth's (`0x40ee44`).
  - Effect 91 (the Church's Crest weapons and equipment: the Sword of Seiros, the Ochain and Seiros Shields, the Caduceus Staff...):
    at the start of the turn (`0x188c28` for the equipped weapon, unit +0x2e, `0x188c68` for the equipped equipment, +0x30, both
    through `0x189ac0`) a share of max HP by the unit's level of the item's Crest (`0x40ef60`): 10% with none, 20% minor, 30% major,
    15% from a Dragon Sign (the constants at `0x1a27254`, `0x1a2725c`, `0x1a27260`, `0x1a27258`). Fire Emblem Wiki's 11.85%, 20%
    and 33% disagree; the code wins.
  - Effect 29 (the Blessed weapons, the Goddess and Prayer Rings): its value in percent of max HP at the turn's start, Renewal's
    property (`0x188bd8`). Effect 82 (the Devil weapons, the Cursed Ashiya Sword): after combat the wielder loses the value, never
    below 1 (`0x15d574`). Effect 84 (the Creator swords): Wt +10 for anyone but Byleth (the attack speed `0xc5164`, the 10 at
    `0x1a27248`). A max range of 150: the range routine (`0xaffe0`) gives 2 to Byleth (persons 0 and 1) or Nemesis (56), else 1
    (`0xb00b4`).
  - +14's 0x80 matches no class: the follow-up check (`0xd6be8`) gives no follow-up with it when the two units are 1 tile apart.
    +14's 0x10 is the Demonic Beasts and their kin (class type +81's 0x10), never the wyverns: a target of its own on the page.
  - Crests 44 and 45 (the Agarthan Crest, the Crest of the Forge) are markers no person bears: they pick an item's icon or menu group.
  - The price is `fixed_shopdata.bin` section 0's +0; what a shop pays, its +4 (Unconfirmed). The regalia (+22 0x40) get no price.
  - The blacksmith's datasheet section (`src/data/fe16/fe16Forge.ts`, `src/components/Fe16Forge.tsx`): the recipes a weapon starts
    (section 4: what it's forged into with that weapon's numbers, the gold, material and professor level) and a repair's material and
    amount (section 0's +13 and +14, the material text 5056 + n), shown from Chapter 5, when the blacksmith opens; none for a weapon
    only foes carry.
- The Items tab (`build-fe16-items.py`'s `items()`, `src/data/fe16/fe16Items.ts`): the equipment (section 5: +13 0 a shield, 1 a
  ring, 2 a staff, 3 a gem; +16 Prt, +19 Wt, +11 its uses, 100 for none) and the items (section 6: +4 how it's used, +11 uses, +16
  an amount, +17 a stat), not the meals (+13 12 and 13), the spare and unnamed records, or the Crest Stone, the Spellbreak Key and the
  Trade Secret (event items). The equipment's two effects (+20/+21, their values +2/+3) are skill properties: the property sum
  (`0x15dd50`) adds an equipped weapon's (unit +0x2e) and equipment's (+0x30) to the abilities' (`0x15e0b4`, `0x15e140`), so each
  means what it means on the abilities that use it (`fixed_skill.bin` section 0, their help texts with their values): 7 Spd, 8 Lck,
  11 Mov, 12 Cha, 14 Hit, 15 Crit, 16 Avo, 19 Res in combat (Warding Blow's, shown as Rsl), 23 Mag in combat (Fiendish Blow's), 29
  the turn's heal, 33 Miracle, 34 no effectiveness against the wearer by bits (as the weapons' +14: Rafail Gem's and the Chalice's 15
  are infantry, armored, cavalry and fliers, not dragons or monsters), 36 no crits against the wearer (Vital Defense), 37 white
  magic's heal + the value, 46 Canto, 55 EXP x (100 + value) / 100 (Paragon's), 57 skill EXP the same (Discipline's), 85 a counter
  at any range. 27 (the Caduceus Staff, Thyrsus) no ability has: the range routine adds it to a spell's max range when the spell
  attacks (its +4 0, 5 or 6: `0x9d8b4`), never to healing. A potion's +16 is the HP it heals and a booster's +16 how much it adds to
  its +17 stat (0 Str .. 8 Cha, 9 max HP). The prices are sections 1 and 2's +0 and +4, as the weapons'. Only what something gives
  the player is listed: Solon's Circe Staff and the Dark relics are foes' alone.
- Where the items turn up (`build-fe16-maps.py`, every item but the meals and the monastery's goods, 1400 on: `fe16_data.listed_item`):
  the same chests, drops, rewards, scenes and starting gear as the weapons; the armory's equipment and the item shop (sections 1 and 2)
  by level as the armory's weapons; the Pagan Altar's equipment and items (sections 10 and 11: +10 availability, +12-14 the stock);
  Anna's shop (section 7, one level), from each route's Chapter 15 (Unconfirmed); what a foe holds and doesn't drop, 'Steal from'
  where Steal can take it (`fe16_data.stealable`: equipment and items, never a weapon, a spell or the regalia), else a foe-only line;
  and the joins' items (`fe16_data.join_items`): the join (`0x3d0dc0`) adds `fixed_lobby_common.bin` section 4's two items (+2, +4:
  Bullion for most nobles, a greenhouse booster for most commoners, an Intermediate Seal for the faculty and knights, an Abyssian Exam
  Pass for the Ashen Wolves, a Large Bullion for Anna) unless its fourth argument is set, which only the house's own students' join at
  the start passes (`0x3d20ac`): a student another house recruits brings it from the first chapter that house can recruit them, the
  faculty, Flayn, Seteth, Gilbert and the Expansion Pass's recruits as they join.
- Quests (`quest_and_tournament_sources`): `fixed_lobby_quest.bin` (file 25) section 0's rewards (+32, five u16 global items), each
  quest's chapter from Fire Emblem Wiki's quest list (`QUEST_CHAPTERS`; No Stone Unturned's three records by the house leader who asks,
  +4; Eagle Eye on Silver Snow, Azure Moon and Verdant Wind alone). The Training Grounds' tournaments' first-win prizes and Chapter 7's
  fishing contest are the wiki's (`TOURNAMENTS`, `FISHING`). The Expansion Pass's Thieves at the Throat and A Peculiar Trend (a random
  stat booster, Anna's quest for Trade Secrets) are behind its switch.
- What only Fire Emblem Wiki gives an item (`wiki_item_sources`): the greenhouse's lesser boosters, by the seeds that can yield each
  (random lines); the Expansion Pass's Sacred Items Set and the Chalice of Beginnings (Cindered Shadows' reward), taken from Byleth's
  bed; the house tokens on Byleth's birthday; the White Dragon Scarf from Seteth after Chapter 6 (Flayn rescued in the Horsebow Moon's
  first week) or on a Lone Moon birthday on Silver Snow.
- Joins and the battles' later gear: those who join on their own (`STORY_JOINS`: Flayn from Chapter 7 in every house, Seteth from
  Chapter 12 on Silver Snow, Azure Moon and Verdant Wind, Gilbert at Azure Moon's time skip) and the Expansion Pass's recruits
  (`PASS_RECRUITS`: the Ashen Wolves from Chapter 2, Anna from 3) bring their gear; an arrival's items, a GrantItem to a foe after the
  start (Hegemon Edelgard's Twin-Crest Power) and a ReplaceUnitBAI's new record's items (the Kingdom soldiers' Lost Crest Stones) are
  '-later' lines (`mid_battle_gear`); a start's RemoveInventory empties a unit's slots before its grants (Clash at the Imperial
  Capital: the plain Crest of Flames Power is Hegemon Edelgard's on Hard alone; The Battle of Garreg Mach's Maddening Cavalier has
  no Crescent Sickle). A talk's gift mid-battle and Byleth's Sublime Creator Sword count from the next chapter.
- `scripts/build-fe16-maps.py`: the Prologue and Chapters 1 to 11, then each route's chapters from 12 (`fixed_flow.bin`), once per
  route that fights them, the paralogues (the routes and chapters each opens in: `src/data/fe16/fe16Opens.ts`) and the auxiliary
  battles (a route's own units: its leader, its students, the stand-ins for students it hasn't got). Chapters 1, 4, 7
  and 11 are once per house: the mock battles'
  foes are the other houses, the Blue Lions' copy of one Rite of Rebirth event places two Myrmidons more (Hard and Maddening, flag 61
  unset), and in the Holy Tomb the Black Eagles' leader is the foe's commander. Every other battle the generator checks is the same
  for each house but for the leader beside Byleth, on the same tile ('your house leader'). A battle's start is its unit table's
  unscripted records plus what the start's events place, remove and walk (the conditions a start can know: difficulty, house, the
  start itself, other start events); later events that place units are the reinforcements, their time read from their conditions
  (a chain of events step by step, its areas numbered by step); events after the battle ends (EndMission, and what waits for it) are
  the end scene and place no one. A student the start tests 'is recruited' for is replaced by a soldier of their class on the same
  tile: a stand-in. A leader the lose condition names whom nothing places is a unit you must deploy. The armory's stock is open from
  Chapter 1 (`shop_lines`): a line per level that stocks a weapon, regular stock with its monthly count, a limited offer only where a
  level adds to the one before, with what it adds (the shops' update: the Levin Sword's one at level 2, none more at 3; the Pagan
  Altar's Rapier one at level 1 and two more at 2). The shops' level comes with the month (`level_maps`): the update (`0x3de7b0`)
  reads each chapter's month (`fixed_flow.bin` +25) and raises the shops to `fixed_lobby_common.bin` section 0's level for it (12
  bytes a month: the item shops' +7, read at `0x3dedb8`, the armory's +9, the guild's +11, at `0x3de9c4`): 2 from Chapter 8's month,
  3 from Part II's second (Crimson Flower's Chapter 12, the other routes' 14). The Pagan Altar's lines stay from Chapter 1. Starting
  gear comes from persondata section 6.
- Chests (`D.chests`): each on the map with what it holds (`objects`), and a weapon in one a source ('In a chest').
- What the scenes give (`scene_gifts`): the talk events' weapons (above), each 'Given ... at the end of the chapter' or 'of the
  paralogue' on the maps it follows, counted from the next chapter; Jeritza's gear (persondata section 6, record 43) from Crimson
  Flower's Chapter 13; and what only Fire Emblem Wiki gives (`WIKI_SOURCES`, Unconfirmed below).
- Forging (`fixed_shopdata.bin` section 4): each recipe is a source for the weapon it makes, 'forged from' its base at the
  blacksmith, with the professor level (+10: an index in E, E+, D, D+ ... S+, as Fire Emblem Wiki's forging table gives them), the
  gold and the material (text 5056 + the material: 64 Smithing Stone, 65 Black-Sand Steel, 66 Wootz Steel, 67 Arcane Crystal, 68
  Mythril, 69 Umbral Steel, 70 Agarthium, 71 Venomstone), from where both the base and the blacksmith can be had (the blacksmith
  opens with the quest 'Forge the Way' in Chapter 5's month: the wiki; Cindered Shadows forges where it has the base). A base only a
  foe carries isn't one you can have, so it's no way to forge.
- Rare things to steal (`MapUnit.steal`, `build-fe16-maps.py`'s `rare_steal`): on a foe of the red or third army, what it carries and
  doesn't drop that Steal can take (`fe16_data.stealable`, never a weapon), that lasts (any equipment, which works while equipped; an
  item whose kind, +13, is a seal, gold, a stat booster or a dragon sign, not a potion, torch, key or meal used up for a moment's
  effect) and that no shop keeps in regular stock (a limited offer or Anna's one-each stock doesn't count: Master Seals and Silver
  Shields, which Anna keeps in stock, aren't marked; Energy Drops, Goddess Icons, Seraph Robes, the rings and Hexlock Shields are).
  No foe joins you in any battle (the scripts' ReplaceUnitBAI never turns a foe into a unit of yours), and the auxiliary battles'
  random foes show no items. 52 units are marked: every steal source Fire Emblem Wiki's item pages give for an item the rule counts,
  but Crimson Flower's Flayn (below), with The Face Beneath's Death Knight's Accuracy Ring and The Great Bridge Coup's Acheron's Evasion
  Ring ('Steal from Acheron (reinforcement)'), which the wiki's chapter pages give.
- Recruits' gear: the faculty and knights the monastery's script lets you recruit (file 360's RecruitTalk events, `recruit_talks`)
  carry their persondata section 6 items on joining, from the first chapter each house can recruit them (`recruit_maps`): Shamir 5,
  Hanneman and Manuela 8, Alois 11 for every house; Catherine (her Thunderbrand) from 4 and Cyril from 5 for the Blue Lions and the
  Golden Deer only, and on the Black Eagles' side from Silver Snow's Chapter 12, never in White Clouds or on Crimson Flower. Chapter
  5 is every house's battle, so Cyril's counts from each house's Chapter 4 ('kit-later').
- `scripts/fe16_hit_table.py`: the true hit table.
- `scripts/build-fe16-battalions.py` (`src/data/fe16/fe16Battalions.ts`, the Battalions tab): every battalion something gives you,
  and those only foes lead (foe-only, with who leads them: their unit records' +34), with its stats by level, its gambit and the
  gambit's area, and where it turns up: the guild (by house in White Clouds, the house's routes in `routes`, and by route from
  Chapter 12, where a route's guild offers one its house's didn't or stops offering one: Crimson Flower's has no Church battalion,
  'guild-gone'), the battles' gifts (`battalion_grants` in `build-fe16-maps.py`), quests (below) and the Online Liaison reward. The
  joins' battalions (the second audit, 2026-12-14): persondata section 0's +0x28 is a person's own battalion (200 none), which the join
  (`0x3d0dc0`, at `0x3d1d28` and `0x3d1e2c`) adds as they join, the Church's faculty and knights; the lords' (`0x3dc1e0` with
  battalions 0x46-0x49) go to Edelgard and Hubert on Crimson Flower (`0x3dacb8`, `0x3dad24`) and to Dimitri and Claude at the time
  skip on theirs (`0x3d91b0`: `0x3d9ac0`, `0x3d9c78`), in the chapters Fire Emblem Wiki gives. The foes a battle walks in or turns
  into others (a Walk of a scripted record, ReplaceUnitBAI's new record) lead theirs too: The Remire Calamity's Solon.
- Supports' gambit boosts for foes: `0xd9330` checks whether two units can support only for your army; a foe's gambit adds the first
  row for each ally that joins, whatever their bond.
- `battalion_grants` (`build-fe16-maps.py`): a battle's GrantBattalion (action 700: a battalion number) in its end scene, under the
  event's checks besides the win (DidCompleteMap, and an event every victory waits on: Foreign Land and Sky's closing talk), each check
  an atom: a person in your army (IsRecruited, WasRecruitedPreTimeskip, CharacterRecruitedButDead, or an opening event that tests
  only that: The Face Beneath's Mercedes) or an earlier event (its time, `describe`, areas by their corners). Events giving the same
  battalion are one line, read over every combination of the atoms (The Enbarr Infiltration: 'if Seteth ... or Flayn ...'). The map's
  notes list them too ('Battalions given when the battle is won: ...').
- Students swapped later or elsewhere (`swapped_later`): where no stand-in takes a recruited student's tile at the start, the events
  that test the student recruited bring the foe on the student's own tile instead (else every foe they bring), or place the student
  only while not recruited, and the student's note says so; the map still shows the student (the user's call). Not where no house or
  route fighting the map can have them by then (Verdant Wind's Dedue at Gronder, Crimson Flower's Catherine), nor for one who left at
  the time skip.
  A stand-in's `when` reads after 'if': 'you recruited Felix into your house before this battle'.
- Every area a time names is outlined (`outline_named_areas` in `build-fe16-maps.py`): the areas that bring a group in, and those its
  time names by their corners, the areas that stop a reinforcement point among them (`point_until`: Sword and Shield of Seiros'
  Brigands stop once one of your units enters the area from (21, 16) to (29, 21)), a step another event sets off (Chapter 16), or a
  count of your units in an area (Cindered Shadows); whose units enter it as the time says.

## Unconfirmed

- Quest rewards: the battalions quests give are Fire Emblem Wiki's quest list (`build-fe16-battalions.py`'s QUESTS: the quest, the
  chapter per route, the battalions); the quest scripts aren't among the files read, and `fixed_lobby_quest.bin`'s rewards hold none.
  The Essar Research Group (four Online Liaison Recon Missions three weeks in a row) is the wiki's too, listed from Chapter 2.
- Whether Cindered Shadows hires battalions: its months give the guild level 2 (file 24's records 80-83) and the menu skips the route
  check on route 4, but no guild in the Abyss is traced, so the battalion page gives it none.
- War for the Weak's Duscur Heavy Soldiers wait on a flag its end scene sets by a kill count (CountUnitsSlain, whose team argument isn't
  traced) per difficulty, and Assault on Enbarr's Opera Co. Volunteers on Dorothea (recruited) reaching the Opera's area through checks
  the wording can't say: 'on a count the battle keeps' and 'on checks the battle makes'. Fire Emblem Wiki gives both at the battle's
  end.
- Whether a support gambit also covers its user, whose tile its area holds (Stride, Blessing): the area builder adds the tile, and
  what the caller does with the user isn't traced; the picture shows the user's tile as the user only.

- Turns counted from an event the battle's start runs (action 560 at the map's load) are read as from turn 0, the counter's value as
  the battle is set up (`0x93a40`); that the load's events run before the first turn's `0x188694` isn't traced.
- Still without words (`_UNSAID`): CheckFlag70 of a bit an event also clears (Shambhala's), a count an event adds to only when it's 1
  already (Silver Snow's The Final Battle), DidBattleCharacterIDs with a third person (Besieged in the Chapel Ruins), and one CheckDeathStatus in
  The Remire Calamity's notes; their times are 'an event in the chapter' in a note and leave the condition out of an arrival's time.
- 'A foe is 4 or more tiles from ...' (TeamMovedIntoRangeOf, comparison 3) holds as soon as any foe is that far (`0x547200` stops at
  the first unit that passes); it's said as the code checks it.
- Events of one group that each need the other not to have run (Protecting Garreg Mach's, Tales of the Red Canyon's) send the group whose
  time comes first; the maps give each its own time and don't say that one stops the other.
- Saving Derdriu's Judith: the start sets her to go for the three Heroes that go for her (MoveToUnitAI2 targets 41-43, last argument 0),
  then, once they fall, to head for Claude's area; Fire Emblem Wiki has her 'moves to Claude, fighting any enemies along the way'.
- Chapter 5's Gilbert: event 10 (at the battle's start) sends him for Miklan when exactly one foe is left (CheckTeamSurvivors 1, ==), which
  can't hold there, so the note leaves it out; Fire Emblem Wiki has him 'moves to fight Miklan, fighting any enemies along the way'.
- The Great Bridge Coup's Demonic Beast (record 43) heads for one of two tiles at the battle's start by script variable 2, which no
  action of the script sets; the note leaves both out.
- MoveToUnitAI2's targets 294-299 (records 94-99, blank in every table) may be units the battle creates; the notes name none of them.
- A note's changes go in the script's order, not in time; where two could come in either order, the note says the script's.

- What a shop pays for an item: the shop records' +4 (Bullion's half its price, a Vulnerary's a third, a relic's a quarter, a seal's a
  fifth); the sell screen isn't traced.
- The items whose effect is their help text's, said so on the page: the Antitoxin, Pure Water (Res +7, which no field holds), the
  Torch, the keys, the seals and Dragon Signs; the Seiros Shield's halving of monsters' damage (effect 35, value 50: no ability has it
  and no check of it was found); the relic equipment's chance to halve damage (the Aegis Shield's with its Crest, Thyrsus's, the
  Rafail Gem's and the Fetters of Dromi's).
- The Talisman Shield's Rsl is 2 in the files; Fire Emblem Wiki says 3. The files' is shown.
- Anna's shop opening in each route's Chapter 15 (the quest 'The Secret Shop'), the greenhouse's boosters by seed, A Peculiar Trend's
  boosters, the house tokens and the White Dragon Scarf, the Sacred Items Set and the Chalice of Beginnings, the quests' chapters, the
  tournaments' prizes and the fishing contest's are Fire Emblem Wiki's; no file read so far gives them.
- Chapter 2: the files place six Fighters on Normal and Hard (records 25-30); Fire Emblem Wiki counts five.
- Chapter 4: the two start groups and the turn-7 / turn-5 arrivals hang on event flag 61, set in the Blue Sea Moon monastery script
  (file 342) when "The Goddess's Rite of Rebirth" (quest 42-44, by house) is marked 4; what that state means in play.
- The levels of named units met as foes (the loader has other paths for some persons); the app shows the general rule's.
- Whether fliers get terrain bonuses (not traced yet).
- The restock of Anna's shop and the Pagan Altar isn't traced: their availability byte is read as the monastery shops' is (`0x3dcc50`),
  and it matches Fire Emblem Wiki's 'Limited' labels.
- An item's kind 4 (the potion icon) holds the healing and curing items, and also the Crest Stone (regalia: Steal can't take it) and the
  Trade Secret (held only by the auxiliary battles' random foes); neither comes up on a foe the maps show.
- Fire Emblem Wiki gives Crimson Flower's Flayn (Chapters 12 and 15) a Magic Staff in place of the Caduceus Staff once An Ocean View
  is cleared. No script swaps it (perhaps the unit loader, not traced): the maps show her record's Caduceus Staff, which Steal can't
  take.
- SpawnSpooky's flag (its fifth argument; 0 only in Besieged in the Chapel Ruins' end scene, which follows each with a SpawnUnit130):
  what `0x98a70` does with the unit isn't traced.
- Condition 400 (bsic's StartOfTeamPhase, the 18000 events'): which moment `0x18bf00` fires isn't traced; the maps say 'during' the team's
  phase. Fire Emblem Wiki reads as a phase's end where it gives one: Chapter 6's turn-25 loss ('25 turns pass'), Land of the Golden Deer's
  turn-12 win ('survive 12 turns'), A Beast in the Cathedral's Verrat ('at the start of enemy phase 1'), Protecting Garreg Mach's
  Swordmaster ('Turn 1'); Ambush in the Arena's Death Knight comes 'during the enemy phase after the fourth wave of enemies arrives'.
- The Great Bridge Coup's Acheron event (26) is a phase start's (14000) with an 'or': a unit of yours in its areas at the start of the
  enemy phase, or event 14 (Ladislava's defeat, or a battle with Ferdinand or the Imperial General standing in for him) run and
  DidUnitsTurnEnd, a unit's action ended, which a phase start shouldn't see (`Moments`). The maps give only the areas, as Fire Emblem Wiki
  does ('After a unit reaches column 17, or passes the northeast L-shaped wall').
- Saving Derdriu: the script brings the two Falcon Knights on Hard and Maddening (event 56); Fire Emblem Wiki says Maddening only.
- A Harrowing Escape: the third army's Warlock and Assassin come once (SpawnSpooky) with two points of rank 5 walked onto their tiles,
  read as every other turn; Fire Emblem Wiki has a pair every turn. Its Guardian Golem has two events, the SpawnSpooky one and a later
  SpawnUnit130 at the third army's phase (a lever used or units in two areas); the map lists both times.
- A Beast in the Cathedral: the Verrat SpawnSpooky brings (record 60) stands on the tile of one of the five rank-8 Verrats the enemy phase
  places (records 30-34 and 35-39, which may be the Umbral Beast's Manifest Phantom summons: rank 8 isn't traced).
- The meaning of ranks 1 and 2 (both one level under the commander) and of SpawnUnit130's arguments.
- Reinforcement points (ranks 4-6): how the program sends their copies isn't traced; the intervals and the copies' levels are read
  against Fire Emblem Wiki. The wiki adds that a point blocked by a unit standing on it waits for the first turn it's free and counts
  from there.
- Chapter 12 (the other routes'): Fire Emblem Wiki counts three Armored Knights at the start on Normal (four on Hard); the script
  places the third's point, a repeating one, on turn 3, which the wiki's own notes give as when it first comes.
- Event flag 71: set by The Face Beneath's script when Caspar (its record 2, DidBattle's argument) fights the Death Knight and the
  Death Knight falls (TeamDidBattleAndDefeat; its events 43 and 53), 0 when he falls otherwise (44 and 54); the Enbarr Infiltration
  then gives him a Brave Lance in place of the Scythe of Sariel. That the closing scene's Scythe of Sariel waits on the same (Fire Emblem
  Wiki: 'if Caspar defeats the Death Knight') isn't traced in the scene's commands. Flags 47, 63, 64 and 12 (Azure Moon's Fort Merceus,
  Crimson Flower's Tailtean Plains, Forgotten Hero) are set by nothing read so far.
- The Secret Merchant's unit table holds only Byleth, Anna and Jeritza: where Fire Emblem Wiki's other eight units of yours deploy
  isn't read.
- When Cindered Shadows opens under the spoiler block: the maps open it from the start (the title screen offers it apart from the
  story).
- Which days offer each auxiliary battle (the calendar's weekly records and `fixed_freescenariodata.bin` aren't decoded); the
  scenario's +16 byte (2 to 17, rising with the battle's foes' level) may be the chapter each is first offered from, which would put
  Gronder Field's and the Chapel Ruins' in Part I where the wiki has them in Part II alone. How their foes' classes and items are
  picked (`fixed_freescenariodata.bin` section 2, 250 records of 10 bytes, may be the pools).
- Quest rewards (`fixed_lobby_quest.bin` section 0, 151 records of 52 bytes: +32-41 five reward items; 56 records hold an Iron Sword
  as a placeholder): when each quest is offered isn't in the table, so the chapters are Fire Emblem Wiki's (`QUEST_CHAPTERS`, above).
  No quest gives a relic.
- The Pagan Altar's stock is open from Chapter 1 (Fire Emblem Wiki's Blessed Lance: 'Pagan Altar, Chapter 1 onward'), with the
  Expansion Pass; what raises its level isn't traced.
- Taken from Fire Emblem Wiki (`build-fe16-maps.py`'s `STORY_SCENES`, `SCENE_IF`, `JOINERS` and `WIKI_SOURCES`), no file read giving
  them: which chapter plays each story scene that gives a weapon (Areadbhar at the end of Azure Moon's Chapter 15, Failnaught at the
  end of its Chapter 19), and what a scene waits on, its branches not being decoded (Chapter 5's Lance of Ruin 'if Sylvain has been
  recruited and they do not relinquish it to Rhea', the files' scene handing it to Sylvain after a refusal; Chapter 7's Blessed Lance
  'if the player's army defeated at least 12 units'; The Forgotten's Lance of Ruin 'if it was not claimed in Chapter 5'; The Face
  Beneath's Scythe of Sariel 'if Caspar defeats the Death Knight', flag 71 above; Death Toll's Short Axe if a merchant survived, its
  Short Spear and Killer Bow if all did). Jeritza joins Crimson Flower at Chapter 13 ('automatically from the start'); his gear is the
  files'. What the house leaders carry in Part II on their own routes (Edelgard's Aymr on Crimson Flower, Claude's Failnaught on
  Verdant Wind: 'Inventory ... Part II appearance'), which no table read holds; the Sublime Creator Sword, which the Sword of the
  Creator becomes in Chapter 10 'automatically after defeating Kronya' (nothing read swaps it); Balthus's Vajra-Mushti in Cindered
  Shadows ('Inventory: Balthus'; the files have him hold it as Chapter 1's foe, and he's yours from Chapter 2); and its scrap heap's
  Rusted weapons (Chapter 2's sword and lance, Chapter 4's axe and gauntlets, each forged into an Iron weapon).
- Not a source: the Sword of Zoltan a support conversation's script gives (archive 6880; Fire Emblem Wiki: 'Dimitri and Felix's B
  support'), as when a support can first be reached isn't data the maps have.
- Left without a source, as nothing read gives them (Fire Emblem Wiki: unused or a foe's only): Ridill and Dark Blutgang (unused), the
  Rusted weapons forged into Steel and Brave weapons and the Rusted Bow forged into an Iron Bow; the Sword of Seiros (Rhea's and
  Edelgard's), the Athame (Kronya's), and Verdant Wind's last battle's Dark Creator Sword (Nemesis's) and its Elites' Dark Thunderbrand,
  Dark Lance of Ruin, Areadbhar Γ, Lúin Δ, Freikugel Λ, Dark Crusher and Failnaught Τ stay foe-only.
- Which persons a paralogue needs in your army is read from the flow's paralogue table, not from a check in the program.
- The rewards of The Remire Calamity, Salvation at the Chapel, The Forgotten and Retribution wait on counts whose meaning isn't traced
  (deaths while another unit stands, units reaching tiles): their notes say 'on a count the battle keeps'.
- Verdant Wind's last battle: an Agarthan Assassin withdraws in the opening scene (RemoveFromMap, kind 2), so the map leaves it out;
  Fire Emblem Wiki counts it at the start.
- Where a lose condition names the house leader and nothing places them (Chapters 3, 5 and 10, and the Holy Tomb for the Blue Lions
  and Golden Deer), the app says they must be deployed: read from the lose condition, not from a deployment rule in the program.
- Chapter 11: the script gives the Rusted Bow (forged into a Silver Bow) when no Crest Stone is carried off, and again when 11 to 19
  are; Fire Emblem Wiki gives only the full reward and, for at least half kept, an Advanced Seal.
- Chapter 8 on Hard: the script places a second Armored Knight (record 60) on (12, 15) of the grid, where record 53 already stands;
  the app shows both there, as where the game puts the second isn't traced.

**When Cindered Shadows opens.** It's started from the main menu's Side Story, with its own save, at any time once the DLC is in
(Twinfinite's and HyperX's guides): no story chapter opens it, so the spoiler block opens it all at once, behind its switch (off by
default: the user's call, 2026-11-26). The switch is the whole Expansion Pass's ('Show the Expansion Pass', `src/data/fe16/fe16Pass.ts`,
the second audit, 2026-12-14): Cindered Shadows, the paralogues it adds (Black Market Scheme, A Cursed Relic, The Secret Merchant), the
auxiliary battles 81 to 85, the Pagan Altar, the Ashen Wolves' and Anna's joins and the pass's quests and gifts, on the weapon, item,
map and battalion pages alike.
