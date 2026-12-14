"""Static publication generator. Python 3.11+. No external services."""
from pathlib import Path
from decimal import Decimal
import argparse, base64, csv, html, io, json, os, re, shutil
os.chdir(Path(__file__).resolve().parent)
e=html.escape
read=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))
STORE='https://litbuycn.com/'
CATS=['Shoes','Hoodies/Sweaters','T-Shirts','Jackets','Pants/Shorts','Headwear','Sets','underwear/underpants','Jersey','Accessories']
URLS=[STORE+'category-911-Shoes.html']+[STORE+'search-'+str(i)+'/name/Shoes.html' for i in range(912,921)]
LAYOUTS=['press','arch','ticket','circuit','vista','folio','signal','orbit','window','ribbon','dispatch']
MODES=['desk','studio','journal','board','file','ledger']
# ink for dark panels, foreground, highlight, paper, contrast accent
TONES=[
'132aab 101637 e1ff46 f8f7f2 fc877e','442477 21143d 8fffea fbf7ef ff94bb','842530 36191f ffdb65 fff8ed 97ebda',
'064a43 0f2e2d ffed95 f3f9f3 87f8cd','3b205c 28143b fda1e5 fff4fa ffe889','102a40 112338 7ff6f4 f1f8fb ff936e',
'ab3115 412219 fff293 fffaf4 7bf8df','741448 401830 ffc054 fff7ea ccc1ff','162145 142141 c6ff76 f3f5ff 83cfff',
'274320 1a3215 e4fc83 f5f6e9 ffbd77','004f75 043656 f7fa8e f4f9fc ffd1f1','6519aa 2d1652 abff63 f7f3ff fdbcfa',
'1b355c 10254a ffd0dd fef6ee b5efff','282736 272537 ffad5f f3f0ea eaeb77','003cd1 142460 9effef f1f3fe ffb0db',
'2b1165 221440 ffde58 fcf6fa d8c0ff','014e4b 083932 f5ff76 fffcec f6b7ff','952230 41121e 9dfee1 fcf7f5 f2a9d2']
paths={
 'bag':'M4 7h16l1 14H3L4 7Zm5 1V6a3 3 0 1 1 6 0v2','arrow':'M4 12h16m-7-7 7 7-7 7','up':'M5 19 19 5M6 5h13v13',
 'down':'m6 9 6 6 6-6','next':'m9 6 6 6-6 6','back':'M20 12H4m7-7-7 7 7 7',
 'grid':'M3 3h7v7H3zm11 0h7v7h-7zM3 14h7v7H3zm11 0h7v7h-7z','book':'M12 6C8 3 5 3 2 4v15c3-1 6-1 10 2 4-3 7-3 10-2V4c-3-1-6-1-10 2v15',
 'sheet':'M3 3h18v18H3zM3 9h18M3 15h18M9 9v12M15 9v12','qc':'M3 9V4h5m8 0h5v5m0 6v5h-5m-8 0H3v-5m4-3 3 3 7-7',
 'menu':'M3 6h18M3 12h18M3 18h18','close':'M5 5l14 14M19 5 5 19','home':'m2 11 10-9 10 9M5 9v12h14V9M10 21v-7h4v7',
 'save':'M12 2v13m-5-5 5 5 5-5M3 16v5h18v-5','plus':'M12 4v16M4 12h16',
 'reset':'M4 10a8 8 0 1 1 1.4 7M4 4v6h6','copy':'M8 8h13v13H8zm-5 7V3h12'}
def icon(key):return f'<svg class="i" viewBox="0 0 24 24" aria-hidden="true"><path d="{paths[key]}"/></svg>'
def ext(url,label,cls=''):
    assert url.startswith('https://')
    return f'<a href="{e(url)}" target="_blank" rel="noopener nofollow" class="{cls}">{label}</a>'
def catlist(pictures=False):
    links=[]
    for j,(name,url) in enumerate(zip(CATS,URLS)):
        pic=f'<i style="background-position:{j%5*25}% {j//5*100}%"></i>' if pictures else ''
        links.append(ext(url,pic+'<span>'+name+icon('up')+'</span>','product' if pictures else 'option'))
    return ''.join(links)
def shop():
    return f'''<section id="categories" class="categories zone"><div class="cap"><h2>Browse categories</h2><span class="eyebrow">Litbuy CN {icon("up")}</span></div>
<div class="products">{catlist(True)}</div>
<div class="outbound"><p>Explore the external Litbuy CN catalogue.</p><div class="actions">{ext(STORE,icon("bag")+"buy spreadsheet"+icon("up"),"action solid")}{ext(STORE,icon("sheet")+"View spreadsheet"+icon("up"),"action border")}</div></div></section>'''
def result(op,row):
    a,b,c=map(lambda n:Decimal(str(n)),row)
    v={'order':lambda:a*b+c,'left':lambda:a-b-c,'unit':lambda:(a+b)/c,'sum':lambda:a+b+c,'delta':lambda:(a-b)*c,'volume':lambda:a*b*c/1000,'gap':lambda:a+b-c,'percent':lambda:(a+b)*(1+c/100)}[op]()
    return f'{v:.3f}'.rstrip('0').rstrip('.')
def logo(s,root):
    return f'<a class="brand" href="{root}"><span class="logo">{icon(s.kind)}</span>{s.name}<small>{"QC" if s.q else "2027"}</small></a>'
def nav(s,root):
    items=[('Home',root,'home'),(s.toolname,root+'#tool',s.kind),('Articles',root+'#articles','book'),('Sources',root+'#sources','grid')]
    links=[f'<a href="{u}">{label}</a>' for label,u,_ in items]
    dock=''.join(f'<a href="{u}">{icon(i)}{t}</a>' for t,u,i in (items[0],items[1]))+f'<button data-panel="categories" aria-haspopup="dialog">{icon("bag")}Categories</button><a href="{root}#articles">{icon("book")}Articles</a><button data-panel="menu" aria-haspopup="dialog">{icon("menu")}Menu</button>'
    return f'''<a class="skip" href="#main">Skip to content</a>
<header><div class="wrap bar">{logo(s,root)}<nav aria-label="Site">{''.join(links[:3])}
<details id="menu"><summary>Categories {icon('down')}</summary><div class="dropdown">{catlist()}</div></details></nav>
<a class="shortcut" href="{root}#sources">{icon('book')} Sources</a></div></header>
<nav class="dock" aria-label="Mobile">{dock}</nav>
<dialog id="drawer" aria-labelledby="drawtitle"><div class="grab"></div><div class="cap"><b id="drawtitle">Menu</b><button data-dismiss aria-label="Close">{icon('close')}</button></div><div id="catmenu">{catlist()}</div><div id="pagelinks">{''.join(links)}<a href="{root}#categories">All categories</a></div></dialog>'''
def footer(s,root):
    return f'''<footer><div class="wrap"><div>{logo(s,root)}<p>Independent editorial project. No affiliation with {s.name}. External shopping links open Litbuy CN.</p></div>
<nav>{' '.join(f'<a href="{root}{p}">{t}</a>' for t,p in [('Home',''),('Articles','#articles'),('Sitemap','sitemap.xml')])}<a href="#main">Back to top ↑</a></nav></div></footer>'''
def cover(s):
    q=s.q
    number=f'{s.num+1:02}'
    title=f'<h1>{s.name} <em>{"QC" if q else "Spreadsheet"}</em>{" <strong>2027</strong>" if not q else ""}</h1>'
    tags=['Photo review','Warehouse inspection','Quality control','Inspection notes','QC field guide','Photo checklist'] if q else ['Planning edition','Order planning','Cost worksheet','Scenario planner','Planning workbook','Shopping worksheet']
    tag=tags[s.m] if q or s.m!=2 else 'Editable worksheet'
    head=f'<div class="eyebrow hero-tag">{icon(s.kind)} {tag}</div>'
    desc=f'<p class="intro">{e(s.d["intro"])}</p>'
    actions=f'<div class="actions"><a class="action bright" href="#tool">{icon(s.kind)}{"Start review" if q else "Use spreadsheet"}{icon("down")}</a><a class="second" href="#articles">Read guides {icon("arrow")}</a></div>'
    main=f'<div class="lead">{head}{title}{desc}{actions}</div>'
    badge='<span class="badge" aria-hidden="true">'+('QC' if q else '27')+'</span>'
    picture='<div class="art" role="img" aria-label="Travel artwork of '+e(s.place)+'"></div>'
    place=f'<span class="location">{s.place}</span>'
    top=f'<div class="caption"><span>Independent edition</span><span>N° {number}</span></div>'
    topic='<b class="hero-topic">'+e(s.d['topic'])+'</b>'
    bits=f'<div class="sidenote"><span class="eyebrow">In this edition</span>{topic}<a href="#articles">3 articles {icon("arrow")}</a></div>'
    if s.h==0:inner=main+f'<div class="print">{picture}{badge}<i></i></div>'
    elif s.h==1:inner=f'<figure>{picture}<figcaption>{place}</figcaption></figure>'+main
    elif s.h==2:inner=f'<div class="stub">{number}<i></i></div>'+main+f'<div class="postmark">{picture}{place}</div>'
    elif s.h==3:inner=f'<div class="screen">{head}{title}{desc}{actions}</div><div class="monitor"><div class="monitorbar"><i></i><i></i><i></i>{place}</div>{picture}</div>'
    elif s.h==4:inner=picture+'<div class="shade"></div>'+main+place
    elif s.h==5:inner=f'<div class="folio-title">{head}{title}</div>{picture}<div class="deck">{desc}{actions}</div>'
    elif s.h==6:inner=f'<div class="flag">{picture}{place}</div>'+main+f'<div class="sticker">{badge}</div>'
    elif s.h==7:inner=main+f'<div class="planet">{picture}<div class="ring"></div>{badge}</div>'
    elif s.h==8:inner=f'<div class="framed">{top}{picture}</div>'+main
    elif s.h==9:inner=f'<div class="ribbon-art">{picture}{badge}</div><div class="loud">{head}{title}</div><div class="deck">{desc}{actions}</div>'
    else:inner=main+picture+bits
    return f'<section class="hero {LAYOUTS[s.h]}"><div class="wrap cover">{inner}</div></section>'

def sources(s):
    refs=''.join(ext(url,e(label)+icon('up'),'ref') for label,url in s.p['sources'])
    return f'<section id="sources" class="sources"><div class="eyebrow">{icon("book")} Platform sources</div><h2>What {s.name} says</h2><p>{e(s.p["fact"])}</p><div class="refs">{refs}</div></section>'
def opinion(s):
    return f'<aside class="opinion"><div class="eyebrow">Our take on {s.name}</div><p>{e(s.d["insight"])}</p></aside>'
def worksheet(s):
    d=s.d
    fields=['Scenario',*d['fields'],d['result']]
    rows=[[label,*nums,result(d['op'],nums)] for label,*nums in d['rows']]
    buff=io.StringIO()
    csv.writer(buff).writerows([fields,*rows])
    (s.path/'example.csv').write_bytes(('\ufeff'+buff.getvalue()).encode())
    tr=''.join('<tr>'+''.join('<td>'+e(str(x))+'</td>' for x in row)+'</tr>' for row in rows)
    th=''.join('<th scope="col">'+e(x)+'</th>' for x in fields)
    table=f'<div class="scroll" tabindex="0" role="region" aria-label="Worksheet"><table id="table" data-op="{d["op"]}"><thead><tr>{th}</tr></thead><tbody>{tr}</tbody></table></div>'
    hint=f'<p class="hint">{e(d["hint"])}</p>'
    note='<p class="fine">2027 planning example. Replace the illustrative numbers with current quotes. CSV includes your calculated results.</p>'
    return hint+table+note
def inspection(s):
    checks=''.join(f'<label class="check"><input type="checkbox"><span><b>{e(t)}</b><span>{e(txt)}</span></span></label>' for t,txt in s.d['checks'])
    review=f'''<div class="review"><div class="meter"><progress id="progress" max="5" value="0"></progress><span id="progressLabel">0 of 5 reviewed</span></div><div class="checks">{checks}</div></div>'''
    request=f'''<div class="ask"><label for="request">Photo request</label><textarea id="request" rows="5" maxlength="2000">{e(s.d["request"])}</textarea><button class="minor" id="copy">{icon("copy")} Copy request</button>
<label for="note">Review notes</label><textarea id="note" rows="3" maxlength="5000" placeholder="What still needs a closer look?"></textarea></div>'''
    tip='<p class="fine">Check each item after review. Record unresolved issues in your notes. These checks cannot establish authenticity.</p>'
    return f'<div class="reviewpane">{review}{request}</div>{tip}'
def work(s):
    title=f'<div class="tooltitle"><div class="eyebrow">{icon(s.kind)} {"Inspection checklist" if s.q else "Live worksheet"}</div><h2>{e(s.d["topic"])}</h2></div>'
    add='' if s.q else f'<button class="minor" id="add">{icon("plus")}Add row</button>'
    download='<a class="action solid" href="'+('data:text/plain;charset=utf-8,QC' if s.q else './example.csv')+'" id="export" download>'+icon("save")+('Download report' if s.q else 'Download CSV')+'</a>'
    buttons=f'<div class="tools">{add}<button class="minor" id="reset">{icon("reset")}Reset</button>{download}</div>'
    status='<span id="status" role="status">Edits stay in this browser.</span>'
    body=inspection(s) if s.q else worksheet(s)
    value='0 / 5' if s.q else result(s.d['op'],s.d['rows'][0][1:])
    metric='<div class="metric"><span class="eyebrow">'+('Checks reviewed' if s.q else 'First row · '+e(s.d['result']))+'</span><strong id="liveValue">'+value+'</strong></div>'
    reset='<dialog id="restart" aria-labelledby="confirmtitle"><h3 id="confirmtitle">Reset this '+('review' if s.q else 'worksheet')+'?</h3><p>This will clear your changes on this device.</p><form method="dialog" class="tools"><button value="no" class="minor">Cancel</button><button class="action solid" value="yes">Reset</button></form></dialog>'
    if s.m==0:inner=f'<div class="cap">{title}{buttons}</div>{body}{status}'
    elif s.m==1:inner=f'<div class="toolrail">{title}{metric}{buttons}</div><div class="workspace">{body}{status}</div>'
    elif s.m==2:inner=f'<div class="cap">{title}{metric}</div>{body}<div class="base">{buttons}{status}</div>'
    elif s.m==3:inner=f'{title}<div class="workframe"><div class="base">{buttons}{status}</div>{body}</div>'
    elif s.m==4:inner=f'<div class="folder">{title}{buttons}</div><div class="paper">{body}{status}</div>'
    else:inner=f'<div class="cap">{title}{buttons}</div><div class="twocol"><div class="workspace">{body}</div><div>{metric}{status}</div></div>'
    return f'<section class="tool zone" id="tool" data-key="{s.slug}">{inner}{reset}</section>'
def articles(s,root='./',skip=None):
    pages=[]
    for j,a in enumerate(s.d['articles']):
        if a is skip:continue
        t=f'<div class="teaser"><h3>{e(a["title"])}</h3><p>{e(a["summary"])}</p></div>'
        n=f'<span class="num">0{j+1}</span>'
        l=f'<span class="more">Read article {icon("arrow")}</span>'
        if s.m==1:t=n+t+icon('next')
        elif s.m==2:t=f'<div class="minihead">{n}<span>Field note</span></div>'+t+l
        elif s.m==3:t=f'<div class="minihead">{n}{icon("up")}</div>'+t
        elif s.m==4:t=n+'<div>'+t+l+'</div>'
        elif s.m==5:t=f'<div class="minihead">{icon("book")} Note {j+1}</div>'+t+l
        else:t=n+t+l
        pages.append(f'<a class="storylink" href="{root}{a["slug"]}/">{t}</a>')
    heading='Read next' if skip else ('QC field notes' if s.q else 'Planning guides')
    return f'<section class="zone reading" id="articles"><div class="cap"><h2>{heading}</h2><span class="eyebrow">{len(pages)} articles</span></div><div class="cards">' +''.join(pages)+'</div></section>'
def home(s):
    op,refs,app,art=opinion(s),sources(s),work(s),articles(s)
    if s.m==0:body=app+'<div class="duo">'+op+refs+'</div>'+art
    elif s.m==1:body=app+op+'<div class="feature">'+art+refs+'</div>'
    elif s.m==2:body=op+app+art+refs
    elif s.m==3:body=app+art+'<div class="duo">'+refs+op+'</div>'
    elif s.m==4:body=app+'<div class="feature">'+art+'<div>'+op+refs+'</div></div>'
    else:body=app+'<div class="duo">'+op+refs+'</div>'+art
    return cover(s)+'<div class="wrap content">'+body+shop()+'</div>'
def story(s,a):
    parts=''.join(f'<section><h2>{e(t)}</h2><p>{e(b)}</p></section>' for t,b in a['parts'])
    link=f'<a class="return" href="../">{icon("back")} Back to {s.key}</a>'
    side='<aside class="aside"><a class="action solid" href="../#tool">Open '+s.toolname.lower()+icon("arrow")+'</a>'+sources(s)+'</aside>'
    return f'''<div class="wrap featurepage"><div class="crumb">{link}</div><div class="story"><article>
    <div class="storytitle"><div class="eyebrow">{icon(s.kind)} {s.key}</div><h1>{e(a["title"])}</h1><p class="summary">{e(a["summary"])}</p></div>
    {parts}{link}</article>{side}</div>{articles(s,'../',a)}</div>'''
def page(s,a=None):
    root='../' if a else './'
    slug=a['slug']+'/' if a else ''
    dest=s.path/slug
    dest.mkdir(exist_ok=True)
    url=s.base+slug
    title=(a['title']+' | '+s.key) if a else (s.key+' | '+s.d['topic'])
    desc=a['summary'] if a else (s.key+' — '+s.d['intro'])
    image=s.base+'assets/cover.webp'
    site={'@type':'WebSite','@id':s.base+'#website','url':s.base,'name':s.key,'inLanguage':'en'}
    obj={'@type':'Article' if a else 'WebPage','url':url,'name':title,'description':desc,'inLanguage':'en','isPartOf':{'@id':site['@id']},'image':image}
    graph=[site,obj]
    if a:
        obj.update(headline=a['title'])
        graph.append({'@type':'BreadcrumbList','itemListElement':[{'@type':'ListItem','position':1,'name':s.key,'item':s.base},{'@type':'ListItem','position':2,'name':a['title'],'item':url}]})
    else:graph.append({'@type':'ItemList','itemListElement':[{'@type':'ListItem','position':j+1,'url':s.base+v['slug']+'/','name':v['title']} for j,v in enumerate(s.d['articles'])]})
    schema=json.dumps({'@context':'https://schema.org','@graph':graph},ensure_ascii=False).replace('<','\\u003c')
    preload='' if a else '<link rel="preload" fetchpriority="high" as="image" href="./assets/cover.webp">'
    htmltext=f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{e(title)}</title><meta name="description" content="{e(desc)}">
<link rel="canonical" href="{url}"><meta name="robots" content="index,follow,max-image-preview:large"><meta name="theme-color" content="#121319">
<meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}"><meta property="og:url" content="{url}">
<meta property="og:type" content="{'article' if a else 'website'}"><meta property="og:site_name" content="{s.key}"><meta property="og:image" content="{image}"><meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="{root}assets/icon.svg" type="image/svg+xml">{preload}<link rel="stylesheet" href="{root}assets/style.css"><script src="{root}assets/client.js" defer></script>
<script type="application/ld+json">{schema}</script></head>
<body class="{s.kind} {MODES[s.m]} look{s.h} {s.font}">{nav(s,root)}<main id="main">{story(s,a) if a else home(s)}</main>{footer(s,root)}</body></html>'''
    (dest/'index.html').write_text(htmltext,encoding='utf-8')
    return url


PLACES=[
'Golden Gate|Arc de Triomphe|Flatiron|Sagrada Família|Colosseum|Tower Bridge|Milan Cathedral|Cloud Gate|Florence|Nyhavn|Parthenon',
'Brooklyn Bridge|Amsterdam|Lisbon|Westminster|Athens|Matterhorn|Rialto Bridge|Brandenburg Gate|Grand Canyon|Denver|Mont Saint-Michel',
'Eiffel Tower|London|Manhattan|Toronto|Venice|Prague|Miami Beach|Brussels|Cologne|Maine|Las Vegas',
'Pisa|Louvre|Seattle|Barcelona|San Francisco|New York|Netherlands|London Eye|Santorini|Toronto|Monument Valley',
'Miami Beach|London|Norway|Seattle|Montmartre|Lisbon|San Francisco|Yosemite|Budapest|Edinburgh|Rotterdam',
'Paris|Naples|London|New York|Barcelona|Cinque Terre|Golden Gate|Bavaria|Reykjavík|Amsterdam|Dublin']
class Edition:
    def __init__(self,p,kind,i,owner=''):
        self.name=p['name']
        self.kind,self.p,self.d,self.num=kind,p,p[kind],i
        self.q=kind=='qc'
        self.key=self.name+(' QC' if self.q else ' Spreadsheet 2027')
        self.slug=self.key.lower().replace(' ','-')
        self.host=(owner or self.slug)+'.github.io'
        self.base='https://'+self.host+'/'
        self.toolname='Checklist' if self.q else 'Worksheet'
        self.path=Path('publish') if owner else Path('dist/sites')/self.host
        self.h=i*7%11
        self.m=(i//11+3*(i%11)+self.h)%6
        self.art=f'{i%6}-{i//6}.webp'
        self.place=PLACES[i%6].split('|')[i//6]
        self.font=['grotesk','classic','narrow','grotesk','narrow','classic'][(self.h+self.m+i%3)%6]
        if self.h in (0,2,6,9):self.font='narrow'
        if self.h in (1,5):self.font='classic'
        if self.h in (3,7):self.font='grotesk'
        self.colors=TONES[(i*5+i//11)%len(TONES)].split()
    def render(self,media):
        assets=self.path/'assets'
        assets.mkdir(parents=True,exist_ok=True)
        self.path.joinpath('.nojekyll').touch()
        for name,raw in media.items():
            if name==self.art:(assets/'cover.webp').write_bytes(raw)
            elif name in ['body.woff','strong.woff','display.woff','fonts.txt','wardrobe.webp']:(assets/name).write_bytes(raw)
        shutil.copy('client.js',assets)
        colors=':root{'+''.join('--'+k+':#'+v+';' for k,v in zip(('tone','ink','hi','paper','pop'),self.colors))+'}'
        (assets/'style.css').write_text(colors+'\n'+Path('style.css').read_text())
        (assets/'icon.svg').write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32"><rect width="32" height="32" rx="8" fill="#{self.colors[0]}"/><path fill="none" stroke="#{self.colors[2]}" stroke-width="2.4" d="{paths[self.kind]}" transform="translate(4 4)"/></svg>')
        urls=[page(self),*(page(self,a) for a in self.d['articles'])]
        xml='<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'+''.join(f'<url><loc>{u}</loc></url>\n' for u in urls)+'</urlset>\n'
        (self.path/'sitemap.xml').write_text(xml)
        (self.path/'robots.txt').write_text('User-agent: *\nAllow: /\nSitemap: '+self.base+'sitemap.xml\n')
        (self.path/'404.html').write_text(f'<!doctype html><html lang="en"><meta charset="utf-8"><meta name="robots" content="noindex"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Page missing | {self.key}</title><link rel="stylesheet" href="/assets/style.css"><main class="wrap zone"><h1>Page not found</h1><a class="action solid" href="/">Back to {self.key}</a></main></html>')
        return {'keyword':self.key,'type':self.kind,'topic':self.d['topic'],'host':self.host,'art':self.place,'layout':LAYOUTS[self.h]+' / '+MODES[self.m],'color':'#'+self.colors[0]}
def catalog(metadata):
    out=Path('dist')
    out.joinpath('manifest.json').write_text(json.dumps(metadata,ensure_ascii=False,indent=2))
    cards=[]
    for p in metadata:
        url='sites/'+p['host']+'/'
        cards.append(f'''<a class="{p["type"]}" href="{url}index.html" style="--t:{p['color']}"><img src="{url}assets/cover.webp" width="410" height="303" loading="lazy" alt=""><div><small>{e(p["art"])} · {p["layout"]}</small><h2>{e(p["keyword"])} ↗</h2><p>{e(p["topic"])}</p></div></a>''')
    out.joinpath('index.html').write_text('''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="robots" content="noindex"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Independent editions · Preview</title><style>
    *{box-sizing:border-box}body{margin:32px auto;background:#f4f3ed;width:min(94%,1300px);color:#111420;font:16px system-ui}
    header{display:flex;flex-wrap:wrap;align-items:center;gap:12px;background:#17172a;color:white;padding:25px;border-radius:18px;margin-bottom:20px}h1{margin:0 auto 0 0;font-size:clamp(22px,3vw,36px);letter-spacing:-.045em}header b{color:#d3fa5a}
    input,select{font:inherit;border:1px solid #eee;padding:12px;border-radius:10px;max-width:100%}main{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,284px),1fr));gap:18px}a{display:block;overflow:hidden;background:white;text-decoration:none;color:inherit;border-radius:14px;border-bottom:5px solid var(--t)}a:hover{box-shadow:0 8px 26px #1113}a[hidden]{display:none}a div{padding:16px}img{display:block;width:100%;height:182px;object-fit:cover}h2{font-size:21px;line-height:1.16;margin:6px 0;letter-spacing:-.04em}p{margin:0 0 18px}a p{margin:0;font-size:14px;color:#5c5c67}small{font-weight:700;color:var(--t);text-transform:uppercase;font-size:10px;letter-spacing:.1em}</style></head>
    <body><header><h1>Independent editions <b id="count">66</b></h1><input type="search" id="search" placeholder="Search platforms or topics" aria-label="Search platforms or topics"><select id="filter" aria-label="Edition"><option value="">All editions</option><option value="sheet">Spreadsheet 2027</option><option value="qc">QC</option></select></header><p>Local previews only. The folder names are proposed hosts. Select an edition to open its home page.</p><main>'''+''.join(cards)+'''</main><script>
    const search=document.getElementById('search'),filter=document.getElementById('filter');function find(){let n=0;document.querySelectorAll('main a').forEach(a=>{a.hidden=Boolean(filter.value&&a.className!==filter.value)||!a.textContent.toLowerCase().includes(search.value.toLowerCase().trim());if(!a.hidden)n++});document.getElementById('count').textContent=n}search.oninput=filter.onchange=find;window.onpageshow=find</script></body></html>''')
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--owner',default='')
    parser.add_argument('--site',default='')
    args=parser.parse_args()
    if bool(args.owner)!=bool(args.site) or (args.owner and (len(args.owner)>39 or not re.fullmatch('[a-zA-Z0-9]+(?:-[a-zA-Z0-9]+)*',args.owner))):parser.error('Supply --site and --owner together, with a valid GitHub owner name.')
    data=[r for f in sorted(Path('.').glob('editorial-*.json')) for r in read(f)]
    assert len(data)==33 and len({p['name'].lower() for p in data})==33
    media={k:base64.b64decode(''.join(v),validate=True) for f in sorted(Path('.').glob('media-*.json')) for k,v in read(f).items()}
    sites=[Edition(r,key,2*i+j,args.owner.lower()) for i,r in enumerate(data) for j,key in enumerate(('sheet','qc'))]
    if args.site:
        selected=[s for s in sites if s.slug==args.site]
        if len(selected)!=1:parser.error('Unknown site ID.')
        if Path('publish').exists():parser.error('Use a fresh output directory. publish/ exists.')
        selected[0].render(media)
        print('Prepared',args.site,'for',selected[0].base)
    else:
        catalog([s.render(media) for s in sites])
        print('Built',len(sites),'editions in dist/sites')
if __name__=='__main__':main()
