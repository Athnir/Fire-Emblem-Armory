# Fire Emblem Awakening (FE13) game files

Read from the user's own dumps in `Documents\FE Games`: the cartridge image `00040000000A0500_v00.trim.3ds` (North American, title
0004000000 0A0500, decrypted: its NCCH has the NoCrypto flag) and the DLC `Fire_Emblem_-_Awakening_NA_DLC.cia` (decrypted, 26 contents).
`scripts/fe13_extract.py` copies what the Armory reads into `data-raw/fe13/romfs/` (git-ignored, never committed): the romfs's `data/`,
`scripts/`, `map/data/` and English text `m/E/`, the program (`code.bin`: the exefs `.code`, BLZ-decompressed, loaded at 0x100000), and
each DLC content's romfs plus the files inside its `E0xx_MAP.arc` under `dlc/E0xx/`. Only data built from them is in the repo.

The DLC holds 25 maps (E001-E019, E022-E027). That is every map released (25, per the Fire Emblem Wiki); the numbers E020 and E021 were never used, and nothing in the game
or its DLC refers to them.

## Containers

- **`.lz`**: a 0x13 header, then LZ11 (`scripts/fates_lz.py`, shared with Fates).
- **Binary data files** (`scripts/fe13_bin.py`): the 3DS Fire Emblem layout. A 0x20 header (file size, data size, pointer count, label
  count), the data, a list of the data offsets that hold pointers, then labels ([data offset, name offset]) and their names. Pointers and
  labels are relative to the data (file offset 0x20). Strings are Shift-JIS.
- **Text** (`m/E/*.bin.lz`): the same layout; each label names a UTF-16 string (`scripts/fates_text.py`).
- **DLC archives** (`E0xx_MAP.arc`): the same layout again; each label is a file path and points at [name, index, size, offset].
- **Chapter scripts** (`scripts/*.cmb`): Fates' bytecode (`scripts/fates_cmb.py` disassembles both). `scripts/fe13_events.py` lists
  the handler kinds the game uses and plays a handler for a difficulty and turn (DifficultyGet: 0 Normal, 1 Hard, 2 Lunatic).

## GameData (`data/GameData.bin.lz`, `scripts/fe13_data.py`)

Tables by label, each with a `...Num` count:

- **ItemData**, 56 bytes: +0 eight flag bytes, +8 IID, +12 name label, +16 description label, +20 u16 index, +22 u16 price per use
  (worth = price per use × uses), +24 type (0 sword, 1 lance, 2 axe, 3 bow, 4 tome, 5 staff, 6 dragonstone, 7 beaststone, 8 claws,
  9 breath, 10 item), +27 how it's used (1 heals +40 HP, 6 a stat boost that wears off), +28 the weapon experience it needs (the rank:
  WeaponLevelData), +30 a staff's EXP, +31 uses (0 never breaks), +32 Mt, +33 Hit, +34 Crit, +35 / +36 range (0xFE: Mag ÷ 2), +38 the
  random pool it's in (1 and 2 the DLC's random villages and chests, 3 Infinite Regalia's: below), +40 a heal amount, +41..+47 stat bonuses (Str, Mag, Skill, Spd, Lck, Def, Res), +48 the class categories it's
  effective against (the same bits as a class's +90: 0x01 fliers, 0x02 dragons, 0x04 beasts and riders, 0x08 Revenants and Entombed,
  0x10 armour, 0x20 Grima).
  - Flags (+0..+7, one 64-bit mask; GameData's ISID_ labels name each bit, `fe13_data.isid_bits`): +0 0x01 usable, 0x02 strikes
    twice (ISID_２回攻撃: it sets the side's brave bit, `0x3ef91c`, which the strike order reads for the attacker and the defender
    alike, `0x2f36a4`), 0x04 magic damage (ISID_魔法武器: the Levin Sword, Shockstick and Bolt Axe are marked magic too), 0x08 long
    range (ISID_遠距離); +1 0x40 its stat bonuses apply while equipped, 0x80 heals its wielder each turn; +2 the skill it gives (0x01
    drain, 0x02 Astra, 0x04 Sol, 0x08 Luna, 0x20 Vengeance, 0x40 Despoil, 0x80 swordbreaker); +3 0x01-0x08 lance-, axe-, bow- and
    tomebreaker, 0x10 Titania's Axe's, 0x20 the Underdog Bow's (ISID_下剋上, `0x21a90c`: Hit and Avoid +15 while the wielder's level is
    below the foe's, a promoted class's, SID_上級職, counting 20 more); +4 who may use it (0x04 ISID_主人公専用: a unit with SID_主人公 or
    SID_旧マルス, Chrom and the DLC's Marth, a Lodestar; 0x08 the lord classes, 0x10 myrmidons, 0x20 archers, 0x40 dark mages: a
    class's +91; 0x80 ISID_マルス専用: SID_マルス or SID_旧マルス, Lucina, whose record is PID_マルス, and the DLC's Marth; the use check,
    `0x2e772c` and `0x2e78f0`, ORs the unit's, person's and class's flags), 0x02 an event-tile item (sells for a quarter of its worth);
    +5 0x01 Walhart, 0x02 Owain, 0x20 not forgeable (ISID_錬成不可: the stones, Mire, the legendary weapons).
  - **Forge** (the check `0x263cbc`, the cost `0x26bce0`): a forged item keeps its added Mt (+1 a step), Hit (+5) and Crit (+3); at
    most 5 steps a stat and 8 in all, the forged Mt at most 30, Hit 200 and Crit 50, and nothing ISID_錬成不可. The cost is the worth
    (price per use × uses; the price, for one that never breaks) times each stat's n(n+1)/2, added up and halved, the fraction dropped.
  - The battle code reads them as the bin lays them out: Mt at +0x20 and Hit at +0x21 (`0x2c4df8`, `0x2d3d60`).
- **JobData**, 128 bytes: +8 JID, +16 name, +24 base stats, +48 maximums, +56 pair-up bonuses (the first Mov, which the Mov routine
  `0x2cd408` adds to the lead unit's, with no step by support level; then Str to Res, which the pair-up code `0x2b2c8c` reads), +80 movement type (a TerrainCostData row),
  +81 Mov, +84..+89 the weapon types it uses, +90 / +91 its categories (the JCID_ list's bits: +90 flying, dragon, beast, monster,
  armour, boss, manakete, taguel; +91 lord, myrmidon, archer, dark mage, dancer).
- **ChapterData**, 68 bytes: +0 CID (`CID_001`: the files' key is after `CID_`), +8 / +12 name labels (`MCID_x`, `MCID_x_T` heading,
  `MCID_T_x` location), +16 a child paralogue's parent (whoever must be married), +20 the chapter whose clearing opens it, +32 the
  location's shop (five item indexes), +42 a travelling merchant's ten (0x7FFF: one of the rare items, the program's list at 0x4d6468),
  +64 1 a paralogue, 2 a SpotPass paralogue, 3 the Outrealm Gate, +66 what the world map allows while it's the game's current chapter
  (0x04: its random spawns, Risen and traveling merchants; `0x27dd70` refuses every spawn without it, a Reeking Box's and a Rift Door's
  too: Chapter 4's record is the first with it, so nothing comes before Chapter 3 is cleared), +22 the spawn stage the current chapter
  sets (0-3) and +24 four (Risen %, merchant %) pairs by stage, each location's chance on each roll (`0x3ffdc0`).
- **TerrainData**, 28 bytes: TID, name, a pointer into TerrainCategoryData (4 bytes: Def, Avoid, healing %, -), +12 what it becomes
  (a village once visited, a chest once opened), +16 flags (0x20 damages: Hazard, Lava). **TerrainCostData**: 14 rows (movement types)
  of 18 costs, one per terrain category (255: can't enter). Flag 0x20's damage is `map::ProcTerrainDamage` (`0x39789c`), a step of
  the phase start (`0x45f840`) run on the army whose phase it is: 10 HP, leaving at least 1, whatever the class (fliers cross lava,
  so they take it there). The Sigil (Def 1, Avoid 10) and Ire (Def 3, Avoid 20) no unit can move onto, but the game places units on
  them (the Endgame's and two DLC maps' foes appear on sigils; Grima stands on the Ire), so they keep their stats: the summoning
  sigil's code and one of their own.
- **WeaponLevelData** (A 91, B 61, C 36, D 16, E 1), **WeaponBonusData** and **WeaponInteractData**: see `scripts/build-triangles.py`.
- **PartnerEnhanceData**: dual support, see `scripts/build-fe13-supports.py`, which also reads dual strikes and guards (`0x3eeee0`)
  and pair-up (`0x2b2c8c`: the partner's stat / 10, 3 at most, plus the class's bonus and (support level + 1) / 2 where the class
  gives one, plus 1 for Defender) in the program.

Mechanics checked in the program (`scripts/fe13_code.py` finds a class's virtual functions, a label's users and disassembles):

- Hit = the weapon's Hit + (Skill × 3 + Luck) ÷ 2 (+ rank bonus); avoid = (Speed × 3 + Luck) ÷ 2; crit = the weapon's + Skill ÷ 2
  (`0x2d3d00`, `0x2d3d48`, `0x2d3d60`).
- The hit roll (`0x268d8c`): two numbers 0-99 from the battle's random generator, a hit when the hit is above their average; crit is
  one number, and a crit triples the damage.
- Effectiveness (`0x3efb60`): the weapon's Mt is added twice more (×3); the triangle's attack part isn't.
- Terrain (`0x3ef9e4`): a unit with the flying category gets no terrain Def or Avoid.
- The triangle and rank bonuses (`0x3ef214`, `0x3efa50`) and dual support (`0x218dd8`, `0x2aeccc`): in the generators' notes.
- Infinite Regalia's foes (`ev::ForceUnitGainEquipLimitItemForE006`, `0x3b6194`): each gets a random legendary weapon (+38 = 3) of its
  best weapon type, not marked to drop.
- The flags at +0 are a 64-bit little-endian word whose bits GameData's `ISID_` labels name (each record: the name, its bit, the
  next; `fe13_data.isid_bits`): bit 47 `ISID_敵専用` (only foes use it), 50 `ISID_通信譲渡禁止` (can't be traded wirelessly), and the
  rest.
- The DLC's random rewards: a village or chest's script gives `ev::ItemGain` of `ev::ItemGetRandom` or `ev::ItemGetRandomLimit`, with a
  seed its map stored. ItemGetRandom (`0x3b31dc`, twelve villages on Champions of Yore 1-3 and Lost Bloodlines 1-3, four chests on Roster Rescue
  and the Future Past 1) picks uniformly from every item with +38 1, listed twice, or 2, leaving out the foes-only and no-trade ones: 143
  items, a weight of 274. ItemGetRandomLimit (`0x3b4d00`, Infinite Regalia's three chests) picks from every item with +38 3 and the
  Bolt Axe, leaving out the foes-only ones: 31. Either gives a Vulnerary when its list is empty (`fe13_data.random_pool`).

## Chapters (`scripts/build-fe13-maps.py`)

- **Grid**: `data/terrain/<key>.bin.lz`: width, height, then 32 × 32 bytes of terrain ids. The outer ring is a border the cursor
  never reaches (units arriving from off the map start on it): `0x2b59f8` sets the map's bounds to 1 to width − 2 and 1 to height − 2
  from the terrain file, so the playable map is the stored one less two in each direction (the wiki's sizes match on every map). A
  chapter loads the grid its load handler names (Premonition loads Chapter 23's). Each map's tiles keep the game's own names
  (TerrainData's) where a code joins several (`tile_names`: "Cliff / Peak"), but closed villages ("(Village)") and Chapter 18's
  lava floor ("Floor").
- **Units**: `data/dispos/<key>.bin.lz`: groups of [name, offset, count]; 116-byte records: +0 PID, +4 a class that replaces the
  person's, +16 u16 flags (0x40 Normal, 0x80 Hard, 0x100 Lunatic, 0x800 boss, 0x02 placed by the game, 0x1000 can't move), +20 team (0
  yours, 1 enemy, 2 green), +21 a level that replaces the person's (0: the person's; 0x2679bc passes both to the unit's setup,
  0x2dd940), +22 start x, y, +24 end x, y (from the top left, border included), +28 five items, each [IID, four bytes: +0 bit 0 dropped,
  +1..+3 its level on Normal, Hard and Lunatic], +68 four AI slots (action, mind, attack, move), each [name, parameters].
  `<key>E.bin` files are the world map's skirmishes (below).
- **AI** (`data/AIData.bin`, `ai_behaviour`): each routine is a list of commands whose arguments name the placement's
  comma-separated parameter fields (-4 the first, -5 the second...). `AI_MV_TrasureToEscape` goes for the chest in the first field,
  then switches the mind to `AI_MI_Escape` for the exit in the third (Chapters 11, 17 and 20, Paralogues 1, 4 and 12, Infinite
  Regalia); `AI_MV_Escape` and `EscapeSlow` make for the exit in the first and leave (Chapters 10 and 16, Roster Rescue's Revenants,
  The Future Past 2's Brady and Yarne); `AI_MI_Village` goes for the village in the first field, or any, then switches to
  `AI_AT_Attack` (Paralogues 2 and 14); `AI_AT_Null` never attacks; `AI_AC_Turn n` wakes the unit on turn n. A green unit's
  `AI_MV_Position`, `AI_MI_Talk` (Chapter 9's Libra, to Chrom) and `AI_AT_Idle` with `AI_MV_Null` (Chapter 15's Say'ri, holding
  still) give its goal. A routine is a list of 12-byte commands (a word whose second byte is the command, then two fields), and the
  ones that name a person say so on the unit, of any army (the user's call): `AI_MV_Person` (0x57 on the PID) goes for them (Chapter
  6's Emmeryn, the villagers of Paralogues 3, 5 and 11, Anna, Kjelle, Noire, Nah); `AI_AT_Person` (0x04 on the PID, then 0x01, not
  read: whether it attacks others when the person is out of reach) and Paralogue 17's `AI_AT_X017Enemy` (0x04 without the 0x01) target
  them when it attacks (Paralogue 7's villagers, Tiki, the DLC's Future Past children); `AI_AT_ExcludePerson` (0x05) and
  `AI_MV_NearestEnemyExcludePerson` (0x54) leave them out (Chapter 9's Libra, Chapter 15's Say'ri, Holland never attacking Severa).
  `AI_MV_X017Enemy` switches the unit to `AI_AT_Attack` on a condition about its target (0x58, not read), and Paralogue 9's boss
  heads for the tile its `AI_MV_X009Boss` names (its `AI_MI_X009Boss` with 50, not read). A random foe takes its template's AI: The
  Golden Gaffe's and EXPonential Growth's all escape with no exit given (the Fire Emblem Wiki says to the south). Paralogue 10's
  `AI_MI_X010Serena` is `AI_MI_Talk`'s command (0x3c) on Holland and `AI_MV_X010Serena` `AI_MV_Person`'s (0x57), both marked to run
  only while the unit's AI state is 0 (0xFE in their third byte; the runner, `0x272990`), so until she turns hostile Severa goes to
  Holland to talk, as `AI_MI_Talk` does. Not read: the other one-off routines (`AI_AT_X002Anna`, `AI_MI_Irregular`: Paralogue 22's
  shadows).
- **A unit's items** (the loader, `0x27cd00`): an item whose level on the difficulty is 0 isn't carried there. On a unit outside your
  army (person +0x46 not 1), a weapon that isn't a staff or an item, and is the first the unit carries or one it doesn't drop, steps up
  its series (item +0x19) to that level where the level is past the item's tier (+0x1a): the program's table at `0x4d0a24` gives each
  series' tiers (Bronze, Iron, Steel, Silver; Javelin, Javelin, Short Spear, Spear; Hand Axe, Hand Axe, Short Axe, Tomahawk; the three
  tome lines; Flux and Nosferatu, two only), `0x27c4c0`. Past the top tier it's forged, a step for each level over, two at most
  (`0x27c47c`; series 11 counts from the item's own tier), each step Mt +4 and Hit +10 (`0x27ce34`, `0x27c7c0`), unless it can't be
  forged. The slot setters clear its flags, so a dropped weapon that steps up isn't dropped: the original is added to the first free
  slot to drop instead (`0x2d1070`). Lunatic steps most bronze, iron and steel weapons up a tier, and late chapters' silvers are forged
  on Hard and Lunatic.
- **A unit's stats** (the unit's setup, `0x2dd940`): a generic (person +0x46 0) grows its level − 1 levels' worth, and 19 more if its
  class is promoted (SID_上級職); on Hard and Lunatic every unit outside your army also grows the person's +0x3c and +0x3d levels'
  worth (Chapters 1-10 6 and 15, rising to 10 and 25; Paralogue 22's Aversa 16 and 37). Fractions round with a random roll on Normal
  and Hard for generics, from 50 for others, and always up on Lunatic (`0x2ddd44`-`0x2ddd64`). Hard raises each weapon type its class
  uses to at least WeaponLevelData's C, Lunatic to its A (`0x2dde70`). None of this shows in the level: each map says it on Hard and
  Lunatic (`notesOn`).
- **Tile changes** (`ev::TrickSet(x, y, kind, state)`, `0x3b6c8c`; `0x2b968c`): state 2 turns a tile into its TerrainData +12, 4 into
  its +13, 1 back to the map's own. A wall (kind 22), and a door (14) whose tile handler's model is 9, 10, 11, 16 or 18, take x and x+1
  (the switch at `0x2b9d10`); anything else its own tile. The load (kind 0x07) makes its own before the battle, and the maps start that
  way: Champions of Yore 1-3 raze their third village (state 4), Smash Brethren 1 and 2 open two and all eight doors, Roster Rescue
  opens nine of its walls, Paralogue 14 hides two villages (state 2: desert). A door opens to its +12 (plain, floor or snowy floor), and
  each one left previews it; it opens with a Door Key or Master Key (`ISID_扉鍵`) or Locktouch ("open doors and chests without keys").
- **Arrivals**: a reinforcement handler (0x0f) runs as the player phase starts on Normal and as the enemy phase starts on Hard and
  Lunatic (its predicate, `0x3b7908`: phase 0 on difficulty 0, else phase 1). What sets a group off is read from the handler's own
  checks (`dispos_guards`): the flag it reads (what sets the flag: a village visited, a talk, an area or its condition function, a
  death, an offer taken), a turn-1 choice (each offer that places it), its arrival tiles all held (`ev::UnitGetByPosition` on each: Chapter 17's turn-8 group), the
  foes left (`ev::ForceUnitGetCount(1)` below a number: Roster Rescue's last wave), an area waiting on `IsDisposBoss` (Chapter 23,
  once Validar first falls); Apotheosis sends a wave at a time (its win count), and the Endgame's sigils each come on a schedule a
  function works out from the turn. Groups that come at one moment, set off the same way, are one group (`one_per_arrival`).
- **Openings, talks and joins**: what turn 1's player-phase handler places before you act stands from the start (the Prologue's party
  and Chapter 3's Sumia are placed by the game; Lost Bloodlines' EnemyDelay groups are on the map); a scripted battle's second unit
  falls (`ev::Battle`: Chapter 7's Hierarch, Chapter 12's villager); a load that asks for the female Avatar places one group or the
  other (`fe13_events.gender_branch`: Paralogue 12's Morgans, one a stand-in); a script's `UnitSetSkill(SID_敗北条件)` adds a defeat
  condition (The Future Past 3's Lucina). A talk says what it does (`fe13_events.transfers`: to your army or the enemy's, a gift with
  the PID it checks, a unit taken off, or only a conversation), and joins without one are read from the end handler (after the battle
  if alive), a turn handler (Noire on turn 2), a village's group of yours (Laurent, by Chrom or Miriel) and a DLC map's
  `ev::CompleteJoin` (named by its text's `MID_DLC_名前_<name>`), under the flags its end checks first (`end_guards`: each FlagGet,
  a not or none, then jz, around the join or around the call, `gvar n`, of the scene that makes it), each worded from what sets it
  (`dlc_end_words`): Roster Rescue's Palla only if no Revenant escapes (ゾンビ離脱, set by its exit areas), Five-Anna Firefight's Catria
  only if no Anna falls (商人死亡, their deaths), Death's Embrace's Est only if Algol is beaten before turn 10's enemy phase, which
  takes him off the map while he lives (ボス撤退), and Apotheosis' Katarina only if all five normal battles are won without quitting
  (途中棄権, a yes to "Would you like to quit now?"), the secret battles (裏面, offered when the first battle is won by turn 2) giving
  the Supreme Emblem instead. A later turn that takes a unit off the map while it lives says so on it (Algol).
- **Gifts** (`gift_conditions`): the load's or turn 1's opening gifts are yours from the chapter; one at the end (0x0a), after the
  battle (0x0b) or in a scene nothing calls, in a talk or on a turn, from the next. Each gift is under the checks whose jump (`jz`) it
  sits inside: a count at or above a number (`VariableGet('緑軍生存数')` the green units left, `ForceUnitGetCountPID` a PID's units
  left, `UnitGetRecordKill` a unit's kills; each threshold is its own check, so the rewards stack), a unit alive (`UnitIsAlive`) and
  a Path of a Grandmaster map's end flags (Apotheosis' Supreme Emblem: the secret battles won without quitting); a
  check that only guards a scene or a join before the gifts (Paralogue 22's, Paralogue 12's) doesn't count. A gift handed to a unit the
  script names (ItemGain's or ItemGainSilent's first argument) says so; a talk's gift says who talks (`UnitIsPID`; the branch after it
  is everyone else's). A recruit who joins during the battle (a talk, a turn, a handover at the end) brings their gear from the next
  chapter. Paralogue 14's Goddess Staff is an area handler on one desert tile, waiting on the third village's flag (its condition
  function, `IsVisitMerageVillage`): a hidden item, not a village.
- **Paralogue 13's choice** (turn 1: `ev::DialogYesNo`, asked again until one is taken; `fe13_events.offers`, a yes being
  `DialogGetResult() == 0`): accepting Gyral's offer runs `ForceUnitTransferExchange(1, 2)` (the two armies trade sides), turning both
  down `ForceUnitTransfer(2, 1)` (the green army joins the enemy's); each branch places its own groups, and turning both down sets the
  flag (`村人報酬`) the post-battle handler pays 10,000 gold on, otherwise `GoldGain(0, 緑軍生存数 × 500)`. `UnitItemClearDrop`
  clears the drop of the one whose offer you take, so Dalen drops the Bullion (M) once Dalen's army turns against you. Kind 0x09 is a
  chapter's opening scene (the Prologue's gives the 5,000 gold you start with, not listed).
- **Skirmishes** (`skirmish_map`; scripts/Encount.cmb): the world map's Risen fight at a chapter's or paralogue's location on the
  chapter's own grid (`TerrainLoad(ChapterGetName())`: none of the chapter's load changes) with its `<key>E` placement file
  (`DisposLoad(ChapterGetEncountName())`): the Player group's start tiles, then two slots, each its group of Risen (Mob00, Mob01) or,
  where the world map's encounter makes the slot a trader (`ChapterIsMobDisposTrader`, `0x3b5bac`: the slot's type 3), the Trader
  group. Every unit in them is a dummy the game fills (class, level, items). The skirmish text (`m/E/遭遇戦`) says a rescued travelling
  merchant gives a token of thanks and routing two groups of Risen a reward from the villagers; its green leaders are the SpotPass
  and StreetPass teams, left out. 49 locations have one: the story's from the Prologue to Chapter 25 and every paralogue's. What
  they can drop isn't in any file read so far: the `<key>E` units carry no items, the script's only gift is the end handler's
  `ev::CompleteReward` (registered with `0x3b36ec`, which calls `0x3ec2b4`: not traced), and OtherData's drop tables
  (`ドロップアイテム`, types A to Z: an item weighted 0, then items weighted to 100) aren't one of the sections the program loads
  (`0x3fade0` looks up only the Avatar's icons, the team data, the dual teams, the Avatar, the Renown items, the random units'
  names and the world map's placements; a copy of the tables sits in `download.bin`, beside the SpotPass teams).
- **Lunatic+** stores difficulty 2, as Lunatic does, with flag 0x100 at the game state's +0x38: DifficultyGet can't tell them apart, and
  the flag's battle effect is foes' extra skills (person +0x68, two at most, 0xFFFE a random one: `0x2ddf84`), which the maps don't
  show, so the bar has one entry, "Lunatic / Lunatic+".
- **People**: `data/person/<key>.bin.lz` (the chapter's own) and `static.bin.lz` (the army): +0 SID flags (0x20 losing them loses the
  chapter), +8 PID, +12 the portrait (FID_; generic soldiers have none), +16 JID, +20 name label, +69 level. A DLC hero with no name
  label is named by its DLC text's `MPID_配信<name>`. A label two or more of a file's characters share is a plain marker on the map;
  where one of them has no portrait it's an army's name (Risen, Valmese, a DLC map's Outrealm foes) and those units go by their class,
  bosses too. One they all have a portrait for is a role's, and stays, where someone carries it without a portrait elsewhere (the
  villagers: Paralogue 5's three sages), and one person's several records otherwise (Chapter 23's two Validars, Five-Anna Firefight's
  Annas), who stay named. Each DLC map's own person file counts as well.
- **Scripts**: kind 0x07 loads (and its win rule: 0x40000 defeat the commander, else rout); 0x0c turn N's phase (third argument 0 player,
  1 enemy); 0x0f reinforcements (first, last turn); 0x10 an area or condition (x1, y1, x2, y2, side, condition name); 0x0a the end of the
  chapter (units placed here join after the battle); 0x12 talks (a target handed over with UnitTransferByIndex is recruited); 0x11 in
  `_Terrain.cmb` tiles: (x, y, kind) 8 village, 14 door, 15 chest, 23 event tile, with ItemGain giving what a village or chest holds.
  A unit a scene takes off again in its own handler (UnitExpulsionByIndex) isn't shown. Dispos's second argument 512 sets a template
  aside and 1028 places the picks (the DLC maps whose foes are random).
- **Lava** (Chapter 18): TrickSet(x, y, 20, 4) in a 0x0d handler turns the islet at (x, y) that phase: its tile handler's model (the
  fourth argument, 20-43) is a record in the program's table at `0x460094` (0x14 bytes: model, node, then width at +0xC and height at
  +0x10), and `0x2b8f30` walks that rectangle from (x, y), its lava floor turning to hazard and any chest in it to scrap (TerrainData
  +13). The 24 islets cover 200 of the 202 lava floor tiles; four chests burn (Bullion (M) on turn 7, the Energy Drop on turn 10, the
  Rescue and the Second Seal on turn 11).
- **Changes during the battle**, each previewed: `fe13_events.run` follows the script's own functions (the `gvar n` call, its
  arguments the variables the function reads before assigning them), so a handler's tile changes read through them
  (`fe13_events.tricks`), and `tricks_by_flag` puts each under the flag check before it. Doors a turn opens (Smash Brethren 1 and 3,
  The Future Past 1) say so on the door; Roster Rescue's walls flip on turns 1-7 (a function opens a shut wall and shuts an open one);
  Paralogue 13's turn-1 choice closes two villages by whose offer you take (Gyral's or Dalen's); Paralogue 14's villages appear one by
  one, each once the last is visited (the flag its visit sets), and turn to desert when visited (terrain 54: +12 desert); Paralogue
  16's doors set flags that bring walls down for good; The Future Past 2's turn-1 trick makes two cliff tiles impassable.

## Sources of items

Shops (a location's shop opens once its chapter is won and stays open), travelling merchants (three of a location's extras at random,
one copy each, plus the rare items; from Chapter 4, when the world map's spawns start, ChapterData +66 above), chests, villages, drops, what foes carry, what a recruit joins with (the first time each joins),
the story's gifts (ItemGain in a chapter's script), event tiles (a random item from the event-tile pool: items with +4's 0x02, which
match the Fire Emblem Wiki's list), renown rewards (OtherData's 名声アイテム: the item's Japanese name and the renown it needs), and
the DLC maps' foes and rewards, the random ones with each item's chance ("Sometimes in a chest (3.2%)"). The weapon page hides DLC
and renown sources until their switch is on.

Left out: SpotPass and StreetPass teams and what they carry or sell, and SpotPass's gifts (`data/download.bin.lz`'s 配信アイテム and
its teams: the user's call, only what the game gives in play or through its DLC), the barracks and Outrealm villages (random, and not
in these files), and Double Duel.

## Settled by the second audit (2026-12-05)

- **Mire**, the only item with ISID_遠距離 (+0 0x08): the battle setup turns it into the side's long-range bit (`0x3ef8f4`). The attack
  count (`0x3eec58`-`0x3eecac`) gives its wielder one attack and the side it's used against none, and a defender holding it none; the
  dual strike routine clears the lead's chance (`0x3ef1a8`), and the skill activation skips Lethality, Aether, Astra, Sol, Luna, Ignis,
  Vengeance and Luna+ (`0x3f03d4`).
- **Healing staves** (`0x2b3510`): the staff's Mt byte, plus half the healer's Mag (rounded down) with ISID_効果＋魔力／２ (+0 0x10),
  plus the staff row of WeaponBonusData (C +1, B +2, A +3), plus 5 with Healtouch; 99 restores all HP, and IAID_全体回復 (+27 2) heals
  every ally in range. The Balmwood Staff used from the item menu heals its wielder 20 (+27 1, +40 20).
- **Who may use**: a unit with Shadowgift (RSID_暗闇の加護) may use dark tomes whatever its class (`0x2e7860`); claws (type 8) go to the
  monster category, Revenants and Entombed (`0x2e78a0`), and breath (type 9) to the boss category, Grima's class alone (`0x2e78bc`).
- **Dual strikes**: after the chance is held at 0-100, it is set to 0 when the supporting unit has no weapon equipped (`0x2f226c`) or the
  lead's side is long-range (`0x3ef1ac`: Mire). **Pair-up's Mov**: the partner class's +56 (+1 for the Great Knight, Bow Knight, Thief,
  Trickster, Griffon Rider, Dark Knight and Conqueror), and 2 more with Deliverer (RSID_運び手), `0x2cd408`.
- **Morgan's gear** (Paralogue 12's records carry none): the unit setup (`0x2dd940`) runs `0x3a44d0` for a unit with a fixed parent
  (person +0x84); for a child of the avatar (SID_プレイヤー) it puts it in its class (`0x27c150`) and gives each of the Steel Sword,
  Lance, Axe and Bow, Elfire, Mend, Dragonstone and Beaststone the class can use (the equip check `0x2e6cc8`; the list at `0x45f25c`),
  then a Concoction.
- **Paralogue 13's villages**: the turn-1 offer you take closes two of them before you can act (X013.cmb's TrickSet under each offer),
  so each village's line says which offer closes it; Paralogue 14's hidden Goddess Staff says the village it waits on.

## The Items tab (`scripts/build-fe13-items.py`'s `write_items`, `src/data/fe13/fe13Items.ts`)

Every item of type 10 the item menu uses or a shop takes, its effect read from the use routine (`0x2ec198`, by IAID: GameData's IAID_
labels name +27) and the use check (`0x2d4d3c`):

- IAID_回復 (1): +40 HP up to max HP (`0x2f3ac0`), 99 all of it. IAID_一時強化 (6): the Res bonus (unit +0x10) set to +0x2f, 1 less
  each turn. IAID_章強化 (8): a bit per stat in unit +0x1d (`0x2ec6b4`), which each stat's getter reads as +2 (max HP +5, `0x2f3bac`);
  a bit already set adds nothing, the use check refuses an item whose bits are all set (`0x2d5338`), and the unit's reset (`0x2cfd14`)
  clears them after the battle.
- IAID_強化 (3): Mov from +0x25 (unit +0xfc, at most 2), then each of the eight stats from +0x28 (HP first) up to the user's maximum
  (`0x2c48f8`). IAID_武器レベル強化 (4): each weapon type the class uses that isn't at A goes to the next rank's weapon experience
  (`0x2ec5b0`, `0x2d0b84`). IAID_支援強化 (5): a support point for the pair paired up (`0x27bb64`), where `0x27dba8` allows one.
- IAID_上級クラスチェンジ (9) and IAID_二次クラスチェンジ (10): the seals (the use check's level and promotion tests).
- IAID_禁じられた箱 (13) and IAID_時空の扉 (14): a world map spawn at the location the army stands on (`0x3ff640`: 1 Risen, 3 a
  merchant), under `0x27dd70`'s gate. ISID_難易度価格 (the Reeking Box) costs 48 / 5 times as much to buy on Hard and Lunatic
  (`0x26b2f4`).
- Keys by ISID_扉鍵 and ISID_宝箱鍵; the Bullion sell for half their +22; the Supreme Emblem (ISID_究極の紋章) for 99,999 (`0x26aeec`).

Left out: the gold foes drop (ISID_即換金, turned into gold at once, and ISID_敵専用), the DLC's skill scrolls and class seals (IID_予約,
the Roster's), and the empty slot. The event tiles', the DLC's random villages' and chests' and its random foes' lines are marked
random, so the Items tab never lists an item from them under the spoiler block.

## Not confirmed

- Paralogue 16's moving walls: the every-turn handler seems to leave open only the wall on a row whose four columns hold the most of
  your units less foes (a count the turn shifts by 0 to 3), and moves row 5's from turn 3; not traced line by line.
- Where The Golden Gaffe's and EXPonential Growth's foes escape: their AI (`AI_MI_Escape`) names no exit; the Fire Emblem Wiki says
  they make for the south.
- Skirmishes: how many Risen fill a group and how strong they are (the world map's encounter decides), who stands on the merchant's
  tiles, and whether the chapter's villages and chests work there.

## Map art (`scripts/fe13_art.py`, `scripts/fe13_cgfx.py`, `scripts/fe13_ground.py`)

Each battle map is a 3D scene in a CGFX file (`.bcres`, LZ11 with the 0x13 header): `map/terrain/<key>.bcres.lz` on the cartridge, or,
for a DLC map, `map/terrain/E000.bcres.lz` inside its `E0xx_MAP.arc`. The program loads it by the name the chapter's script gives
TerrainLoad, so the Premonition (P001, TerrainLoad('023')) is drawn on Chapter 23's scene, and a skirmish on its chapter's. The ground
is one mesh (`grid_BMap<key>_geo`) with a 1024 x 1024 painted texture of the whole battlefield from above (`bmap<key>_geo`, ETC1), one
world unit per tile (tile (x, y) of the terrain file covers world x in [x, x + 1) and z in [y, y + 1)); trees, forts, castles, houses,
ships and walls are models of their own, already in place. `map/mini` holds schematic parchment drawings, no use for colours.

`fe13_cgfx.py` reads the container; `fe13_art.py` draws a map from above with Echoes' texture decoder, rasteriser and combiner helpers
(scripts/fe15_*.py): each texture-combiner stage's constant colour is the material constant it names, texture unit i reads the UV set
its coordinator names through the coordinator's matrix, and the fragment light's colour is its ambient plus its diffuse times N.L.
Left out: the tile grid (grid00), clouds and their shadows, the sky, birds and effects (so some water, Chapter 2's river, renders
black: such water keeps the app's colour); material animations aren't played. The scenes are copied out of the dumps into
`romfs/art-cache` (git-ignored) as they're first drawn.

`fe13_ground.py` renders every map (a second or two each) and writes `data-raw/fe13-ground.json`: each map's colour per code (the
median of its tiles, softened as the Tellius minimaps' are) and the plain tiles its art draws as dirt (`ds_art`'s two looks), which
`build-fe13-maps.py` applies (`scripts/art_ground.py`: a dirt tile keeps the game's name). Not yet drawn well enough to colour from,
keeping the app's own colours: the Endgame (Grima's back is a skinned model, its skeleton not read) and Chapter 18 (half its islets
placed by an animation not played, its lava sea in the effects). Night maps (Chapters 1, 10 and 13, Paralogues 1, 19 and 21, DLC 13
and 25) come out dark, as their materials' own dusk colours draw them.

The kinds the game names apart are codes of their own (TerrainData's names): plain `t0`, waste `te`, floor `t1`; castle, wall and edifice
(a fort's or castle's buildings) `w0`, mast `w4`; a ship's hull `w9`, a building (fliers cross it) `w8`, bones `o2`.
