# Fire Emblem Armory: the ruleset

Rules settled with the user while building Fates, Path of Radiance and Radiant Dawn. Follow them for every
new game, so the same fixes don't have to be caught again. When the user settles a new rule, add it here.

## Scope

- **Game data only.** Weapons, forging, shops, maps, true hit, and what supports do. Anything about specific
  units (affinities, who supports whom, growths, builds) belongs in the partner app, the Roster
  (`../Fates App`), not here. Units on a map are fine: they're chapter data.
- **One game picker; every tool for that game sits in the same tabs** (Weapons & forging, True hit, Weapon triangle,
  Maps, Supports; Battalions for Three Houses alone). No extra menus or tool-picker steps. A game with nothing like supports has no Supports tab
  (`supports: null`); FE4's lover, Charm and the like are a unit's own, so they're the Unit Planner's. The picker lists every mainline
  game in the series' order, numbered, by its name without "Fire Emblem" ("14. Fates", "15. Shadows of Valentia", never "Echoes";
  "The" kept where the title has it: the user's call, 2026-11-26), the ones not in the app greyed out in their place (Fortune's
  Weave). The Roster lists them the same way, with the same short names. With no game picked the app shows its home screen, as the Roster's does:
  what it is, the spoiler block's state and every game. It opens there on a first visit and with the block on, else on the last game.
- **One difficulty per game, picked in the bar beside the game** (remembered per game on the device; a game with one has no
  choice). Every page shows only that difficulty's data: its maps' units, arrivals and layout, its bases' stock and forge, and the
  maps' lines for drops and gear, which carry their difficulties (`difficulties` on a source) rather than naming them in their
  words. A weapon none of whose sources hold on it isn't listed. Changing it keeps the page and map you're on; a map played on
  fewer difficulties than the game has (The Blazing Blade's Lyn's story) shows its own and says so ("Normal only").
- **Finish one game across every tab before starting the next.** Fortune's Weave is skipped (too new for
  solid data).
- **Notes state data, not observations or strategy.** "Elise is ill" and how reinforcements arrive are data;
  "watch out for the archers" is not. A place or room a note names goes by the game's own name (the user's call, 2026-11-26: Echoes'
  world map and its rooms, `MID_<place>` and the room its event sheet reaches the join from, "Pirate Throne Interior (Entrance)");
  Gaiden keeps its ROM's place names.
- **No per-map source notes.** Sources are listed once, in the README.
- **The armory is a datasheet: everything the game has goes in,** even content behind something the user may lack (Echoes' amiibo
  dungeons, Fates' amiibo items) and DLC they don't own. DLC missing from the user's files is never obtained: it's taken from the wikis
  (Fire Emblem Wiki first) and replaced by the files' own data once they can be read. The app never says which data is read from the
  game's files and which isn't (a map drawn less fully speaks for itself); the READMEs keep the sources. A DLC map the
  wikis give no tiles for (Echoes' DLC: no gridded maps found) waits for the files.
- **SpotPass teams stay out:** only the units, and what they carry, that the game gives in play or through its DLC go in (the user's
  call for Awakening's bonus teams).

## Data sources

- **The game's own files first** (the user's dumps), then fireemblemwod.com / Serenes / the wikis for what
  the files lack, and minimaps or screenshots last.
- **Never commit or push dumped game files.** Only data derived from them goes in the repo.
- **Japanese-only games:** read the data from the clean Japanese files, never a fan-patched ROM. English names come from the
  community translation patch Serenes Forest hosts (Lil' Nordion for FE4, Lil' Manster for FE5, the FE6 Localization patch's
  `.ups` for FE6; they sit next to the ROMs in `Documents\FE Games`): the patch is applied in memory and only its name tables
  (FE6: its text, by the ROM's text ids) are read, by the ROM's own ids. Nothing patched
  is written or committed. Where the patch has no table (FE4's bosses), its dialogue's spelling is used, only what the game shows (a
  string one of the patch's own pointers leads to, `fe4_names.shown`: its unused older drafts' Jabarro, Liza and Elliot are the shown
  Javarro, Raisa and Eliot; the look-over, 2026-11-26); Serenes Forest, then
  fireemblemwod.com, then the wikis fill what the patch lacks. New Mystery of the Emblem (FE12): the clean dump
  `FIREEMBLEM12_VI2J01_01.nds` and the Heroes of Shadow patch (`FE12_v3.01.zip`, an xdelta file: `scripts/vcdiff.py`).
- **Gaiden (FE2) is the exception (the user's call):** `scripts/fe2_rom.py` (the Unit Planner's reader), `fe2_data.py`,
  `build-fe2-items.py`, `build-fe2-maps.py`; the only ROM to hand, `Fire Emblem Gaiden.nes`, has an English fan
  translation patched in, so its data is read from it (the translation left the tables alone) and every table is checked against
  Serenes Forest in a test. Its menus squeeze names into four or five tiles ("Silv", "and" for the Hand Lance), so it goes by
  Shadows of Valentia's official names where the remake has the unit, class or item, else the translation's dialogue spelling.
- **Cartridge games (FE4 first):** read from the user's own ROM image in `Documents\FE Games` (outside the repo; `*.smc`, `*.gba`
  and the rest are git-ignored), with the readers in `scripts/fe4_rom.py` and the names in `scripts/fe4_names.py` (FE6:
  `scripts/fe6_rom.py`, `scripts/fe6_names.py`, and `scripts/fe6_events.py`, which plays the chapter scripts the way the engine
  does, so units stand where the openings leave them; FE7 and FE8, the English ROMs: `scripts/gba_rom.py` for both, `fe7_events.py` /
  `fe8_events.py` (FE8's event engine is another: u16 commands with slots, named from the fireemblem8u decompilation and checked in the
  code), `gba_maps.py` for what their maps generators share; FE5: `scripts/fe5_rom.py`, `fe5_names.py` (Lil' Manster draws its names
  from letter tiles, matched to its font's shapes) and `fe5_events.py`, named from the Lil' Manster build files and VoltEdge and checked
  in the clean ROM; FE3: `scripts/fe3_rom.py`, `fe3_names.py` (the translation patch's menu tables and its storage messages for full item
  names) and `fe3_events.py`, every table traced in Mesen and the game's code, with no disassembly to go by). Awakening (FE13, the
  3DS cartridge and DLC, decrypted): `scripts/fe13_extract.py` copies what's read into `data-raw/fe13/romfs` (git-ignored), with
  `fe13_bin.py` / `fe13_data.py` for its data files, `fe13_events.py` for its scripts (Fates' bytecode) and `fe13_code.py` for checking
  mechanics in its program. Echoes (FE15, the 3DS cartridge, decrypted; no DLC owned): `scripts/fe15_extract.py` into `data-raw/fe15/romfs`
  (git-ignored), `fe15_bin.py` for its self-describing tables (each file's `MOD_` block names its fields), `fe15_data.py`, and
  `fe15_code.py` (Awakening's helpers on Echoes' program). Shadow Dragon (FE11, the DS cartridge): `scripts/nds_rom.py` reads the cartridge
  (NitroFS, LZ10/LZ11, the BLZ program), `fe11_extract.py` copies what's read into `data-raw/fe11/rom` (git-ignored), `fe11_data.py` reads
  its database and text (Awakening's container), `fe11_cmb.py` its scripts (an older version of Fates' bytecode, its own opcodes). Shadow
  Dragon and the Blade of Light (FE1, the Switch release, digital: the user's NSP from nxdumptool in `Documents\FE Games\Switch dumps`,
  decrypted with their own console's keys in `~/.switch`, never in the repo): `scripts/switch_nsp.py` reads the package (NCA, PFS0, RomFS,
  NSO), `fe1_extract.py` writes its program and the Famicom cartridge inside it into `data-raw/fe1/rom` (git-ignored), `fe1_rom.py` reads
  the cartridge (MMC4) and `fe1_names.py` names everything from the Switch program's own English (its dictionary of the cartridge's
  Japanese strings). Three Houses (FE16, the user's cartridge base, the 1.2.0 update and six DLC packages as NSPs, read
  together: the update's RomFS is a BKTR patch over the base's): `scripts/fe16_extract.py` copies the archive's files (DATA0/DATA1, the
  update's INFO0 replacing some), the program and the DLC's small files into `data-raw/fe16` (git-ignored); `fe16_data.py` reads the
  tables (field names from the Three Houses Research Team's templates, each checked against the files), the text, the grids, the unit
  tables and the battle scripts (`bsic`'s command list, every script parsing to its own counts). What the ROM
  doesn't give us yet (holy weapon bonuses, staff effects) is Serenes', each row checked against the ROM's own numbers so it can't
  land on the wrong item, and the README says which.
- **Everything generated comes from a re-runnable script**; fix the generator, never the output. Formats go
  in `data-raw/<game>/README.md`.
- **The game wins.** When the data contradicts a wiki or memory, say so plainly and point to the file. Bugs
  are kept as the game has them (Florete is physical; Conquest 11's "forts" are gates).
- **Check mechanics in the program code for each game; never assume they match another game.** Effective Mt is
  ×2 in PoR and ×3 in RD. Brave strikes twice on both phases in Tellius. Beast and horseback targets are
  separate in Tellius. Healing jars reach only the 4 orthogonal tiles. Height gives +2 Mt and +50 Hit. The GBA games share an engine
  lineage but not every rule: effective Mt is ×3 in FE6, ×2 in FE7 (with the triangle's Mt), ×3 in FE8 but ×2 for its legendary
  weapons; FE6's reaver only reverses the triangle, FE7's and FE8's reverse and double it. FE6's Light Brand deals a flat 10 damage
  from 2 tiles away (no crits), and its hit and crit numbers are a 16-bit random number divided by 655, so 0 to 100, which puts its
  true hit up to 0.06 points under the other GBA games' 2RN (`2rn-fe6`; FE7's and FE8's are (random x 100) >> 16, 0-99, as even as
  makes no difference at two decimals); FE7's and FE8's magic swords are always fought against Res, and are magic (half Str, no crits, in the
  magic triangle) only from 2 tiles away, the Runesword at any range. Thracia 776 triples Mt like FE6, but its
  triangle gives only the winner +5 hit and avoid (as FE4's does), and hit is one roll held between 1 and 99. Mystery of the Emblem has
  no triangle at all, triples Mt (held at 33), and rolls hit with a random byte scaled to 0-99, a hit at or below the displayed hit
  (so a displayed 0 still lands 1.17% of the time). Awakening is 2RN like the Tellius games, triples Mt (the triangle's attack isn't),
  gives fliers no terrain bonus, and only swords, lances and axes are in its triangle, worth more with the advantaged side's rank.
  Echoes rolls hit as Fates does (one 0-9999 number, curved from 50 up), has no weapon triangle, triples an effective weapon's Mt (an
  effective art triples only its own Mt bonus), and its terrain heals and hurts by HP, not a percentage. Shadow Dragon and the Blade of
  Light rolls hit with a random byte × 2 / 5 held at 100 (a hit at or below the displayed hit, never at 0), triples an effective
  weapon's Mt, has no weapon triangle and no supports, and its fliers always fight as if in the sky (no Avoid from terrain); only
  Marth visits a village (a Thief only opens chests), and a recruit with no talk in its talk table joins on the enemy phase when it
  ends a move next to Marth (3:$8CE0, its condition list naming no talker).
  Gaiden rolls hit with a random byte scaled to 0-99, a hit below the displayed hit (so h lands ceil(2.56 h) in 256), triples an
  effective weapon's Mt, has no weapon triangle and no supports, heals 5 HP each turn on its forts and from any item of special 10
  (rings, Blessed and legendary weapons: 3:$90F0), hurts 5 on its swamps, and its fliers fight on no terrain (no Avoid).
  Three Houses rolls hit with two numbers averaged (rounded down), each a 16-bit random value mod 100 (so 0-35 come up slightly more:
  its own true hit table, counted over the generator's whole period), crit with one, and a crit triples damage; an effective weapon's
  Mt is tripled (`0xd99a0`); it has no weapon triangle; a foe with empty item slots is given its class's Iron, Steel or Silver weapon by
  level (`0x19e41c`).
  Shadow Dragon triples an effective weapon's Mt (an Iote's Shield the defender holds cancels what it covers), has a weapon triangle
  (sword, lance and axe; Hit 5 to 10 and Atk 1 at A by the advantaged side's rank, the loser losing as much and its own rank bonus) and
  weapon rank bonuses, all read in the battle overlay's code; it rolls hit with two numbers averaged (2RN), and its forge (each stat
  either way: Mt, Hit, Crit and Wt) prices each stat by triangular steps of the weapon's price (`src/logic/fe11Forge.ts`). Who may use
  an item is its equip check's (lock bits against the person's, class's and placement's attributes), never the help text. Only Marth
  visits a village in Shadow Dragon and New Mystery (the Visit command offers it to attribute 0x02, his placements' alone), a house
  anyone; New Mystery's maps that call `SetGameMode(2)` (the Archanean Chronicles, the DLC chapters) let any unit.
- **Anything not confirmed goes under `unconfirmed`, not stated as fact.**

## Weapons & forging

- **List only what the player can get:** sold, forged, given, in a chest, village or hidden spot, dropped,
  carried by a recruit, or stealable. A one-map scenario with a cast of its own that hands nothing back to the story gives the weapon
  page nothing (its units' gear, chests, villages and drops alike), as Path of Radiance's trial maps keep nothing (New Mystery's
  Archanean Chronicles and DLC chapters: the user's call, 2026-11-26); a side story of several chapters whose finish pays into the
  main game (Fell Xenologue, Cindered Shadows) is listed behind its switch instead. A shop that needed an online service, now closed
  (Shadow Dragon's online shop over Nintendo Wi-Fi Connection), is never a source: what it sold says so on its datasheet (the user's
  call, 2026-12-05). The same for gifts sent by SpotPass (Echoes' Mila's Bounty, closed on April 8, 2024). A side story's own army
  (Fell Xenologue's Nel and Nil in its battles) gives the weapon page nothing: its gear stays in its battles (the user's call,
  2026-12-14: "Side stories can stay out").
- **Your units' gear counts once, from the chapter each unit first joins** (`kitAt` on a weapon in Path of Radiance and Radiant
  Dawn, `kit` in Fates): the weapon page says nothing about it, the weapon simply turns up in the list at the right chapter. In Path
  of Radiance (`build-fe9-items.py`'s `kit()`) a group a script places on your side (Ranulf's in Ch.23's opening), the first
  chapters' rosters their openings set down with `InstantDisposFirst`, a `Join()` from the shared roster (Calill, in a base
  conversation) or a unit an opening hands over is yours from that chapter; the other rosters (`bmapNN_mikata_c`, the slots
  `SallySetByGroup` and `Dispos` lay out) can list a unit before it joins (Ranulf in Ch.21's), so the first one listing a unit counts
  only for a unit nothing else adds (the look-over, 2026-11-26); a recruit who joins during the battle (a talk, or the chapter's end: Haar by Jill's talk in Ch.23, Geoffrey after Ch.24)
  is yours from the next. A laguz brings its class's strike. The rosters an opening places only when a chapter is started from the
  debug menu with no army (`_mikata_n`/`_h`/`_m`, `always_dbg`) and a cutscene's `_event` groups are no one's. Radiant Dawn's
  chapter rosters (`bmapPPCC_mikata_n`/`_h`) are developer-start templates (`EvDevStart`) with the gear a unit should have by
  then, not what you carry (Micaiah's list a Thani from Part 1 Ch.3; it's a base conversation's gift before Part 1's Endgame):
  a unit's gear counts only at its first roster, its first join into your army (`JoinRank` or `Join` to team 5, or -1 for a record
  of side 0, never a join to another team: Part 3 Endgame's Skrimir and Tibarn, Pelleas to team 7; `SallyAddByGroupRank`; a group the
  battle places on your side: Lehran in Endgame (5); the startup script's `TEAM_` moves into team 5: Lyre, Fiona) or hand-over
  (`UnitTransferToForceByPID`, or `UnitTransferToForce` on a unit `UnitGetByPID` looks up: Volke, Gareth, Nasir), with what it carries
  in that chapter's battle (`build-fe10-items.py`'s `kit()`, the look-over, 2026-11-26), never from a scene's cast (`_op`, `_ed`).
- **A foe's gear is on the map:** tapping a foe's tile says what it carries on the chosen difficulty (Fates, from the placement
  files: an item slot's flag word leaves it off the difficulties whose byte is 0xFF; Awakening, each slot's level per difficulty,
  which leaves it off, steps a foe's weapon up its series or forges it, as the program's item loader does; Engage, a unit's own
  person record's items before its placement's, as the program's `CreateFromDispos` gives them: Jade's and Saphir's, the Fell
  Xenologue's summoned Emblems').
- **A weapon only foes carry has no forge or refine table**, and a green unit's gear is yours only if the unit joins your army
  (Engage: `UnitJoin`; Fell Xenologue's Generals and Chapter 12's villagers give you nothing).
- **Engage's emblem weapons** (every emblem's engage weapons, and the copies the foes' emblems carry) are off until "Show emblem
  weapons" is ticked, as Fates' visit and battle rewards are; the new-weapon count leaves them out. **Its engravings** are a picker on a weapon's datasheet: the pick's
  numbers are added to the stats shown and to the refine table, from the chapter its emblem is yours and the smithy is open.
- **Foe-only weapons are listed, marked as not available to the player** (the red X icon, a note on the page and a
  "Hide foe-only" switch), with the foes who carry them: Ashnard's Gurgurant, Rewarp, Alondite, Radiant Dawn's Judge (Ashera's own),
  Fates' Kukris, Bölverk, Skadi, rocks and saws. A boss's weapon only counts where the boss is a unit you can see on the map. In Fates they come from the
  game's item table (`src/data/weapons/foeOnly.ts`) and each map unit's `carries` (the placement files' non-drop item slots).
  Lilith's Astral weapons and Draconic Rage (Corrin's own dragon-form attack) aren't a foe's, so they're in no list.
- **Leave out:**
  - weapons fixed to the map (ballistae, onager, fire orb); Shadow Dragon's ballistae are items a Ballistician carries, so they're
    listed (a Ballista category);
  - attacks a boss's AI makes on the spot, never in anyone's slots (Radiant Dawn's other Judges: Ashera's map-wide attacks and
    silence and paralysis waves, Sephiran's and Dheginsea's map-wide attacks, Lekain's silence wave);
  - codes-only items.
- **Steal rules are per game:**
  - PoR: unequipped weapons whose weight is at least 1 under the thief's Str. A foe's second weapon counts.
    A silenced foe's lone tome counts once they use an item (Rexaura). A weapon no base sells or forges says which foes it can
    be stolen from ("Steal from Warrior"); common ones don't, so the list stays short.
  - RD: everything can be disarmed except `/L` slots, `sealsteal` items and Ashera's. A weapon no base sells, bargains or forges
    says which foes it can be taken from ("Steal from Myrmidon": the Venin weapons), never one locked to its unit (each map unit's
    `locked`: the Black Knight's Alondite; Ike's Ragnell in Part 3 Ch.13 on every difficulty, its `sealsteal` flag locking it as a
    `/L` slot does though the files leave the slot unlocked on Normal and Hard: the audit, 2026-12-05).
  - A weapon only a cutscene's cast or a roster's template carries (Radiant Dawn's Slim Lance) is codes-only: left out.
  - Thracia 776: capturing a foe takes everything it holds, so what a foe one of your units can capture carries is a source
    ("capture to take it"). Not every foe can be captured (traced in the code: `data-raw/fe5/README.md`): its Con, its own plus its
    class's base held at 20, must be below the captor's (a mounted foe's counts as 20 until Sleep or a script's Dismount knocks it
    off), so a foe at 20 never can be, nor one whose skills bar it (Fred, Olwen, Kempf, Saias, Ishtar, Altena, Bharat). A thief's
    Steal takes any item, weapons included, from a foe slower than the thief, when it weighs less than the thief's Con (both held
    at 20), so a foe capture can't take is robbed instead where a thief could be ("a thief with more than 12 Spd can steal it":
    Gustav's Adept Manual, Bharat's Thrud's Scroll). What neither can take is foe-only (the Loptrian Fang, at Con 20 and Wt 20;
    Chapter 5's Shadow Sword, whose arena door takes Mareeta away when it opens). A capture line stays where the item's other sources
    all come later on its route or are on another route only (Misha's Ridersbane in 17A doesn't drop Chapter 8's captures), and a foe
    that joins at the chapter's end brings the copy it's captured with, counted once, as it joins (the look-over, 2026-11-26). A green
    army the chapter makes hostile to yours (the chapter record's +0x2A bit 2: Chapters 14 and 17A) stays green, as the game draws it,
    each of its units saying it's hostile to yours and not to the enemy, and counts as a foe for capture. An item that turns into
    another as it's taken (`$83:B1A9`: the Venin weapons and Venin into the iron ones or Fenrir, Petrify into Fenrir) is foe-only,
    its foes' lines saying what it becomes, the taking credited to that item, and no foe's gem badge names it (the user's call,
    2026-12-05: they lose their effect as they're taken).
  - Mystery of the Emblem: no stealing; a foe drops what's in its item slots (and its gold), never its weapon slots.
  - Awakening: no stealing (its skill list, SkillData's RSID_ names, has no steal skill); a foe drops what its placement record marks
    to drop.
  - Echoes: no stealing; a foe drops its one item when its placement record marks it, and its person record can drop another at random
    (with its rate), said in the foe's note without the drop badge (the user's call). The monsters' claws, fangs and breath are their
    classes' own weapons: listed foe-only.
  - Shadow Dragon: no stealing (its text has no Steal command); a foe drops what its placement record marks to drop.
  - Shadow Dragon and the Blade of Light: no stealing; a defeated foe drops its second item to the unit that beats it, never the one it
    fights with (Gradivus and the Falchion are Camus's and Gharnef's second items).
  - Gaiden: no stealing and no shops; a defeated foe drops its one held item to the unit that beats it, and a foe holding nothing may
    drop its kind's item at random (15:$F225: Astra, Sol and Luna come only so), said in its note without the drop badge; the
    chapters' random armies and the monsters a boss's death gathers at a spawn point drop so too (the audit, 2026-11-29).
- **Awakening's random items are listed as such:** event tiles (a random item from the game's event-tile pool, from the first chapter
  that has event tiles), travelling merchants (a location's extras and the rare items, "sometimes sold"), and the DLC maps whose foes the
  game picks at random ("Random foe" on the map, as The Sacred Stones' random monsters). What the world map's skirmish foes can drop
  is left out for now (the user's call: no file read so far gives it, `data-raw/fe13/README.md`); once it's found, it counts as one
  general line ("Dropped by skirmish foes"), never each drop table's or foe's own. Renown
  rewards and DLC sources sit behind their own switches on the weapon page, like Fates' visit and battle rewards.
- **The Sacred Stones' random items are listed as such too** (the audit, 2026-12-05): what a random monster may drop (its class's
  second items, read from the game's tables) is "Potential drop from a repeatable map" (the user's words) on each Tower of Valni or
  Lagdou Ruins floor and skirmish it can stand on, and its random chests say their chance ("Sometimes in a chest (40%)"); the
  postgame's recruits' gear counts from the story's last chapter under the block (`afterStory`).
- **Echoes' items come from exploring, not shops** (the game has no gold): dungeon chests and glinting finds, the random pools of
  barrels, pots and boxes ("sometimes", with the chance), villagers' and the story's gifts, recruits' items, drops, and evolving at a
  blacksmith (a weapon, or a Rusted item: each copy becomes its own weapon), counted from when both the weapon and a blacksmith are
  reached. A place counts from the next chapter after the battle beside it on the world map. A game with no shops has no stock filter.
  The amiibo dungeons' sources sit behind "Show amiibo items", the DLC's (Fire Emblem Wiki's: `scripts/fe15_dlc.py`, from Act 1,
  when the world map's Connect menu opens) behind "Show DLC items".
- **A shop that stays open once reached** (The Sacred Stones' world map towns, Awakening's shops at each location) counts from the
  chapter after its town's, for the rest of the route; a shop on a tile no unit can enter isn't one.
- **Each copy of a weapon is counted once.** A unit's starting items are a source in the chapter it first joins a story or route,
  never again where a script only loads it back onto the map (FE7's openings reload your units every chapter without
  preparations; the loader reuses the unit, so it's no new copy). Alternatives count once each (10A or 10B; either version of a
  split chapter). A copy that comes one way or the other is listed both ways, each row saying which (the user's call, 2026-11-26:
  the deserts' Deen and Sonya, "Dropped by Deen, in the north desert", "Carried by Deen on joining, if Celica's army takes the south
  desert"). What a foe holds is only said for a weapon nothing else gives (the GBA games' thieves can't steal weapons). A shared
  chapter's gear that depends on the route that led there holds only on that route under the spoiler block (`via` on the line: The
  Binding Blade's Yoder, Mulagir after Ilia and Maltet after Sacae).
  Tested per game (`fe7.test.ts`: no one joins a story twice). Every game with routes (FE8, Three Houses) does the same.
- **"Where it turns up" is one row per way of getting it, per story or route, with the chapters in a row:** "Sold at the armory
  (Eliwood's story): Ch.12, Ch.13, Ch.14", never a line per shop (`src/logic/sourceRows.ts`; a game with routes names them in
  its config's `routeName`). Where a game's maps are places you can go back to (The Sacred Stones' and Awakening's world maps), a
  shop or merchant goes by its town instead: a fixed place, not a step in the story (the user's call).
- **Fates' weapon page lists the maps that give a weapon under "On the maps"**, one line per chest, village or foe ("Birthright 26:
  Xander · Dropped by Maid"), a foe placed on every difficulty once, and the list folds away behind its heading past five lines.
- **Items the game gives one name get their own entries:** Ganglari is Corrin's Chapter 2 sword (7 Mt, E) and, as "Ganglari (reward)",
  the 16 Mt Battle Points reward that costs HP; Fujin Yumi has a "(Bronze form)" in Heirs of Fate; Shadow Dragon's weaker Falchion,
  Chapter 24x's gift, is "Falchion (24x)"; The Binding Blade's Torch staff is "Torch (staff)", apart from the one-use Torch the
  vendors sell (the user's call, 2026-12-05). The generators suffix the second
  (`build-fates-items.py`, `build-fates-units.py`, `build-fates-chapters.py`), so a kit or drop can't mix them up.
- **No flavour descriptions.** Only what the weapon does, in its datasheet (the Bamboo Yumi gets none).
- **A weapon's notes never name the final boss** (the user's calls, 2026-12-05): The Binding Blade's dragonstones are 'Dragons only'
  (the lock is the Manakete and Demon Dragon classes), and its legendary weapons say nothing of the Demon Dragon their list leaves out.
- **What a weapon does is read from the game's code, not its description or a wiki:** Path of Radiance's Flame Lance and Bolt
  Axe deal magic damage because of their second type, which also puts them in the magic triangle; Radiant Dawn's white dragons'
  Breath is magic the same way (second type `neutral`, outside the triangle; its magic swords' second types are physical); a
  description that disagrees with the code loses (the Runesword heals the full damage).
- **Hidden growth changes go on the datasheet** (Path of Radiance's weapons change a Fixed-mode level-up's growths): shown here,
  and in the Unit Planner later.
- **A laguz's own attacks are listed like weapons** (Path of Radiance: claws, breath and beaks, in a "Strike" category, named by
  their class where the game gives several one name: "Claw (Lion)", "Beak (Tibarn)"), with no price and no forge. Radiant Dawn's
  come from each class (JobData +0x1c), one entry per family, named by race and whether it's the royals' Great form even when
  one unit has it, for consistency (the user's call): "Fang (Lion)", "Great Fang (Lion)", "Great Talon (Hawk)"; the black
  dragons' two plain Breaths go by class ("Breath (Dragon King)"). Their higher forms (rank S and SS) are in their rules, and the
  map's gear lists them (a laguz moves up a form as its Strike rank rises from attacking, the slowest rank to raise, and a regular
  family never becomes the Great one: the user, in the game). Ashera's Judge is a strike by its game type, so it's under Strike
  too, but it's in her slots, not her class's: its page names who carries it.
- **Radiant Dawn's cards (Spectre, Reaper, Daemon) are listed in a Card category of their own:** items that attack, never
  equipped, with Mag plus their Mt against Res; what the code does with them (no counter, no triangle, not for magic users) is in
  their rules.
- **Effectiveness says when it applies:** Path of Radiance's beast, dragon and bird targets are transformed laguz only.
- **Effects are pixel icons:**
  - Effectiveness shows its target: helm (armour), dragon head, wing, horse head (horseback), lion head
    (Tellius beast laguz), monster, a cracked wall (breakable doors and walls: Path of Radiance's axes), a ballista (Shadow Dragon's
    Ballisticians).
  - Brave has its own icon, and might boosts use one up arrow.
  - "No crits" and "no skills" always go together.
- **Effective weapons show their boosted Mt.**
- **A Hit the game uses for "never misses"** (Engage's 255 with its never-miss skill: Surge, Elsurge) shows no number and says
  "Never misses" (the user's call, 2026-12-14).
- **Foe-only classes are left out of class lists** (Stoneborn).

## Items

- **Every game has an Items tab beside Weapons & forging** (the user's calls, 2026-12-06): every non-weapon item the player can come
  across, with what it does read from the game's code and data (its uses, what it heals or raises, who it promotes, what it opens), its
  price, and where it turns up, as a weapon's datasheet. In it: consumables (Vulneraries, Elixirs, torches, antidotes), stat boosters,
  promotion items, keys and lockpicks, held or equipped items (rings, shields, growth scrolls and shards), and treasure to sell (gems,
  gold bars). Not in it: gifts, meals, ingredients, cosmetic accessories, story and event items, items the player never sees (a boss's
  own), and skill scrolls and manuals (the Roster treats them as skills, saying the item teaches them).
- **What an item does to others goes on the item, not on the weapons it touches** (the user's call): the Delphi shield says it cancels
  the bows' and Aircalibur's effectiveness against its holder; the bows say nothing of it.
- **Under the spoiler block an item is listed from its first fixed source** (a shop, a chest, a village, a drop, a recruit's gear),
  never from a random one (Fates' scout maps' shiny spots, random loot), which its datasheet still lists.
- **The common items are listed only where they're sold or lie in a fixed place** (the user's rule, 2026-12-09, every game): the
  Vulnerary, Elixir, Concoction, Door Key, Chest Key (any number of uses), Torch (the item, never the staff), Antitoxin and Pure Water
  name the chapters whose shops sell them (secret shops and world map towns included), their chests, villages, houses and hidden
  spots, and the story's gifts (a scene's, a talk's, a reward's: the user, "gifts are good to keep"), never a drop, a foe's or a
  unit's items (starting gear included) or a chance (`src/logic/commonItems.ts`); the maps still show every drop. One that only
  drops and units' items give in a game (Path of Radiance's keys) stays listed, from its first such source, saying so. What they do stays. Any other item whose "Where it turns up" passes 10 lines (each row one line: all of one kind in
  one story is one row) is told to the user, as it may get the same treatment.
- **Rolled out game by game** (the user's call): the six games the audit had passed (FE1-FE6) first, each later game's items as the
  audit reaches it.

## Battalions (Three Houses)

- **Battalions are a tab of their own, never in the weapon list** (the user's call): every battalion something gives you, and those
  only foes lead (marked foe-only, like foe-only weapons, with who leads them). Each says its stats at levels 1 to 5, its endurance, the
  Authority rank it needs and who can equip it (the program's own check: rank, and a unit whose class flies only a flying battalion),
  its price where the guild sells it, and its gambit: Mt, Hit, range, uses, the game's help text and a small picture of its area.
- **A gambit's area is drawn from the program's own area builder**, run for a target straight ahead (`scripts/fe16_code.py`), never
  copied from a wiki picture.
- **Where a battalion turns up reads like a weapon's sources**: the Battalion Guild by house in White Clouds and by route after (and
  where a route's guild stops offering one), what a battle's end gives with what it needs ('if Hanneman is in your army'), quests.
  The spoiler block lists a battalion from the first chapter it turns up in, on the route being walked.

## Maps: the chapter lists

- **The main dropdown is the story as everyone plays it**, including chapters that unlock automatically and
  can't be skipped once unlocked (the GBA games' X chapters).
- **The second dropdown holds what's optional:** post-game maps and chapters you can skip once they're
  unlocked: Fates' paralogues (Mozu's, the children's recruitments), DLC, and trial maps; Echoes' battles the world map lets you
  leave unfought (another way on, no move check needing them), Act 6 and the amiibo ordeals (the user's call). Of two alternatives
  where only one is fought (Echoes' two deserts before Grieth's Citadel, Gaiden's before Fort Geeth: the leader Celica's army beats
  there falls, the other's army withdraws to the fort and its leader joins by a talk), one stays in the story and the other is listed
  here, both saying so.
- **Fates' challenge battles are a third dropdown ("Challenges"), a list of their own:** a rerun of every chapter's or
  paralogue's map the game lets you scout (its chapter record's flag and route mask, not just an encounter file: Chapter 2
  has one but can't be scouted), on Birthright and Revelation (Conquest has none). A chapter's
  challenge opens at the next My Castle visit after that chapter is cleared: scouting is a menu of the castle's world map
  (`CastleSpotSelectMenu`'s `MI_Encount`), and the castle first comes before Chapter 7 (the first chapter records with its bit,
  `CASTLE_FROM`), so Chapters 3 to 5's challenges open with Chapter 6's, and Revelation 16's after 17 (the look-over, 2026-11-26);
  a paralogue's opens with the paralogue (the app can't know it was cleared).
  Each goes by its scout name, the chapter's location ("Cemetery in a Deeprealm" for Rhajat's), never the chapter's title.
  It isn't a rerun but a map of its own on the chapter's, with everything spent: every tile in its second state at once (every
  bridge down, every vein's and the chapter's changes made, every breakable broken, every door, chest and village used up,
  Revelation 10's snow cleared), nothing left to trigger. It shows its start tiles, both foe groups at once (each
  outlined in its own colour and numbered, "Group 1" and "Group 2": a battle has one group, either one, or both in a
  dual-boss battle), each group's boss tile (paired half the time) and how many foes it fields per difficulty, and the two
  shiny spots (fixed tiles, with what they can give). A group's foes fill its tiles in a random order: no sections within it.
- **A world map's skirmishes are never in the story's list** (the user's call). Each goes by its location and opens with it (a
  chapter's once the chapter is cleared, a paralogue's with the paralogue; at the route's end where the route plays no chapter
  there). Awakening's Risen skirmishes are a list of their own, in a dropdown of their own like Fates' challenges: the chapter's own
  grid (scripts/Encount.cmb) with its <key>E file's start tiles and two groups of Risen the game fills (outlined), and the travelling
  merchant's tiles, used in place of a group. The Sacred Stones' are optional grind maps, so side maps, listed with the Tower of
  Valni and the Lagdou Ruins ("Skirmish: Za'ha Woods, line-up 1"), and the story chapter whose map they're fought on says so. Each is
  one of a location's three line-ups (its deploy tiles go with each) on the chapter's map destroyed, like Fates' scout maps (the
  user, in the game): the changes the game's skirmish opening makes (villages, houses and shops in ruins, snags cleared, doors
  open), nothing on it doing anything, fog half the time unless that opening turns it off, and the monsters a line-up may leave
  out saying so, with the share of them the opening places. Echoes' dungeons' skirmishes (the battles their wandering foes start)
  are a list of their own too (the user's call), each opening with the first story battle after its dungeon.
- **A story that splits into routes lists the chapters everyone plays under a button of their own, leading into a button per route
  with that route's own chapters** (Fates: Common, Birthright, Conquest, Revelation, its shared Chapters 1 to 5 never called "Prologue",
  the game's scripted battle: the user's call, 2026-11-26; The Sacred Stones: Prologue to Chapter 8 with 5x,
  then Eirika's and Ephraim's from Chapter 9: the user's call). Side maps fought on a shared chapter's map (its skirmishes) go with the
  shared chapters too.
- **Three Houses' routes are the route select** (Crimson Flower, Silver Snow, Azure Moon, Verdant Wind), each listing its house's
  White Clouds chapters first; its auxiliary battles (the repeatable side battles of free days) are a third dropdown of their own,
  'Auxiliary battles', like Awakening's skirmishes, and Cindered Shadows (the DLC's side story) is a route of its own, its battles as
  its chapters (both the user's calls).
- **Engage's lists** (the user's calls): Fell Xenologue (the DLC's side story, its own cast) is a story of its own, its battles as
  its chapters (a story select, like Cindered Shadows' route); the Tempest Trials are a dropdown of their own (the Relay Trials, online
  co-op maps, are left out); its skirmishes are a dropdown of their own, as Awakening's.
- **When it's unclear which list a map belongs in, ask.**
- Leftover or test maps on the disc (RD's `lmap`, tutorials, debug maps) aren't listed.

## Maps: terrain

- **Terrain codes are two characters** (`scripts/terrain_codes.py`, which also writes `src/data/maps/terrainCodes.ts`).
  The first is the group: `t` terrain, `b` bonus, `h` healing, `d` damage, `w` wall or blocked, `o` object, `s` changes
  during the chapter, `e` an effect laid over a tile whose own numbers still count under it (Engage's Dragon Vein terrain and
  miasma), `v`, `c`, `r`, `k`, `p` and `q` a village's, a castle's, a town house's, a church's, a prison camp's and a small stone
  fort's pieces, `g` ground drawn as the map's art shows it with the numbers of the terrain the game calls it (`ga` a plain's dirt,
  `gb` a town's paving, `gf` a road's paving, `gg` a road drawn as grass, `gh` a road of boards), `n` more bonus tiles (the `b` group
  is full: `na` a mountain drawn as a rocky shore, `nb` as a ship's raised deck, `nc` a castle floor as a stone bridge's deck, `nd`
  supplies that work as a fort: Echoes' 補給, Gaiden's forts since the final pass, 2026-11-27, the user: not really forts), `x`
  more objects (the `o` group is full: `xa` an obstacle, Fates' 障害物, its own mark: the user); the second numbers it (a-z, 0-9). Each code means
  one thing in every game; a new kind of tile gets a new code in its group, and each game maps its own tiles onto the codes there.
- **Walls are drawn by what they are on the map** (the user's call: so a ruin in a forest reads as a ruin and a castle as a castle):
  castle, ruins, village, temple, sandstone, snow, wood, a roof, the void beyond a map, each a code of its own with its own look (a
  colour from the game's art and a line pattern), by look at the game's own tiles; a kind fliers cross (a village's houses and walls, a
  ship's sides) keeps a code of its own. The GBA games first (`scripts/gba_walls.py`; their Roof terrain is drawn as its tileset's
  wall, its art a wall's top, never a roof's tiles: the user); other games' walls and other tiles to follow.
  A village's houses and walls (fliers cross them) are little red-roofed houses on its yard, fenced along the village's outer sides
  (its entrance counts as inside), the yard its map's plains a shade darker (the user's pick, design E).
- **A multi-tile building is drawn whole** (the user's call): a village's houses and walls and a castle on open ground are pieces
  of a little building, a sprite for each place in it (`va`-`vi`, `ca`-`ci`: a-c its top row left to right, d-f its middle, g-i its
  front), not one tile repeated: the village a fenced yard of houses, trees and a well, the castle its towers, battlements, keep and
  walls around its gate. A tile's place comes from which sides the building goes on past it, so a 3 x 2 building takes the top and
  front rows and a wider one repeats its middle; buildings side by side, three columns each with an entrance under each middle, are
  apart (`gba_walls.place_pieces`). Each piece works as the tile it replaces (a village's let fliers over, a castle's no one).
  A village of two tiles (Shadow Dragon and the Blade of Light's and Mystery of the Emblem's: a wall over the village you visit) is
  drawn as the game draws it, over three tiles wide and two tall (the user's call: not a house under a block; it's why the game always
  puts grassland beside it): a small house about a tile wide with a low stone wall close round it (the user's second look: not a
  mansion), its door on the one you visit, the wall's sides on the grass either side (those tiles stay grassland); the same razed is a
  ruin over its two tiles. Shadow Dragon's and New Mystery's (the DS games) are drawn as they draw theirs, a walled compound of little
  houses round a paved yard, its gate on the village you visit, half a tile onto the grass either side, or the dirt or paving the art draws there, never chopped (`walledVillages`: the user's
  calls, 2026-11-22 and 23); a village destroyed before the battle (its tile rubble) has its houses in ruins over it. A DS castle one tile tall
  over its gate is a castle three tiles by three, as they draw it: its top on the open ground above, its corners beside the gate (New
  Mystery's Chronicles 2: the user, it was too small). A castle's gate row under its pieces (Mystery of the Emblem's seize tile between its flanks, which keep
  their own stats) is drawn as the castle's front, so the castle stands whole; Gaiden's small forts are a design of their own, a stone
  fort seen from above (`qa`-`qi`: big blocks, a capstone on each corner, its middle on the fort's stone floor with the fort tile and
  its stairs; the user's call, not a castle's towers), the forts of four corner walls round a cross of floor the same, and Echoes' the same as Gaiden's (`map_pieces.small_forts`).
  Thracia 776's buildings entered by a gate (a block of outdoor walls three tiles wide and two or three tall, its gate in the middle of
  its front or on the doorstep below it) are drawn whole as its art shows each (the user's calls: forts and halls, not blocks of wall;
  `gate_buildings`): a castle `ca`-`ci` where nothing in it is warm, a timber hall `la`-`li` (tall gabled roofs) where its top row's
  grain runs across, a wooden fort `ja`-`ji` (logs between crenellated towers) where it's warm all over, else a stone keep `ma`-`mi`;
  each with the outdoor walls' numbers, named by the building, the gate in the front drawn as the building's door (a castle's keeps the
  gate's mark, as every game's castles do). Its Supply tile is a supply depot, a round storehouse.
  On the zoomed-in maps (the GBA games' and Thracia 776's, `villageBuildings`: the user's calls, 2026-11-22) a village is drawn as the
  building the game draws in its lot, not a yard of little houses (MapViewer's `buildings`): a lot's columns shared out among its
  entrances, each a building at most three columns wide round its door, from the lot's top to the entrance's row; a house's red roof
  and plastered front, a shop's roof in its kind's colour (an armory slate, a vendor green, a secret shop purple) with its sign hung over
  its door (a sword, a potion, a member's card; on a dark board, the symbol bright, where a game takes it: `clearSigns`, Thracia 776's,
  The Binding Blade's, The Blazing Blade's and The Sacred Stones', the user: the sword was nearly invisible on the light board; every
  game's, the frozen ones' too, 2026-11-23), an arena a colosseum; an inn (The Blazing Blade's Badon, a
  house to the game, nothing to visit) a house like any other (the user: no need to tell it apart); a shop on a
  ship's deck its icon on its plaque, not a house (`deckShops`: The Blazing Blade's Chapter 17, the user: houses make no sense on
  boats); a building the user turns round drawn mirrored, each tile its partner across the block (`mirror`: Lyn 6's house, its door
  over the cobbles; Chapter 12's tower); columns further from every entrance a house of its own no one
  enters, but a lot four columns wide with one entrance two houses two wide side by side, the other's door shut (The Sacred Stones'
  Chapter 5: the user); a lot round a castle gate a castle drawn whole round its gate (The Sacred Stones' Eirika 12), walls three by two round a gate
  standing alone too (The Binding Blade's Chapter 23's gatehouse: `gba_walls.gatehouses`). A shop alone on its tile is a small house of
  its kind, an arena alone its colosseum. The GBA games' zoomed-out maps (their world-scale tilesets, `gba_maps.ZOOMED_OUT`, marked
  `zoomedOut`: the user's call, 2026-11-23) keep their villages as fenced yards of little houses, each yard three tiles by three drawn
  by its place in it (a house beside it no part of it), and every building alone on a tile (a house, a shop, an arena) its icon; only
  the zoomed-in maps have the big houses three tiles by two and two by two (a lot round a castle gate is the castle on either).
  Sacae's plains (`gba_maps.YURTS`, `yurts`: The Binding Blade's 18B to 20Bx, The Blazing Blade's Lyn's prologue) have yurts, as
  their art draws them (the user's call): a house on its tile a little white yurt, a castle drawn whole a chieftain's great yurt with
  four small ones at its corners and red steps down to its gate, each tile its piece by its place in the block.
  Thracia 776's houses keep their own pieces: an entrance in a house's front row (its house tile,
  a village, a shop) is the house's door there, a shop's roof in its colours, and a house of one row on the map's top edge is its front
  (its roof off the map), three tiles round its door, its bottom by its kind so the buildings there still part (an arena its
  colosseum's arches, a supply depot its wooden front under its thatch, a shop or a house its roof's eaves in its colour: the user,
  Chapter 20); its one-tile houses (Chapter 14's walled town, 17A's and 17B's, outdoor walls by their art) small houses over
  their tiles (`decor`) standing on grass, as its art draws them (the user: not on the street), the town's walls their stone's grey; a house razed before the battle in ruins round its ruined door; a
  house on its own tile, and a supply depot, on the ground round it like every house, not a block of its own (the user, 2026-11-23);
  a church alone on its tile the church, on grass as its art draws it, never a house drawn over it for its visit (Chapters 15, 17A
  and 21: the user). A town
  house with no door mat before it has its door in the middle of its front (Path of Radiance's Ch.1: the user).
- **What can be visited stands out** (the user's call): a house tile with nothing to visit (the GBA games' town houses, stood in for
  Avo 10: nearly all of them) is drawn as the village's scenery, a small brown-roofed house on its yard, and says so on the tile and in
  the legend; the villages, houses with an event and shops keep their own icons (`visitable`, `sceneryHouse`). A house's door says
  it too (the user's call, the zoomed-in maps first): open where there's something to visit, shut where there isn't, never a door mat
  in its own front row. A visit in front of a
  town's house drawn whole (the Tellius games') is its door mat, not a little house before the house, and the house's door is over
  each mat (`doorMat`; the user's call: the little house fits the older games' zoomed-out villages, not a whole house's front).
  Thracia 776's houses standing alone with no location event (nothing to visit or raze) are the same scenery, `ot` with the house's
  numbers (`lone_houses`; the user: a house, not a bare tile). Fates' buildings (建物) in a block two to six tiles wide and up to four
  tall, none of it changing in the battle, are each a house drawn whole (`ra`-`rr`, the building's numbers, named House), the
  village before one its door mat (`build-fates-terrain.py`; the user: villages and houses, not blocks of wall); a challenge battle's
  spent village has its house in ruins and the village before it rubble-strewn ground (`ruins`: the user's call, a challenge's
  villages as ruins), and the buildings Revelation 10's snow buries, uncovered in its challenge, stand in ruins too (the user), its walls in lines
  one tile wide a village's low walls, and the corners its snow leaves uncovered no houses alone (`NO_HOUSES`, as the DLC's temple
  plaza's stone works); a map whose structures are all ruins in ruins (`RUINED`: Conquest 15's houses, closed villages and buildings); a building block
  that's a fort a castle drawn whole (`FORTS`: Chapter 3's); a ship's floor its deck and its sides its wood, in its challenge too, every
  wall and partition joined to them the ship's too, no stone on a ship (`SHIP_FLOORS`: Revelation 14's, Paralogue 3's, Birthright 11's
  and Conquest 16's, Revelation 12's, Conquest 10's boats; the user), a port's other partitions its low stone walls (`STONE_PARTITIONS`:
  Conquest 10's canals, Revelation 14's); boats moored in rows all deck, each partition at a boat's end its bow over the water pointing
  away from its deck (`BOATS`, `boatEnds`: Birthright 12's and Conquest 14's, the user: a cap for the boats' ends, turned and mirrored);
  Birthright 17's and Conquest 8's buildings ice crystals two by two and a frozen round fountain three by three (`ICE_MAPS`, `decor`
  'ice' and 'frozenFountain', the user); Birthright 8's houses round yurts (`YURT_MAPS`), Birthright 9's blocks three by three in its
  gravel small gardens of a tree and stones (`GARDEN_MAPS`), Birthright 22's buildings market stalls two tiles wide in three paints
  (`STALL_MAPS`), its cobbled cross of streets and Birthright 14's stone road (`COBBLES`, the plain's numbers), Birthright 19's void
  beside its floors its buildings' timber walls (`TIMBER_WALLS`), Conquest 21's partitions its terraces' cliff edges, Conquest 15's and
  Revelation 19's obstacles the sky below where its render shows sky, else its cliffs' rock (`SKY_RIFTS`), Conquest 24's cherry trees
  big trees and boulders two tiles by two (`BIG_TREES`), Chapter 5's rubble varied, Conquest 12's pots on its floor and its walls a step
  under it, Revelation 25's floor stone (`FILLS`), Paralogue 20's houses over its villages as its render shows them, roofed grey, its
  stalls by their paint and its streets cobbles (`TOWN_HOUSES`, `TOWN_STALLS`, `greyRoofs`, `PAVED_FLOORS`), Paralogue 21's houses
  all roofs seen from above in their render's paints (`ROOFS`), the museum plaza's buildings crates and a pedestal, not villages
  (`CRATE_BUILDINGS`), Ballistician Blitz's house the small walled house of Shadow Dragon and the Blade of Light, the map's own game
  (`WALLED_HOUSES`; since the notes of 2026-11-27 a house three tiles by two drawn whole, its village its door mat: 'you dont interact
  with it on the door tile but on the doormat tile'), Before Awakening, Awakening's Chapter 2 tile for tile, its road where the user put Awakening's and the rest grass
  (`COBBLES`, `NO_DIRT`), Boo Camp's muck a bog with no icon and its mist a dark fog, not water (`muckAsBog`, a Mist tile's look),
  Conquest 19's dead tree a snag; all the user's calls, 2026-11-24. Their tenth look: Revelation 13's docks and piers wooden boards (`DOCKS`,
  `gi` with the floor's numbers, each found by its planks' stripes in the render and checked by eye), its five pale plank
  crossings wooden bridges read off their boxes (`FLOOR_BRIDGES`: `bridgeFloors` and `wholeBridges`, the floor's numbers kept: the user), Ghostly Gold's partitions low stone
  walls (`STONE_FENCES`), Birthright 22's walkway along its top wall cobbles, Birthright 9's floor a step lighter than its walls; a
  challenge's spent village with no house over it drawn as the ground round it, its numbers kept (`bareTiles`: Revelation 14's, until
  houses stood over them, 2026-12-25), and a
  warp's sigil drawn where the chapter's walls are spent (Revelation 18's middle sigil). Their notes of 2026-11-26 (Fates frozen
  again after, the user's OK): Boo Camp's partitions (低壁) drawn as its walls and its bridge railed over the hot spring's muck
  (`looksAs`, `DRAWN_AS`); Ghostly Gold's partitions its photos' grey stone and its rubble on its grass (`standOn`, `STAND_ON`);
  Museum Melee's Exit (出口) a purple pad on the floor, named Exit, and its sky (空) the void (`SKY_VOID`); Birthright 27's two
  flights either side of its carpet stairs (`STEPS`); Conquest 23's three partitions braziers, Radiant Dawn's lit torch
  (`TILE_DECOR`), Conquest 26's torches (篝火) candlesticks (`NAMED_DECOR`); Revelation 13's obstacles on the stone or the dock's wood
  under each in its photos; Revelation 21's rooms red and blue as its photos show the battle starting (the other way round from the
  user's scouting screenshots). The final pass (2026-11-26, the user's notes): Paralogue 16's partitions candlesticks ('candlesticks and
  lighting'), Paralogue 22's candles from (11, 23) to (17, 12) and the rest tables holding vases, one table along each run of three
  (`PARTITION_DECOR`, decor `vaseTable`), their challenges the same; Museum Melee's partitions, and its boxes joined in pairs, wooden
  fences bold as Radiant Dawn's, its single boxes crates and its breakable walls stone bricks in its walls' grey, its photos' cracked
  grey stone (`FENCE_MAPS`). Their notes of 2026-11-27: Birthright 9's flight the gap in its wall, rows 2 and 3, not the plain below
  (Conquest 18's the same map), and Birthright 24's four flights each two tiles by three, whole (`STEPS`); Birthright 25's floor a step
  lighter and its walls darker, Conquest 7's stone bridge a dull grey (`FILLS`); Conquest 14's partitions at the map's edges boats' ends
  moored off the map, their bows pointing in as its field draws them, and its small boat at (23, 4) to (25, 4) a bow at each end of its
  hull (`BOAT_ENDS`); Conquest 25's healing hall the map's stone floor under its healing marks (`STAND_ON`); Vanguard Dawn's and the
  Witches' Trial's partitions low stone walls (`STONE_FENCES`), Vanguard Dawn's rubble crates and sandbags by tile, as its photos show
  them (`RUBBLE_AS`: the sandbags on the floor round them), and its courtyard's west breach a ledge pointing west, out of it
  (`LEDGE_UP`, `ledgeUp`). Their notes of 2026-11-28: Birthright 9's gaps in its walls from the garden flights too, (4, 8), (4, 14),
  (22, 8), (22, 14), (7, 15) to (8, 15) and (18, 15) to (19, 15) (`STEPS`, Conquest 18 the same map), and Vanguard Dawn's (15, 13)
  sandbags (`RUBBLE_AS`); Boo Camp's breakable walls at (11, 12) to (14, 13) its brick walls, cracks kept (a breakable wall drawn as
  the walls round it takes their look, its partitions drawn as its walls too: "(11, 13) to (14, 12) is brick walls"). A decor over a
  tile fliers cross says so in the legend. The chapters written by hand take the builder's looks too
  (`index.ts`'s `withGameLooks`); a hall's few plain tiles its floor (`PLAIN_AS_FLOOR`: Revelation 25's); a pot on its round stone base; Birthright 21's walls standing alone two tiles by two are its statues (`decor`, the user's call; elsewhere the
  same blocks are crystals and rocks, kept as walls), Birthright 24's block five by five its great dragon statue, facing down, its head at the bottom (the user, 2026-11-27), Birthright 25's walls
  standing alone in its halls its pillars (`decor`: the user's calls); where its buildings join into blocks the house rule can't part
  (x21's town, its houses and walls all Edifice), the render's roof colours part them (`fates_ground.ROOF_COLOURS`, each colour's
  blocks a house); a map's colour its render gets wrong is set by hand (`FILLS`: Birthright 19's void black, the user, and Conquest 11's
  and Revelation 15's, the same map: no bricks between its rooms, 2026-12-25); the port of Conquest 10 and Revelation 14 has its top
  row's buildings a row of houses, their roofs off the map, parted where its render's roofs part, the villages before them their door
  mats (`TOWN_HOUSES`, `edgeHouses`: each front its own, its door over its mat or in its middle, its roof's eaves along its top; the
  user, 2026-12-25), in ruins with the houses joined to them in its challenge, as Paralogue 20's are; and a path its
  render shades with trees takes its sunlit half's colour (`fates_ground.DIRT_LIGHT`: Birthright 6's dirt, the user). A map kept as one plain and floor (Fates' `ta`) is snowy by that plain's colour,
  so its mountains are snowy peaks (Fates 4: the user's call). Engage's buildings (its Edifice tiles) are drawn as what its battle
  scene stands on each block (`scripts/fe17_buildings.py`, by its models' names, into `data-raw/fe17-buildings.json`): houses drawn
  whole (`ra`-`rr`), forts as castles (`ca`-`ci`), a market's goods as stalls (`o5`-`o8`), windmills (two by two), yurts (three by
  two) and crates over their tiles (`decor`), ruins in ruins (`ruins`), each with the Edifice's numbers and named by what it is; the
  villages the user saw as ruins (the Tempest Trials' c002, Chapter 6, Paralogue 12) have their houses in ruins; a block of several
  houses parted into the houses its scene stands there, each house model's tiles one house (its parts gathered under it, not a group
  of them all; the obstacles under its roof its own, Chapter 19's (11, 17), "a roof tile to make a full 3x3 house"), one the map's edge
  cuts carried past it, what stands between them its crates, market goods or the block's own tiles (`fe17_buildings.py --houses`,
  `houses` and `between` on a block: the user, in the game, 2026-11-27, Chapter 19's town had "way too many tiles for villages together,
  instead of where they should be split to different houses", and "do the same for the other maps too"); where the scene's houses don't
  account for a block (Chapter 13's market, houses built of parts no name says), its biggest rectangles; a canal town's blocks the
  scene heaps crates on bare stone like its other buildings, only the thin stacks along its canals, its market stands among them,
  crates (`CANAL_TOWNS`: The Doting Sister's, the user, in the game, 2026-11-27, "the boxes are almost completely bricks", "the market
  stands are boxes actually"), its buildings its streets' dark slate and its streets a mauve grey (`FILLS`: "swap the colors of the
  bricks and the cobble and darken the cobble to grey"). Awakening's building
  over a village (a block of walls two to six wide standing just above its tile) is the village's house drawn whole, the village its
  door mat (`map_pieces.village_houses`: the user, Chapter 8's villages), and a building fliers cross (the DLC's and Paralogues 2, 3,
  13, 18 and 20's `w8`, the game's walled compound of three little houses round a yard, the zoomed-out villages: the user, in the
  game, 2026-11-26, Champions of Yore's and Lost Bloodlines'; the paralogues stand the same building) Shadow Dragon's and New Mystery's
  walled compound (`va`-`vi` on a map of `walledVillages`, a piece a tile: the user, 'you can use the ones from 11 and 12'), but one
  whose village stands before it, its door mat, the village's house drawn whole as Chapter 8's are (the user's review, 2026-11-27:
  "swap the village back to the house if it has its interact tile in front of it instead of on top of it", every such village in the
  game), or over a castle gate the castle drawn whole (`ca`-`ci`), the gate its front (the user: villages and forts), each with the
  building's numbers (`fliers_buildings`, the houses' through the map's overrides); its towns' paler ground is cobbles (`gb`, the plain's
  numbers: the user's calls, Chapter 2's roads), and the cobbles those two looks don't find are found each its own way in its render
  (`fe13_ground.PAVING`: the Prologue's causeways by their busy grey stone, Chapter 1's cracked red ground by its warmth, Chapter 9's
  paved floor inside its ruin and Chapter 22's road through the dunes read off their renders), Chapter 3's snowy courtyard its floor's
  cobbles (`t4`); where the sorting finds more cobbles than a town has, the user's own road (`ROAD_ONLY`: Chapter 2's up its middle,
  the rest grass), and a stone patch it misses marked by hand (`COBBLES`: Paralogue 17's; the Prologue's road along its bottom and left
  edges, the user's review, 2026-11-27, and its (3, 6) grass, `NOT_COBBLES`); the Hot-Spring Scramble's cliffs along its spring drawn
  as its water, their numbers kept (`LOOKS_AS`: "just water, looks like cliffs from stage effects"), its ripples too (the viewer draws
  a tile drawn as water rippled: "should be (7, 19) tile", 2026-11-28); a building fliers cross behind a village its load razes
  (Champions of Yore's at (22, 3), `RAZED`) that village's house in ruins, Three Houses' destroyed house over its box (decor `shell`,
  the building's numbers kept: the user's review, 2026-11-28, "is this is a ruined village? if so lets make it ruins"); Chapter 9's bones, which its scene draws as rocks, are rocks (`decor`, the bones' numbers: the user); a block of its
  supplies one heap of crates, a lone one a crate (Chapters 12 and 15: the user, a 2x2 of boxes); Paralogue 21's block of partitions
  its sarcophagus drawn whole, and The Future Past 3's partitions rubble, as their scenes show them (`decor`, the user); an islet
  that erupts on its turn (Chapter 18's lava floor) marked as a script's change, not a flame (the user: flames read as tiles that
  burn; it turns to the cracked magma that hurts); what the DLC's
  and the Prologue's scenes stand on their edifices and partitions is drawn as itself, read off the renders (the Summer Scramble's palms
  and beach umbrellas, the Harvest Scramble's fountain `fa`-`fi`, umbrellas, parasols and its houses round the square, the Hot-Spring
  Scramble's huts as roofs, market stalls `o5`-`o8` over the Prologue's partitions and the Harvest Scramble's supplies: the user's calls),
  each with the numbers of what it's drawn over; the dream map's Barrier a dark haze with streaks of light and its Altar an altar (the
  user), a block of altar tiles three by three or more one dais over the block, each tile its piece (the user: one picture, not nine
  altars); Chapter 20's floor is kept clear of its walls, which the dark lift drew too close (`fe13_ground.APART`: the user, they blended);
  a ship's floor is its deck (`t3`, the floor's numbers: a floor tile with the ship's sides both
  ways along its row or column, or a floor bounded only by ships and sea that mostly is: `map_pieces.ship_decks`), Chapter 12's quay
  cobbles (`t4`), and the supplies the game files with its partitions crates (the user, wood for the decks and cobbles for the port). Radiant Dawn's Part 2 Ch.1 long houses are two each (`SPLITS`), and Part 1 Ch.1's church corner
  at (11, 10) its roof (the house marks); Shadow Dragon's Chapter 24 altar is drawn on its wall (`decor`).
- **A wall the chapter's script opens is a gate of its own** (the user's calls: Genealogy's passes, Thracia 776's gatehouses, The
  Binding Blade's): castle walls, outdoor walls, fences and a cracked wall an event turns into ground, drawn as wooden doors banded
  with iron between stone posts, by place: two halves side by side, a middle between them where it's wider, or a gate two tiles deep
  (its lintel over the doors' tops, then the doors), the doors running on between them where it's deeper (doors one over another the
  same: Engage's Chapter 25's, three deep, the user, 2026-12-25). A wall a unit can break too keeps its crack (`rampartGate`).
- **The ground is drawn as each map draws it** (the user's call): plains, roads, floors, decks, glaciers and flats each a code of
  their own though they work alike (`t0`, `tl`, `t1`, `t3`, `t6`, `t7`), and every map carries its own colour for its ground and water
  codes (`fills`), read from its art: the blend of the five colours its tiles show most (water: its blue pixels' average), softened
  to the app's, water too near the plains drawn stronger and lighter or darker away from them (`scripts/gba_ground.py`). So Ilia's plains
  are snow and Sacae's dry grass, a castle's floor its own stone, a lake its own blue, with no code per look; but the GBA games' ground
  is drawn tile by tile as its art shows it (`looks`, the user's review of every map: dirt paths were missing and towns' cobbles read as
  dirt): on a map with grass, a plain tile yellower than its grass is dirt `ga` (a map yellow all over keeps its plain), paving `gb` in
  The Blazing Blade's towns (but never a plain tile drawn clearly green, short bright grass: `gba_ground.GREEN_PLAINS`, the user, Hector
  19x), its low stone walls a step darker than its floors (`gba_ground.walls_apart`: the user, Lyn 3 and Eliwood 16x); a road is cobbles `gf` (a desert's golden sand roads stay roads); a floor of planks in an area of three
  or more is boards `gi` (a map floored in planks all over boards everywhere, those a wall's shadow hides from the test and what its
  doors and cracked walls open onto too: `gba_maps.BOARD_FLOORS`, The Sacred Stones' Chapter 3, the user; a tile the user sets by hand
  as they set it: `gba_maps.GRID_FIXES`, the Lagdou Ruins 3's grass at (11, 7)); each look its own colour, so the grass keeps its green. Water has ripples and sand
  grains, and the ground small details in a shade of its own colour, varied tile to tile (the user's call): grass tufts, a floor's slab
  (lit top and left, shaded bottom and right, a speck or two, so it never reads as a wall's bricks), a road's pebbles, a deck's planks,
  rocky ground's cracks, a bog's mud (dark puddles with a glint, bubbles, reeds), a cave's floor lighter than the cliffs
  around it (Radiant Dawn's caves: they blended); a roof is terracotta shingles, never a bridge's upright planks (Thracia 776's roofs
  are bricks instead: a lit one in its own colour, an unlit one beside the ground the castle's walls, the rest of the unlit the dark
  beyond its halls; the user's notes on Chapters 4, 24 and the Final); a wooden bridge its planks laid across its span, a rail along each
  side over water (the user: it read as a brown block), every tile of it laid the same way, its ends too (Radiant Dawn's Part 4
  Prologue), and a bridge that is one solid rectangle of two tiles or more one bridge, its span read off the water along its sides, so a
  short bridge two tiles wide has its rails over the water too, bridges joined in an L or a T tile by tile (`wideBridges`, game by game:
  Shadow Dragon and the Blade of Light's, the user's rails in Chapter 13; Mystery of the Emblem's, Book 2's Chapter 7 and Endgame (1);
  The Binding Blade's, Chapter 13's wide bridges, and The Blazing Blade's and The Sacred Stones' short ones: `gba_maps.VIEW_RULES`;
  Path of Radiance's, Ch.21's short bridges: `build-fe9-maps.user_notes`; Shadow Dragon's, Prologue 3's and Chapter 13's; New
  Mystery's, Chapters 7's and 21's; Fates', every map, a bridge that turns or jogs one way tile by tile, its rails on each tile's water
  sides, `bridgeSpans`: Chapter 3's and Paralogue 15's, the user; its stone bridges stone, `t8` with the bridge's numbers: Conquest 7's
  and Revelation 20's), and a map's bridges broken or zigzagging read as if whole where the user asks, each tile's planks
  across the span of the box round its bridge and a rail only along the box's long sides over water or lava (`wholeBridges`: Shadow
  Dragon's Chapter 20x, the user; Mystery of the Emblem's Book 2 Chapter 12 and New Mystery's Chapter 12, the same walkways, New
  Mystery's boxes given where a bridge's pieces would make a box no bridge has, the
  castle's flanks beside its top walkway, and the floor its art draws as a wooden bridge down to its castle drawn as one, its numbers
  kept, `bridgeFloors`); castle bricks in a shade of the wall's own colour (Mystery of the Emblem's Book
  2 Chapter 15: a fixed brown-grey vanished on an olive wall); a mountain is grey rock like the peaks
  without their snowcaps, the snowy peak only on a map whose plains are snow, and a peak's tips bare rock there too (the user,
  Melkaen Coast: rock, not snow); the Lagdou Ruins' walls one kind on every floor, ruins (the user: floors 8 and 9 came out castle),
  edged dark where they meet open ground (they read flat, as a floor), and drawn with a top and a face, as
  the game draws them: a wall with floor below it its face, dark bricks, the rest its top, lighter (`wallFaces`: the user, the walls got
  lost in a mess, as Gaiden's cave walls had); a desert's walls its art draws as bones are bones (`decor`, the walls' numbers:
  The Binding Blade's Roy's Trial, the user); a fire trap is cracked lava, as the game draws it, and
  a valley a GBA map draws as lava (their volcanoes) molten lava as Radiant Dawn's; lava is drawn dim, a molten red-brown, never
  bright (the user: bright lava was hard to look at across a whole map); a
  cliff is its map's own rock colour in layers (ledges lit along their edges, a crack), never within reach of ground units walk on
  (drawn darker, in shadow); barrels and bones, which work as cliffs do, are codes of their own (`o1`, `o2`) drawn as themselves; a tile with an icon on the ground (woods, forts, villages, chests) stands on the ground most common around it, or on the ground the
  user sets for it (`standOn`: The Blazing Blade's Badon, a barrel at the dock's edge on the dock's wood); a barrel beside a pier's or a
  ship's boards stands on the wood (`barrelsOnWood`: The Sacred Stones' Eirika 9, the user). The GBA games
  first; Shadow Dragon and the Blade of Light's from its cartridge's art (`scripts/fe1_art.py`: one palette for every chapter, so
  its maps' colours barely differ; its walls all a castle's, a village's roof a village building, its floors grey stone though the
  game draws them green, the user's call: they read as grass); Shadow Dragon's and New Mystery's from their cartridges' 3D map art
  (`scripts/ds_art.py`: each map's own plains, floors, sea, river, sand and castle stone, the median of its tiles; a tile no unit
  enters is the view beyond the map, the void; the Fence over a village's entrance its houses; a castle on open ground drawn whole; the plains' dirt patches and paths
  tile by tile, sorted from the art, `dirt`: the user's call, before any marking by hand; its rivers and lakes their water's blue, not the banks along them, and water its art doesn't draw blue the app's blue (the user:
  New Mystery's green and brown rivers); a village of two tiles (its houses over the village you visit) the small walled house; a castle one tile tall towers either side of its keep; boards between a town's houses `gj`, a town's paving `gb`, and New Mystery's bones in its deserts, `decor`, where the user marked the maps: the user's calls; New
  Mystery's bones on the tiles its terrain names Bones (a plain's numbers) and the skulls its art lays on the sand (pale texels well
  over the sand, none by a wall's pale stone), Chapter 11's; its boards the grain misses marked by hand (`BOARDS`: Chapters 15 and
  16x); a river drawn in its lake's blue from the art where its own art isn't blue, the pond it runs from the sea's code (`RIVER_AS_LAKE`:
  Chapter 17's); a floor kept a clear
  step lighter than its walls, which the dark lift drew too close (`APART`: Chapter 20x's, as Awakening's 20); a razed village's ruin
  on the ground round it (Prologue V's): the user's calls; Shadow
  Dragon's Chapter 14's castle floor its paved yard's cobbles, one look in the floor's colour, `PAVED_FLOORS`, and Chapter 23's
  out-of-bounds corner the sand its art draws beyond the walls, `gk` with the out-of-bounds numbers, `BEYOND`: the user's calls, its
  row of grass between that sand and the walls grass in its art's colour, `STAND_ON`; Shadow Dragon's Chapter 19's row under its steps
  grass, not paving, `GRASS`; Chapter 13's meadow beyond its river grass, its colour read from its art, so its trees stand on grass, not
  the paving or the ledges, `MEADOW`; a razed village's houses on the ground round them, not the old village building's colour, Chapter 1's;
  a water tile too few of its kind to take a colour from the art the map's other water's, Chapter 9's lone river tile; Prologue 1's
  dais its steps down either side and the candelabras beside its throne, `decor`: the user's calls); Mystery of the Emblem's from its ROM's art (`scripts/fe3_art.py`: the same,
  its walls by what's under them, a village's building (the wall over it alone), a castle round its gate, else castle walls, those
  its art draws as rock `wt`; walls drawn black with no brickwork the void, a map whose peaks are mostly black a cave of rock, a floor
  much darker than the map's own another level `ge` where it makes an area of 8 tiles or more but on a map dark all over, bones on its
  desert and stairs drawn on a floor or path, `decor`; its paths by their art: dirt in its map's own colour (the dirt's, not the grass
  along it), grass where the art is grass `gg`, a courtyard's cobbles `gf`, boards between houses `gh`; and every kind it has its own
  colour, one tile or many; its braziers in its walls candlesticks, Book 2 Chapter 14's carved stone before its throne a little stone table on the floor round it (`decor`, not an altar),
  and its altars, New Mystery's too, the altar every game's is drawn as, on the floor round it: the user's calls); Gaiden's from its ROM's art
  (`scripts/fe2_art.py`: a palette list per map, a brown map's plains bare earth, `ga`; its caves' orange rock `wt`, the void, the
  ships' sides, its small forts in the open drawn whole, only where nothing but the ground outside is round them, the forts of four
  corner walls round a cross of floor too; its stone bridges `t8` (a two-wide bridge's halves and its ends on the bank too), gangplanks
  `tb`, decks and boards `t3` and masts `w4` by their tiles, with the stats of what the game codes them as, and castle floor between a
  stone bridge's ends that bridge's deck, `nc` with the castle floor's Avo +20 (Regal's slabs in its river: the user, 4a-6); its
  mountains drawn as a
  rocky shore `na` and a ship's raised deck `nb`, a mountain's numbers and its mark small; a door nothing opens and a stone bridge's
  side under its deck drawn over their walls, `decor`: the user's calls); Echoes' from its 3D fields seen from above (`scripts/fe15_art.py`, run once
  by `fe15_ground.py` into `data-raw/fe15-ground.json`: each map's colours and its plains' dirt; its kinds split by the game's own
  terrain names: plain, ground, town, floor, snow, deck, wall, rock, inferno, hull, rampart; its poison swamp (毒沼) apart from its
  lava (溶岩), a swamp that hurts (`df`, the bog's mud in its art's purple: the user, it read as lava), and its cliffs (崖) a cliff's
  rock with a mountain's numbers (`na`); a pillar among a ship's decks drawn as its mast, its supplies as crates (elsewhere the fort they work as: Duma Temple's green
  sigils), a bridge's railing the stone bridge's side, Duma Temple's trenches pits (`wallLooks` 'pit', not the gates their scripts
  would make them), a ship's hull a step darker than its deck, its orange trees
  as trees; dirt coloured by its earth, not the grass at its edges,
  and water keeping the app's blue unless the art's is blue (the user's calls: paths came out grass, a stream too grey); the stairs'
  foot the art shows below Duma Tower's fourth floor's steps and a dirt patch the sorting missed marked by hand; the user's look of
  2026-11-25, what one of its letters joins drawn as the game names each, by its terrain rows (`game_looks`): its supplies (補給, every
  fort-like tile its battles have) a supply tile, `nd` with a fort's numbers, a grain sack with a green + before a crate (on a ship's deck its
  crates, marked with the green +: the user, so they read as supplies; in
  a small fort's middle as its fort tile was); its thick pillars (太柱) pillars seen from above, a block two by two one great pillar, a
  block in the map's outer wall that wall (`looksAs`: Duma Temple's along its edge), one by a ship's deck its mast; its torches (篝火)
  candlesticks; its rocks (岩) and stones (積み石) heaps of a few stones (`decor` 'stones': not one boulder like the pushable rocks, nor
  rubble's three pebbles); its thickets and coral, which play as its pillars, drawn as themselves; the caverns (空洞) its art leaves black
  and Duma Temple's trenches the void, a drop into the dark (`wallLooks` 'void', only while a wall: the earthquakes' floor shows); its
  towers (塔) set in ramparts the ramparts (`looksAs`: its art's lighter towers, the user, one look); Duma's altar's cave as Gaiden's own
  (its walls along the cave rock, its partitions the rock's faces a step darker, the walls beyond the void); the bridges its photos show
  built of stone drawn as stone bridges (Rigel Falls', then the six others': 1-7, 1-9, 3a-1, 3a-8, 4a-6, 4a-11),
  its broken bridge (壊れた橋) their deck (`nc`, a castle tile's numbers), each railed only along its sides, never across the break
  (`bridgeSpans` on a stone bridge: its parapets by its span); every ship's gangplanks' boards along them (2-4's first); Celica's
  ordeal's partition a low
  stone wall); Thracia 776's from its ROM's art
  (`scripts/fe5_art.py`: its ids split as the game names them, plain and road, walls, roofs, outdoor walls, the map's edge; each house drawn whole over its outdoor walls, three tiles wide and two tall, its door in the middle of its front (`ra`-`ri`, the outdoor walls' numbers), the outdoor walls between them a village's stone walls; its roads cobbled `gf` and its dirt paths `ga`, as the GBA games': the user's calls); Genealogy's from its ROM's art (`scripts/fe4_art.py`: its roads their dirt's colour, not the grass along them; its villages drawn whole, one fenced village each with only its door marked, `va`-`vi` with the village's numbers, and its castles whole over the ramparts round them, `ca`-`ci` with the ramparts' numbers, the keep on the castle tile, the gate below; a rampart the chapter's script opens a wooden gate: the user's calls; Silesse
  in the snow, its cliffs and Thracia's in the app's rock colour, as both games draw them on wooded or grassy slopes); Awakening's
  from its 3D scenes seen from above (`scripts/fe13_art.py`, run once by `fe13_ground.py` into `data-raw/fe13-ground.json` and applied
  by `art_ground.py`, as Echoes' are: each map's colours and its plains' dirt; its kinds split by the game's names: plain, waste, floor,
  wall (edifices too), mast, ship, building, bones; the Endgame and Chapter 18 keep the app's colours until their scenes draw right, but
  the Endgame's plain is Grima's back, its violet hide off its texture drawn as a dragon's scales, `scales`; and the user's notes,
  2026-11-24, `build-fe13-maps.user_notes`: its bridges read off the whole bridge, `wideBridges`, those its scenes build of stone stone
  bridges, `t8` with a bridge's numbers (the Prologue's, Paralogue 15's), Paralogue 11's broken walkways read as if whole,
  `wholeBridges`; its rocks in blocks boulders at most two tiles by two, its rubble in a block two by two large stone
  rubble and in lines its pieces varied tile to tile (a fallen column's drum, a broken block, an arch's stones), Chapter 10's bones in
  blocks one great bone each, `boneBlocks`; Chapter 12's quay a low stone wall, Chapter 15's and the Summer Scramble's boat wooden
  walls, Paralogue 5's fences Radiant Dawn's Part 3 Ch.3's bold ones, Chapter 19's ruined house and Paralogue 23's broken walls in
  ruins, the Hot-Spring Scramble's partitions boulders and every one of Apotheosis' large stone rubble, `decor` ('slab': one heap over the
  tiles side by side); the Harvest Scramble's fountain round, `roundFountains`, the plaza's ground in its block's corners, a spout on its middle tile and
  the four touching it, and its plaza
  a circle of red cobbles (`gb` with the floor's numbers and name, the render's bricks deepened), its streets outside its steps cobbles;
  supplies the game files with its walls standing on the ground round them (Chapter 12's lone crates); Chapter 25's valley its grass as its
  texture is under the sunset, Paralogue 21's spring dark, Chapter 22's road's top its dunes; Rogues & Redeemers' map Path of Radiance's
  Ch.8, its stone walls and the stairs through their gaps copied onto all three, its dirt onto the third); Fates' from its 3D fields seen from above
  (`scripts/fates_art.py`, run once by `fates_ground.py` into `data-raw/fates-ground.json` and applied by `build-fates-terrain.py`: each
  map's colours and its plains' dirt, its floors apart from its plains; its water the app's blue unless the render's is blue); Engage's from its battle scenes seen from
  above (`scripts/fe17_art.py`, UnityPy over each scene and the bundles it draws on, run once by `fe17_ground.py` into
  `data-raw/fe17-ground.json`: the terrain's battle-map version, its baked colour, the paths sorted by hue; its floors and decks apart
  from its plain; and where the map was photographed in the game itself (the emulator's battle map view, a shot every few tiles, each
  tile's colour read off the screen round the cursor, the lit pixels' median per code: `data-raw/fe17-emu-fills.json`), the game's own
  colours over the render's (the user's call, 2026-11-22: the renders aren't the game's look, Paralogue 6 is a dark teal temple, not
  tan); elsewhere (the maps no skirmish reaches: the Prologue, Chapters 1 and 2, Tempest Trial stages) and for the codes the photos
  missed, the scene lit as the game lights it (`scripts/fe17_render.py`: the battle map's own layer, back faces culled, its baked
  lightmaps, main light and shadowmask, its fog and its own `_Bmap` grading profile, the weights fitted to the photos; per code 16 off
  the photos where the unlit art was 46; `fe17_lit_fills.py` into `data-raw/fe17-lit-fills.json`, ground, walls and water only, held
  under the photos' brightest, lava left out, water only where blue: the user's call, 2026-11-23, model the game's look); the unlit
  scenes have no light or grading, so each of their colours is deepened as the builder applies it, its highlights brought
  down toward the middle and its chroma a little stronger, `deepen`: the user, several maps looked bleached; the Tempest Trials' final
  stages' stone set among their grass drawn as paving, `gb` with the plain's numbers, `art_ground.paving_by_hue`: the user's cobble
  patches; then kept apart, `separate`: water its scene leaves white or grey the app's blue, every wall a step darker than every floor,
  and where both are dark the floor lifted clear of the walls, as the viewer's dark lift draws them: the user, several maps blend; a
  map's colour its scene gets wrong set by hand, `FILLS`: the Last Engage's sky black round its island; its junk two tiles by two
  drawn as wooden shacks over their tiles, its crack a badge, `SHACKS`: the Desert Dunes'; a dais of large pillars round a floor with
  stairs a small stone fort, `DAIS_FORTS`: the Caring Princess's, both the user's calls; a ship's low walls its rails and a mast the
  game names a mast; every tile the game names Ship (no unit enters) the ship's wooden wall, its deck's wood a step darker, never the
  crates its scene stands on some (`ship_wood`: the user, in the game, 2026-11-27, Chapter 18's "all tiles that are ship (impassable)
  as wood wall tiles"; Chapter 19's and the Caring Princess's the same), the crates only its decks' obstacles; a fort whose block lacks only its gate in its front row drawn whole, the gate its own tile, the Sage Lord's; rubble
  across a bridge over water the bridge broken, its planks, the Crux of Fate's: the user's calls; and the user's look of 2026-11-26,
  its tiles drawn as the game names them by each map's own terrain ids, `game_looks`: its rocks (岩) and boulders (大岩) rock
  outcrops in the rock's own colour (`outcropTint`), but a block of rock along the map's edge bigger than twelve tiles its cliffs,
  its peaks and cliffs (山, 崖) standing apart from the edge, six tiles or fewer, outcrops too, and the Four Hounds' every one; its
  sky (空) the void, as the Last Engage's, and its collapsed floor (崩れた床) holes, as the Tellius games' bridge holes are drawn
  (`wallLooks` 'pit': Chapter 7's, the user, in the game, 2026-11-27, "cliff tiles in that map are actually holes", "build them as
  the bridge holes in the radiant games"; Fell Xenologue 3's, Path to War, and the Divine Paralogue The Lonely Heir's the same); the
  crystals your units break (水晶_味方破壊) altars, breakable, each leaving its pedestal (台座, previewed), and in an encounter, which
  puts the pedestal there from the start, altars no one breaks (`crystal_altars`: The Shepherd Exalt's three, the user, in the game,
  2026-11-27, "make the 3 crystals as breakable altars"), an altar's crack the full one, not a drawing's small badge; a script's TerrainFill floods its tile's region (The Shepherd Exalt's barrier,
  gone in its encounter, "there is no dark barrier on this map", and lifted in the paralogue when the crystals break); its
  large pillars (大柱) pillars, its candelabras (燭台) candlesticks, its beacons (篝火)
  braziers, Radiant Dawn's lit torch (the user: braziers are no candlesticks), one put out (篝火消) unlit, its statues (石像), coffins
  (石棺) and palisades (防柵) themselves, all on the ground round them
  (the palisades' photos read black); every lone Stairs tile stairs going down (the user, 2026-12-25, Chapter 15's: "isolated stairs
  ... into downstairs"), the game marking some for no battle (階段_戦禁, where its foes come up), those a room's opening lays too
  (Chapter 15's (3, 9) and (7, 9)), but a lone plain one a step down to a lower floor on the Mysterious Merchant's map (`STEP_DOWNS`),
  and none going down on Fell Xenologue 5, whose stairs are all staircases (`NO_STAIRWELLS`: the user, in the game, 2026-11-27, "all staircases are not down
  staircases on this map"); an effect laid over stairs (its Miasma on stairs) the stairs under its badge, on the stairs' ground
  (Fell Xenologue 5's (25, 4), the middle of its flight, "25-4 is a staircase"; Chapter 19's (9, 19) the same); its bridges whole
  (`wideBridges`), stone where its scene builds them so (A Land in Bloom's, the Sage Lord's); Queen Lumera's white stone road
  paving and Serenity in Ruin's town paved as its render shows it; Fell Xenologue 6's ground its stone, read off its scene's
  materials with the rock models its battle map hides left out and checked against its photos: its islands' paving stone slabs (`ge`,
  a plain's numbers), its plaza's small pavers (`gb`), the rest broken earth, its trees and rubble on the ground round them
  (`STONE_GROUND`: the user, in the game, 2026-11-27, "most of the ground tiles are actually stone", "lets get the pebbles to match
  the background correctly"), and its Fell sigils, three tiles by three, Thracia
  776's sigil pattern ("replace the 3x3 ground structures with the sigils from the early games"); a crater amid the lava the lava;
  the Brash General's walls its cave's rock but its temple's; low walls and buildings drawn as no house, fort or stall in its walls' stone (the Kingdom of Might's,
  the Ancestor's), Dancer in the Ruins' towers no fort; a sigil set in a castle's floor that floor; houses the map's edge cuts
  carried past it (the Desert Dunes', the Oasis's), a lone leftover a small house; its ruins varied, but the walls a scene builds of
  brick models (Stone_Wall06Brick, which a ruin's names match; the game's plain structures, 建造物) its walls' blocks, and its rubble
  rubble wherever it lies, never a ruin's walls in a line (`BRICK_WALLS`, `plainRubble`: Fell Xenologue 5's, the user, in the game,
  2026-11-27, "the various ruin tiles into bricks and the rubble stays rubble"); and no wall pushed into the
  void by its shaded stairs' photo colours (`WALL_LEAST`), what lies beyond the Final Guardian's and the Azure Twin's walls the void).
  Its notes of 2026-11-27 (the review): a windmill the map's top edge cuts its bottom tiles (Floral Field 3's); a peak alone on its
  tile an outcrop even on the map's edge (`LONE_PEAK`: the Vicious Volcano's); the Desert Dunes' stone pillars on the sand round them
  (an effect's fill a plain's); junk the user names shacks by box, each piece by its place in its box (`SHACK_BOXES`, `decorBoxes`:
  the Desert Dunes' map 4's and Chapter 13's squares that touch more junk), Chapter 13's lone squares shacks too (`SHACKS`); blocks
  parted by hand (`HAND_BLOCKS`: the Desert Dunes' map 4's house, the roof its edge cuts and its stalls, Chapter 13's house at
  (22, 8)), houses of different blocks kept apart; a crater drawn as lava its molten pool too (the Radiant Strategist's); Queen
  Lumera's garden paths a checkerboard of slabs and grass, a slab where x + y is odd as its scene lays them (`CHECKER_PATHS`, `gg` with
  the road's numbers); Chapter 6's houses and the Young Lion's village roofless ruins, Serenity in Ruin's caved in, Three Houses'
  pieces over each house's box (`WRECKS`: `shell`, `ruin-brown`); the Kingdom of Might's low walls and breakable fences its walls, the
  crack kept (`ONE_STONE`, `looksAs`); Chapter 14's boulders light brown (`OUTCROP_COLOURS`); more of Serenity in Ruin's town paved
  (`PAVING_MORE`); the Final Guardian's and Gradlon Temple's flights by the walls stairs going down (`DOWN_STAIRS`); the Young Lion's
  temple stone bricks in its render's grey (`BRICK_WALLS`, `FILLS`); a ship's rails in its wooden walls' wood (`railsInShipWood`:
  the Caring Princess's); The Connector's central pedestal an altar (`TILE_DECOR`). Its notes of 2026-11-28: the Floral Field's maps 2
  and 3's houses three by three Three Houses' destroyed houses ("ruined house tiles insted of rubble tiles for the 3x3 houses",
  `WRECKS_3X3`), and their houses two wide against the left edge three wide ones it cuts ("village 2x3 cut off village ruins"), map
  2's windmill the bottom edge cuts its top tiles ("(10, 1) (9, 1) top 2 tiles of windmill"); Queen Lumera's white stones set in its
  grass its paths' slabs (`WHITE_STONES`, the grass's numbers), its statues on its grass among them (`STAND_ON`: "(7, 7) (7, 9) on
  grass tiles"); the Ancestor's and the Brash General's low walls their walls' stone
  (`ONE_STONE`: "(10, 9) (26, 9) these sections are still not he correct color", "(12, 17) brick walls should all be this (10, 23)
  color"), and the Brash General's walls of every kind outside its temple, (1, 16) to (12, 24), its cave's rock, its corners (12, 24) and
  (1, 16) too (`CAVE_WALLS`); Chapter 13's (8, 1) to (9, 1) a market stall ("these should be market tile"). Its houses the user painted (2026-11-28, on a page
  made for it, the Engage house painter artifact: which tiles of Chapter 13's, Chapter 19's and the Desert Dunes' maps 1's and 4's
  buildings are roof, wall or door, boxes or a market stall, and where each house, heap and stall ends; their skirmish and second
  line-up the same;
  `data-raw/fe17-house-paint.json`) drawn as painted (`paintedHouses`): each tile its part by its place among its group's tiles, the
  door where it was painted, an edge wherever two groups meet; a house all roof a town house turned side-on where it's two tiles wide at
  most and taller than it's wide, else a roof seen from above, its shingles joining tile to tile; a house one tile deep against the
  map's edge carried past it; boxes crates, a heap to each group, a stall along its row; a number painted in two places two groups; a
  house or stall on junk keeping the junk's numbers and crack; a building tile cleared none of them, the Edifice's plain blocks (its
  second look, the same day, "lets let it also decide the boxes and market places": it starts from what the app drew after the first,
  where the tiles the first left unpainted kept the look they had); scenery its scene stands on a tile units walk (the Desert Dunes'
  map 2's box at (1, 12), on sand) the tile it is, never boxes (the user's call, 2026-11-28: 'leave it as sand'). Its junk one or two tiles long crates, its numbers and crack kept,
  the squares two by two its shacks (the user, 2026-11-28: "the breakable tiles are all wooden shack tiles if they are 2x2, for the
  1x2 size ones, we can make them boxes or marketstalls instead of bricks").
  Three Houses' from its stages seen from above (`scripts/fe16_art.py`: the battlefield is a heightfield in its baked colour map,
  under the stage's models, up to three tiles over the ground, the backdrops set above the field for the tilted battle camera left
  out; `fe16_ground.py` into `data-raw/fe16-ground.json`; Cindered Shadows' from the DLC's own stages; a desert whose plain the render gives its sand's colour has
  its plain drawn as darker, redder earth and its walls a clear step under the sand, `fe16_ground.desert`: the user, Battle in the
  Desert blended; a house its stage shows razed is in ruins, `RUINED`: the Prologue's at (11, 13); and where the stage was
  photographed in the game itself, the game's own colours over the render's: the user's call, 2026-11-23, as Engage's, the renders
  aren't the game's look; each stage loaded in the emulator through an auxiliary battle pointed at it, the battle camera read from
  memory with every shot, each tile seen projected onto it and its lit pixels' median taken, per tile and then per code,
  `data-raw/fe16-emu-fills.json`, water only where blue and walls a step under the ground). Three Houses' tiles are drawn by the game's own
  names for them (the user, 2026-11-25: on the open maps the 'cliffs' were walls and houses, the floors grass or stone; its terrain
  merges kinds that play alike): its walls and ramparts castle walls fliers cross (`wx`), its houses, edifices, churches and opera
  hall buildings (`w7`), only its cliffs and mountains cliffs (`wb`), its ruins and ships theirs, and the pillars, altars, graves,
  coffins, statue, windmill and gate the game names drawn over their walls (`decor`); its Grassland grass (`t0`), the Floor that
  plays as a plain stone (`t1`), the Plain as its colour reads (`ta`); every code's colour the median of its own tiles in the
  photos (`data-raw/fe16-emu-tiles.json`), and a ground kind the photos show as two clearly different grounds parted (a town's
  stone roads `gb`: `build-fe16-maps.photo_split`), the render's dirt kept on grass and plains. The user's second look (2026-11-25):
  its buildings are roofs seen from above as Fates' are (each block parted into the rectangles a roof covers, at most four tiles
  either way, `decorBoxes`; each roof's paint from the photos' top-down mosaics half a tile north of it, `data-raw/fe16-emu-top.json`,
  where the tilted camera draws a roof: red tile, tan, brown, green copper, slate, else grey), the ruined ones in ruins (`RUIN_STAGES`:
  Verdant Wind 29's broken stones), and houses in ruins drawn whole over their boxes too (`RUINED_HOUSES`, each varied by where it
  stands): standing ones each roof caved in, the charred ridge beam and rafters across the dark of the burnt-out house, the shingles
  round each hole sooted (decor `ruin-<paint>`: Crimson Flower 37's, slate; the user, in the game, 2026-11-26: 'the houses are standing
  but all are in ruins', 'a ruined house structure for them'), destroyed ones roofless, the ring of their stone walls crumbled through
  in a place or two round the fallen roof's heaps, broken slabs and a fallen beam (decor `shell`: the Chapel Ruins', Chapter 9's and
  the maps on its stage; the user, 2026-11-27: 'the ruins are also destroyed houses', as its photos show them); a breakable wall drawn as the walls
  round it (a plain wall in its own colour where none are) with the crack of a wall you break, previewed broken as the grid's second
  byte has it (`breakablesAsWalls`); the Avo Floor a gold chevron pattern of its own, apart from Cover's (`avoFloors`); altars in rows
  and blocks the stone they're built of (a lone one keeps its altar), the Altar fliers cross pillars, the graves round the Holy Tomb
  its dais; a Floor always stone, never dirt or grass (Silver Snow 20's lighter stone paths its own, `ge`, from the top-down colours),
  Grassland never paving; a town's Plain its paving (`PAVED_PLAIN`: 31's grey road up its middle and tan stone paths, `gf`, a64's
  lawns `gg`), the open country's grass and dirt (a62); chests, forts, levers and onagers on the ground round them (their photo
  colours are the HUD's); boards for Verdant Wind 29's wooden platform and Chapter 7's stage (`gi`, wood brown); bridges drawn whole
  (`wideBridges`); the dark halls' floors a clear step over their walls as drawn and no wall the void (`APART`: Shambhala's walls
  and Odd Items too, the user, in the game, 2026-11-27, "the voids in lines are walls", "the odd items on the map are basically
  walls"); its unknown terrain (???) that the grid gives another kind after the rooms the chapter's script opens, each block a
  closed room behind the doors beside it, opened with the door as the grid lays it after (`script_rooms`: Shambhala's three, SC26's
  CheckDoorOpened events running each room's SetupTerrainEffects; "the voids in blocks by doors are rooms that are able to be opened
  but only with the story scripts"), and the group its script walks into a room as its door opens (Bias's, Pittacus's, Thales's)
  shown with that room open (`opens` on the group: the user, "can you read the data of whats in there like you did in the earlier
  games?"). The user's third look
  (2026-11-26): its craters, which take 20% of HP a turn, the cracked magma; its Avo Floor a gold ring round a dot (chevrons read as a
  ledge's); Chapter 4's altars its candle stands, one right over a pillar that pillar's top (`ALTAR_CANDLES`), Chapter 5's two
  impassable tiles candlesticks; Chapter 10's altar platform paved (`STONE_BOXES`), Chapter 3's night path traced by eye on the photos
  (`DIRT_PATHS`), a82's (11, 20) dirt (`GROUND_FIXES`); Silver Snow 20's grey paths parted from its tan courtyards by warmth alone;
  Crimson Flower 32's roofs all grey and 35's all brown (`ROOF_PAINT`); 36's water one colour, its ground a clear step over it
  (`ONE_WATER`); rubble set in walls drawn as them (`looksAs`); ruins varied tile to tile, a wall's stub among fallen drums, blocks and
  arches (`variedRuins`); a77's rocks one outcrop (decor 'outcrop'); fire orbs, ballistae and stairs on the ground round them, tile by
  tile (`standOn`: their photo colour the HUD's or a carpet's). The user's fourth look (2026-11-26): Silver Snow 20's Floor its
  three stones by the tiles the user named, (18, 20) its dark slate, (15, 20) its grey stone, (16, 29) its tan (`STONES`: by
  each tile's photo brightness, then its warmth), its walls a step under the slate; a77's (15, 16) Echoes' heap of a few stones.
  The user's fifth look (2026-11-27): Silver Snow 20's Floor one stone after all, every tile drawn as (23, 18)'s tan ('keep it
  simple': `ONE_STONE`, its stage's other two maps the same); Protecting Garreg Mach's fences wooden, bold as Radiant Dawn's Part 3
  Ch.3's (`WOOD_FENCES`, `boldFences`: 'like in fe 10 3-3'), on every route's copy.
  On every 3D game's map its walls
  are kept a step darker than the ground units walk, as Radiant Dawn's caves' (`tellius_minimaps.contrast`, each game naming its own
  ground and wall codes).
  The Tellius games draw each kind by the game's own terrain names (their maps are 3D; colours come from their minimaps): plain,
  floor, paving (cobblestones), snowfield, deck and cave floor (`t0`, `t1`, `t4`, `t2`, `t3`, `t7`) though they work alike; castle
  walls, ruins and a temple's walls, roofs, barrels, crates (cargo), odds and ends (small props drawn as the 3D model on the tile
  shows them: candles, crates stacked to the tile's edges, barrels, carts, flower pots, statues, small pillars, sandbags, gold, by the
  model's name, `props`; where a map names none, a castle's halls hold candlesticks: the user's calls), a pedestal (台座: a
  ballista's archer or a rock stands on it) wood (`ty`, the user's call), market stalls along their row (its ends, or one alone; buildings
  the 3D map shows as stalls though the game calls them Building, Port Toha's, too: `STALLS`) and lava; houses and a town's shops
  and stores as town houses, one house over each building's tiles (roof along its top, its front with one door: the user's call, a
  whole village doesn't fit in one house; `scripts/map_pieces.py`, codes `ra`-`ri`), each wall tile one window or none, never a row
  of them (the user's call: not apartment blocks); a house taller than it's wide is turned side-on, drawn as its roof alone (the
  user's call: not a tall silo; `rj`-`rr`), as are those the user turns (`SIDE_ON`); a building the 3D map shows as two is split
  (`SPLITS`; Path of Radiance's Ch.14's two houses in its corner, the one's roof never running into the other's wall: the user), and one of a single tile is a market stall (Path of Radiance's, the user's call); a town packed so close that only
  its roofs show is drawn as rooftops joining tile to tile, a door only over a place to visit, chimneys where the user puts them, a
  church's front row kept (`ROOFTOPS`: Radiant Dawn's Part 1 Prologue, Ch.1 and Ch.3, the user's calls), a house one tile wide or tall edged on both sides (the user, 2026-12-25: not missing its outline), an edge between two
  houses where the game's house models part them (`house_models`), or where the user marks which tiles make each (`data-raw/tellius-house-marks.json`; a tile marked 0 is no house but odds and ends, the
  user's call), a wall a house's or market's model stands on drawn as that house's roof or its stalls, with a railing along each
  side it meets open ground (no unit enters it, fliers included; the Prologue's, the user's call: a railing, not a fliers' mark), its bare walls the
  cobbles round them, railed off the same way (`GROUND_WALLS`),
  and a prop under a house's or roof's model is roof; a church
  (`ka`-`ki`) and a prison camp's barracks (`pa`-`pi`) whole the same way, and a fountain's basin (`fa`-`fi`: the Endgame's
  courtyard) and a fort standing whole, a solid block of the game's 砦 with its gate (`ca`-`ci`, Lonely Isle's; a fort that walls in
  a yard stays walls), the user's calls; a watchtower (`o9`) and the game's treasure (財宝: gold heaped on the floor, its coins joining tile to tile, `t5`, the
  user's call; each tile's coins kept within it, the user, 2026-12-25) as themselves; a bridge the 3D map builds of stone as stone, its ground at both ends paving (`t8`, `gb`: the Great
  Bridge and Radiant Dawn's Part 3 Ch.11, the user's calls); a wall the 3D map shows as a barrier of light as one (`wu`, the wall's
  stats: Radiant Dawn's Part 4 Endgame (2)); the Tower's Defense and Resistance floors as the hall's own flagstone with an emblem
  laid in it as a pattern joining tile to tile, a design of its own per map (the user's call: icons were too busy), its healing floors a
  green lattice laid the same way (the user: a heal tile texture); a coast as pebbled sand (the user's pick); a hall's carpets and rugs as its
  floor, in the floor's colour (the user, 2026-11-23: no carpets, small rugs are easy to miss; Path of Radiance's Ch.22 and 27-2 and
  Radiant Dawn's Part 4 Ch.4 had them), and a floor of another level or look its own code (`ge`, the floor's stats: Radiant Dawn's Part 1 Ch.7's
  lighter level, Trial 3's darker cross); a map's trees snowy where its minimap shows them pale grey; a map mostly of snowfield has snowy yards and peaks, and one with more sand than grass or snow
  (Radiant Dawn's ruin in Part 1 Ch.4, the deserts) is drawn in sandstone: its castle walls `w5`, its floors and paving tan (the
  user's call: a sandy ruin reads tan; `sandy_map`). When a kind runs out of codes, another unused letter of its group takes it. The Tellius games call
  nearly every walkable tile plain, drawn as grass, but a town whose minimap (Fire Emblem Wiki) shows a town's ground, mostly tan or
  grey, has its plain drawn as paving (`gb`, plain's stats: the user's call, a city's ground is its flagstones), or as mossy cobbles
  where its ground is grass and stone (`gc`: Path of Radiance's Port Toha, the user's call); castles keep their floors and deserts
  their sand. Pirates Aground's port is grass and dirt inside its walls (the user, against the paving it had). A grassy town's ground is grass and dirt (the
  user's call: Radiant Dawn's Part 2 Ch.1 is a farm town with dirt paths), tile by tile as its minimap shows, in its own colours
  (`ga` and the map's `fills`: `scripts/tellius_minimaps.py` fits the minimap onto the grid by the map's own houses, walls, trees and
  water, and calls a plain tile dirt where it's clearly less green than the map's grass; a map whose minimap is too dark or busy to
  read is left as it is). Every kind of tile takes its colour from the minimap too where the user agreed the map's colours aren't
  the game's (the review of every Tellius map, 2026-11-12: a castle's dark stone, a night map's grass, snowy grey rock, a gorge's
  water): the median of its tiles there (`colours` in `MAPS`; a capture of a bigger map than the chapter's, Day Breaks' sections,
  takes another's, `ALIKE`; a night chapter's trees and props in shade, `NIGHT`; a capture darker than the game in daylight lifted,
  `LIGHTEN`; ship decks keep their wood, the user's call; where the less green ground is a town's cobbles, they're paving,
  `DIRT_AS`: Part 1 Ch.3; where the sorting can't find a map's dirt, the user marks its tiles by hand on a page made for it,
  `data-raw/tellius-dirt-marks.json`: Path of Radiance's Ch.8 and Gallia), and a snowfield the minimap shows mostly bare is snow and bare ground tile by tile (`gd`, the
  snowfield's stats: the user, much of Radiant Dawn's Part 3 Endgame is bare). Each map is checked against its minimap by eye first,
  and a fit that stretches the grid is measured by eye from the units' markers instead (`BOXES`: Radiant Dawn's Part 1 Ch.7, whose
  corridor read mauve, and Part 2 Ch.2); a wetland is kept apart from the grass round it, darker and greener (`bog`: Part 3 Ch.2, the
  user); a map whose ground is one dry colour all over has its dirt sorted by lightness, its paths the lightest fifth (`DIRT_BY_LIGHT`:
  Part 3 Ch.10's orange road); a mountain path's slopes (`bl`, Path of Radiance's Ch.25 and Trial 1) stand on the grass and dirt the
  minimap shows on each, its slope's mark kept over them as a badge (`slopes`, `standOn`: the user, the ground as the map's view shows
  it); a river the user wants bluer than its capture turned a slate blue, still dark (`BLUER`: Path of Radiance's Ch.6). Path of
  Radiance's partitions that are a fort's or a town's stone walls in the game are low stone walls in bricks, in the castle walls' grey,
  darker on a night map (`STONE_PARTITIONS`: Ch.5's, Ch.8's and Ch.9's forts and Ch.11's Port Toha, the user: 'a wall ... can be a stone
  brick'), and a step darker than a pale floor beside them, castle walls too (`DARKER_WALLS`: Port Toha's under its cobbles, Ch.21's
  castle walls under its floor: the user, they blended), the Great Bridge's barricades sandbags as Radiant Dawn's on the same bridge (Ch.23), and a floor tile walls and the map's
  edge close in, which no unit reaches, the wall the game draws there (`WALLED_IN`: Ch.7's (1, 7)). Radiant Dawn's fences, sandbags and outer walls are one terrain with one set of numbers, each drawn as the
  game names it (`wallLooks`, the user's review: not all a fence): sandbags (土嚢) a barricade of sacks, an outer wall (外壁, archers
  shoot over some) a low stone wall in its map's wall colour, a fence its rails; its pillars (柱) among castle walls a pillar (the
  Tower's, which read as stray bricks), Part 1 Ch.7's outer pillar too (the user: not a low wall with a cap); Part 2 Ch.3's fences
  with no model of an outer wall or sandbags wooden fences (wooden walls archers shoot over, the user), Part 3 Ch.3's camp's too (the
  user), its wooden fences bold, light wood edged dark, so they show on the ground (`boldFences`: the user); Part 3 Ch.12's horse and
  carriage (馬, 馬車) drawn over their two tiles (`decor`, the user), swapped, the horse on the right turned to face right
  (`mirror`, a drawing over a tile turned with its box too: the user); Part 1 Ch.3's outer walls a step darker than its paving, Part 2
  Ch.3's cliffs the app's grey rock, Part 3 Ch.6's shallows a muddy riverbed (the wiki's bigger capture of the map, its fog lifted: the
  user, 'mostly dirt'), the map at night as dark as Part 2 Ch.2, its trees in shade (`NIGHT_MAPS`: the user), and a fog map, as
  Fire Emblem Wiki gives it, the fog's veil its darkness (`FOG_PER_WIKI`: the user, 2026-11-28, "a reason to fight, has fog"; the
  game's script doesn't turn it on, as Part 2 Ch.2's and Part 3 Ch.1's don't), Part 3 Ch.1's plain
  cobbles and Part 3 Ch.7's dirt, its river a muddy riverbed a clear step darker than the dirt (`PLAIN_AS`, `FILL_FIXES`: the user,
  in the game, 2026-11-26: the river and the dirt told apart), its torches on the ground round them, not a block of stone (`standOn`:
  the user, the same day, Part 3 Ch.1's on its cobbles; Part 2 Ch.2's and Part 4 Ch.1's too), and the Tower's abyss and its walls beyond its floor the void, black (`FILL_FIXES`: Endgame (1), (3) and (5), the user); its army tents (テント) drawn whole (`ua`-`ui`, the building's numbers, named Tent), a visit
  before or beside one its door mat (the user: Part 3 Ch.3's tents with their door mats), a tent whose units come out of its side turned
  side-on, its door that way (`tentDoors`: Part 3 Ch.3's three, the user); a breakable wall the game gives a plain wall's
  code is drawn as the walls round it, its crack over it (Part 1 Ch.4's, a grey block in sandstone); its outer walls in the castle walls' colour as
  drawn (Part 1 Ch.7, the user); a building only fliers cross still a building's blocks (Part 3 Ch.12's (2, 4), a bare tile); a
  pushable rock on the ground its rolling leaves (Part 3 Ch.12's wooden pedestals, the user); Part 2 Ch.2's dark cave lightened
  (`LIGHTEN`: it's that dark in the game; the user's call to lighten it anyway). Lava no one crosses is molten;
  burning ground, like the GBA games' fire traps, is cracked lava. The other games' ground to follow.
- **Every kind of tile has a texture, and every icon stands on its ground** (the user's call, the first three games' review,
  2026-11-13): no tile is a flat block. Grassland that gives Avo +5 (`tv`, Shadow Dragon and the Blade of Light's and Mystery of the
  Emblem's plains) is grass like the plain, snow drifts on a snowy map (snow drawn pale blue counts, and its trees are snowy); a floor
  closed to mounts (`tn`) has the floor's slabs; rubble (`tm`) its stones; rock (`wt`) a cliff's layers; Gaiden's castles that only
  fliers cross (`wx`) big stone blocks; a raised drawbridge planks; sand a ripple among its grains; Gaiden's swamp Radiant Dawn's mud
  (no icon); the castle floors that give Avoid (`b0`, `by`: Gaiden's, Echoes', Mystery of the Emblem's) a pattern laid in the floor
  like the Tower's, not a shield on every tile. Houses, castles, graves and closed villages stand on the ground around
  them, not a tan block of their own (shops, armories and arenas excepted: they stand on a plaque of their own, one colour in every
  game, so the icons show up: the user's later call, The Binding Blade's Chapter 20A) (a closed village or house a doorless house); a house with nothing to visit stands in its
  village's yard, but on a map of grassland on the grass, on a town's floor anywhere, and on sand on the sand where a game takes it
  (`sandYards`: The Blazing Blade's deserts, the user), the yard grass through and through, never the texture of the cobbles beside it
  (`yardGrass`: The Sacred Stones' Eirika 10, the user's 'green cobble'), and in every game never the cobbles' (the user, 2026-11-24:
  no game has solid green cobble; Shadow Dragon's Chapter 13, Thracia 776's Chapter 14, The Binding Blade's 3 and 7 and ten of The
  Blazing Blade's, those games frozen again with the user's OK) (Shadow Dragon and the Blade of Light's towns). One ground for each kind of icon, game-wide (the user's second look): stairs are their steps over the ground round them, one ground for a whole flight (the commonest round it), never a tile of their own colour, the steps in shades of that ground, treads lighter and risers darker, so they show on any map, a tan one too (`stairsOn`: the user, 2026-12-25); trees and mountains stand on the map's grass wherever
  it has any (not the paving or floor beside them; a peak is rock to its feet), else on the ground outdoors near them, never a
  castle's floor (Gaiden's 4a-5: the user), a town's pillar, shop or arena on the floor beside it,
  else on grass, and no icon on ground that hurts (Gaiden's graves on their own earth, not its swamp), nor on an object a map gives
  a colour (a building, a door, a ballista: Engage's Chapter 15's miasma at (22, 14) came out on its building's slate, the user,
  2026-12-25). A raised drawbridge is its own
  mark, its leaves up over the river (a key lowers it); a stone bridge has a parapet along each side over water; a ship's mast its yard
  and furled sail, standing on its deck, the deck's colour and planks under it as a tree's grass, and crates side by side one heap, a
  crate a tile with its outline round the heap, in every game (the user, 2026-11-24: Awakening's first, then Gaiden's, The Blazing
  Blade's, The Sacred Stones', Path of Radiance's, Radiant Dawn's, Echoes' and Engage's ships and ports, the frozen ones frozen again); an altar no unit steps onto (Shadow Dragon and the Blade of Light's Chapter 24) is drawn on its wall. A game's plain
  or floor kept as one (Fates' "plain / floor") has the texture its colour reads as: grass where green, a floor's slabs where grey, dirt
  else; a wall kept as one big blocks; a wall all but black is the void, drawn black (not lifted to a dark blue); rubble is three
  small rocks lying apart, for rubble alone (the user's call, the last games' review: it had stood in for everything), rubble laid in a
  line of three tiles or more a ruin's walls (a broken wall's stub and a fallen block), and rubble the game names otherwise drawn as
  it: cherry trees as blossom trees on grass, graves, stones as a heap of a few stones, barrels, Thracia 776's cracked walls as a
  wall's courses with a crack (the user, Fates' review). **A round boulder is only a rock units push** (every game, every map: the
  user, in the game, 2026-11-27, "if its not a pushable one it shouldnt be a round stone"): any other rock or stone alone on its tile
  is a heap of a few stones, stone rubble (`STONE_PILE`: Engage's lone outcrops, Awakening's lone rocks, the Hot-Spring Scramble's
  partitions, the stones a game names among its rubble), and rocks side by side a big boulder's pieces. The rest of every game's kinds too (the last games' review, 2026-11-14: "a texture or two"):
  wasteland bare earth with a crack and pebbles, Three Houses' floors that slow monsters a floor's slabs, wetland a bog's mud, a valley
  a cliff's layers (lava where the map's art is, above), a chasm ledges far down in the dark, the sky a wisp of cloud, clouds puffs,
  falling water or an abyss streaks running down, ice and glaciers a sheen and a crack, darkness a drifting haze, a storm curling gusts,
  Awakening's floor that turns to lava its dark crust with seams glowing (not yet the cracked magma that hurts), a throne a rug
  bordered in gold (still no icon), a building no unit enters its stone in big blocks, a breakable wall or Engage's junk blocks with a
  crack, a fence or partition two rails on three posts (but the GBA games' fences low walls of tan stone, as their art draws them, in
  their art's colour, or the sandstone castle walls' on a map that has them, all its walls one stone: `wallLooks` 'stone'; a low wall,
  theirs and Radiant Dawn's outer walls, in the regular bricks, which join up whichever way it runs, never courses turned to follow it:
  the user's calls, 2026-11-23; The Blazing Blade's ship's crates and coil of rope as themselves, its cabin's wall the ship's
  wood, its rails wooden railings on the deck beside them (the user, Chapter 17): `gba_walls.FENCE_LOOKS`; The Binding Blade's Chapter
  13's bridges' parapets, filed as fences, its low stone walls too: the user, their railings looked wrong as fences); stairs going down a stairwell, its steps dropping into the dark (the user's call: where
  most reinforcements come from), apart from the stairs a hall climbs: the GBA games' stairs drawn so `gl` with the stairs' numbers
  (`gba_walls.STAIRWELLS`, a map change's too: The Binding Blade's Chapter 22's under its roofs), Thracia 776's and Mystery of the
  Emblem's floors drawn so `decor`, by graphic, and Shadow Dragon's Final chapter's five stairwells (framed holes in its floor; every
  other stairs tile in the game is a staircase); the Tellius games' lone pairs of stairs side by side with railings on them (one a goal
  tile at times: Path of Radiance's Ch.13 hatch) a stairwell two tiles wide, one icon across both (the user's call), turned round where
  the user marks it (`mirror`: Path of Radiance's Ch.13, 21, 22, 27 and Trial 6), and a ship's gangplank the game names stairs (and
  the goal at its foot) wood, a bridge's planks with a rail along each side, its tiles' numbers kept (`gangplanks`: Path of Radiance's
  Ch.11, the user: up to the ship, not stairs down); Awakening's
  Stairs every one a stairwell (dark openings in its floors, where its foes
  come up), and its ships' hatches (Chapter 14's) `decor` over their decks; Fates' Stairs in groups of four tiles or fewer on the maps
  whose art draws them as openings (`DOWN_STAIRS`, the Rainbow Sage's warp stairs among them, Paralogue 3's ships' hatches) `bz`, its
  staircases (Conquest 21's terraces) stairs, and the steps its fields build where the game says floor or plain stairs over them (`STEPS`,
  every map checked by the scene's heights and each flight by eye, the challenges too: the user, 2026-11-24); Engage's lone Stairs tiles (the emulator's map view shows them as openings with steps going down: Chapter 25's
  five, the user) `gl`, its flights stairs; a ship's walls among its decks the ship's wood (Path of Radiance's masts, cabins and
  hulls: 'just use wood', `wallLooks` 'wood'); Gaiden's cliffs and ships' raised decks drawn as what they are, no mountain's mark, named
  so with a mountain's numbers ('Coastal cliff (plays as a mountain)'), its caves' walls' faces (castle tiles fliers cross) rock, a step darker than the rock over them (the user: they melted into
  the bog's mud), its cliffs' grey stone grey where black stipples it (4a-4's); Three Houses' levers and Fates' dagger batteries (its
  "Launcher": a shuriken on its stand) their own marks, and Shadow Dragon's ledges no mark: the rough ground Shadow Dragon and the
  Blade of Light has on the same tiles, its stones in its colour, with a ledge's numbers, named in the legend 'Ledge (a mountain's
  costs, no bonus)' (the user: a ledge's chevrons mean battle effects that differ by the way you cross it, which these lack, and
  they're no mountain either). Engage's protection tiles and Three Houses' Avoid floors are a pattern laid
  in the floor as the castle floors' are (the user: the shield on each read as an icon), and Thracia 776's magic floors and seals one
  sigil pattern over three tiles by three, each tile's piece by its place in its sigil's box (a frame knotted at its corners, a diamond,
  a square at the heart: the user, a 3x3 pattern with no symbols in it). A roof drawn as the void (all but black) has no shingles
  (Thracia 776's unlit roofs: the user, black with red squiggles). Fire that hurts is the cracked magma in every
  game, Engage's flames on the ground too; what doesn't hurt never looks like fire (Three Houses' craters, which take 20% of HP a turn, the cracked magma too). The legend's
  tiles carry the same textures.
- **No map's colour is too dark to see on the dark page** (the user's call: night maps, Revelation's dark castles, Awakening's
  Chapter 1): every colour of a map's own darker than 0.3 lightness is drawn lifted into 0.22 to 0.3, a dark grey or brown, in order
  (its walls stay darker than its floors), its hue and its chroma kept (a saturation kept turned a dark teal neon); lighter ones are left as they are (`src/logic/mapFills.ts`, in the viewer, for
  every game).
- **Draw terrain as the game treats it, not as it looks.**
  - An icon means a tile you can stand on that has stats (trees, Fates pillars, forts).
  - Anything no unit can enter is a wall, whatever it depicts: Tellius pillars, Fates Ch.5 rubble, PoR
    Ch.17 roofs as rubble. Where a wall looks like something others cross, it gets an icon of its own so the two can't be
    mixed up: Fates' indoor rubble that stops fliers too (Birthright's Endgame), Revelation 10's ice to dig through.
    A tile no unit can move onto that the game still places units on keeps its stats, since they count for the unit placed
    there (Awakening's sigils, where foes appear, under the summoning sigil's code; Grima's Ire, colour only like a throne).
  - Each kind of tile that works differently gets its own icon, even under one name: Fates' castle gate, old gate and the
    Rainbow Sage's gateway (Avo +10 only); thick wood (fliers only) apart from woods; the GBA games' houses and inns (`ot`: Avo 10
    like a village, but no looter goes for them) apart from villages, which include the tiles the game calls Ruins that village
    events stand on and looters raid (terrain 55, not the rough ground of 37).
  - Plain tiles (ground, void, bridge, building) are colour only.
  - A throne has no icon: a boss nearly always sits on it, and the two would clash. A tile that works exactly like another uses
    its icon (Fates' Cushion is a fort in all but looks); a floor covering most of a map gets its icon as a small badge (the
    Tower's floors). An effect laid over an area tile by tile (Fates' Chamber, Conquest 25's healing hall; Engage's fog, water, stone,
    miasma and frost) is one zone: a line in its colour along its outside edge and its badge on one tile (the user, 2026-12-25: a zone,
    not a badge on every tile).
  - Terrain that works the same is merged (all mountains; stone and wood bridges), unless the map's colours tell the kinds
    apart (Path of Radiance keeps river, sea and pond, and trail and coast, apart: the user's call), and stairs keep their icon
    even where they play as plain, and steps the art draws where the game says floor are drawn as stairs too, over the floor's numbers
    (the user, 2026-11-23: every game but Genealogy, which has none): found by matching every tile's art against its game's stairs
    tiles' (Mystery of the Emblem's by graphic, The Blazing Blade's Final staircases by metatile, their edges too, `gba_maps.STEPS`, Shadow Dragon's
    Prologue 1 by tile, Awakening's by its scenes' heights, every tile whose surface rises evenly across it a quarter, a third or half
    a tile, each flight checked by eye on the renders, `STEPS`); New Mystery, whose terrain has none, on Mystery of the Emblem's spots, each checked
    in its art (its flights a row or a column longer there), and every other map's art looked over (Chapter 10x's, the first
    downloadable map's: `STAIRS`, the user); Thracia 776, whose terrain has no stairs at all, by look (the user, 2026-11-23:
    every walkable tile scored for a step's bands, each flight checked by eye, `STAIRS_ART`: the steps under its gates, its halls'
    flights with the last step drawn over the floor below them, the dungeons' green-lit stairs, those going off the map's sides
    sideways, a closed room's as the change that opens it lays it).
  - **A map starts as the game lays it out.** Where a map has a layer the game puts over closed rooms, houses, doors, goal tiles,
    rocks and trap lids at the start (Path of Radiance's map.bin `Roof` layer; Radiant Dawn's roof models over Part 1 Ch.7's cells
    and Part 4 Ch.4's treasure rooms; the GBA games' rooms drawn under a roof that a map
    change lifts: Sue's chapter in The Binding Blade, and its Chapter 24's six tower tops, each lifted as Roy seizes the throne before
    it, the dragons waiting under them (the user: the zones open as they're cleared; a script's change by its number, 0x29); Shadow
    Dragon's room grid, Chapters 17x and 19), the map shows it, and whatever opens it (a door, a razed village, a rock
    rolling, a pit sprung, a script on a turn or an area) previews the tiles under it. An opening's map changes are made before
    the battle (The Binding Blade's Chapter 1 starts with its raided village in ruins). A dark room under its roof is closed to everyone, fliers included, until a door into it opens (the user,
    in the game). Fix this wherever it turns up.
  - **A closed room hides what's in it** (the user's call), as the game draws it: its units, chests, arrivals and decor aren't shown, and
    tapping it says only which door opens it, until that door's preview opens it (`closedRooms`). A room one of your starting tiles
    is in is open to you. The dev server's review captures (`?reveal`) show every closed room as it actually is, its floor as the
    door that opens it lays it, with what's in it (the user's call: a review checks the rooms, not a black block). A room a door opens
    covers only what's shut in: a game's room grid drawn roughly round it (New Mystery's Chapter 16, taking in the corridor beside its
    throne room and the moat beyond the wall) leaves out what a unit reaches from outside without a door (the user, 2026-12-24); a room
    a script unroofs keeps its grid (Chapter 14's: its way in is open, the roof is what bars it). Only a room's inside is under its
    roof: a wall facing somewhere a unit can stand, a corner's too, is seen, the wall a door is set in among them, while the walls
    between two closed rooms aren't (the user, 2026-12-24, Shadow Dragon's 17x; New Mystery's the same). A roof
    joined to another opens with it, as the game gathers them (Path of Radiance, main.dol 0x80046424: from a roof, the one covering
    the tile past the middle of each side whose flags hold its own and 0x200000; Ch.27's three roofs over its upper halls one, the
    user, 2026-12-24); another door under the joined roof stays shut, as the game opens roofs and not doors (the user, 2026-12-25).
    A change's mark inside a closed room isn't shown until the room opens, and one set off elsewhere is marked
    there (`set_off_at`: its area's tile, a seize point; Lyn 6's middle room, The Binding Blade's 24, Shadow Dragon's 17x, New
    Mystery's 14: the user, 2026-12-24); a closed tile's panel says only what opens it.
  - **Revelation's darkness shows only the section you're in** (the user, 2026-12-24): solid black, hiding what's under it as a closed
    room does, a door shut in between two dark sections with it; each door opened (Revelation 24) or tile reached (Revelation 7) that
    lifts a piece of it, read from the scripts' `TrickSet` on its area tricks (`dark_lifts`), is a change that lifts it and brings
    the groups its script places then (`brings`, shown while previewed, spoiler block or not: the next section loads with its spawns);
    the tiles reached that run one section's script preview together.
  - **No badge for a tile the lord alone can't enter** (Shadow Dragon's: the user, not needed): its name says it, its own icon
    stays.
  - **Fates' moving pieces are marked where they start** (the user's calls, 2026-11-24): an obstacle (障害物: Revelation 13's ten,
    Paralogue 21's two) its own mark, no unit entering it (`xa`); a warp's sigil and the platform it sends a unit to, each showing the
    other's tile (Revelation 18's: its terrain script's tricks of kind 28, `warps`; pairs that lead to each other are stairs, `links`:
    the Rainbow Sage's, as the user checked them); a flame wall up or down wherever it stands, all down in a challenge (Revelation
    16's: `flameWalls`); the stone blocks the chapter moves, said in its notes with their stops and the ground beside each stop paved
    as the game paves it (Revelation 23's: the function that moves a field object and swaps the terrain under it, `movingBlocks`).
    An opening's changes are read through the functions it calls, a trick named by its tile alone too (Paralogue 2's moats, dry from the
    start on every route but the bottom one: X002.cmb; the user, in the game), and a pool its veins freeze drawn as ice (Revelation 26's
    Ice Patch).
  - **Hidden traps** (Path of Radiance Ch.23's pits, Radiant Dawn's Part 3 Ch.11's on the same bridge: the user's "holes") are the
    ground they hide under, a trapdoor's faint seam over it, until previewed (one by one or all at once) as the hole they leave; under
    the spoiler block they aren't shown at all (the user, 2026-12-24: the bridge, then the hole).
  - **Traps that go off on their own** (the GBA games' fire tiles, gas vents and arrow launchers) are marked on their tiles and say
    when they go off and what they do; what isn't traced goes under the map's unconfirmed notes. The GBA games' ballistae stand on
    ordinary ground, fired by an Archer or Sniper standing on them (class ability 0x80).
  - **A tile a unit can cross but not stop on says so** (Path of Radiance's terrain records, byte 7: fliers fly over buildings,
    roofs, trees, fences and holes but can't land; a village house is Building under its roof, the user confirmed in the game).
    Radiant Dawn's byte 7 is a bit field whose 0x01 is the same rule, but its holes and rocks are landable and its ledges can't
    be stopped on by anyone; tiles one name joins but this rule parts get codes of their own (RD's rock, abyss / waterfall).
  - **A door nothing opens is a wall** (Radiant Dawn: no door event on it and no HP to attack it down; Part 2 Ch.3's gate frame, the
    user). A closed room's steps and fences stay hidden with it, and a step beside a chest is drawn (the user).
  - **The playable grid is the game's own where the map file stores it** (a border width in from every edge: Path of Radiance's
    map.bin `mapextra` byte 5, Radiant Dawn's `mapdata` byte 17), not a fit from screenshots, and it wins over an in-game count
    too (the user's call: Radiant Dawn's Part 3 Ch.4 and Ch.6). Maps that share one file keep each section's own part.
  - **Fences and barricades come from the game's edge table** (Path of Radiance's and Radiant Dawn's `maplink`): a side ground
    units can't cross says so, and that fliers can, unless the table binds fliers too. **Steps between heights close sides too**
    (the user found Path of Radiance's ship stairs one-way, and a deck above another reachable only by fliers): both Tellius games
    close, as the map loads, each side between two tiles whose shared corner heights differ by a fifth of the map's unit, to
    ground units only, before the edge table loads. A step is drawn as a railing (a rail on posts: the user's call, like the
    fence), the edge table's sides as fences, and a tile's panel names each side, its west and north ones too. A deck tile that
    climbs a step is the ship's stairs, drawn as stairs though the game calls it Ship. Radiant Dawn's are mostly the sides
    between two ledge tiles (no running along a ledge); its `maplinkAt` is a set ordinary movement never reads, so it isn't
    drawn.
- **Stats and movement costs come from the game's own terrain table**, per movement type, fliers
  included. Fliers' access to forest differs by game.
- **Crop each map to its playable grid** (the map file's own where it stores one; otherwise fireemblemwod.com's gridded
  overviews, then the user's in-game check). Units off the grid are spectators and are dropped.
- **Flag uncertain tiles for a manual check; don't discard them.** No tile is hatched to check in-game (the user's call): a roof over
  a room is a closed room, as the game draws it, and Radiant Dawn's builder stops on a roof over a floor no model lifts.
- **Coordinates:** bottom-left is (1, 1), y counts up. Convert each source once, on entry.
- **Fences** run along tile sides (`walls`). Ledges have the chevron icon and say what height gives, the chevrons pointing up the
  ledge, toward the higher ground its advantage comes from (`ledgeUp`, by the tiles' corner heights: Radiant Dawn's, the user), and no
  fence is drawn between two ledges side by side, though the game keeps that side closed (no unit runs along a ledge; the tile's
  panel says so: the user).

## Maps: units

- **Units come from the game's placement files and the opening scripts.**
  - Units the pre-battle script places are included (PoR Ch.7's boss).
  - Units that leave before the battle are removed (Nasir, Ch.11), and so are units carried for the whole
    map (Leanne).
  - Scripted pre-battle walks are applied.
- **Enemy markers:**
  - a skull for the chapter's own boss (whose defeat wins it, where the script says so: Path of Radiance's Muarim); a boss who
    only passes through (the Black Knight in Ch.11 and Ch.24) is a named foe there. The GBA games say whose fall it is: each
    character's death quote names the flag its death sets per chapter, and flag 2 is the boss's (`scripts/gba_bosses.py`). A boss
    whose death doesn't set it there (Kishuna arriving in Aion's chapter, Selena where Beran is the boss), or whom the script takes
    off the map before the chapter ends (Narcian and Zephiel in The Binding Blade's Chapter 13), is a named foe; on a seize map a tie
    goes to the unit on the seize tile. Where the game flags two bosses and each withdraws when the other falls (Echoes' Zofia Castle:
    Desaix and Slayde), both get the skull (the user's call). Genealogy of the Holy War is won by seizing, never by a defeat: every
    castle's holder gets the skull, not only the last castle's (the user's call);
  - a red soldier for named foes, playable characters who fight you included (Fates' Benny and Charlotte in Revelation 14),
    except in Fates' joke grinding maps, where the whole cast turns up as foes (Beach Brawl, Royal Royale);
  - a plain red dot for common ones;
  - a badge for item droppers, a recruitable foe's too where it drops its items if defeated instead (the user's call, 2026-12-05:
    Shadow Dragon and the Blade of Light's and Mystery of the Emblem's recruits);
  - a small torch badge for looters, units that go for villages and chests (every game), whose note says what they do and, where
    they leave the map after, the exits they head for; Radiant Dawn's arsonists (Part 3 Ch.9), who make for houses to set them
    alight, carry it too, with a legend line of their own. The GBA games' come from each unit's movement AI, read in the program
    (`scripts/gba_ai.py`: what its script goes for, chests only for a unit holding a key or a lockpick it can use, a turn's wait first,
    and the chapter's escape points for those that leave); a unit the AI only sends off the map says so, with its exits, and no badge,
    and a village names the looters on the map at the start that can raze it. Awakening's come from each placement's AI slots
    (`data/AIData.bin` defines each routine, its parameters the placement's fields: a thief's chest, then its exit; a raider's
    village), and a green unit's AI gives its goal (a tile, a unit to go for or talk to, holding still); Shadow Dragon's from each
    placement's AI slots too (+0x28-+0x44: a thief's chest and exit, a raider's village); Echoes' from each placement's four routines
    (+36-+72, `GameData/AIData.bin`: a turn or a foe in reach it waits for, a unit, tile or terrain it heads for, a unit it attacks
    first);
  - a foe whose AI has a pattern of its own says what it does (the user's call): one that chases a particular unit names it ("Goes
    for Emmeryn"), read from its AI (Awakening's routines that target a person, every game's like them);
  - a foe arriving later (a reinforcement) is an orange ring, or, if it's named or the boss, that marker's shape in orange (an
    orange soldier, a skull outlined in orange), so a named foe or boss is marked as one whenever it turns up.
  - a unit that covers several tiles (Three Houses' monsters: 2 by 2, the largest 3 by 3, read from the game's monster table) has
    its marker stretched over its whole square, badges at the square's corners, and tapping any of its tiles shows it; a monster
    with several health bars has a pip for each along the bottom of its marker (the user's call).
  - Fates capture badge: capturable bosses and named foes only, a small badge like the drop badge: the bosses the game keeps a
    prisoner record for (`PID_捕獲_…` in GameData.bin), outside the DLC. Never anyone playable on any route, and generics
    aren't marked.
  - a small gem badge (top-left) for a foe holding something rare that you can take from it and it doesn't drop, said in its line
    ("Steal: Energy Ring"; Thracia 776: "Capture to take: …") (the user's call). Taken the game's own way: a thief's Steal (the
    GBA games, Path of Radiance, Radiant Dawn, Three Houses), or in Thracia 776 capturing it, which takes weapons too. Rare: an item
    kept for something lasting (a stat booster, a promotion or skill item, a gem or coin to sell, something that works while held)
    that no shop keeps in stock (a one-off bargain, or a secret shop behind a Member Card, doesn't make it common), or, where the
    game lets weapons be taken, a weapon no shop, bargain or forge offers (the weapon page's "Steal from" lines); Thracia's shops sell
    so few weapons that a weapon or staff there counts only when fewer than 15 capturable foes in the whole game hold it (the user's
    call: the Master weapons and the magic swords, not every soldier's Javelin). Thracia marks only a foe one of your units can
    capture (its Con, Sleep for a mounted one, reaching it). Never an item used
    up for a moment (keys, lockpicks, healing, torches, mines), what the foe drops, what the game won't let go (the GBA games' thieves
    take only items; Path of Radiance's foes keep the accessory they wear and a lone weapon; Radiant Dawn's `/L` slots, `sealsteal`
    items and Ashera's), a recruit (who brings its items along), or anything on a trial map (nothing taken there is kept). A game
    with no way to take a foe's items (or only its gold: Genealogy's Steal) has none.
- **A unit whose name is a kind's is generic**, never a named icon: Engage's Fabrications (its Phantom Wyverns and Wolves too), Corrupted
  Wyrms and villagers.
- **Green units:** the person icon is only for named ones, to draw the eye to them. Generic green units
  (another army's soldiers, villagers, RD 3-3's horses) are a plain green dot, like common foes in red.
- **Yellow units:** a partner army that fights on your side under the game's control, which the chapter's lord gives general
  orders with the Direct command, all of it at once (the user; both games have the command) (Path of Radiance's army 3: Lethe
  and Mordecai in Ch.9, Ch.10's prisoners once talked to; Radiant Dawn's army 3, the "Partner" army), is drawn the same way in
  yellow, arriving ones too, and says whether and when it joins.
- **Green units say what they do:** talk to recruit (with whom), where they leave the map, and their own
  destination when the AI fixes one (RD 3-3's horses). A foe who can be talked to says so too, and what the talk does ("Recruit:
  talk with Azura", or Fates' Arthur and Effie in Birthright 23, who turn green): read from the chapter scripts' talk events.
  Everything a talk does is said: a squad that turns green with its leader (The Binding Blade's Klein and the four Archers are noted
  on both), a talk that clears the chapter or opens another (The Blazing Blade's Fargus; Nino's talk with Jaffar opens 26x, found by
  playing the chapter's end with the talk's flag), a recruit for gold ("Recruit: talk with L'Arachel, or with Eirika for 9,980
  gold"), and what a coded talk asks first ("once Klein is yours, after an earlier talk while Klein was still a foe").
- **A unit the game names only by its army goes by its class** ("Fighter", "Maid"), as the game shows it, never the army's name
  ("Nohrian", "Invader", "Vallite"): on the map, in a pair-up, and in what drops an item. Green and yellow soldiers too (Radiant
  Dawn's "Crimea" and "Daein" are Lance Paladins, Halberdiers and the rest); a name for a role stays ("Prisoner"). A boss is no
  exception (The Sacred Stones' "Monster" bosses are an Entombed, a Gorgon...). An army's name is one several characters share, at
  least one without a portrait (a person's several versions all have one): the GBA games, and Awakening's person files (+12) with
  each DLC map's own. A label several share that all have one is a role's, and stays on a plain marker, where someone carries it
  without one elsewhere (Awakening's villagers), else one person's several records (Chapter 23's two Validars); a DLC map's heroes
  have no label at all, so they're people.
- **Stand-ins:** a unit the game places only when a character is gone (died, or left that army) is that character's
  stand-in, never a second unit on the same tile. One toggle per map swaps every stand-in in at once. A unit with a stand-in says so
  in its own info ("If you recruited Felix into your house before this battle, a Mercenary stands here instead"). A student Three
  Houses swaps for another foe later or elsewhere once you've recruited them (no stand-in on their tile at the start) keeps their
  place on the map, and their note says what comes instead (the user's call: note that the battle may differ, don't swap them). Genealogy of the Holy War's
  Second generation substitutes (Creidne for Larcei...) are their children's stand-ins; a child and its substitute share one item, so it's
  one line ("Carried by Larcei or Creidne on joining"), and the weapon page groups its rows by generation (the user's call).
- **Three Houses' recruits follow the monastery's script** (the look-over, 2026-11-26: file 360's RecruitTalk checks) and the
  program's own joins (0x3d7720; Gilbert at the time skip, 0x3d91b0): a stand-in, a "recruited" clause or a recruit's gear appears only
  where some house or route fighting the map can have that person by then; a recruited Ashe or Lorenz who leaves at the time skip is
  fought with Persuade or Kill, never a stand-in; a paralogue about two people needs either of them before the time skip and both
  after (0x3f10c0), and opens only from the chapter they can be yours.
- **Neutral armies** (Genealogy of the Holy War's third relation: an army neither hostile nor friendly to yours) get a marker colour
  of their own, matched to the game's, and turn red or green when a script turns them; each unit's note says when (the user's call).
- **Shown on the map:** the lord's start ("Lord's start", with the lord named in the text), forced
  deployments (fixed tile or not), and joiners. Units an opening places after the preparations screen are forced (The Sacred Stones'
  Tana in Ephraim's Chapter 9, Eirika, Innes and Saleh in his Chapter 15), and a forced unit can stand there on some difficulties only
  (`difficulties`: Chapter 3's Neimi, moved on Easy alone).
- **Difficulties:** one entry where they're the same. Never repeat identical text per difficulty. Where only a level changes (The
  Sacred Stones' generic foes gain or lose the chapter's levels per difficulty; Path of Radiance's, 2 more on Easy; Radiant Dawn's,
  2 more on Hard; The Blazing Blade's, where a difficulty's own group gives another), the unit's data says its Normal level with the
  others beside it ("Lv 3 (Easy 1, Hard 6)"), and the map shows the picked difficulty's ("Lv 1" on Easy). Growth a difficulty gives
  that the shown level doesn't count (The Binding Blade's Hard levels, The Blazing Blade's Hector Hard, the 19 levels a promoted foe
  gets on Hard in FE7 and FE8, Awakening's Hard and Lunatic levels and raised weapon ranks) is a note shown on that difficulty only
  (`notesOn`), read from the code; what every difficulty gives (Awakening's promoted generics' 19 levels) is a plain note.
- **A difficulty gets its own entry in the bar only where its data differs** (checked in the files and the code); otherwise it
  stays bundled with the one it shares everything with ("Easy / Normal"). Path of Radiance's Easy opens with its own placement
  records and levels, so it's its own. Radiant Dawn's Hard shares Normal's placement records but adds 2 levels to the auto-levelled
  foes, so its Easy, Normal and Hard are each their own. Awakening's Lunatic+ is Lunatic's data with foes' extra skills, which the maps
  don't show, so it's one entry: "Lunatic / Lunatic+".
- **One group per arrival:** what one handler places at one time is one group (Jill and her Wyvern Riders), and the same group
  placed at different times on different difficulties is one group whose time says each ("Turn 3 (Hard: turn 2)"). In the GBA games
  (`gba_maps.one_per_arrival`): what one handler places on each difficulty is one group, a unit only some difficulties have marked
  so; the same units on the same tiles placed by handlers of their own are one group whose time lists each ("Turns 4, 6 and 8, your
  phase"), per difficulty; groups that come at the same moment, set off the same way, are one; the same units placed twice at once
  (The Binding Blade's Chapter 5 lists one Hard event twice) stay two.
- **Shadow Dragon's maps** are the grid inside its one-tile border. The opening scene is played out (Dispos, moves, warps, removals;
  what a scene moves between UnitStackPush and UnitStackPop goes back), so units stand where it leaves them. A gaiden chapter says what
  opens it, from the end of the chapter before. A reinforcement an area brings shows the area; one a turn handler places on several
  turns is one group with its turns. Its six modes (Normal, Hard, Brutal, Savage, Fiendish, Merciless) are each an entry in the bar:
  they don't move or add units, but a foe shows the picked mode's weapons, each mode's growth and weapon-rank floor are notes on that
  mode, and the prologue is Normal's only (the Hard modes' army joins in Chapter 1).
- **Echoes' dungeons**: each battle field a dungeon's wandering foes use is one map. Its groups are the five formations an encounter's
  foes can take (plain "Encounter foe" markers) and the fixed encounters on their own tiles (gatekeepers); each other encounter's line-up
  is a note on the difficulties it holds on, with its chance (a shared group's pick) and the act it appears from, which under the
  spoiler block it waits for. These groups are how the battle starts, so the block keeps them. The amiibo ordeals have no wandering
  foes, only their guards (each one's item drops once, as their script has it). The dungeon's boss battles are maps of their own. A
  cemetery's first battle (in the story) has its first layout on the tiles of its Enemy records; the layouts that gather there again
  after a battle, with the game's figures, are the groups of its skirmish map (the third list), as are the Dragon's Maw's returning
  Necrodragons. An army the world map's node holds from the start (`Data/Chapter.bin`) with no tiles of its own (Zofia Castle's Slayde,
  Rigel Plains' Zeke) stands on the Enemy group's empty records from the start.
- **Random monsters** (The Sacred Stones' Tower of Valni and Lagdou Ruins: the game picks their class, level and items as the floor
  loads) are shown where they stand as "Random monster", with nothing about what they are or carry.
- **A reward an end scene gives only on a condition** says the condition, read from the script's own checks (FE8: "if all three
  'Renais Cit.' units survive"). A gift is under only the checks whose branch holds it: one that guards a scene or a join before the
  gifts doesn't make them conditional (Awakening's Paralogue 22), and stacked thresholds each say their own ("if Inigo defeats 3 or
  more foes and survives"). Who a gift goes to is said where the script hands it to a unit ("to Tiki").
- **A chapter's script is played every way it can go** (the look-over, 2026-11-26, the GBA games): a visit that brings someone only
  for some visitors once per visitor its script names, saying who ("Karel joins your army if visited by Fir or Bartre"; a visit named by
  its tile's terrain); a branch on a check the code settles both ways, each answer's units under its condition (Harken or Karel, by
  the promoted foes defeated or the doors opened; Karla, if Bartre is deployed as a Warrior of Lv 5 or more); a turn event that waits
  on an area pass by pass, the area drawn (Cog of Destiny). A talk only its first character can start (its script makes that character
  yours) is said on that character, worded from its AI (Clarine walks to Roy herself). A unit of yours a script takes off the map stays
  yours, its gear counted from the next chapter (Matthew and Serra in Eliwood's Chapter 12); a unit in the not-yet-joined state or a
  cutscene's load is no join (Nils before Cog of Destiny's end, Chapter 19's Rausten Knight).
- **New Mystery's joins are where its records place them** (the look-over, 2026-11-26): a record of yours with flag 0x80 brings its
  unit in (overlay 00 0x2205b5c): the opening's stands on the map as a forced unit, its gear from that chapter; a later turn's is a
  joiner, its gear from the next chapter; the Ending's gives its gear from the next chapter, under the Ending's checks. A unit that
  left and comes back brings new copies (Merric's Excalibur in Chapter 10); each version of a prologue chapter counts its own joins,
  and a shared chapter's join on only some ways says the answer it needs.
- **A talk says when it opens**, from the game's talk table where it has one (Genealogy's chapter data +6: "Recruit: talk with
  Sigurd, once you seize Genoa"; Altena's talk with Leif "only if Leif and Finn are both in your army as the chapter starts"), and
  talks the game closes together say only one can be held ("Only one of Iuchar and Iucharba joins: talking to either closes the
  other's talk"), what each would bring an either-or ("Carried by Iuchar or Iucharba on joining, whichever joins") (the look-over,
  2026-11-26).
- **A talk that swaps in another record** (Mystery of the Emblem's $87:87A9, keeping only the tile and HP) names the unit by who joins,
  its note saying how the game shows it until the talk ("Shown as Navarre, with Navarre's portrait, until the talk"; under the spoiler
  block the map shows it by that name, `shownAs`), and the level it joins at where the record's differs ("Joins at Lv 3": Nyna and
  Lena). A visit that walls off another village says so on both ("Arran or Samson, not both"); a flag the program sets when a person
  falls ($83:BFD0) counts as a script's does ("...and he wasn't defeated there"); and an event a flag its chapter's opening sets holds
  back says what clears it ("once he has made the Starsphere at (19, 24)") (the look-over, 2026-11-26).
- **A choice the chapter asks** (Awakening's Paralogue 13: whose offer you take) says what each answer does, read from its branches:
  the armies it turns (on the map and on each unit), the groups it brings ("if you accept Gyral's offer or turn both offers down"),
  the drops it clears and the reward it sets.

## Maps: events and objectives

- **An end scene's cast is never a unit on the battle map:** a script that goes on to the next chapter only stages its scene
  (The Sacred Stones' Chapter 4 ends with Eirika, L'Arachel and Dozla; Lyon speaks in Chapter 18's), so it brings no joiners or
  groups, and nothing it carries counts.
- **Every area a group's time names is outlined on the map**, whether it brings the group in or stops it ("until one of your units
  enters the marked area": Engage's Soren's Divine Paralogue).
- **Reinforcements are fixed by each chapter's script:** say when they come, and what stops them where the game checks it (The
  Binding Blade's Hard-only groups and any script that tests the boss's flag: "until Dory is defeated"). A script handler that calls another (Path of
  Radiance's opcode 0x37) is followed, so what the callee does counts for the caller. An area's group says the phase it comes
  in ("At the start of the next player phase after one of your units enters the marked area"). The GBA games check an area right
  after each unit acts, against that unit's tile, any army's: the group comes at once, "As soon as one of your units stops in the
  marked area" where its script goes on only on your phase (or for one character: "As soon as Eirika stops...") and waits again
  otherwise, "a unit of any army" where it doesn't. A time names what sets it off (a seize point Roy seizes, a door opened, the
  areas whose flag a group waits on, drawn), read through scripts that set the flag and the checks' code; only what can't be read
  says "After an event in the chapter".
  - Only the Fates grinding maps (Boo Camp, Ghostly Gold, Museum Melee, Beach Brawl, Royal Royale) are
    random. There, show only the spawn points and where those enemies head. A script that summons one of its own groups at random
    (Echoes' The Creation) shows each group, saying how it's picked and what holds it back, as the script checks it (a check that
    names another person holds nothing back: the game's own, kept).
- **Anything that reshapes the map previews before and after**, one at a time (Revelation 10's snow is dug a tile at a time, as in
  the game, the foes under it showing as their tiles clear, under the spoiler block too: the user, 2026-12-24, or cleared all at once):
  - Dragon Veins;
  - breakables (they become what the game has under them; RD 2-E's becomes a ledge; the GBA games' cracked walls, with the
    chapter's wall HP, and snags, 20 HP, which clear onto their bridge, drawn as fallen trees, not cracks), every tile a wall breaks
    over cracked, but not a closed room the break opens (its tiles are revealed, not broken: Path of Radiance's Ch.27, the user); a
    script's change to the map has a mark of its own, a gold star, apart from a wall you break (the user's call:
    the two read alike);
  - the GBA games' doors and scripted map changes (`scripts/gba_doors.py`: a door opens the change under its tile; a script's says
    what sets it off: a turn, an area, a talk); Echoes' doors (a battle's terrain script sets a door trick over a door tile: any unit
    beside it opens it, and a door tile with no trick never opens, which the map says) and its scripts' floor changes (the royal
    chambers' earthquakes and moving supplies);
  - boulder paths, traced off the map unless the rock breaks first (Path of Radiance's, and Radiant Dawn's Part 3 Ch.12's six rocks on
    its cliff's edge: the user's pushable stones);
  - torches, including ones lit from the start;
  - RD clouds, by turn and phase.
  A door or gate of several tiles is one thing (the user, 2026-12-24): any of its tiles says what opens it (The Binding Blade's
  Chapter 22's gate, 3 by 2), and previewing it opens it whole and clears every tile's mark (The Sacred Stones' Fort Rigwald, 2 by 2;
  The Blazing Blade's paired doors: `sameChange`). A door the opening has already opened gets no mark (Battle before Dawn's middle pair).
  A script that only closes a village is no change to preview (the user's call): nearly every village can be razed, which its note
  says, and a closing on a turn goes in the village's note ("The chapter's script closes it on turn 12, your phase"). **No razing is
  previewed in any game** (the user's call): a village, house or church a foe can raze says so in its note (Genealogy's raids,
  Thracia's houses and churches, a map note for those with nothing to visit; Path of Radiance's bandits), and only a village razed
  before the battle starts razed (an opening's change, The Binding Blade's Chapter 1).
- **A place no unit can reach says so** (a shop, village, chest or buried item walled off from your starting tiles, every door, wall
  and map change opened, fliers included: The Blazing Blade's Sands of Time's secret shop, outside the castle's walls): its note says
  only a unit warped there reaches it (`gba_maps.mark_walled_in`).
- **A map its script changes on set turns steps through its states** (the user's call: the Phantom Ship's ships): with the spoiler
  block off, a stepper beside the chapter shows the map at the start and as each turn leaves it, its turns' changes made in turn
  order, each on the map as the turns before left it (`turn` on a change, `mapSteps`); a turn's change previewed from its tile shows
  that state too. Showing a group or joiners shows the map as it stands when they arrive (Dozla and L'Arachel come on the ship of
  turn 5, not into the sea). The GBA games' are built in turn order (`gba_doors.in_turn_order`), an undo of an earlier script's
  change (The Sacred Stones' 0x2721) putting back the map's own tiles.
- **Objectives:**
  - Seize, escape, arrive and defend are the blue outline: one tile a square, a zone of several one line along its outside edge, like a
    fence round it, none along the map's own edge (the user, 2026-12-25: Radiant Dawn's Part 3 Ch.13, not every tile outlined), and
    objectives of one kind side by side one zone, no line inside it (Part 3 Ch.13's two defend areas); the same for Revelation 21's red
    and blue rooms, each colour's one zone.
  - Any other kind gets its own look (RD 3-3's supplies to burn: boxes heaped up with an orange outline, and a toggle on the tile
    that shows them burning, the sacks alight: the user's call).
  - Exit tiles say who leaves by them; drop the exit if nobody uses it.
- **Chest, village and hidden contents come from the scripts**; hidden areas show their dig zone.
- **Fog of war shows what your army sees as the battle starts** (the user's call, spoiler block or not): a map fogged at the start
  shades every tile beyond the army's sight (`vision`: the GBA chapter record's, Path of Radiance's `SetSight(1, 3)`, Thracia's;
  Radiant Dawn's 3 from fireemblemwod.com, Engage's every class's `Base.Sight` of 3) from the tiles it starts on, the lord's and the
  fixed ones too, and its allies' (green and yellow units share their sight: the user's call; Thracia's black fog is
  your army's alone), and what the lit torches light; a foe standing there isn't shown, an ally is, and lighting a torch shows who stands
  in its light (`startingSight`, `inTheFog`). Engage's dark (its chapter record's flag 4: Chapters 6, 13 and 20) is lit from the start
  by its lit beacons, candelabras and lit buildings, each tile's Sight in its terrain table, 3 (`lights`), and a beacon put out (篝火消)
  is a torch a unit next to it lights (the Light command; the user, 2026-12-25: shown lit, the unlit ones toggled). A torch the files don't light at the start isn't lit (Radiant Dawn Part 2 Ch.2's
  are lit by a unit beside them). A fog a later turn brings hides no one at the start. Fog that only some difficulties have shows on those
  only (Path of Radiance's Ch.5, on Hard; The Blazing Blade's Living Legend, on Hector Hard). Fog a script brings in or lifts on a
  turn says so in the notes, the map shaded as fogged (The Blazing Blade's A Grim Reunion from turn 3, The Binding Blade's Chapter 14
  lifting on turn 26).
- **The map's info panels can sit beside the map or below it** (a switch, remembered on the device), so wide maps (RD's
  bridges, every FE4 map) get the full width.

## True hit, the weapon triangle and supports

- **True hit:** the hit system is checked in the game's code (Fates' own hybrid formula, Tellius 2RN).
- **A game with no weapon triangle (Mystery of the Emblem) has no Weapon triangle tab** (`triangle: null`). A triangle that changes no
  numbers (Engage's: its effect is Break) has no calculator (`calculator: false`); its rules say what it does, and that some weapons turn
  it around, without naming them.
- **Weapon triangle tab:** who beats whom, what the advantage is worth and what the other side loses, whether weapon rank
  scales it (Fates), its special effects (RD turns it off on Hard; Fates' reavers flip and double it; a disadvantaged Fates
  unit loses its rank bonus), the game's weapon rank bonuses, and leadership stars where the game has them (FE4, RD), with
  a calculator. Every number from the game's own files or code (`scripts/build-triangles.py`, FE4's
  `build-fe4-bonuses.py`); who has how many stars is unit data and isn't shown. What a difficulty does to foes' ranks isn't said where the numbers stay within
  what any unit can have (Shadow Dragon's Hard modes raising foes' ranks to C, B or A): only something no unit of yours could get, as
  Awakening's forged weapons on its higher difficulties (the user's call, 2026-12-05).
- **Supports:** only what a support gives per level, and how it rounds and stacks. No pairings. Fates' says a Replicate replica has
  none of the unit's support bonuses, only its class's pair-up bonuses (the user, in the game, 2026-12-09).

## Spoiler block

A global switch (header, any game) that lets someone play along without being told what's ahead.

- **Fog hides who waits in it**, block or not (Maps: events and objectives). Under the block Thracia 776 also draws what your units
  can't see black, the ground too: the map is black beyond the chapter's vision from the starting tiles (`$80:E626`), and a black tile
  says nothing of itself.
- **On: the app opens on the home screen**, not on a game. Each game starts at its first chapter;
  **Proceed** opens the next one, **Back** undoes it, and **Jump to** names chapters without their titles.
  Progress is kept per game on the device.
- **A weapon is listed from the first chapter it turns up in, and stays listed after.** It turns up when a base sells,
  bargains or forges it, a base conversation gives it (Jill's Brave Axe, Tarvos: weapons you can get that no shop
  sells), the story hands it over (Ragnell), or the map holds it: chests, villages, buried items and the drops of foes
  standing on the map at the start. Ragnell is absent before the chapter that gives it and listed from then on.
  Weapons turning up for the first time get a "new" mark; categories with nothing yet are hidden.
- **Each chapter says what its own base does with each weapon:** "shop" (the base's stock), "limited" (Radiant Dawn's
  bargains: one to buy), or neither, and a stock filter (any / shop here / limited here / not in the shop here). Stock is
  the chapter's own on the picked difficulty, since it changes from base to base; gifts and map sources are kept once reached.
- **Only what you can actually see in the chapter:** a boss's weapon counts only where the boss is a unit on the map
  (Petrine's Flame Lance is on the Great Bridge, not in Ch.7 where she is a cutscene), never from a placement file. What a
  foe who arrives mid-chapter (a reinforcement) carries or drops is listed from the chapter after the one it arrives in, when
  it's been seen. A weapon you can only steal counts as seen once a foe carrying it is (as a drop does). Not listed under the
  block: a foe's spare weapon that's sold or forged anyway. A side map (a paralogue, a DLC map) is played before the chapter it
  opens at, so what arrives or is handed over on it counts from that chapter, as its chests do (`turnsUpAt`); one that opens with
  the story's last chapter (Awakening's Paralogues 18-23) still shows what it gives.
- **A gift that waits on what an earlier chapter's unit did names whose deed it needs** (the look-over, 2026-11-26: Thracia 776's
  flags that last between chapters, $7E:496E: 4x's escapes for Chapter 6's houses, 11x's for Chapter 12's): "Given at a house, if
  Bowie escaped in Chapter 4x", on the map and on the weapon page.
- **Gear and gifts count from the first base you have them at:** a recruit's own weapons from the chapter after the battle they
  join in, or from the chapter whose opening or base hands them over; a script's gift from the chapter it runs before (a base
  conversation, an opening), or from the next when it comes at a chapter's end or from an event during it (Rhys's Mend after
  Ch.6, the Ashera Staff after Ch.22). What a chapter's setup gives a unit it places on another side (Shinon's Brave Bow in
  Ch.18, Gatrie's spare lance in Ch.13) is that unit's, not a gift: a foe's drop is on the map. The GBA games mark the next
  chapter with a kind ending in `-later`: an end scene's gift (`event-later`: Durandal, the legendary weapons), a talk's gift
  (`talk-later`: Lilina's Thunder), a foe a talk recruits (`kit-later`: Joshua's Killing Edge); an opening's gift is `gift`, from
  its chapter (The Sacred Stones' Prologue Rapier, Eirika's on every route; Easy's tutorial hands over the same one). Genealogy of
  the Holy War's home castle is open mid-chapter, but a recruit who joins during a chapter, and a talk's gift, still count from the
  next one, so nothing at a chapter's start gives away who joins later (the user's call).
- **A buying price is only said while a shop of yours stocks the weapon** (before that, just what it sells for). The Tellius
  games keep their Price tile: their sale price is worked out from it (half the price of the uses left). A game that can't sell
  items (Shadow Dragon and the Blade of Light: `selling: false`) never says what a weapon sells for, and gives no price where no shop
  of yours sells it (the audit, 2026-11-29).
- **A weapon's rule about units waits for them** (the user's call, 2026-11-29): a rule naming what some units do (Shadow Dragon and the
  Blade of Light's Javelin and Levin Sword cancelling Catria, Palla and Est's Triangle Attack; Gaiden's Javelin, which its triangle
  attack swaps for the unarmed strike) is shown under the block only from the chapter all of them are yours (`rulesFrom`, counted as
  their gear is: FE1's Est joins mid-Chapter 18, so from 19; Gaiden's at Fort Geeth, so from the battle after its).
- **Descriptions say only what applies by this chapter:** "Bought at the base's armory: Chapter 9", "Given in a base
  conversation before Part 3, Chapter 6". Nothing is said where a base doesn't sell it.
- **A map shows only how it starts:** no reinforcement groups and no joiners, friend or foe, and none of the notes or
  weapon sources that give them away (a foe that arrives later, "arrives with Group 3"). Units placed on the map,
  forced deployments and objects stay.
- **A map under the block is the map and nothing the game doesn't show at the start** (the user's calls, 2026-11-26, `atStart`): no
  foe's behavior (who it goes for, where it heads, a looter's badge and targets, "X can raze it", the tapped unit's path), no reward a
  chapter's end, a win or a boss's fall gives ("Clearing it adds Roy", Three Houses' battalions, the GBA games' end gifts), no loss
  condition naming someone still to come (Radiant Dawn's "after arriving"), no map change an arrival makes, no pot's effect (its kind
  only) and no boulder's path. Taps still preview a door, a vein or a wall; chests', villages' and talks' notes stay. A note keeps
  who a unit is and what it holds, clause by clause, so a talk riding on an arrival's sentence stays. A recruit's talk stays whole,
  even naming someone still to come (Genealogy's Altena, "once Travant is defeated after Leif's talk": the user's call, 2026-11-26,
  recruit notes are the exception).
- **A DLC side story is off until its switch is ticked** (the user's call, 2026-11-26: any paid DLC is off by default, what's free on):
  Engage's Expansion Pass (Fell Xenologue and the Divine Paralogues: "Show the Expansion Pass") and Three Houses' Cindered Shadows, one
  switch per game for the weapon page, the map page and the battalions (`src/logic/sideStories.ts`, a map set's `sideStory.also` for
  maps outside the side story's own route). Shown,
  each opens as the game opens it, all at once: Fell Xenologue with the Somniel's Ancient Well once Chapter 6 is cleared, Cindered
  Shadows from the main menu's Side Story at any time (its own save). Nothing it gives counts toward the bar's new weapons. Free DLC is
  counted always, whatever is tied to buying the pass goes behind its switch (the user's call, 2026-12-14): Engage's Order of Heroes
  set and the update's bonus count, while the pass's purchase bonuses, its classes' items (the Mage Cannoneer's blasts and Mage Cannon,
  the Enchanter's Mystic Satchel and its Surges), its emblems' engage weapons and engravings and Fell Xenologue's clear reward wait
  for "Show the Expansion Pass".
- **Under the block the map page's route buttons follow the bar** (the user's calls, 2026-11-26): only the route the bar is on,
  moving with each Proceed; Three Houses' the Prologue alone before a house is picked, then the house (named by the house until
  Chapter 12, then by its route; the Black Eagles' choice only at the split). "Proceed" counts what a side map brings too (a side map
  counts from the chapter that opens it), and Fates' weapon page offers no category with nothing in it yet.
- **Side maps** (trial maps and the like) open once the story is cleared: with its last chapter. Echoes' Act 6 opens with the Final
  Battle, the amiibo dungeons with Act 3, every other map outside its story with the first story battle after it. Its Acts 3 and 4
  run both armies at once; the list puts Alm's battles first where the game allows it: in Act 4, Alm reaching the Dragon's Maw before
  Duma Tower is cleared springs its trap and shuts his road on, so Celica's Act 4 comes between (`data-raw/fe15/README.md`).
- **A game with no chapter order yet** is held back under the block, not shown in full. Turn the block off to see it.
- **A game whose story splits (Fates) asks which route you're on** when the shared chapters run out (the user's pattern, 2026-11-26: the
  route's first chapter, then the route, "Proceed to Chapter 6: Birthright", in both apps); the route can be changed in the bar. Only that route's chapters, paralogues and
  weapons are ever shown, and the route select on the weapon page goes away.
- **A split the game asks as a question is asked in its own words** (New Mystery's prologue, the patch's MS203_ED2 and the rest), its
  buttons the chapter and then the answer ("Proceed to Prologue IV: answered Yes"), never naming who joins; the same in both apps (the
  look-over, 2026-11-26).
- **A story can split more than once** (The Binding Blade: 10A or 10B after Chapter 9, Ilia or Sacae after 16x; The Blazing Blade:
  Lyn's story, then Eliwood's or Hector's, each split at Lloyd or Linus and at Kenneth or Jerme). Each split is
  asked when it's reached ("Proceed to Chapter 10A"), the bar keeps one route select per split passed, and changing an earlier
  choice drops the later ones. Without the block, the map page lists every route's chapters in turn.
- **Chapters the game opens only on conditions** (the gaiden chapters, a route's chapters) say when in the map's notes, read
  from the end scripts' checks ("Opens if Chapter 12 is cleared within 20 turns with Elffin alive"). An optional map's unlock
  condition (every game's gaiden and x chapters, paralogues and side maps) stands at the top of its info, apart from its other notes
  (the user's call, 2026-12-05; `opensNotes`: its "Opens ..." note, the picked difficulty's too, Three Houses' "Can be fought in the
  months of ..." and "Needs ...", or its `opens` where the notes don't say it: Fates' paralogues from their chapter records, Engage's
  from their world map spots).
- **Fates' buildings open by chapter, not by one flat list.** A level opens once its chapter is *completed*, so on the next
  chapter: the Armouries and the Rod / Staff Stores at Chapters 6, 13 and 20; the Smithy at 8, 14 and 20 (the game's own
  `castle_building.bin`). Until the Smithy is up the weapon page says nothing about forging; level 1 forges to +2, level 2 to
  +4, level 3 to +7, and the forge table and level picker stop there. Shops stock what Serenes' tables give for the
  level they're on (unlimited, or a quantity: "limited" tag), and a weapon is listed from the first level that stocks it.
- **My Castle's rank rewards and amiibo items are static collectibles**, like Tarvos: listed from the chapter after Chapter 6
  (the castle opens), any number of times. Allies' gifts and the Lottery Shop's prizes open by chapter (below). The story's
  gifts come with a chapter (Yato's forms: Fire Emblem Wiki). DLC maps and their rewards open after Chapter 6 (the Dragon's
  Gate), paralogues by chapter.
- **A paralogue opens as its chapter record says** (the look-over, 2026-11-26: GameData.bin's CID_X001-X022, read by
  `build-fates-joins.py`; the program's check at 0x3d2e6c): once the chapter the record names is cleared on the route (Chapter 7 for
  every one, Birthright 15 for Midori's) and, for a child's, once the fixed parent it names has joined your army for good (the other
  parent is whoever you marry), at the next My Castle visit after the later of the two. Soleil follows her father Laslow (joins in
  Conquest 12, so Chapter 13), Shigure his mother Azura (Conquest 9, so 10), and Mozu's and Kana's open after Chapter 7, so from 8.
  A chapter whose script skips My Castle (`ev::ChapterSetSkipChapterSaveCastle`: Revelation 16, every route's 27) opens nothing
  before the next, so Shiro's and Mitama's, and Revelation 16's challenge, come from 18. Joins are read from the game's chapter files
  (scripts that hand a unit over, Support groups, the Player groups) and checked against Serenes Forest's recruitment pages in a test;
  Jakob joins in 6 or only after 15 depending on Corrin's gender, so his son Dwyer's waits for the later date.
- **Fates' weapon page leaves three things off until a switch is ticked:** "Show visit & battle rewards" (a weapon whose only
  source is a My Castle Battle Points or Visit Points reward; one with any other way to get it, allies' gifts and the Lottery Shop included, is
  listed normally, and its reward lines only appear once the switch is ticked),
  "Show DLC items" (DLC weapons and what only the DLC maps carry), and, as ever, foe-only ones ("Hide foe-only" is a hide
  switch). The new-weapon count in the bar counts only what the list shows by default.
- **Your own units' starting gear is yours from the chapter they appear in** (Fates): Chapter 1's Bronze Sword, Gunter's lance and
  Felicia's / Jakob's dagger and Heal from Chapter 2. It comes from each chapter's Player groups where a unit first turns up, and from
  what a recruit brings in the chapter they join (a Support group, a green unit handed over, a foe a talk recruits: Keaton's
  Beastrune in Conquest 14). Later Player groups list units with preset gear the game never hands over (Azura's Bronze Lance in
  Birthright 6, Benny's Blessed Lance in Conquest 21): that doesn't count (`kit` on the map), Corrin's included (the second audit,
  2026-12-13). A recruit with nothing in their slots still joins (Kagero at the end of Revelation 11), so a later Player group's
  preset isn't theirs either. What the scripts hand over is read from them (`gifts`, the handler's kind saying when): Chapter 2's
  Ganglari in its opening, Chapter 5's Yato and Dragonstone at its end (so the Yato is Corrin's from Chapter 6 on every route,
  Revelation too), the Yato's forms, the paralogues' and DLC maps' rewards with what they wait on.
- **No filler lines for "not available":** where a shop doesn't stock something, the page says nothing at all, so a blank can't
  hint at what comes later.
- **Allies' gifts open by their gate:** the item table puts each gift (the joke, Raider and named weapons, the Harp Yumi,
  Berserker's Axe) in Hoshido's pool, Nohr's, or both, with a gate. Birthright's allies give from Hoshido's pool, Conquest's from
  Nohr's, Revelation's from both (a coin flip per gift); who the ally is doesn't matter. A gift is listed from the castle visit
  after the first story chapter whose progress number reaches its gate (gate 0 from Chapter 7, 13 from 14, 21 from 19), and says
  "Given by allies in My Castle". Decoded in the program and checked live (`data-raw/fates/README.md`). Birthdays give from the
  same pools and aren't listed separately.
- **The Lottery Shop's prizes say the levels that give them, not the odds:** each prize is in one lottery, Dawn (Birthright and
  Revelation) or Dusk (Conquest and Revelation), with a rank; a rank comes up at some levels only (rank 1 at levels 1 and 2,
  ranks 2 and 3 at any level, 4 at 2 and 3, 5 at 3). A prize is listed from the chapter after the first level that gives it
  opens (levels open after Chapters 7, 13 and 19), and under the spoiler block only the levels open by then are named.
- **Generated data carries the chapters:** `shopAt` / `bargainAt` / `forgeAt` (map ids behind the shop text), `baseAt`
  (base conversations: script handler kind 14) and `giftAt` (a script's gift outside chests and villages, or a quiet
  handover in a chapter's `Opening` or at its end; a handler another one calls is read through its caller, at the caller's
  time). Every id must be a chapter of the story (tested in
  `src/logic/__tests__/spoiler.test.ts`).

## Build and offline

- **Each game is its own file** (`src/games/<id>.ts`, loaded by `load()` in `src/games/index.ts` when the game is first
  picked), so the app's main file stays small and a change to one game doesn't re-download the others. Shared screens must
  not import a game's data directly; pass it in.
- **Every file is precached** so each game works offline without being opened first. The PWA plugin's per-file limit is
  4 MiB (`vite.config.ts`); a game's file passing it means splitting that game further. `scripts/check-precache.mjs` runs
  after the build and fails if a script or stylesheet is missing from the offline list.
- **Updates come only from the user's tap** (the user's call): the header's "Check for updates" looks for a new version, and a found
  one waits until a second tap on "Update now" switches to it and reloads (`src/components/UpdateButton.tsx`, the PWA plugin's
  `registerType: 'prompt'`). "Update now" waits five seconds for that tap, then goes back to "Check for updates" (the user's call,
  2026-11-26). The app never checks, offers or reloads on its own, so a stray tap or a deploy never changes the page under you. The
  Roster works the same way.
- **A deploy that fails is urgent:** GitHub Pages stays on the last good build (the Tower maps were missing for days).

## Look and layout

- **Icons are the app's own 10×10 pixel sprites** (NES Zelda look) in `src/icons/sprites.ts`, never emoji.
  Each should look like the thing, be distinct from the others, and not be overdone. The legend uses the
  same icons as the map.
- **Each game has a backdrop, the same in both apps** (the user's call, 2026-11-26): art behind every page, one per game and per route,
  drawn in code (nothing from the games), `src/components/Backdrop.tsx` and `RouteBackground.tsx` word for word the same in the Roster
  and the Armory (a change to one goes to both). Fates' is its chapter splash colours and flowers by route; every other game has its
  slot, the plain page until its art is made. A game's route change fades in a second, and so does a change of game.
- **Every box has an opaque background, as the Roster's cards do** (`bg-neutral-900`; the user's call, 2026-12-09): a panel with only a
  border let the game's backdrop show through its text.
- **Everything fits a phone screen.** Tapping a weapon scrolls to its datasheet. A select is never wider than the screen (the game
  picker's longest option made the whole page scroll sideways): `src/index.css`.
- **Wording works for every game** ("Lord's start", not "Corrin's start").
- **The two apps match** (the user's calls, 2026-11-26, the look-over of both): the Roster's accent colors (violet for what's picked or
  on, emerald for the spoiler block), "Spoiler block: on" / "off", the same game names, the same update button, and each calls the
  other "the Roster" and "the Armory". The apps' own prose is American English (color, gray, armored, traveling; game terms as the
  game spells them: Fates' own "Defense Tonic"); a weapon's range has a hyphen in every game ("1-2", `src/logic/rangeText.ts`); "vs."
  with its period; each game's avatar goes by its default name (Corrin, Robin, Kris), never "Avatar"; the triangle tab names no weapon
  or unit (a weapon's datasheet marks its magic and effectiveness). Game by game (the look-over's marks): Fates' routes in the Roster's
  colours (sage green, lavender, gold), "amiibo" as Nintendo writes it; Genealogy's First and Second generation, its Charm and its Final
  Chapter (the game's 終章, never the patch's Endgame); Engage's Emblems by name alone ("Rapier (Marth)", "Edelgard, Dimitri and
  Claude"); Three Houses' ranks by skill ("Sword D"); Radiant Dawn's supports between any two units but the Black Knight and Lehran,
  its chapters in full on the bars ("Part 1, Chapter 3"; lists keep "Part 1 Ch.3") and its Endgame's five parts numbered in both
  ("Endgame (1)" to "(5)", titled "Rebirth (1)" to "(5)" as the game does).
- **The map page has a colorblind-friendly switch** (the user's call, 2026-11-26), beside "Info beside the map", remembered on the
  device and off by default, so the watched maps keep their look. When it's on, nothing is told apart by colour alone, and the colours
  are Okabe and Ito's, which stay apart for red-green and blue-yellow colour blindness alike (`COLOUR_BLIND` in `src/icons/sprites.ts`,
  `ColourBlindContext`):
  - each army's markers have a shape or an edge of their own: foes are vermillion dots, green units bluish-green diamonds and figures
    edged in white, partner and neutral units yellow triangles, units joining you sky blue, and arrivals are hollow in orange;
  - the lord's start has all four corners marked, and a forced unit's tile the other two;
  - every outline has dashes of its own over a dark line, and the red rooms are hatched;
  - the legend and the tile panel follow the switch.
  A test checks that every pair of armies stays apart under simulated protanopia, deuteranopia and tritanopia
  (`colourBlind.test.tsx`). Terrain needs nothing: its textures and icons already tell it apart.

## Process

- **Build the base from the data first; the user then checks in-game.** Their corrections become rules here.
- **In a review, whatever needs the user's in-game check is noted to them and set aside;** what data dives and careful checks of
  the files and code can settle is done first. A map the user has no save for is opened for them by a chapter jump (the user's
  ask, 2026-11-26): Path of Radiance's restored debug title (`data-raw/fe9/README.md`), Radiant Dawn's `scripts/fe10_jump.py` (a
  copy of the extracted disc whose New Game opens the chapter with its developer roster), written into a copy, never as cheats
  (RetroAchievements); a copy shares the game's save file, so the user's save is backed up first and nothing is saved in it.
  Awakening's in Citra: a mod (`%APPDATA%\Citra\load\mods\00040000000A0500\romfs`) with the chapter's files from the cartridge
  (`data/`, `m/E/`, `map/`, `scripts/`, named by its key: `X014`) under the next story chapter's key on the user's save (`005`),
  so that chapter loads it (its heights stay the story chapter's); removed once the user has looked (Paralogue 14, 2026-11-26).
  Three Houses' in Eden, as for its photos: the auxiliary battle Battle in the Mountains pointed at the stage (its scenario record's
  map byte, +32 of record 62), which the user deploys again from the autosave before it (Silver Snow 26 and Crimson Flower 37,
  2026-11-26); since 2026-11-27 through a mod (`%APPDATA%\eden\load\010055D009F78000\ArmoryMapCheck`) holding the update's own scenario
  table (`patch4/nx/data/fixed_scenario.bin`, file 22, which the update's patch index already puts in) with that byte changed, read at
  boot, as the debugger connection left the game at 3-4 FPS; removed once the user has looked.
  Engage's in Eden without the debugger (its traffic left the game at 6 FPS): a mod (`%APPDATA%\eden\load\0100A6301214E000\
  ArmoryMapCheck`) with the game's chapter table (`fe_assets_gamedata/chapter.xml.bundle`, repacked as the game packs it) giving every
  chapter whose world map spot holds encounters the target's map, scripts and units, so whichever encounter the user enters loads it
  (the game reads the table at boot: the user restarts for each map); a map with no encounter layout of its own its field and terrain
  with another's layout (Fell Xenologue 6 with Budding Talent's, the Tempest Trials with Fell Xenologue 1's), and a Tempest Trial map
  its own battle script as the encounter's, whose MapDispos takes its islands and bridges away (2026-11-27); removed once the user has
  looked.
- **Check counts against outside sources in the tests** (enemy totals per map, wiki or fireemblemwod.com),
  with every exception explained.
- **Back each rule with a test where it can be checked** (e.g. no pillar icon on a tile no one can enter;
  only grinding maps spawn at random).
- **Before calling a map done, look at it in the browser.**
- **A game whose maps the user has marked good in the review is watched** (the user's call, 2026-11-26, in place of the freeze of
  2026-11-23: the point is that approved maps don't change unnoticed, so the user needn't recheck older maps each time; tiles,
  textures and icons are shared by many maps and games). `node scripts/frozen-maps.mjs freeze <game>` takes each map's fingerprint
  (`src/logic/__tests__/frozenMaps.json`: the map page's own drawing, every icon inline) and its approved picture
  (`data-raw/frozen-maps/<game>/baseline`, not committed); the test fails when a watched map's drawing changes, and `node
  scripts/frozen-maps.mjs check <game>` shows which maps look different (the changed pixels marked). A watched game's maps change
  freely for its own notes (the baselines taken again after). **A change that also redraws other games' maps is listed (which games,
  which maps) and asked about before it's kept**: some changes should spread, the shared tiles that should read the same everywhere
  (shops, supplies and the like); others shouldn't, as a change to a basic tile (a plain, a floor, a wall) spills over many maps and
  can break them, so those stay scoped to their game. A fingerprint that changed while nothing looks different is taken again.
  Watched so far: Genealogy of the Holy War (2026-11-23), Shadow Dragon and the Blade of Light (2026-11-23), Gaiden (2026-11-23),
  Mystery of the Emblem (2026-11-23), Thracia 776 (2026-11-23), The Binding Blade (2026-11-23),
  The Blazing Blade (2026-11-23), The Sacred Stones (2026-11-23), Path of Radiance (2026-11-23), Shadow Dragon (2026-11-24), New Mystery of the Emblem (2026-11-24); Awakening for now (2026-11-24, the user: frozen
  until the final pass, its DLC maps' villages waiting for the user to load them in the game); Radiant Dawn (2026-11-24, the
  user: frozen until the final pass, as Part 3 Ch.1 and Ch.7 waited for the user to load them in the game, which they did through
  a chapter jump on 2026-11-26; every map the user can't settle without the game is listed for that pass, `data-raw/final-pass.md`); Fates for now (2026-11-24, the user: its last notes
  done; a note the user left unchanged or marked 'Check' waits for the final pass, `data-raw/final-pass.md`); Echoes
  (2026-11-26, every map marked good); Three Houses and Engage (2026-12-25, the user: every game watched, so a fix for one never
  changes another by accident).
- **Games are finished one at a time** (the user's call, 2026-11-23): a fix made for the game being worked on is scoped to that game by
  default (a flag its builder sets, as `wideBridges`; the GBA games' in `gba_maps.VIEW_RULES`), and another game takes it up when its
  own review reaches it, or at once where the user agrees it should spread (a shared tile, above).
- **Commit and push each finished step.** End commit messages with the co-author line.
