"""
Psych Engine Lua scripts -> V-Slice HScript (.hxc).

The actual Lua -> HScript transpiling is done by V-Script, the C++ converter of
V-Converter (https://github.com/BrenninhoTools/V-Converter, MIT). In the browser it runs as
WebAssembly; the page hands this module a `vscript(function, text, options_json) -> json_text`
callable. This file only decides which script becomes which V-Slice class and where it is saved,
following V-Converter's rules:

    scripts/*.lua                  -> scripts/modules/<Name>.hxc        (Module)
    stages/<stage>.lua             -> scripts/stages/<Stage>Stage.hxc   (Stage)
    data/<song>/*.lua              -> scripts/songs/<Song>Song.hxc      (Song)
    custom_notetypes/<type>.lua    -> scripts/notekinds/<Type>NoteKind.hxc (NoteKind)
    custom_events/<event>.lua      -> scripts/events/<Event>Event.hxc   (SongEvent)
"""

import json
import logging
import re

from pathlib import Path

from .. import Utils, files

# Names a generated class must not take (taken from V-Converter's ScriptConverter).
TAKEN_NAMES = {
    "Module", "ModuleHandler", "PlayState", "FlxG", "FlxSprite", "FlxText", "FlxTween", "FlxEase", "FlxTimer", "Conductor", "Paths",
    "Preferences", "Highscore", "PlayerSettings", "PlayStatePlaylist", "FunkinSound", "StringMap", "SongEvent", "SongEventSchema",
    "Song", "Stage", "NoteKind", "Std", "Math", "String", "Array", "Reflect", "Type", "Assets", "Constants",
}

FOLDERS = {
    'module': 'scripts/modules',
    'song': 'scripts/songs',
    'stage': 'scripts/stages',
    'notekind': 'scripts/notekinds',
    'event': 'scripts/events',
}

# Haxe classes that can be imported automatically when a script uses them (V-Converter's HxImports).
KNOWN_IMPORTS = {
    "Reflect": "Reflect", "Type": "Type", "StringTools": "StringTools", "Lambda": "Lambda", "EReg": "EReg", "Date": "Date",
    "StringBuf": "StringBuf", "Json": "haxe.Json", "StringMap": "haxe.ds.StringMap", "IntMap": "haxe.ds.IntMap",
    "FlxBasic": "flixel.FlxBasic", "FlxCamera": "flixel.FlxCamera", "FlxObject": "flixel.FlxObject", "FlxSprite": "flixel.FlxSprite",
    "FlxState": "flixel.FlxState", "FlxSubState": "flixel.FlxSubState",
    "FlxRuntimeShader": "flixel.addons.display.FlxRuntimeShader", "FlxBackdrop": "flixel.addons.display.FlxBackdrop",
    "FlxTrail": "flixel.addons.effects.FlxTrail", "FlxGroup": "flixel.group.FlxGroup",
    "FlxTypedGroup": "flixel.group.FlxGroup.FlxTypedGroup", "FlxSpriteGroup": "flixel.group.FlxSpriteGroup",
    "FlxAngle": "flixel.math.FlxAngle", "FlxMath": "flixel.math.FlxMath", "FlxPoint": "flixel.math.FlxPoint",
    "FlxRect": "flixel.math.FlxRect", "FlxSound": "flixel.sound.FlxSound", "FlxText": "flixel.text.FlxText",
    "FlxTextBorderStyle": "flixel.text.FlxTextBorderStyle", "FlxEase": "flixel.tweens.FlxEase", "FlxTween": "flixel.tweens.FlxTween",
    "FlxAxes": "flixel.util.FlxAxes", "FlxColor": "flixel.util.FlxColor", "FlxGradient": "flixel.util.FlxGradient",
    "FlxTimer": "flixel.util.FlxTimer", "FlxSort": "flixel.util.FlxSort", "BlendMode": "openfl.display.BlendMode",
    "ShaderFilter": "openfl.filters.ShaderFilter", "Conductor": "funkin.Conductor", "Highscore": "funkin.Highscore",
    "PlayerSettings": "funkin.PlayerSettings", "FunkinSound": "funkin.audio.FunkinSound",
    "FunkinSprite": "funkin.graphics.FunkinSprite", "Module": "funkin.modding.module.Module",
    "ModuleHandler": "funkin.modding.module.ModuleHandler", "PlayState": "funkin.play.PlayState",
    "PlayStatePlaylist": "funkin.play.PlayStatePlaylist", "SongEvent": "funkin.play.event.SongEvent",
    "SongEventSchema": "funkin.data.event.SongEventSchema", "SongEventRegistry": "funkin.data.event.SongEventRegistry",
    "SongEventData": "funkin.data.song.SongEventData", "CharacterDataParser": "funkin.data.character.CharacterDataParser",
    "Song": "funkin.play.song.Song", "Stage": "funkin.play.stage.Stage", "NoteKind": "funkin.play.notes.notekind.NoteKind",
    "NoteKindManager": "funkin.play.notes.notekind.NoteKindManager", "BaseCharacter": "funkin.play.character.BaseCharacter",
    "CharacterType": "funkin.play.character.CharacterType", "Countdown": "funkin.play.Countdown",
    "CameraUtil": "funkin.util.CameraUtil", "EaseUtil": "funkin.util.EaseUtil", "Save": "funkin.save.Save",
}
BUILT_IN = {"Math", "Std", "Array", "Bool", "Dynamic", "Float", "Int", "String", "Void", "Null", "Any", "Assets", "Paths",
            "Preferences", "Constants", "FlxG"}


def pascal(text):
    joined = ''.join(p[:1].upper() + p[1:] for p in re.split(r'[^A-Za-z0-9]+', text) if p)
    if not joined:
        return 'Script'
    return 'S' + joined if joined[0].isdigit() else joined


def keep_name(stem):
    cleaned = re.sub(r'[^A-Za-z0-9_]', '_', stem) or 'Script'
    name = ('S' + cleaned if cleaned[0].isdigit() else cleaned)
    name = name[:1].upper() + name[1:]
    return name + 'Script' if name in TAKEN_NAMES else name


def kebab(name):
    name = re.sub(r'([a-z0-9])([A-Z])', r'\1-\2', name)
    return re.sub(r'([A-Z]+)([A-Z][a-z])', r'\1-\2', name).lower()


def event_id(name):
    """'Flash Camera' -> 'FlashCamera' (V-Slice style id)."""
    return re.sub(r'[^A-Za-z0-9]+', '', name) or 'Event'


def _blank(text):
    """Replaces comments and strings with spaces so regexes only see code."""
    out = list(text)
    i, n = 0, len(text)
    while i < n:
        c = text[i]
        if c == '/' and text[i:i + 2] == '//':
            while i < n and text[i] != '\n':
                out[i] = ' '; i += 1
        elif c == '/' and text[i:i + 2] == '/*':
            end = text.find('*/', i + 2)
            end = n if end < 0 else end + 2
            for k in range(i, end):
                if text[k] != '\n': out[k] = ' '
            i = end
        elif c in '"\'':
            j = i + 1
            while j < n and text[j] != c:
                if text[j] == '\\': j += 1
                j += 1
            for k in range(i, min(j + 1, n)):
                if text[k] != '\n': out[k] = ' '
            i = j + 1
        else:
            i += 1
    return ''.join(out)


def complete_imports(text):
    """Adds the imports for known classes the script uses but does not import."""
    code = _blank(text)
    imported = set()
    for m in re.finditer(r'^import\s+([\w.]+)(?:\s+as\s+(\w+))?\s*;', code, re.M):
        imported.add(m.group(2) or m.group(1).rsplit('.', 1)[-1])
    declared = {m.group(1) for m in re.finditer(r'\b(?:class|enum|typedef|abstract)\s+(\w+)', code)}
    body = '\n'.join(l for l in code.split('\n') if not l.lstrip().startswith('import '))
    used = []
    for pattern in (r'(?<![\w.])([A-Z]\w*)(?=\s*\.)', r'\bnew\s+([A-Z]\w*)', r'\bisOfType\([^,]+,\s*([A-Z]\w*)', r'\bextends\s+([A-Z]\w*)'):
        for m in re.finditer(pattern, body):
            if m.group(1) not in used:
                used.append(m.group(1))
    missing = [u for u in used if u not in imported and u not in declared and u not in BUILT_IN and u in KNOWN_IMPORTS]
    if not missing:
        return text
    lines = text.split('\n')
    add = [f'import {KNOWN_IMPORTS[m]};' for m in missing]
    last = max((i for i, l in enumerate(lines) if l.startswith('import ')), default=-1)
    if last >= 0:
        lines[last + 1:last + 1] = add
    else:
        lines[0:0] = add + ['']
    start = next(i for i, l in enumerate(lines) if l.startswith('import '))
    end = start
    while end + 1 < len(lines) and lines[end + 1].startswith('import '):
        end += 1
    block = sorted(dict.fromkeys(lines[start:end + 1]), key=lambda l: l[len('import '):].rstrip(';').lower())
    return '\n'.join(lines[:start] + block + lines[end + 1:])


def _list_scripts(modName):
    """Returns [(kind, key, stem, path)] for every Lua script of the Psych mod."""
    found = []

    def add(kind, key, path):
        found.append((kind, key, Path(path).stem, path))

    for p in sorted(files.findAll(f'{modName}/scripts/*.lua')):
        add('module', '', p)
    for p in sorted(files.findAll(f'{modName}/stages/*.lua')):
        add('stage', Path(p).stem, p)
    for p in sorted(files.findAll(f'{modName}/custom_notetypes/*.lua')):
        add('notekind', Path(p).stem, p)
    for p in sorted(files.findAll(f'{modName}/custom_events/*.lua')):
        add('event', Path(p).stem, p)
    for song in sorted(files.findAll(f'{modName}/data/*')):
        if Path(song).is_dir():
            for p in sorted(files.findAll(f'{song}/*.lua')):
                add('song', Path(song).name, p)
    return found


def convert(modName, resultRoot, vscript):
    """
    Converts every Lua script of the mod.

    Args:
        modName: path of the Psych mod folder.
        resultRoot: path of the converted mod folder.
        vscript: callable (function_name, text, options_json) -> json text, or None when V-Script is not available.
    """
    if vscript is None:
        logging.warning('Scripts were selected, but the V-Script converter is not available in this build. Skipped.')
        return

    scripts = _list_scripts(modName)
    logging.info(f'Converting {len(scripts)} Lua scripts to HScript...')

    used = set()
    claimed = set()
    prefix = pascal(Path(modName).name)

    def unique(name):
        base = prefix + name if name in TAKEN_NAMES else name
        candidate, n = base, 2
        while candidate.lower() in used:
            candidate = f'{base}{n}'; n += 1
        used.add(candidate.lower())
        return candidate

    note_kinds = {s[1]: s[1] for s in scripts if s[0] == 'notekind'}
    events = {event_id(s[1]): s[1] for s in scripts if s[0] == 'event'}
    converted = 0

    for kind, key, stem, path in scripts:
        try:
            text = Path(path).read_text(encoding='utf-8', errors='replace')
        except Exception as e:
            logging.error(f'Could not read {path}: {e}')
            continue

        opts = {'priority': 1100, 'noteKinds': note_kinds, 'events': events}
        if kind == 'module':
            class_name, ident, base = unique(keep_name(stem)), stem, 'module'
        elif kind in ('song', 'stage'):
            sid = Utils.formatToSongPath(key) if kind == 'song' else key
            if (kind, sid) in claimed:
                # V-Slice allows one Song/Stage script per id, extra ones run as Modules.
                class_name = unique(pascal(key) + pascal(stem) + 'Module')
                ident, base = kebab(class_name), 'module'
                logging.warning(f'{path}: {kind} "{sid}" already has a script, converting as a Module.')
            else:
                claimed.add((kind, sid))
                class_name = unique(pascal(sid) + kind.capitalize())
                ident, base = sid, kind
        elif kind == 'notekind':
            class_name, ident, base = unique(pascal(key) + 'NoteKind'), key, 'notekind'
            opts['title'] = key
        else:  # event
            eid = event_id(key)
            class_name, ident, base = unique(eid + 'Event'), eid, 'event'
            opts['eventName'] = key
            opts['title'] = key

        opts.update({'base': base, 'className': class_name, 'id': ident})
        if base == 'module' and kind in ('song', 'stage'):
            opts.update({'scopeKind': kind, 'scopeId': Utils.formatToSongPath(key) if kind == 'song' else key})

        try:
            fixed = json.loads(vscript('vscript_fix_lua', text, json.dumps({'fileName': Path(path).name})))
            if fixed.get('source'):
                text = fixed['source']
            result = json.loads(vscript('vscript_convert_lua', text, json.dumps(opts)))
        except Exception as e:
            logging.error(f'{path}: could not be converted ({e})')
            continue

        for issue in result.get('issues', [])[:40]:
            logging.warning(f"{Path(path).name}:{issue.get('line', 0)}: {issue.get('message')}")
        if not result.get('ok') or not result.get('source'):
            logging.error(f'{path}: could not be converted')
            continue

        out_dir = f'{resultRoot}/{FOLDERS[base]}'
        files.folderMake(out_dir)
        out_name = keep_name(stem) if (kind == 'module') else class_name
        Path(f'{out_dir}/{out_name}.hxc').write_text(complete_imports(result['source']), encoding='utf-8')
        logging.info(f'{path} -> {FOLDERS[base]}/{out_name}.hxc ({base} "{ident}")')
        converted += 1

    logging.info(f'{converted}/{len(scripts)} scripts converted.')
