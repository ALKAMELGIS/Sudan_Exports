import json, math, itertools
import numpy as np, pandas as pd
from scipy import stats
D=json.load(open('web/data.json'))
Y=D['years']; names=D['names']; COM=D['commodities']
def nm(i):
    s={'ARE':'UAE','USA':'United States','GBR':'United Kingdom','KOR':'South Korea','CHN':'China','TUR':'Türkiye','RUS':'Russia','COD':'DR Congo','SYR':'Syria','TWN':'Taiwan','HKG':'Hong Kong','IRN':'Iran','CZE':'Czechia'}
    return s.get(i, names.get(i,[i,i])[1])
full=[y for y in Y if y['period']=='Jan-Dec']
def hhi(vals):
    v=np.array([x for x in vals if x and x>0],float); s=v/v.sum(); h=(s**2).sum(); n=len(v)
    return h,(h-1/n)/(1-1/n) if n>1 else 1.0,n
def theil(vals):
    v=np.array([x for x in vals if x and x>0],float); m=v.mean(); return float(np.mean(v/m*np.log(v/m)))
rows=[]
for y in Y:
    c=y['countries']; g=y['commodities']
    ctot=sum(c.values()); top=sorted(c.items(),key=lambda e:-e[1])
    gt=sorted(g.items(),key=lambda e:-e[1])
    hd,hdn,nd=hhi(c.values()); hg,hgn,ng=hhi(g.values())
    base=y.get('ctotal') or y['total']
    rows.append(dict(year=y['year'],period=y['period'],report=y['report'],total=y['total'],petroleum=y.get('petroleum'),non_petroleum=y.get('non_petroleum'),
      pet_share=(y.get('petroleum') or 0)/y['total'],buyers=nd,top1=nm(top[0][0]),top1_share=top[0][1]/base,top3_share=sum(v for _,v in top[:3])/base,
      top_good=COM[gt[0][0]]['en'],top_good_share=gt[0][1]/y['total'],hhi_dest=hd,hhi_dest_norm=hdn,hhi_goods=hg,hhi_goods_norm=hgn,theil_dest=theil(c.values()),
      goods_sum_ratio=sum(g.values())/y['total'],ctry_sum_ratio=(ctot+(y.get('other_countries_value') or 0))/base,cc_n=len(y['cc'])))
A=pd.DataFrame(rows); A.to_csv('data/csv/annual.csv',index=False)
F=A[A.period=='Jan-Dec'].copy()
# eras
def era(yr): return 'Oil era 2003–2011' if yr<=2011 else ('Gold era 2012–2022' if yr<=2022 else 'War years 2023–2026')
A['era']=A.year.map(era)
E=[]
for e,g in A[A.period=='Jan-Dec'].assign(era=lambda d:d.year.map(era)).groupby('era',sort=False):
    yrs=g.year.tolist(); t=g.total.values
    cagr=(t[-1]/t[0])**(1/(yrs[-1]-yrs[0]))-1 if len(yrs)>1 else np.nan
    E.append(dict(era=e,years=f"{yrs[0]}–{yrs[-1]}",n=len(yrs),mean_total=t.mean(),min_total=t.min(),max_total=t.max(),cagr=cagr,cv=t.std(ddof=1)/t.mean() if len(t)>1 else np.nan,
      pet_share=g.pet_share.mean(),hhi_dest=g.hhi_dest.mean(),hhi_goods=g.hhi_goods.mean(),top1_share=g.top1_share.mean()))
pd.DataFrame(E).to_csv('data/csv/eras.csv',index=False)
# volatility of growth
F['g']=np.log(F.total).diff()
# Spearman rank stability between consecutive full years
sp=[]
for a,b in zip(full[:-1],full[1:]):
    keys=sorted(set(a['countries'])|set(b['countries']))
    x=[a['countries'].get(k,0) for k in keys]; z=[b['countries'].get(k,0) for k in keys]
    r,p=stats.spearmanr(x,z)
    # top-10 overlap
    ta=set(sorted(a['countries'],key=lambda k:-a['countries'][k])[:10]); tb=set(sorted(b['countries'],key=lambda k:-b['countries'][k])[:10])
    sp.append(dict(pair=f"{a['year']}–{b['year']}",y0=a['year'],y1=b['year'],rho=r,p=p,top10_overlap=len(ta&tb)))
pd.DataFrame(sp).to_csv('data/csv/spearman.csv',index=False)
# Chow / sup-F on log total and HHI destination, trend model y = a + b t
def chow(series,years,bk):
    t=np.array(years,float); y=np.array(series,float)
    def ssr(tt,yy):
        X=np.c_[np.ones_like(tt),tt]; beta,res,_,_=np.linalg.lstsq(X,yy,rcond=None); e=yy-X@beta; return (e**2).sum()
    m=t<bk; k=2; n=len(t)
    if m.sum()<3 or (~m).sum()<3: return None
    S=ssr(t,y); S1=ssr(t[m],y[m]); S2=ssr(t[~m],y[~m])
    Fv=((S-(S1+S2))/k)/((S1+S2)/(n-2*k)); return Fv,1-stats.f.cdf(Fv,k,n-2*k)
yrs=F.year.tolist()
br=[]
for bk in range(2006,2022):
    for lab,ser in [('log total exports',np.log(F.total)),('HHI destinations',F.hhi_dest),('petroleum share',F.pet_share)]:
        r=chow(ser,yrs,bk)
        if r: br.append(dict(series=lab,break_year=bk,F=r[0],p=r[1]))
B=pd.DataFrame(br); B.to_csv('data/csv/chow.csv',index=False)
# trend correlation per country (full years, >=4 nonzero)
tr=[]
for iso in sorted({k for y in full for k in y['countries']}):
    v=[y['countries'].get(iso,0) for y in full]
    if sum(1 for x in v if x>0)<4: continue
    r,p=stats.pearsonr([y['year'] for y in full],v)
    tr.append(dict(iso=iso,country=nm(iso),r=r,p=p,years_present=sum(1 for x in v if x>0),mean_value=np.mean(v),last=v[-1]))
T=pd.DataFrame(tr).sort_values('r'); T.to_csv('data/csv/trend.csv',index=False)
# persistence in top 5
pers={}
for y in full:
    for k in sorted(y['countries'],key=lambda k:-y['countries'][k])[:5]: pers[k]=pers.get(k,0)+1
pd.Series({nm(k):v for k,v in pers.items()}).sort_values(ascending=False).to_csv('data/csv/top5_persistence.csv')
# goods x buyers matrix for 2008, 2018, 2024
for yr in (2008,2018,2024):
    y=[q for q in Y if q['year']==yr][0]
    M=pd.DataFrame(y['cc']).T.fillna(0); M.index=[nm(i) for i in M.index]
    M=M.loc[M.sum(1).sort_values(ascending=False).index[:10]]
    M=M[M.sum().sort_values(ascending=False).index[:6]]
    M.columns=[COM[c]['en'] for c in M.columns]; (M/1e3).round(1).to_csv(f'data/csv/matrix_{yr}.csv')
# per good main buyers share by year (for small multiples)
G={}
for gk in ['gold','livestock','sesame','gum_arabic','crude_oil','petroleum','cotton','groundnuts']:
    rec=[]
    for y in Y:
        tot=sum(v.get(gk,0) for v in y['cc'].values())
        if tot<=0: continue
        for iso,v in y['cc'].items():
            if v.get(gk,0)>0: rec.append(dict(year=y['year'],iso=iso,country=nm(iso),value=v[gk],share=v[gk]/tot))
    G[gk]=rec
json.dump(G,open('data/csv/goods_buyers.json','w'))
print(A[['year','period','total','pet_share','top1','top1_share','hhi_dest','hhi_goods','top_good','top_good_share','buyers']].round(3).to_string())
print(pd.DataFrame(E).round(3).to_string())
print(B.sort_values('F',ascending=False).groupby('series').head(3).round(4).to_string())
print(pd.DataFrame(sp).round(3).to_string())
print(T.head(6).round(3).to_string());print(T.tail(6).round(3).to_string())
print('growth sd oil',F[F.year<=2011].g.std(),'gold',F[(F.year>=2013)&(F.year<=2022)].g.std())
