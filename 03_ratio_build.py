import json, os, pandas as pd, numpy as np
R = json.load(open('/tmp/work/results.json'))
OUT = '/tmp/work/out'; os.makedirs(OUT, exist_ok=True)
CODE = open('/tmp/work/analyse.py').read()
META = [{'label': 'analyse.py', 'value': CODE, 'type': 'code', 'lang': 'python'},
        {'label': 'build.py', 'value': open('/tmp/work/build.py').read(), 'type': 'code', 'lang': 'python'},
        {'label': 'Input', 'value': 'MS DMT prescribing by NHS trust SCMD, Apr 2021 to Sep 2026 (uploaded workbook), sheets Trust x drug x FY and National monthly'}]
def dump(name, rows):
    json.dump({'rows': rows, 'meta': META}, open(f'{OUT}/{name}.json', 'w'), indent=0)

fy = lambda s: s.replace('FY', '')
T = {r['fy']: r for r in R['trend']}
# trend rows
rows = []
for f, r in T.items():
    for g, lab in [('NSC', 'Neuroscience centre'), ('DGH', 'DGH / other'), ('England', 'England')]:
        rows.append({'fy': fy(f), 'group': lab, 'teri': round(r[g+'_teri'], 1), 'cd20': round(r[g+'_cd20'], 1),
                     'ratio': round(r[g+'_ratio'], 4), 'tshare': round(100*r[g+'_tshare'], 2),
                     'teri_all': round(100*r[g+'_teri_of_all'], 2), 'med': round(r[g+'_median_ratio'], 4),
                     'q1': round(r[g+'_iqr'][0], 4), 'q3': round(r[g+'_iqr'][1], 4), 'n': r[g+'_n'],
                     'mw_p': round(r['mw_p'], 3)})
dump('ratio_fy', rows)
# monthly with centred 3-month rolling ratio
m = pd.DataFrame(R['monthly'])
m['teri3'] = m.teri.rolling(3, center=True, min_periods=2).mean(); m['cd203'] = m.cd20.rolling(3, center=True, min_periods=2).mean()
m['ratio_3m'] = m.teri3 / m.cd203
dump('ratio_monthly', [{'month': r.m, 'teri': round(r.teri), 'cd20': round(r.cd20), 'ratio': round(r.ratio, 4), 'ratio_3m': round(r.ratio_3m, 4)} for r in m.itertuples()])
# trusts
tr = []
for t in R['trusts']:
    traj = R['traj'][t['ods']]
    tr.append({'ods': t['ods'], 'trust': t['name'].replace(' NHS Foundation Trust', '').replace(' NHS Trust', ''), 'group': t['group'],
               'total': t['total'], 'teri': t['teri'], 'cd20': t['cd20'], 'ratio': t['ratio'],
               'tshare': None if t['tshare'] is None else round(100*t['tshare'], 1), 'teri_all': round(100*t['teri_all'], 1),
               'ratio_2122': traj[0], 'flag': t['flag']})
dump('trusts_ratio_2526', tr)
# evidence
ev = [
 {'id': 'icer_ofa', 'source': 'ICER 2023 NMA (Bayesian, 23 RCTs)', 'drug': 'Ofatumumab', 'comparator': 'Placebo', 'rr': 0.29, 'lo': 0.21, 'hi': 0.41},
 {'id': 'icer_ubl', 'source': 'ICER 2023 NMA (Bayesian, 23 RCTs)', 'drug': 'Ublituximab', 'comparator': 'Placebo', 'rr': 0.30, 'lo': 0.21, 'hi': 0.44},
 {'id': 'icer_ocr', 'source': 'ICER 2023 NMA (Bayesian, 23 RCTs)', 'drug': 'Ocrelizumab', 'comparator': 'Placebo', 'rr': 0.31, 'lo': 0.14, 'hi': 0.64},
 {'id': 'icer_rtx', 'source': 'ICER 2023 NMA (Bayesian, 23 RCTs)', 'drug': 'Rituximab', 'comparator': 'Placebo', 'rr': 0.34, 'lo': 0.19, 'hi': 0.58},
 {'id': 'icer_teri', 'source': 'ICER 2023 NMA (Bayesian, 23 RCTs)', 'drug': 'Teriflunomide 14 mg', 'comparator': 'Placebo', 'rr': 0.66, 'lo': 0.54, 'hi': 0.82},
 {'id': 'mol_ofa', 'source': 'Moloney 2024 NMA (frequentist, 15 RCTs)', 'drug': 'Ofatumumab', 'comparator': 'Placebo', 'rr': 0.30, 'lo': 0.22, 'hi': 0.43},
 {'id': 'mol_ubl', 'source': 'Moloney 2024 NMA (frequentist, 15 RCTs)', 'drug': 'Ublituximab', 'comparator': 'Placebo', 'rr': 0.31, 'lo': 0.20, 'hi': 0.47},
 {'id': 'mol_ocr', 'source': 'Moloney 2024 NMA (frequentist, 15 RCTs)', 'drug': 'Ocrelizumab', 'comparator': 'Placebo', 'rr': 0.41, 'lo': 0.30, 'hi': 0.58},
 {'id': 'asc1', 'source': 'ASCLEPIOS I (RCT)', 'drug': 'Ofatumumab', 'comparator': 'Teriflunomide', 'rr': 0.49, 'lo': 0.37, 'hi': 0.65},
 {'id': 'asc2', 'source': 'ASCLEPIOS II (RCT)', 'drug': 'Ofatumumab', 'comparator': 'Teriflunomide', 'rr': 0.42, 'lo': 0.31, 'hi': 0.56},
 {'id': 'ult1', 'source': 'ULTIMATE I (RCT)', 'drug': 'Ublituximab', 'comparator': 'Teriflunomide', 'rr': 0.41, 'lo': 0.27, 'hi': 0.62},
 {'id': 'ult2', 'source': 'ULTIMATE II (RCT)', 'drug': 'Ublituximab', 'comparator': 'Teriflunomide', 'rr': 0.51, 'lo': 0.33, 'hi': 0.78},
 {'id': 'pooled_direct', 'source': 'Pooled direct, fixed-effect (this analysis)', 'drug': 'Anti-CD20', 'comparator': 'Teriflunomide', 'rr': round(R['direct']['rr'], 2), 'lo': round(R['direct']['lo'], 2), 'hi': round(R['direct']['hi'], 2)},
 {'id': 'nma_derived', 'source': 'ICER NMA, mix-weighted (this analysis)', 'drug': 'Anti-CD20', 'comparator': 'Teriflunomide', 'rr': round(R['rr_cd20_vs_teri_nma']['med'], 2), 'lo': round(R['rr_cd20_vs_teri_nma']['lo'], 2), 'hi': round(R['rr_cd20_vs_teri_nma']['hi'], 2)},
]
dump('evidence', ev)
# relapse model scenarios
def row(id_, label, d, unit, nd=2):
    return {'id': id_, 'label': label, 'unit': unit, 'med': round(d['med'], nd), 'lo': round(d['lo'], nd), 'hi': round(d['hi'], nd)}
cq, cg, cge = R['cmp_quart'], R['cmp_group'], R['cmp_group_elig']
mod = [
 row('per_py_nma', 'Per patient-year on teriflunomide instead of anti-CD20 (NMA)', R['excess_per_py']['nma'], 'relapses per patient-year', 3),
 row('per_py_dir', 'Per patient-year on teriflunomide instead of anti-CD20 (direct RCTs)', R['excess_per_py']['direct'], 'relapses per patient-year', 3),
 row('q_pool', 'Highest vs lowest quartile trusts, per 100 patients on teriflunomide or anti-CD20', cq['per100_pool'], 'relapses per 100 patients per year'),
 row('q_all', 'Highest vs lowest quartile trusts, per 100 patients on any DMT', cq['per100_all'], 'relapses per 100 patients per year'),
 row('q_tot', 'Highest-quartile trusts combined, extra relapses a year vs lowest-quartile teriflunomide share', cq['total'], 'relapses per year', 0),
 row('g_pool', 'DGH / other vs neuroscience centres, per 100 patients on teriflunomide or anti-CD20', cg['per100_pool'], 'relapses per 100 patients per year'),
 row('g_all', 'DGH / other vs neuroscience centres, per 100 patients on any DMT', cg['per100_all'], 'relapses per 100 patients per year'),
 row('g_tot', 'All DGH / other trusts combined, extra relapses a year at the neuroscience-centre teriflunomide share', cg['total'], 'relapses per year', 0),
 row('ge_pool', 'Same, excluding partial-capture trusts, per 100 patients on teriflunomide or anti-CD20', cge['per100_pool'], 'relapses per 100 patients per year'),
 row('nat_lowq', 'England, extra relapses a year vs every trust at the lowest-quartile share', R['national_to_lowq']['excess'], 'relapses per year', 0),
 row('nat_all', 'England, all teriflunomide patients vs anti-CD20 (theoretical ceiling)', R['national_all_teri']['excess'], 'relapses per year', 0),
]
dump('relapse_model', mod)
dump('sens_arr', [{'arr': float(a), 'med': round(v['med'], 3), 'lo': round(v['lo'], 3), 'hi': round(v['hi'], 3),
                   'q_med': round(R['sens_quart_arr'][a]['med'], 2) if a in R['sens_quart_arr'] else None}
                  for a, v in R['sens_arr'].items()])
# findings
F = {}
f25, f21, f26 = T['FY2025/26'], T['FY2021/22'], T['FY2026/27']
F.update({
 'nat_ratio_2526': f25['England_ratio'], 'nat_ratio_2122': f21['England_ratio'], 'nat_ratio_2627': f26['England_ratio'],
 'nat_per_teri_2526': 1/f25['England_ratio'], 'nat_per_teri_2122': 1/f21['England_ratio'],
 'nsc_ratio_2526': f25['NSC_ratio'], 'dgh_ratio_2526': f25['DGH_ratio'], 'nsc_ratio_2122': f21['NSC_ratio'], 'dgh_ratio_2122': f21['DGH_ratio'],
 'nsc_ratio_2627': f26['NSC_ratio'], 'dgh_ratio_2627': f26['DGH_ratio'],
 'ratio_x_2526': f25['DGH_ratio']/f25['NSC_ratio'], 'ratio_x_2122': f21['DGH_ratio']/f21['NSC_ratio'],
 'nsc_med_2526': f25['NSC_median_ratio'], 'dgh_med_2526': f25['DGH_median_ratio'], 'mw_p_2526': f25['mw_p'],
 'nsc_n_2526': f25['NSC_n'], 'dgh_n_2526': f25['DGH_n'],
 'teri_2122': f21['England_teri'], 'teri_2526': f25['England_teri'], 'teri_2627': f26['England_teri'],
 'cd20_2122': f21['England_cd20'], 'cd20_2526': f25['England_cd20'],
 'teri_all_nsc_2526': 100*f25['NSC_teri_of_all'], 'teri_all_dgh_2526': 100*f25['DGH_teri_of_all'],
 'elig_nsc_ratio': R['grp_focal']['NSC']['ratio'], 'elig_dgh_ratio': R['grp_focal']['DGH']['ratio'],
 'ppms_nsc': R['ppms']['NSC'], 'ppms_dgh': R['ppms']['DGH'],
 'spokes_n': R['spokes']['n'], 'spokes_teri': R['spokes']['teri'], 'spokes_teri_pct': 100*R['spokes']['teri']/f25['England_teri'],
 'q1': R['quart']['q1'], 'q3': R['quart']['q3'], 'n_elig': R['quart']['n_elig'],
 'hi_ratio': R['quart']['hi']['ratio'], 'lo_ratio': R['quart']['lo']['ratio'], 'hi_tshare': 100*R['quart']['hi']['tshare'], 'lo_tshare': 100*R['quart']['lo']['tshare'],
 'hi_n': R['quart']['hi']['n'], 'lo_n': R['quart']['lo']['n'],
 'hi_nsc_n': sum(1 for t in R['trusts'] if t['name'] in R['quart']['hi']['members'] and t['group'] == 'Neuroscience centre'),
 'lo_nsc_n': sum(1 for t in R['trusts'] if t['name'] in R['quart']['lo']['members'] and t['group'] == 'Neuroscience centre'),
 'hi_pool': R['quart']['hi']['teri'] + R['quart']['hi']['cd20'], 'hi_shifted': cq['shifted'],
 'q_dshare': 100*cq['dshare'],
 'rr_nma': R['rr_cd20_vs_teri_nma']['med'], 'rr_nma_lo': R['rr_cd20_vs_teri_nma']['lo'], 'rr_nma_hi': R['rr_cd20_vs_teri_nma']['hi'],
 'rr_dir': R['direct']['rr'], 'rr_dir_lo': R['direct']['lo'], 'rr_dir_hi': R['direct']['hi'],
 'red_nma': 100*(1-R['rr_cd20_vs_teri_nma']['med']),
 'per_py': R['excess_per_py']['nma']['med'], 'per_py_lo': R['excess_per_py']['nma']['lo'], 'per_py_hi': R['excess_per_py']['nma']['hi'],
 'per_100py': 100*R['excess_per_py']['nma']['med'], 'per_100py_lo': 100*R['excess_per_py']['nma']['lo'], 'per_100py_hi': 100*R['excess_per_py']['nma']['hi'],
 'nnt': 1/R['excess_per_py']['nma']['med'], 'arr_cd20': R['arr_cd20_implied']['med'],
 'q_per100': cq['per100_pool']['med'], 'q_per100_lo': cq['per100_pool']['lo'], 'q_per100_hi': cq['per100_pool']['hi'],
 'q_per100_all': cq['per100_all']['med'], 'q_per100_all_lo': cq['per100_all']['lo'], 'q_per100_all_hi': cq['per100_all']['hi'],
 'q_tot': cq['total']['med'], 'q_tot_lo': cq['total']['lo'], 'q_tot_hi': cq['total']['hi'],
 'g_per100': cg['per100_pool']['med'], 'g_per100_lo': cg['per100_pool']['lo'], 'g_per100_hi': cg['per100_pool']['hi'],
 'g_per100_all': cg['per100_all']['med'], 'g_tot': cg['total']['med'], 'g_tot_lo': cg['total']['lo'], 'g_tot_hi': cg['total']['hi'],
 'g_dshare': 100*cg['dshare'], 'g_shifted': cg['shifted'],
 'ge_per100': cge['per100_pool']['med'],
 'nat_lowq': R['national_to_lowq']['excess']['med'], 'nat_lowq_lo': R['national_to_lowq']['excess']['lo'], 'nat_lowq_hi': R['national_to_lowq']['excess']['hi'],
 'nat_lowq_shift': R['national_to_lowq']['shifted'],
 'nat_all': R['national_all_teri']['excess']['med'], 'nat_all_lo': R['national_all_teri']['excess']['lo'], 'nat_all_hi': R['national_all_teri']['excess']['hi'],
 'per_py_010': R['sens_arr']['0.1']['med'], 'per_py_037': R['sens_arr']['0.37']['med'],
 'q_per100_010': R['sens_quart_arr']['0.1']['med'], 'q_per100_037': R['sens_quart_arr']['0.37']['med'],
})
dump('findings', [{'key': k, 'value': round(float(v), 4)} for k, v in F.items()])
print(len(F), 'findings'); print(json.dumps({k: round(v, 3) for k, v in F.items()}, indent=0))
