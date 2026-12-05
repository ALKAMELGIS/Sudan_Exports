import json, numpy as np, pandas as pd, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
import glob
for f in glob.glob('scripts/fonts/SS3Paper-*.ttf'): fm.fontManager.addfont(f)
plt.rcParams.update({'font.family':'SS3Paper','font.size':10.5,'axes.edgecolor':'#53606b','axes.linewidth':.7,'axes.spines.top':False,'axes.spines.right':False,
 'xtick.color':'#53606b','ytick.color':'#53606b','axes.labelcolor':'#16212b','text.color':'#16212b','axes.titleweight':'bold','axes.titlesize':11.5,'axes.titlelocation':'left',
 'legend.frameon':False,'figure.dpi':300,'savefig.dpi':300,'savefig.bbox':'tight','grid.color':'#e3e7eb','grid.linewidth':.6})
O='paper/figures/';T='data/csv/'
D=json.load(open('web/data.json'));Y=D['years'];C=D['commodities']
A=pd.read_csv(T+'annual.csv');F=A[A.period=='Jan-Dec']
SH={'ARE':'UAE','USA':'United States','GBR':'United Kingdom','KOR':'South Korea','CHN':'China','TUR':'Türkiye','SAU':'Saudi Arabia'}
nm=lambda i:SH.get(i,D['names'].get(i,[i,i])[1])
ERA=[(2002.5,2011.5,'Oil era','#eef0f2'),(2011.5,2022.5,'Gold era','#f8f1dc'),(2022.5,2026.5,'War years','#f3e9e1')]
def eras(ax,ytext=None,labels=True):
    for a,b,t,c in ERA:
        ax.axvspan(a,b,color=c,zorder=0,lw=0)
        if labels: ax.text((a+b)/2,ytext if ytext is not None else ax.get_ylim()[1]*.97,t,ha='center',va='top',fontsize=9.5,color='#53606b')
# 1 totals
fig,ax=plt.subplots(figsize=(7,3.3))
x=A.year.values;p=A.petroleum.fillna(0).values/1e6;n=(A.total-A.petroleum.fillna(0)).values/1e6
part=A.period!='Jan-Dec'
ax.bar(x,p,color='#1f2428',width=.72,label='Petroleum',zorder=2)
ax.bar(x,n,bottom=p,color='#d4a20f',width=.72,label='Non-petroleum',zorder=2)
for xi,pi,ni,pt,per in zip(x,p,n,part,A.period):
    if pt: ax.bar(xi,pi+ni,width=.72,fill=False,hatch='////',edgecolor='white',lw=0,zorder=3);ax.text(xi,pi+ni+.15,{'Jan-Mar':'Q1','Jan-Sep':'9 mo.'}[per],ha='center',fontsize=8,color='#53606b')
ax.set_ylim(0,13.2);eras(ax,12.9);ax.set_ylabel('US$ billion');ax.set_xticks(range(2003,2027,2));ax.yaxis.grid(True,zorder=0);ax.set_axisbelow(True)
ax.legend(loc='upper right',bbox_to_anchor=(1,.86),fontsize=9.5)
fig.savefig(O+'fig_totals.png');plt.close()
# 2 composition shares
GR={'Crude oil and products':['crude_oil','petroleum_products','petroleum','kerosene','fuel_oil'],'Gold':['gold'],'Livestock, meat, hides':['livestock','meat','hides_skins'],
 'Sesame':['sesame'],'Groundnuts':['groundnuts'],'Gum arabic':['gum_arabic'],'Cotton':['cotton']}
GC={'Crude oil and products':'#1f2428','Gold':'#d4a20f','Livestock, meat, hides':'#2f7d4f','Sesame':'#f28c28','Groundnuts':'#7b4a2a','Gum arabic':'#b5651d','Cotton':'#4a90c2','Other':'#c3c9cf'}
rows=[]
for y in Y:
    g=y['commodities'];tot=y['total'];r={'year':y['year']}
    for k,ks in GR.items(): r[k]=sum(g.get(z,0) for z in ks)/tot
    r['Other']=1-sum(r[k] for k in GR);rows.append(r)
S=pd.DataFrame(rows).set_index('year')
fig,ax=plt.subplots(figsize=(7,3.4))
ax.stackplot(S.index,S.T.values*100,colors=[GC[c] for c in S.columns],labels=S.columns,lw=0)
ax.set_xlim(2003,2026);ax.set_ylim(0,100);ax.set_ylabel('Share of exports (%)');ax.set_xticks(range(2003,2027,2))
for a,b,t,c in ERA: ax.axvline(b if b<2026 else None,color='white',lw=1.2) if b<2026 else None
ax.legend(loc='upper left',bbox_to_anchor=(1.01,1),fontsize=9.5)
fig.savefig(O+'fig_composition.png');plt.close()
S.round(4).to_csv(T+'composition.csv')
# 3 heatmap of destination shares
full=[y for y in Y]
tot={}
for y in full:
    for k,v in y['countries'].items(): tot[k]=tot.get(k,0)+v
top=sorted(tot,key=lambda k:-tot[k])[:16]
M=np.array([[ (y['countries'].get(k,0)/(y.get('ctotal') or y['total'])) for y in full] for k in top])*100
fig,ax=plt.subplots(figsize=(7.2,4.6))
im=ax.imshow(M,aspect='auto',cmap=matplotlib.colors.LinearSegmentedColormap.from_list('v',['#ffffff','#fde9b5','#f6b35b','#e3713a','#b63a2f','#6b1f3d']),vmin=0,vmax=80)
ax.set_yticks(range(len(top)));ax.set_yticklabels([nm(k) for k in top]);ax.set_xticks(range(len(full)));ax.set_xticklabels([str(y['year'])[2:] for y in full],fontsize=9)
for i in range(len(top)):
    for j in range(len(full)):
        v=M[i,j]
        if v>=5: ax.text(j,i,f'{v:.0f}',ha='center',va='center',fontsize=7.5,color='white' if v>35 else '#16212b')
ax.spines[:].set_visible(False);ax.tick_params(length=0)
cb=fig.colorbar(im,ax=ax,fraction=.025,pad=.015);cb.set_label('Share of exports (%)');cb.outline.set_visible(False)
ax.set_xlabel('Year (2023 = Q1 only; 2026 buyers = Jan–Jun)')
fig.savefig(O+'fig_heatmap.png');plt.close()
# 4 concentration
fig,ax=plt.subplots(figsize=(7,3.2))
ax.axhspan(.25,1,color='#f6eaea',lw=0,zorder=0);ax.axhspan(.15,.25,color='#fbf4e6',lw=0,zorder=0)
ax.plot(A.year,A.hhi_dest,'-o',color='#0f4c81',ms=3.5,lw=1.6,label='Destinations (HHI)')
ax.plot(A.year,A.hhi_goods,'-s',color='#b63a2f',ms=3.5,lw=1.6,label='Goods (HHI)')
for _,r in A[A.period!='Jan-Dec'].iterrows(): ax.plot([r.year]*2,[r.hhi_dest,r.hhi_goods],'o',mfc='white',color='#53606b',ms=5,zorder=5)
ax.text(2003.2,.27,'highly concentrated (> 0.25)',fontsize=8.5,color='#8a3a3a');ax.text(2003.2,.165,'moderately concentrated',fontsize=8.5,color='#8a6a2a')
ax.set_ylim(0,.9);ax.set_xlim(2002.5,2026.5);ax.set_ylabel('Herfindahl–Hirschman index');ax.set_xticks(range(2003,2027,2));ax.yaxis.grid(True)
ax.legend(loc='upper right',fontsize=9.5)
fig.savefig(O+'fig_concentration.png');plt.close()
# 5 rank stability
Sp=pd.read_csv(T+'spearman.csv')
fig,ax=plt.subplots(figsize=(7,2.8))
ax.bar(range(len(Sp)),Sp.rho,color=['#c9a227' if a>=2012 and a<=2022 else '#3a434b' if a<2012 else '#b63a2f' for a in Sp.y0],width=.7)
ax.set_xticks(range(len(Sp)));ax.set_xticklabels([f"{str(a)[2:]}–{str(b)[2:]}" for a,b in zip(Sp.y0,Sp.y1)],rotation=90,fontsize=8.5)
ax2=ax.twinx();ax2.plot(range(len(Sp)),Sp.top10_overlap,'o',color='#0f4c81',ms=4);ax2.set_ylim(0,10.5);ax2.set_ylabel('Top-10 buyers kept',color='#0f4c81');ax2.spines['right'].set_visible(True);ax2.tick_params(axis='y',colors='#0f4c81')
ax.set_ylim(0,1);ax.set_ylabel('Spearman ρ, year to year');ax.yaxis.grid(True)
fig.savefig(O+'fig_rank.png');plt.close()
# 6 break test
B=pd.read_csv(T+'chow.csv')
fig,ax=plt.subplots(figsize=(7,2.9))
for s,c,m in [('log total exports','#16212b','o'),('petroleum share','#b63a2f','s'),('HHI destinations','#0f4c81','^')]:
    b=B[B.series==s];ax.plot(b.break_year,b.F,marker=m,color=c,lw=1.4,ms=4,label={'log total exports':'Log total exports','petroleum share':'Petroleum share','HHI destinations':'HHI, destinations'}[s])
ax.axhline(11.79,color='#53606b',ls='--',lw=.9);ax.text(2021,12.4,'Andrews (1993) 5% sup-F critical value',fontsize=8.5,color='#53606b',ha='right')
ax.set_xlabel('Candidate break year');ax.set_ylabel('Chow F statistic');ax.yaxis.grid(True);ax.legend(fontsize=9.5,loc='upper right',bbox_to_anchor=(1,.8))
ax.set_xticks(range(2006,2022))
fig.savefig(O+'fig_breaks.png');plt.close()
# 7 small multiples: who buys each good
G=json.load(open(T+'goods_buyers.json'))
PAL=['#0f4c81','#c9a227','#2f7d4f','#b63a2f','#7a6fb0']
fig,axs=plt.subplots(2,2,figsize=(7.2,6.0),sharex=True)
for ax,(gk,title) in zip(axs.flat,[('gold','Gold'),('livestock','Livestock'),('sesame','Sesame'),('gum_arabic','Gum arabic')]):
    df=pd.DataFrame(G[gk]);
    if df.empty: continue
    topb=df.groupby('country').value.sum().sort_values(ascending=False).index[:4].tolist()
    df['who']=df.country.where(df.country.isin(topb),'Others')
    P=df.pivot_table(index='year',columns='who',values='share',aggfunc='sum').fillna(0)[topb+['Others'] if 'Others' in df.who.values else topb]
    bottom=np.zeros(len(P))
    for c,col in zip(P.columns,PAL[:len(topb)]+['#c3c9cf']):
        ax.bar(P.index,P[c]*100,bottom=bottom,color=col,width=.8,label=c);bottom+=P[c].values*100
    ax.set_title(title,pad=22);ax.set_ylim(0,100);ax.legend(fontsize=7.6,loc='lower left',ncol=5,bbox_to_anchor=(-.02,1.0),handlelength=.9,columnspacing=.7,handletextpad=.35,borderaxespad=.1)
    ax.set_xticks(range(2004,2027,4))
for ax in axs[:,0]: ax.set_ylabel('Share of the good (%)')
fig.tight_layout();fig.savefig(O+'fig_goods_buyers.png');plt.close()
# 8 reconciliation
fig,ax=plt.subplots(figsize=(7,2.6))
ax.axhspan(97,103,color='#eef3ea',lw=0)
ax.plot(A.year,A.goods_sum_ratio*100,'o',color='#d4a20f',label='Goods ÷ printed total')
ax.plot(A.year,A.ctry_sum_ratio*100,'s',mfc='none',color='#0f4c81',label='Buyers + “other countries” ÷ printed total')
ax.set_ylim(94,104);ax.set_ylabel('%');ax.set_xticks(range(2003,2027,2));ax.yaxis.grid(True);ax.legend(fontsize=9,loc='lower left')
fig.savefig(O+'fig_reconcile.png');plt.close()
print('charts ok')
# 9 quarterly pattern
Q=[]
for y in Y:
    qs={q['q']:q.get('total') for q in (y.get('quarters') or []) if q.get('total')}
    if y['period']=='Jan-Dec' and len(qs)==4:
        t=sum(qs.values())
        for k,v in qs.items(): Q.append(dict(year=y['year'],q=k,v=v,share=v/t))
Q=pd.DataFrame(Q);Q.to_csv(T+'quarters.csv',index=False)
fig,axs=plt.subplots(1,2,figsize=(7.2,2.9),gridspec_kw={'width_ratios':[1.5,1]})
ax=axs[0]
for q,c in zip(['Q1','Q2','Q3','Q4'],['#0f4c81','#6f97c2','#c9a227','#b63a2f']):
    d=Q[Q.q==q];ax.plot(d.year,d.v/1e6,'-o',ms=3,lw=1.3,color=c,label=q)
ax.set_ylabel('US$ billion');ax.legend(ncol=4,fontsize=8.5,loc='upper right');ax.yaxis.grid(True);ax.set_xticks(range(2003,2027,4));ax.set_title('Exports by quarter')
ax=axs[1]
eraq=lambda yr:'Oil era' if yr<=2011 else ('Gold era' if yr<=2022 else 'War years')
Q['era']=Q.year.map(eraq)
P=Q.pivot_table(index='q',columns='era',values='share',aggfunc='mean')[['Oil era','Gold era','War years']]*100
x=np.arange(4);w=.27
for i,(c,col) in enumerate(zip(P.columns,['#3a434b','#c9a227','#b63a2f'])):
    ax.bar(x+(i-1)*w,P[c],width=w,color=col,label=c)
ax.axhline(25,color='#53606b',lw=.8,ls='--');ax.set_xticks(x);ax.set_xticklabels(P.index);ax.set_ylim(15,32);ax.set_ylabel('Share of the year (%)');ax.legend(fontsize=8,loc='upper right');ax.set_title('Average quarterly share')
fig.tight_layout();fig.savefig(O+'fig_quarters.png');plt.close()
print(P.round(1))
# robustness: HHI variants by era
R=[]
for y in Y:
    v=np.array([x for x in y['countries'].values() if x>0]);s=v/v.sum();n=len(v)
    g=np.array([x for k,x in y['commodities'].items() if x>0]);sg=g/g.sum()
    ng=np.array([x for k,x in y['commodities'].items() if x>0 and k!='gold']);sng=ng/ng.sum()
    R.append(dict(year=y['year'],period=y['period'],hhi=(s**2).sum(),hhi_norm=((s**2).sum()-1/n)/(1-1/n),hhi_sqrt=np.sqrt((s**2).sum()),top5=np.sort(s)[::-1][:5].sum(),goods_hhi_exgold=(sng**2).sum(),n=n))
R=pd.DataFrame(R);R.to_csv(T+'robust.csv',index=False)
R2=R[R.period=='Jan-Dec'].assign(era=lambda d:d.year.map(eraq)).groupby('era')[['hhi','hhi_norm','hhi_sqrt','top5','goods_hhi_exgold','n']].mean().loc[['Oil era','Gold era','War years']]
R2.round(3).to_csv(T+'robust_era.csv');print(R2.round(3))
print(np.corrcoef(R.hhi,R.top5)[0,1])
