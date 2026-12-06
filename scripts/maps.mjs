// Static print maps for the paper, drawn with d3-geo from the same data as the interactive system.
import fs from 'fs';
import {createRequire} from 'module';
const require=createRequire(process.cwd()+'/');
const d3g=require('d3-geo'),topo=require('topojson-client'),d3a=require('d3-array');
const D=JSON.parse(fs.readFileSync('web/data.json'));
const W=JSON.parse(fs.readFileSync('web/world.json'));
const feats=topo.feature(W,W.objects.countries).features;
const OVR={USA:[-98,39],FRA:[2.5,46.6],RUS:[40,56],NOR:[9,61],CAN:[-100,56],GBR:[-2,53],IDN:[113,-1],MYS:[102,4],CHN:[108,33],IND:[79,22],JPN:[138,36],NLD:[5.3,52.2],ITA:[12.5,42.5],GRC:[22,39.5],DNK:[9.5,56],HKG:[114.2,22.3],SGP:[103.8,1.35],BHR:[50.55,26.07],MLT:[14.4,35.9],MUS:[57.5,-20.2],SYC:[55.5,-4.6],COM:[43.3,-11.7]};
const cent={};feats.forEach(f=>cent[f.id]=OVR[f.id]||d3g.geoCentroid(f));Object.keys(OVR).forEach(k=>cent[k]=cent[k]||OVR[k]);
const SHORT={CHN:'China',ARE:'UAE',USA:'United States',GBR:'United Kingdom',KOR:'South Korea',TUR:'Türkiye',RUS:'Russia',SYR:'Syria'};
const nm=i=>SHORT[i]||D.names[i]?.[1]||i;
const PS=[37.22,19.62],KRT=[32.53,15.59];
const esc=s=>String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;');
const mix=(a,b,t)=>{const p=h=>[1,3,5].map(i=>parseInt(h.slice(i,i+2),16));const A=p(a),B=p(b);return '#'+A.map((x,i)=>Math.round(x+(B[i]-x)*t).toString(16).padStart(2,'0')).join('')};
const TINT=[.45,.6,.74,.87,1],VP=['#fde9b5','#f6b35b','#e3713a','#b63a2f','#6b1f3d'],DIV=['#b2182b','#ef8a62','#efe9e4','#67a9cf','#2166ac'];
const bands=v=>{v=v.filter(x=>x>0).sort((a,b)=>a-b);return[.4,.65,.82,.93].map(p=>d3a.quantile(v,p))};
const bi=(b,v)=>b.filter(x=>v>x).length;
const money=v=>v>=1e6?'$'+(v/1e6).toFixed(2)+'bn':v>=1e3?'$'+(v/1e3).toFixed(v<1e4?1:0)+'m':'$'+Math.round(v)+'k';
const WP={suez:[32.55,29.95],said:[32.3,31.4],med:[18,35],gib:[-5.6,35.95],atl:[-35,28],bab:[43.4,12.6],aden:[50,12.8],arab:[60,13.5],lanka:[80.6,5.6],malacca:[100.3,3.2],scs:[112,12],hormuz:[56.4,26.3],aqaba:[34.9,29.4]};
function route(iso){const r=D.regions?.[iso],c=cent[iso],w=WP;
 if(['ARE','QAT','KWT','BHR','IRQ','IRN'].includes(iso))return[w.bab,w.aden,[57,19],w.hormuz];
 if(['OMN','YEM','DJI','SOM'].includes(iso))return[w.bab];if(iso==='SAU')return[];if(iso==='JOR')return[w.aqaba];
 if(['TUR','LBN','SYR','CYP'].includes(iso)||r==='Europe')return[w.suez,w.said,...(c[0]<10?[w.med,[-1,37.2]]:[])];
 if(r==='Americas')return[w.suez,w.said,w.med,w.gib,w.atl];
 if(r==='Asia'){if(c[0]<78)return[w.bab,w.aden,w.arab];return[w.bab,w.aden,w.arab,w.lanka,w.malacca,...(c[0]>105?[w.scs]:[])]}
 if(r==='Oceania')return[w.bab,w.aden,[80,-6]];if(['DZA','MAR','TUN','LBY'].includes(iso))return[w.suez,w.said,[25,33.6]];return[]}
function geoLine(iso,routes){const seq=[PS,...(routes?route(iso):[]),cent[iso]];return{type:'LineString',coordinates:seq.flatMap((p,i)=>{if(!i)return[p];const ip=d3g.geoInterpolate(seq[i-1],p),n=Math.max(4,Math.ceil(d3g.geoDistance(seq[i-1],p)*60));return d3a.range(1,n+1).map(j=>ip(j/n))})}}
function map({year,mode,file,extent,routes=false,labelsN=9,legendTitle}){
 const Wd=1800,Ht=790,y=D.years.find(q=>q.year===year);
 const vals=y.countries,rs=Object.entries(vals).filter(e=>e[1]>0).sort((a,b)=>b[1]-a[1]);const b=bands(rs.map(e=>e[1]));
 const proj=d3g.geoEqualEarth().rotate([-25,0]);
 // whole world: buyers reach the Americas and Oceania; Antarctica is cropped to save height
 proj.fitWidth(Wd-24,{type:'Sphere'});{const b=d3g.geoPath(proj).bounds({type:'Sphere'});const t=proj.translate();proj.translate([t[0]+12-b[0][0],t[1]+12-b[0][1]])}
 const path=d3g.geoPath(proj);let out='',legend=[];
 const top=i=>{const c=y.cc?.[i];if(!c)return null;return Object.entries(c).sort((a,b)=>b[1]-a[1])[0]?.[0]};
 let fill=i=>'#ffffff',trend={};
 if(mode==='good')fill=i=>{const v=vals[i];if(!(v>0))return'#ffffff';const k=top(i),c=k?D.commodities[k].color:'#8a95a0';return mix('#ffffff',c,TINT[bi(b,v)])};
 if(mode==='value')fill=i=>{const v=vals[i];return v>0?VP[bi(b,v)]:'#ffffff'};
 if(mode==='trend'){const full=D.years.filter(q=>q.period==='Jan-Dec'),xs=full.map(q=>q.year),mx=d3a.mean(xs);
  const all=new Set(full.flatMap(q=>Object.keys(q.countries)));for(const i of all){const v=full.map(q=>q.countries[i]||0);if(v.filter(x=>x>0).length<4)continue;const my=d3a.mean(v);let a=0,bb=0,c=0;v.forEach((x,j)=>{a+=(xs[j]-mx)*(x-my);bb+=(xs[j]-mx)**2;c+=(x-my)**2});trend[i]=a/Math.sqrt(bb*c)}
  fill=i=>{const r=trend[i];if(r==null)return'#ffffff';return DIV[[-.5,-.15,.15,.5].filter(t=>r>t).length]}}
 out+=`<path d="${path({type:'Sphere'})}" fill="#e3e9ee"/>`;
 out+=`<path d="${path(d3g.geoGraticule10())}" fill="none" stroke="#d3dbe2" stroke-width=".6"/>`;
 out+=`<defs><pattern id="hs" width="6" height="6" patternUnits="userSpaceOnUse"><rect width="6" height="6" fill="#f6f0e3"/><path d="M0 6L6 0" stroke="#a8874f" stroke-width="1"/></pattern></defs>`;
 for(const f of feats){const d=path(f);if(!d)continue;out+=`<path d="${d}" fill="${f.id==='SDN'?'url(#hs)':fill(f.id)}" stroke="#b9c3cc" stroke-width=".6"/>`}
 if(mode!=='trend'){const mx=rs[0][1];for(const [i,v] of rs.slice().reverse()){if(!cent[i])continue;const w=.8+Math.sqrt(v/mx)*10;const d=path(geoLine(i,routes));if(!d)continue;
   if(routes)out+=`<path d="${d}" fill="none" stroke="#0f4c81" stroke-opacity=".55" stroke-width="${w.toFixed(2)}" stroke-linecap="round" stroke-linejoin="round"/>`;
   else{const a=proj(PS),c=proj(cent[i]),L=Math.hypot(c[0]-a[0],c[1]-a[1]);out+=`<path d="M${a}Q${(a[0]+c[0])/2},${(a[1]+c[1])/2-L*.3} ${c}" fill="none" stroke="#0f4c81" stroke-opacity=".5" stroke-width="${w.toFixed(2)}" stroke-linecap="round"/>`}}}
 // labels: top buyers
 const box=[];{const p0=proj(PS);box.push({x:p0[0]-6,y:p0[1]-8,w:180,h:44})}
 const hit=(a,c)=>a.x<c.x+c.w&&c.x<a.x+a.w&&a.y<c.y+c.h&&c.y<a.y+a.h;
 let lab=mode==='trend'?Object.entries(trend).sort((a,c)=>Math.abs(c[1])-Math.abs(a[1])).slice(0,16).map(([i,r])=>[i,r]):rs.slice(0,labelsN);
 if(mode!=='trend'){const seen=new Set(lab.map(e=>e[0]));for(const reg of ['Americas','Oceania','Europe','Asia','Africa']){const f=rs.find(([i])=>D.regions?.[i]===reg);if(f&&!seen.has(f[0])){lab.push(f);seen.add(f[0])}}}
 for(const [i,v] of lab){if(!cent[i])continue;const p=proj(cent[i]);if(!p||p[0]<20||p[0]>Wd-20)continue;const t1=nm(i),t2=mode==='trend'?'r = '+v.toFixed(2):money(v);const w=Math.max(t1.length*15.5,t2.length*13)+14,bx={x:p[0]+8,y:p[1]-46,w,h:56};if(box.some(k=>hit(k,bx)))continue;box.push(bx);
  out+=`<circle cx="${p[0]}" cy="${p[1]}" r="4.5" fill="#16212b"/><text x="${p[0]+9}" y="${p[1]-18}" class="a">${esc(t1)}</text><text x="${p[0]+9}" y="${p[1]+8}" class="b">${esc(t2)}</text>`}
 // inset: Sudan's north-east, so the Halaib Triangle (drawn as part of Sudan) can be seen at world scale
 {const X=36,Y=498,IW=330,IH=262,ip=d3g.geoMercator().clipExtent([[X,Y+34],[X+IW,Y+IH]]);
  ip.fitExtent([[X,Y+34],[X+IW,Y+IH]],{type:'MultiPoint',coordinates:[[31.2,19.3],[38.4,24.4]]});const pp=d3g.geoPath(ip);
  out+=`<rect x="${X}" y="${Y}" width="${IW}" height="${IH}" fill="#e3e9ee" stroke="#8a95a0" stroke-width="1.2"/>`;
  for(const f of feats){if(!['SDN','EGY','SAU','ERI','LBY','TCD'].includes(f.id))continue;const d=pp(f);if(!d)continue;out+=`<path d="${d}" fill="${f.id==='SDN'?'url(#hs)':(f.id==='EGY'?fill(f.id):'#ffffff')}" stroke="#7d8892" stroke-width="1.1"/>`}
  const p22a=ip([31.2,22]),p22b=ip([37.6,22]);out+=`<path d="M${p22a}L${p22b}" fill="none" stroke="#16212b" stroke-width="1.4" stroke-dasharray="6 4"/>`;
  const tri=[[36.87,22.0],[36.23,22.63],[35.70,22.94],[35.38,22.86],[35.15,22.70],[34.86,22.60],[34.62,22.42],[34.38,22.30],[34.20,22.13],[34.08,22.0]];
  out+=`<path d="M${tri.map(q=>ip(q)).join('L')}Z" fill="none" stroke="#b63a2f" stroke-width="2.6"/>`;
  const lt=ip([35.3,23.55]),la=ip([35.5,22.55]);out+=`<path d="M${lt[0]},${lt[1]+6}L${la[0]},${la[1]-4}" fill="none" stroke="#b63a2f" stroke-width="1.4"/>`;
  out+=`<text x="${lt[0]}" y="${lt[1]}" class="ih" text-anchor="middle">Halaib Triangle</text>`;
  const ts=ip([33.1,20.6]),te=ip([32.3,24.0]),pt=ip(PS);out+=`<text x="${ts[0]}" y="${ts[1]}" class="in" text-anchor="middle">SUDAN</text><text x="${te[0]}" y="${te[1]}" class="in" text-anchor="middle">EGYPT</text>`;
  out+=`<circle cx="${pt[0]}" cy="${pt[1]}" r="5" fill="#fff" stroke="#16212b" stroke-width="2.4"/><text x="${pt[0]-8}" y="${pt[1]+6}" class="is" text-anchor="end">Port Sudan</text>`;
  const l22=ip([31.3,21.82]);out+=`<text x="${l22[0]}" y="${l22[1]+18}" class="is">22°N</text>`;
  out+=`<rect x="${X}" y="${Y}" width="${IW}" height="34" fill="#ffffff" stroke="#8a95a0" stroke-width="1.2"/><text x="${X+12}" y="${Y+24}" class="it">Sudan's north-east</text>`}
 const ps=proj(PS),kr=proj(KRT);out+=`<circle cx="${ps[0]}" cy="${ps[1]}" r="7" fill="#fff" stroke="#16212b" stroke-width="3"/><text x="${ps[0]+12}" y="${ps[1]+28}" class="c">Port Sudan</text>`;
 // legend: a horizontal band under the map
 const MH=Ht; let LH2=96, items=[], title='';
 if(mode==='good'){const by={};for(const [i,v] of rs){const k=top(i)||'none';by[k]=(by[k]||0)+v}
  title=legendTitle||'Main good bought, by buyer';
  items=Object.entries(by).sort((a,c)=>(a[0]==='none')-(c[0]==='none')||c[1]-a[1]).slice(0,9).map(([k,v])=>[k==='none'?'#8a95a0':D.commodities[k].color,(k==='none'?'No goods split':D.commodities[k].en)+' '+money(v)])}
 if(mode==='value'){title=legendTitle;items=[[VP[0],'under '+money(b[0])],[VP[1],money(b[0])+' to '+money(b[1])],[VP[2],money(b[1])+' to '+money(b[2])],[VP[3],money(b[2])+' to '+money(b[3])],[VP[4],'over '+money(b[3])]]}
 if(mode==='trend'){title=legendTitle;items=[[DIV[0],'r < −0.5, falling'],[DIV[1],'−0.5 to −0.15'],[DIV[2],'−0.15 to 0.15'],[DIV[3],'0.15 to 0.5'],[DIV[4],'r > 0.5, rising']]}
 let L=`<rect x="0" y="${MH}" width="${Wd}" height="400" fill="#ffffff"/><line x1="0" x2="${Wd}" y1="${MH+.5}" y2="${MH+.5}" stroke="#d2d9df"/><text x="14" y="${MH+38}" class="lh">${esc(title)}</text>`;
 // equal columns: each item gets the same slot, square and text share one centre line
 {const n=items.length,cols=Math.min(n,n>5?5:n),rowsN=Math.ceil(n/cols),slot=(Wd-28)/cols,sq=26;
  items.forEach(([c,t],k)=>{const cx=14+(k%cols)*slot,cy=MH+74+Math.floor(k/cols)*40;
   L+=`<rect x="${cx}" y="${cy-sq/2}" width="${sq*1.6}" height="${sq}" fill="${c}" stroke="#9aa5ae" stroke-width="1"/><text x="${cx+sq*1.6+12}" y="${cy}" dominant-baseline="central" class="l">${esc(t)}</text>`})
  LH2=58+rowsN*40}
 const svg=`<svg xmlns="http://www.w3.org/2000/svg" width="${Wd}" height="${Ht+LH2}" viewBox="0 0 ${Wd} ${Ht+LH2}"><style>text{font-family:'Source Sans 3',sans-serif;paint-order:stroke;stroke:#fff;stroke-width:4px;stroke-linejoin:round}.a{font-size:30px;font-weight:700;fill:#16212b}.b{font-size:26px;fill:#3d4852}.c{font-size:28px;font-weight:700;fill:#16212b}.l{font-size:26px;fill:#16212b;stroke:none}.lh{font-size:27px;font-weight:700;fill:#16212b;stroke:none}.ih{font-size:22px;font-weight:700;fill:#b63a2f}.in{font-size:21px;font-weight:700;fill:#53606b;letter-spacing:2px;stroke:none}.is{font-size:19px;fill:#16212b}.it{font-size:21px;font-weight:700;fill:#16212b;stroke:none}</style><rect width="${Wd}" height="${Ht+LH2}" fill="#ffffff"/>${out}${L}</svg>`;
 fs.writeFileSync('build/'+file+'.svg',svg)}
map({year:2008,mode:'good',file:'map_2008',labelsN:14});
map({year:2018,mode:'good',file:'map_2018',labelsN:14});
map({year:2025,mode:'good',file:'map_2025',labelsN:14});
map({year:2024,mode:'value',file:'map_routes_2024',routes:true,labelsN:14,legendTitle:'Exports by buyer, 2024'});
map({year:2025,mode:'trend',file:'map_trend',extent:'world',legendTitle:'Trend of purchases, 2003–2025 (Pearson r)'});
console.log('maps done');
