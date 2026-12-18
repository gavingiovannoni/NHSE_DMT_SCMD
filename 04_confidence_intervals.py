"""95% confidence intervals for Figures 1, 2 and 4 (shaded bands in the figure deck).

Inputs (outputs of the earlier scripts):
  ds/national_fy.json  from 01_variation_build.py  (Figure 1: tier shares, England)
  ds/groups_fy.json    from 01_variation_build.py  (Figure 2: high-efficacy share by centre group)
  out/ratio_fy.json    from 03_ratio_build.py      (Figure 4: teriflunomide : anti-CD20 ratio)

Methods
  Shares: Wilson score interval, treating estimated patients as binomial counts.
  Ratio:  exp(ln R +/- 1.96 * sqrt(1/a + 1/b)), a = teriflunomide, b = anti-CD20 estimated patients
          (Poisson counts).
Both treat estimated patients as exact counts, so they understate the true uncertainty.

Writes ci_fig1.csv, ci_fig2.csv and ci_fig4.csv, plus the stacked-band helper columns used to
draw the shading in Google Sheets (lower bound as an invisible base, then band widths and gaps).

Usage: python 04_confidence_intervals.py [ds_dir] [ratio_dir]
"""
import json, math, sys, csv
Z = 1.96
DS = sys.argv[1] if len(sys.argv) > 1 else 'ds'
RD = sys.argv[2] if len(sys.argv) > 2 else 'out'

def wilson(p, n, z=Z):
    c = (p + z*z/(2*n)) / (1 + z*z/n)
    h = z*math.sqrt(p*(1-p)/n + z*z/(4*n*n)) / (1 + z*z/n)
    return 100*(c-h), 100*(c+h)

def ratio_ci(a, b, z=Z):
    r = a/b; se = math.sqrt(1/a + 1/b)
    return r, math.exp(math.log(r) - z*se), math.exp(math.log(r) + z*se)

def rows(path):
    return json.load(open(path))['rows']

def write(name, header, data):
    with open(name, 'w', newline='') as f:
        w = csv.writer(f); w.writerow(header); w.writerows(data)
    print(f'wrote {name} ({len(data)} rows)')

# Figure 1: tier shares, England
try:
    out = []
    for r in rows(f'{DS}/national_fy.json'):
        n = r['total']
        for tier, k in [('High', 'he'), ('Moderate', 'mod'), ('Platform', 'plat')]:
            lo, hi = wilson(r[k]/100, n)
            out.append([r['fy'], tier, r[k], round(lo, 2), round(hi, 2), round((hi-lo)/2, 2)])
    write('ci_fig1.csv', ['fy', 'tier', 'share_pct', 'lower', 'upper', 'half_width'], out)
    print('max half-width (pp):', max(x[5] for x in out))
except FileNotFoundError as e:
    print('skip Figure 1:', e)

# Figure 2: high-efficacy share by centre group
try:
    g = {}
    for r in rows(f'{DS}/groups_fy.json'):
        if r['group'] == 'Paediatric': continue
        lo, hi = wilson(r['he']/100, r['total'])
        g.setdefault(r['fy'], {})[r['group']] = (r['he'], lo, hi)
    out = []
    for fy, v in sorted(g.items()):
        n_, nlo, nhi = v['Neuroscience centre']; o_, olo, ohi = v['DGH / other acute']
        # stacked-band helpers (other acute band always lies below the NSC band)
        out.append([fy, n_, round(nlo, 1), round(nhi, 1), o_, round(olo, 1), round(ohi, 1),
                    round(olo, 1), round(ohi-olo, 1), round(nlo-ohi, 1), round(nhi-nlo, 1)])
    write('ci_fig2.csv', ['fy', 'nsc', 'nsc_lo', 'nsc_hi', 'other', 'other_lo', 'other_hi',
                          'base', 'other_band', 'gap', 'nsc_band'], out)
except FileNotFoundError as e:
    print('skip Figure 2:', e)

# Figure 4: teriflunomide : anti-CD20 ratio
try:
    g = {}
    for r in rows(f'{RD}/ratio_fy.json'):
        g.setdefault(r['fy'], {})[r['group']] = ratio_ci(r['teri'], r['cd20'])
    out = []
    for fy, v in sorted(g.items()):
        n = v['Neuroscience centre']; e = v['England']; o = v['DGH / other']
        out.append([fy] + [round(x, 4) for x in (*n, *e, *o)] +
                   [round(n[1], 4), round(n[2]-n[1], 4), round(e[1]-n[2], 4), round(e[2]-e[1], 4),
                    round(o[1]-e[2], 4), round(o[2]-o[1], 4)])
    write('ci_fig4.csv', ['fy', 'nsc', 'nsc_lo', 'nsc_hi', 'eng', 'eng_lo', 'eng_hi', 'other', 'other_lo', 'other_hi',
                          'base', 'nsc_band', 'gap1', 'eng_band', 'gap2', 'other_band'], out)
except FileNotFoundError as e:
    print('skip Figure 4:', e)
