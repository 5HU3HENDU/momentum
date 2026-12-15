import os, csv, json, statistics, datetime, urllib.request, io, time
BASE=os.path.expanduser("~/workspace/momentum")
CACHE=os.path.join(BASE,"bhavcopy"); os.makedirs(CACHE,exist_ok=True)
END=datetime.date(2026,12,15)
# fetch ~110 calendar days back to get >=57 trading sessions
sessions=[]
d=END
while len(sessions)<75 and (END-d).days<140:
    if d.weekday()<5:
        fn=os.path.join(CACHE,d.strftime("%d%m%Y")+".csv")
        if not os.path.exists(fn) or os.path.getsize(fn)<50000:
            url=f"https://nsearchives.nseindia.com/products/content/sec_bhavdata_full_{d.strftime('%d%m%Y')}.csv"
            try:
                req=urllib.request.Request(url,headers={"User-Agent":"Mozilla/5.0"})
                data=urllib.request.urlopen(req,timeout=30).read()
                if len(data)>50000:
                    open(fn,"wb").write(data); print("fetched",d,len(data))
                else:
                    print("skip small",d,len(data)); open(fn+".miss","w").write("1")
            except Exception as e:
                print("miss",d,e)
            time.sleep(0.15)
        if os.path.exists(fn) and os.path.getsize(fn)>50000:
            sessions.append(d)
    d-=datetime.timedelta(days=1)
sessions=sorted(sessions)
import hashlib
seen=set(); uniq=[]
for d in sessions:
    h=hashlib.md5(open(os.path.join(CACHE,d.strftime("%d%m%Y")+".csv"),"rb").read()).hexdigest()
    if h in seen: print("dup holiday file dropped",d); continue
    seen.add(h); uniq.append(d)
sessions=uniq
print("sessions",len(sessions),sessions[0],sessions[-1])
# parse EQ only
series={}  # sym -> {date:(close,vol,turnover_lacs)}
for d in sessions:
    fn=os.path.join(CACHE,d.strftime("%d%m%Y")+".csv")
    with open(fn,newline='',encoding='utf-8',errors='ignore') as f:
        r=csv.DictReader(f)
        # normalize keys strip
        for row in r:
            row={k.strip(): (v.strip() if isinstance(v,str) else v) for k,v in row.items() if k}
            if row.get("SERIES")!="EQ": continue
            sym=row["SYMBOL"]
            try:
                close=float(row["CLOSE_PRICE"]); vol=float(row["TTL_TRD_QNTY"]); prev=float(row["PREV_CLOSE"])
                turn=float(row.get("TURNOVER_LACS") or 0)
            except: continue
            if close<=0: continue
            series.setdefault(sym,{})[d.isoformat()]=(close,vol,turn,prev)
last7=[d.isoformat() for d in sessions[-7:]]
last5=last7[-5:]
print("last7",last7)
results=[]
for sym,mp in series.items():
    dates=sorted(mp.keys())
    # require traded all last7 and at least 57 sessions total, and 50 prior to first of last7
    if any(d not in mp for d in last7): continue
    idx={d:i for i,d in enumerate(dates)}
    if idx[last7[0]]<50: continue
    vp=[]
    ok=True
    for d in last7:
        i=idx[d]
        if i<50: ok=False; break
        base=statistics.median(mp[dates[j]][1] for j in range(i-50,i))
        if base<=0: ok=False; break
        close,vol,turn,prev=mp[d]
        pct=(close/prev-1)*100 if prev>0 else 0
        vp.append(round(vol/base*pct,2))
    if not ok: continue
    # trapezoidal AUC, dx=1 session
    auc=sum((vp[i]+vp[i+1])/2 for i in range(len(vp)-1))
    # detail last5
    detail=[]
    for d in last5:
        close,vol,turn,prev=mp[d]
        detail.append([d,round(close,2),int(vol)])
    # vp for last5 aligned
    vp5=vp[-5:]
    price7=(mp[last7[-1]][0]/mp[last7[0]][3]-1)*100  # vs prev close before last7 start approx
    results.append({
        "s":sym,"auc":round(auc,1),"price":round(mp[last7[-1]][0],2),
        "p7":round(price7,2),"vp":vp,"vp5":vp5,
        "turn":round(mp[last7[-1]][2],1),  # lacs
        "d5":detail,
        "vp3":round(sum(vp[-3:])/3,1),
    })
results.sort(key=lambda x:-x["auc"])
print("qualifying",len(results))
for i,r in enumerate(results[:15],1): print(i,r["s"],r["auc"],r["price"],r["p7"],r["vp"])
qh=[(i+1,r) for i,r in enumerate(results) if r["s"]=="QUICKHEAL"]
print("QUICKHEAL",qh)
rel=[(i+1,r) for i,r in enumerate(results) if r["s"]=="RELIANCE"]
print("RELIANCE",rel)
out={"dates7":last7,"dates5":last5,"generated":"2026-12-16","universe":len(results),"stocks":results}
json.dump(out,open(os.path.join(BASE,"all-data.json"),"w"),separators=(',',':'))
print("json bytes",os.path.getsize(os.path.join(BASE,"all-data.json")))
