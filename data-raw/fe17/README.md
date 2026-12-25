# Fire Emblem Engage (FE17) game files

Read from the user's own dumps in `Documents\FE Games\Switch dumps\NSP` (nxdumptool, from their console, keys in `~/.switch`): the
digital base game (`[0100A6301214E000][v0][BASE]`) and the 2.0.0 update (`[0100A6301214E800][v327680][UPD]`). The Expansion Pass's
content (the Divine Paralogues, Fell Xenologue, its emblems and items) is in the update itself; the two DLC packages
(`[0100A6301214F001]`, `[0100A6301214F002]`) are only its licences. `scripts/fe17_extract.py` copies what the Armory reads into
`data-raw/fe17/romfs/` (git-ignored, never committed). Only data built from them is in the repo.

Field names are the game's own: every data table names its fields, and the program's metadata names its types, enums and methods.

## Containers

- **The update's RomFS** is a patch (BKTR) over the base game's, read together by `scripts/switch_nsp.py` (as Three Houses').
- **Asset bundles** (`scripts/unity_bundle.py`): Engage is a Unity 2020.3.18 game whose data sits in Addressables bundles under
  `Data/StreamingAssets/aa/Switch/`, one asset each. A bundle is UnityFS (format 7): its blocks info and blocks LZ4/LZ4HC-compressed;
  inside, a serialized file (version 22) whose objects are read through the type trees it carries (the strings type trees share are
  Unity's own list, `COMMON`). Each asset is a TextAsset (`m_Script`: the data) or, for the terrain grids, a MonoBehaviour.
- **Data tables** (`fe_assets_gamedata/<name>.xml.bundle` -> `romfs/gamedata/<name>.xml`, `fe17_data.book`): XML books, each sheets of
  a header (`<Param Name="日本語" Ident="Field" Type="..."/>`) and rows of the same fields. Paths in the bundles end `Patch3/...`: the
  update's last version of each. `gamedata/dispos/<map>.xml` is each battle's units.
- **Terrain grids** (`fe_assets_gamedata/terrains/mapterrain_<map>.bundle` -> `romfs/terrains/*.json`): a MapTerrain object: `m_X`,
  `m_Z`, `m_Width`, `m_Height` (the map's window) and `m_Terrains`, 32 x 32 terrain ids (`TID_平地`...) by z * 32 + x, z counting up
  from the bottom row; `m_Layers` (`App.MapTerrain.LayerData`: X, Y, W, H, Group, Attr), what stands over the grid at the start:
  doors, rickety walls, junk, fences and roofs, a group's opening together (Chapter 15's doors and the roofs of their rooms); and
  `m_Overlaps` (X, Y, Attr), what lies over single tiles at the start: Dragon Vein fog, water, stone pillars, flames and frost, and
  miasma.
- **Scripts** (`fe_assets_scripts/<name>.txt.bundle` -> `romfs/scripts/*.lua`): each battle's Lua source, run by MoonSharp (the
  program's `MoonSharpAD.dll`): Lua 5.2 with doubles for numbers, `!=` for `~=`, Japanese names, bit32. Its parser lets an `if`
  stand where `elseif` goes after a block a `return` ended (g001's and g004's `ボスのPIDを取得` rely on it). `scripts/fe17_lua.py` runs
  them.
- **Text** (`fe_assets_message/us/usen/<name>.bytes.bundle` -> `romfs/message/*.msbt`): MSBT (UTF-16): LBL1 labels (`MIID_IronSword`)
  and TXT2 strings; control tags are 0x0E (u16 group, type, size, params) and 0x0F (closing). The data tables name text by label.
- **The program** is IL2CPP: its code the update's `main` NSO (`romfs/main.bin`, decompressed and relocated, loaded at 0), its names
  `Data/Managed/Metadata/global-metadata.dat` (version 27). `scripts/il2cpp.py` reads the metadata (types, methods, fields, enum
  constants) and finds each method's code through its assembly's code generation module (a record starting with a pointer to the
  module's name, `Assembly-CSharp.dll`, then its method count and pointer table, indexed by each method's token row less one).

## Tables

- **Chapters** (`chapter.xml`, sheet チャプター, 92 rows): `Cid` (`CID_M001`), `Dispos`/`Terrain`/`Field` (a `*` means the chapter's
  own name), `NextChapter`, `GmapSpot...` (its place on the world map: `GmapSpotOpenCondition` the chapter that opens it), `Reward`,
  `HoldLevel`, `Flag` (`App.ChapterData.Flags`: 1 Sally, 2 CanBack, 4 Sight (fog: the map's `vision` 3, every class's `Base.Sight`
  in `job.xml` but a Thief's 5; Chapters 6, 13 and 20, lit from the start by each tile `terrain.xml`'s `Sight` gives, 3 round a lit
  beacon 篝火 or 篝火常, a candelabra 燭台 and a lit building 建物灯 / 建造物灯, the map's `lights`; a beacon put out, 篝火消, sees
  nothing until a unit beside it lights it, its `Command` 1 the Light command, `MID_MENU_TORCH_ON`, and its `ChangeTid` the lit one,
  a torch change; the lit one's `Command` 2 puts it out, with no menu command of the player's, only the history's
  `MID_MAP_HIS_Torch_Off`), 8 Kizuna, 16 Hub, 32 Gmap, 64 Continue, 128 Serious,
  256 Casual, 512 Challenge, 1024 Relay, 2048 Versus, 4096 TestMap, 8192 Opposition, 16384 HighRankItem, 32768 CanSlope),
  `RecommendedLevel`. M000 is the Prologue, M001-M026 Chapters 1-26 (`MCID_M026_PREFIX` 'Chapter 26', the last), S001-S015 the
  paralogues ('Paralogue'), G001-G006 the Divine Paralogues (DLC, 'Divine Paralogue'), E001-E006 Fell Xenologue (DLC, 'Fell Xenologue
  1'...), C001-C006 (and C000) the Tempest Trials (`MID_CHALLENGE_*`; sheet やり込み lists each trial's stages, opening with Chapter 11
  or 13), N001-N006 the Relay Trials' maps (`MID_RELAY_*`; a Tempest Trial's fourth stage is fought on one), V001-V002 the versus maps.
  Names: `MCID_<cid>_PREFIX` ('Chapter 4'), `MCID_<cid>` ('A Land in Bloom'), `MCID_<cid>_PLACE`.
- **Units** (`dispos/<map>.xml`): rows in groups (a row naming `Group` starts one: Player, Enemy, Ally, then the script's own:
  `Event1`, `Reinforcement0`...). `Pid` (person), `Force` (0 yours, 1 foe, 2 green), `Flag` (`App.DisposData.Flags`: 1 Normal, 2 Hard,
  4 Maddening (`Lunatic`), 8 Create, 16 Leader (the boss), 32 NotMove, 64 Edge, 128 Pos (a deployment tile), 256 Must (forced), 512
  Fix (on its tile), 1024 Guest), `DisposX`/`DisposY` its tile (x across, y up from the bottom row, 0-based), `AppearX`/`AppearY`
  where it walks in from, `LevelN`/`LevelH`/`LevelL`, `Jid` (class; empty: the person's), `Item1.Iid`..`Item6.Iid` with
  `ItemN.Drop`, `Sid`, `Gid` (an emblem it's bound to), `HpStockCount` (revival stones), `AI_*`.
- **Items** (`item.xml`, sheet アイテム, 661 rows): `Iid`, `Name`/`Help` (text labels), `Kind` (`App.ItemData.Kinds`: 1 Sword,
  2 Lance, 3 Axe, 4 Bow, 5 Dagger, 6 Magic, 7 Rod, 8 Fist (Arts), 9 Special, 10 Tool...), `UseType`, `WeaponAttr` (1 Fire, 2 Thunder,
  3 Wind, 4 Ice, 5 Light, 6 Dark), `Endurance` (uses; 255 none), `Power`, `Weight`, `RangeI`/`RangeO`, `Hit`, `Critical`, `Avoid`,
  `Secure` (dodge), `Enhance.*`, `Price`, `WeaponLevel` (E-S), `Flag` (`App.ItemData.Flags`: 1 Rarity, 2 NotTrade, 4 CanUse, 8
  OnlyChapter, 16 OnlyEnemy, 32 OnlyMale, 64 OnlyFemale, 128 Engage, 256 IgnoreWeaponLevel, 512 Unpublic, 65536 ReverseAttribute (the
  magic weapons that hit Res), 524288 RangeTarget...), `EquipSids` (skills the weapon carries: effectiveness `SID_鎧特効`, brave
  `SID_２回行動`, smash `SID_スマッシュ`...), `HighRankItem`. Other sheets: 錬成 (refining), 進化 (evolving), 武器レベル (weapon
  levels), 相性 (the triangle), 報酬 (reward pools).
- **Shops** (`shop.xml`): 武器屋 (armory), 道具屋 (item shop), 蚤の市 (flea market), アクセサリー屋: rows naming a `Condition`
  (`M004`, `M011,CC_マージカノン`) start a block of stock: `Iid` and `Stock` (-1 unlimited). The stock adds up (a later list never
  repeats an earlier one's items; `App.WeaponShopData` keeps a key per list added), so each list is a line from the chapter after its
  condition's, never before its shop opens (hubarea.xml: Chapter 4 cleared), held for the rest of the story as a town shop's: limited
  where a list gives a stock, until a list with none. The lists that wait on the Mage Cannoneer and Enchanter classes are the Expansion
  Pass's.
- **The Somniel's gifts** (`build-fe17-maps.py`'s `somniel_sources`): donating at the Bulletin Board (`hubinvestment.xml`: 国データ, each
  nation's chapter and level table; レベル情報, each level's cost and `BonusItem`; ボーナスアイテム, the item), from the chapter after the
  later of the nation's chapter and the board's (Chapter 3); the Ancient Well's Transform Items (`App.WellSequence.CalcItemExchange`:
  five tiers, the tier by the worth of what's thrown in, `params.xml` 井戸期待度N必要価値 1,000, 5,000, 10,000 and 20,000; each tier's
  list 報酬 アイテム交換_期待度N goes through `App.RewardData.CalcRewards`: the list shuffled, every row rolling its own chance,
  `GetPercent` = `Ratio` + `Factor` x (level - 1) held between `Min` and `Max`, and if none comes up the list is rolled again up to 8
  times, then the likeliest given; `やり込み報酬最小`/`最大`, 1 and 900, bound the count), from the chapter after the well opens
  (Chapter 6); the reward pools taken at the Somniel (報酬): `Patch0特典` the free Update Bonus 1, `DLC購入特典0` and `1` the Expansion
  Pass's purchase bonuses, `邪竜の章クリア` Fell Xenologue's clear reward. The Order of Heroes Item Set (Fólkvangr, Fensalir, Nóatún) is
  free DLC the files here don't hold: Fire Emblem Wiki's, from the Somniel's first chapter.

## Mechanics read in the program

- **Hit** (`App.BattleMath`): `_IsProbabilityHit` draws one number 0-9999 (`App.Random.Game`) and hits when it's below
  `GetHitRatio10000(hit)`: hit x 100 below 51 and at 100, else hit x 100 + (40/3) x hit x sin((0.02 x hit - 1) x 180 deg) in single
  precision, truncated (`0x1e8d200`). Fates' hybrid: the same at every displayed hit 0-100 as the app's `hybrid-fates`.
- **Script events** (`App.ScriptMap.EventEntry*`): each makes an inspector (`App.TurnInspector`...) holding the function, the
  arguments and a condition. `App.MapInspector.IsCondition`: none, true; a boolean, itself; a function, its result; a string, a
  variable's name: the event runs while that variable doesn't hold the done value.
- **Script events, played** (`scripts/fe17_events.py`): the program places a battle's `Player`, `Enemy` and `Ally` groups itself
  (its own string literals; the skirmishes' `Player0` and `Mob00`), calls the script's `MapDispos` hook, `Startup` (the events
  registered) and `MapOpening`. Turn events (`EventEntryTurn`, `...TurnAfter`, `...TurnEnd`: function, first turn, last turn, the
  phase's army, condition, the function's arguments; -1 any turn) run at their phase on their turns while their condition holds.
  Coordinates are the units' and terrain's own (x across, z up from the bottom row, 0-based); a village is visited from the tile in
  front of its door (`TID_民家入口`, the house's own tiles impassable). A placement's `AppearX`/`AppearY` of 0, 0 (most rows) means
  it appears on its tile; anything else is where it walks in from. `UnitTransfer` moves a unit to another army (Chapter 2's opening
  sends Lumera to the foes).
- **When each group comes** (`build-fe17-maps.py`'s `arrivals`): the turns are played to 40 with nothing else happening, which gives
  each group every turn it comes on ("Every third turn from 13", "Turns 6, 12 and 13"; a step seen three times that reaches turn 40
  goes on). Then each of the chapter's events is brought about on its own (`Battle.happen`: the unit that sets it off, the one it
  acts on, a defeated unit leaving the map, then your units' end-of-action events), and so is each unit's AI starting
  (`AiGetActive`), each set of like events at once (Chapter 22's eleven emblem talks), a unit standing where a condition reads its
  tile (the tiles where it holds: Chapter 9's forts, Chapter 22's rings), and tiles emptied or held where a condition reads who stands
  on them (Chapter 11's escape tiles): what that places at once comes "when" it happens, what the turns then place comes so many phases
  after it (the same cause brought about five turns later moves it as far; four, on a turn picked as odd or even: Fell Xenologue 3),
  or on its own turns "once" it has happened, and what it keeps from coming is "until" it happens. An area its time names, whether it
  brings the group in or stops it, is outlined on the map (Soren's Divine Paralogue: the area that stops its waves). An event whose condition reads only
  the script's own variables, the difficulty and the turn, and doesn't hold, can't happen then.
- **Terrain** (`terrain.xml`): Def, Avoid and healing per tile, with army-specific Def and Avoid (`PlayerDefense`...: miasma, -20 for
  your units and +20 for foes), `MoveFirst` (Mov at the start of a move: frost +2, quicksand -3), `Hp_N/H/L` and `Destroyer`
  (`App.TerrainData.Destroyers`: 2, foes only) for what can be broken, `Flag` (`App.TerrainData.Flags`: 1 Door, 1024 Roof, 16384
  FlyEnable...). Healing is HP, not a share (`App.MapSequenceTurnBeginEffect.ProcTerrainHeal`: the tile's and its overlap's `Heal`
  added, handed to `App.Unit.PlaySetHeal`; damage the same, from a negative `Heal`), and a flier is healed or hurt only on a tile
  flagged FlyEnable (`App.TerrainData.IsFlyEnable`). An overlap's numbers add to its tile's (`App.BattleDetail.CalcAvoid`: the
  terrain's Avoid, then the overlap's), and its move cost adds to the tile's (`App.TerrainCostData.GetCost`: `MoveCost` on foot and
  horseback, `FlyCost` for fliers and dragons).
- **Map changes the scripts make** (`TerrainSet` after the opening): the tiles one moment sets are a change, timed as a group is
  (Chapter 16's tide every other turn, Chapter 22's ring pedestals as each set of emblems appears, Chapter 26 once Sombron falls,
  the Lonely Heir's sky castle once its switches are held); one that puts tiles back as they started is said with the change it
  undoes. A razed village's house turns to ruins, both buildings no unit enters, so it's no change on the map.
- **Doors and breakables**: each layer group is a change, previewed as the tiles under it. A door (Flag Door) is attacked down by its
  HP, or a Thief opens it with the Door command (the class's `SID_鍵開け`; the game's tutorial: "A thief can use the Door command to
  unlock a door instead of destroying it"); rickety walls, junk and fences are attacked down; Paralogue 5's wall only foes break.
  A roof (Flag Roof, impassable) closes its room until its group's door opens.
- **Weapon skills** (`skill.xml`): a weapon's effects are the skills it carries. An effectiveness skill names its target by
  `Efficacy` (2 cavalry, 4 armour, 8 flying, 16 dragon, 64 corrupted) and its multiplier by `EfficacyValue` (3); others are actions
  (`ActNames`, `ActOperations`, `ActValues`: 行動回数 x 2 strikes twice, 吹き飛ばし Smash, 手番回数 = min(手番回数, 1) no follow-up,
  ユニット攻撃力 = (力+魔力)/2 the Arts' attack...). `build-fe17-items.py`'s `skill_rules` words every action a weapon's skills take,
  following `SyncSids` and `GiveSids` (a status the hit gives: freeze, silence, break, poison, at 50% when the skill rolls `Stand` 1, its
  user starting the fight, and always during Let Fly), `Stand` 1 as "when its user starts the fight", `Flag` 4194304 (ForceLateOrder)
  as striking last, Tiki's breaths per unit type, Let Fly's never-miss and no-crit; Hit 255 with a never-miss skill (`SID_必中`) has
  no number. Who may wield a weapon is its `EquipCondition` (a person: Alear's Libération and Wille Glanz, Veyle, Nel and Rafal's
  Obscurité; a class skill: the Fell Child's `SID_竜石装備`, the Mage Cannoneer's `SID_弾丸装備`), `Flag` 2048 (InvertInteract) turns the
  triangle round, `Flag` 4 (CanUse) on the sweets lets them be eaten, and `Flag` 1 (Rarity) marks a weapon no shop buys. A staff's
  effect is its `UseType` with its `Power` and `Distance` (`RangeTarget` an area), its EXP `RodExp`; an interference staff hits at
  calculator.xml's 妨害杖命中値計算 (Mag + Dex + the staff's Hit) against 妨害杖回避値計算 ((Res x 3 + Lck) / 2 + the terrain's Avo).
  A weapon's or item's Surge (the Enchanter's Weapon or Item Surge, the Expansion Pass's) is its `AddHelp` where `AddTarget` is 3, shown
  with the pass.
- **Items** (`build-fe17-items.py`'s `write_items`, `src/data/fe17/fe17Items.ts`): the non-weapon items by `UseType` (2, 19, 22, 30, 31,
  42 consumables; 21 stat boosters; 23, 24, 40, 41 seals; meals, flag 131072, left out), each effect from its skill (`SID_聖水効果`: Res
  7, 1 less each turn), its `Power` (HP restored, a booster's or tonic's stat), or its help text (the Master and Second Seals); the
  Mystic Satchel and Mage Cannon (40, 41) are the Expansion Pass's.
- **Forging** (`item.xml`): 錬成 (refining) gives each weapon (`RID_<item>`: the item's id with IID_ for RID_,
  `App.ItemRefineData.Iid2Rid`) five levels, each with its Mt, Wt, Hit and Crit added in all at that level (`App.UnitItem.GetPower`
  adds the level's row to the item's) and the Iron, Steel, Silver and gold the step to it costs (`App.UnitItem.GetNextRefineData`: the
  next level's row); only the 92 base weapons have one. 進化 (evolving) turns a weapon (`EID_<item>`) into others for Iron, Steel,
  Silver and gold. The smithy opens once Chapter 5 is cleared (hubarea.xml).
- **Looters** (`ai.xml`: each AI routine a list of commands; a placement's `AI_*` slots name the routines and their parameters,
  `pos(x,z)` tiles): `AI_MV_TreasureToEscape` goes for the chest in its first field (command 94), then switches its mind to
  `AI_MI_Escape` and leaves by the tile in its third (96); `AI_MV_VillageToAttack` goes for its village (95), razing it, then switches
  its attack to `AI_AT_Attack`; `AI_MV_Escape` leaves by its tile; `AI_AT_Null` never attacks; `AI_AC_Turn` waits for its turn. A
  script's `AiSetSequence` (slots `AI_ORDER_*`: 0 cause, 1 mind, 2 attack, 3 move) changes them: an event that does is said on the unit
  (Chapter 4's bandit turns to the other village once its own is visited). A village names the raiders on the map at the start.
- **Engage weapons** (`god.xml` sheet 成長表: each emblem's growth table, `EngageItems` for any unit and a column for each unit type,
  `EngageCooperations`... named by the game's `MBSID_` text: Backup, Cavalry, Covert, Armored, Flying, Mystical, Qi Adept, Dragon):
  an emblem's weapons at each bond level, wielded only while engaged (the item's Engage flag), never sold. An emblem is yours from the
  chapter after the battle whose script creates it (`UnitCreateGodUnit`/`GodUnitCreate`: Marth in Chapter 1, Celica with Céline in 4)
  or whose placements bring it with a unit who joins (Roy with Diamant in 8), or whose bond scene does (`m003_kizuna`: Sigurd); a Divine
  Paralogue's after it (`神竜の章_紋章士加入`), Edelgard, Dimitri and Claude's on the Somniel once Chapter 6 is cleared. The bond cap
  (`LevelCap`, 11 for the story's twelve) is the first bond level that's locked, so their bond stops at 10 (`App.GodBond.IsLevelCapNormal`:
  the next level is `LevelCap` and `App.GodUnit.IsUnlockedLevelCap` false; the ring list's `GetToLv` gives 10) until the emblem's
  paralogue lifts it (`紋章士外伝_レベルキャップ開放` sets `G_<name>レベルキャップ解放`: The Hero-King for Marth), and a weapon at or
  past it comes then. An emblem with no unlock variable (`UnlockLevelCapVarName` empty) has no cap (`IsUnlockedLevelCap` is true for it):
  Emblem Alear, whose bond follows its wearer's support with Alear (C 5, B 10, A 20, the Pact Ring's rank 21:
  `App.GodBond.SetLevelFromUnitReliance`, as the game's tutorial says), so its Oligoludia (bond 20) comes with it.
- **Engravings** (`god.xml`: `EngraveWord`, `EngravePower`, `EngraveWeight`, `EngraveHit`, `EngraveCritical`, `EngraveAvoid`,
  `EngraveSecure`): an engraving adds its numbers to the weapon's own Mt, Wt, Hit, Crit, Avoid and Dodge, as its refine level's do
  (`App.UnitItem.GetPower`, `GetWeight`, `GetHit`, `GetCritical`, `GetAvoid`, `GetSecure`: the item's, the refine level's and the
  engraving's added, nothing held). Any weapon takes one but a staff or a Mage Cannoneer's blast (`App.UnitItem.CanEngrave`: the item's
  `m_IsWeapon`, set by `App.ItemData.OnBuild` for kinds 1-6, 8 and 9, and not `IsBullet`, the flag 0x8000000 OnBuild sets for items
  whose `EquipCondition` is the blasts'; `IsDragon` tests 0x4000000). The smithy's menu always offers Engrave beside Refine
  (`App.RefineShopTopMenu.CreateBind`) and lists every emblem of yours with an engraving (`App.RefineShopEngraveGodMenu.CreateBind`), so
  each is there from the chapter its emblem is yours (the house leaders' three come with their one ring, `Change`); it costs Bond
  Fragments, the weapon's price times `params.xml`'s 錬成屋紋章刻印コスト率, 0.1 (`App.ShopCore.GetEngraveCost`).
  `src/data/fe17/fe17Engrave.ts`. The Expansion Pass's emblems (the Divine Paralogues' and the house leaders' ring, which
  `hub_solanelcommon_p0.lua` gives only once `HasContent("E0")`) engrave only with it (`pass`). Each engage weapon is one line naming
  its emblem as the app does: the house leaders' ring by its three, Ephraim never (his rows are Eirika's ring's, his form a `Change`).
- **Generic units**: a name several persons share where one of them is drawn as a generic soldier (an asset ending 兵) or with a
  kind's portrait (`UnitIconID` 700-899 but a boss's `8xxBoss`: the Corrupted's, the Fabrications', the soldiers' and villagers') is a
  kind's, not a person's, so those units go by their class: the Divine Paralogues' Phantom Wyverns and Wolves (their own labels read
  "Fabrication" too), the Corrupted Wyrms, the villagers. Names are compared as shown.
- **Your units' gear** (`own_kits`): each of your units is counted once, in the battle where it's first yours: placed on your side
  as the battle starts or on its first turn (Chapter 1's Alear steps in on turn 1), or joining by a script (`UnitJoin`: its own
  arguments, or the `pid` handed to it; a bond scene's, `m009_kizuna`, for its battle; the Somniel's after Fell Xenologue for that
  battle). It carries its placement's items, or with none its person's (`person.xml` `Items`: Nel's dragonstones). A join after the first
  turn counts from the next chapter. One the Somniel's script has join says so ("who joins at the Somniel once Fell Xenologue is
  cleared"), by the name Fell Xenologue knew it by too where that's another: Fell Xenologue's own persons with its portrait
  (`UnitIconID`: Rafal's 049Il is Nil's, the name he goes by until its last scene, e006 `MID_ED1`). A green unit that never joins (Fell
  Xenologue's Generals, Chapter 12's villagers) gives you nothing. Fell Xenologue's own army (persons of its own, `PID_E00n_...`) and
  the Prologue's Alear stay in their battles.
- **What a unit on the map holds**: a unit the battle creates holds its person's own items (`person.xml` `Items`), then its
  placement's with their drop flags (`App.Unit.CreateFromDispos`: `CreateImpl1` adds the person's, `SetDispos` the placement's through
  `App.DisposData.AddUnitItem`; a skirmish's and a Tempest Trial's foe the same, `App.Unit.CreateEncountEnemy` and
  `CreateChallengeEnemy` through `CreateEncountPost`, which draws a weapon only where these give none): Jade's Steel Axe and
  Vulnerary, Saphir's Brave Axe, Tomahawk and Elixir, the emblems Fell Xenologue 3's and 6's foes summon, the skirmishes' Corrupted
  Wyverns, the Tempest Trials' Phantom Wyrms.
- **Talks** (`talk_recruits`): each `EventEntryTalk` (its function, the talker, its army, the one talked to, its army, ..., its
  condition) is brought about as `Battle.happen` does, with the one talked to on the map and not yet yours (at the start, once the
  turns place it, or once the event that does has happened: Paralogue 1's Jean on turn 1, Paralogue 2's Anna out of a chest); a talk
  whose function has it join (`UnitJoin`) recruits it, and the unit says who can talk to it: Jade (Alear or Diamant), Seadall (Alear;
  the talk binds Emblem Corrin to him, `UnitCreateGodUnit`), Lindon (Alear, Ivy or Hortensia), Saphir (Alear, Diamant or Alcryst),
  Jean and Anna (Alear). It says too where the battle's end has the unit join anyway (`end_joins`: the end played as `end_gifts`
  plays it, its bond scene's `Startup`, `Opening`, `MapOpening`, `MapEnding` and `Ending` on a map holding your army alone, where a
  green unit left on the battlefield isn't, `UnitIsExist` false; then again after the unit's death event: "if she survives", Jade,
  Saphir, Jean and Anna), and where something else of the lord's has it join at once (Anna, when Alear opens her chest; opened by
  anyone else, she stays green).
- **Escapes** (`escape_goals`): an `EventEntryEscape` (its function, the tile, the unit, its condition) whose function sets the
  variable that wins the battle (`勝利`: `App.MapSituation.IsComplete` reads it, `SetComplete` sets it; `敗北` loses it,
  `IsGameOver`) is the map's objective, outlined: Chapter 11's Alear ("Escape"), Chapter 15's Seadall, whose escape
  wins only once he has joined you (its condition holds after his talk; the escape where the chapter starts does nothing, and the doors
  the talk closes shut it). One whose function sets the loss variable names its unit in the loss text instead, its tiles not outlined
  (the user's call): Paralogue 15's "foe escapes" (`MID_RULE_S015_LOSE`) is the Barbarian carrying the Pact Ring (`指輪持ち逃げ`, while
  the ring isn't taken back), a generic unit named by its class and what it alone carries off, else by its tile. No other battle has one.
- **What a battle's start and end give** (`end_gifts`): an `ItemGain` in the opening (Fell Xenologue 6 hands Alear one Libération on
  Normal, another on Hard and Maddening), and the end's: the battle's `MapEnding` and `Ending`, then its bond scene's script
  (`<map>_kizuna`: its `MapOpening`, `MapEnding`, `Ending`; what its talks give, its `Ending` gives if they haven't). Alear's Libération
  is Chapter 2's bond scene's. A condition is read by playing the end again after each death the script registers (`EventEntryDie`):
  an item lost when a unit is defeated is given only if that unit survives (Chapter 12's three villagers each give one); Paralogue 1
  counts the green units left (Surge if any is, Pure Water too if none is defeated).
- **The triangle** (`item.xml` sheet 相性): each weapon kind's bits name the kinds it beats (bit n kind n; 10-19 the same kinds
  reversed): swords beat axes, axes lances, lances swords, Arts bows, knives and tomes.

- **Supports** (`reliance.xml` sheet 支援効果; `App.SupportCalculator`): six types (デフォルト, バランス, 命中, 必殺, 回避, 必殺回避),
  each four rows (levels C, B, A and the ring: `App.RelianceData.Level` 1-4, 4 named APlus, "Ring Rank" in the text) of Hit, Crit,
  Avoid and Dodge. `Range` 1: each ally on a tile beside the unit with a support with it adds its own type's row at the pair's level
  (`App.UnitReliance.TryGetSupportData` takes the partner's person's SupportCategory), summed (`RangeFunction`).

- **Battle formulas** (`calculator.xml` sheet 共通): attack is Str or Mag (by the attack's kind) + weapon Mt x 武器特効 (3 when
  effective); hit Dex x 2 + Lck / 2 + weapon Hit + support Hit; avoid attack speed x 2 + Lck / 2 + weapon and support and terrain
  Avoid; crit Dex / 2 + weapon and support Crit; dodge Lck + weapon and support Dodge; attack speed Spd - max(Wt - Bld, 0); a
  follow-up at 5 more attack speed; 相性補正 (the triangle) 0 for advantage and disadvantage alike.

- **Divine Paralogues** (G001-G006, `dispos/g00n.xml`): two more columns, `LevelMin` and `LevelMax`, give each row a band (0-0: every
  level); a tile holds a row per band, weakest first (`App.MapDispos.CreateDlcGodDisposTeam`). A foe's level is the map's average
  level plus its person's own less 1 (`App.Unit.CreateDlcGodEnemy`), and its row is placed where that falls in its band
  (`App.DisposData.CanDispos`). The average (`App.MapSituation.AverageLevel`, set as the map's units load: `App.MapSequence.LoadDispos`)
  is `App.GmapUtil.GetAverageLevel`: `CalcEncountRank` (each of your units' `Level` plus `InternalLevel`, Vander's only once three of
  your units have an internal level of 10 or more (`GetVandreLevel`), the highest so many averaged, rounded, plus 2), then 5 less on
  Normal, 2 less on Hard, 1 more on Maddening, held between 1 and 99. The maps show the lowest band, each foe's note what it becomes at
  the others, and the foes only higher bands place as groups.

- **Skirmishes** (`dispos/<map>e.xml`, `scripts/<map>_encount.lua`): one per location whose file has foes (m021e is an empty stub):
  `Player0` the deployment tiles, `Mob00` dummy persons (`PID_ダミー`) the game fills when the skirmish starts
  (`App.MapDispos.CreateEncountDisposTeam`), the Leader flag on one; the classes from the location's pools (chapter.xml
  `EncountJobs`, each an encount.xml 敵兵種 `EJid` with its `Jobs`). When a skirmish appears, one of the location's pools is drawn
  (`App.EncountMob.SetRandomEncountJob`) and its rank (`App.GmapUtil.GetEncountRank`: `CalcEncountRank` over as many of your units as it
  has deployment slots, drawn between their average plus 2 and another figure from their levels, `App.Random.GetMinMax`). Each foe's
  class is one of the pool's, another where that class can't stand on its tile (`App.Unit.CalcEncountJob`: `IsNoMove`); its level the
  rank, the leader's more (`App.Unit.CalcEncountLevel`); its weapon its type's of a tier by rank (敵装備: Iron to 8, Steel from 13,
  Silver from 19, a share of Brave from 27; 武器カテゴリ: each tier's weapons and the thrown extras). The rank's other figure, the
  leader's bonus and how Enchanters and Mage Cannoneers enter the pools aren't traced to the end. A skirmish appears on the world map
  once its location is cleared.

- **Tempest Trials** (chapter.xml sheet やり込み): six trials, each opening once its `UnlockCid` is cleared; stages 1 and 2 are fought
  on one of the trial's four maps (`Stage1`, `Stage2`: CID_C00n_1-4, the fourth on a Relay Trial's field), stage 3 on one of six
  maps every trial shares (CID_C000_1-6). Each map has two line-ups (`Player0` with `Mob00`, `Player1` with `Mob10`; C000_3-6 one),
  their foes dummy slots like a skirmish's (Vicious Volcano's third map has a Phantom Wyrm of its own). The Armory gives a map per
  line-up (The Sacred Stones' rule); how the game picks a stage's map and line-up isn't traced.

## Map art (`scripts/fe17_art_extract.py`, `fe17_art.py`, `fe17_ground.py`)

`fe17_art_extract.py` copies each battle's scene bundle (`fe_scenes_fld_<field>.bundle`) and every bundle it draws on into
`romfs/art` (git-ignored, about 2.8 GB): its external references are CAB names, indexed from each bundle's directory under
`fe_assets_map` and `fe_scenes_fld`, and followed until the materials' textures are in; `deps.json` lists each field's bundles. A
chapter's field is its chapter row's `Field` (`Fld_*` its own: a skirmish fights on its location's, the Tempest Trials' fourth maps on
the Relay Trials' `N00x_2`, the final stage on `C000`).

`fe17_art.py` reads a scene with UnityPy: each MeshRenderer of the scene's own on an active GameObject, its MeshFilter's mesh placed
by its Transforms (a static-batched renderer's combined mesh is already in the world, the renderer naming its submeshes), each
submesh's material's colour texture (`_BakedAlbedoMap`, `_BaseMap`, `_MainTex`...) or its `_BaseColor` (water), no lighting. A
LODGroup's first level alone is drawn, but for the battle map's own versions: the terrain's `Mt_Terrain_Bmap`, its baked colour
(`Ted_Combat_Color`), is a later level the zoomed-out map camera shows (the close `Mt_Terrain_Combat` splats five tiling textures by a
mask). Shadow catchers (`Mt_CharaShadow`), fog and clouds are left out. A tile is 5 units: grid tile (x, z) covers world x 5x to 5x + 5
and z 5z to 5z + 5, y up.

`fe17_ground.py` renders each map's window (about a minute a field, cached in `romfs/art-cache`) and writes `data-raw/fe17-ground.json`:
each map's colour per code (the median of its tiles, softened as the others' are) and the plain tiles its art draws as dirt
(`art_ground.dirt_by_hue`: Engage's paths are darker than its grass, so they part by hue, as Fates' do); water keeps the app's blue
unless its colour is blue. `build-fe17-maps.py` applies it (`art_ground.apply`: dirt is `ga`, the plain's numbers and the game's names),
and draws floors (床) and decks and piers (甲板, 船着き場) apart from the plain (`t1`, `t3`). Walls are kept a step darker than the
ground units walk (`tellius_minimaps.contrast`, given this game's ground and wall codes).

`fe17_render.py` draws a field as the battle map shows it, lit: the scene's renderers on the battle map's layers (layer 9 is the
battle scenes' close terrain and high-detail props, 28 the characters' shadows, 31 a lighting sphere), not the ones that only cast
shadows (`m_CastShadows` 3, the `ShadowModel` proxies), sky domes (over 300 units) nor roofs and ceilings more than 25 units over the
field's floor (the median top surface: the tilted battle camera looks under them); back faces culled as each material's `_Cull` says
(a temple's ceiling seen from above is its inside); transparent surfaces (`_Surface` 1, water) laid over the rest. Each surface: its
colour texture at about a texel a pixel, its lightmap (`LightmapSettings`: ASTC, stored linear, read times 2; a mesh with no second UV
set is lightmapped by its first) and the shadowmask's red channel for the main light (N.L), the terrain's `Mt_Terrain_Bmap` (its baked
colour) and water (its `_BaseColor`) weighted apart; then `MapEnvironment.Bmap`'s linear fog at the camera's distance, and the field's
own volume profile, `PPP_<field>_Bmap` (the `PostProcess_Bmap` volume's; `_Combat` is the battle scenes'): post exposure, white balance
in LMS, contrast in LogC, lift/gamma/gain as `ColorUtils` prepares them, saturation, and the custom tonemapper (mode 3: the piecewise
power curve from toe and shoulder, as Unity's HDRP builds it). The map shader (a toon shader with a `_ToonRamp`) isn't in the files read,
so the weights, the camera's distance and the light's intensity power were fitted to the emulator's photos (each tile round the cursor
in every shot, 19,410 tiles over 64 fields): 22 per channel off them, against 17 for the photos' own median per code. Lava isn't lit
as the game makes it glow. `fe17_lit_fills.py` samples each map's lit render (16 px a tile, cached in `romfs/art-cache`) as the photos
were sampled and writes `data-raw/fe17-lit-fills.json`; the builder lays it over the unlit art's colours and under the photos'.

`data-raw/fe17-house-paint.json` is the user's paint of four towns (2026-11-28, on the Engage house painter page, read off its
database): `{map id: {"x,y": [group, part]}}`, app coordinates, `part` one of `roof`, `wall`, `door` (a house's), `box` (a heap of
crates), `stall` (a market stall); a tile left out is none of them. Its second look starts from what the app drew after the first (the
first paint, the houses kept where it left building tiles unpainted, every heap of crates and every stall), so a map the user doesn't
touch again is drawn as before. The builder (`painted_houses`) gives a map whose skirmish or second line-up fights on the same field
the same paint (`PAINT_SHARED`).

## Checked against Fire Emblem Wiki

- **Starting foes** (`src/logic/__tests__/fe17.test.ts`): every story chapter's count on each difficulty matches the wiki's chapter
  page, counting what the opening places (Chapter 10's nineteen; Chapter 2's Lumera, sent to the foes by its opening); so do the
  paralogues', the Divine Paralogues' (the wiki's counts are the lowest army level band's) and Fell Xenologue's. Fell Xenologue is
  entered from the Somniel's Ancient Well (the wiki), which opens once Chapter 6 is cleared (hubarea.xml).
- **Reinforcement totals**, each group counted as often as it comes, match the wiki's where every group's turns are fixed (Chapters
  2, 4, 8, 12, 24 and 25, whose waves come every turn of a span: 28, 83 and 123; Paralogues 10 and 11; Fell Xenologue 2). The wiki
  doesn't count the waves that go on as long as the battle does (Chapter 22's every third turn from 13, Chapter 23's every other
  turn from 19, Paralogues 6 and 14), and counts Chapter 10's four Illusory Doubles, which Hyacinth's Emblem Lyn makes with Call
  Doubles in battle (no placement of the script's).

## Unconfirmed

- An SP book's SP is read as its `Power` x 10 (the Novice Book 100); a heal staff's healing power is shown as its `Power`, not a formula
  (calculator.xml has none for healing). The Master and Second Seals' and the Torch's effects are their help texts. How many times an
  item that can be used more than once per battle can be (the staves) is set aside for the game.

- A terrain's battle prohibition (`Prohibition`, `App.TerrainData.Prohibitions`: All on Chapter 15's walkway floor, Ground on some
  stairs) isn't traced in the program: those tiles are drawn as the floor and stairs everyone crosses.
- A shop list's condition (`M004`) is read as "once that chapter is cleared": the Somniel's facilities open the same way
  (hubarea.xml), and the wiki says clearing Chapter 4 opens the armory and item shop. Not traced in the program.

