const fs=require('fs');const c=require('i18n-iso-countries');
c.registerLocale(require('i18n-iso-countries/langs/ar.json'));c.registerLocale(require('i18n-iso-countries/langs/en.json'));
const topo=JSON.parse(fs.readFileSync('node_modules/world-atlas/countries-50m.json'));
const ts=require('topojson-simplify');
let t=ts.presimplify(topo);t=ts.simplify(t,ts.quantile(t,0.12));
const names={};
for(const g of t.objects.countries.geometries){const a3=c.numericToAlpha3(g.id)||(g.properties.name==='Kosovo'?'XKX':g.properties.name==='N. Cyprus'?'CYN':g.properties.name==='Somaliland'?'SOL':null);
 g.id=a3||('X'+g.id);if(a3){names[a3]=[c.getName(a3,'ar')||g.properties.name,c.getName(a3,'en')]} g.properties={};}
delete t.objects.land;
const tc=require('topojson-client');t=tc.quantize?t:t;
fs.mkdirSync('build',{recursive:true});fs.writeFileSync('build/world.json',JSON.stringify(t));fs.writeFileSync('build/names.json',JSON.stringify(names));
console.log(fs.statSync('world.json').size, Object.keys(names).length, names.SDN, names.ARE);
