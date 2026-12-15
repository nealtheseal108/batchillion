"""Rebuild tools/candidates.json from the season stats CSVs. Run on Neal's Mac whenever new stats arrive:

    python3 tools/refresh_candidates.py ~/Downloads/BatCH26-27-stats-2026-12-14.csv ~/Downloads/BatCH25-26-stats-2026-12-14.csv

(this season's CSV first, last season's second; both come from the UltiAnalytics export, no login:
https://www.ultianalytics.com/rest/view/team/<id>/stats/export, 2026-27 = 6473249511702528, 2025-26 = 6184022714613760)
then commit tools/candidates.json. Before a refresh, move SEASONS['cur']['recent_from'] in statlib.py to the day after the
last game in the previous CSV, so daily_sheet.py puts the new games first. The CSVs stay on the Mac (the repo is public). The daily workflow reads only
candidates.json. Standard library only.

This season's questions keep their old ids. Last season's ids start "ls-" and the two seasons added together "both-";
each of those carries "basis" ("last" or "both"), and "bases" holds the points played and pt_fame that basis is tiered
and capped with (last season's own minutes for last-season questions, both seasons' for combined ones).
"""
import json, os, sys, datetime
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from statlib import candidates, banned, read, SEASONS, SLUG

if len(sys.argv) not in (2, 3):
    sys.exit(__doc__)
cur, last = sys.argv[1], (sys.argv[2] if len(sys.argv) == 3 else None)
C, PP, PTF, RECENT = candidates(cur, 'cur')
out = {'generated': datetime.date.today().isoformat(), 'points': PP, 'pt_fame': PTF, 'bases': {}, 'candidates': []}
runs = [('cur', C, RECENT)]
if last:
    CL, PPL, PTFL, _ = candidates(last, 'last')
    CB, PPB, PTFB, _ = candidates(None, 'both', rows=read(cur, 'cur') + read(last, 'last'))
    out['bases'] = {'last': {'points': PPL, 'pt_fame': PTFL, 'season': SEASONS['last']['phrase']},
                    'both': {'points': PPB, 'pt_fame': PTFB, 'season': SEASONS['both']['phrase']}}
    # A combined question about one teammate ("caught a pass from X, both seasons") only makes sense if X played both.
    two = {SLUG(n) for n in PP if n in PPL}
    ABOUT = {'from', 'to', 'oline-from', 'oline-to', 'dline-from', 'dline-to', 'goalfrom', 'linemate', 'break-with'}   # keys end in "-<player>"
    CB = {k: c for k, c in CB.items() if c[4] not in ABOUT or k.split('-', 1)[1] in two}
    runs += [('last', CL, set()), ('both', CB, set())]
for basis, CC, recent in runs:
    pre = SEASONS[basis].get('prefix', '')
    for k, (short, text, vals, ratio, concept, game, tour, parts, nf) in sorted(CC.items()):
        if banned(k) or not vals: continue
        if 'scored' in text: raise SystemExit(f'{k}: say "caught a goal"/"threw an assist", never "scored"')
        c = {'id': pre + k, 'short': short, 'text': text, 'concept': concept, 'game': pre + game if game else '', 'tour': pre + tour if tour else '',
             'ratio': ratio, 'values': vals}
        if parts: c['parts'], c['nf'] = parts, nf
        if basis != 'cur': c['basis'] = basis
        if k in recent: c['recent'] = True
        out['candidates'].append(c)
json.dump(out, open(os.path.join(HERE, 'candidates.json'), 'w'), indent=1, sort_keys=True)
for basis in ('cur', 'last', 'both'):
    cs = [c for c in out['candidates'] if c.get('basis', 'cur') == basis]
    if cs: print(f"{basis}: {len(cs)} questions, {sum(1 for c in cs if 10 <= len(c['values']) <= 19)} with 10-19 answers"
                  + (f", {sum(1 for c in cs if c.get('recent'))} about games since {SEASONS['cur']['recent_from']}" if basis == 'cur' else ''))
print(f"wrote tools/candidates.json: {len(out['candidates'])} questions")
