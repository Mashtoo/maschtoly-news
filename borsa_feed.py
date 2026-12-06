"""Consume a configured Borsa instance; publish only authorized market data."""
import os, json, math, urllib.request
from urllib.parse import urlparse
from datetime import datetime, timezone

def refresh_borsa(d):
    base=os.getenv("BORSA_BASE_URL","").strip().rstrip("/")
    if not base or os.getenv("BORSA_PUBLIC_DATA_ALLOWED","").lower()!="true":
        return "Borsa: يلزم إعداد المزود والتصريح بإعادة النشر"
    if urlparse(base).scheme not in ("https","http"):
        return "Borsa: عنوان غير صالح"
    try:
        req=urllib.request.Request(base+"/v1/quotes",headers={"Accept":"application/json"})
        with urllib.request.urlopen(req,timeout=120) as response:
            payload=json.load(response)
        rows=payload if isinstance(payload,list) else payload.get("quotes",payload.get("data",[]))
        if not isinstance(rows,list): raise ValueError("Invalid quote response")
        stocks=[]
        for q in rows:
            if not isinstance(q,dict): continue
            try:
                price=float(q["price"])
                change=float(q["change_percent"]) if q.get("change_percent") is not None else None
                if not math.isfinite(price) or price<=0: continue
                if change is not None and not math.isfinite(change): change=None
                if q.get("currency")!="EGP" or not q.get("symbol"): continue
                stocks.append({"symbol":q["symbol"],"name":q.get("company",""),"price":price,"change":change,"volume":q.get("volume"),"asof":q.get("timestamp"),"source":q.get("source","Borsa")})
            except (KeyError,ValueError,TypeError): continue
        if not stocks: raise ValueError("No valid quotes")
        old={s["symbol"]:s for s in d.get("stocks",[]) if s.get("symbol")}
        for s in stocks: old[s["symbol"]]=s
        d["stocks"]=list(old.values())
        d["marketAsOf"]="وقت جلب البيانات: "+datetime.now(timezone.utc).isoformat()+"؛ ليس وقت تنفيذ التداول"
        d["marketSource"]="Borsa / مزودو البيانات الخارجيون"
        return "Borsa: تم جلب "+str(len(stocks))+" رمز؛ التغطية قد تكون جزئية"
    except Exception as e:
        return "Borsa: تعذر التحديث؛ تم الاحتفاظ بالبيانات السابقة ("+type(e).__name__+")"
