import json, urllib.request, xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote
from email.utils import parsedate_to_datetime
feeds=[('النمسا','ORF Wien','https://rss.orf.at/wien.xml'),('النمسا','ORF','https://rss.orf.at/news.xml'),('مصر','Google News – مصر','https://news.google.com/rss/search?q=مصر+when:1d&hl=ar&gl=EG&ceid=EG:ar'),('البورصة','Google News – البورصة المصرية','https://news.google.com/rss/search?q=البورصة+المصرية+when:1d&hl=ar&gl=EG&ceid=EG:ar')]
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlencode
domains=["egx.com.eg","fra.gov.eg","cbe.org.eg","mcsd.com.eg","cabinet.gov.eg","presidency.eg","mof.gov.eg","gafi.gov.eg","mpbs.gov.eg","capmas.gov.eg","eta.gov.eg","petroleum.gov.eg","suezcanal.gov.eg","sczone.eg","tra.gov.eg","mubasher.info","almalnews.com","alborsaanews.com","arabfinance.com","hapijournal.com","amwalalghad.com","economyplusme.com","enterprise.news","dailynewsegypt.com","see.news","alamalmal.net","osoulmisrmagazine.com","febanks.com","banker.news","aleqaria.com.eg","egypt-business.com","businesstodayegypt.com","egypttoday.com","economymiddleeast.com","egyptianstreets.com","youm7.com","almasryalyoum.com","masrawy.com","gate.ahram.org.eg","shorouknews.com","akhbarelyom.com","elwatannews.com","cairo24.com","elbalad.news","dostor.org","vetogate.com","alwafd.news","elfagr.org","ahlmasrnews.com","gomhuriaonline.com","elaosboa.com","elmogaz.com","mena.org.eg","english.ahram.org.eg","egyptindependent.com","tahiamasr.com","asharqbusiness.com","cnbcarabia.com","alarabiya.net","zawya.com","argaam.com","reuters.com","bloomberg.com","ft.com","investing.com","tradingeconomics.com","aawsat.com","skynewsarabia.com","cnnbusinessarabic.com","aljazeera.net","thenationalnews.com","arabnews.com","imf.org","worldbank.org","fitchratings.com","moodys.com","spglobal.com","egx.news","egxhub.com","egxinv.com","borsabell.com","egxbots.com","marketmakerseg.com","investorsinegypt.com","egx.ae","oacapitalegx.com","borsabelarabi.com","namaa.tv","masaar24.com","honest-eg.com","thndr.app","therumble.app","efghermes.com","cicapital.com","beltone.com","hc-si.com","arqaamcapital.com","alphamena.net","mubashertrade.com"]
for domain in domains:
 feeds.append(('البورصة',domain,'https://news.google.com/rss/search?'+urlencode({'q':'site:'+domain+' (البورصة OR أسهم OR إفصاح OR EGX OR Egypt stocks OR Egypt investment) when:2d','hl':'ar','gl':'EG','ceid':'EG:ar'})))
for query in ['البورصة المصرية','إفصاحات الشركات المقيدة','نتائج أعمال الشركات المصرية','Egypt stock exchange listed companies','EGX earnings acquisition dividends','البورصة المصرية site:facebook.com','البورصة المصرية site:x.com','البورصة المصرية site:t.me','البورصة المصرية site:youtube.com']:
 feeds.append(('البورصة','رصد مفتوح','https://news.google.com/rss/search?'+urlencode({'q':query+' when:2d','hl':'ar','gl':'EG','ceid':'EG:ar'})))
p=Path('data.json'); d=json.loads(p.read_text()); old={n['url']:n for n in d['news']}; errors=[]
def fetch(feed):
 cat,source,u=feed
 rows=[]
 try:
  req=urllib.request.Request(quote(u,safe=':/?&=+%'),headers={'User-Agent':'MaschtolyNews/1.0'})
  root=ET.fromstring(urllib.request.urlopen(req,timeout=12).read(2000000))
  for item in root.findall('.//item')[:50]:
   link=item.findtext('link'); title=item.findtext('title')
   if link and title: rows.append({'category':cat,'source':item.findtext('source') or source,'url':link,'title':title,'date':item.findtext('pubDate',''),'discovered':datetime.now(timezone.utc).isoformat()})
  return source,rows,None
 except Exception as e:return source,rows,str(e)
health=[]
with ThreadPoolExecutor(max_workers=10) as pool:
 for source,rows,error in pool.map(fetch,feeds):
  health.append({'source':source,'count':len(rows),'ok':error is None})
  if error: errors.append(source)
  for n in rows:
   if n['url'] not in old or n['category']=='البورصة' and old[n['url']]['category']!='البورصة':old[n['url']]=n
d['sourceHealth']=health
d['stocks']=[];d['indices']=[]
def key(n):
 try:return parsedate_to_datetime(n['date']).timestamp()
 except:return 0
d['news']=sorted(old.values(),key=key,reverse=True)[:2000];d['updated']=datetime.now(timezone.utc).isoformat();d['status']='مصادر تعذر جلبها: '+', '.join(errors) if errors else 'تم تحديث رادار الأخبار.'
# Daily official-source FX reference rates, not live bank quotes.
d.setdefault('fx',[])
for base in ('EUR','USD'):
 try:
  req=urllib.request.Request('https://api.frankfurter.dev/v2/rate/'+base+'/EGP',headers={'User-Agent':'MaschtolyNews/1.0'})
  rate=json.load(urllib.request.urlopen(req,timeout=15))
  if not isinstance(rate.get('rate'),(int,float)): raise ValueError('Missing rate')
  d['fx']=[x for x in d['fx'] if x['base']!=base]+[rate]
 except Exception as e: errors.append('FX '+base+': '+str(e))
d['status']='; '.join(errors) if errors else 'تم تحديث رادار الأخبار.'
# Categorize headline signals conservatively; not a prediction or full article analysis.
positive=('زيادة الأرباح','ارتفاع الأرباح','عقد جديد','نمو الأرباح','ارتفاع صافي الربح')
negative=('تراجع الأرباح','انخفاض الأرباح','ارتفاع الخسائر','وقف التداول','زيادة الخسائر')
for n in d['news']:
 if n['category']!='البورصة': continue
 title=n['title']
 pos=any(x in title for x in positive); neg=any(x in title for x in negative)
 n['impact']='مختلط محتمل' if pos and neg else 'إيجابي محتمل' if pos else 'سلبي محتمل' if neg else 'غير محدد'
 n['analysis']='تصنيف أولي آلي من العنوان فقط؛ يلزم قراءة الإفصاح وتحديد الشركة ومراجعة السعر والتوقعات. لا يمثل توصية أو تحليلاً مؤكداً.'
# Archive dated snapshots of news, not fabricated closing reports.
from zoneinfo import ZoneInfo
now=datetime.now(ZoneInfo('Africa/Cairo'))
if now.weekday() in (6,0,1,2,3) and 10<=now.hour<=16:
 slot='متابعة صباحية' if now.hour<15 else 'متابعة مسائية'
 key=now.date().isoformat()+' '+slot
 reports=d.setdefault('reports',[])
 if not any(x.get('key')==key for x in reports):
  reports.insert(0,{'key':key,'title':key,'text':'ملخص عناوين أخبار السوق وقت الفحص؛ ليس تقرير أسعار أو إغلاق معتمداً.\n'+'\n'.join(n['title'] for n in d['news'] if n['category']=='البورصة')[:3500]})
 d['reports']=reports[:90]
p.write_text(json.dumps(d,ensure_ascii=False,indent=2))
