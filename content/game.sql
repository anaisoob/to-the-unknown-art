CREATE TABLE "colors" (
	"name" TEXT NOT NULL,
	"red" INT NOT NULL,
	"green" INT NOT NULL,
	"blue" INT NOT NULL,
	"alpha" INT NOT NULL DEFAULT 255,
	"id" INT NOT NULL
);
INSERT INTO "colors" VALUES('red',     255,  10,  10, 255,  1);
INSERT INTO "colors" VALUES('blue',      0,  72, 181, 255,  2);
INSERT INTO "colors" VALUES('green',     0, 160,  23, 255,  3);
INSERT INTO "colors" VALUES('orange',  224, 102,   0, 255,  4);
INSERT INTO "colors" VALUES('purple',  128,   0, 128, 255,  5);
INSERT INTO "colors" VALUES('cyan',      0, 255, 255, 255,  6);
INSERT INTO "colors" VALUES('yellow',  255, 215,   0, 255,  7);
INSERT INTO "colors" VALUES('pink',    255,   0, 255, 255,  8);
INSERT INTO "colors" VALUES('teal',      0, 146, 139, 255,  9);
INSERT INTO "colors" VALUES('lemon',     0, 255,   0, 255, 10);
INSERT INTO "colors" VALUES('bordeaux',150,   6,  40, 255, 11);
INSERT INTO "colors" VALUES('white',   255, 255, 255, 255, 12);
INSERT INTO "colors" VALUES('gray',    128, 128, 128, 255, 13);
INSERT INTO "colors" VALUES('black',     0,   0,   0, 255, 14);

CREATE TABLE "ground_class" (
	"ground" INT NOT NULL,
	"class" TEXT NOT NULL
);
INSERT INTO "ground_class" VALUES(1, 'coastline');
INSERT INTO "ground_class" VALUES(3, 'constructible');
INSERT INTO "ground_class" VALUES(4, 'constructible');
INSERT INTO "ground_class" VALUES(6, 'constructible');
INSERT INTO "ground_class" VALUES(5, 'coastline');
INSERT INTO "ground_class" VALUES(7, 'constructible');

CREATE TABLE "speech" (
	"group_id" INT NOT NULL DEFAULT 0,
	"file" TEXT NOT NULL
);
INSERT INTO "speech" VALUES(1, 'content/audio/voice/map_creation/en/0.ogg');
INSERT INTO "speech" VALUES(1, 'content/audio/voice/map_creation/en/1.ogg');
INSERT INTO "speech" VALUES(1, 'content/audio/voice/map_creation/en/2.ogg');
INSERT INTO "speech" VALUES(1, 'content/audio/voice/map_creation/en/3.ogg');
INSERT INTO "speech" VALUES(2, 'content/audio/sounds/events/new_settlement.ogg');
INSERT INTO "speech" VALUES(3, 'content/audio/sounds/events/new_era.ogg');

CREATE TABLE "sounds" (
	"id" NOT NULL,
	"file" TEXT NOT NULL
);
INSERT INTO "sounds" VALUES( 1, 'content/audio/sounds/sheepfield.ogg');
INSERT INTO "sounds" VALUES( 2, 'content/audio/sounds/ships_bell.ogg');
INSERT INTO "sounds" VALUES( 3, 'content/audio/sounds/build.ogg');
INSERT INTO "sounds" VALUES( 4, 'content/audio/sounds/lumberjack.ogg');
INSERT INTO "sounds" VALUES( 5, 'content/audio/sounds/warehouse.ogg');
INSERT INTO "sounds" VALUES( 6, 'content/audio/sounds/main_square.ogg');
INSERT INTO "sounds" VALUES( 7, 'content/audio/sounds/chapel.ogg');
INSERT INTO "sounds" VALUES( 8, 'content/audio/sounds/ships_bell.ogg');
INSERT INTO "sounds" VALUES( 9, 'content/audio/sounds/invalid.ogg');
INSERT INTO "sounds" VALUES(10, 'content/audio/sounds/flippage.ogg');
INSERT INTO "sounds" VALUES(11, 'content/audio/sounds/success.ogg');
INSERT INTO "sounds" VALUES(12, 'content/audio/sounds/refresh.ogg');
INSERT INTO "sounds" VALUES(13, 'content/audio/sounds/click.ogg');
--INSERT INTO "sounds" VALUES(14, 'content/audio/sounds/cow.ogg');
INSERT INTO "sounds" VALUES(15, 'content/audio/sounds/smith.ogg');
INSERT INTO "sounds" VALUES(16, 'content/audio/sounds/main_square.ogg');
INSERT INTO "sounds" VALUES(17, 'content/audio/sounds/windmill.ogg');
INSERT INTO "sounds" VALUES(18, 'content/audio/sounds/tavern.ogg');
INSERT INTO "sounds" VALUES(19, 'content/audio/sounds/stonemason.ogg');

CREATE TABLE "sounds_special" (
	"type" TEXT NOT NULL,
	"sound" INT NOT NULL
);
INSERT INTO "sounds_special" VALUES('build',     3);
INSERT INTO "sounds_special" VALUES('message',   8);
INSERT INTO "sounds_special" VALUES('error',     9);
INSERT INTO "sounds_special" VALUES('flippage', 10);
INSERT INTO "sounds_special" VALUES('success',  11);
INSERT INTO "sounds_special" VALUES('refresh',  12);
INSERT INTO "sounds_special" VALUES('click',    13);

CREATE TABLE "message" (
	"id_string" TEXT NOT NULL,
	"icon" INT NOT NULL,
	"visible_for" REAL NOT NULL,
	"speech_group_id" INT
); -- When you add new message groups, remember to update  horizons/i18n/voice.py !
INSERT INTO "message" VALUES('AUTOSAVE',         3, 15.0, NULL);
INSERT INTO "message" VALUES('BUILDING_ON_FIRE', 6, 30.0, NULL);
INSERT INTO "message" VALUES('BUILDING_SHELLED', 6, 20.0, NULL);
INSERT INTO "message" VALUES('BUILDING_SHOT_DOWN', 6, 30.0, NULL);
INSERT INTO "message" VALUES('WAREHOUSE_SILENCED', 6, 30.0, NULL);
INSERT INTO "message" VALUES('SHIP_ATTACKED', 4, 20.0, NULL);
INSERT INTO "message" VALUES('CHAT',             1, 30.0, NULL);
INSERT INTO "message" VALUES('DIPLOMACY_STATUS_ALLY_ENEMY',    1, 10.0, NULL);
INSERT INTO "message" VALUES('DIPLOMACY_STATUS_ALLY_NEUTRAL',  1, 10.0, NULL);
INSERT INTO "message" VALUES('DIPLOMACY_STATUS_ENEMY_ALLY',    1, 10.0, NULL);
INSERT INTO "message" VALUES('DIPLOMACY_STATUS_ENEMY_NEUTRAL', 1, 10.0, NULL);
INSERT INTO "message" VALUES('DIPLOMACY_STATUS_NEUTRAL_ALLY',  1, 10.0, NULL);
INSERT INTO "message" VALUES('DIPLOMACY_STATUS_NEUTRAL_ENEMY', 1, 10.0, NULL);
INSERT INTO "message" VALUES('DRAG_ROADS_HINT',  1, 20.0, NULL);
INSERT INTO "message" VALUES('FIELD_NEEDS_FARM', 1, 30.0, NULL);
INSERT INTO "message" VALUES('MAX_TIER_REACHED', 1, 45.0, NULL);
INSERT INTO "message" VALUES('MINE_EMPTY',       1, 30.0, NULL);
INSERT INTO "message" VALUES('MOVE_INVALID_LOCATION', 1, 20.0, NULL);
INSERT INTO "message" VALUES('MOVE_OUTSIDE_OF_WORLD', 1, 20.0, NULL);
INSERT INTO "message" VALUES('NEED_MORE_RES',    1, 10.0, NULL);
INSERT INTO "message" VALUES('NEW_SETTLEMENT',   4, 30.0, 2);
INSERT INTO "message" VALUES('NEW_WORLD',        1, 15.0, 1);
INSERT INTO "message" VALUES('NEW_SHIP',         1, 15.0, NULL);
INSERT INTO "message" VALUES('NEW_SOLDIER',      1, 15.0, NULL);
INSERT INTO "message" VALUES('NEW_INHABITANT',   1, 15.0, NULL);
INSERT INTO "message" VALUES('NO_MAIN_SQUARE_IN_RANGE', 1, 30.0, NULL);
INSERT INTO "message" VALUES('QUICKSAVE',        3, 15.0, NULL);
INSERT INTO "message" VALUES('ROUTE_DISABLED',   2, 45.0, NULL);
INSERT INTO "message" VALUES('SAVED_GAME',       3, 15.0, NULL);
INSERT INTO "message" VALUES('SCREENSHOT',       2, 20.0, NULL);
INSERT INTO "message" VALUES('SETTLER_LEVEL_UP', 1, 30.0, 3);
INSERT INTO "message" VALUES('SETTLERS_MOVED_OUT', 1, 40.0, NULL);
INSERT INTO "message" VALUES('WAREHOUSE_NOT_TEARABLE', 1, 30.0, NULL);
INSERT INTO "message" VALUES('YOU_HAVE_WON',     1, 60.0, NULL);
INSERT INTO "message" VALUES('YOU_LOST',         1, 60.0, NULL);
INSERT INTO "message" VALUES('BUILDING_INFECTED_BY_BLACK_DEATH', 7, 30.0, NULL);

CREATE TABLE "message_text" (
	"id_string" TEXT NOT NULL,
	"text" TEXT NOT NULL
);
INSERT INTO "message_text" VALUES('AUTOSAVE',         'Your game has been autosaved.');
INSERT INTO "message_text" VALUES('BUILDING_ON_FIRE', 'Your building has caught fire!');
INSERT INTO "message_text" VALUES('BUILDING_SHELLED', 'Enemy ships are firing at {settlement}!');
INSERT INTO "message_text" VALUES('BUILDING_SHOT_DOWN', 'A building in {settlement} was shot down.');
INSERT INTO "message_text" VALUES('SHIP_ATTACKED', 'Your ship {name} is under attack!');
INSERT INTO "message_text" VALUES('WAREHOUSE_SILENCED', 'The warehouse of {settlement} is badly damaged: its cannons have fallen silent until it is mended.');
INSERT INTO "message_text" VALUES('CHAT',             '{player}: {message}');
INSERT INTO "message_text" VALUES('DIPLOMACY_STATUS_ALLY_ENEMY',    '{player1} and {player2} have ended their alliance and are now in a state of war.');
INSERT INTO "message_text" VALUES('DIPLOMACY_STATUS_ALLY_NEUTRAL',  '{player1} and {player2} have terminated their alliance.');
INSERT INTO "message_text" VALUES('DIPLOMACY_STATUS_ENEMY_ALLY',    '{player1} and {player2} have ended the war and are now allied.');
INSERT INTO "message_text" VALUES('DIPLOMACY_STATUS_ENEMY_NEUTRAL', '{player1} and {player2} have settled their hostility.');
INSERT INTO "message_text" VALUES('DIPLOMACY_STATUS_NEUTRAL_ALLY',  '{player1} and {player2} have allied their forces.');
INSERT INTO "message_text" VALUES('DIPLOMACY_STATUS_NEUTRAL_ENEMY', '{player1} and {player2} will fight each other to the death.');
INSERT INTO "message_text" VALUES('DRAG_ROADS_HINT',  'You can also drag roads.');
INSERT INTO "message_text" VALUES('FIELD_NEEDS_FARM', 'One of your fields requires a farm to harvest its crops.');
INSERT INTO "message_text" VALUES('MINE_EMPTY',       'Your mine has run out of resources.');
INSERT INTO "message_text" VALUES('MAX_TIER_REACHED', 'You have reached the current maximum tier. Your inhabitants will not upgrade further.');
INSERT INTO "message_text" VALUES('MOVE_INVALID_LOCATION', 'Cannot go here.');
INSERT INTO "message_text" VALUES('MOVE_OUTSIDE_OF_WORLD', 'Your crew refuses to leave this map.');
INSERT INTO "message_text" VALUES('NEED_MORE_RES',    'You need more {resource} to build this building.');
INSERT INTO "message_text" VALUES('NEW_SETTLEMENT',   'A new settlement was founded by {player}.');
INSERT INTO "message_text" VALUES('NEW_SHIP',         'A new ship by the name of {name} has been created.');
INSERT INTO "message_text" VALUES('NEW_SOLDIER',      'The Soldier by the name of {name} is ready to battle.');
INSERT INTO "message_text" VALUES('NEW_INHABITANT',   'The inhabitant by the name of {name} is available.');
INSERT INTO "message_text" VALUES('NEW_WORLD',        'A new world has been created.');
INSERT INTO "message_text" VALUES('NO_MAIN_SQUARE_IN_RANGE', 'Some of your inhabitants have no access to a main square.');
INSERT INTO "message_text" VALUES('QUICKSAVE',        'Your game has been quicksaved.');
INSERT INTO "message_text" VALUES('ROUTE_DISABLED',   'The route is now configured. Start it via the "start route" button in the "configure route" menu.');
INSERT INTO "message_text" VALUES('SAVED_GAME',       'Your game has been saved.');
INSERT INTO "message_text" VALUES('SCREENSHOT',       'Screenshot has been saved to {file}.');
INSERT INTO "message_text" VALUES('SETTLER_LEVEL_UP', 'Your inhabitants reached level {level}.');
INSERT INTO "message_text" VALUES('SETTLERS_MOVED_OUT', 'Some of your inhabitants just moved out.');
INSERT INTO "message_text" VALUES('WAREHOUSE_NOT_TEARABLE', 'You cannot tear the warehouse, your settlements needs it.');
INSERT INTO "message_text" VALUES('YOU_HAVE_WON',     'You won!');
INSERT INTO "message_text" VALUES('YOU_LOST',         'You failed the scenario.');
INSERT INTO "message_text" VALUES('BUILDING_INFECTED_BY_BLACK_DEATH', 'The inhabitants of this building are infected by the Black Death!');

CREATE TABLE "message_icon" (
	"icon_id" INT NOT NULL,
	"path" TEXT NOT NULL
);
INSERT INTO "message_icon" VALUES(1, 'icons/widgets/messages/msg_letter');
INSERT INTO "message_icon" VALUES(2, 'icons/widgets/messages/msg_system');
INSERT INTO "message_icon" VALUES(3, 'icons/widgets/messages/msg_save');
INSERT INTO "message_icon" VALUES(4, 'icons/widgets/messages/msg_anchor');
INSERT INTO "message_icon" VALUES(5, 'icons/widgets/messages/msg_money');
INSERT INTO "message_icon" VALUES(6, 'icons/widgets/messages/msg_disaster_fire');
INSERT INTO "message_icon" VALUES(7, 'icons/widgets/messages/msg_disaster_plague');

CREATE TABLE "ai" (
	"client_id" TEXT NOT NULL,
	"class_package" TEXT NOT NULL,
	"class_name" TEXT NOT NULL
);
INSERT INTO "ai" VALUES('AIPlayer', 'aiplayer', 'AIPlayer');

CREATE TABLE "related_buildings" (
	"building" INT,
	"related_building" INT,
	"show_in_menu" BOOL NOT NULL DEFAULT ('1')
);
INSERT INTO "related_buildings" VALUES( 3,  4, 1);
INSERT INTO "related_buildings" VALUES( 3,  5, 1);
INSERT INTO "related_buildings" VALUES( 3, 21, 1);
INSERT INTO "related_buildings" VALUES( 3, 32, 1);
INSERT INTO "related_buildings" VALUES( 3, 42, 1);
INSERT INTO "related_buildings" VALUES( 6,  1, 0);
INSERT INTO "related_buildings" VALUES( 8, 17, 1);
INSERT INTO "related_buildings" VALUES(20, 18, 1);
INSERT INTO "related_buildings" VALUES(20, 19, 1);
INSERT INTO "related_buildings" VALUES(20, 22, 1);
INSERT INTO "related_buildings" VALUES(20, 36, 1);
INSERT INTO "related_buildings" VALUES(20, 38, 1);
INSERT INTO "related_buildings" VALUES(20, 39, 1);
INSERT INTO "related_buildings" VALUES(20, 40, 1);
INSERT INTO "related_buildings" VALUES(20, 46, 1);
INSERT INTO "related_buildings" VALUES(20, 49, 1);
INSERT INTO "related_buildings" VALUES(20, 60, 1);
INSERT INTO "related_buildings" VALUES(20, 61, 1);
INSERT INTO "related_buildings" VALUES(20, 62, 1);
INSERT INTO "related_buildings" VALUES(20, 69, 1);
INSERT INTO "related_buildings" VALUES(45,  3, 0);

CREATE TABLE "tile_set" (
	"ground_id" INT NOT NULL,
	"set_id" TEXT NOT NULL
);
INSERT INTO "tile_set" VALUES(0, 'ts_deep0');
INSERT INTO "tile_set" VALUES(1, 'ts_shallow0');
INSERT INTO "tile_set" VALUES(2, 'ts_shallow-deep0');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat0');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast0_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast0_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast0_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast0_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat1');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast1_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast1_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast1_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast1_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat2');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast2_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast2_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast2_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast2_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat3');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast3_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast3_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast3_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast3_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat4');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast4_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast4_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast4_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast4_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat5');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast5_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast5_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast5_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast5_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat6');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast6_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast6_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast6_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast6_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat7');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast7_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast7_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast7_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast7_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat8');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast8_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast8_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast8_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast8_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat9');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast9_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast9_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast9_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast9_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat10');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast10_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast10_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast10_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast10_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat11');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast11_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast11_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast11_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast11_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat12');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast12_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast12_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast12_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast12_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat13');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast13_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast13_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast13_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast13_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat14');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast14_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast14_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast14_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast14_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat15');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast15_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast15_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast15_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast15_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat16');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast16_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast16_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast16_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast16_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat17');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast17_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast17_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast17_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast17_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat18');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast18_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast18_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast18_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast18_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat19');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast19_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast19_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast19_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast19_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat20');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast20_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast20_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast20_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast20_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat21');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast21_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast21_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast21_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast21_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat22');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast22_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast22_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast22_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast22_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat23');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast23_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast23_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast23_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast23_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat24');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast24_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast24_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast24_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast24_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat25');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast25_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast25_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast25_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast25_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat26');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast26_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast26_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast26_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast26_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat27');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast27_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast27_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast27_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast27_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat28');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast28_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast28_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast28_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast28_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat29');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast29_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast29_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast29_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast29_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat30');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast30_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast30_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast30_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast30_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat31');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast31_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast31_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast31_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast31_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat32');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast32_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast32_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast32_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast32_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat33');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast33_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast33_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast33_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast33_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat34');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast34_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast34_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast34_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast34_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat35');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast35_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast35_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast35_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast35_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat36');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast36_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast36_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast36_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast36_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat37');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast37_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast37_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast37_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast37_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat38');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast38_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast38_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast38_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast38_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat39');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast39_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast39_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast39_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast39_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat40');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast40_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast40_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast40_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast40_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat41');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast41_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast41_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast41_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast41_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat42');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast42_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast42_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast42_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast42_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat43');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast43_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast43_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast43_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast43_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat44');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast44_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast44_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast44_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast44_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast45_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast45_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast45_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast45_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat46');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast46_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast46_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast46_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast46_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat47');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast47_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast47_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast47_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast47_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat48');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast48_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast48_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast48_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast48_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat49');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast49_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast49_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast49_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast49_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat50');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast50_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast50_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast50_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast50_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat51');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast51_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast51_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast51_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast51_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat52');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast52_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast52_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast52_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast52_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat53');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast53_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast53_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast53_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast53_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat54');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast54_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast54_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast54_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast54_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat55');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast55_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast55_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast55_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast55_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat56');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast56_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast56_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast56_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast56_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat57');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast57_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast57_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast57_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast57_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat58');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast58_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast58_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast58_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast58_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat59');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast59_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast59_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast59_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast59_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat60');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast60_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast60_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast60_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast60_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat61');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast61_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast61_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast61_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast61_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat62');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast62_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast62_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast62_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast62_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat63');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast63_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast63_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast63_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast63_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat64');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast64_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast64_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast64_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast64_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat65');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast65_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast65_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast65_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast65_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat66');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast66_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast66_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast66_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast66_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat67');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast67_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast67_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast67_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast67_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat68');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast68_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast68_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast68_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast68_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat69');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast69_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast69_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast69_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast69_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat70');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast70_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast70_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast70_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast70_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat71');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast71_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast71_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast71_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast71_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat72');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast72_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast72_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast72_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast72_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat73');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast73_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast73_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast73_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast73_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat74');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast74_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast74_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast74_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast74_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat75');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast75_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast75_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast75_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast75_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat76');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast76_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast76_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast76_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast76_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat77');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast77_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast77_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast77_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast77_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat78');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast78_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast78_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast78_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast78_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat79');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast79_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast79_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast79_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast79_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat80');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast80_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast80_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast80_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast80_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat81');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast81_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast81_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast81_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast81_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat82');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast82_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast82_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast82_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast82_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat83');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast83_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast83_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast83_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast83_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat84');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast84_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast84_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast84_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast84_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat85');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast85_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast85_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast85_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast85_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat86');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast86_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast86_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast86_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast86_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat87');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast87_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast87_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast87_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast87_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat88');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast88_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast88_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast88_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast88_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat89');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast89_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast89_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast89_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast89_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat90');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast90_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast90_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast90_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast90_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat91');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast91_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast91_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast91_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast91_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat92');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast92_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast92_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast92_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast92_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat93');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast93_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast93_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast93_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast93_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat94');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast94_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast94_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast94_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast94_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat95');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast95_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast95_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast95_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast95_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat96');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast96_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast96_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast96_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast96_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat97');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast97_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast97_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast97_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast97_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat98');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast98_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast98_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast98_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast98_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat99');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast99_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast99_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast99_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast99_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat100');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast100_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast100_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast100_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast100_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat101');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast101_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast101_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast101_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast101_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat102');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast102_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast102_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast102_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast102_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat103');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast103_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast103_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast103_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast103_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat104');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast104_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast104_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast104_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast104_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat105');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast105_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast105_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast105_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast105_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat106');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast106_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast106_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast106_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast106_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat107');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast107_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast107_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast107_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast107_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat108');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast108_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast108_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast108_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast108_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat109');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast109_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast109_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast109_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast109_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat110');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast110_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast110_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast110_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast110_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat111');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast111_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast111_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast111_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast111_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat112');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast112_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast112_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast112_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast112_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat113');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast113_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast113_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast113_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast113_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat114');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast114_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast114_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast114_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast114_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat115');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast115_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast115_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast115_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast115_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat116');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast116_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast116_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast116_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast116_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat117');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast117_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast117_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast117_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast117_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat118');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast118_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast118_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast118_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast118_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat119');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast119_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast119_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast119_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast119_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat120');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast120_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast120_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast120_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast120_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat121');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast121_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast121_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast121_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast121_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat122');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast122_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast122_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast122_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast122_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat123');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast123_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast123_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast123_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast123_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat124');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast124_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast124_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast124_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast124_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat125');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast125_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast125_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast125_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast125_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat126');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast126_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast126_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast126_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast126_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat127');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast127_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast127_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast127_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast127_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat128');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast128_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast128_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast128_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast128_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat129');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast129_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast129_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast129_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast129_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat130');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast130_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast130_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast130_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast130_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat131');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast131_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast131_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast131_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast131_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat132');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast132_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast132_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast132_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast132_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat133');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast133_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast133_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast133_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast133_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat134');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast134_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast134_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast134_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast134_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast135_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast135_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast135_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast135_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat136');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast136_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast136_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast136_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast136_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat137');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast137_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast137_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast137_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast137_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat138');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast138_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast138_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast138_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast138_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat139');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast139_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast139_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast139_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast139_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat140');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast140_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast140_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast140_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast140_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat141');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast141_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast141_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast141_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast141_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat142');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast142_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast142_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast142_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast142_r315');
INSERT INTO "tile_set" VALUES(3, 'ts_habitat143');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast143_r45');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast143_r135');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast143_r225');
INSERT INTO "tile_set" VALUES(4, 'ts_habitatcoast143_r315');
INSERT INTO "tile_set" VALUES(5, 'ts_beach-shallow-waves0');
INSERT INTO "tile_set" VALUES(6, 'ts_beach0');

CREATE TABLE "resource" (
	"id" INT NOT NULL,
	"name" TEXT NOT NULL,
	"value" REAL,  -- If NULL, not a physical resource. If 0, just worthless.
	"tradeable" BOOL NOT NULL DEFAULT (0),
	"shown_in_inventory" BOOL NOT NULL DEFAULT (1)
);
--                            id   name            value  trade  show_inv
INSERT INTO "resource" VALUES( 1, 'coins',           0,     0,    0);
INSERT INTO "resource" VALUES( 2, 'lamb wool',       2,     0,    1);
INSERT INTO "resource" VALUES( 3, 'textile',         6.5,   1,    1);
INSERT INTO "resource" VALUES( 4, 'boards',          2,     1,    1);
INSERT INTO "resource" VALUES( 5, 'food',            2,     1,    1);
INSERT INTO "resource" VALUES( 6, 'tools',          21,     1,    1);
INSERT INTO "resource" VALUES( 7, 'bricks',         15,     1,    1);
INSERT INTO "resource" VALUES( 8, 'trees',           1,     0,    1);
INSERT INTO "resource" VALUES( 9, 'grass',           0,     0,    0);
--                            id   name            value  trade  show_inv
INSERT INTO "resource" VALUES(10, 'wool',            2.5,   1,    1);
INSERT INTO "resource" VALUES(11, 'faith',          NULL,   0,    0);
INSERT INTO "resource" VALUES(12, 'deer food A',     0,     0,    0);
INSERT INTO "resource" VALUES(13, 'deer meat',       2,     0,    0);
INSERT INTO "resource" VALUES(14, 'happiness',      NULL,   0,    0);
INSERT INTO "resource" VALUES(15, 'potatoes',        2,     0,    1);
INSERT INTO "resource" VALUES(16, 'education',      NULL,   0,    0);
INSERT INTO "resource" VALUES(17, 'sugar cane',      2,     0,    1);
INSERT INTO "resource" VALUES(18, 'sugar',           2.5,   1,    1);
INSERT INTO "resource" VALUES(19, 'community',      NULL,   0,    0);
--                            id   name            value  trade  show_inv
INSERT INTO "resource" VALUES(20, 'clay deposit',    0,     0,    1);
INSERT INTO "resource" VALUES(21, 'clay',            7.5,   1,    1);
INSERT INTO "resource" VALUES(22, 'liquor',          6.5,   1,    1);
INSERT INTO "resource" VALUES(23, 'charcoal',        8,     1,    1);
INSERT INTO "resource" VALUES(24, 'iron deposit',    0,     0,    1);
INSERT INTO "resource" VALUES(25, 'iron ore',        7.5,   1,    1);
INSERT INTO "resource" VALUES(26, 'iron ingots',    25,     1,    1);
INSERT INTO "resource" VALUES(27, 'get-together',   NULL,   0,    0);
INSERT INTO "resource" VALUES(28, 'fish',            0,     0,    0);
INSERT INTO "resource" VALUES(29, 'salt',           15,     1,    1);
--                            id   name            value  trade  show_inv
INSERT INTO "resource" VALUES(30, 'tobacco plants',  2,     0,    1);
INSERT INTO "resource" VALUES(31, 'tobacco leaves',  2.5,   1,    1);
INSERT INTO "resource" VALUES(32, 'tobaccos',       10,     1,    1);
INSERT INTO "resource" VALUES(33, 'cattle',          0,     0,    1);
INSERT INTO "resource" VALUES(34, 'pigs',            0,     0,    0);
INSERT INTO "resource" VALUES(35, 'cattle for slaughter',2, 0,    1);
INSERT INTO "resource" VALUES(36, 'pigs for slaughter',2,   0,    0);
INSERT INTO "resource" VALUES(37, 'herbs',           0,     0,    1);
INSERT INTO "resource" VALUES(38, 'medical herbs',   2.5,   1,    1);
INSERT INTO "resource" VALUES(39, 'acorns',          0,     0,    0); -- unused
--                            id   name            value  trade  show_inv
INSERT INTO "resource" VALUES(40, 'cannon',        100,     1,    1);
INSERT INTO "resource" VALUES(41, 'sword',          10,     1,    1);
INSERT INTO "resource" VALUES(42, 'grain',           0,     0,    1); -- (corn ears)
INSERT INTO "resource" VALUES(43, 'corn',            2,     0,    1);
INSERT INTO "resource" VALUES(44, 'flour',           2.5,   1,    1);
INSERT INTO "resource" VALUES(45, 'spice plants',    2,     0,    1);
INSERT INTO "resource" VALUES(46, 'spices',          2.5,   0,    1);
INSERT INTO "resource" VALUES(47, 'condiments',     10,     0,    1);
INSERT INTO "resource" VALUES(48, 'marble deposit',  0,     0,    0); -- unused
INSERT INTO "resource" VALUES(49, 'marble tops',     7.5,   0,    0); -- unused
--                            id   name            value  trade  show_inv
INSERT INTO "resource" VALUES(50, 'coal deposit',    0,     0,    0); -- unused
INSERT INTO "resource" VALUES(51, 'stone deposit',   0,     0,    1);
INSERT INTO "resource" VALUES(52, 'stone tops',      7.5,   0,    1);
INSERT INTO "resource" VALUES(53, 'cocoa beans',     2,     0,    1);
INSERT INTO "resource" VALUES(54, 'cocoa',           2.5,   0,    0);
INSERT INTO "resource" VALUES(55, 'confectionery',  10,     0,    1);
INSERT INTO "resource" VALUES(56, 'candles',        10,     0,    1);
INSERT INTO "resource" VALUES(57, 'vines',           2,     0,    1); 
INSERT INTO "resource" VALUES(58, 'grapes',          2.5,   0,    1);
INSERT INTO "resource" VALUES(59, 'alvearies',       2,     0,    1);
--                            id   name            value  trade  show_inv
INSERT INTO "resource" VALUES(60, 'honeycombs',      2.5,   0,    1);
INSERT INTO "resource" VALUES(61, 'gold deposit',    0,     0,    0); -- unused
INSERT INTO "resource" VALUES(62, 'gold ore',       15,     0,    0); -- unused
INSERT INTO "resource" VALUES(63, 'gold ingots',    50,     0,    0); -- unused
INSERT INTO "resource" VALUES(64, 'gem deposit',     0,     0,    0); -- unused
INSERT INTO "resource" VALUES(65, 'rough gems',     15,     0,    0); -- unused
INSERT INTO "resource" VALUES(66, 'gems',           50,     0,    0); -- unused
--                            id   name            value  trade  show_inv
INSERT INTO "resource" VALUES(70, 'coffee plants',   2,     0,    0); -- unused
INSERT INTO "resource" VALUES(71, 'coffee beans',    2.5,   0,    0); -- unused
INSERT INTO "resource" VALUES(72, 'coffee',         10,     0,    0); -- unused
INSERT INTO "resource" VALUES(73, 'tea plants',      2,     0,    0); -- unused
INSERT INTO "resource" VALUES(74, 'tea leaves',      2.5,   0,    0); -- unused
INSERT INTO "resource" VALUES(75, 'tea',            10,     0,    0); -- unused
INSERT INTO "resource" VALUES(76, 'flower meadows',  2,     0,    0); -- unused
INSERT INTO "resource" VALUES(77, 'blossoms',        5,     0,    0); -- unused
INSERT INTO "resource" VALUES(78, 'brine deposit',   0,     0,    0); -- unused
INSERT INTO "resource" VALUES(79, 'brine',           5,     0,    0); -- unused
--                            id   name            value  trade  show_inv
INSERT INTO "resource" VALUES(80, 'whales',         10,     0,    0); -- unused -- (blubber meat cetaceum baleen)
INSERT INTO "resource" VALUES(81, 'ambergris',      10,     0,    0); -- unused -- (solid, waxy, flammable, dull grey)
INSERT INTO "resource" VALUES(82, 'lamp oil',       10,     0,    0); -- unused -- (via blubber)
INSERT INTO "resource" VALUES(83, 'cotton plants',   2,     0,    0); -- unused -- (called gossypium)
INSERT INTO "resource" VALUES(84, 'cotton',          2.5,   0,    0); -- unused -- (fibers)
INSERT INTO "resource" VALUES(85, 'indigo plants' ,  2,     0,    0); -- unused -- (called indigofera)
INSERT INTO "resource" VALUES(86, 'indigo',          5,     0,    0); -- unused
INSERT INTO "resource" VALUES(87, 'garments',       20,     0,    0); -- unused
INSERT INTO "resource" VALUES(88, 'perfume',        20,     0,    0); -- unused
INSERT INTO "resource" VALUES(89, 'hop plants',      2,     0,    0);
--                            id   name            value  trade  show_inv
INSERT INTO "resource" VALUES(90, 'hops',            2.5,   0,    1);
INSERT INTO "resource" VALUES(91, 'beer',            6.5,   1,    1);
-- vegetables, fruit, hemp, ropes
-- almonds, almond milk
-- hides, leather, shoes, saddles
-- tin ore, copper ore, tin, copper, bronze
-- mortars, [swords maces muskets spears arbalests]
--                            id   name            value  trade  show_inv
INSERT INTO "resource" VALUES(96, 'hygiene',        NULL,   0,    0); -- (public bath)
INSERT INTO "resource" VALUES(97, 'recreation',     NULL,   0,    0); -- (for aesthetics)
INSERT INTO "resource" VALUES(98, 'blackdeath',     NULL,   0,    0); -- (doctor)
INSERT INTO "resource" VALUES(99, 'fire',           NULL,   0,    0); -- (fire service)
-- "unused": not used by game code currently, thus made untradable and hidden from inventories

CREATE TABLE "weapon" (
	"id" INT,
	"type" TEXT,
	"damage" INT,
	"min_range" INT,
	"max_range" INT,
	"cooldown_time" INT,
	"attack_speed" INT,
	"attack_radius" INT,
	"stackable" BOOL
);
-- cannon damage 2 (was 7): a frigate with its 7 cannons sank a huker in ~9 s, now ~32 s
-- ball speed 12 tiles/s (was 4): balls flew up to 3.75 s, so after a ship had sunk its
-- last balls (and the ones fired at it) still fell for seconds
INSERT INTO "weapon" VALUES(40, 'ranged', 2, 5, 15, 3, 12, 2, 1);
INSERT INTO "weapon" VALUES(41, 'melee',  3, 1,  1, 3, 2, 1, 0);

CREATE TABLE "tier" (
	"level" INT NOT NULL,
	"name" TEXT NOT NULL,
	"tax_income" INT NOT NULL,
	"inhabitants_max" INT NOT NULL
);
----------------------   tier    name    taxes  max_inhabitants
INSERT INTO "tier" VALUES(0, 'Sailors',      3,  2);
INSERT INTO "tier" VALUES(1, 'Pioneers',     6,  3);
INSERT INTO "tier" VALUES(2, 'Settlers',    10,  5);
INSERT INTO "tier" VALUES(3, 'Citizens',    15,  8);
INSERT INTO "tier" VALUES(4, 'Merchants',   21, 13);
INSERT INTO "tier" VALUES(5, 'Aristocrats', 28, 21);
