import json, urllib.request, xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote
from email.utils import parsedate_to_datetime
feeds=[('النمسا','ORF Wien','https://rss.orf.at/wien.xml'),('النمسا','ORF','https://rss.orf.at/news.xml'),('مصر','Google News – مصر','https://news.google.com/rss/search?q=مصر+when:1d&hl=ar&gl=EG&ceid=EG:ar'),('البورصة','Google News – البورصة المصرية','https://news.google.com/rss/search?q=البورصة+المصرية+when:1d&hl=ar&gl=EG&ceid=EG:ar')]
p=Path('data.json'); d=json.loads(p.read_text()); old={n['url']:n for n in d['news']}; errors=[]
for cat,source,u in feeds:
 try:
  req=urllib.request.Request(quote(u,safe=':/?&=+%'),headers={'User-Agent':'MaschtolyNews/1.0'})
  root=ET.fromstring(urllib.request.urlopen(req,timeout=20).read(2000000))
  for item in root.findall('.//item')[:30]:
   link=item.findtext('link'); title=item.findtext('title')
   if link and title: old[link]={'category':cat,'source':source,'url':link,'title':title,'date':item.findtext('pubDate','')}
 except Exception as e: errors.append(source+': '+str(e))
def key(n):
 try:return parsedate_to_datetime(n['date']).timestamp()
 except:return 0
d['news']=sorted(old.values(),key=key,reverse=True)[:300];d['updated']=datetime.now(timezone.utc).isoformat();d['status']='مصادر تعذر جلبها: '+', '.join(errors) if errors else 'تم جلب عناوين المصادر؛ الأسعار والتحليل الآلي غير متصلين.'
# Daily official-source FX reference rates, not live bank quotes.
d.setdefault('fx',[])
for base in ('EUR','USD'):
 try:
  req=urllib.request.Request('https://api.frankfurter.dev/v2/rate/'+base+'/EGP',headers={'User-Agent':'MaschtolyNews/1.0'})
  rate=json.load(urllib.request.urlopen(req,timeout=15))
  if not isinstance(rate.get('rate'),(int,float)): raise ValueError('Missing rate')
  d['fx']=[x for x in d['fx'] if x['base']!=base]+[rate]
 except Exception as e: errors.append('FX '+base+': '+str(e))
d['status']='; '.join(errors) if errors else 'تم تحديث عناوين الأخبار وأسعار الصرف المرجعية؛ تغذية الأسهم غير متصلة.'
p.write_text(json.dumps(d,ensure_ascii=False,indent=2))
