"""Subtitle file from the voice timeline, in the same chunks the video shows.
usage: python3 srt.py <workdir>  ->  <workdir>/prime-promo.he.srt"""
import json, re, sys, os
W = sys.argv[1]
tl = json.load(open(os.path.join(W, 'timeline.json'), encoding='utf8'))
def ts(t):
    ms = int(round(t * 1000)); h, ms = divmod(ms, 3600000); m, ms = divmod(ms, 60000); s, ms = divmod(ms, 1000)
    return f'{h:02}:{m:02}:{s:02},{ms:03}'
CAP_WORDS, CAP_CHARS = 4, 18
def cap_len(ws): return len(' '.join(x['w'] for x in ws))
def split_phrase(ws):
    """Same split as comp.html: fewest chunks within 4 words / 18 characters, balanced."""
    n, cur = 0, []
    for w in ws:
        if cur and (len(cur) >= CAP_WORDS or cap_len(cur + [w]) > CAP_CHARS): n += 1; cur = []
        cur.append(w)
    n += 1
    def best(i, k):
        if k == 1: return (cap_len(ws[i:]), [ws[i:]]) if len(ws) - i <= CAP_WORDS else (float('inf'), [])
        r = (float('inf'), [])
        for j in range(i + 1, min(i + CAP_WORDS, len(ws) - k + 1) + 1):
            m, parts = best(j, k - 1); v = max(cap_len(ws[i:j]), m)
            if v < r[0]: r = (v, [ws[i:j]] + parts)
        return r
    return best(0, n)[1]
cues = []
for l in tl['lines']:
    toks = l['text'].split()
    words = [{**w, 'w': toks[i] if i < len(toks) else w['w']} for i, w in enumerate(l['words'])]
    phrases, cur = [], []
    for i, w in enumerate(words):
        cur.append(w)
        if re.search(r'[.,!?]$', w['w']) or i == len(words) - 1: phrases.append(cur); cur = []
    for ph in phrases:
        for c in split_phrase(ph):
            i = words.index(c[-1])
            end = words[i + 1]['t'] if i + 1 < len(words) else l['end']
            cues.append((c[0]['t'], end, ' '.join(x['w'] for x in c)))
open(os.path.join(W, 'prime-promo.he.srt'), 'w', encoding='utf8').write(''.join(f'{i + 1}\n{ts(a)} --> {ts(b)}\n{t}\n\n' for i, (a, b, t) in enumerate(cues)))
print(len(cues), 'cues')
