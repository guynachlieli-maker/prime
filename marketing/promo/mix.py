"""Final audio mix: voice + ducked music + SFX, at -14 LUFS with true peak <= -1 dBTP.

usage: python3 mix.py <workdir> [--music-below 11] [--sfx-below 23]
reads  <workdir>/voice.wav, music.wav, sfx.wav  ->  writes <workdir>/mix.wav

Rules (from the Claude video-editing guide, eilon.co):
- SFX get highpass 200 Hz: air, ticks and taps, not thuds.
- Music sits 9-13 dB under the speech and ducks a further 2-4 dB while someone speaks.
- Each SFX peak (400 ms window) sits 23-33 dB under the speech median.
- Loudness is normalised in two passes (second pass linear=true); a single pass runs in
  dynamic mode and rides the level through the video.
- If the second pass still reports "dynamic", the peaks are limited first
  (alimiter at 192 kHz, level=false) and the measurement is repeated.
- Output is 48 kHz; the final file is measured again and the script fails if it is off.
"""
import argparse, json, os, re, subprocess, sys
import numpy as np

SR = 48000
TARGET_I, TARGET_TP, TARGET_LRA = -14.0, -1.0, 11.0


def ff(*args):
    return subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-y', *args], capture_output=True, text=True, check=True).stderr


def read_mono(path):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32)


def win_db(x, win=0.4, hop=0.1):
    """Short-term level in dBFS (RMS over 400 ms windows, 100 ms hop)."""
    n, h = int(win * SR), int(hop * SR)
    if len(x) < n:
        x = np.pad(x, (0, n - len(x)))
    idx = np.arange(0, len(x) - n + 1, h)
    rms = np.array([np.sqrt(np.mean(x[i:i + n] ** 2)) for i in idx])
    return 20 * np.log10(rms + 1e-9)


def loudnorm_measure(path, extra=''):
    af = (extra + ',' if extra else '') + f'loudnorm=I={TARGET_I}:TP={TARGET_TP}:LRA={TARGET_LRA}:print_format=json'
    err = ff('-i', path, '-af', af, '-f', 'null', '-')
    return json.loads(re.findall(r'\{[^{}]*\}', err)[-1])


def loudnorm_apply(src, dst, m):
    af = (f"loudnorm=I={TARGET_I}:TP={TARGET_TP}:LRA={TARGET_LRA}:linear=true:print_format=json:"
          f"measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:"
          f"measured_thresh={m['input_thresh']}:offset={m['target_offset']}")
    err = ff('-i', src, '-af', af, '-ar', str(SR), dst)
    return json.loads(re.findall(r'\{[^{}]*\}', err)[-1])


def low_energy_share(x, cut=200):
    spec = np.abs(np.fft.rfft(x)) ** 2
    f = np.fft.rfftfreq(len(x), 1 / SR)
    return float(spec[f < cut].sum() / (spec.sum() + 1e-12))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('workdir')
    ap.add_argument('--music-below', type=float, default=11.0, help='dB under the speech median (9-13)')
    ap.add_argument('--sfx-below', type=float, default=23.0, help='dB under the speech median for the loudest SFX (23-33)')
    a = ap.parse_args()
    W = a.workdir
    voice, music, sfx = (os.path.join(W, n) for n in ('voice.wav', 'music.wav', 'sfx.wav'))
    tmp = os.path.join(W, 'mixwork'); os.makedirs(tmp, exist_ok=True)

    # 1. SFX without bass
    sfx_hp = os.path.join(tmp, 'sfx_hp.wav')
    ff('-v', 'error', '-i', sfx, '-af', 'highpass=f=200,highpass=f=200,highpass=f=200', '-ar', str(SR), sfx_hp)

    # 2. levels relative to the speech
    v = read_mono(voice)
    vdb = win_db(v)
    speech = vdb[vdb > vdb.max() - 30]
    v_med = float(np.median(speech))
    m_db = win_db(read_mono(music))
    m_level = float(np.median(m_db[m_db > m_db.max() - 40]))
    s_db = win_db(read_mono(sfx_hp))
    s_peak = float(s_db.max())
    g_music = (v_med - a.music_below) - m_level
    g_sfx = (v_med - a.sfx_below) - s_peak
    print(f'speech median {v_med:.1f} dBFS | music {m_level:.1f} -> gain {g_music:+.1f} dB | sfx peak {s_peak:.1f} -> gain {g_sfx:+.1f} dB')

    # 3. mix: music ducks ~3 dB under the voice (sidechain), SFX under the voice, no normalisation in amix
    premix = os.path.join(tmp, 'premix.wav')
    ff('-v', 'error', '-i', voice, '-i', music, '-i', sfx_hp, '-filter_complex',
       f"[0]aformat=channel_layouts=stereo,asplit=2[v][key];"
       f"[1]aformat=channel_layouts=stereo,volume={g_music:.2f}dB[m];"
       f"[m][key]sidechaincompress=threshold=0.05:ratio=2:attack=20:release=350:knee=4[md];"
       f"[2]aformat=channel_layouts=stereo,volume={g_sfx:.2f}dB[s];"
       f"[v][md][s]amix=inputs=3:normalize=0:duration=first[out]",
       '-map', '[out]', '-ar', str(SR), premix)

    # 4. two-pass loudness, linear
    out = os.path.join(W, 'mix.wav')
    m1 = loudnorm_measure(premix)
    print('measured   I', m1['input_i'], 'TP', m1['input_tp'], 'LRA', m1['input_lra'])
    r = loudnorm_apply(premix, out, m1)
    if r.get('normalization_type') != 'linear':
        # Peaks too high for a linear gain: raise the mix to the target, limit the peaks
        # (192 kHz, level=false), measure again; repeat until a linear pass fits under -1 dBTP.
        src = premix
        for k in range(5):
            gain = TARGET_I - float(m1['input_i'])
            lim = os.path.join(tmp, f'limited{k}.wav')
            ff('-v', 'error', '-i', src, '-af',
               f'volume={gain:.2f}dB,aresample=192000,alimiter=limit={10 ** ((TARGET_TP - 1.5) / 20):.5f}:level=false:attack=1:release=60,aresample={SR}',
               '-c:a', 'pcm_f32le', lim)
            src, m1 = lim, loudnorm_measure(lim)
            if float(m1['input_tp']) + TARGET_I - float(m1['input_i']) <= TARGET_TP - 0.1:
                break
        r = loudnorm_apply(src, out, m1)
        print(f'limited peaks ({k + 1} round(s)); second pass is', r.get('normalization_type'))

    # 5. verify the delivered file
    f = loudnorm_measure(out)
    sfx_low = low_energy_share(read_mono(sfx_hp))
    mus_rel = m_level + g_music - v_med
    ok = abs(float(f['input_i']) - TARGET_I) <= 0.5 and float(f['input_tp']) <= TARGET_TP and sfx_low < 0.01
    print(json.dumps({'I': f['input_i'], 'TP': f['input_tp'], 'LRA': f['input_lra'], 'normalization': r.get('normalization_type'),
                      'music_vs_speech_dB': round(mus_rel, 1), 'sfx_peak_vs_speech_dB': round(-a.sfx_below, 1),
                      'sfx_energy_below_200Hz': round(sfx_low, 4), 'pass': ok}, indent=1))
    if not ok:
        sys.exit('mix check failed')


if __name__ == '__main__':
    main()
