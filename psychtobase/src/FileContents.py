CHANGE_CHARACTER_EVENT_HXC_NAME = 'ChangeCharacterEvent.hxc'
CHANGE_CHARACTER_EVENT_HXC_CONTENTS = """import funkin.play.character.CharacterType;
import funkin.modding.module.ModuleHandler;
import funkin.modding.module.Module;
import funkin.play.character.BaseCharacter;
import funkin.play.character.CharacterDataParser;
import funkin.play.event.ScriptedSongEvent;
import funkin.play.PlayState;
import openfl.utils.Assets;
//import Reflect;

/**
 * @author MayoOddToSee
 */
class ChangeCharacterEvent extends ScriptedSongEvent {
	static var BF = 'bf';
	static var DAD = 'dad';
	static var GF = 'gf';
	
	var dataValue:Dynamic;

	public function new() {
		super('Change Character');
	}

	override function getEventSchema() {
		var map = ["Boyfriend" => BF, "Dad" => DAD, "Girlfriend" => GF,];

		var charMap = ["Boyfriend" => "bf"];
		for (char in CharacterDataParser.listCharacterIds()) {
			charMap.set(CharacterDataParser.fetchCharacterData(char).name, char);
		}

		return [
			{
				name: "target",
				title: "Target",
				type: "enum",
				defaultValue: BF,
				keys: map,
			},
			{
				name: "char",
				title: "Character",
				type: "enum",
				defaultValue: "bf",
				keys: charMap,
			}
		];
	}

	override function handleEvent(data) {
		if (data.value == null) return;
		dataValue = data.value;

		var handler = ModuleHandler.getModule('change-character-handler');
		if (handler == null) return;

		var target = getValue('target', BF);
		var type = CharacterType.BF;
		if (target == DAD) type = CharacterType.DAD;
		else if (target == GF) type = CharacterType.GF;

		handler.scriptCall('changeCharacter', [getValue('char', 'bf'), type, target]);
	}

	//helper function
	function getValue(field:String, def:Dynamic) {
		var value = Assets.resolveClass("Reflect").field(dataValue, field);
		if (value == null)
			return def;
		else
			return value;
	}
}

//this class actually changes the characters and stuff
class ChangeCharacterHandler extends Module {
	var debug = false;
	var chars:Array<Map<String, BaseCharacter>> = [
		["" => null],
		["" => null],
		["" => null],
	];
	var strid:Array<String> = ['bf', 'dad', 'gf'];
	var tid:Array<CharacterType> = [CharacterType.BF, CharacterType.DAD, CharacterType.GF];
	var ok = false;
	var defaults:Array<BaseCharacter> = [null, null, null];

	public function new() {
		super('change-character-handler');
	}

	override function onSongRetry() {
		super.onSongRetry();

		if (PlayState.instance == null || PlayState.instance.isMinimalMode) return;

		for (i in 0...3) {
			if (defaults[i] != null) replaceChar(tid[i], strid[i], defaults[i]);
		}
	}

	override function onStateChangeEnd(event) {
		super.onStateChangeEnd(event);
		ok = false;
		for (map in chars) {
			for (char in map) {
				if (char != null) {
					if (debug) trace('Destroying', char.characterName);
					char.destroy();
				}
			}
			map.clear();
		}
		defaults = [null, null, null];
	}

	function changeCharacter(character:String, characterType:CharacterType, characterTypeString:String) {
		var id = tid.indexOf(characterType);
		if (id < 0) return;

		var char = chars[id].get(character);
		if (char == null) {
			if (debug) trace('Character was not preloaded, fetching it now', character, characterTypeString);
			char = CharacterDataParser.fetchCharacter(character);
			if (char == null) {
				if (debug) trace('Character could not be loaded', character, characterTypeString);
				return;
			}
			char.characterType = characterType;
			chars[id].set(character, char);
		} else {
			if (debug) trace('Found preloaded character', character, characterTypeString);
		}
		replaceChar(characterType, characterTypeString, char);
	}

	function replaceChar(characterType:CharacterType, characterTypeString:String, char:BaseCharacter) {
		if (char == null || PlayState.instance == null || PlayState.instance.currentStage == null) return;

		var stage = PlayState.instance.currentStage;
		var old = stage.getCharacter(characterTypeString);
		if (old == char) return;

		var index = -1;
		if (old != null) {
			index = stage.members.indexOf(old);
			stage.remove(old);
			hideChar(old);
		}

		PlayState.instance.remove(char);
		char.scrollFactor.set(1, 1);
		char.alpha = 1;
		stage.addCharacter(char, characterType);
		if (index >= 0) {
			stage.remove(char);
			stage.insert(index, char);
		}
	}

	function hideChar(char:BaseCharacter) {
		char.alpha = .00001;
		char.scrollFactor.set();
		char.screenCenter();
		PlayState.instance.add(char);
	}

	override function onUpdate(e) {
		super.onUpdate(e);
		if (ok || PlayState.instance == null || PlayState.instance.isMinimalMode || PlayState.instance.currentStage == null) return;

		ok = true;
		var stage = PlayState.instance.currentStage;
		var current = [stage.getBoyfriend(), stage.getDad(), stage.getGirlfriend()];
		for (i in 0...3) {
			var char = current[i];
			if (char == null) continue;
			chars[i].set(char.characterId, char);
			defaults[i] = char;
		}

		// Preload every character that the chart swaps to, so changing them mid song does not lag.
		for (event in PlayState.instance.songEvents) {
			if (event.value == null) continue;
			var char = Assets.resolveClass("Reflect").field(event.value, 'char');
			var target = Assets.resolveClass("Reflect").field(event.value, 'target');
			if (char == null || target == null) continue;

			var id = strid.indexOf(target);
			if (id < 0 || chars[id].exists(char)) continue;

			var preloaded = CharacterDataParser.fetchCharacter(char);
			if (preloaded == null) continue;
			chars[id].set(char, preloaded);
			preloaded.characterType = tid[id];
			hideChar(preloaded);
		}
	}
}"""
# https://youtu.be/eB6txyhHFG4

# VocalFan, you are officially removed from the dev team! I hate this song. 😡
# https://youtu.be/22tVWwmTie8?si=2TNmHTDoT7UgQvZ-

# Calm down, dude! This song is better!
# https://youtu.be/VMp55KH_3wo

# Shoutout to simpleflips
# https://www.youtube.com/watch?v=JmK98ehX6rc