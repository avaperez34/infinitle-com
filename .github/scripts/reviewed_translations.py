"""Reviewed translations for Infinitle tool and information pages."""
import difflib, html, os, re
from pathlib import Path

PAGES = ['plan','compare','indices','coverage','corrections','briefing','advertise','partners','editorial-policy']

# Each entry: English source -> French, Turkish, Kurdish Sorani
T = {
"Infinitle Agent: Plan My Move / Plan My Setup | Infinitle":("Infinitle Agent : planifier mon installation ou la création de mon entreprise | Infinitle","Infinitle Agent: Taşınma veya şirket kurma planı | Infinitle","Infinitle Agent: پلانی گواستنەوە یان دامەزراندنی کۆمپانیا | Infinitle"),
"Plan my move · Plan my setup":("Planifier mon installation · Créer mon entreprise","Taşınmamı planla · Şirketimi kur","پلانی گواستنەوەم · دامەزراندنی کۆمپانیاکەم"),
"Get quotes · Book school tours · Speak to a setup advisor":("Demander des devis · Réserver une visite d’école · Parler à un conseiller en installation","Teklif alın · Okul ziyareti planlayın · Kuruluş danışmanıyla görüşün","داوای نرخ بکە · سەردانی قوتابخانە تۆمار بکە · لەگەڵ ڕاوێژکاری دامەزراندن قسە بکە"),

"Infinitle Compare Engine — Where in the Middle East Should I…? | Infinitle":("Infinitle : comparer les pays du Moyen-Orient | Infinitle","Infinitle: Orta Doğu ülkelerini karşılaştırın | Infinitle","Infinitle: بەراوردکردنی وڵاتانی ڕۆژهەڵاتی ناوەڕاست | Infinitle"),
"Where in the Middle East Should I…? Country Compare":("Quel pays du Moyen-Orient choisir ?","Orta Doğu’da hangi ülkeyi seçmeliyim?","کام وڵاتی ڕۆژهەڵاتی ناوەڕاست هەڵبژێرم؟"),
"Request a Custom Market Briefing or Setup Introduction":("Demander une étude de marché personnalisée ou une mise en relation pour votre installation","Özel pazar bilgilendirmesi veya kuruluş için bağlantı talep edin","داوای زانیاریی تایبەتی بازاڕ یان پەیوەندی بۆ دامەزراندن بکە"),

"Infinitle Indices — School Fees, Property Entry & Free Zone Costs | Infinitle":("Indices Infinitle : frais de scolarité, prix de l’immobilier et coûts des zones franches | Infinitle","Infinitle Endeksleri: Okul ücretleri, gayrimenkul başlangıç fiyatları ve serbest bölge maliyetleri | Infinitle","پێوەرەکانی Infinitle: کرێی قوتابخانە، نرخی دەستپێکی خانووبەرە و تێچووی ناوچە ئازادەکان | Infinitle"),
"Infinitle Benchmark Indices":("Indices de référence Infinitle","Infinitle Karşılaştırma Endeksleri","پێوەرە بەراوردکارییەکانی Infinitle"),
"1. Infinitle UAE School Fees Index (n=383)":("1. Indice Infinitle des frais de scolarité aux Émirats arabes unis (n=383)","1. Infinitle BAE Okul Ücretleri Endeksi (n=383)","1. پێوەری Infinitle بۆ کرێی قوتابخانەکان لە ئیمارات (n=383)"),
"2. Infinitle Gulf Property Entry Index (n=39)":("2. Indice Infinitle des prix d’entrée dans l’immobilier du Golfe (n=39)","2. Infinitle Körfez Gayrimenkul Başlangıç Fiyatları Endeksi (n=39)","2. پێوەری Infinitle بۆ نرخی دەستپێکی خانووبەرە لە کەنداو (n=39)"),
"3. Infinitle UAE Free Zone Setup Cost Index (n=19)":("3. Indice Infinitle des coûts de création en zone franche aux Émirats arabes unis (n=19)","3. Infinitle BAE Serbest Bölge Kuruluş Maliyetleri Endeksi (n=19)","3. پێوەری Infinitle بۆ تێچووی دامەزراندن لە ناوچە ئازادەکانی ئیمارات (n=19)"),
"Non-Price Datasets Disclosure & Media Embed":("Informations sur les autres jeux de données et intégration pour les médias","Fiyat dışı veri kümeleri hakkında açıklama ve medya için yerleştirme","ڕوونکردنەوەی کۆمەڵە زانیارییەکانی تر و دانانیان لە میدیا"),

"Infinitle Public Coverage Map (12 Countries × 17 Topics) | Infinitle":("Carte publique de couverture Infinitle (12 pays × 17 thèmes) | Infinitle","Infinitle Açık Kapsam Haritası (12 ülke × 17 konu) | Infinitle","نەخشەی گشتیی داپۆشینی Infinitle (12 وڵات × 17 بابەت) | Infinitle"),
"Public Coverage Map: 12 Countries × 17 Topics":("Carte publique de couverture : 12 pays × 17 thèmes","Açık Kapsam Haritası: 12 ülke × 17 konu","نەخشەی گشتیی داپۆشین: 12 وڵات × 17 بابەت"),
"12 Countries × 17 Topics Matrix":("Tableau des 12 pays et 17 thèmes","12 ülke ve 17 konu tablosu","خشتەی 12 وڵات و 17 بابەت"),
"Dataset Trust Scores (Generated From Verification Ledger)":("Scores de fiabilité des données (calculés à partir du registre de vérification)","Veri kümesi güven puanları (doğrulama kayıtlarından oluşturulur)","نمرەکانی متمانەی زانیارییەکان (لە تۆماری پشکنینەوە دروستکراون)"),

"Public Corrections Log & Freshness SLA | Infinitle":("Journal public des corrections et engagements de mise à jour | Infinitle","Açık düzeltme kayıtları ve güncelleme taahhütleri | Infinitle","تۆماری گشتیی ڕاستکردنەوەکان و پابەندییەکانی نوێکردنەوە | Infinitle"),
"Public Corrections Log & Freshness SLA":("Journal public des corrections et engagements de mise à jour","Açık düzeltme kayıtları ve güncelleme taahhütleri","تۆماری گشتیی ڕاستکردنەوەکان و پابەندییەکانی نوێکردنەوە"),
"Review Cadence & Freshness SLA":("Fréquence des vérifications et engagements de mise à jour","İnceleme sıklığı ve güncelleme taahhütleri","ماوەی پێداچوونەوە و پابەندییەکانی نوێکردنەوە"),
"Twice-weekly link & build audits":("Vérification des liens et du site deux fois par semaine","Haftada iki kez bağlantı ve site denetimi","پشکنینی بەستەرەکان و ماڵپەڕ دوو جار لە هەفتەدا"),
"90-day dataset refresh SLA":("Engagement de mise à jour des données tous les 90 jours","Veri kümelerini 90 günde bir güncelleme taahhüdü","پابەندی بە نوێکردنەوەی زانیارییەکان هەر 90 ڕۆژێک"),
"Automated change alerts (deferred)":("Alertes automatiques de modification (reportées)","Otomatik değişiklik uyarıları (ertelendi)","ئاگادارکردنەوەی خۆکاری گۆڕانکارییەکان (دواخراوە)"),
"Logged Corrections":("Corrections enregistrées","Kaydedilen düzeltmeler","ڕاستکردنەوە تۆمارکراوەکان"),
"Submit a Data Correction":("Signaler une erreur dans les données","Veri düzeltmesi gönderin","داوای ڕاستکردنەوەی زانیاری بنێرە"),

"Request a briefing — Infinitle":("Demander un briefing — Infinitle","Bilgilendirme talep edin — Infinitle","داوای زانیاریی تایبەت بکە — Infinitle"),
"Request a briefing":("Demander un briefing","Bilgilendirme talep edin","داوای زانیاریی تایبەت بکە"),

"Media Kit | Infinitle":("Kit média | Infinitle","Medya kiti | Infinitle","کیتی میدیا | Infinitle"),
"The verified Middle East, in one network":("Le Moyen-Orient vérifié, réuni dans un seul réseau","Doğrulanmış Orta Doğu bilgileri tek bir ağda","زانیاریی پشتڕاستکراوی ڕۆژهەڵاتی ناوەڕاست لە یەک تۆڕدا"),
"Current status: before UAE entity and media licence":("Situation actuelle : avant la création de l’entité aux Émirats arabes unis et l’obtention de la licence média","Mevcut durum: BAE’de şirket kurulmadan ve medya lisansı alınmadan önce","دۆخی ئێستا: پێش دامەزراندنی کۆمپانیا لە ئیمارات و وەرگرتنی مۆڵەتی میدیا"),
"The network in figures":("Le réseau en chiffres","Rakamlarla ağ","تۆڕەکە بە ژمارە"),
"Why partners buy Infinitle":("Pourquoi les partenaires choisissent Infinitle","İş ortakları neden Infinitle’i tercih ediyor?","بۆچی هاوبەشەکان Infinitle هەڵدەبژێرن؟"),
"High-intent audiences at decision moments":("Des audiences très engagées au moment de prendre une décision","Karar anındaki yüksek niyetli kitleler","بینەرانی بە مەبەستی ڕوون لە کاتی بڕیاردان"),
"Verified context":("Un contexte vérifié","Doğrulanmış içerik bağlamı","ناوەڕۆکی پشتڕاستکراو"),
"Cited plans, not just pages":("Des plans sourcés, pas seulement des pages","Yalnızca sayfalar değil, kaynak gösterilen planlar","پلانی سەرچاوەدار، نەک تەنها پەڕە"),
"Cross-country reach":("Une portée dans plusieurs pays","Birden fazla ülkeye erişim","گەیشتن بە چەندین وڵات"),
"Editorial independence":("Indépendance éditoriale","Editoryal bağımsızlık","سەربەخۆیی دەستەی نووسەران"),
"Audience intent segments":("Segments d’audience selon leurs intentions","Niyetlerine göre kitle segmentleri","بەشەکانی بینەران بەپێی مەبەستیان"),
"Measured proof":("Des résultats mesurés","Ölçülen sonuçlar","ئەنجامە پێوراوەکان"),
"Partner tiers":("Niveaux de partenariat","İş ortaklığı seviyeleri","ئاستەکانی هاوبەشی"),
"Listed":("Référencé","Listelenen","تۆمارکراو"),
"Verified Pro":("Verified Pro","Verified Pro","Verified Pro"),
"Partner":("Partenaire","İş ortağı","هاوبەش"),
"Category Sponsor":("Sponsor de catégorie","Kategori sponsoru","سپۆنسەری پۆل"),
"Network Partner":("Partenaire du réseau","Ağ ortağı","هاوبەشی تۆڕ"),
"Rate card":("Grille tarifaire","Fiyat tarifesi","لیستی نرخەکان"),
"Qualified leads":("Prospects qualifiés","Nitelikli potansiyel müşteriler","کڕیارانی شیاوی ئەگەری"),
"Placement and media":("Emplacements publicitaires et médias","Reklam yerleşimleri ve medya","جێگەکانی ڕیکلام و میدیا"),
"Talk to us about a partnership":("Parlons d’un partenariat","İş ortaklığı için bizimle iletişime geçin","بۆ هاوبەشی پەیوەندیمان پێوە بکە"),

"Founding Partners | Infinitle":("Partenaires fondateurs | Infinitle","Kurucu iş ortakları | Infinitle","هاوبەشانی دامەزرێنەر | Infinitle"),
"Become a founding partner":("Devenir partenaire fondateur","Kurucu iş ortağı olun","ببە هاوبەشێکی دامەزرێنەر"),
"Founding-partner letter of intent":("Lettre d’intention de partenaire fondateur","Kurucu iş ortağı niyet mektubu","نامەی مەبەستی هاوبەشی دامەزرێنەر"),
"Profile-claim waitlist":("Liste d’attente pour revendiquer un profil","Profil sahiplenme bekleme listesi","لیستی چاوەڕوانی داواکردنی پرۆفایل"),
"Data / API waitlist":("Liste d’attente pour les données et l’API","Veri / API bekleme listesi","لیستی چاوەڕوانی زانیاری / API"),
"Register your interest":("Manifestez votre intérêt","İlginizi kaydedin","ئارەزووی خۆت تۆمار بکە"),

"Editorial Independence Policy | Infinitle":("Politique d’indépendance éditoriale | Infinitle","Editoryal bağımsızlık politikası | Infinitle","سیاسەتی سەربەخۆیی دەستەی نووسەران | Infinitle"),
"Editorial independence and sponsored content":("Indépendance éditoriale et contenus sponsorisés","Editoryal bağımsızlık ve sponsorlu içerik","سەربەخۆیی دەستەی نووسەران و ناوەڕۆکی سپۆنسەرکراو"),
"Our commitment":("Notre engagement","Taahhüdümüz","پابەندیی ئێمە"),
"Independent rankings and records":("Classements et fiches indépendants","Bağımsız sıralamalar ve kayıtlar","ڕیزبەندی و تۆمارە سەربەخۆکان"),
"Sponsored placement and content":("Emplacements et contenus sponsorisés","Sponsorlu yerleşimler ve içerikler","جێگە و ناوەڕۆکی سپۆنسەرکراو"),
"Free verified inclusion":("Référencement vérifié gratuit","Ücretsiz doğrulanmış listeleme","تۆمارکردنی پشتڕاستکراوی بێبەرامبەر"),
"Current commercial status":("Situation commerciale actuelle","Mevcut ticari durum","دۆخی بازرگانیی ئێستا"),
"Corrections":("Corrections","Düzeltmeler","ڕاستکردنەوەکان"),
"Independence":("Indépendance","Bağımsızlık","سەربەخۆیی"),
}

NAV = {
"plan":("Planifier mon installation","Taşınmamı planla","پلانی گواستنەوەم"),
"compare":("Comparer","Karşılaştır","بەراوردکردن"),
"indices":("Indices","Endeksler","پێوەرەکان"),
"coverage":("Couverture","Kapsam","داپۆشین"),
"corrections":("Corrections","Düzeltmeler","ڕاستکردنەوەکان"),
"briefing":("Briefing","Bilgilendirme","زانیاریی تایبەت"),
"advertise":("Kit média","Medya kiti","کیتی میدیا"),
"partners":("Partenaires","İş ortakları","هاوبەشەکان"),
"editorial-policy":("Politique éditoriale","Editoryal politika","سیاسەتی دەستەی نووسەران"),
}

LINKS = {
"Plan my move / setup →":("Planifier mon installation ou mon entreprise →","Taşınma / şirket kurma planı →","پلانی گواستنەوە / دامەزراندن ←"),
"Try Plan my move":("Essayer le planificateur d’installation","Taşınma planlayıcısını deneyin","پلاندانەری گواستنەوە تاقی بکەرەوە"),
"Compare 12 countries":("Comparer 12 pays","12 ülkeyi karşılaştır","بەراوردکردنی 12 وڵات"),
"Infinitle Indices (Dec 2026)":("Indices Infinitle (décembre 2026)","Infinitle Endeksleri (Aralık 2026)","پێوەرەکانی Infinitle (کانوونی یەکەمی 2026)"),
"Infinitle Indices (Dec 2026 baseline)":("Indices Infinitle (référence de décembre 2026)","Infinitle Endeksleri (Aralık 2026 baz değeri)","پێوەرەکانی Infinitle (بنەمای کانوونی یەکەمی 2026)"),
"View Infinitle Indices":("Voir les indices Infinitle","Infinitle Endekslerini görüntüle","پێوەرەکانی Infinitle ببینە"),
"Coverage & Trust Scores":("Couverture et scores de fiabilité","Kapsam ve güven puanları","داپۆشین و نمرەکانی متمانە"),
"View the coverage map":("Voir la carte de couverture","Kapsam haritasını görüntüle","نەخشەی داپۆشین ببینە"),
"View the corrections log or submit a correction":("Consulter le journal des corrections ou signaler une erreur","Düzeltme kayıtlarını görüntüleyin veya düzeltme gönderin","تۆماری ڕاستکردنەوەکان ببینە یان داوای ڕاستکردنەوە بکە"),
"Request a briefing":("Demander un briefing","Bilgilendirme talep edin","داوای زانیاریی تایبەت بکە"),
"View the media kit and rate card":("Voir le kit média et la grille tarifaire","Medya kitini ve fiyat tarifesini görüntüle","کیتی میدیا و لیستی نرخەکان ببینە"),
"Become a founding partner":("Devenir partenaire fondateur","Kurucu iş ortağı olun","ببە هاوبەشێکی دامەزرێنەر"),
"Express interest":("Manifester mon intérêt","İlgimi belirt","ئارەزووم دەرببڕم"),
"Submit a non-binding founding-partner letter of intent":("Soumettre une lettre d’intention non contraignante de partenaire fondateur","Bağlayıcı olmayan kurucu iş ortağı niyet mektubu gönderin","نامەی مەبەستی نائیلزامی بۆ هاوبەشیی دامەزرێنەر بنێرە"),
"partners page":("page Partenaires","İş ortakları sayfası","پەڕەی هاوبەشەکان"),
"Read our editorial independence policy":("Lire notre politique d’indépendance éditoriale","Editoryal bağımsızlık politikamızı okuyun","سیاسەتی سەربەخۆیی دەستەی نووسەرانمان بخوێنەرەوە"),
}

def clean(s):
 return re.sub(r'\s+',' ',html.unescape(re.sub('<[^>]+>',' ',s))).strip()

def translate_value(en,i):
 if en in T:return T[en][i]
 # Preserve generated sample sizes if the underlying data changes.
 for key,vals in T.items():
  if re.search(r'\(n=\d+\)',key):
   a=re.sub(r'\(n=\d+\)','(n=X)',key)
   b=re.sub(r'\(n=\d+\)','(n=X)',en)
   if a==b:
    return re.sub(r'\(n=\d+\)',re.search(r'\(n=\d+\)',en).group(0),vals[i])
 return None

def apply_reviewed_translations(root):
 root=Path(root)
 anchor=re.compile(r'(<a\b[^>]*\bhref=["\']([^"\']+)["\'][^>]*>)(.*?)(</a>)',re.S|re.I)
 heading=re.compile(r'(<(title|h[1-3])\b[^>]*>)(.*?)(</\2>)',re.S|re.I)
 for i,lang in enumerate(('fr','tr','ckb')):
  for target in sorted((root/lang).glob('*.html')):
   source=root/target.name
   if not source.exists():continue
   en=source.read_text(encoding='utf-8')
   h=target.read_text(encoding='utf-8')

   if target.stem in PAGES:
    src=list(heading.finditer(en));dst=list(heading.finditer(h))
    if len(src)!=len(dst):
     raise SystemExit(f'BUILD CHECK FAILED: heading mismatch in {lang}/{target.name}')
    replacements=[]
    for a,b in zip(src,dst):
     original=clean(a.group(3))
     value=translate_value(original,i)
     if value is not None:
      inner=b.group(3)
      if '<' in inner:
       # Keep nested markup when the heading contains links or other elements.
       nodes=re.split(r'(<[^>]+>)',inner)
       texts=[j for j,n in enumerate(nodes) if n.strip() and not n.startswith('<')]
       if texts:
        nodes[texts[0]]=html.escape(value,quote=False)
        for j in texts[1:]:nodes[j]=''
        inner=''.join(nodes)
      else:inner=html.escape(value,quote=False)
      replacements.append((b.start(3),b.end(3),inner))
    for a,b,v in sorted(replacements,key=lambda item:item[0],reverse=True):h=h[:a]+v+h[b:]

    title=re.search(r'<title[^>]*>(.*?)</title>',h,re.S|re.I)
    if title:
     tv=html.escape(clean(title.group(1)),quote=True)
     def meta(m):
      tag=m.group(0)
      if re.search(r'(?:property|name)=["\'](?:og:title|twitter:title)["\']',tag,re.I):
       return re.sub(r'content=(["\']).*?\1',lambda _: 'content="'+tv+'"',tag,flags=re.S)
      return tag
     h=re.sub(r'<meta\b[^>]*>',meta,h,flags=re.I)

   # Match navigation and calls to action to their English counterparts.
   src_links=list(anchor.finditer(en));dst_links=list(anchor.finditer(h))
   def link_key(m):
    u=html.unescape(m.group(2))
    u=re.sub(r'^https://infinitle\.com','',u)
    u=re.sub(r'^/(?:ar|fr|tr|ckb)/','/',u)
    return u.lstrip('/')
   pairs=[]
   matcher=difflib.SequenceMatcher(None,[link_key(m) for m in src_links],[link_key(m) for m in dst_links],autojunk=False)
   for block in matcher.get_matching_blocks():
    for j in range(block.size):
     pairs.append((src_links[block.a+j],dst_links[block.b+j]))
   matched={b.start() for a,b in pairs}
   for b in dst_links:
    if b.start() not in matched and clean(b.group(3)) in LINKS:
     pairs.append((b,b))
   if True:
    replacements=[]
    for a,b in pairs:
     if 'hreflang=' in a.group(1):continue
     url=html.unescape(a.group(2)).split('#')[0].split('?')[0]
     if url.startswith('http') and not url.startswith('https://infinitle.com/'):continue
     name=url.rsplit('/',1)[-1]
     page=name[:-5] if name.endswith('.html') else ''
     if page not in PAGES:continue
     original=clean(a.group(3))
     value=LINKS[original][i] if original in LINKS else NAV[page][i] if original else None
     if value is None:continue
     inner=b.group(3)
     nodes=re.split(r'(<[^>]+>)',inner)
     texts=[j for j,n in enumerate(nodes) if n.strip() and not n.startswith('<')]
     if not texts:continue
     nodes[texts[0]]=html.escape(value,quote=False)
     for j in texts[1:]:nodes[j]=''
     replacements.append((b.start(3),b.end(3),''.join(nodes)))
    for a,b,v in sorted(replacements,key=lambda item:item[0],reverse=True):h=h[:a]+v+h[b:]
   target.write_text(h,encoding='utf-8')
