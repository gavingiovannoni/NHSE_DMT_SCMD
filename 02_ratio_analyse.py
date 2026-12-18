import pandas as pd, numpy as np, json
from scipy import stats

WB = '/tmp/data/wb.xlsx'
d = pd.read_excel(WB, 'Trust x drug x FY')
d.columns = ['fy','ods','trust','drug','cls','tier','cost','py','courses','pts']
names = pd.read_excel(WB, 'Trusts'); names.columns = ['ods','name','st']
names = names.set_index('ods').name

MERGE = {'RXH':'RYR','RD3':'R0D','RDZ':'R0D','RDD':'RAJ','RQ8':'RAJ','RGQ':'RDE','RBA':'RH5','RA4':'RH5',
         'RLN':'R0B','RE9':'R0B','RNL':'RNN','RBZ':'RH8','RM2':'R0A','RW3':'R0A','RQ6':'REM','RR1':'RRK','RW6':'RM3'}
NSC = set('RRV RYJ RJ7 RJZ R1H RF4 RHM RVJ RK9 RTH RGT RX1 RWE RHQ RR8 RWA RTD RTR RM3 RET RXN RRK RJE RKB RYR'.split())
PAED = {'RP4','RBS','RQ3'}
assert len(NSC) == 25
d['ods'] = d.ods.replace(MERGE)
d = d[~d.ods.isin(PAED)]

CD20 = ['Ocrelizumab (IV)','Ocrelizumab (SC)','Ofatumumab','Ublituximab']
ORALS = ['Teriflunomide','Dimethyl fumarate','Diroximel fumarate','Fingolimod','Siponimod','Ozanimod','Ponesimod','Cladribine']

def wide(df):
    w = df.pivot_table(index=['fy','ods'], columns='drug', values='pts', aggfunc='sum').fillna(0)
    out = pd.DataFrame(index=w.index)
    out['teri'] = w.get('Teriflunomide', 0)
    out['ocr'] = w[['Ocrelizumab (IV)','Ocrelizumab (SC)']].sum(axis=1)
    out['ofa'] = w.get('Ofatumumab', 0)
    out['ubl'] = w.get('Ublituximab', 0)
    out['cd20'] = out.ocr + out.ofa + out.ubl
    out['total'] = w.sum(axis=1)
    out['orals'] = w[[c for c in ORALS if c in w]].sum(axis=1)
    return out.reset_index()

w = wide(d)
w['group'] = np.where(w.ods.isin(NSC), 'Neuroscience centre', 'DGH / other')
w['name'] = w.ods.map(names)
# capture flags per trust-year: infusions-only (orals <5% of total) or no anti-CD20 at all
w['flag'] = np.where(w.orals < 0.05*w.total, 'Infusions only',
             np.where(w.cd20 == 0, 'No anti-CD20 recorded', ''))
w['pool'] = w.teri + w.cd20
w['ratio'] = np.where(w.cd20 > 0, w.teri / w.cd20.replace(0, np.nan), np.nan)
w['tshare'] = w.teri / w.pool.replace(0, np.nan)

FYS = sorted(w.fy.unique())
MIN_POOL = 30  # min est. patients on teri + anti-CD20 for trust-level comparisons

def eligible(df):
    return df[(df.pool >= MIN_POOL) & (df.flag == '') & (df.total >= 50)]

res = {'fys': FYS}
# national + group trend
trend = []
for fy in FYS:
    x = w[w.fy == fy]
    row = {'fy': fy}
    for g, gx in [('England', x), ('NSC', x[x.group=='Neuroscience centre']), ('DGH', x[x.group=='DGH / other'])]:
        row[g+'_teri'] = gx.teri.sum(); row[g+'_cd20'] = gx.cd20.sum(); row[g+'_total'] = gx.total.sum()
        row[g+'_ratio'] = gx.teri.sum()/gx.cd20.sum()
        row[g+'_tshare'] = gx.teri.sum()/(gx.teri.sum()+gx.cd20.sum())
        row[g+'_teri_of_all'] = gx.teri.sum()/gx.total.sum()
        e = eligible(gx)
        row[g+'_median_ratio'] = float(e.ratio.median()); row[g+'_n'] = len(e)
        row[g+'_iqr'] = [float(e.ratio.quantile(.25)), float(e.ratio.quantile(.75))]
    e = eligible(x)
    a = e[e.group=='Neuroscience centre'].ratio; b = e[e.group=='DGH / other'].ratio
    row['mw_p'] = float(stats.mannwhitneyu(a, b).pvalue)
    trend.append(row)
res['trend'] = trend

# national monthly ratio
nm = pd.read_excel(WB, 'National monthly')
nm['cd20'] = nm[CD20].sum(axis=1)
res['monthly'] = [{'m': str(r.Month)[:7], 'teri': float(r.Teriflunomide), 'cd20': float(r.cd20),
                   'ratio': float(r.Teriflunomide/r.cd20)} for r in nm.itertuples()]

# trust table, focal year FY2025/26
FOCAL = 'FY2025/26'
x = w[w.fy == FOCAL].copy()
x = x[x.total >= 50].sort_values('ratio', ascending=False)
res['trusts'] = [{'ods': r.ods, 'name': r.name, 'group': r.group, 'teri': round(r.teri,1), 'cd20': round(r.cd20,1),
                  'total': round(r.total,1), 'ratio': None if pd.isna(r.ratio) else round(r.ratio,3),
                  'tshare': None if pd.isna(r.tshare) else round(r.tshare,4), 'flag': r.flag,
                  'teri_all': round(r.teri/r.total,4)} for r in x.itertuples()]
# trust ratio trajectories (eligible trusts in focal yr)
traj = {}
for ods in x.ods:
    t = w[w.ods == ods].set_index('fy')
    traj[ods] = [None if (fy not in t.index or pd.isna(t.loc[fy,'ratio'])) else round(float(t.loc[fy,'ratio']),3) for fy in FYS]
res['traj'] = traj

# quartiles in focal year among eligible trusts
e = eligible(w[w.fy == FOCAL]).copy()
q1, q3 = e.ratio.quantile(.25), e.ratio.quantile(.75)
hi = e[e.ratio >= q3]; lo = e[e.ratio <= q1]
def grp(df):
    return dict(n=len(df), teri=float(df.teri.sum()), cd20=float(df.cd20.sum()), ocr=float(df.ocr.sum()),
                ofa=float(df.ofa.sum()), ubl=float(df.ubl.sum()), total=float(df.total.sum()),
                tshare=float(df.teri.sum()/df.pool.sum()), ratio=float(df.teri.sum()/df.cd20.sum()),
                teri_all=float(df.teri.sum()/df.total.sum()), cd20_all=float(df.cd20.sum()/df.total.sum()),
                members=list(df.sort_values('ratio', ascending=False).name))
res['quart'] = {'q1': float(q1), 'q3': float(q3), 'hi': grp(hi), 'lo': grp(lo), 'n_elig': len(e)}
res['grp_focal'] = {'NSC': grp(e[e.group=='Neuroscience centre']), 'DGH': grp(e[e.group=='DGH / other'])}
res['grp_focal_all'] = {'NSC': grp(w[(w.fy==FOCAL)&(w.group=='Neuroscience centre')]),
                        'DGH': grp(w[(w.fy==FOCAL)&(w.group=='DGH / other')])}
res['nat_focal'] = grp(w[w.fy==FOCAL])
# PPMS sensitivity: assume 15% of ocrelizumab is for PPMS
def ppms(df, f=0.15):
    cd = df.cd20.sum() - f*df.ocr.sum(); return float(df.teri.sum()/cd)
res['ppms'] = {'NSC': ppms(w[(w.fy==FOCAL)&(w.group=='Neuroscience centre')]), 'DGH': ppms(w[(w.fy==FOCAL)&(w.group=='DGH / other')])}

# ---------------- relapse model ----------------
rng = np.random.default_rng(20261215)
N = 200_000
def ln_sample(est, lo, hi, n=N):
    se = (np.log(hi)-np.log(lo))/3.92
    return np.exp(rng.normal(np.log(est), se, n))
# ICER 2023 NMA, ARR rate ratios vs placebo (McKenna et al., JMCP 2023)
rr_teri = ln_sample(0.66, 0.54, 0.82)
rr_ocr = ln_sample(0.31, 0.14, 0.64)
rr_ofa = ln_sample(0.29, 0.21, 0.41)
rr_ubl = ln_sample(0.30, 0.21, 0.44)
# baseline ARR on teriflunomide (contemporary trial arms 0.18–0.25): lognormal 0.22, 95% 0.15–0.32
arr_teri = ln_sample(0.22, 0.15, 0.32)

def rr_mix(g):
    tot = g['ocr']+g['ofa']+g['ubl']
    return (g['ocr']*rr_ocr + g['ofa']*rr_ofa + g['ubl']*rr_ubl)/tot/rr_teri

# direct head-to-head pooled (ASCLEPIOS I/II, ULTIMATE I/II), fixed-effect IVW on log scale
trials = [(0.49,0.37,0.65),(0.42,0.31,0.56),(0.41,0.27,0.62),(0.51,0.33,0.78)]
lw = [(np.log(e), ((np.log(h)-np.log(l))/3.92)**-2) for e,l,h in trials]
pooled = sum(a*b for a,b in lw)/sum(b for a,b in lw); pse = sum(b for a,b in lw)**-0.5
res['direct'] = {'rr': float(np.exp(pooled)), 'lo': float(np.exp(pooled-1.96*pse)), 'hi': float(np.exp(pooled+1.96*pse))}
rr_direct = np.exp(rng.normal(pooled, pse, N))

def summ(a):
    return {'med': float(np.median(a)), 'lo': float(np.percentile(a,2.5)), 'hi': float(np.percentile(a,97.5))}

nat = res['nat_focal']
rrn = rr_mix(nat)
res['rr_cd20_vs_teri_nma'] = summ(rrn)
per_py = arr_teri*(1-rrn); per_py_d = arr_teri*(1-rr_direct)
res['excess_per_py'] = {'nma': summ(per_py), 'direct': summ(per_py_d)}
res['arr_cd20_implied'] = summ(arr_teri*rrn)
# alt baseline ARR (TEMSO-era 0.37)
res['excess_per_py_temso'] = summ(0.37*(1-rrn))

def compare(h, l):
    rr = rr_mix(h)
    dshare = h['tshare'] - l['tshare']          # extra teri share within teri+CD20 pool
    d_all = h['teri_all'] - l['teri_all']       # extra teri per DMT-treated patient
    shifted = dshare*(h['teri']+h['cd20'])       # patients who would be on CD20 at the low-ratio share
    ex100_pool = 100*dshare*arr_teri*(1-rr)
    ex100_all = 100*d_all*arr_teri*(1-rr)
    tot = shifted*arr_teri*(1-rr)
    return {'dshare': float(dshare), 'd_all': float(d_all), 'shifted': float(shifted),
            'per100_pool': summ(ex100_pool), 'per100_all': summ(ex100_all), 'total': summ(tot),
            'per100_pool_direct': summ(100*dshare*arr_teri*(1-rr_direct)),
            'per100_all_direct': summ(100*d_all*arr_teri*(1-rr_direct)),
            'total_direct': summ(shifted*arr_teri*(1-rr_direct)),
            'nnt_like': float(1/np.median(arr_teri*(1-rr)))}
res['cmp_quart'] = compare(res['quart']['hi'], res['quart']['lo'])
res['cmp_group'] = compare(res['grp_focal_all']['DGH'], res['grp_focal_all']['NSC'])
res['cmp_group_elig'] = compare(res['grp_focal']['DGH'], res['grp_focal']['NSC'])
# national upper bound: every teriflunomide patient on anti-CD20
res['national_all_teri'] = {'teri': nat['teri'], 'excess': summ(nat['teri']*arr_teri*(1-rrn))}
# national: if every trust matched the low-quartile teri share
lo_share = res['quart']['lo']['tshare']
x = w[(w.fy==FOCAL)&(w.total>=50)&(w.flag=='')]
shift = ((x.tshare - lo_share).clip(lower=0)*x.pool).sum()
res['national_to_lowq'] = {'shifted': float(shift), 'excess': summ(shift*arr_teri*(1-rrn))}

json.dump(res, open('/tmp/work/results.json','w'), indent=1, default=float)
w.to_csv('/tmp/work/trust_year.csv', index=False)
print(json.dumps({k:v for k,v in res.items() if k not in ('monthly','trusts','traj')}, indent=1, default=float))

# extra sensitivities on baseline ARR
res['sens_arr'] = {str(a): summ(a*(1-rrn)) for a in (0.10, 0.15, 0.22, 0.30, 0.37)}
res['sens_quart_arr'] = {str(a): summ(100*res['cmp_quart']['dshare']*a*(1-rr_mix(res['quart']['hi']))) for a in (0.10,0.22,0.37)}
# spoke trusts: teri recorded with no anti-CD20 at all
sp = w[(w.fy==FOCAL)&(w.flag=='No anti-CD20 recorded')]
res['spokes'] = {'n': len(sp), 'teri': float(sp.teri.sum()), 'total': float(sp.total.sum())}
json.dump(res, open('/tmp/work/results.json','w'), indent=1, default=float)
print(res['sens_arr'], res['sens_quart_arr'], res['spokes'])
