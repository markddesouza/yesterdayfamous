#!/usr/bin/env python3
"""Generate the Fame Archive static site from data/days.json into site/.

Stdlib only. Relative links throughout; canonical URLs point at
https://markddesouza.github.io/famearchive so the pages.dev -> .com swap needs no rebuild.
No external fonts, no JS frameworks (one tiny inline script for share/copy).
"""
import calendar as cal
import pathlib
import html
import json
import re
import shutil
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "days.json"
SITE = ROOT / "site"
CANON = "https://famearchive.pages.dev"
BRAND = "Fame Archive"
TAGLINE = ""

CSS = """
:root{--ink:#111;--muted:#6b6b6b;--rule:#111;--hair:#ddd;--accent:#b3001b;--paper:#fdfcf9}
*{box-sizing:border-box}
body{margin:0;background:var(--paper);color:var(--ink);
 font-family:Georgia,'Times New Roman',Times,serif;line-height:1.45}
a{color:inherit}
.wrap{max-width:1100px;margin:0 auto;padding:0 20px 64px}
header.top{display:flex;align-items:baseline;justify-content:space-between;
 padding:18px 0 10px;border-bottom:3px double var(--rule)}
.home{font-weight:bold;text-decoration:none;font-size:15px;letter-spacing:.02em}
.home:hover{text-decoration:underline}
.searchbox{position:relative}
.searchbox input{font:inherit;font-size:14px;padding:6px 10px;border:1px solid var(--hair);border-radius:999px;background:transparent;color:inherit;width:150px}
.searchbox input:focus{outline:2px solid var(--accent);outline-offset:1px;width:210px}
#search-results{position:absolute;right:0;top:calc(100% + 6px);width:min(320px,86vw);background:#fff;border:1px solid var(--hair);border-radius:10px;box-shadow:0 10px 30px rgba(0,0,0,.14);overflow:hidden;z-index:50;display:none}
#search-results a{display:flex;justify-content:space-between;gap:12px;padding:10px 14px;text-decoration:none;font-size:15px}
#search-results a:hover,#search-results a.sel{background:#f4f2ec}
#search-results .wins{color:var(--muted);font-size:13px;white-space:nowrap}
.masthead{text-align:center;padding:26px 0 6px}
.masthead .brand{font-size:clamp(44px,11vw,76px);font-weight:bold;letter-spacing:-.01em;line-height:1}
.masthead .tag{color:var(--muted);font-style:italic;margin-top:6px;font-size:16px}
.dateline{text-align:center;text-transform:uppercase;letter-spacing:.18em;
 font-size:12px;color:var(--muted);border-top:1px solid var(--hair);
 border-bottom:1px solid var(--hair);padding:8px 0;margin:18px 0 28px}
.winner{text-align:center}
.winner h1{font-size:clamp(40px,10vw,68px);line-height:1.05;margin:10px 0 6px}
.winner h1 a{text-decoration:none}
.winner h1 a:hover{text-decoration:underline}
.kicker{text-transform:uppercase;letter-spacing:.22em;font-size:12px;color:var(--accent);font-weight:bold}
.hero{width:min(440px,100%);aspect-ratio:4/5;object-fit:cover;object-position:50% 15%;
 display:block;margin:18px auto;border:1px solid var(--hair)}
.stats{font-size:17px}
.stats b{font-variant-numeric:tabular-nums}
.why{font-size:19px;max-width:560px;margin:14px auto}
.why a{font-size:14px;color:var(--muted)}
.desc{color:var(--muted);font-style:italic}
h2.section{font-size:14px;text-transform:uppercase;letter-spacing:.2em;
 border-top:2px solid var(--rule);padding-top:10px;margin:44px 0 14px}
ol.also{list-style:none;margin:0;padding:0}
ol.also li{display:flex;align-items:center;gap:14px;padding:10px 0;border-bottom:1px solid var(--hair)}
.rank{font-size:22px;font-weight:bold;width:28px;text-align:center;color:var(--muted)}
.thumb{width:52px;height:52px;object-fit:cover;object-position:50% 15%;border:1px solid var(--hair);flex:none}
.thumb.initials{display:flex;align-items:center;justify-content:center;background:#eee;
 font-weight:bold;color:var(--muted)}
.also .who{flex:1;min-width:0}
.also .who a{font-size:19px;text-decoration:none}
.also .who a:hover{text-decoration:underline}
.also .meta{color:var(--muted);font-size:14px;font-variant-numeric:tabular-nums}
.also.compact li{padding:6px 0;gap:10px}
.also.compact .thumb{width:36px;height:36px}
.also.compact .also-name,.also.compact li a{font-size:16px}
.past .meta{color:var(--muted);font-size:14px;font-variant-numeric:tabular-nums}
.past .meta b{color:var(--ink)}
ul.past .thumb{width:52px;height:52px}
ul.past{list-style:none;margin:0;padding:0}
ul.past li{display:flex;gap:14px;align-items:center;min-height:52px;padding:9px 0;border-bottom:1px solid var(--hair)}
ul.past .who{display:flex;flex-direction:column;justify-content:center;line-height:1.35}
ul.past .d{color:var(--muted);font-size:14px;white-space:nowrap;text-decoration:none}
ul.past .d:hover{text-decoration:underline}
ul.past .n{font-size:19px;text-decoration:none}
ul.past .n:hover{text-decoration:underline}
.more{display:inline-block;margin-top:16px;font-size:15px}
.calnav{display:grid;grid-template-columns:1fr auto 1fr;align-items:center;margin:10px 0 16px}
.calnav .prev,.calnav .next{white-space:nowrap}
.selwrap{display:inline-flex;flex-direction:column;align-items:center;vertical-align:middle}
.selwrap .tri{font-size:9px;line-height:1;color:var(--muted);height:9px}
.calnav .prev{justify-self:start}.calnav .next{justify-self:end}
.calnav h1{text-align:center}
.calnav select{field-sizing:content;font:inherit;font-weight:bold;color:inherit;background:transparent;border:none;appearance:none;-webkit-appearance:none;cursor:pointer;text-align:center;padding:0;margin:0}
.calnav select:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
table.cal td span.nm-short{display:none!important}
.calnav h1{font-size:32px;margin:0}
.calnav a{text-decoration:none;color:var(--muted)}
.calnav a:hover{text-decoration:underline;color:var(--ink)}
table.cal{width:100%;border-collapse:collapse;table-layout:fixed}
table.cal th{font-size:11px;text-transform:uppercase;letter-spacing:.15em;color:var(--muted);
 padding:6px 0;border-bottom:2px solid var(--rule)}
table.cal td{border:1px solid var(--hair);vertical-align:top;padding:4px}
table.cal td.empty,table.cal td.nodata{background:#f4f2ec;color:var(--muted)}
table.cal td .num{font-size:12px;color:var(--muted)}
table.cal td a.cell{display:block;text-decoration:none}
table.cal td img{width:100%;aspect-ratio:1/1;object-fit:cover;object-position:50% 15%;display:block}
table.cal td .nm{font-size:12px;line-height:1.2;display:block;margin-top:3px;
 overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
table.cal td.yest{outline:2px solid var(--accent);outline-offset:-2px}
.person-photo{width:min(360px,100%);aspect-ratio:4/5;object-fit:cover;object-position:50% 15%;
 display:block;margin:18px auto;border:1px solid var(--hair)}
.bio{max-width:600px;margin:0 auto;font-size:17px}
footer{margin-top:56px;border-top:3px double var(--rule);padding-top:14px;
 color:var(--muted);font-size:13px;text-align:center}
.share{margin-top:18px}
.share button{font:inherit;font-size:14px;background:none;border:1px solid var(--ink);
 padding:6px 16px;cursor:pointer;border-radius:999px}
.share button:hover{background:var(--ink);color:var(--paper)}
.chip{display:inline-block;border:1px solid var(--ink);border-radius:999px;
 padding:2px 12px;font-size:13px;text-transform:uppercase;letter-spacing:.12em;margin:8px 4px 0}
.chip.neg{color:var(--accent);border-color:var(--accent)}
.chip.pos{color:#1a6b2f;border-color:#1a6b2f}
.countdown{text-align:center;margin:14px 0 0;font-size:15px;color:var(--muted)}
.countdown button{font:inherit;background:none;border:none;border-bottom:1px dotted var(--muted);
 cursor:pointer;color:inherit;padding:0}
.countdown button:hover{color:var(--ink)}
.countdown b{font-variant-numeric:tabular-nums;color:var(--ink)}
#ontrack{margin-top:8px;font-size:16px;color:var(--ink)}
.peak{max-width:560px;margin:26px auto 0;text-align:center}
.chip-row{margin-top:12px}
.peak .mult{font-size:clamp(38px,9vw,56px);font-weight:bold;line-height:1}
.peak .mult-lab{text-transform:uppercase;letter-spacing:.18em;font-size:12px;color:var(--muted);margin-top:4px}
.cal-wrap{position:relative}
.stats-teaser{text-align:center;color:var(--muted);font-size:14px;margin:0 0 6px}
.stats-teaser a{color:var(--ink)}
.filters{text-align:center;margin:12px 0 18px}
.filters>button{font:inherit;font-size:14px;background:none;border:1px solid var(--ink);
 border-radius:999px;padding:5px 18px;cursor:pointer}
.filters>button.on{background:var(--ink);color:var(--paper)}
.filter-panel{position:absolute;top:0;left:0;right:0;z-index:20;border:1px solid var(--hair);
 background:rgba(253,252,249,.98);padding:22px 24px;text-align:left}
.filter-panel h3{font-size:11px;text-transform:uppercase;letter-spacing:.18em;
 color:var(--muted);margin:12px 0 6px}
.filter-panel h3:first-child{margin-top:0}
.filter-panel button{font:inherit;font-size:13px;background:none;border:1px solid var(--hair);
 border-radius:999px;padding:3px 12px;margin:2px;cursor:pointer}
.filter-panel button.on{background:var(--ink);color:var(--paper);border-color:var(--ink)}
.filter-panel .clear{border:none;text-decoration:underline;color:var(--muted);padding:3px 4px}
.filter-panel .panel-foot{margin-top:18px;border-top:1px solid var(--hair);padding-top:12px;
 display:flex;justify-content:space-between;align-items:center}
.filter-panel .panel-foot a{font-size:14px}
table.cal td.dim{opacity:.15;filter:grayscale(1)}
.chip.small{font-size:10px;padding:1px 8px;margin:0;white-space:nowrap}
.initials-hero{width:min(440px,100%);aspect-ratio:4/5;margin:18px auto;border:1px solid var(--hair);
 background:#f4f2ec;display:flex;align-items:center;justify-content:center;
 font-size:96px;font-weight:bold;color:var(--muted)}
.initials-hero.person{width:min(360px,100%)}
table.cal td .cal-initials{width:100%;aspect-ratio:1/1;background:#f4f2ec;color:var(--muted);
 display:flex;align-items:center;justify-content:center;font-weight:bold;font-size:18px}
table.stats{width:100%;border-collapse:collapse;margin:10px 0 30px}
table.stats td{padding:8px 0;border-bottom:1px solid var(--hair);font-size:17px}
table.stats td.n{text-align:right;font-variant-numeric:tabular-nums;font-weight:bold}
.sbar{height:14px;background:var(--ink);min-width:2px}
@media(max-width:560px){table.cal td .nm{font-size:10px}}
/* Mobile only — desktop layout above is untouched. */
@media(max-width:640px){
 .wrap{padding:0 14px 48px}
 header.top{flex-wrap:wrap;gap:4px 16px;padding:12px 0 8px}
 header.top .home{display:inline-flex;align-items:center;min-height:40px}
 .masthead{padding:18px 0 4px}
 .masthead .brand{font-size:clamp(38px,13vw,76px)}
 .masthead .tag{font-size:15px}
 .dateline{letter-spacing:.12em;margin:14px 0 20px}
 .winner h1{font-size:clamp(32px,10.5vw,68px);overflow-wrap:break-word}
 .desc,.why,.bio{overflow-wrap:break-word}
 .why{font-size:17px}
 .bio{font-size:16px}
 .stats{font-size:16px;overflow-wrap:break-word}
 .hero,.person-photo,.initials-hero{width:100%;margin:14px auto}
 .initials-hero{font-size:72px}
 .peak .mult{font-size:clamp(32px,10vw,56px)}
 .chip,.chip.small{max-width:100%;white-space:normal;text-align:center;line-height:1.5}
 .share button{min-height:44px;padding:8px 20px}
 .countdown button{min-height:40px;padding:6px 4px}
 .more{display:inline-flex;align-items:center;min-height:40px}
 ol.also li,ul.past li{flex-wrap:wrap}
 .also .who{flex:1 1 calc(100% - 108px);min-width:0}
 ul.past .who{flex:1 1 calc(100% - 66px)!important;min-width:0}
 .also .who a,ul.past .n{overflow-wrap:break-word}
 .also .meta,.past .meta{overflow-wrap:break-word}
 ul.past li>.chip{margin:2px 0 2px 66px;max-width:calc(100% - 66px)}
 .calnav h1{font-size:24px}
 .calnav a{display:inline-flex;align-items:center;min-height:40px;padding:4px 2px}
 .filters>button{min-height:40px;padding:8px 20px}
 .filter-panel{padding:16px 14px;max-width:100%}
 .filter-panel button{min-height:40px;padding:8px 14px}
 .filter-panel .clear{min-height:40px;padding:8px 4px}
 .filter-panel .panel-foot a{display:inline-flex;align-items:center;min-height:40px;padding:4px 2px}
 table.cal th{font-size:9px;letter-spacing:.05em;padding:6px 0}
 table.cal td{padding:2px}
 table.cal td .num{font-size:10px}
 table.cal td .nm{font-size:9px;white-space:normal;overflow:visible;text-overflow:clip}
 table.cal td span.nm-full{display:none!important}
 table.cal td span.nm-short{display:block!important}
 table.cal td .cal-initials{font-size:14px}
 table.stats{table-layout:fixed}
 table.stats td{font-size:15px;overflow-wrap:break-word}
 table.stats td.n{white-space:nowrap;padding-left:12px;width:92px}
 img{max-width:100%}
}
"""


def esc(s):
    return html.escape(str(s or ""), quote=True)


def clean_extract(text):
    """Complete sentences only — never cut off mid-sentence."""
    text=(text or "").strip()
    if not text: return ""
    parts=re.split(r'(?<=[.!?])\s+(?=[A-Z0-9"“])',text)
    out=[]
    for part in parts:
        if re.search(r'[.!?]["”)]?$',part.strip()): out.append(part.strip())
        else: break
    full=" ".join(out) if out else text
    if len(full)<=600: return full
    kept=[]
    for part in out:
        if kept and len(" ".join(kept+[part]))>600: break
        kept.append(part)
    return " ".join(kept) if kept else full


def slug(name):
    import unicodedata
    name = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def fmt_date(iso):
    return date.fromisoformat(iso).strftime("%A, %B %-d, %Y")


def compact(n):
    """Shortened count: >=1M one decimal M (4.1M), >=10k no decimal k
    (12k), 1k-10k one decimal k (2.6k), <1k exact. Values that would
    round up to 1000k / 1000.0M promote to the next unit
    (999,500 -> 1.0M); 9,950+ promotes to 10k, not 10.0k."""
    n = float(n)
    sign = "-" if n < 0 else ""
    a = abs(n)
    if a >= 999_950_000:  # would render as 1000.0M
        return f"{sign}{a / 1e9:.1f}B"
    if a >= 999_500:  # would render as 1000k
        return f"{sign}{a / 1e6:.1f}M"
    if a >= 1e6:
        return f"{sign}{a / 1e6:.1f}M"
    if a >= 9_950:  # includes 10k+ and values rounding up to 10.0k
        return f"{sign}{a / 1e3:.0f}k"
    if a >= 1_000:
        return f"{sign}{a / 1e3:.1f}k"
    return f"{sign}{a:,.0f}"


def chip(day, small=False):
    cat=day.get("category") or "Other"; sent=day.get("sentiment") or "neutral"
    cls={"negative":" neg","positive":" pos"}.get(sent,"")
    if small: cls+=" small"
    return f'<span class="chip{cls}">{esc(cat)} · {esc(sent)}</span>'


def multiplier(day):
    """Huge spike multiplier only — no graph (log bars were misleading)."""
    if not day.get("spike"):
        return '<div class="peak"><div class="mult">New</div><div class="mult-lab">no usual day yet</div></div>'
    return f"""<div class="peak" aria-label="{day["spike"]:g} times their usual day">
<div class="mult">{day["spike"]:g}&times;</div>
<div class="mult-lab">their usual day</div></div>"""


def views_line(day):
    # Ranking is by additional views, so lead with that exact number;
    # compact usual gives the baseline context (not "above average",
    # which at high spikes reads as if the usual day were zero).
    base = day.get("baseline") or 0
    usual = f' · usually <b>{base:,}</b>' if base else ""
    return (f'<p class="stats"><b>{day["views"] - base:,}</b> '
            f'additional Wikipedia views{usual}</p>')


FILTER_JS = """<script>
(function(){
 var cells=[].slice.call(document.querySelectorAll('td[data-cat]'));
 var box=document.getElementById('catfilters'); if(!box||!cells.length)return;
 var KEY='yesterday-archive-filters';
 var cats=[...new Set(cells.map(function(c){return c.dataset.cat;}))];
 var sents=['positive','negative','mixed','unknown','neutral'].filter(function(x){
   return cells.some(function(c){return c.dataset.sent===x;});});
 var state={cat:new Set(),sent:new Set(),repeat:false,spike:false,big:false};
 try{var saved=JSON.parse(sessionStorage.getItem(KEY)||'null');
   if(saved){state.cat=new Set(saved.cat||[]);state.sent=new Set(saved.sent||[]);
     state.repeat=!!saved.repeat;state.spike=!!saved.spike;state.big=!!saved.big;}
 }catch(e){}
 var btn=document.createElement('button');btn.textContent='Filter';
 btn.setAttribute('aria-expanded','false');
 var panel=document.createElement('div');panel.className='filter-panel';panel.hidden=true;
 panel.setAttribute('role','dialog');panel.setAttribute('aria-label','Archive filters');
 function isOn(key,value){return key?state[key].has(value):!!state[value];}
 function group(title,items,key){
   var h=document.createElement('h3');h.textContent=title;panel.appendChild(h);
   items.forEach(function(it){
     var b=document.createElement('button');b.textContent=it.label;
     var on=isOn(key,it.value);
     b.className=on?'on':'';b.setAttribute('aria-pressed',on);
     b.onclick=function(ev){ev.stopPropagation();
       var now;
       if(key){ now=!state[key].has(it.value);
         if(now)state[key].add(it.value);else state[key].delete(it.value);
       }else{ state[it.value]=!state[it.value]; now=state[it.value]; }
       b.className=now?'on':'';b.setAttribute('aria-pressed',now);apply();};
     panel.appendChild(b);});}
 group('Genre',cats.filter(function(c){return c!=='Other'}).map(function(c){return{label:c,value:c};}),'cat');
 group('Sentiment',sents.map(function(c){return{label:c.charAt(0).toUpperCase()+c.slice(1),value:c};}),'sent');
 group('Extras',[{label:'Repeat winners',value:'repeat'},
   {label:'100\u00d7+ spike',value:'spike'},
   {label:'1M+ additional views',value:'big'}],null);
 var foot=document.createElement('div');foot.className='panel-foot';
 var clear=document.createElement('button');clear.className='clear';clear.textContent='Clear all';
 clear.onclick=function(ev){ev.stopPropagation();state.cat.clear();state.sent.clear();
   state.repeat=state.spike=state.big=false;
   panel.querySelectorAll('button.on').forEach(function(b){b.className='';
     b.setAttribute('aria-pressed','false');});apply();};
 var stats=document.createElement('a');stats.href='../stats/index.html';
 stats.textContent='Stats';stats.title='Stats';stats.setAttribute('aria-label','Stats');
 foot.appendChild(clear);foot.appendChild(stats);panel.appendChild(foot);
 function save(){try{sessionStorage.setItem(KEY,JSON.stringify({
   cat:[...state.cat],sent:[...state.sent],repeat:state.repeat,
   spike:state.spike,big:state.big}));}catch(e){}}
 function apply(){
   var n=state.cat.size+state.sent.size+(state.repeat?1:0)+(state.spike?1:0)+(state.big?1:0);
   btn.textContent=n?'Filter \u00b7 '+n:'Filter';btn.className=n?'on':'';
   save();
   cells.forEach(function(c){
     var ok=(!state.cat.size||state.cat.has(c.dataset.cat))
       &&(!state.sent.size||state.sent.has(c.dataset.sent))
       &&(!state.repeat||c.dataset.repeat==='1')
       &&(!state.spike||parseFloat(c.dataset.spike||0)>=100)
       &&(!state.big||parseFloat(c.dataset.extra||0)>=1000000);
     c.classList.toggle('dim',!ok);});}
 function close(){panel.hidden=true;btn.setAttribute('aria-expanded','false');}
 btn.onclick=function(ev){ev.stopPropagation();panel.hidden=!panel.hidden;
   btn.setAttribute('aria-expanded',!panel.hidden);};
 panel.onclick=function(ev){if(ev.target===panel)close();};
 document.addEventListener('click',function(ev){
   if(!panel.hidden&&!panel.contains(ev.target)&&ev.target!==btn)close();});
 document.addEventListener('keydown',function(ev){
   if(ev.key==='Escape'&&!panel.hidden)close();});
 box.appendChild(btn);
 var wrap=document.querySelector('.cal-wrap');
 (wrap||box).appendChild(panel);
 apply();
})();
</script>"""

COUNTDOWN_JS = r"""
<script>
(function(){
 var el=document.getElementById('cd'); if(!el) return;
 function nextDrop(){var n=new Date(),d=new Date(Date.UTC(n.getUTCFullYear(),n.getUTCMonth(),n.getUTCDate(),14,30,0));
  if(d<=n)d.setUTCDate(d.getUTCDate()+1); return d;}
 function tick(){var ms=nextDrop()-new Date(); if(ms<0)ms=0;
  var s=Math.floor(ms/1000),h=String(Math.floor(s/3600)).padStart(2,'0'),
  m=String(Math.floor(s%3600/60)).padStart(2,'0'),x=String(s%60).padStart(2,'0');
  el.textContent=h+':'+m+':'+x;}
 tick(); setInterval(tick,1000);
 var btn=document.getElementById('ontrack-btn'),out=document.getElementById('ontrack'),loaded=false;
 if(!btn)return;
 btn.addEventListener('click',function(){
  if(loaded){out.style.display=out.style.display==='none'?'block':'none';return;}
  loaded=true; out.textContent='Checking who is on track…';
  var drop=nextDrop(),target=new Date(drop); target.setUTCDate(target.getUTCDate()-1);
  var skip=/^(Main_Page|Special:|Wikipedia:|Portal:|File:|Category:|Help:|Template:|Talk:|User:)/;
  var suffix=/(_filmography|_discography|_videography|_bibliography)$/;
  function fmt(d){return d.getUTCFullYear()+'/'+String(d.getUTCMonth()+1).padStart(2,'0')+'/'+String(d.getUTCDate()).padStart(2,'0');}
  function label(d){return d.toLocaleDateString('en-US',{month:'short',day:'numeric',timeZone:'UTC'});}
  function ymd(d){return d.getUTCFullYear()+String(d.getUTCMonth()+1).padStart(2,'0')+String(d.getUTCDate()).padStart(2,'0');}
  function show(name,views,extra){
    out.innerHTML='On track for '+label(target)+': <b></b>, '
      +(extra===null?views.toLocaleString()+' views':extra.toLocaleString()+' additional views');
    out.querySelector('b').textContent=name;}
  function withBaseline(a,name){
    var end=new Date(target);end.setUTCDate(end.getUTCDate()-1);
    var start=new Date(end);start.setUTCDate(start.getUTCDate()-29);
    fetch('https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/en.wikipedia/all-access/all-agents/'
      +encodeURIComponent(a.article)+'/daily/'+ymd(start)+'/'+ymd(end)+'?origin=*')
    .then(function(r){if(!r.ok)throw 0;return r.json();})
    .then(function(j){
      var vs=j.items.map(function(i){return i.views;}).sort(function(x,y){return x-y;});
      if(!vs.length)throw 0;
      var med=vs.length%2?vs[(vs.length-1)/2]:(vs[vs.length/2-1]+vs[vs.length/2])/2;
      show(name,a.views,Math.max(0,Math.round(a.views-med)));})
    .catch(function(){show(name,a.views,null);});}
  function attempt(d,tries){
   fetch('https://wikimedia.org/api/rest_v1/metrics/pageviews/top/en.wikipedia/all-access/'+fmt(d)+'?origin=*')
   .then(function(r){if(!r.ok)throw 0;return r.json();})
   .then(function(j){
     var arts=j.items[0].articles.filter(function(a){return !skip.test(a.article)&&!suffix.test(a.article)&&a.article.indexOf(':')<0;});
     if(!arts.length)throw 0;
     var a=arts[0],name=a.article.replace(/_/g,' ').replace(/ \(.*\)$/,'');
     withBaseline(a,name);
   }).catch(function(){
     if(tries>0){var prev=new Date(d);prev.setUTCDate(prev.getUTCDate()-1);attempt(prev,tries-1);}
     else out.textContent='On-track check unavailable right now.';
   });
  }
  attempt(target,3);
 });
})();
</script>
"""


def countdown_html():
    return ('<div class="countdown"><button id="ontrack-btn" title="Who is on track?">'
            'Next verdict in <b id="cd">--:--:--</b></button>'
            '<div id="ontrack"></div></div>' + COUNTDOWN_JS)


CLEAR_FILTER_JS = ("<script>try{sessionStorage.removeItem("
                   "'yesterday-archive-filters')}catch(e){}</script>")


def page(title, canonical_path, body, depth=0, description=TAGLINE, og_image=""):
    prefix = "../" * depth
    # Archive filters persist across month navigation only; leaving the
    # archive (any non-archive page) resets them.
    clear_js = "" if canonical_path.startswith("/archive/") else CLEAR_FILTER_JS
    if canonical_path.startswith("/archive/"):
        top_right = '<span class="searchbox"><input id="search" type="search" placeholder="Search people" autocomplete="off" aria-label="Search people"><span id="search-results"></span></span>'
    else:
        top_right = f'<a class="home" href="{prefix}archive/index.html" title="Archive calendar"><svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="square" aria-label="Archive calendar"><rect x="3" y="5" width="18" height="16"/><path d="M3 10 H21"/><path d="M8 3 V7 M16 3 V7"/></svg></a>'
    og = f'<meta property="og:image" content="{esc(og_image)}">' if og_image else ""
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)} — {BRAND}</title>
<meta name="description" content="{esc(description)}">
<link rel="icon" type="image/png" href="{prefix}favicon.png"><link rel="canonical" href="{CANON}{canonical_path}">
<meta property="og:title" content="{esc(title)} — {BRAND}">
<meta property="og:description" content="{esc(description)}">
<meta property="og:url" content="{CANON}{canonical_path}">{og}
<style>{CSS}</style></head><body><div class="wrap">
<header class="top"><a class="home" href="{prefix}index.html" title="Fame Archive"><img src="{prefix}logo.svg" alt="Fame Archive" style="height:44px;display:block"></a>
{top_right}</header>
<script>(function(){{var inp=document.getElementById('search');if(!inp)return;var box=document.getElementById('search-results'),idx=null,sel=-1;
function norm(s){{return s.normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase()}}
function load(){{if(idx)return;fetch('{prefix}search-index.json').then(function(r){{return r.json()}}).then(function(d){{idx=d;render()}})}}
function render(){{var q=norm(inp.value.trim());sel=-1;if(!idx||q.length<2){{box.style.display='none';return}}
var hits=idx.filter(function(p){{return norm(p[0]).indexOf(q)>=0}}).sort(function(a,b){{return (norm(a[0]).indexOf(q)-norm(b[0]).indexOf(q))||(b[2]-a[2])}}).slice(0,8);
if(!hits.length){{box.style.display='none';return}}
box.innerHTML=hits.map(function(p){{return '<a href="{prefix}person/'+p[1]+'.html"><span>'+p[0]+'</span>'+(p[2]?'<span class="wins">'+p[2]+(p[2]==1?' day':' days')+'</span>':'')+'</a>'}}).join('');
box.style.display='block'}}
inp.addEventListener('focus',load);inp.addEventListener('input',function(){{load();render()}});
inp.addEventListener('keydown',function(e){{var links=box.querySelectorAll('a');if(!links.length)return;
if(e.key==='ArrowDown'||e.key==='ArrowUp'){{e.preventDefault();sel=(sel+(e.key==='ArrowDown'?1:-1)+links.length)%links.length;
links.forEach(function(a,i){{a.classList.toggle('sel',i===sel)}})}}
else if(e.key==='Enter'){{location.href=links[Math.max(sel,0)].href}}
else if(e.key==='Escape'){{box.style.display='none';inp.blur()}}}});
document.addEventListener('click',function(e){{if(!e.target.closest('.searchbox'))box.style.display='none'}});}})();</script>
{body}
<footer>{BRAND}</footer>{clear_js}
</div></body></html>
"""


def thumb(person, depth):
    photo = person.get("photo_original") or person.get("photo", "")
    if photo:
        return f'<img class="thumb" src="{esc(photo)}" alt="{esc(person["name"])}" loading="lazy">'
    initials = initials_of(person["name"])
    return f'<span class="thumb initials">{esc(initials)}</span>'


def short_name(name):
    clean=re.sub(r"\s*\(.*\)$","",name).strip()
    parts=clean.split()
    if len(parts)<2: return clean
    return f"{parts[0]} {parts[-1][0].upper()}."


def initials_of(name):
    return "".join(w[0] for w in name.split()[:2]).upper()


def also_that_day(day, depth, compact=False):
    prefix = "../" * depth
    rows = []
    for i, p in enumerate(day.get("top5", [])[1:5], 2):
        spike = (f' · {p["spike"]:g}&times; usual' if p.get("spike") else ' · new page')
        rows.append(
            f'<li><span class="rank">{i}</span>{thumb(p, depth)}'
            f'<span class="who"><a href="{prefix}person/{slug(p["name"])}.html">{esc(p["name"])}</a>'
            f'<div class="meta">{p["views"]:,} views{spike}</div></span></li>')
    cls="also compact" if compact else "also"
    return f'<h2 class="section">Also that day</h2><ol class="{cls}">{"".join(rows)}</ol>'


def day_body(day, days, depth, hero=True):
    prefix = "../" * depth
    photo = day.get("photo", "")
    img = (f'<img class="hero" src="{esc(photo)}" alt="{esc(day["winner"])}">'
           if photo else
           f'<div class="initials-hero" aria-label="{esc(day["winner"])}">'
           f'{esc(initials_of(day["winner"]))}</div>')
    why = ""
    if day.get("why"):
        src = (f' <a href="{esc(day["why_source"])}">source</a>'
               if day.get("why_source") else "")
        why = f'<p class="why">{esc(day["why"])}{src}</p>'
    past = [d for d in days if d["date"] < day["date"]][-5:][::-1]
    past_html = ""
    if past:
        def card(d):
            wp=next((x for x in d.get("top5",[]) if x["name"]==d["winner"]),{"name":d["winner"],"photo":d.get("photo","")})
            spike=f' · {d["spike"]:g}&times; usual' if d.get("spike") else ""
            extra=d["views"]-(d.get("baseline") or 0)
            return (f'<li>{thumb(wp,depth)}<span class="who" style="flex:1">'
              f'<a class="n" href="{prefix}person/{slug(d["winner"])}.html">{esc(d["winner"])}</a>'
              f'<div class="meta"><a class="d" href="{prefix}day/{d["date"]}.html">{date.fromisoformat(d["date"]).strftime("%b %-d, %Y")}</a>'
              f' · <b>{extra:,}</b> additional views{spike}</div></span>{chip(d)}</li>')
        items="".join(card(d) for d in past)
        past_html = (f'<h2 class="section">Past five days</h2><ul class="past">{items}</ul>'
                     f'<a class="more" href="{prefix}archive/index.html">See the full archive calendar &rarr;</a>')
    share_text = f'{day["winner"]} was the most famous person on {fmt_date(day["date"])}.'
    return f"""
<div class="dateline">{fmt_date(day["date"])}</div>
<div class="winner"><div class="kicker">Most famous person</div>
<h1><a href="{prefix}person/{slug(day["winner"])}.html">{esc(day["winner"])}</a></h1>
{f'<div class="desc">{esc(day["description"])}</div>' if day.get("description") else ""}
{img}
{views_line(day)}
{multiplier(day)}
<div class="chip-row">{chip(day)}</div>
{why}
{countdown_html() if depth==0 else ""}
<div class="share"><button data-share={json.dumps(share_text + ' ' + CANON + '/day/' + day['date'] + '.html')} onclick="navigator.clipboard&&navigator.clipboard.writeText(this.dataset.share);this.textContent='Copied'">Share</button></div>
</div>
{past_html}
{also_that_day(day, depth, compact=True) if depth else ""}
"""


def calendar_page(year, month, by_date, months, latest, canonical=None, extra_html=""):
    prefix = "../"
    ym = f"{year:04d}-{month:02d}"
    idx = months.index(ym)
    prev_link = (f'<a class="prev" href="{months[idx-1]}.html">&larr; {cal.month_abbr[int(months[idx-1][5:7])]}</a>'
                 if idx > 0 else '<span class="prev"></span>')
    next_link = (f'<a class="next" href="{months[idx+1]}.html">{cal.month_abbr[int(months[idx+1][5:7])]} &rarr;</a>'
                 if idx < len(months) - 1 else '<span class="next"></span>')
    years = sorted({ym[:4] for ym in months})
    months_by_year = {y: [int(ym[5:7]) for ym in months if ym[:4] == y]
                      for y in years}
    month_opts = "".join(
        f'<option value="{m:02d}"{" selected" if m == month else ""}>'
        f'{cal.month_name[m]}</option>' for m in months_by_year[str(year)])
    year_opts = "".join(
        f'<option value="{y}"{" selected" if int(y) == year else ""}>{y}</option>'
        for y in years)
    nav_js = ("var Y=" + json.dumps(months_by_year) + ";"
              "function go(y,m){var ms=Y[y];if(ms.indexOf(+m)<0)"
              "m=String(ms[ms.length-1]).padStart(2,'0');"
              "location.href=y+'-'+String(m).padStart(2,'0')+'.html';}")
    m_up = '&#9650;' if month < max(months_by_year[str(year)]) else ''
    m_dn = '&#9660;' if month > min(months_by_year[str(year)]) else ''
    y_up = '&#9650;' if str(year) < max(years) else ''
    y_dn = '&#9660;' if str(year) > min(years) else ''
    heading = (f'<h1><span class="selwrap"><span class="tri">{m_up}</span>'
               f'<select aria-label="Month" onchange="go({year},this.value)">'
               f'{month_opts}</select><span class="tri">{m_dn}</span></span> '
               f'<span class="selwrap"><span class="tri">{y_up}</span>'
               f'<select aria-label="Year" onchange="go(this.value,{month:02d})">'
               f'{year_opts}</select><span class="tri">{y_dn}</span></span></h1>'
               f'<script>{nav_js}</script>')
    weeks = cal.Calendar(firstweekday=6).monthdayscalendar(year, month)
    rows = []
    for week in weeks:
        cells = []
        for dnum in week:
            if dnum == 0:
                cells.append('<td class="empty"></td>')
                continue
            iso = f"{ym}-{dnum:02d}"
            day = by_date.get(iso)
            cls = ' class="yest"' if iso == latest else ""
            if day:
                img = (f'<img src="{esc(day["photo"])}" alt="" loading="lazy">'
                       if day.get("photo") else
                       f'<span class="cal-initials">{esc(initials_of(day["winner"]))}</span>')
                repeat = 1 if sum(1 for x in by_date.values()
                                   if x["winner"] == day["winner"]) > 1 else 0
                extra = day["views"] - (day.get("baseline") or 0)
                cells.append(
                    f'<td{cls} id="{iso}" data-cat="{esc(day.get("category") or "Other")}"'
                    f' data-sent="{esc(day.get("sentiment") or "neutral")}"'
                    f' data-repeat="{repeat}" data-spike="{day.get("spike") or 0}"'
                    f' data-extra="{extra}"><span class="num">{dnum}</span>'
                    f'<a class="cell" href="{prefix}day/{iso}.html">{img}'
                    f'<span class="nm nm-full" title="{esc(day["winner"])}">{esc(day["winner"])}</span>'
                    f'<span class="nm nm-short" title="{esc(day["winner"])}">{esc(short_name(day["winner"]))}</span></a></td>')
            else:
                cells.append(f'<td class="nodata"><span class="num">{dnum}</span></td>')
        rows.append(f"<tr>{''.join(cells)}</tr>")
    body = f"""
<div class="calnav">{prev_link}{heading}{next_link}</div>
<div class="filters" id="catfilters"></div>
<div class="cal-wrap"><table class="cal"><tr>{''.join(f'<th>{d}</th>' for d in ['Sun','Mon','Tue','Wed','Thu','Fri','Sat'])}</tr>
{''.join(rows)}</table></div>
{FILTER_JS}
{extra_html}
"""
    return page(f"{cal.month_name[month]} {year}", canonical or f"/archive/{ym}.html", body, depth=1)


def person_page(name, days):
    prefix = "../"
    wins = [d for d in days if d["winner"] == name]
    top5_days = [(d, i + 1) for d in days
                 for i, p in enumerate(d.get("top5", [])) if p["name"] == name]
    ref = wins[-1] if wins else top5_days[-1][0]
    person = next((p for p in ref.get("top5", []) if p["name"] == name), {})
    photo = person.get("photo_original") or person.get("photo") or (ref.get("photo", "") if wins else "")
    img = (f'<img class="person-photo" src="{esc(photo)}" alt="{esc(name)}">'
           if photo else
           f'<div class="initials-hero person" aria-label="{esc(name)}">'
           f'{esc(initials_of(name))}</div>')
    def owned_row(d):
        extra = d["views"] - (d.get("baseline") or 0)
        spike = (f' · {d["spike"]:g}&times; usual' if d.get("spike")
                 else ' · no usual day yet')
        return (f'<li><span class="who" style="flex:1">'
                f'<a class="d" href="{prefix}day/{d["date"]}.html" style="font-size:17px;color:var(--ink)">'
                f'{date.fromisoformat(d["date"]).strftime("%B %-d, %Y")}</a>'
                f'<div class="meta"><b>{extra:,}</b> additional views{spike}</div></span>'
                f'{chip(d, small=True)}</li>')
    owned = "".join(owned_row(d) for d in reversed(wins))
    top5_html = "".join(
        f'<li><a class="d" href="{prefix}day/{d["date"]}.html">'
        f'{date.fromisoformat(d["date"]).strftime("%B %-d, %Y")}</a>'
        f'<span>#{rank} that day</span></li>'
        for d, rank in reversed(top5_days))
    body = f"""
<div class="winner"><h1>{esc(name)}</h1>
{f'<div class="desc">{esc(person.get("description",""))}</div>' if person.get("description") else ""}
{img}</div>
{f'<p class="bio">{esc(clean_extract(person["extract"]))}</p>' if clean_extract(person.get("extract")) else ""}
{f'<h2 class="section">Days they owned</h2><ul class="past">{owned}</ul>' if wins else ""}
{f'<h2 class="section">Top-five days</h2><ul class="past">{top5_html}</ul>' if top5_days else ""}
"""
    return page(name, f"/person/{slug(name)}.html", body, depth=1,
                description=person.get("description") or TAGLINE, og_image=photo)


def main():
    raw = json.loads(DATA.read_text())
    days = sorted({d["date"]: d for d in raw}.values(), key=lambda d: d["date"])  # unique dates only
    if not days:
        raise SystemExit("data/days.json is empty — run scripts/compute_day.py first")
    by_date = {d["date"]: d for d in days}
    latest = days[-1]
    if SITE.exists():
        shutil.rmtree(SITE)
    (SITE / "archive").mkdir(parents=True)
    (SITE / "day").mkdir()
    (SITE / "person").mkdir()

    otd=[d for d in days if d["date"][5:]==latest["date"][5:] and d["date"]<latest["date"]]
    otd_html=(f'<p style="text-align:center"><a href="day/{otd[-1]["date"]}.html">On this day in {otd[-1]["date"][:4]}: {esc(otd[-1]["winner"])}</a></p>' if otd else "")
    (SITE / "index.html").write_text(page(
        f'{latest["winner"]}, {fmt_date(latest["date"])}', "/",
        day_body(latest, days, depth=0)+otd_html,
        description=f'{latest["winner"]} was the most famous person on {fmt_date(latest["date"])}.',
        og_image=latest.get("photo", "")))

    for d in days:
        (SITE / "day" / f'{d["date"]}.html').write_text(page(
            f'{d["winner"]}, {fmt_date(d["date"])}', f'/day/{d["date"]}.html',
            day_body(d, days, depth=1), depth=1,
            description=f'{d["winner"]} was the most famous person on {fmt_date(d["date"])}.',
            og_image=d.get("photo", "")))

    months = sorted({d["date"][:7] for d in days})
    for ym in months:
        y, m = int(ym[:4]), int(ym[5:7])
        (SITE / "archive" / f"{ym}.html").write_text(
            calendar_page(y, m, by_date, months, latest["date"]))
    # stats page
    from collections import Counter
    cat_counts=Counter(d.get("category") or "Other" for d in days)
    sent_counts=Counter(d.get("sentiment") or "neutral" for d in days)
    win_counts=Counter(d["winner"] for d in days)
    repeat_all=[(n,c) for n,c in win_counts.most_common() if c>1]
    # Top 5 people only, plus anyone tied with 5th place.
    repeat=(repeat_all[:5]+[(n,c) for n,c in repeat_all[5:]
                             if c==repeat_all[4][1]]) if len(repeat_all)>=5 else repeat_all
    # longest streak
    streak=best_streak=1; streak_name=best_name=days[0]["winner"]
    for a,b in zip(days,days[1:]):
        from datetime import date as _d
        if b["winner"]==a["winner"] and (_d.fromisoformat(b["date"])-_d.fromisoformat(a["date"])).days==1:
            streak+=1
        else:
            streak=1; streak_name=b["winner"]
        if streak>best_streak: best_streak,best_name=streak,b["winner"]
    biggest_spike=max(days,key=lambda d:d["spike"] or 0); most_views=max(days,key=lambda d:d["views"])
    def stat_rows(counter, capitalize=False):
        mx=max(counter.values()) if counter else 1
        return "".join(f'<tr><td>{esc(k.capitalize() if capitalize else k)}<div class="sbar" style="width:{v/mx*100:.0f}%"></div></td><td class="n">{v}</td></tr>'
                       for k,v in counter.most_common())
    repeat_html="".join(f'<tr><td><a href="../person/{slug(n)}.html">{esc(n)}</a></td><td class="n">{c} days</td></tr>' for n,c in repeat) or '<tr><td>No repeat winners yet</td><td class="n">—</td></tr>'
    stats_body=f"""<div class="masthead"><div class="brand">Stats</div><div class="tag">{len(days)} days on record.</div></div>
<h2 class="section">Records</h2><table class="stats">
<tr><td>Longest streak — <a href="../person/{slug(best_name)}.html">{esc(best_name)}</a></td><td class="n">{best_streak} days</td></tr>
<tr><td>Biggest spike — <a href="../day/{biggest_spike['date']}.html">{esc(biggest_spike['winner'])}</a></td><td class="n">{biggest_spike['spike']:g}&times;</td></tr>
<tr><td>Most views — <a href="../day/{most_views['date']}.html">{esc(most_views['winner'])}</a></td><td class="n">{most_views['views']:,}</td></tr>
</table>
<h2 class="section">Top repeat winners</h2><table class="stats">{repeat_html}</table>
<h2 class="section">Why they were famous</h2><table class="stats">{stat_rows(cat_counts)}</table>
<h2 class="section">Positive vs Negative</h2><table class="stats">{stat_rows(sent_counts, capitalize=True)}</table>"""
    (SITE / "stats").mkdir(exist_ok=True)
    (SITE / "stats" / "index.html").write_text(page("Stats","/stats/",stats_body,depth=1))
    # RSS
    from email.utils import format_datetime
    from datetime import datetime, timezone
    items="".join(f"""<item><title>{esc(d['winner'])} — {fmt_date(d['date'])}</title><link>{CANON}/day/{d['date']}.html</link><guid>{CANON}/day/{d['date']}.html</guid><pubDate>{format_datetime(datetime.fromisoformat(d['date']).replace(hour=14,minute=30,tzinfo=timezone.utc))}</pubDate><description>{esc(d.get('why') or d['winner']+' was the most famous person that day.')} ({esc(d.get('category') or 'Other')}, {esc(d.get('sentiment') or 'neutral')})</description></item>""" for d in reversed(days))
    (SITE / "feed.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0"><channel><title>Fame Archive</title><link>'+CANON+'</link><description>'+TAGLINE+'</description>'+items+'</channel></rss>\n')
    ly, lm = int(months[-1][:4]), int(months[-1][5:7])
    archive_index = calendar_page(ly, lm, by_date, months, latest["date"],
                      canonical="/archive/")
    # Guard against stale/partial archive navigation (live index once showed
    # only Jan+Dec while Feb-Nov calendars existed): every month in the data
    # must be linked from the index, and prev/next must chain through all.
    assert "All months" not in archive_index
    for y in sorted({ym[:4] for ym in months}):
        assert f'<option value="{y}"' in archive_index, f"archive index missing year {y}"
    for i, ym in enumerate(months):
        html = (SITE / "archive" / f"{ym}.html").read_text()
        if i > 0:
            assert f'href="{months[i-1]}.html"' in html, f"{ym} prev != {months[i-1]}"
        if i < len(months) - 1:
            assert f'href="{months[i+1]}.html"' in html, f"{ym} next != {months[i+1]}"
    (SITE / "archive" / "index.html").write_text(archive_index)

    people = {p["name"] for d in days for p in d.get("top5", [])}
    people |= {d["winner"] for d in days}
    for name in people:
        (SITE / "person" / f"{slug(name)}.html").write_text(person_page(name, days))
    wins = {}
    for d in days:
        wins[d["winner"]] = wins.get(d["winner"], 0) + 1
    _logo = pathlib.Path(__file__).parent.parent / "assets-logo.svg"
    if _logo.exists(): (SITE / "logo.svg").write_bytes(_logo.read_bytes())
    _fav = pathlib.Path(__file__).parent.parent / "assets-favicon.b64"
    if _fav.exists():
        import base64 as _b64
        (SITE / "favicon.png").write_bytes(_b64.b64decode(_fav.read_text()))
    (SITE / "search-index.json").write_text(json.dumps(
        [[n, slug(n), wins.get(n, 0)] for n in sorted(people)],
        ensure_ascii=False, separators=(",", ":")))

    (SITE / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {CANON}/sitemap.xml\n")
    urls = ["/", "/archive/", "/stats/"] + [f"/archive/{ym}.html" for ym in months] \
        + [f'/day/{d["date"]}.html' for d in days] \
        + [f"/person/{slug(n)}.html" for n in sorted(people)]
    (SITE / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
        + "".join(f"<url><loc>{CANON}{u}</loc></url>" for u in urls) + "</urlset>\n")
    print(f"Built {len(days)} days, {len(people)} people, {len(months)} month(s) -> site/")


if __name__ == "__main__":
    main()
