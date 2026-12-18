"""Variation analysis (high-efficacy share by trust, centre type and year).

Script as run for the MS DMT prescribing report (14 Dec 2026); recovered verbatim from the
report's dataset metadata. Produces the JSON datasets behind Figures 1-3, Table 2 and the
trust-level table in the supplementary file.

Input: the source workbook "MS DMT prescribing by NHS trust SCMD, Apr 2021 to Sep 2026.xlsx"
(sheets 'Trust x drug x FY' and 'National monthly'). Set X below to its path.
"""
import pandas as pd, numpy as np, json, os, math
from scipy import stats
X='/tmp/data/dmt.xlsx'; OUT='/tmp/work/ds'; os.makedirs(OUT,exist_ok=True)
CODE=open(__file__).read()
d=pd.read_excel(X,sheet_name='Trust x drug x FY')
d.columns=['FY','ODS','Trust','Drug','Class','Tier','Cost','PY','Courses','P']
nm=d.drop_duplicates('ODS').set_index('ODS').Trust.to_dict()
merge={'RXH':'RYR','RBZ':'RH8','RLN':'R0B','RE9':'R0B','RQ8':'RAJ','RDD':'RAJ','RGQ':'RDE','RD3':'R0D','RDZ':'R0D',
 'RBA':'RH5','RNL':'RNN','RM2':'R0A','RW3':'R0A','RQ6':'REM','RR1':'RRK','RW6':'RM3','RA4':'RH5'}
d['ODS']=d.ODS.replace(merge); d['Trust']=d.ODS.map(nm)
NSC=['RRV','RYJ','RJ7','RJZ','R1H','RF4','RHM','RVJ','RK9','RTH','RGT','RX1','RWE','RHQ','RR8','RWA','RTD','RTR','RM3','RET','RXN','RRK','RJE','RKB','RYR']
PAED=['RP4','RBS','RQ3']
grp=lambda o:'Neuroscience centre' if o in NSC else ('Paediatric' if o in PAED else 'DGH / other acute')
d['Group']=d.ODS.map(grp)
fys=sorted(d.FY.unique()); FYL={f:f.replace('FY','') for f in fys}
def r(x,n=1):
    return None if x is None or (isinstance(x,float) and (math.isnan(x) or math.isinf(x))) else round(float(x),n)
def _c(o):
    if isinstance(o,dict): return {k:_c(v) for k,v in o.items()}
    if isinstance(o,list): return [_c(v) for v in o]
    if isinstance(o,(float,np.floating)): return None if (math.isnan(o) or math.isinf(o)) else float(o)
    if isinstance(o,np.integer): return int(o)
    return o
def save(name,rows,desc):
    rows=_c(rows)
    json.dump({'rows':rows,'meta':[{'label':'build.py','value':CODE,'type':'code','lang':'python'},{'label':'Input','value':'MS DMT prescribing by NHS trust SCMD, Apr 2021 to Sep 2026 1.xlsx (sheet: Trust x drug x FY)'},{'label':'Note','value':desc}]},open(f'{OUT}/{name}.json','w'),allow_nan=False)
HIGH=d[d.Tier=='High'].Drug.unique().tolist()
F={}  # findings
# ---------- national FY
irt=d[d.Drug.isin(['Cladribine','Alemtuzumab'])].pivot_table(index='FY',values='P',aggfunc='sum')['P']
nat=[]
for i,f in enumerate(fys):
    g=d[d.FY==f]; t=g.P.sum(); h=g[g.Tier=='High'].P.sum()
    row=dict(fy=FYL[f],high=r(h,0),moderate=r(g[g.Tier=='Moderate'].P.sum(),0),platform=r(g[g.Tier=='Platform'].P.sum(),0),total=r(t,0),
      he=r(100*h/t),mod=r(100*g[g.Tier=='Moderate'].P.sum()/t),plat=r(100*g[g.Tier=='Platform'].P.sum()/t),
      he_no_clad=r(100*g[g.Drug.isin([x for x in HIGH if x!='Cladribine'])].P.sum()/t),
      he_s1p=r(100*g[g.Drug.isin(HIGH+['Fingolimod','Ozanimod','Ponesimod'])].P.sum()/t),
      cost_m=r(g.Cost.sum()/1e6*(2 if f=='FY2026/27' else 1),1))
    if i>=3:
        prev=irt[fys[i-3:i+1]].sum()/2; cur=irt[f]
        row['he_irt']=r(100*(h-cur+prev)/(t-cur+prev))
    nat.append(row)
save('national_fy',nat,'England totals of estimated patients on treatment (annualised) by efficacy tier and financial year, with sensitivity classifications. FY2026/27 = Apr-Sep 2026 annualised; cost_m for FY2026/27 doubled to annualise.')
for row in nat:
    k=row['fy'].replace('/','_'); F[f'he_{k}']=row['he']; F[f'tot_{k}']=row['total']; F[f'plat_{k}']=row['plat']; F[f'mod_{k}']=row['mod']
    F[f'cost_{k}']=row['cost_m']
    for s in ['he_no_clad','he_s1p','he_irt']:
        if s in row: F[f'{s}_{k}']=row[s]
# ---------- monthly
m=pd.read_excel(X,sheet_name='National monthly')
tier=d.drop_duplicates('Drug').set_index('Drug').Tier.to_dict()
mon=[]
cols=[c for c in m.columns if c in tier]
for _,rw in m.iterrows():
    tot=sum(rw[c] for c in cols); h=sum(rw[c] for c in cols if tier[c]=='High'); p=sum(rw[c] for c in cols if tier[c]=='Platform')
    mon.append(dict(month=rw['Month'].strftime('%Y-%m'),total=r(tot,0),he=r(100*h/tot),plat=r(100*p/tot),mod=r(100*(tot-h-p)/tot)))
mm=pd.DataFrame(mon);
for c in ['he','plat','mod']: mm[c+'_3m']=mm[c].rolling(3,center=True,min_periods=1).mean().round(1)
save('national_monthly',mm.to_dict('records'),'England, monthly: share of estimated patients (annualised monthly issues) by tier, plus centred 3-month rolling mean. From the workbook sheet National monthly.')
# ---------- drugs
dr=d.pivot_table(index=['Drug','Class','Tier'],columns='FY',values='P',aggfunc='sum').fillna(0)
tot=d.groupby('FY').P.sum()
drows=[]
for (dg,cl,ti),v in dr.iterrows():
    row=dict(drug=dg,cls=cl,tier=ti)
    for f in fys: row[FYL[f]]=r(v[f],0); row['s'+FYL[f]]=r(100*v[f]/tot[f])
    drows.append(row)
drows.sort(key=lambda x:-x['2025/26'])
save('drugs_fy',drows,'England estimated patients on each drug by financial year (annualised) and share of all DMT-treated (s-prefixed columns, %).')
D={x['drug']:x for x in drows}
def dv(dg,f): return D[dg][f]
ocr={f:dv('Ocrelizumab (IV)',f)+dv('Ocrelizumab (SC)',f) for f in FYL.values()}
nat_={f:dv('Natalizumab (IV)',f)+dv('Natalizumab (SC)',f) for f in FYL.values()}
F['ofa_2526']=dv('Ofatumumab','2025/26'); F['ocr_2526']=ocr['2025/26']; F['ocrsc_pct_2526']=r(100*dv('Ocrelizumab (SC)','2025/26')/ocr['2025/26'])
F['ocrsc_pct_2627']=r(100*dv('Ocrelizumab (SC)','2026/27')/ocr['2026/27'])
F['natsc_pct_2526']=r(100*dv('Natalizumab (SC)','2025/26')/nat_['2025/26']); F['natsc_pct_2122']=r(100*dv('Natalizumab (SC)','2021/22')/nat_['2021/22'])
F['natsc_pct_2627']=r(100*dv('Natalizumab (SC)','2026/27')/nat_['2026/27'])
F['ofa_2122']=dv('Ofatumumab','2021/22')
cd20={f:ocr[f]+dv('Ofatumumab',f)+dv('Ublituximab',f) for f in FYL.values()}
F['cd20_pct_2122']=r(100*cd20['2021/22']/tot['FY2021/22']); F['cd20_pct_2526']=r(100*cd20['2025/26']/tot['FY2025/26']); F['cd20_pct_2627']=r(100*cd20['2026/27']/tot['FY2026/27'])
F['dmf_2122']=dv('Dimethyl fumarate','2021/22'); F['dmf_2526']=dv('Dimethyl fumarate','2025/26')
F['drf_2526']=dv('Diroximel fumarate','2025/26')
F['alem_2122']=dv('Alemtuzumab','2021/22'); F['alem_2526']=dv('Alemtuzumab','2025/26')
F['clad_2526']=dv('Cladribine','2025/26'); F['clad_2627']=dv('Cladribine','2026/27'); F['clad_2122']=dv('Cladribine','2021/22')
F['ubli_2526']=dv('Ublituximab','2025/26'); F['ubli_2627']=dv('Ublituximab','2026/27')
F['sipo_2526']=dv('Siponimod','2025/26')
F['ifn_ga_2122']=r(sum(D[x]['2021/22'] for x in D if D[x]['tier']=='Platform'),0); F['ifn_ga_2526']=r(sum(D[x]['2025/26'] for x in D if D[x]['tier']=='Platform'),0)
F['tot_growth_pct']=r(100*(tot['FY2025/26']/tot['FY2021/22']-1))
F['he_growth_x']=r(nat[4]['high']/nat[0]['high'],2)
# ---------- groups
gr=[]
for (g,f),q in d.groupby(['Group','FY']):
    t=q.P.sum(); h=q[q.Tier=='High'].P.sum(); p=q[q.Tier=='Platform'].P.sum()
    gr.append(dict(group=g,fy=FYL[f],total=r(t,0),he=r(100*h/t),mod=r(100*(t-h-p)/t),plat=r(100*p/t),ntrusts=int(q[q.P>0].ODS.nunique())))
save('groups_fy',gr,'Pooled estimated patients and tier shares by centre group and financial year. Neuroscience centre = trust hosting an adult regional neuroscience (neurosurgical) centre; list in methods.')
for x in gr:
    if x['group']!='Paediatric':
        k=('nsc' if x['group'].startswith('Neuro') else 'dgh')+'_'+x['fy'].replace('/','_')
        F['he_'+k]=x['he']; F['plat_'+k]=x['plat']; F['tot_'+k]=x['total']
for k in ['2021_22','2025_26','2026_27']: F['gap_'+k]=r(F['he_nsc_'+k]-F['he_dgh_'+k])
F['he_chg']=r(F['he_2025_26']-F['he_2021_22']); F['he_chg_nsc']=r(F['he_nsc_2025_26']-F['he_nsc_2021_22']); F['he_chg_dgh']=r(F['he_dgh_2025_26']-F['he_dgh_2021_22']); F['plat_chg']=r(F['plat_2025_26']-F['plat_2021_22'])
F['share_pts_nsc_2526']=r(100*F['tot_nsc_2025_26']/F['tot_2025_26'])
# class mix by group FY25/26
cm=d[(d.FY=='FY2025/26')&(d.Group!='Paediatric')].pivot_table(index='Class',columns='Group',values='P',aggfunc='sum').fillna(0)
cm=(100*cm/cm.sum()).round(1)
order=['Anti-CD20','Anti-VLA4','Purine analogue','Anti-CD52','S1P modulator','Fumarate','DHODH inhibitor','Interferon beta','Glatiramer']
save('class_mix_group',[dict(cls=c,nsc=cm.loc[c,'Neuroscience centre'],dgh=cm.loc[c,'DGH / other acute']) for c in order],'Share (%) of estimated patients by drug class within each centre group, FY2025/26.')
# ---------- trust level
tt=d.pivot_table(index=['ODS','FY'],columns='Tier',values='P',aggfunc='sum').fillna(0)
tt['Total']=tt.sum(axis=1); tt=tt.reset_index()
def wc(o,f,num,den):
    q=d[(d.ODS==o)&(d.FY==f)]; a=q[q.Drug.isin(num)].P.sum(); b=q[q.Drug.isin(den)].P.sum()
    return (r(100*a/b) if b>=20 else None)
rows=[];
for _,x in tt[tt.FY=='FY2025/26'].iterrows():
    if x.Total<50 or x.ODS in PAED: continue
    he=x.High/x.Total
    flag='Partial capture: infusions only' if (x.Moderate+x.Platform)/x.Total<0.05 else ('Partial capture: no high-efficacy issues' if he<0.05 else '')
    rows.append(dict(ods=x.ODS,trust=nm[x.ODS],group=grp(x.ODS),total=r(x.Total,0),high=r(x.High,0),moderate=r(x.Moderate,0),platform=r(x.Platform,0),
        he=r(100*he),plat=r(100*x.Platform/x.Total),flag=flag,
        ofa_cd20=wc(x.ODS,'FY2025/26',['Ofatumumab'],['Ofatumumab','Ocrelizumab (IV)','Ocrelizumab (SC)','Ublituximab']),
        natsc=wc(x.ODS,'FY2025/26',['Natalizumab (SC)'],['Natalizumab (SC)','Natalizumab (IV)']),
        clad_he=wc(x.ODS,'FY2025/26',['Cladribine'],HIGH)))
T=pd.DataFrame(rows)
p0=T.high.sum()/T.total.sum()
T['z']=((T.high-T.total*p0)/np.sqrt(T.total*p0*(1-p0))).round(1)
T=T.sort_values('he')
save('trusts_2526',T.replace({np.nan:None}).to_dict('records'),'Adult trusts with >=50 estimated patients in FY2025/26 (paediatric trusts excluded). he/plat in %, z = standardised deviation from the pooled high-efficacy share; ofa_cd20 = ofatumumab % of anti-CD20, natsc = SC % of natalizumab, clad_he = cladribine % of high-efficacy (blank where denominator <20).')
F['p0_2526']=r(100*p0); F['n_trusts_2526']=len(T)
phi=(T.z.astype(float)**2).sum()/(len(T)-1); F['phi']=r(phi,0)
F['n_outside_998']=int((T.z.abs()>3.09).sum())
F['n_flag']=int((T.flag!='').sum())
A=T[T.group=='Neuroscience centre']; B=T[T.group!='Neuroscience centre']
F['n_nsc']=len(A); F['n_dgh']=len(B)
for k,q in [('nsc',A),('dgh',B),('all',T)]:
    F[f'med_{k}']=r(q.he.median()); F[f'q1_{k}']=r(q.he.quantile(.25)); F[f'q3_{k}']=r(q.he.quantile(.75)); F[f'min_{k}']=r(q.he.min()); F[f'max_{k}']=r(q.he.max())
F['mwu_p']=r(stats.mannwhitneyu(A.he,B.he).pvalue,3)
F['rho']=r(stats.spearmanr(T.total,T.he).statistic,2)
Tc=T[T.flag=='']; Ac=Tc[Tc.group=='Neuroscience centre']; Bc=Tc[Tc.group!='Neuroscience centre']
F['med_nsc_clean']=r(Ac.he.median()); F['med_dgh_clean']=r(Bc.he.median()); F['mwu_p_clean']=r(stats.mannwhitneyu(Ac.he,Bc.he).pvalue,3)
F['pool_nsc_clean']=r(100*Ac.high.sum()/Ac.total.sum()); F['pool_dgh_clean']=r(100*Bc.high.sum()/Bc.total.sum())
F['ofa_min']=r(T.ofa_cd20.min()); F['ofa_max']=r(T.ofa_cd20.max()); F['natsc_min']=r(T.natsc.min()); F['natsc_max']=r(T.natsc.max())
F['plat_min']=r(T.plat.min()); F['plat_max']=r(T.plat.max()); F['plat_med']=r(T.plat.median())
F['n_noclad']=int(((T.clad_he.isna())|(T.clad_he==0)).sum())
# variation over time (IQR) by group
vr=[]
for f in fys:
    s=tt[(tt.FY==f)&(tt.Total>=50)&(~tt.ODS.isin(PAED))].copy(); s['he']=100*s.High/s.Total; s['g']=s.ODS.map(grp)
    for g in ['Neuroscience centre','DGH / other acute']:
        q=s[s.g==g]
        vr.append(dict(fy=FYL[f],group=g,n=len(q),q1=r(q.he.quantile(.25)),med=r(q.he.median()),q3=r(q.he.quantile(.75)),p10=r(q.he.quantile(.1)),p90=r(q.he.quantile(.9))))
save('variation_fy',vr,'Distribution of trust high-efficacy share (%) by group and year: 10th, 25th, 50th, 75th, 90th percentiles across trusts with >=50 estimated patients.')
for x in vr:
    k=('nsc' if x['group'].startswith('Neuro') else 'dgh')+'_'+x['fy'].replace('/','_')
    F['iqr_'+k]=r(x['q3']-x['q1'])
# ---------- SEL & Kent
SEL={'RJZ':"King's College Hospital",'RJ1':"Guy's and St Thomas'",'RJ2':'Lewisham and Greenwich','RJ6':'Croydon Health Services','RN7':'Dartford and Gravesham','RPA':'Medway','RWF':'Maidstone and Tunbridge Wells','RVV':'East Kent Hospitals','RJ7':"St George's (comparator)"}
sk=[]
for o,lab in SEL.items():
    for f in fys:
        q=tt[(tt.ODS==o)&(tt.FY==f)]
        if len(q)==0: continue
        q=q.iloc[0]
        sk.append(dict(ods=o,trust=lab,fy=FYL[f],total=r(q.Total,0),he=r(100*q.High/q.Total) if q.Total>=20 else None,plat=r(100*q.Platform/q.Total) if q.Total>=20 else None))
save('selk_trend',sk,'South-East London and Kent trusts (plus St George\'s as a London neuroscience-centre comparator): estimated patients and tier shares by year. Shares blank where <20 patients.')
SK=pd.DataFrame(sk)
def g(o,f,c):
    v=SK[(SK.ods==o)&(SK.fy==f)][c]; return None if len(v)==0 else v.iloc[0]
for o in SEL:
    for f in ['2021/22','2022/23','2023/24','2024/25','2025/26','2026/27']:
        k=f.replace('/','_'); F[f'{o}_tot_{k}']=g(o,f,'total'); F[f'{o}_he_{k}']=g(o,f,'he'); F[f'{o}_plat_{k}']=g(o,f,'plat')
F['gap_kch_gstt']=r(F['RJZ_he_2025_26']-F['RJ1_he_2025_26'])
F['RJZ_dip']=r(100*(F['RJZ_tot_2023_24']/F['RJZ_tot_2022_23']-1)); F['RJ1_dip']=r(100*(F['RJ1_tot_2023_24']/F['RJ1_tot_2022_23']-1))
# drug matrix FY25/26 for SEL/Kent
dm=d[(d.FY=='FY2025/26')&(d.ODS.isin(list(SEL)))].pivot_table(index='Drug',columns='ODS',values='P',aggfunc='sum').fillna(0)
totc=dm.sum()
mrows=[]
for dg in [x['drug'] for x in drows]:
    if dg not in dm.index: continue
    row=dict(drug=dg,tier=tier[dg])
    for o in SEL: row[o]=r(100*dm.loc[dg,o]/totc[o]) if o in dm.columns and totc[o]>=20 else None
    mrows.append(row)
save('selk_drugmix',mrows,'Share (%) of each trust\'s estimated patients on each drug, FY2025/26. Croydon omitted where <20 patients.')
DM={x['drug']:x for x in mrows}
for o in ['RJZ','RJ1','RJ2','RPA','RWF','RVV','RN7','RJ7']:
    F[f'{o}_clad']=DM['Cladribine'].get(o) or 0
    F[f'{o}_nat']=r((DM['Natalizumab (IV)'].get(o) or 0)+(DM['Natalizumab (SC)'].get(o) or 0))
    F[f'{o}_cd20']=r(sum((DM[x].get(o) or 0) for x in ['Ocrelizumab (IV)','Ocrelizumab (SC)','Ofatumumab','Ublituximab']))
    F[f'{o}_teri']=DM['Teriflunomide'].get(o) or 0
    F[f'{o}_dmf']=r((DM['Dimethyl fumarate'].get(o) or 0)+(DM['Diroximel fumarate'].get(o) or 0))
    F[f'{o}_s1p']=r(sum((DM[x].get(o) or 0) for x in ['Fingolimod','Ozanimod','Ponesimod','Siponimod']))
# KCH ocrelizumab SC share
for o in ['RJZ','RJ1']:
    q=d[(d.ODS==o)]
    for f in ['FY2025/26','FY2026/27']:
        a=q[(q.FY==f)&(q.Drug=='Ocrelizumab (SC)')].P.sum(); b=q[(q.FY==f)&(q.Drug.str.startswith('Ocrelizumab'))].P.sum()
        F[f'{o}_ocrsc_{FYL[f].replace("/","_")}']=r(100*a/b)
F['RJZ_ubli_2627']=r(d[(d.ODS=='RJZ')&(d.FY=='FY2026/27')&(d.Drug=='Ublituximab')].P.sum(),0)
# networks
NET={'SE London (KCH, GSTT, L&G)':['RJZ','RJ1','RJ2'],'Kent and Medway (4 trusts)':['RN7','RPA','RWF','RVV'],'SE London + Kent combined':['RJZ','RJ1','RJ2','RN7','RPA','RWF','RVV','RJ6'],
 'SW London (St George\'s, Kingston, Epsom, Croydon)':['RJ7','RAX','RVR','RJ6'],'NW London (Imperial, C&W, Hillingdon)':['RYJ','RQM','RAS','R1K'],'NC London (UCLH, Royal Free)':['RRV','RAL'],'NE London (Barts, BHRUT, Homerton)':['R1H','RF4','RQX'],'Sussex (UH Sussex, East Sussex, SASH)':['RYR','RXC','RTP']}
nr=[]
for n,os_ in NET.items():
    for f in fys:
        q=d[(d.FY==f)&(d.ODS.isin(os_))]; t=q.P.sum(); h=q[q.Tier=='High'].P.sum(); p=q[q.Tier=='Platform'].P.sum()
        nr.append(dict(network=n,fy=FYL[f],total=r(t,0),he=r(100*h/t),plat=r(100*p/t)))
save('networks_fy',nr,'Pooled tier shares for groups of trusts that share a referral network (derived grouping, not an official NHS network list).')
for x in nr:
    if x['fy']=='2025/26': F['net_'+str(list(NET).index(x['network']))]=x['he']
# findings dataset
F={k:v for k,v in _c(F).items() if v is not None}
save('findings',[dict(key=k,value=v) for k,v in F.items()],'Headline figures quoted in the report text, computed by build.py from the other datasets.')
print(len(F)); print(json.dumps(F,indent=0)[:6000])
