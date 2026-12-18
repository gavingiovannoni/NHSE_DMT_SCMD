import json,re,sys
d=json.load(open('/tmp/work/pm1.json'))
A={a['identifiers']['pmid']:a for a in d['articles']}
order=[('24052635','mackenzie2014'),('29353550','montalban2018'),None,('32199096','he2020'),('30776055','harding2019'),('30644981','brown2019'),('27640924','giovannoni2016'),('12399352','wennberg2002'),None,None,None,('15568194','spiegelhalter2005funnel'),('16195568','spiegelhalter2005overdispersion'),None,('37404068','mckenna2023'),('32757523','hauser2020asclepios'),('36001711','steinman2022ultimate'),('39711787','moloney2024'),('21991951','oconnor2011temso'),('24461574','confavreux2014tower'),('28002688','montalban2017oratorio'),('28002679','hauser2017opera'),None]
grey={3:'''@misc{nhse2026algorithm,
  author = {{NHS England}},
  title = {Treatment algorithm for multiple sclerosis disease-modifying therapies},
  year = {2026},
  note = {Version updated October 2026},
  url = {https://www.england.nhs.uk/publication/treatment-algorithm-for-multiple-sclerosis-disease-modifying-therapies/}
}''',9:'''@misc{nhsbsa2026scmd,
  author = {{NHS Business Services Authority}},
  title = {Provisional Secondary Care Medicines Data (SCMD) with indicative price},
  year = {2026},
  note = {Open Data Portal. Data for April 2021 to September 2026},
  url = {https://opendata.nhsbsa.net/dataset/74f3e468-095b-44c0-b957-f3766a92514e}
}''',10:'''@misc{nice2014ta303,
  author = {{National Institute for Health and Care Excellence}},
  title = {Teriflunomide for treating relapsing-remitting multiple sclerosis},
  year = {2014},
  note = {Technology appraisal guidance TA303},
  url = {https://www.nice.org.uk/guidance/ta303}
}''',11:'''@misc{nice2021ta699,
  author = {{National Institute for Health and Care Excellence}},
  title = {Ofatumumab for treating relapsing multiple sclerosis},
  year = {2021},
  note = {Technology appraisal guidance TA699},
  url = {https://www.nice.org.uk/guidance/ta699}
}''',14:'''@techreport{icer2023ms,
  author = {{Institute for Clinical and Economic Review}},
  title = {Oral and Monoclonal Antibody Treatments for Relapsing Forms of Multiple Sclerosis: Effectiveness and Value. Final Evidence Report},
  institution = {Institute for Clinical and Economic Review},
  address = {Boston, MA},
  year = {2023},
  month = feb,
  url = {https://icer.org/wp-content/uploads/2022/04/ICER_MS_Final_Evidence_Report_022123.pdf}
}''',23:'''@misc{digitalhealth2023epic,
  author = {{Digital Health}},
  title = {New Epic EPR goes live across Guy's and St Thomas' and King's College},
  year = {2023},
  month = oct,
  url = {https://digitalhealth.net/2023/10/new-epic-epr-goes-live-across-guys-and-st-thomas-and-kings-college}
}'''}
def esc(s): return s.replace('&','\\&').replace('%','\\%')
out=[];vanc=[]
for i,o in enumerate(order,1):
    if o is None: out.append(grey[i]); continue
    p,k=o;a=A[p];c=a.get('citation',{})
    au=' and '.join((f"{x['last_name']}, {x.get('fore_name',x.get('initials',''))}" if 'last_name' in x else '{'+str(x.get('collective_name') or x.get('name') or list(x.values())[0])+'}') for x in a['authors'])
    pages=(c.get('pages') or '').replace('-','--')
    f=[f"  author = {{{au}}}",f"  title = {{{{{esc(a['title'].rstrip('.'))}}}}}",f"  journal = {{{a['journal']['iso_abbreviation']}}}",f"  year = {{{a['publication_date']['year']}}}"]
    if c.get('volume'): f.append(f"  volume = {{{c['volume']}}}")
    if c.get('issue'): f.append(f"  number = {{{c['issue']}}}")
    if pages: f.append(f"  pages = {{{pages}}}")
    elif p=='39711787': f.append("  pages = {1479476}")
    f.append(f"  doi = {{{a['identifiers']['doi']}}}"); f.append(f"  pmid = {{{p}}}")
    out.append(f"@article{{{k},\n"+",\n".join(f)+"\n}")
open(sys.argv[1],'w').write('\n\n'.join(out)+'\n')
print(len(out))
