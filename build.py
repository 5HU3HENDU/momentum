import urllib.request,urllib.parse,json,datetime,statistics,time,os
symbols=["ADANIPORTS","ASIANPAINT","AXISBANK","BAJFINANCE","BAJAJFINSV","BEL","BHARTIARTL","ETERNAL","HCLTECH","HDFCBANK","HINDUNILVR","ICICIBANK","INFY","INDIGO","ITC","KOTAKBANK","LT","M&M","MARUTI","NTPC","POWERGRID","RELIANCE","SBIN","SUNPHARMA","TCS","TATASTEEL","TECHM","TITAN","TRENT","ULTRACEMCO","QUICKHEAL"]
def fetch(sym):
    y=urllib.parse.quote(sym)+".NS"
    url=f"https://query1.finance.yahoo.com/v8/finance/chart/{y}?range=6mo&interval=1d"
    req=urllib.request.Request(url,headers={"User-Agent":"Mozilla/5.0"})
    d=json.load(urllib.request.urlopen(req,timeout=20)); r=d['chart']['result'][0]; q=r['indicators']['quote'][0]; rows=[]
    for i,t in enumerate(r['timestamp']):
        if q['close'][i] is None: continue
        rows.append([datetime.datetime.fromtimestamp(t,datetime.timezone.utc).date().isoformat(),q['open'][i],q['high'][i],q['low'][i],q['close'][i],q['volume'][i] or 0])
    # latest session null close -> meta
    meta=r['meta']
    if rows and rows[-1][0]=="2026-12-14" and meta.get('regularMarketPrice'):
        # check if meta is Dec15: regularMarketTime
        mt=datetime.datetime.fromtimestamp(meta['regularMarketTime'],datetime.timezone.utc).date().isoformat()
        if mt>"2026-12-14":
            rows.append(["2026-12-15",meta['regularMarketPrice'],meta['regularMarketPrice'],meta['regularMarketPrice'],meta['regularMarketPrice'],meta.get('regularMarketVolume') or 0])
    return rows
data={}
for s in symbols:
    try: data[s]=fetch(s); print(s,data[s][-1])
    except Exception as e: print("FAIL",s,e)
    time.sleep(0.15)
dates=[f"2026-12-{d:02d}" for d in [1,2,3,4,7,8,9,10,11,14,15]]
out={"dates":dates,"stocks":{}}
for sym,rows in data.items():
    idx={r[0]:i for i,r in enumerate(rows)}
    m={k:[] for k in ["RVOL","MFI","CMF","OBV","PRICE","RSI","VPFORCE"]}
    base_close=rows[idx[dates[0]]][4]
    # obv series
    obv=0; series=[]
    for j in range(len(rows)):
        if j>0: obv+=rows[j][5] if rows[j][4]>rows[j-1][4] else -rows[j][5] if rows[j][4]<rows[j-1][4] else 0
        series.append(obv)
    base_obv=series[idx[dates[0]]]
    raw_vp=[]
    for d in dates:
        i=idx[d]
        med=statistics.median(x[5] for x in rows[i-50:i])
        rvol=rows[i][5]/med
        pct=(rows[i][4]/rows[i-1][4]-1)*100
        raw_vp.append(pct*rvol)
        m["RVOL"].append(round(rvol,2))
        pos=neg=0
        for j in range(i-13,i+1):
            tp=sum(rows[j][2:5])/3; ptp=sum(rows[j-1][2:5])/3; mf=tp*rows[j][5]
            if tp>ptp: pos+=mf
            elif tp<ptp: neg+=mf
        m["MFI"].append(round(100-100/(1+pos/neg),1) if neg else 100)
        gains=sum(max(rows[j][4]-rows[j-1][4],0) for j in range(i-13,i+1)); losses=sum(max(rows[j-1][4]-rows[j][4],0) for j in range(i-13,i+1))
        m["RSI"].append(round(100-100/(1+gains/losses),1) if losses else 100)
        num=den=0
        for j in range(i-19,i+1):
            h,l,c,v=rows[j][2],rows[j][3],rows[j][4],rows[j][5]
            num+=(((c-l)-(h-c))/(h-l) if h>l else 0)*v; den+=v
        m["CMF"].append(round(num/den,3) if den else 0)
        m["OBV"].append(round((series[i]-base_obv)/med,2))
        m["PRICE"].append(round((rows[i][4]/base_close-1)*100,2))
    m["VPFORCE"]=[round(sum(raw_vp[max(0,i-2):i+1])/min(3,i+1),1) for i in range(len(raw_vp))]
    out["stocks"][sym]=m
os.makedirs("/home/hatch/workspace/momentum",exist_ok=True)
json.dump(out,open("/home/hatch/workspace/momentum/metrics.json","w"),indent=1)
print("QH",out["stocks"]["QUICKHEAL"])
