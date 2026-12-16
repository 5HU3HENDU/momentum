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
 best=max((min(corr(p[-n:],list(range(n))),corr(v[-n:],list(range(n)))),n) for n in range(3,8)); n=best[1]; rp=corr(p[-n:],list(range(n))); rv=corr(v[-n:],list(range(n))); stocks.append({"s":sym,"name":names.get(sym,sym),"r":round(best[0],3),"win":n,"rp":round(rp,3),"rv":round(rv,3),"p":p,"p7":round((p[-1]/p[0]-1)*100,2),"turn":round(sum(a*b for a,b in zip(p,v))/7/1e7,2),"v":[int(x) for x in v]})
stocks.sort(key=lambda x:-x["r"])
data={"dates":[d.isoformat() for d in dates],"stocks":stocks}
open(os.path.join(BASE,"r-data.json"),"w").write(json.dumps(data))
print(len(stocks),stocks[0],stocks[-1])
for s in stocks:
 if s["s"]=="QUICKHEAL": print("QUICKHEAL",s,stocks.index(s)+1)
html=r'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Co-Trend Score — Momentum</title>
<style>
:root{color-scheme:dark}*{box-sizing:border-box}body{margin:0;font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif;background:#0b0e14;color:#e8ecf3}
header{position:sticky;top:0;background:#0b0e14ee;backdrop-filter:blur(8px);padding:14px 16px;border-bottom:1px solid #1e2635;z-index:5}
h1{font-size:20px;margin:0 0 4px}.sub{color:#93a1b5;font-size:13px;line-height:1.45}.sub a{color:#7cc4ff}
.controls{display:flex;gap:8px;margin-top:10px;flex-wrap:wrap}input{flex:1;min-width:180px;padding:11px 12px;border-radius:10px;border:1px solid #2a364a;background:#121826;color:#fff;font-size:16px}
button{padding:11px 14px;border-radius:10px;border:1px solid #2a364a;background:#182135;color:#e8ecf3;font-size:14px;cursor:pointer}
main{padding:12px;max-width:1100px;margin:auto}.count{color:#93a1b5;font-size:13px;margin:4px 4px 10px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(320px,1fr));gap:12px}
.card{background:#121826;border:1px solid #1e2635;border-radius:14px;padding:12px}
.top{display:flex;justify-content:space-between;align-items:baseline;gap:10px}.name{font-weight:700;font-size:17px}.rank{color:#93a1b5;font-size:12px}
.r{font-size:22px;font-weight:800}.pos{color:#35d07f}.neg{color:#ff6b6b}.mid{color:#f5c542}
.meta{color:#93a1b5;font-size:12px;margin:2px 0 8px}svg{width:100%;height:auto;display:block}
.legend{font-size:12px;color:#93a1b5;display:flex;gap:14px;margin-top:6px}.dot{display:inline-block;width:10px;height:10px;border-radius:50%;background:#7cc4ff}.bar{display:inline-block;width:10px;height:10px;background:#f5c54288}
.vals{font-size:11px;color:#aeb9ca;line-height:1.6;margin-top:8px;word-break:break-word}
footer{color:#93a1b5;font-size:12px;padding:16px;line-height:1.6;max-width:1100px;margin:auto}
@media(max-width:560px){.grid{grid-template-columns:1fr}h1{font-size:18px}}
</style></head><body>
<header><h1>Co-Trend: Price ↑ + Volume ↑</h1>
<div class="sub">For each stock, best window of last 3–7 trading days (<span id="dates"></span>): score = min(corr(price, time), corr(volume, time)) in that window. High only if BOTH price and volume rising. Sorted highest first. <a href="index.html">← VP Force ranking</a></div>
<div class="controls"><input id="q" placeholder="Search stock…" autocomplete="off"><button id="flip">Show lowest score first</button><button data-turn="0">All turnover</button><button data-turn="1">≥₹1cr/day</button><button data-turn="5">≥₹5cr/day</button><button data-turn="10">≥₹10cr/day</button></div></header>
<main><div class="count" id="count"></div><div class="grid" id="grid"></div><div style="text-align:center;margin:16px"><button id="more">Show more</button></div></main>
<footer>Each graph: blue line = actual closing price (own scale), yellow bars = actual volume (own scale), best window only. Score is min of the two trend correlations, raw values. Source: NSE bhavcopy.</footer>
<script>
const DATA=__DATA__;
document.getElementById('dates').textContent=DATA.dates[0]+' to '+DATA.dates[6];
let dir=1,shown=120,minTurn=1;
const fmtV=v=>v>=1e7?(v/1e7).toFixed(2)+' cr':v>=1e5?(v/1e5).toFixed(1)+' lakh':v.toLocaleString('en-IN');
function graph(s){
 const W=340,H=150,P=8;const p=s.p.slice(-s.win),v=s.v.slice(-s.win),dates=DATA.dates.slice(-s.win);
 const pmin=Math.min(...p),pmax=Math.max(...p),vmax=Math.max(...v);
 const X=i=>P+i*(W-2*P)/Math.max(1,p.length-1), Y=val=>H-18-((val-pmin)/((pmax-pmin)||1))*(H-42);
 const bw=(W-2*P)/p.length*0.62;
 let bars=v.map((val,i)=>`<rect x="${(X(i)-bw/2).toFixed(1)}" y="${(H-18-(val/vmax)*(H-42)).toFixed(1)}" width="${bw.toFixed(1)}" height="${((val/vmax)*(H-42)).toFixed(1)}" fill="#f5c542" opacity="0.45" rx="2"/>`).join('');
 let pts=p.map((val,i)=>X(i).toFixed(1)+','+Y(val).toFixed(1)).join(' ');
 let dots=p.map((val,i)=>`<circle cx="${X(i).toFixed(1)}" cy="${Y(val).toFixed(1)}" r="3" fill="#7cc4ff"/>`).join('');
 let labels=dates.map((d,i)=>`<text x="${X(i)}" y="${H-4}" fill="#93a1b5" font-size="9" text-anchor="middle">${d.slice(8)}/${d.slice(5,7)}</text>`).join('');
 return `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${s.s} price and volume graph">${bars}<polyline points="${pts}" fill="none" stroke="#7cc4ff" stroke-width="2.5"/>${dots}${labels}</svg>`;
}
function render(){
 const q=document.getElementById('q').value.trim().toUpperCase();
 let list=DATA.stocks.filter(s=>(!q||s.s.includes(q)||(s.name||'').toUpperCase().includes(q))&&s.turn>=minTurn&&s.p[6]>=20);
 if(dir<0)list=[...list].reverse();
 const total=list.length; list=list.slice(0,shown);
 document.getElementById('count').textContent=`Showing ${list.length} of ${total} stocks · ${DATA.stocks.length} total with all 7 sessions`;
 document.getElementById('grid').innerHTML=list.map(s=>{
  const rank=DATA.stocks.indexOf(s)+1;
  const cls=s.r>=0.5?'pos':s.r<=-0.5?'neg':'mid';
  return `<article class="card"><div class="top"><div><span class="rank">#${rank}</span> <a class="name" style="color:#e8ecf3;text-decoration:none" target="_blank" rel="noopener" href="https://www.google.com/finance/quote/${encodeURIComponent(s.s)}:NSE">${s.name||s.s} <span style="color:#93a1b5;font-size:13px">(${s.s}) ↗</span></a></div><div class="r ${cls}">${s.r>=0?'+':''}${s.r.toFixed(3)}</div></div>
  <div class="meta">Best window: last ${s.win} sessions · Price trend ${s.rp>=0?'+':''}${s.rp.toFixed(3)} · Volume trend ${s.rv>=0?'+':''}${s.rv.toFixed(3)} · 7d ${s.p7>=0?'+':''}${s.p7}% · ₹${s.p[6].toLocaleString('en-IN')} · turnover ₹${s.turn}cr/day</div>${graph(s)}
  <div class="legend"><span><span class="dot"></span> Price ₹${Math.min(...s.p.slice(-s.win))}–₹${Math.max(...s.p.slice(-s.win))}</span><span><span class="bar"></span> Volume max ${fmtV(Math.max(...s.v.slice(-s.win)))}</span></div>
  <div class="vals">Price: ${s.p.slice(-s.win).map(x=>'₹'+x).join(' → ')}<br>Volume: ${s.v.slice(-s.win).map(fmtV).join(' → ')}</div></article>`;
 }).join('')||'<p>No stock matches.</p>';
 document.getElementById('more').style.display=total>shown?'':'none';
}
document.getElementById('q').addEventListener('input',()=>{shown=120;render()});
document.getElementById('more').onclick=()=>{shown+=120;render()};
document.querySelectorAll('[data-turn]').forEach(b=>b.onclick=()=>{minTurn=+b.dataset.turn;shown=120;document.querySelectorAll('[data-turn]').forEach(x=>x.style.outline=x===b?'2px solid #7cc4ff':'');render()});
document.getElementById('flip').onclick=e=>{dir*=-1;shown=120;e.target.textContent=dir>0?'Show lowest score first':'Show highest score first';render()};
document.querySelector('[data-turn="1"]').style.outline='2px solid #7cc4ff';render();
</script></body></html>'''
open(os.path.join(BASE,"r.html"),"w").write(html.replace("__DATA__",json.dumps(data)))
print("r.html bytes",os.path.getsize(os.path.join(BASE,"r.html")))