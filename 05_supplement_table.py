"""Supplementary table S4: trust-level high-efficacy share, 2025/26, with Wilson 95% CIs and z.

Input: ds/trusts_2526.json from 01_variation_build.py.
Output: supplement_table_S4.md (Markdown table) and supplement_table_S4.csv.

z is each trust's standardised deviation from the pooled share p0 (the funnel-plot statistic);
|z| > 1.96 and > 3.09 lie outside the 95% and 99.8% limits. Intervals and z treat estimated
patients as counts.

Usage: python 05_supplement_table.py [ds_dir]
"""
import json, math, sys, csv
DS = sys.argv[1] if len(sys.argv) > 1 else 'ds'
Z = 1.96
T = json.load(open(f'{DS}/trusts_2526.json'))['rows']
p0 = sum(t['high'] for t in T) / sum(t['total'] for t in T)

def wilson(p, n):
    c = (p + Z*Z/(2*n)) / (1 + Z*Z/n)
    h = Z*math.sqrt(p*(1-p)/n + Z*Z/(4*n*n)) / (1 + Z*Z/n)
    return max(0, 100*(c-h)), min(100, 100*(c+h))

fmt = lambda v: '–' if v is None else f'{v:.1f}'
hdr = ['ODS', 'Trust', 'Group', 'Est. patients', 'High-efficacy % (95% CI)', 'Platform %', 'z',
       'Ofatumumab % of anti-CD20', 'SC % of natalizumab', 'Cladribine % of high-efficacy', 'Capture flag']
out = []
for t in sorted(T, key=lambda t: (t['group'] != 'Neuroscience centre', t['trust'])):
    lo, hi = wilson(t['he']/100, t['total'])
    out.append([t['ods'], t['trust'], 'Neuroscience centre' if t['group'] == 'Neuroscience centre' else 'Other acute',
                f"{t['total']:,.0f}", f"{t['he']:.1f} ({lo:.1f} to {hi:.1f})", fmt(t['plat']), fmt(t['z']),
                fmt(t['ofa_cd20']), fmt(t['natsc']), fmt(t['clad_he']), t['flag'].replace('Partial capture: ', '')])
with open('supplement_table_S4.csv', 'w', newline='') as f:
    w = csv.writer(f); w.writerow(hdr); w.writerows(out)
md = ['| ' + ' | '.join(hdr) + ' |', '|' + '---|'*len(hdr)] + ['| ' + ' | '.join(r) + ' |' for r in out]
open('supplement_table_S4.md', 'w').write('\n'.join(md) + '\n')
print(f'{len(out)} trusts; pooled share p0 = {100*p0:.1f}%')
