"""calendar.json (GitHub contribution calendar) + sprite sheets -> dist/noks-dark.svg, dist/noks-light.svg

Noks runs along the top of the graph, stops in the middle to look around, lights up the days he passes,
sits down, waves, waits, then runs back and turns the lights off. Standard library only.
Usage: python noks/build.py calendar.json dist
"""
import base64, json, pathlib, sys

CELL, STEP, CAT_W, CAT_H, MARGIN = 11, 14, 72, 78, 34
# One loop, in seconds. LOOP has to be a multiple of every cycle in MOVES, or later loops start mid-move.
LOOP, STOP_A, STOP_B, END, WAVE_A, WAVE_B, BACK_A, BACK_B = 28.8, 5.04, 7.44, 13.2, 14.8, 16.0, 19.84, 26.4
# name: (row in the sheet, frames, seconds per cycle, [visible from, to])
MOVES = {
    'run': (0, 8, .72, [(0, STOP_A), (STOP_B, END)]),
    'look': (5, 8, 2.4, [(STOP_A, STOP_B)]),
    'sit': (2, 6, 1.6, [(END, WAVE_A)]),
    'wave': (4, 4, 1.2, [(WAVE_A, WAVE_B)]),
    'wait': (3, 6, 1.92, [(WAVE_B, BACK_A)]),
    'back': (1, 8, .6, [(BACK_A, BACK_B)]),
    'rest': (5, 8, 2.4, [(BACK_B, LOOP)]),
}
COLORS = {'dark': ['#161b22', '#0f4a5a', '#177a92', '#25b3cf', '#7ff0ff'], 'light': ['#ebedf0', '#b5e6f0', '#62c4d8', '#1f93ad', '#0b5a6e']}

here, out = pathlib.Path(__file__).parent, pathlib.Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
calendar = json.loads(pathlib.Path(sys.argv[1]).read_text(encoding='utf-8'))['data']['user']['contributionsCollection']['contributionCalendar']
weeks = calendar['weeks']
n = len(weeks)
counts = sorted(d['contributionCount'] for w in weeks for d in w['contributionDays'] if d['contributionCount'])
cuts = [counts[int(len(counts) * q)] for q in (.25, .5, .75)] if counts else [1, 1, 1]   # quartiles: one record day does not dim the rest
level = lambda c: 1 + sum(c >= k for k in cuts) if c else 0
first = next((i for i, w in enumerate(weeks) if any(d['contributionCount'] for d in w['contributionDays'])), 0)
stop = first - 1 if abs(first - n // 2) <= 4 else n // 2                                  # the middle, or right before the first active week if it is close
W, H = 2 * MARGIN + n * STEP - (STEP - CELL), CAT_H + 7 * STEP + 6
x0, xs, x1 = (MARGIN + i * STEP + CELL / 2 - CAT_W / 2 for i in (0, stop, n - 1))
pct = lambda t: f'{100 * t / LOOP:.2f}%'


def visible(name, windows):
    s = f'@keyframes {name}{{0%{{opacity:{int(windows[0][0] == 0)}}}'
    for a, b in windows:
        if a: s += f'{pct(a - .001)}{{opacity:0}}{pct(a)}{{opacity:1}}'
        if b < LOOP: s += f'{pct(b - .001)}{{opacity:1}}{pct(b)}{{opacity:0}}'
    return s + f'100%{{opacity:{int(windows[-1][1] == LOOP)}}}}}'


for name, m in MOVES.items():
    assert abs(LOOP / m[2] - round(LOOP / m[2])) < 1e-6, name
for theme, colors in COLORS.items():
    css = [f'.k{i}{{fill:{c}}}' for i, c in enumerate(colors)]
    css.append(f'@keyframes go{{0%{{transform:translateX({x0}px)}}{pct(STOP_A)},{pct(STOP_B)}{{transform:translateX({xs}px)}}'
               f'{pct(END)},{pct(BACK_A)}{{transform:translateX({x1}px)}}{pct(BACK_B)},100%{{transform:translateX({x0}px)}}}}.cat{{animation:go {LOOP}s linear infinite}}.s,.t{{opacity:0}}')
    cat = grid = ''
    for name, (row, frames, cycle, windows) in MOVES.items():
        css.append(visible('v-' + name, windows) + f'@keyframes f-{name}{{to{{transform:translateX({-frames * 96}px)}}}}'
                   f'.{name}{{animation:v-{name} {LOOP}s step-end infinite}}.{name} use{{animation:f-{name} {cycle}s steps({frames}) {windows[0][0]}s infinite}}')
        cat += f'<g class="s {name}"><svg width="{CAT_W}" height="{CAT_H}" viewBox="0 {row * 104} 96 104"><use href="#a"/></svg></g>'
    for i, w in enumerate(weeks):
        on = STOP_A * i / stop if i <= stop else STOP_B + (END - STOP_B) * (i - stop) / (n - 1 - stop)
        off = BACK_A + (BACK_B - BACK_A) * (n - 1 - i) / (n - 1)
        x = MARGIN + i * STEP
        lit = ''
        for d in w['contributionDays']:
            box = f'x="{x}" y="{CAT_H + 4 + d["weekday"] * STEP}" width="{CELL}" height="{CELL}" rx="2"'
            grid += f'<rect class="k0" {box}/>'
            if d['contributionCount']: lit += f'<rect class="k{level(d["contributionCount"])}" {box}/>'
        if lit:
            a, b = max(on, .01), min(off, LOOP - .5)
            css.append(f'@keyframes t{i}{{0%,{pct(a)}{{opacity:0;transform:translateY(0)}}{pct(a + .12)}{{opacity:1;transform:translateY(3px)}}'
                       f'{pct(a + .4)},{pct(b)}{{opacity:1;transform:translateY(0)}}{pct(b + .35)},100%{{opacity:0;transform:translateY(0)}}}}.t{i}{{animation:t{i} {LOOP}s linear infinite}}')
            grid += f'<g class="t t{i}">{lit}</g>'
    css.append(f'@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}.t,.sit{{opacity:1}}.cat{{transform:translateX({x1}px)}}}}')
    sheet = base64.b64encode((here / f'cat-{theme}.png').read_bytes()).decode()
    (out / f'noks-{theme}.svg').write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="Noks, a black cat, lights up my contribution graph">'
        f'<style>{"".join(css)}</style><defs><image id="a" width="768" height="624" href="data:image/png;base64,{sheet}"/></defs>{grid}<g class="cat">{cat}</g></svg>', encoding='utf-8')
print(calendar['totalContributions'], 'contributions,', n, 'weeks, stop at week', stop)
