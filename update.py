import json, urllib.request, xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote
from email.utils import parsedate_to_datetime
import re, html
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
   if link and title: rows.append({'category':cat,'source':item.findtext('source') or source,'url':link,'title':title,'date':item.findtext('pubDate',''),'discovered':datetime.now(timezone.utc).isoformat(),'excerpt':html.unescape(re.sub(r'<[^>]+>',' ',item.findtext('description',''))).strip()[:1800]})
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
# Evidence-based lightweight analysis; no paid AI or price feed.
companies=[
('COMI','البنك التجاري الدولي',['البنك التجاري الدولي','commercial international bank','cib']),
('TMGH','طلعت مصطفى',['طلعت مصطفى','talaat moustafa']),
('SWDY','السويدي إليكتريك',['السويدي','elsewedy']),
('ETEL','المصرية للاتصالات',['المصرية للاتصالات','telecom egypt']),
('FWRY','فوري',['فوري','fawry']),
('EFIH','إي فاينانس',['اي فاينانس','إي فاينانس','e-finance']),
('ABUK','أبو قير للأسمدة',['ابو قير','أبو قير','abu qir']),
('MFPC','موبكو',['موبكو','mopco']),
('BTFH','بلتون',['بلتون','beltone']),
('HRHO','إي إف جي القابضة',['هيرميس','efg holding','efg hermes','إي إف جي']),
('EAST','الشرقية للدخان',['الشرقية للدخان','ايسترن كومباني','eastern company']),
('ORWE','النساجون الشرقيون',['النساجون الشرقيون','oriental weavers']),
('PHDC','بالم هيلز',['بالم هيلز','palm hills']),
('OCDI','سوديك',['سوديك','sodic']),
('JUFO','جهينة',['جهينة','juhayna']),
('EFID','إيديتا',['إيديتا','ايديتا','edita']),
('CCAP','القلعة',['القلعة للاستثمارات','qalaa holdings']),
('HELI','مصر الجديدة للإسكان',['مصر الجديدة للاسكان','مصر الجديدة للإسكان','heliopolis housing']),
('MNHD','مدينة مصر',['مدينة مصر للإسكان','مدينة مصر للاسكان','madinet masr']),
('ESRS','حديد عز',['حديد عز','ezz steel']),
('EKHO','القابضة المصرية الكويتية',['القابضة المصرية الكويتية','egypt kuwait holding']),
('ISPH','ابن سينا فارما',['ابن سينا فارما','ibnsina pharma']),
('RMDA','راميدا',['راميدا','rameda']),
('CLHO','كليوباترا',['مستشفى كليوباترا','cleopatra hospitals']),
('AMOC','أموك',['أموك','اموك','amoc']),
('SKPC','سيدي كرير',['سيدي كرير','sidpec']),
('ALCN','الإسكندرية لتداول الحاويات',['الإسكندرية لتداول الحاويات','الاسكندرية لتداول الحاويات']),
('ADIB','مصرف أبو ظبي الإسلامي',['مصرف أبو ظبي الإسلامي','مصرف أبوظبي الإسلامي','adib egypt']),
('HDBK','بنك التعمير والإسكان',['بنك التعمير والإسكان','بنك التعمير والاسكان']),
('EXPA','البنك المصري لتنمية الصادرات',['البنك المصري لتنمية الصادرات','ebank']),
('AUTO','جي بي كورب',['جي بي كورب','غبور','gb corp']),
('ORAS','أوراسكوم كونستراكشون',['أوراسكوم كونستراكشون','اوراسكوم للانشاءات','orascom construction']),
('ORHD','أوراسكوم للتنمية',['أوراسكوم للتنمية','اوراسكوم للتنمية','orascom development egypt']),
('TMG','',['__unused__']),
('CIRA','سيرا للتعليم',['سيرا للتعليم','cira education']),
('MTIE','إم إم جروب',['ام ام جروب','إم إم جروب','mm group']),
('DSCW','دايس',['دايس للملابس','dice sport']),
('OLFI','عبور لاند',['عبور لاند','obour land']),
('DOMT','دومتي',['دومتي','domty']),
('SUGR','الدلتا للسكر',['الدلتا للسكر','delta sugar']),
('EGAL','مصر للألومنيوم',['مصر للألومنيوم','مصر للالومنيوم','egyptalum']),
('KIMA','كيما',['كيما','kima']),
('ATQA','عتاقة',['عتاقة','attaqa']),
('MCQE','مصر للأسمنت قنا',['مصر للأسمنت قنا','مصر للاسمنت قنا']),
('ARCC','العربية للأسمنت',['العربية للأسمنت','العربية للاسمنت','arabian cement']),
('CSAG','القناة للتوكيلات الملاحية',['القناة للتوكيلات الملاحية']),
('RACC','راية لخدمات مراكز الاتصالات',['راية لخدمات مراكز الاتصالات','raya contact center']),
('RAYA','راية القابضة',['راية القابضة','raya holding']),
('CNFN','كونتكت المالية',['كونتكت المالية','contact financial']),
('PRDC','بايونيرز للتنمية العمرانية',['بايونيرز للتنمية العمرانية']),
('SAUD','بنك البركة',['بنك البركة','al baraka bank egypt']),
('FAIT','بنك فيصل الإسلامي',['بنك فيصل الإسلامي','بنك فيصل الاسلامي']),
('QNBA','بنك قطر الوطني',['بنك قطر الوطني','qnb egypt']),
('CIEB','كريدي أجريكول مصر',['كريدي أجريكول','كريدي اجريكول','credit agricole egypt'])]
companies=[x for x in companies if x[1] and x[0]!='ESRS']
def norm(s):
 return re.sub(r'[^\w\s]',' ',s.lower().translate(str.maketrans('أإآى','اااي')))
def has(t,a):
 return bool(re.search(r'(?<!\w)'+re.escape(norm(a))+r'(?!\w)',t))
rules=[
('نتائج أعمال', ['ارباح','خسائر','ايرادات','earnings','profit','revenue'], 'قد تتغير توقعات الربحية والتقييم بحسب النتائج مقارنة بالتوقعات.'),
('توزيعات أرباح',['توزيع','كوبون','dividend'],'قد يؤثر القرار على العائد النقدي والسيولة؛ التفاصيل والتواريخ مهمة.'),
('استحواذ أو صفقة',['استحواذ','اندماج','acquisition','merger'],'الأثر يعتمد على شروط الصفقة والتمويل والموافقات.'),
('زيادة أو خفض رأس المال',['راس المال','capital increase','capital reduction'],'قد يتغير عدد الأسهم أو نصيب السهم من الأرباح بحسب الشروط.'),
('قرار نقدي',['الفائده','الفائدة','interest rate','central bank'],'قد تتأثر تكاليف التمويل والطلب وهوامش البنوك؛ اتجاه الأثر ليس واحداً.'),
('عقود واستثمارات',['عقد','مشروع','استثمار','contract','investment'],'قد يتأثر نمو الإيرادات أو الإنفاق الاستثماري؛ القيمة والتوقيت حاسمان.'),
('قرار تنظيمي',['وقف التداول','الرقابة المالية','افصاح','suspension'],'يلزم مراجعة نص القرار وتاريخ سريانه.')]
positive=['ارتفاع الارباح','زيادة الارباح','نمو الارباح','ارتفاع صافي الربح','profit rises','profit growth']
negative=['تراجع الارباح','انخفاض الارباح','ارتفاع الخسائر','زيادة الخسائر','profit falls','profit declines']
for n in d['news']:
 title=n.get('title','')
 excerpt=n.get('excerpt','')
 t=norm(title); body=norm(title+' '+excerpt)
 matched=[{'symbol':s,'name':name,'basis':'ذكر في العنوان' if any(has(t,a) for a in aliases+[s]) else 'ذكر في مقتطف المصدر'} for s,name,aliases in companies if any(has(body,a) for a in aliases+[s])]
 topics=[(label,why) for label,terms,why in rules if any(norm(term) in t for term in terms)]
 pos=any(norm(x) in t for x in positive);neg=any(norm(x) in t for x in negative)
 n['impact']='مختلط محتمل' if pos and neg else 'إيجابي محتمل' if pos else 'سلبي محتمل' if neg else 'غير محدد'
 n['affectedStocks']=matched
 n['keyPoints']=[re.sub(r'\s+-\s+[^-]+$','',title).strip()]
 if topics:n['keyPoints'].append('موضوع الخبر: '+ '، '.join(x[0] for x in topics))
 n['analysis']=' '.join(x[1] for x in topics) or 'لا توجد معلومات كافية لتحديد اتجاه التأثير.'
 n['analysisBasis']='العنوان ومطابقة الأسماء في مقتطف المصدر إن توفر؛ لم تتم قراءة المقال كاملاً.'
 n['analysisConfidence']='أولي؛ ذكر الشركة لا يثبت تأثر سهمها'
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
