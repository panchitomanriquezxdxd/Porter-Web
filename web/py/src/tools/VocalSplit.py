import logging


def vocalsplit(chart, bpm, origin, path, key, characters):
    """
    Web version of Vocal Split.

    The desktop version cut `Voices.ogg` with pydub/ffmpeg. In the browser the
    cutting is done by ffmpeg.wasm on the JS side, so this function only works
    out *when* each character sings and returns a plan describing it.

    Returns a dict:
        input   -- path of the original Voices.ogg
        outputs -- {'player': path, 'opponent': path} to write
        opponent / player -- lists of [startMs, endMs | None] when that track is audible
                             (None means "until the end of the audio")
    """
    beatLength = (60 / bpm) * 1000
    stepLength = beatLength / 4

    bf = characters[0]
    dad = characters[1]

    songSteps = 0
    lastSteps = 0
    sectionDirs = []

    for section in chart:
        if section.get('changeBPM', False):
            logging.info(f'{key}: BPM Change ({section.get("bpm")}) at {songSteps} steps')
            beatLength = (60 / section.get('bpm', 1)) * 1000
            lastSteps = songSteps
            songSteps = 0
            stepLength = beatLength / 4

        songTime = lastSteps + (songSteps * stepLength)
        mustHit = section['mustHitSection']
        isDuet = section['isDuet']

        sectionDirs.append([songTime, mustHit, isDuet])

        songSteps += section.get('lengthInSteps', 16)

    sectionDirs.sort(key=lambda s: s[0])

    player = []
    opponent = []

    for i, (start, mustHit, isDuet) in enumerate(sectionDirs):
        end = int(sectionDirs[i + 1][0]) if i + 1 < len(sectionDirs) else None
        interval = [int(start), end]

        # Duet or not must hit -> opponent track, otherwise player track
        target = opponent if (isDuet or mustHit == False) else player

        # Merge with the previous interval when they touch, keeps the ffmpeg filter short
        if target and target[-1][1] == interval[0]:
            target[-1][1] = interval[1]
        else:
            target.append(interval)

    return {
        'key': key,
        'input': origin + 'Voices.ogg',
        'outputs': {
            'player': path + f'Voices-{bf}.ogg',
            'opponent': path + f'Voices-{dad}.ogg',
        },
        'player': player,
        'opponent': opponent,
    }
