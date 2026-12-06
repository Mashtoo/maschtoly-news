import os,json,time,math,urllib.request,urllib.parse,urllib.error
from datetime import datetime,timezone
from zoneinfo import ZoneInfo
from pathlib import Path
KEY=os.environ.get("DATACEDAR_API_KEY","")
TZ=ZoneInfo("Africa/Cairo")
def get(path,params):
    time.sleep(1.15)
    req=urllib.request.Request("https://api.datacedar.com/v3/"+path+"?"+urllib.parse.urlencode(params),headers={"X-API-Key":KEY,"Accept":"application/json"})
    with urllib.request.urlopen(req,timeout=25) as response:
        return json.load(response)
def datebar(b):
    return datetime.fromtimestamp(int(b["ts_ms"])/1000,timezone.utc).astimezone(TZ)
def valid(b):
    try:return math.isfinite(float(b["close"])) and float(b["close"])>0
    except (KeyError,ValueError,TypeError):return False
def collect():
    if not KEY: raise RuntimeError("Missing API credential")
    assets=get("exchanges/egx/symbols",{"limit":1000})["data"]
    registry={a["sid"]:a for a in assets if isinstance(a,dict) and str(a.get("sid","")).lower().startswith("egx:")}
    old={}
    path=Path("market-private.json")
    if path.exists():
        old={s["symbol"]:s for s in json.loads(path.read_text()).get("stocks",[])}
    errors=0; fresh=0; indices=[]; now=datetime.now(TZ)
    ids=list(registry)
    for i in range(0,len(ids),3):
        group=ids[i:i+3]
        try:
            daily=get("stocks/bars",{"symbols":",".join(group),"timeframe":"1d","adjustment":"raw","limit":5})["data"]
            minute=get("stocks/bars",{"symbols":",".join(group),"timeframe":"1m","limit":1})["data"]
        except (urllib.error.HTTPError,urllib.error.URLError,TimeoutError,KeyError,ValueError) as e:
            errors+=1
            if isinstance(e,urllib.error.HTTPError) and e.code in (401,403,429): break
            continue
        for sid in group:
            try:
                ds=sorted([b for b in daily.get(sid,[]) if valid(b)],key=lambda b:int(b["ts_ms"]),reverse=True)
                ms=sorted([b for b in minute.get(sid,[]) if valid(b)],key=lambda b:int(b["ts_ms"]),reverse=True)
                if not ds and not ms:continue
                last=max(ds[:1]+ms[:1],key=lambda b:datebar(b))
                day=datebar(last).date()
                prev=next((b for b in ds if datebar(b).date()<day),None)
                price=float(last["close"])
                # Only calculate change against a confirmed preceding daily observation;
                # missing sessions can make that reference stale, so label it explicitly.
                change=round(100*(price/float(prev["close"])-1),4) if prev else None
                a=registry[sid];symbol=a.get("symbol") or sid.split(":",1)[1]
                row={"symbol":symbol,"name":a.get("name") or a.get("company_name") or symbol,"price":price,"change":change,"previousDate":datebar(prev).date().isoformat() if prev else None,"asof":datebar(last).isoformat(),"source":last.get("source","DataCedar"),"volume":last.get("volume"),"timeframe":"1m" if last in ms else "1d"}
                if symbol not in old or row["asof"]>=old[symbol].get("asof",""):old[symbol]=row;fresh+=1
            except (KeyError,ValueError,TypeError,OverflowError):errors+=1
    snapshot={"stocks":list(old.values()),"marketAsOf":now.isoformat(),"marketSource":"DataCedar — historical bars, not live quotes","registryCount":len(ids),"freshCount":fresh,"errors":errors}
    if not fresh:raise RuntimeError("No valid updated observations")
    path.write_text(json.dumps(snapshot,ensure_ascii=False))
    print("Registry:",len(ids),"Updated:",fresh,"Failed batches or rows:",errors)
if __name__=="__main__":collect()
