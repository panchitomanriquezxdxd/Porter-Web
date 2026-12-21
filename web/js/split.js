// Pure helpers for Vocal Split. No DOM, no ffmpeg object: easy to unit test in Node.

const toSeconds = (ms) => +(ms / 1000).toFixed(3);

/** ffmpeg expression that is non-zero while `t` is inside any [start, end] interval (ms). null end = until the end. */
export function intervalsExpr(intervals) {
  return intervals
    .map(([start, end]) =>
      end == null ? `gte(t,${toSeconds(start)})` : `between(t,${toSeconds(start)},${toSeconds(end)})`)
    .join('+');
}

/**
 * Audio filter that silences `muteIntervals` and leaves the rest of the track untouched.
 * Returns null when nothing has to be muted (the track is copied as is).
 */
export function muteFilter(muteIntervals) {
  if (!muteIntervals.length) return null;
  return `volume=enable='${intervalsExpr(muteIntervals)}':volume=0`;
}

/**
 * Builds the two ffmpeg argument lists (player / opponent) for a job produced by VocalSplit.py.
 * The player track is silent while the opponent sings, and the other way around.
 */
export function buildSplitCommands(job, inputName, encoder = 'libvorbis') {
  const encArgs = encoder === 'libvorbis' ? ['-c:a', 'libvorbis', '-q:a', '5'] : ['-c:a', 'vorbis', '-strict', '-2'];
  const make = (mute, outName) => {
    const filter = muteFilter(mute);
    return ['-i', inputName, ...(filter ? ['-af', filter] : []), '-vn', ...encArgs, outName];
  };
  return {
    player: make(job.opponent, 'player.ogg'),
    opponent: make(job.player, 'opponent.ogg'),
  };
}
