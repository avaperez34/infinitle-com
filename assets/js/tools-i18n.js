/* Localize dynamically rendered planner and comparison results. */
(function () {
  'use strict';
  var lang = (document.documentElement.lang || 'en').toLowerCase().split('-')[0];
  if (['ar','fr','tr','ckb'].indexOf(lang) === -1) return;
  var dict = {};
  var patterns = {
    fr: [
      [/^Hard geography filter applied:$/, 'Filtre géographique appliqué :'],
      [/^only \((\d+) matching schools; other emirates excluded\)\.$/, 'uniquement ($1 écoles correspondantes ; autres émirats exclus).'],
      [/^Filtered strictly to$/, 'Filtré strictement sur'],
      [/^\((\d+) tracked developments; (\d+) with published starting prices\)\.$/, '($1 projets suivis ; $2 avec prix de départ publiés).'],
      [/^for (\d+) kids$/, 'pour $1 enfant(s)'],
      [/^child\/yr \((.*)\)$/, 'enfant/an ($1)'],
      [/^School tuition \((\d+) kids · lowest matching: (.*)\)$/, 'Frais de scolarité ($1 enfant(s) · option la moins chère : $2)'],
      [/^Free zone licence entry \((.*)\)$/, 'Licence d’entrée en zone franche ($1)'],
      [/^Property purchase reference \(capital cost, not rent · (.*)\)$/, 'Référence d’achat immobilier (coût d’acquisition, hors loyer · $1)'],
      [/^dubaimesh\.com currently maps 18 Dubai neighbourhoods only; neighbourhood cards for$/, 'dubaimesh.com ne couvre actuellement que 18 quartiers de Dubaï ; les fiches de quartiers pour'],
      [/^are not yet in the dataset\.$/, 'ne figurent pas encore dans les données.']
    ],
    tr: [
      [/^Hard geography filter applied:$/, 'Konum filtresi uygulandı:'],
      [/^only \((\d+) matching schools; other emirates excluded\)\.$/, 'yalnızca ($1 eşleşen okul; diğer emirlikler hariç).'],
      [/^Filtered strictly to$/, 'Yalnızca şu konum:'],
      [/^\((\d+) tracked developments; (\d+) with published starting prices\)\.$/, '($1 takip edilen proje; $2 projenin başlangıç fiyatı yayımlanmış).'],
      [/^for (\d+) kids$/, '$1 çocuk için'],
      [/^child\/yr \((.*)\)$/, 'çocuk/yıl ($1)'],
      [/^School tuition \((\d+) kids · lowest matching: (.*)\)$/, 'Okul ücreti ($1 çocuk · en düşük eşleşen: $2)'],
      [/^Free zone licence entry \((.*)\)$/, 'Serbest bölge başlangıç lisansı ($1)'],
      [/^Property purchase reference \(capital cost, not rent · (.*)\)$/, 'Gayrimenkul satın alma referansı (kiralama değil, satın alma maliyeti · $1)'],
      [/^dubaimesh\.com currently maps 18 Dubai neighbourhoods only; neighbourhood cards for$/, 'dubaimesh.com şu anda yalnızca 18 Dubai mahallesini kapsıyor; şu konum için mahalle kartları:'],
      [/^are not yet in the dataset\.$/, 'henüz veri kümesinde yok.']
    ],
    ckb: [
      [/^Hard geography filter applied:$/, 'پاڵاوتنی شوێن جێبەجێ کرا:'],
      [/^only \((\d+) matching schools; other emirates excluded\)\.$/, 'تەنها ($1 قوتابخانەی گونجاو؛ میرنشینەکانی تر دەرخران).'],
      [/^Filtered strictly to$/, 'تەنها بۆ ئەم شوێنە پاڵێوراوە:'],
      [/^\((\d+) tracked developments; (\d+) with published starting prices\)\.$/, '($1 پڕۆژەی تۆمارکراو؛ $2 پڕۆژە نرخی دەستپێکیان بڵاوکراوەتەوە).'],
      [/^for (\d+) kids$/, 'بۆ $1 منداڵ'],
      [/^child\/yr \((.*)\)$/, 'منداڵ/ساڵ ($1)'],
      [/^School tuition \((\d+) kids · lowest matching: (.*)\)$/, 'کرێی قوتابخانە ($1 منداڵ · هەرزانترین هەڵبژاردەی گونجاو: $2)'],
      [/^Free zone licence entry \((.*)\)$/, 'مۆڵەتی دەستپێکی ناوچەی ئازاد ($1)'],
      [/^Property purchase reference \(capital cost, not rent · (.*)\)$/, 'سەرچاوەی کڕینی خانووبەرە (تێچووی کڕین، نەک کرێ · $1)'],
      [/^dubaimesh\.com currently maps 18 Dubai neighbourhoods only; neighbourhood cards for$/, 'dubaimesh.com ئێستا تەنها 18 گەڕەکی دوبەی پیشان دەدات؛ کارتەکانی گەڕەک بۆ'],
      [/^are not yet in the dataset\.$/, 'هێشتا لە زانیارییەکاندا نین.']
    ],
    ar: []
  };
  var common = {
    ar:{Checked:'مراجعة',Source:'المصدر',Official:'رسمي','Official site':'موقع رسمي',Secondary:'ثانوي',Indicative:'استرشادي',live:'متاح',status_tracker:'قيد المتابعة',stub:'غير متاح',Dubai:'دبي','Abu Dhabi':'أبوظبي',Sharjah:'الشارقة',Any:'أي منهج',French:'فرنسي',British:'بريطاني',American:'أمريكي',Indian:'هندي',German:'ألماني',Outstanding:'متميز','Very Good':'جيد جداً',Good:'جيد',Acceptable:'مقبول','Could not load the comparison data. Please refresh the page.':'تعذّر تحميل بيانات المقارنة. يرجى تحديث الصفحة.'},
    fr:{Checked:'Vérifié',Source:'Source',Official:'Officiel','Official site':'Site officiel',Secondary:'Secondaire',Indicative:'Indicatif',live:'Disponible',status_tracker:'En cours de suivi',stub:'Non disponible',Dubai:'Dubaï','Abu Dhabi':'Abou Dabi',Sharjah:'Charjah',Any:'Tous',French:'Français',British:'Britannique',American:'Américain',Indian:'Indien',German:'Allemand',Outstanding:'Exceptionnel','Very Good':'Très bien',Good:'Bien',Acceptable:'Acceptable','City:':'Ville :','Kids:':'Enfants :','Curriculum:':'Programme :','Budget:':'Budget :','Topic (17 Specialist Domains)':'Sujet (17 domaines spécialisés)','Source guide ↗':'Guide source ↗'},
    tr:{Checked:'Kontrol edildi',Source:'Kaynak',Official:'Resmî','Official site':'Resmî site',Secondary:'İkincil',Indicative:'Gösterge niteliğinde',live:'Yayında',status_tracker:'Takip ediliyor',stub:'Mevcut değil',Dubai:'Dubai','Abu Dhabi':'Abu Dabi',Sharjah:'Şarika',Any:'Tümü',French:'Fransız',British:'İngiliz',American:'Amerikan',Indian:'Hint',German:'Alman',Outstanding:'Üstün','Very Good':'Çok iyi',Good:'İyi',Acceptable:'Kabul edilebilir','City:':'Şehir:','Kids:':'Çocuklar:','Curriculum:':'Müfredat:','Budget:':'Bütçe:','Topic (17 Specialist Domains)':'Konu (17 uzmanlık alanı)','Source guide ↗':'Kaynak rehber ↗'},
    ckb:{Checked:'پشکنراو',Source:'سەرچاوە',Official:'فەرمی','Official site':'ماڵپەڕی فەرمی',Secondary:'لاوەکی',Indicative:'ڕێنمایی',live:'بەردەستە',status_tracker:'لەژێر چاودێریدا',stub:'بەردەست نییە',Dubai:'دوبەی','Abu Dhabi':'ئەبو زەبی',Sharjah:'شارقە',Any:'هەموو',French:'فەرەنسی',British:'بەریتانی',American:'ئەمریکی',Indian:'هیندی',German:'ئەڵمانی',Outstanding:'نایاب','Very Good':'زۆر باش',Good:'باش',Acceptable:'قبوڵکراو','City:':'شار:','Kids:':'منداڵان:','Curriculum:':'مەنهەج:','Budget:':'بودجە:','Topic (17 Specialist Domains)':'بابەت (17 بوارێکی پسپۆڕ)','Source guide ↗':'ڕێبەری سەرچاوە ↗'}
  };

  function lookup(t) {
    if (Object.prototype.hasOwnProperty.call(dict,t)) return dict[t];
    return null;
  }
  function translate(raw) {
    var m=raw.match(/^(\s*)([\s\S]*?)(\s*)$/);
    var t=m[2];
    if(!t)return raw;
    var out=lookup(t);
    if(out===null){
      var parts2=t.match(/^(City:|Kids:|Curriculum:|Budget:|Visas:|Free plans today:)\s*(.*)$/);
      if(parts2 && (lookup(parts2[1])!==null || parts2[1]==='Visas:')){
        var rest=parts2[2];
        var translatedRest=lookup(rest);
        if(translatedRest===null)translatedRest=translate(rest);
        var label=lookup(parts2[1]);
        if(label===null)label={ar:'التأشيرات:',fr:'Visas :',tr:'Vizeler:',ckb:'ڤیزەکان:'}[lang];
        out=label+' '+translatedRest;
      }
      var b=t.match(/^(Within budget|Above budget) \((AED [\d,]+) for (\d+) kids\)$/);
      if(b){
        var suffix={ar:'لـ '+b[3]+' أطفال',fr:'pour '+b[3]+' enfant(s)',tr:b[3]+' çocuk için',ckb:'بۆ '+b[3]+' منداڵ'}[lang];
        out=lookup(b[1])+' ('+b[2]+' '+suffix+')';
      }
      var fee=t.match(/^(.*?)\s*\/\s*child\/yr \((.*)\)$/);
      if(fee){
        out=(fee[1]?fee[1]+' ':'')+'/ '+{ar:'طفل سنوياً',fr:'enfant/an',tr:'çocuk/yıl',ckb:'منداڵ/ساڵ'}[lang]+' ('+fee[2]+')';
      }
      if(t==='/ yr'||t==='/yr')out={ar:'/ سنة',fr:'/ an',tr:'/ yıl',ckb:'/ ساڵ'}[lang];
      if(t.indexOf(' / yr')!==-1 && /^AED /.test(t))out=t.replace(' / yr',' / '+{ar:'سنة',fr:'an',tr:'yıl',ckb:'ساڵ'}[lang]);
    }
    var c;
    if(out===null){
      var arSlot=t.match(/^(المدينة:|المنهج:|الميزانية:|التأشيرات:)\s*(.*)$/);
      if(arSlot)out=arSlot[1]+' '+translate(arSlot[2]);
      else if((c=t.match(/^Filtered strictly to (.+?) \((\d+) tracked developments; (\d+) with published starting prices\)\.$/))){
        var city=translate(c[1]);
        out={
          ar:'تم عرض المشاريع في '+city+' فقط ('+c[2]+' مشروعاً مسجّلاً، منها '+c[3]+' بأسعار دخول معلنة).',
          fr:'Résultats limités à '+city+' ('+c[2]+' projets suivis ; '+c[3]+' avec prix de départ publiés).',
          tr:'Yalnızca '+city+' için sonuçlar ('+c[2]+' takip edilen proje; '+c[3]+' projenin başlangıç fiyatı yayımlanmış).',
          ckb:'تەنها ئەنجامەکانی '+city+' ('+c[2]+' پڕۆژەی تۆمارکراو؛ '+c[3]+' پڕۆژە نرخی دەستپێکیان بڵاوکراوەتەوە).'
        }[lang];
      }
      else if((c=t.match(/^Explore (.+) in Dubai: (\d+) real entries across the Infinitle network including schools, developments, dining, clinics, healthcare, and free zones\.$/))){
        var place=translate(c[1]);
        out={
          ar:'اكتشف '+place+' في دبي: '+c[2]+' سجلاً فعلياً عبر شبكة Infinitle، تشمل المدارس والمشاريع العقارية والمطاعم والعيادات والرعاية الصحية والمناطق الحرة.',
          fr:'Découvrez '+place+' à Dubaï : '+c[2]+' entrées réelles sur le réseau Infinitle, dont des écoles, des projets immobiliers, des restaurants, des cliniques, des établissements de santé et des zones franches.',
          tr:'Dubai’deki '+place+' bölgesini keşfedin: Infinitle ağında okullar, projeler, restoranlar, klinikler, sağlık hizmetleri ve serbest bölgeler dahil '+c[2]+' gerçek kayıt.',
          ckb:place+' لە دوبەی بگەڕێ: '+c[2]+' تۆماری ڕاستەقینە لە تۆڕی Infinitle، لەوانە قوتابخانە، پڕۆژە، چێشتخانە، کلینیک، تەندروستی و ناوچە ئازادەکان.'
        }[lang];
      }
      else if((c=t.match(/^تم عرض المشاريع في (Dubai|Abu Dhabi|Sharjah) فقط(.*)$/)))out='تم عرض المشاريع في '+translate(c[1])+' فقط'+c[2];
      else if((c=t.match(/^\+ (\d+) UAE venues\.$/)))out='+ '+c[1]+' '+({ar:'مطعم في الإمارات.',fr:'restaurants aux Émirats arabes unis.',tr:'BAE restoranı.',ckb:'چێشتخانە لە ئیمارات.'}[lang]);
      else if((c=t.match(/^\(([^()]+)\) \+ (\d+) UAE venues\.$/)))out='('+translate(c[1])+') + '+c[2]+' '+({ar:'مطعم في الإمارات.',fr:'restaurants aux Émirats arabes unis.',tr:'BAE restoranı.',ckb:'چێشتخانە لە ئیمارات.'}[lang]);
      else if((c=t.match(/^\(DHA-licensed\) · (\d+) aesthetic & (\d+) healthcare facilities\.$/))){
        out={
          ar:'(مرخّص من هيئة الصحة بدبي) · '+c[1]+' منشأة تجميلية و'+c[2]+' منشأة رعاية صحية.',
          fr:'(sous licence DHA) · '+c[1]+' établissements esthétiques et '+c[2]+' établissements de santé.',
          tr:'(DHA lisanslı) · '+c[1]+' estetik ve '+c[2]+' sağlık tesisi.',
          ckb:'(مۆڵەتپێدراو لەلایەن DHA) · '+c[1]+' ناوەندی جوانکاری و '+c[2]+' ناوەندی تەندروستی.'
        }[lang];
      }
    }
    if(out===null){
      var ps=patterns[lang]||[];
      for(var i=0;i<ps.length;i++){
        if(ps[i][0].test(t)){out=t.replace(ps[i][0],ps[i][1]);break;}
      }
    }
    if(out===null){

      if((c=t.match(/^Checked (\d{4}-\d{2}-\d{2}|—)$/)))out=lookup('Checked')+' '+c[1];
      else if((c=t.match(/^(.+\.(?:ae|com)) \(Checked (\d{4}-\d{2}-\d{2})?\)$/)))out=c[1]+' ('+lookup('Checked')+' '+(c[2]||'—')+')';
      else if((c=t.match(/^\(?(live|status_tracker|stub) \((\d+)\)\)?$/)))out=lookup(c[1])+' ('+c[2]+')';
      else if((c=t.match(/^(.+?):$/)) && lookup(c[1])!==null)out=lookup(c[1])+':';
      else if((c=t.match(/^\)\s*\+\s*(\d+) UAE venues\.$/)))out=') + '+c[1]+' '+({ar:'مطعم في الإمارات.',fr:'restaurants aux Émirats arabes unis.',tr:'BAE restoranı.',ckb:'چێشتخانە لە ئیمارات.'}[lang]);
      else if(t==='/ yr'||t==='/yr')out={ar:'/ سنة',fr:'/ an',tr:'/ yıl',ckb:'/ ساڵ'}[lang];
      else if(/^AED [\d,]+\/yr$/.test(t))out=t.replace('/yr',' '+{ar:'/ سنة',fr:'/ an',tr:'/ yıl',ckb:'/ ساڵ'}[lang]);
      else if(t.indexOf(' · ')!==-1){
        var parts=t.split(' · '),changed=false;
        parts=parts.map(function(p){var v=lookup(p.trim());if(v!==null){changed=true;return v;}return p;});
        if(changed)out=parts.join(' · ');
      }
    }
    return out===null?raw:m[1]+out+m[3];
  }

  function apply(root){
    if(!root)return;
    var walker=document.createTreeWalker(root,NodeFilter.SHOW_TEXT);
    var n;
    while((n=walker.nextNode())){
      var parent=n.parentElement;
      if(!parent||parent.closest('script,style,textarea,[translate="no"]'))continue;
      var v=translate(n.nodeValue);
      if(v!==n.nodeValue)n.nodeValue=v;
    }
    if(lang!=='ar'){
      root.querySelectorAll('a[href^="https://"]').forEach(function(a){
        try{
          var u=new URL(a.href);
          var domains=['dubaiite.com','elites.ae','internationalschools.ae','gulfproperty.ae','finedining.ae','uaefz.ae','antiaging.ae','surgeons.ae','oldmoney.ae','dubaimesh.com','dubaiboutiques.com','dubaiguidelines.com','robos.ae','embodied.ae','synth.ae','ai1.ae','arabcamelracing.com','middleeastagent.com','infinitle.com'];
          if(domains.indexOf(u.hostname)!==-1&&!/^\/(ar|fr|tr|ckb)(\/|$)/.test(u.pathname)){
            u.pathname='/'+lang+u.pathname;a.href=u.href;
          }
        }catch(e){}
      });
    }
  }

  function presets(){
    var input=document.getElementById('plan-input');
    document.querySelectorAll('[data-preset]').forEach(function(b){
      var q=b.getAttribute('data-q');
      if(q&&lookup(q)){
        b.setAttribute('data-canonical-q',q);
        b.setAttribute('data-q',lookup(q));
        if(input&&input.value===q)input.value=lookup(q);
      }
    });
  }

  function start(){
    fetch('/assets/data/tools-i18n/'+lang+'.json?v=20261227-r5')
      .then(function(r){if(!r.ok)throw new Error('HTTP '+r.status);return r.json();})
      .catch(function(){return {};})
      .then(function(d){
        dict=Object.assign({},d,common[lang]);
        presets();
        var roots=[document.getElementById('plan-app'),document.getElementById('cmp-table')].filter(Boolean);
        var selects=['cmp-c1','cmp-c2','cmp-c3'].map(function(id){return document.getElementById(id);}).filter(Boolean);
        selects.forEach(function(sel){
          Array.prototype.forEach.call(sel.options,function(o){var v=lookup(o.textContent.trim());if(v)o.textContent=v;});
        });
        roots.forEach(function(root){
          apply(root);
          new MutationObserver(function(records){
            var relevant=records.some(function(r){return r.type==='childList'||r.type==='characterData';});
            if(relevant){observerPause(root);}
          }).observe(root,{childList:true,subtree:true,characterData:true});
        });
        function observerPause(root){
          if(root.__infTranslating)return;
          root.__infTranslating=true;
          try{apply(root);}finally{root.__infTranslating=false;}
        }
      });
  }
  if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',start);
  else start();
})();
