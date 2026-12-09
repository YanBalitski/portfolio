import glob, os, json, html, shutil
# Everything editable lives in content/ (site.json + projects/*.json) and is changed through the /admin panel (Decap CMS).
IMG = {os.path.splitext(os.path.basename(p))[0]: p for p in glob.glob('img/*')}
def esc(t): return html.escape(str(t or ''), quote=False)
def attr(t): return html.escape(str(t or ''), quote=True)
def src_of(name):  # a path from the CMS ("/img/uploads/x.webp") or a bare file name in img/
    if not name: return None
    if '/' in name: return name.lstrip('/')
    return IMG.get(name)
def slot(name, cls, alt, bg=None):
    style = f' style="background:{bg}"' if bg else ''
    src = src_of(name)
    if src:
        return f'<div class="{cls}"{style}><img src="{attr(src)}" alt="{attr(alt)}" loading="lazy"></div>'
    if cls == 'cover':  # no cover yet: plain tile in the Figma background colour
        return f'<div class="{cls} empty"{style}></div>'
    return f'<div class="{cls} empty"{style}><span>{esc(name)}</span></div>'
def media(item, cls, alt):  # one gallery / photo block: video, image, or an empty placeholder
    item = item or {}
    if item.get('video'):
        poster = f' poster="{attr(src_of(item["image"]))}"' if src_of(item.get('image')) else ''
        return f'<div class="{cls}"><video src="{attr(src_of(item["video"]))}"{poster} autoplay muted loop playsinline preload="metadata"></video></div>'
    if src_of(item.get('image')): return slot(item['image'], cls, alt)
    return f'<div class="{cls} blank"></div>'
def home(cls):  # the photo leads to the home page (sidebar, top bar and open menu)
    html = slot(SITE['portrait'],cls+' home-link',SITE['name'])
    return '<a href="#home" aria-label="Home" ' + html[len('<div '):-len('</div>')] + '</a>'
def link(cls,label,url):
    t = '' if url.startswith('mailto:') else ' rel="noopener noreferrer"'
    return f'<a class="tag {cls}" href="{url}" target="_blank"{t}>{label}</a>'
# ---- Content: content/site.json and content/projects/<key>.json (edited in /admin). ----
SITE = json.load(open('content/site.json', encoding='utf-8'))
ENTRIES = []
for f in glob.glob('content/projects/*.json'):
    d = json.load(open(f, encoding='utf-8')); d['key'] = os.path.splitext(os.path.basename(f))[0]; ENTRIES.append(d)
ENTRIES.sort(key=lambda d: (d.get('order', 999), d['key']))  # = order of the cards on the home page
# Projects with "page" switched on get a case page; the others stay plain cards. Every page is rendered by project(), so template changes apply to all.
PROJECTS = {}
for d in ENTRIES:
    if not d.get('page'): continue
    PROJECTS[d['key']] = {'title': d['title'], 'where': [x for x in (d.get('studio'), d.get('year')) if x], 'what': d.get('what', ''),
        'about': d.get('about') or [], 'scope': d.get('scope') or [], 'role': d.get('role') or [],
        'links': [(l['label'], l['url']) for l in (d.get('links') or [])], 'outcome': d.get('outcome') or [], 'gallery': d.get('gallery') or []}
COVER = {d['key']: d.get('cover', '') for d in ENTRIES}
def row(label,body):
    return f'<div class="row"><h3>{label}</h3><div>{body}</div></div>'
def info(title,rows):  # static left column, shared by case pages and About
    return f'<div class="info"><a class="back" href="#home">Back</a><h2>{title}</h2><div class="rows">{rows}</div></div>'
def other_projects(key):  # end of every case (Figma 279:630): two more cases under the gallery
    keys = [w[0] for w in works if w[0] in PROJECTS]; i = keys.index(key)  # home page order
    # the pair set in PROJECTS ('other'), otherwise the next two cases in order, wrapping round
    pair = PROJECTS[key].get('other') or [keys[(i+n)%len(keys)] for n in (1,2)]
    return ('<section class="more"><h2 class="more-title">Other projects</h2><div class="more-list">'
            + ''.join(card(w) for k in pair for w in works if w[0]==k) + '</div></section>')
def project(key,p):
    paras = lambda items: ''.join(f'<p>{esc(t)}</p>' for t in items)
    rows = ''
    if p.get('where'): rows += row('Where &amp; When','<p>'+' · '.join(esc(x) for x in p['where'])+'</p>')
    if p.get('what'): rows += row('What',f'<p>{esc(p["what"])}</p>')
    if p.get('about'): rows += row('About Project',paras(p['about']))
    if p.get('scope'): rows += row('Scope','<p>'+'<br>'.join(esc(x) for x in p['scope'])+'</p>')
    role = p.get('role') or (['The Playmaker'] if p.get('what')=='Design Concept' else None)  # every concept
    if role: rows += row('My Role',paras(role))  # between Scope and Links, same text container as About Project
    if p.get('links'): rows += row('Links',''.join(f'<a href="{attr(u)}" target="_blank" rel="noopener noreferrer">{esc(n)}</a>' for n,u in p['links']))
    if p.get('outcome'): rows += row('Outcome',paras(p['outcome']))
    items = p.get('gallery') or [{'layout': l} for l in (['wide']*4 if p['what']=='Design Concept' else ['wide','square','square','wide','square','square','wide','square','square','wide'])]
    shots = ''; i = 0
    while i < len(items):
        it = items[i]
        if it.get('layout') == 'square':  # squares sit side by side in pairs
            nxt = items[i+1] if i+1 < len(items) and items[i+1].get('layout') == 'square' else None
            shots += '<div class="pair">' + media(it,'square',p['title']) + (media(nxt,'square',p['title']) if nxt else '') + '</div>'; i += 2 if nxt else 1
        else:
            shots += media(it,'wide',p['title']); i += 1
    return f'''<div class="project view" data-view="{key}" hidden>
{info(esc(p['title']),rows)}
<div class="gallery">{shots}{other_projects(key)}</div>
</div>
'''
# ---- About page (Figma 343:4792): title column, centred text box in the middle, one photo column on the right. ----
def about():
    photos = SITE['about'].get('photos') or []
    col = ''.join(media(ph, 'photo tall' if ph.get('size')=='tall' else 'photo', "Yan Balitski") for ph in photos)
    text = ''.join(f'<section><h3>{esc(x["title"])}</h3><p>{esc(x["text"])}</p></section>' for x in SITE['about']['sections'])
    return f'''<div class="project about view" data-view="about" hidden>
{info('About me','')}
<div class="about-mid">{slot(SITE.get("about_signature") or "/img/signature-large.svg","sig-big","")}<div class="about-box">{text}<i></i><i></i><i></i><i></i></div></div>
<div class="photos"><div class="column">{col}</div></div>
</div>
'''
# order = row by row on the home page (set by Yan). Covers: img/<key>.webp, all on the same grey
COVER_BG = '#e2e4e4'
CONCEPT = ['Creating an idea','SaaS Design','Animation']  # case page Scope
CARD_CONCEPT = ['SaaS Design','Animation']  # home cards (Figma 286:502)
BRAND = ['Discovery','Logo','Key of visual','Tone of voice']
works = [(d['key'], d['title'], d.get('what',''), d.get('services') or []) for d in ENTRIES]  # home order
def card(work):  # home grid and "Other projects"
    key,title,kind,services = work
    s = f'<p class="services">{"<br>".join(esc(x) for x in services)}</p>' if services else ''
    tag, href = ('a', f' href="#{key}"') if key in PROJECTS else ('article','')
    return f'<{tag} class="card"{href}>{slot(COVER.get(key) or key,"cover",title,COVER_BG)}<div><h2>{esc(title)}</h2><p class="kind">{esc(kind)}</p></div>{s}</{tag}>\n'
cards = ''.join(card(w) for w in works)
POOL = ''.join('<div data-k="' + w[0] + '">' + card(w) + '</div>' for w in works if w[0] in PROJECTS)  # cards for the random "Other projects"
jobs = ''
for j in SITE['jobs']:
    jobs += f'<li>{slot(j["logo"],"logo","")}<div><p><b>{esc(j["company"])}</b> <span>{esc(j["dates"])}</span></p><p>{esc(j["role"])}</p></div></li>'
bar_logos = ''.join(slot(j.get('bar_logo') or j['logo'],"logo",j['company']) for j in SITE['jobs'])
NAME = esc(SITE['name'])
LINKEDIN = SITE['links']['linkedin']; DRIBBBLE = SITE['links']['dribbble']; TELEGRAM = SITE['links']['telegram']
EMAIL = SITE['links']['email']; MAIL = 'mailto:' + EMAIL; CV = SITE['links']['cv']
side = f'''{home("portrait")}
<nav class="social" aria-label="Contacts">
<div>{link("","Linkedin",LINKEDIN)}{link("","Dribbble",DRIBBBLE)}</div>
<div>{link("","Telegram",TELEGRAM)}{link("","Email",MAIL)}</div>
</nav>
<p class="address" hidden>{esc(EMAIL)}</p>
<h1><a class="home-link" href="#home">{NAME}</a></h1>
<div class="bio">{"".join("<p>"+esc(t)+"</p>" for t in SITE["tagline"])}</div>
<nav class="pages" aria-label="Pages"><a class="tag home-link" href="#home">Home</a><a class="tag" href="#about">About me</a>{link("","CV",CV)}</nav>
{slot(SITE["signature"],"signature","Signature")}
<section class="work"><h3>Work experience</h3><ul>{jobs}</ul></section>
'''
page = f'''<title>{esc(SITE['title'])}</title>
<meta name="description" content="{attr(SITE['description'])}">
<meta property="og:title" content="{attr(SITE['title'])}">
<meta property="og:description" content="{attr(SITE['description'])}">
<meta property="og:type" content="website">
{'<meta property="og:image" content="'+attr(SITE['share_image'])+'">' if SITE.get('share_image') else ''}
<link rel="icon" href="favicon.ico" sizes="48x48"><link rel="apple-touch-icon" href="apple-touch-icon.png">
<link rel="icon" type="image/svg+xml" href="data:image/svg+xml,%3Csvg xmlns=%22http://www.w3.org/2000/svg%22 viewBox=%220 0 64 64%22%3E%3Crect width=%2264%22 height=%2264%22 fill=%22%23060606%22/%3E%3Cg fill=%22%23fff%22%3E%3Cpath transform=%22translate%2812.279 42.969%29 scale%280.01472 -0.01472%29%22 d=%22M601 0H905V560L1448 1490H1092L848 1026C813 959 784 897 755 818C725 896 696 958 658 1026L406 1490H49L601 560Z%22/%3E%3Cpath transform=%22translate%2832.213 42.969%29 scale%280.01472 -0.01472%29%22 d=%22M135 0H764C1100 0 1276 175 1276 411C1276 632 1118 764 950 772V787C1103 821 1218 930 1218 1107C1218 1330 1053 1490 726 1490H135ZM440 251V655H712C865 655 962 565 962 440C962 327 883 251 704 251ZM440 864V1241H687C830 1241 909 1167 909 1058C909 938 812 864 681 864Z%22/%3E%3C/g%3E%3C/svg%3E">
<meta name="viewport" content="width=device-width,initial-scale=1">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter+Tight:wght@400;500;600;700&display=swap">
<style>
/* Figma "Home": 1440 (300px sidebar), 1374 (234px sidebar), 1140 / 761 / 381 / 315 (42px top bar; 3, 2, 1, 1 columns). Single light theme. */
:root{{--bg:#fff;--ink:#060606;--muted:#6f7678;--tag:#e2e4e4;--tag-hover:#d4d6d7;--slot:#eceef0;color-scheme:light}}
*{{box-sizing:border-box;margin:0;padding:0}}
body{{background:var(--bg);color:var(--ink);font:400 12px/16px "Inter Tight",Inter,Arial,sans-serif;-webkit-font-smoothing:antialiased}}
.page{{display:grid;grid-template-columns:300px minmax(0,1fr);align-items:start}}
.page>aside{{position:sticky;top:0;height:100vh;min-height:620px}}
.topbar,.drawer,.backdrop,.close,.menu-title{{display:none}}
[hidden]{{display:none!important}}
aside>*{{position:absolute}}
.address{{right:20px;top:68px;user-select:all}}
.portrait{{left:20px;top:20px;width:112px;height:150px}}
.tag{{display:block;padding:2px 4px;background:var(--tag);color:var(--ink);font-weight:500;text-decoration:none;white-space:nowrap}}
a.tag:hover{{background:var(--tag-hover)}}
a:focus-visible{{outline:2px solid var(--ink);outline-offset:2px}}
.social{{right:20px;top:20px;display:flex;flex-direction:column;align-items:flex-end;gap:4px}}
.social div{{display:flex;gap:4px}}
.social div+div{{margin-right:0}}
h1{{left:20px;top:196px;width:260px;font-size:49px;line-height:1;font-weight:700;white-space:nowrap}}
.portrait,.thumb{{display:block}}
h1 a{{color:inherit;text-decoration:none}}
.bio{{left:20px;top:265px;width:149px;display:flex;flex-direction:column;gap:12px}}
.pages{{right:20px;top:265px;display:flex;flex-direction:column;align-items:flex-end;gap:4px}}
.signature{{left:180px;top:372px;width:101px;height:77px}}
.work{{left:20px;bottom:20px;width:260px}}
.work h3{{font-size:12px;margin-bottom:12px}}
.work ul{{list-style:none;display:flex;flex-direction:column;gap:10px}}
.work li{{display:flex;gap:10px}}
.work b{{font-weight:600;margin-right:5px}}
.work span{{font-weight:400;color:var(--muted)}}
.work li p{{white-space:nowrap}}
.work li p+p{{margin-top:4px}}
.logo{{width:44px;height:44px;flex:none}}
/* preloader + page transition: a dark curtain that slides over the page and away */
.curtain{{position:fixed;top:-8px;left:-8px;right:-8px;bottom:-8px;height:calc(100% + 16px);min-height:calc(100lvh + 16px);z-index:100;display:flex;align-items:center;justify-content:center;background:var(--ink);color:var(--bg);transform:translateY(0);pointer-events:all}}
.curtain.anim{{transition:transform .7s cubic-bezier(.76,0,.24,1)}}
.curtain.below{{transform:translateY(105%)}}
.curtain.above{{transform:translateY(-105%)}}
.curtain.idle{{visibility:hidden}}
.curtain .pct{{font-size:19px;line-height:24px;font-weight:700;font-variant-numeric:tabular-nums;transition:opacity .25s}}
.curtain.quiet .pct{{opacity:0}}
@media (prefers-reduced-motion:reduce){{.curtain.anim{{transition-duration:.01s}}}}
main{{min-width:0}}
.grid{{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:24px 2px;padding:2px 2px 24px}}
.card{{display:flex;flex-direction:column;gap:12px;color:inherit;text-decoration:none}}
.project{{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));column-gap:2px;padding-inline:2px;align-items:start}}
.info{{position:sticky;top:0;height:100vh;overflow-y:auto;padding:20px 0}}
.back{{display:inline-flex;align-items:center;gap:6px;padding:2px 4px 2px 7px;background:var(--ink);color:var(--bg);font-weight:500;text-decoration:none;vertical-align:top}}
.back::before{{content:"";width:3px;height:3px;border:solid currentColor;border-width:0 0 1px 1px;transform:rotate(45deg);margin-right:-1px}}
.info h2{{max-width:328px;font-size:19px;line-height:24px;font-weight:700;margin:16px 0 20px}}
.row{{position:relative;display:grid;grid-template-columns:min(124px,40%) minmax(0,200px);column-gap:2px;padding:7px 0 8px}}
.row{{border-top:1px solid var(--ink)}}
.row:last-child{{border-bottom:1px solid var(--ink)}}
.row h3{{font-size:12px;font-weight:600}}
.blank{{background:#dbd4c9}}
.row p+p{{margin-top:16px}}
.row .inline{{display:flex;flex-wrap:wrap;column-gap:8px}}
.row>div{{min-width:0}}
.row a{{display:table;max-width:100%;overflow-wrap:anywhere;color:var(--ink);text-decoration:underline;text-underline-position:from-font}}
.gallery{{grid-column:span 2;display:flex;flex-direction:column;gap:2px;padding:2px 0}}
.more{{border-top:1px solid var(--ink);padding-top:39px}}
.more-title{{font-size:19px;line-height:23px;font-weight:700;margin-bottom:12px}}
.more-list{{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:24px 2px}}
.wide{{aspect-ratio:757/562}}
.pair{{display:grid;grid-template-columns:1fr 1fr;gap:2px}}
.square{{aspect-ratio:377.5/378}}
.photos{{display:block;padding:2px 0}}
.project.about{{grid-template-columns:minmax(0,1fr) minmax(0,max(377px,33.333%))}}
.about .info,.about-mid,.about .photos{{grid-row:1}}
.about .info{{grid-column:1;z-index:1}}
.about-mid{{grid-column:1;position:sticky;top:0;height:100vh;display:flex;align-items:center;justify-content:center;pointer-events:none}}
.about-box{{pointer-events:auto}}
.about .photos{{grid-column:2}}
.sig-big{{position:absolute;left:50%;top:50%;transform:translate(-50%,-50%);width:100%;max-width:845px;aspect-ratio:860/748;pointer-events:none}}
.about-box{{z-index:1}}
.sig-big img{{width:100%;height:100%;object-fit:contain;display:block}}
.about-mid{{z-index:3}}
.about-box{{position:relative;width:251px;max-width:100%;background:var(--bg);border:1px solid var(--ink);padding:20px;display:flex;flex-direction:column;gap:12px}}
.about-box section{{display:flex;flex-direction:column;gap:6px}}
.about-box h3{{font-size:12px;font-weight:600}}
.about-box i{{position:absolute;width:8px;height:8px;background:var(--bg);border:1px solid var(--ink)}}
.about-box i:nth-of-type(1){{left:-5px;top:-5px}}.about-box i:nth-of-type(2){{right:-5px;top:-5px}}
.about-box i:nth-of-type(3){{left:-5px;bottom:-5px}}.about-box i:nth-of-type(4){{right:-5px;bottom:-5px}}
.about .info .rows{{display:none}}
.column{{display:flex;flex-direction:column;gap:2px}}
.photo{{aspect-ratio:377.5/287}}
.photo.tall{{aspect-ratio:377.5/576}}
.wide img,.square img,.photo img,.wide video,.square video,.photo video{{width:100%;height:100%;object-fit:cover;display:block}}
.cover{{aspect-ratio:377/280;width:100%;overflow:hidden}}
img{{display:block}}
.cover img,.portrait img{{width:100%;height:100%;object-fit:cover}}
.cover img{{transition:transform 1.4s cubic-bezier(.25,.1,.25,1)}}
@media (hover:hover){{.cover:hover img{{transform:scale(1.03)}}}}
@media (prefers-reduced-motion:reduce){{.cover img{{transition:none}}.cover:hover img{{transform:none}}}}
.logo img,.signature img{{width:100%;height:100%;object-fit:contain}}
h2{{font-size:12px;font-weight:600;margin-bottom:4px}}
.kind{{font-weight:500}}
.services{{color:var(--muted)}}
.empty{{display:flex;align-items:center;justify-content:center;background:var(--slot);color:#5d6567;font-size:11px;text-align:center;overflow:hidden}}
.empty.on-dark{{color:#fff}}
.logo.empty span,.signature.empty span{{font-size:9px;line-height:11px;word-break:break-all}}
.signature.empty{{background:none;border:1px dashed var(--muted)}}
/* 1374: compact 234px sidebar (also used inside the burger drawer) */
@media (max-width:1439px){{
  .page{{grid-template-columns:234px minmax(0,1fr)}}
  .page>aside{{min-height:520px}}
  .portrait{{width:69px;height:92px}}
  .address{{top:116px}}
  h1{{top:138px;width:194px;font-size:36.562px}}
  .bio{{top:195px;width:100px}}
  .pages{{top:195px}}
  .signature{{left:138px;top:331px;width:76px;height:58px}}
  .work{{width:194px}}
  .work b{{display:none}}
  .work li>div:last-child{{flex:1;min-width:0}}
  .work li p{{overflow:hidden;text-overflow:ellipsis}}
  .logo{{width:36px;height:36px}}
}}
/* 1140 and narrower: 42px top bar. From 740px: photo, pages, contacts; "Work experience" opens the 234px sidebar under it */
@media (max-width:1279px){{
  .page{{display:block}}
  .page>aside.side{{display:none}}
  .topbar{{display:flex;gap:2px;position:sticky;top:0;z-index:30;height:42px;padding:2px 0 0 2px;pointer-events:none}}
  .topbar .burger,.topbar .thumb,.topbar .tag,.topbar .address{{pointer-events:auto}}
  .topbar>*{{flex:none}}
  .burger{{display:none;flex-direction:column;align-items:center;justify-content:center;gap:4px;width:40px;height:40px;border:0;background:var(--ink);cursor:pointer}}
  .burger::before,.burger::after{{content:"";width:21px;height:1px;background:var(--bg)}}
  .burger[aria-expanded="true"]::before{{transform:translateY(2.5px) rotate(45deg)}}
  .burger[aria-expanded="true"]::after{{transform:translateY(-2.5px) rotate(-45deg)}}
  .burger:focus-visible{{outline:2px solid var(--muted);outline-offset:-4px}}
  .thumb{{width:40px;height:40px;overflow:hidden}}
  .thumb img{{width:100%;height:100%;object-fit:cover;object-position:top}}
  .bar-pages,.topbar>.bar-right{{display:flex;gap:2px}}
  .topbar .tag{{display:flex;align-items:center;justify-content:center;width:72px;height:40px;background:var(--tag)}}
  .topbar .tag:hover{{background:var(--tag-hover)}}
  /* Home / About / CV take all free space; contacts keep 481px and only shrink when pages are down to 86px each (761) */
  .topbar>.bar-pages{{flex:1 0 262px}}
  .topbar .bar-pages .tag{{flex:1;width:auto;min-width:0}}
  .topbar>.bar-right{{flex:0 1 481px;min-width:0}}
  .bar-right a.tag{{flex:none}}
  .topbar .bar-work{{flex:1;width:auto;min-width:0;justify-content:flex-start;gap:2px;padding:2px 2px 2px 10px;border:0;font:inherit;font-weight:500;color:var(--ink);cursor:pointer}}
  .bar-work span{{flex:1;min-width:0;margin-right:4px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}}
  .bar-work .logo{{width:36px;height:36px}}
  .topbar .address{{position:absolute;right:2px;top:44px;padding:2px 4px;background:var(--bg);border:1px solid var(--ink)}}
  .drawer{{display:block;position:fixed;left:0;top:42px;bottom:0;width:234px;overflow-y:auto;background:var(--bg);z-index:20}}
  .drawer aside{{position:relative;height:100%;min-height:520px}}
  .backdrop{{display:block;position:fixed;inset:0;background:rgba(6,6,6,.4);z-index:10}}
  .info,.about-mid{{top:42px;height:calc(100vh - 42px);height:calc(100dvh - 42px)}}
}}
/* narrow phones and 381 / 315: contacts and experience are gone, so the burger appears */
@media (max-width:739px){{
  .topbar .burger{{display:flex}}
  .back{{justify-content:center;width:84px;height:40px}}
  .topbar>.bar-right{{display:none}}
  .topbar>.bar-pages{{flex:1;min-width:0}}
  .bar-pages .tag{{flex:1;width:auto;min-width:0}}
  .topbar .address{{display:none}}
  /* open menu (Figma "menu" 279:1542, 315): dimmed page, 40px "Menu" title, 638px white panel.
     Name and contacts end 14px from the right edge, everything else 20px (as in the mockup) */
  .menu-open{{overflow:hidden}}
  .backdrop{{display:none}}
  .drawer{{top:0;right:0;width:auto;padding:2px;background:rgba(6,6,6,.6);overscroll-behavior:contain;z-index:40}}
  .menu-title{{display:flex;align-items:center;justify-content:center;height:40px;background:var(--bg);font-weight:500}}
  .drawer aside{{height:638px;min-height:0;background:var(--bg)}}
  .drawer aside::before{{content:"";position:absolute;left:0;right:0;top:0;height:1px;background:var(--ink)}}
  .drawer .portrait{{width:84px;height:112px}}
  .drawer h1{{left:auto;right:14px;top:17px;width:auto;font-size:31.096px}}
  .drawer .social{{right:14px;top:68px}}
  .drawer .social .tag{{padding:7px}}
  .drawer .address{{right:14px;top:132px}}
  .drawer .bio{{top:148px;width:162px}}
  .drawer .signature{{left:auto;right:20px;top:182px}}
  .drawer .pages{{left:20px;top:264px;align-items:stretch;gap:2px}}
  .drawer .pages .tag{{display:flex;align-items:center;justify-content:center;height:40px;background:var(--tag)}}
  .drawer .pages .tag:hover{{background:var(--tag-hover)}}
  .drawer .work{{right:20px;bottom:84px;width:auto}}
  .drawer .work b{{display:inline}}
  .drawer .logo{{width:44px;height:44px}}
  .drawer .close{{display:flex;align-items:center;justify-content:center;gap:6px;left:20px;right:20px;bottom:20px;height:40px;padding:2px 4px 2px 7px;border:0;background:var(--ink);color:var(--bg);font:inherit;font-weight:500;cursor:pointer}}
  .close:focus-visible{{outline:2px solid var(--muted);outline-offset:2px}}
}}
/* 761: two home columns. Case 761 / 381 / 315: text first, gallery under it (About shares the same component) */
@media (max-width:999px){{
  .topbar{{padding-right:2px}}
  .grid{{grid-template-columns:repeat(2,minmax(0,1fr))}}
  .project{{display:block}}
  .project.about{{display:grid}}
  .info{{position:static;height:auto;overflow:visible;padding-bottom:0}}
  /* text column: 294px at 761, 230px at 381, 170px at 315 */
  .row{{grid-template-columns:min(124px,40%) minmax(0,min(294px,calc(90.9% - 112.5px)))}}
}}
/* below 381 the title keeps a right margin: two lines at 315, as in Figma */
@media (max-width:380px){{
  .info h2{{max-width:calc(100% - 49px)}}
}}
/* About: photos go under the text only when the white space left and right of the box runs out (251px box + 10px each side + 377px photos + 6px margins) */
@media (max-width:659px){{
  .project.about{{display:block}}
  .sig-big{{width:min(100%,560px)}}
  .about .info{{position:static;height:auto}}
  .about-mid{{position:static;height:auto;display:flex;padding:20px 2px 38px;pointer-events:auto}}
}}
/* About, 660-999: the left part stays fixed, only the photos scroll */
@media (min-width:660px) and (max-width:999px){{
  .about .info{{position:sticky;height:calc(100vh - 42px);height:calc(100dvh - 42px);overflow-y:auto;padding-bottom:20px}}
}}
/* 381 and 315: one column */
@media (max-width:639px){{
  .grid,.more-list{{grid-template-columns:minmax(0,1fr)}}
}}
</style>
<div class="curtain" id="curtain" aria-hidden="true"><span class="pct" id="pct">0%</span></div>
<div class="page">
<aside class="side">
{side}</aside>
<header class="topbar">
<button class="burger" type="button" aria-label="Menu" aria-expanded="false" aria-controls="drawer"></button>
{home("thumb")}
<nav class="bar-pages" aria-label="Pages"><a class="tag home-link" href="#home">Home</a><a class="tag" href="#about">About me</a>{link("",'CV',CV)}</nav>
<div class="bar-right">{link("","Linkedin",LINKEDIN)}{link("","Dribbble",DRIBBBLE)}{link("","Telegram",TELEGRAM)}{link("","Email",MAIL)}<button class="tag bar-work" type="button" aria-controls="drawer"><span>Work experience</span>{bar_logos}</button></div>
<p class="address" hidden>{esc(EMAIL)}</p>
</header>
<div class="backdrop" hidden></div>
<div class="drawer" id="drawer" hidden><div class="menu-title">Menu</div><aside>
{side}<button class="close" type="button"><svg width="6" height="6" viewBox="0 0 6 6" aria-hidden="true"><path d="M0 0l6 6M6 0L0 6" stroke="currentColor" fill="none"/></svg>Close menu</button></aside></div>
<main>
<div class="grid view" data-view="home">
{cards}</div>
{"".join(project(k,p) for k,p in PROJECTS.items())}{about()}</main>
<template id="pool">{POOL}</template>
</div>
<script>
// mailto: can be blocked inside the claude.ai frame, so also reveal the address
document.querySelectorAll('a[href^="mailto:"]').forEach(function(a){{a.addEventListener('click',function(){{a.closest('aside,header').querySelector('.address').hidden=false}})}});
// narrow screens: the burger opens the full sidebar
var burger=document.querySelector('.burger'),drawer=document.getElementById('drawer'),backdrop=document.querySelector('.backdrop');
var closer=drawer.querySelector('.close');
function menu(open){{
  var inside=drawer.contains(document.activeElement);
  drawer.hidden=backdrop.hidden=!open;burger.setAttribute('aria-expanded',open);
  document.documentElement.classList.toggle('menu-open',open);
  if(open){{drawer.scrollTop=0;closer.focus({{preventScroll:true}})}}
  else if(inside)burger.focus({{preventScroll:true}});
}}
closer.addEventListener('click',function(){{menu(false)}});
drawer.addEventListener('click',function(e){{if(e.target===drawer)menu(false)}});
// phone and wider layouts show different menus, so close it when crossing 740px
matchMedia('(max-width:739px)').addEventListener('change',function(){{menu(false)}});
document.querySelectorAll('.burger,.bar-work').forEach(function(b){{b.addEventListener('click',function(){{menu(drawer.hidden)}})}});
backdrop.addEventListener('click',function(){{menu(false)}});
addEventListener('keydown',function(e){{if(e.key==='Escape')menu(false)}});
addEventListener('resize',function(){{if(innerWidth>=1280)menu(false)}});
drawer.querySelectorAll('.pages a,a.home-link').forEach(function(a){{a.addEventListener('click',function(){{menu(false)}})}});
// one file, several views: #home, #about and #<project>
var views=document.querySelectorAll('.view'),current='home',homeY=0;
if('scrollRestoration' in history)history.scrollRestoration='manual';
function route(){{
  var name=location.hash.slice(1);
  if(![].some.call(views,function(v){{return v.dataset.view===name}}))name='home';
  if(current==='home'&&name!=='home')homeY=scrollY;
  views.forEach(function(v){{v.hidden=v.dataset.view!==name}});
  if(name!==current)scrollTo(0,name==='home'?homeY:0);
  current=name;
  if(name!=='home'&&name!=='about')shuffleMore(name);
}}
// "Other projects": two random cases (never the open one), a new pick on every visit
function shuffleMore(name){{
  var list=document.querySelector('.view[data-view="'+name+'"] .more-list'),pool=[].slice.call(document.getElementById('pool').content.querySelectorAll('[data-k]'));
  if(!list)return;
  pool=pool.filter(function(d){{return d.dataset.k!==name}});
  for(var i=pool.length-1;i>0;i--){{var j=Math.floor(Math.random()*(i+1)),t=pool[i];pool[i]=pool[j];pool[j]=t}}
  list.innerHTML='';
  pool.slice(0,2).forEach(function(d){{list.appendChild(d.firstElementChild.cloneNode(true))}});
}}
route();
// ---- curtain: preloader (real progress of the images in view) and page-to-page transition ----
var curtain=document.getElementById('curtain'),pct=document.getElementById('pct'),busy=false,ours=false;
function setC(c,anim){{curtain.className='curtain'+(anim?' anim':'')+' '+c+' quiet'}}
function wait(ms){{return new Promise(function(r){{setTimeout(r,ms)}})}}
// while the curtain is up the page scrollbar is hidden (it would show as a grey strip on the right); the width is kept so nothing shifts
function lock(on){{var d=document.documentElement,b=document.body;if(on){{var w=innerWidth-d.clientWidth;d.style.overflow='hidden';b.style.paddingRight=w+'px'}}else{{d.style.overflow='';b.style.paddingRight=''}}}}
lock(true);
function reveal(){{setC('above',true);return wait(720).then(function(){{curtain.className='curtain below quiet idle';lock(false)}})}}
function cover(){{lock(true);curtain.className='curtain below quiet';void curtain.offsetWidth;setC('cover',true);return wait(720)}}
// if the new page still has images to load, the percentage runs in the middle of the curtain
function loadWait(){{
  return wait(60).then(function(){{
    var imgs=[].filter.call(document.images,function(i){{var r=i.getBoundingClientRect();return i.offsetParent!==null&&r.top<innerHeight*1.5}});
    var total=imgs.length,left=function(){{return imgs.filter(function(i){{return !i.complete}}).length}};
    if(!left())return;
    curtain.classList.remove('quiet');pct.textContent='0%';
    return new Promise(function(done){{
      var t0=performance.now(),shown=0;
      (function tick(now){{
        var target=(total-left())/total*100,el=now-t0;
        if(el>6000)target=100;
        shown=Math.max(0,Math.min(target,shown+Math.max(1.2,(target-shown)*.2)));
        pct.textContent=Math.floor(shown)+'%';
        if(shown>=99.9){{pct.textContent='100%';wait(200).then(done);return}}
        requestAnimationFrame(tick);
      }})(t0);
    }}).then(function(){{curtain.classList.add('quiet')}});
  }});
}}
function go(fn){{if(busy)return;busy=true;cover().then(function(){{fn();return loadWait()}}).then(reveal).then(function(){{busy=false}})}}
document.addEventListener('click',function(e){{
  var a=e.target.closest&&e.target.closest('a[href^="#"]');
  if(!a||e.metaKey||e.ctrlKey||e.shiftKey)return;
  var h=a.getAttribute('href').slice(1);
  e.preventDefault();
  if(h===current||(h==='home'&&current==='home')){{menu(false);return}}
  go(function(){{ours=true;location.hash=h;menu(false);route()}});
}});
addEventListener('hashchange',function(){{if(ours){{ours=false;return}}go(function(){{menu(false);route()}})}});
// preloader: percentage follows the images in the first screen (and fonts), never faster than ~1.1s
(function(){{
  var imgs=[].filter.call(document.images,function(i){{var r=i.getBoundingClientRect();return i.offsetParent!==null&&r.top<innerHeight*1.5}});
  var t0=performance.now(),shown=0,fontsOk=!document.fonts,done=false;
  if(document.fonts)document.fonts.ready.then(function(){{fontsOk=true}});
  function ratio(){{var n=imgs.filter(function(i){{return i.complete}}).length+(fontsOk?1:0);return n/(imgs.length+1)}}
  function tick(now){{
    var el=now-t0,target=Math.min(ratio()*100,el/1100*100);
    if(el>7000)target=100;
    shown=Math.max(0,Math.min(target,shown+Math.max(.4,(target-shown)*.15)));
    pct.textContent=Math.floor(shown)+'%';
    if(shown>=99.9&&!done){{done=true;pct.textContent='100%';wait(300).then(function(){{busy=true;return reveal()}}).then(function(){{busy=false}});return}}
    requestAnimationFrame(tick);
  }}
  requestAnimationFrame(tick);
}})();
// Home always opens the main page at the top (Back keeps the previous position)
document.querySelectorAll('.home-link').forEach(function(a){{a.addEventListener('click',function(){{homeY=0;if(current==='home')scrollTo(0,0)}})}});
</script>
'''
open('index.html','w').write(page)
# deploy folder: page + images + admin + favicons
os.makedirs('dist', exist_ok=True)
open('dist/index.html','w').write(page)
for d in ('img','admin'):
    if os.path.isdir(d): shutil.copytree(d, 'dist/'+d, dirs_exist_ok=True)
for f in glob.glob('favicon/*'): shutil.copy(f, 'dist/')
print('built', len(page), 'bytes;', len(PROJECTS), 'case pages;', len(works), 'cards')
