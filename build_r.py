import os,csv,json,math,datetime
BASE=os.path.expanduser("~/workspace/momentum"); CACHE=os.path.join(BASE,"bhavcopy")
dates=[datetime.date(2026,12,d) for d in (8,9,10,11,14,15,16)]
names={}
try:
 with open(os.path.join(BASE,"equity_l.csv"),newline="",encoding="utf-8",errors="ignore") as f:
  for row in csv.DictReader(f):
   names[row["SYMBOL"].strip()]=row["NAME OF COMPANY"].strip()
except FileNotFoundError: pass
series={}
for d in dates:
 fn=os.path.join(CACHE,d.strftime("%d%m%Y")+".csv")
 with open(fn,newline='',encoding='utf-8',errors='ignore') as f:
  for row in csv.DictReader(f):
   row={k.strip():(v.strip() if isinstance(v,str) else v) for k,v in row.items() if k}
   if row.get("SERIES")!="EQ": continue
   try: close=float(row["CLOSE_PRICE"]); vol=float(row["TTL_TRD_QNTY"])
   except: continue
   if close<=0: continue
   series.setdefault(row["SYMBOL"],{})[d.isoformat()]=(close,vol)
def corr(x,y):
 mx=sum(x)/len(x); my=sum(y)/len(y)
 den=math.sqrt(sum((a-mx)**2 for a in x)*sum((b-my)**2 for b in y))
 return sum((a-mx)*(b-my) for a,b in zip(x,y))/den if den else 0
stocks=[]
for sym,m in series.items():
 if len(m)<7: continue
 p=[m[d.isoformat()][0] for d in dates]; v=[m[d.isoformat()][1] for d in dates]
 if len(set(p))<2 or len(set(v))<2: continue
 best=max((min(corr(p[-n:],list(range(n))),corr(v[-n:],list(range(n)))),n) for n in range(3,8)); n=best[1]; rp=corr(p[-n:],list(range(n))); rv=corr(v[-n:],list(range(n))); stocks.append({"s":sym,"name":names.get(sym,sym),"r":round(best[0],3),"win":n,"pw":round((p[-1]/p[-n]-1)*100,2),"score":round((best[0]*(p[-1]/p[-n]-1)*100) if best[0]>0 else -abs(best[0]*(p[-1]/p[-n]-1)*100),2),"rp":round(rp,3),"rv":round(rv,3),"p":p,"p7":round((p[-1]/p[0]-1)*100,2),"turn":round(sum(a*b for a,b in zip(p,v))/7/1e7,2),"v":[int(x) for x in v]})
stocks.sort(key=lambda x:-x["score"])
data={"mylist":['CPPLUS', 'ANANDRATHI', 'ATHERENERG', '360ONE', 'ACEVECTOR', 'ACMESOLAR', 'AEQUS', 'AFFLE', 'ALGOQUANT', 'ARE&M', 'ANGELONE', 'AQYLON', 'ARCIL', 'AIIL', 'AVANCE', 'AVANTEL', 'CCAVENUE', 'BAJAJHLDNG', 'BELRISE', 'BEML', 'BDL', 'BEL', 'BHARTIARTL', 'BHARTIHEXA', 'GROWW', 'BSOFT', 'BBOX', 'BLS', 'BLUECLOUDS', 'BCG', 'BSE', 'NSE', 'CDSL', 'COFORGE', 'COMFINTE', 'CAMS', 'CRISIL', 'CUPID', 'CYIENT', 'DATAPATTNS', 'DELHIVERY', 'DELTACORP', 'DEVYANI', 'DIXON', 'EASEMYTRIP', 'ECLERX', 'EMPOWER', 'ESDS', 'ETERNAL', 'FCSSOFT', 'FSL', 'FRACTAL', 'GATECH', 'GAJA', 'GENESYS', 'GMRAIRPORT', 'GTLINFRA', 'HAPPSTMNDS', 'HCLTECH', 'HDFCAMC', 'HEGAM', 'HEXT', 'HFCL', 'HAL', 'ICICIAMC', 'IDFCFIRSTB', 'IEX', 'IRCTC', 'IRFC', 'INDOTHAI', 'INDUSTOWER', 'NAUKRI', 'INFY', 'INTELLECT', 'IGIL', 'IKS', 'ITI', 'JIOFIN', 'JPL', 'KAYNES', 'KELLTONTEC', 'KFINTECH', 'KPITTECH', 'LTTS', 'IXIGO', 'LENSKART', 'LTM', 'MCLOUD', 'MEESHO', 'MILKYMIST', 'MONEYVIEW', 'MOSCHIP', 'MPHASIS', 'MCX', 'NAZARA', 'NETWEB', 'NAM-INDIA', 'NUVAMA', 'PAYTM', 'MOBIKWIK', 'KISSHT', 'PACEDIGITK', 'POLICYBZR', 'PERSISTENT', 'PINELABS', 'PREMIERENE', 'PVRINOX', 'RSYSTEMS', 'RADICO', 'RVNL', 'RAILTEL', 'REDINGTON', 'RCOM', 'RITES', 'SAGILITY', 'SBIFUNDS', 'SHADOWFAX', 'SHAREINDIA', 'SHIPROCKET', 'SKYWAYS', 'STLNETWORK', 'SUBEXLTD', 'SWIGGY', 'TATACOMM', 'TCS', 'TATAELXSI', 'TATAINVEST', 'TATATECH', 'TECHM', 'TEJASNET', 'TURTLEMINT', 'UBL', 'UNITDSPR', 'URBANCO', 'UTIAMC', 'VAKRANGEE', 'VIKRAMSOLR', 'IDEA', 'WAAREEENER', 'CORDELIA', 'WIPRO', 'XTRANET', 'YATRA', 'ZAGGLE', 'PFOCUS', 'STLTECH', 'SYRMA', 'TONBO', 'TFCILTD', 'WEBELSOLAR', 'ZENTEC', 'AMAGI'],"dates":[d.isoformat() for d in dates],"stocks":stocks}
open(os.path.join(BASE,"r-data.json"),"w").write(json.dumps(data))
print(len(stocks),stocks[0],stocks[-1])
for s in stocks:
 if s["s"]=="QUICKHEAL": print("QUICKHEAL",s,stocks.index(s)+1)
html=r'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Co-Trend Score — Momentum</title>
<style>
:root{color-scheme:light}*{box-sizing:border-box}body{margin:0;font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif;background:#f7f5ef;color:#1c2430}
header{background:#f7f5efee;backdrop-filter:blur(8px);padding:14px 16px;border-bottom:1px solid #e3ddd0;z-index:5}
h1{font-size:20px;margin:0 0 4px}.sub{color:#6b7686;font-size:13px;line-height:1.45}.sub a{color:#2563eb}
.controls{display:flex;gap:8px;margin-top:10px;flex-wrap:wrap}input{flex:1;min-width:180px;padding:11px 12px;border-radius:10px;border:1px solid #d8d2c4;background:#fff;color:#1c2430;font-size:16px}
button{padding:11px 14px;border-radius:10px;border:1px solid #d8d2c4;background:#fff;color:#1c2430;font-size:14px;cursor:pointer}
main{padding:12px;max-width:1100px;margin:auto}.count{color:#6b7686;font-size:13px;margin:4px 4px 10px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(320px,1fr));gap:12px}
.card{background:#fff;border:1px solid #e3ddd0;box-shadow:0 1px 4px #0000000d;border-radius:14px;padding:12px}
.top{display:flex;justify-content:space-between;align-items:baseline;gap:10px}.name{font-weight:700;font-size:17px}.rank{color:#8a94a6;font-size:12px}
.r{font-size:22px;font-weight:800}.pos{color:#15803d}.neg{color:#dc2626}.mid{color:#b45309}
.meta{color:#6b7686;font-size:12px;margin:2px 0 8px}svg{width:100%;height:auto;display:block}
.legend{font-size:12px;color:#6b7686;display:flex;gap:14px;margin-top:6px}.dot{display:inline-block;width:10px;height:10px;border-radius:50%;background:#2563eb}.bar{display:inline-block;width:10px;height:10px;background:#f59e0b99}
.vals{font-size:11px;color:#5b6575;line-height:1.6;margin-top:8px;word-break:break-word}
footer{color:#6b7686;font-size:12px;padding:16px;line-height:1.6;max-width:1100px;margin:auto}
@media(max-width:560px){.grid{grid-template-columns:1fr}h1{font-size:18px}}
</style></head><body>
<header><h1>Co-Trend: Price ↑ + Volume ↑</h1>
<div class="sub">For each stock, best window of last 3–7 trading days (<span id="dates"></span>): ranked by r × window price change %. r = min(corr(price, time), corr(volume, time)) in that window. High only if BOTH price and volume rising. Sorted highest first. <a href="index.html">← VP Force ranking</a></div>
<div class="controls"><input id="q" placeholder="Search stock…" autocomplete="off"><button id="flip">Show lowest score first</button><button id="mylist">My List</button><button data-turn="0">All turnover</button><button data-turn="1">≥₹1cr/day</button><button data-turn="5">≥₹5cr/day</button><button data-turn="10">≥₹10cr/day</button></div></header>
<main><div class="count" id="count"></div><div class="grid" id="grid"></div><div style="text-align:center;margin:16px"><button id="more">Show more</button></div></main>
<footer>Each graph: blue line = actual closing price (own scale), yellow bars = actual volume (own scale), best window only. Score is min of the two trend correlations, raw values. Source: NSE bhavcopy.</footer>
<script>
const DATA=__DATA__;
document.getElementById('dates').textContent=DATA.dates[0]+' to '+DATA.dates[6];
let dir=1,shown=120,minTurn=1,myOnly=false;const MY=new Set(DATA.mylist||[]);try{const saved=JSON.parse(localStorage.getItem('cotrend-chips')||'{}');if(saved.dir)dir=saved.dir;if(saved.minTurn!==undefined)minTurn=saved.minTurn;if(saved.myOnly!==undefined)myOnly=saved.myOnly;}catch(e){} function saveChips(){try{localStorage.setItem('cotrend-chips',JSON.stringify({dir,minTurn,myOnly}))}catch(e){}}
const fmtV=v=>v>=1e7?(v/1e7).toFixed(2)+' cr':v>=1e5?(v/1e5).toFixed(1)+' lakh':v.toLocaleString('en-IN');
function graph(s){
 const W=360,PL=36,PR=36;const p=s.p.slice(-s.win),v=s.v.slice(-s.win),dates=DATA.dates.slice(-s.win);
 const pmin=Math.min(...p),pmax=Math.max(...p),vmax=Math.max(...v),pad=(pmax-pmin)*0.18||1;
 const X=i=>PL+i*(W-PL-PR)/Math.max(1,p.length-1);
 const PT=18,PH=78,VT=122,VH=38,H=190;
 const Y=val=>PT+PH-((val-(pmin-pad))/((pmax+pad)-(pmin-pad)))*PH;
 const bw=Math.min(34,(W-PL-PR)/p.length*0.5);
 let grid=[0,1].map(f=>`<line x1="${PL}" y1="${PT+f*PH}" x2="${W-PR}" y2="${PT+f*PH}" stroke="#eee8da"/>`).join('');
 let pts=p.map((val,i)=>X(i).toFixed(1)+','+Y(val).toFixed(1)).join(' ');
 let area=`M${X(0)},${PT+PH} `+p.map((val,i)=>`L${X(i).toFixed(1)},${Y(val).toFixed(1)}`).join(' ')+` L${X(p.length-1)},${PT+PH} Z`;
 let dots=p.map((val,i)=>`<circle cx="${X(i).toFixed(1)}" cy="${Y(val).toFixed(1)}" r="3.2" fill="#fff" stroke="#2563eb" stroke-width="2"/>`).join('');
 let first=p.map((val,i)=>`<text x="${X(i)}" y="${Math.max(11,Y(val)-9)}" fill="#2563eb" font-size="9" font-weight="600" text-anchor="middle">₹${val}</text>`).join('');
 let last='';
 let bars=v.map((val,i)=>{const h=Math.max(2,(val/vmax)*VH);return `<rect x="${(X(i)-bw/2).toFixed(1)}" y="${(VT+VH-h).toFixed(1)}" width="${bw.toFixed(1)}" height="${h.toFixed(1)}" fill="#f59e0b" opacity="${i===v.length-1?0.95:0.45}" rx="3"/>`}).join('');
 let vlabs=v.map((val,i)=>`<text x="${X(i)}" y="${(VT+VH-Math.max(2,(val/vmax)*VH)-4).toFixed(1)}" fill="#92400e" font-size="8.5" font-weight="600" text-anchor="middle">${fmtV(val)}</text>`).join('');
 let vlab=`<text x="${PL}" y="${VT-5}" fill="#b45309" font-size="9.5" font-weight="600">VOLUME</text>`;
 let plab=`<text x="${PL}" y="11" fill="#2563eb" font-size="9.5" font-weight="600">PRICE</text>`;
 let labels=dates.map((d,i)=>`<text x="${X(i)}" y="${H-6}" fill="#8a94a6" font-size="9.5" text-anchor="middle">${d.slice(8)}/${d.slice(5,7)}</text>`).join('');
 return `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${s.s} price and volume graph">${plab}${grid}<polyline points="${pts}" fill="none" stroke="#2563eb" stroke-width="2.5" stroke-linejoin="round" stroke-linecap="round"/>${dots}${first}${last}${vlab}${bars}${vlabs}${labels}</svg>`;
}
function render(){
 const q=document.getElementById('q').value.trim().toUpperCase();
 let list=DATA.stocks.filter(s=>(!q||s.s.includes(q)||(s.name||'').toUpperCase().includes(q))&&(myOnly?MY.has(s.s):(s.turn>=minTurn&&s.p[6]>=20)));
 if(dir<0)list=[...list].reverse();
 const total=list.length; list=list.slice(0,shown);
 document.getElementById('count').textContent=`Showing ${list.length} of ${total} stocks · ${DATA.stocks.length} total with all 7 sessions`;
 document.getElementById('grid').innerHTML=list.map(s=>{
  const rank=DATA.stocks.indexOf(s)+1;
  const cls=s.score>0?'pos':s.score<0?'neg':'mid';
  return `<article class="card"><div class="top"><div><span class="rank">#${rank}</span> <a class="name" style="color:#1c2430;text-decoration:none" target="_blank" rel="noopener" href="https://www.google.com/finance/quote/${encodeURIComponent(s.s)}:NSE">${s.name||s.s} <span style="color:#8a94a6;font-size:13px">(${s.s}) ↗</span></a></div><div class="r ${cls}">${s.score>=0?'+':''}${s.score.toFixed(1)}</div></div>
  <div class="meta">r ${s.r>=0?'+':''}${s.r.toFixed(3)} × window ${s.pw>=0?'+':''}${s.pw}% · Best window: last ${s.win} sessions · Price trend ${s.rp>=0?'+':''}${s.rp.toFixed(3)} · Volume trend ${s.rv>=0?'+':''}${s.rv.toFixed(3)} · 7d ${s.p7>=0?'+':''}${s.p7}% · ₹${s.p[6].toLocaleString('en-IN')} · turnover ₹${s.turn}cr/day</div>${graph(s)}
  <div class="legend" style="display:none"><span><span class="dot"></span> Price ₹${Math.min(...s.p.slice(-s.win))}–₹${Math.max(...s.p.slice(-s.win))}</span><span><span class="bar"></span> Volume max ${fmtV(Math.max(...s.v.slice(-s.win)))}</span></div>
  <div class="vals">Price: ${s.p.slice(-s.win).map(x=>'₹'+x).join(' → ')}<br>Volume: ${s.v.slice(-s.win).map(fmtV).join(' → ')}</div></article>`;
 }).join('')||'<p>No stock matches.</p>';
 document.getElementById('more').style.display=total>shown?'':'none';
}
document.getElementById('q').addEventListener('input',()=>{shown=120;render()});
document.getElementById('more').onclick=()=>{shown+=120;render()};
document.querySelectorAll('[data-turn]').forEach(b=>b.onclick=()=>{minTurn=+b.dataset.turn;saveChips();shown=120;document.querySelectorAll('[data-turn]').forEach(x=>x.style.outline=x===b?'2px solid #7cc4ff':'');render()});
document.getElementById('mylist').onclick=e=>{myOnly=!myOnly;saveChips();shown=120;e.target.style.outline=myOnly?'2px solid #2563eb':'';e.target.textContent=myOnly?'My List: ON':'My List';render()};
document.getElementById('flip').onclick=e=>{dir*=-1;saveChips();shown=120;e.target.textContent=dir>0?'Show lowest score first':'Show highest score first';render()};
document.querySelectorAll('[data-turn]').forEach(x=>x.style.outline=+x.dataset.turn===minTurn?'2px solid #2563eb':'');const ml=document.getElementById('mylist');ml.style.outline=myOnly?'2px solid #2563eb':'';ml.textContent=myOnly?'My List: ON':'My List';document.getElementById('flip').textContent=dir>0?'Show lowest score first':'Show highest score first';render();
</script></body></html>'''
open(os.path.join(BASE,"r.html"),"w").write(html.replace("__DATA__",json.dumps(data)))
print("r.html bytes",os.path.getsize(os.path.join(BASE,"r.html")))