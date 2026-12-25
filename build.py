import re
import glob, os, json, html, shutil
# Everything editable lives in content/ (site.json + projects/*.json) and is changed through the /admin panel (Decap CMS).
IMG = {os.path.splitext(os.path.basename(p))[0]: p for p in glob.glob('img/*')}
def esc(t): return html.escape(str(t or ''), quote=False)
def attr(t): return html.escape(str(t or ''), quote=True)
def src_of(name):  # a path from the CMS ("/img/uploads/x.webp") or a bare file name in img/
    if not name: return None
    if '/' in name: return name.lstrip('/')
    return IMG.get(name)

# ---- video optimizer: runs at build time on the build machine (needs ffmpeg; skipped quietly without it) ----
# Videos uploaded through the admin are re-encoded to a light H.264 mp4 (<=1200px, no sound) and get a poster frame.
# Only files that need it are touched (not mp4 / too wide / has sound / heavy), so ready files cost nothing.
import subprocess
def _probe(f):
    try:
        o = subprocess.run(['ffprobe','-v','error','-show_entries','stream=codec_type,codec_name,width','-of','json',f],capture_output=True,text=True,timeout=60).stdout
        st = json.loads(o).get('streams', [])
        v = next((x for x in st if x.get('codec_type') == 'video'), {})
        return v.get('codec_name'), v.get('width', 0), any(x.get('codec_type') == 'audio' for x in st)
    except Exception:
        return None, 0, False
def optimize_videos():
    if not shutil.which('ffmpeg') or not shutil.which('ffprobe'):
        print('video optimizer: ffmpeg not found, skipped'); return
    vf = "scale='min(1200,iw)':-2,fps=30"
    for f in sorted(glob.glob('img/uploads/*')):
        base, ext = os.path.splitext(f)
        if ext.lower() not in ('.mp4', '.webm', '.mov', '.m4v', '.mkv'): continue
        if base.endswith('.poster'): continue
        codec, width, audio = _probe(f)
        if not codec: continue
        out = base + '.mp4'
        ok = ext.lower() == '.mp4' and codec == 'h264' and width <= 1200 and not audio and os.path.getsize(f) < 4_000_000
        if not ok:
            tmp = base + '.opt.mp4'
            r = subprocess.run(['ffmpeg','-v','error','-y','-i',f,'-an','-vf',vf,'-c:v','libx264','-preset','slow','-crf','27','-pix_fmt','yuv420p','-movflags','+faststart',tmp],stdin=subprocess.DEVNULL)
            if r.returncode == 0 and os.path.exists(tmp):
                before = os.path.getsize(f)
                if out != f and os.path.exists(out): os.remove(out)
                if out != f: os.remove(f)
                os.replace(tmp, out)
                print('video optimizer: %s %.1f MB -> %s %.1f MB' % (os.path.basename(f), before/1e6, os.path.basename(out), os.path.getsize(out)/1e6))
            elif os.path.exists(tmp): os.remove(tmp)
        poster = base + '.poster.webp'
        if os.path.exists(out) and not os.path.exists(poster):
            subprocess.run(['ffmpeg','-v','error','-y','-ss','0.1','-i',out,'-frames:v','1','-c:v','libwebp','-quality','72',poster],stdin=subprocess.DEVNULL)
optimize_videos()
def video_src(name):  # CMS may still point at a .webm/.mov that was converted to .mp4 at build time
    s = src_of(name)
    if s and not os.path.exists(s):
        alt = os.path.splitext(s)[0] + '.mp4'
        if os.path.exists(alt): return alt
    return s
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
        vsrc = video_src(item["video"])
        auto = os.path.splitext(vsrc or '')[0] + '.poster.webp'  # first frame, made next to the video
        pimg = src_of(item.get('image')) or (auto if os.path.exists(auto) else '')
        poster = f' poster="{attr(pimg)}"' if pimg else ''
        return f'<div class="{cls}"><video src="{attr(vsrc)}"{poster} autoplay muted loop playsinline preload="metadata"></video></div>'
    if src_of(item.get('image')): return slot(item['image'], cls, alt)
    return f'<div class="{cls} blank"></div>'
ICON_HOME='<svg class="ic" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M13.163 2.168l8.021 5.828c.694.504.984 1.397.719 2.212l-3.064 9.43a1.978 1.978 0 0 1-1.881 1.367h-9.916a1.978 1.978 0 0 1-1.881-1.367l-3.064-9.43a1.978 1.978 0 0 1 .719-2.212l8.021-5.828a1.978 1.978 0 0 1 2.326 0z"/></svg>'
ICON_ABOUT='<svg class="ic" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M11 17a2.5 2.5 0 0 0 2 0"/><path d="M12 3c-4.664 0-7.396 2.331-7.862 5.595a11.816 11.816 0 0 0 2 8.592a10.777 10.777 0 0 0 3.199 3.064c1.666 1 3.664 1 5.33 0a10.777 10.777 0 0 0 3.199-3.064a11.89 11.89 0 0 0 2-8.592c-.466-3.265-3.198-5.595-7.862-5.595z"/><path d="M8 11l2 2"/><path d="M16 11l-2 2"/></svg>'
ICON_CV='<svg class="ic" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M14 3v4a1 1 0 0 0 1 1h4"/><path d="M17 21h-10a2 2 0 0 1-2-2v-14a2 2 0 0 1 2-2h7l5 5v11a2 2 0 0 1-2 2z"/><path d="M9 17h6"/><path d="M9 13h6"/></svg>'
ICON_BURGER='<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" aria-hidden="true"><path d="M4 9h16M4 15h16"/></svg>'
ICON_CLOSE='<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18"/></svg>'
MONTHS = ['jan','feb','mar','apr','may','jun','jul','aug','sep','oct','nov','dec']
def duration(dates):  # "Oct 2022 - Oct 2026" -> "4 yrs 1 mo" (both end months counted, as in Figma)
    import datetime
    def p(s):
        s = s.strip().lower()
        if s in ('present','now','today'): t = datetime.date.today(); return t.year*12 + t.month - 1
        m, y = s.split(); m = m[:3]; m = 'oct' if m == 'okt' else m
        return int(y)*12 + MONTHS.index(m)
    try:
        a, z = re.split(r'\s[-\u2013\u2014]\s', dates.strip()); n = p(z) - p(a) + 1
        y, mo = divmod(n, 12)
        return ' '.join(([f'{y} yr' + ('s' if y > 1 else '')] if y else []) + ([f'{mo} mo' + ('s' if mo > 1 else '')] if mo else []))
    except Exception:
        return ''
def home(cls):  # the photo leads to the home page; the sidebar one gets a blurred copy underneath (Figma avatar)
    html = slot(SITE['portrait'],cls+' home-link',SITE['name'])
    inner = html[html.index('>')+1:-len('</div>')]
    glow = ''
    if cls == 'portrait' and '<img' in inner:
        glow = re.sub(r' (alt|loading)="[^"]*"', '', inner).replace('<img ','<img class="glow" alt="" aria-hidden="true" ',1)
    return f'<a href="#home" aria-label="Home" class="{cls} home-link">{glow}{inner}</a>'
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
    if not d.get('page') or d.get('soon'): continue  # 'soon' = coming soon: no page, not clickable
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
    role = p.get('role')  # concepts have no My Role row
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

# ---- 404 (Figma 473:7009 desktop, 473:7131 mobile): text block + the brush "404" that runs off the bottom of the screen ----
ERR_VIEW = '''<div class="err view" data-view="404" hidden>
<div class="err-text"><p class="err-kicker">Oops, error</p><h1 class="err-title">Something went wrong; you\u2019d better go to the homepage</h1><a class="err-btn home-link" href="#home">Go to the home</a></div>
<img class="err-art" src="img/404.svg" alt="404" width="1057" height="639" decoding="async">
</div>
'''
# ---- About page (Figma 343:4792): title column, centred text box in the middle, one photo column on the right. ----
def about():
    photos = SITE['about'].get('photos') or []
    col = ''.join(media(ph, 'photo tall' if ph.get('size')=='tall' else 'photo', "Yan Balitski") for ph in photos)
    text = ''.join(f'<section><h3>{esc(x["title"])}</h3><p>{esc(x["text"])}</p></section>' for x in SITE['about']['sections'])
    return f'''<div class="project about view" data-view="about" hidden>
{info('About me','')}
<div class="about-mid">{SIGBIG or slot(SITE.get("about_signature") or "/img/signature-large.svg","sig-big","")}<div class="about-box">{text}<i></i><i></i><i></i><i></i></div></div>
<div class="photos"><div class="column">{col}</div></div>
</div>
'''
# order = row by row on the home page (set by Yan). Covers: img/<key>.webp, all on the same grey
COVER_BG = '#f1f1f2'
CONCEPT = ['Creating an idea','SaaS Design','Animation']  # case page Scope
CARD_CONCEPT = ['SaaS Design','Animation']  # home cards (Figma 286:502)
BRAND = ['Discovery','Logo','Key of visual','Tone of voice']
works = [(d['key'], d['title'], d.get('what',''), d.get('services') or []) for d in ENTRIES]  # home order
SOON = {d['key'] for d in ENTRIES if d.get('soon')}
def card(work):  # home grid and "Other projects"
    key,title,kind,services = work
    s = f'<p class="services">{"<br>".join(esc(x) for x in services)}</p>' if services else ''
    tag, href = ('a', f' href="#{key}"') if key in PROJECTS else ('article','')
    cls = 'card soon' if key in SOON else 'card'
    return f'<{tag} class="{cls}"{href}>{slot(COVER.get(key) or key,"cover",title,COVER_BG)}<div><h2>{esc(title)}</h2><p class="kind">{esc(kind)}</p></div>{s}</{tag}>\n'
cards = ''.join(card(w) for w in works)
POOL = ''.join('<div data-k="' + w[0] + '">' + card(w) + '</div>' for w in works if w[0] in PROJECTS)  # cards for the random "Other projects"
jobs = ''
for j in SITE['jobs']:
    jobs += f'<li>{slot(j["logo"],"logo","")}<div><p><b>{esc(j["company"])}</b> <span class="dates">{esc(j["dates"])}</span><span class="dur">{esc(duration(j["dates"]) or j["dates"])}</span></p><p>{esc(j["role"])}</p></div></li>'
bar_logos = ''.join(slot(j.get('bar_logo') or j['logo'],"logo",j['company']) for j in SITE['jobs'])
NAME = esc(SITE['name']); INITIALS = ''.join(w[0] for w in SITE['name'].split()[:2]).upper()
LINKEDIN = SITE['links']['linkedin']; DRIBBBLE = SITE['links']['dribbble']; TELEGRAM = SITE['links']['telegram']
EMAIL = SITE['links']['email']; MAIL = 'mailto:' + EMAIL; CV = SITE['links']['cv']
cv_link = f'<a class="nav" href="{CV}" target="_blank" rel="noopener noreferrer">{ICON_CV}<span>CV</span></a>'

def sig_draw(src, strokes_file, uid, svg_file, cls, vb, dur):
    # signature that is "written" by a brush: the ink shape is revealed through an animated pen-stroke mask
    if src_of(src) != svg_file or not os.path.exists(strokes_file): return None
    data = json.load(open(strokes_file)); strokes = data['strokes']
    tot = sum(s['len'] for s in strokes) or 1
    LIFT, t, ps = 0.02, 0.0, []
    for s in strokes:
        d = dur * s['len'] / tot
        t += 0.3 if s.get('gap') else (LIFT if s['lift'] else 0)
        ps.append(f'<path d="{s["d"]}" pathLength="1" style="animation-delay:{t:.3f}s;animation-duration:{d:.3f}s"/>')
        t += d
    w, h = vb
    return (f'<div class="{cls} sigdraw" style="--sw:{data["w"]}" role="img" aria-label="Signature"><svg viewBox="0 0 {w} {h}" aria-hidden="true">'
            f'<mask id="m{uid}" maskUnits="userSpaceOnUse" x="{-w*.03:.1f}" y="{-h*.03:.1f}" width="{w*1.06:.1f}" height="{h*1.06:.1f}">{"".join(ps)}</mask><g mask="url(#m{uid})"><use href="#ink{uid}"/></g></svg></div>')
def sig_ink(uid, svg_file):
    s = open(svg_file).read()
    ds = re.findall(r' d="([^"]+)"', s)
    ds = [re.sub(r'-?\d+\.\d+', lambda m: ('%.2f' % float(m.group())).rstrip('0').rstrip('.'), d) for d in ds]
    return f'<svg width="0" height="0" style="position:absolute" aria-hidden="true"><defs><g id="ink{uid}" fill="#000">' + ''.join(f'<path d="{d}"/>' for d in ds) + '</g></defs></svg>'
SIGDRAW = None  # signature is a static SVG now
SIGBIG = None  # About signature is static (animation was tried and reverted)
SIGINK = ''
side = f'''{home("portrait")}
<nav class="social" aria-label="Contacts">{link("","Linkedin",LINKEDIN)}{link("","Email",MAIL)}{link("","Telegram",TELEGRAM)}</nav>
<p class="address" hidden>{esc(EMAIL)}</p>
<h1><a class="home-link" href="#home">{NAME}</a></h1>
<div class="bio">{"".join("<p>"+esc(t)+"</p>" for t in SITE["tagline"])}</div>
<nav class="pages" aria-label="Pages"><a class="nav home-link" href="#home">{ICON_HOME}<span>Home</span></a><a class="nav" href="#about">{ICON_ABOUT}<span>About</span></a>{cv_link}</nav>
{SIGDRAW or slot(SITE["signature"],"signature","Signature")}
<section class="work"><h3>Work experience</h3><ul>{jobs}</ul></section>
'''
page = f'''<meta charset="utf-8"><script>document.documentElement.classList.add("shut","dk");(function(){{var d=document.documentElement,m=function(){{var t=document.querySelector('meta[name=theme-color]');if(t)t.setAttribute("content",d.classList.contains("dk")?"#060606":"#ffffff")}};new MutationObserver(m).observe(d,{{attributes:true,attributeFilter:["class"]}});document.addEventListener("DOMContentLoaded",m)}})()</script>
<title>{esc(SITE['title'])}</title>
<meta name="description" content="{attr(SITE['description'])}">
<meta property="og:title" content="{attr(SITE['title'])}">
<meta property="og:description" content="{attr(SITE['description'])}">
<meta property="og:type" content="website">
{'<meta property="og:image" content="'+attr(SITE['share_image'])+'">' if SITE.get('share_image') else ''}
<link rel="icon" href="favicon.ico" sizes="48x48"><link rel="apple-touch-icon" href="apple-touch-icon.png">
<link rel="icon" type="image/png" sizes="32x32" href="32.png"><link rel="icon" type="image/png" sizes="16x16" href="16.png"><link rel="icon" type="image/svg+xml" href="favicon.svg">
<meta name="viewport" content="width=device-width,initial-scale=1"><meta name="theme-color" content="#060606">
<link rel="preload" href="fonts/inter-tight-latin-400-normal.woff2" as="font" type="font/woff2" crossorigin><link rel="preload" href="fonts/big-shoulders-latin-600-normal.woff2" as="font" type="font/woff2" crossorigin>
<style>
@font-face{{font-family:"Inter Tight";font-style:normal;font-weight:400;font-display:swap;src:url(fonts/inter-tight-latin-400-normal.woff2) format("woff2")}}
@font-face{{font-family:"Inter Tight";font-style:normal;font-weight:500;font-display:swap;src:url(fonts/inter-tight-latin-500-normal.woff2) format("woff2")}}
@font-face{{font-family:"Inter Tight";font-style:normal;font-weight:600;font-display:swap;src:url(fonts/inter-tight-latin-600-normal.woff2) format("woff2")}}
@font-face{{font-family:"Inter Tight";font-style:normal;font-weight:700;font-display:swap;src:url(fonts/inter-tight-latin-700-normal.woff2) format("woff2")}}
@font-face{{font-family:"Big Shoulders";font-style:normal;font-weight:600;font-display:swap;src:url(fonts/big-shoulders-latin-600-normal.woff2) format("woff2")}}
@font-face{{font-family:"Big Shoulders";font-style:normal;font-weight:800;font-display:swap;src:url(fonts/big-shoulders-latin-800-normal.woff2) format("woff2")}}
/* Figma "Home": sidebar 177-300px next to 1140px of content; from 1316 down a 49px top bar (1140 / 761 / 381) and the 300px menu panel. Single light theme. */
:root{{--bg:#fff;--ink:#060606;--muted:#6f7678;--tag:#f1f1f2;--tag-hover:rgba(111,118,120,.2);--slot:#f1f1f2;--bar:49px;--fh:"Big Shoulders","Big Shoulders Display","Arial Narrow",Impact,sans-serif;color-scheme:light}}
*{{box-sizing:border-box;margin:0;padding:0}}
body{{background:var(--bg);color:var(--ink);font:400 12px/17px "Inter Tight",Inter,Arial,sans-serif;-webkit-font-smoothing:antialiased}}
.page{{display:grid;grid-template-columns:clamp(177px,calc(100vw - 1140px),300px) minmax(0,1fr);align-items:start}}
.page>aside{{position:sticky;top:min(0px,calc(100vh - 840px));height:max(100vh,840px);container-type:inline-size}}
.topbar,.drawer{{display:none}}
[hidden]{{display:none!important}}
.side>*,.in>*{{position:absolute}}
.address{{left:20px;top:622px;user-select:all;z-index:2;padding:2px 4px;background:var(--bg);border:1px solid var(--ink)}}
.portrait{{left:50%;top:54px;width:80px;height:108px;margin-left:-40px;border-radius:24px}}
.portrait,.thumb{{display:block}}
.portrait img{{width:100%;height:100%;object-fit:cover;border-radius:24px;position:relative}}
.portrait img.glow{{position:absolute;left:-24px;top:-14px;width:calc(100% + 48px);height:calc(100% + 48px);padding:24px;box-sizing:border-box;filter:blur(11px);opacity:.4;border-radius:0;object-fit:cover;transform:translateZ(0)}}
.tag{{display:flex;align-items:center;justify-content:center;height:28px;padding:2px 4px;border-radius:6px;background:var(--tag);color:var(--ink);font-weight:500;text-decoration:none;white-space:nowrap;min-width:0}}
.nav{{display:flex;align-items:center;gap:6px;min-width:0;padding:14px 15px;border-radius:10px;background:var(--tag);color:var(--ink);font-weight:500;text-decoration:none;white-space:nowrap}}
.nav span{{overflow:hidden;text-overflow:ellipsis}}
.ic{{flex:none}}
a.tag:hover,a.nav:hover{{background:var(--tag-hover)}}
a:focus-visible,button:focus-visible{{outline:2px solid var(--ink);outline-offset:2px}}
.social{{left:20px;right:20px;top:578px;display:flex;gap:4px}}
.social .tag{{flex:1;min-width:0;padding-inline:2px;overflow:hidden;font-size:clamp(10px,4cqw,12px)}}
h1{{left:20px;right:20px;top:186px;text-align:center;font:600 min(36px,14cqw)/1 var(--fh);letter-spacing:-.03em;white-space:nowrap}}
h1 a{{color:inherit;text-decoration:none}}
.bio{{left:50%;top:238px;width:min(194px,calc(100% - 40px));transform:translateX(-50%);display:flex;flex-direction:column;gap:10px;text-align:center}}
.bio p{{text-wrap:balance}}
.pages{{left:20px;right:20px;top:431px;display:flex;flex-direction:column;gap:4px}}
.signature{{left:50%;top:330px;width:76px;height:66px;margin-left:-38px}}
.sigdraw svg{{display:block;width:100%;height:100%;overflow:visible}}
.sigdraw mask path{{fill:none;stroke:#fff;stroke-width:var(--sw,3.2);stroke-linecap:round;stroke-linejoin:round;stroke-dasharray:1 1;stroke-dashoffset:1}}
.go .signature mask path,.goa .sig-big mask path{{animation:sigd linear forwards}}
@keyframes sigd{{to{{stroke-dashoffset:0}}}}
@media (prefers-reduced-motion:reduce){{.sigdraw mask path,.go .signature mask path,.goa .sig-big mask path{{animation:none;stroke-dashoffset:0}}}}
.work{{left:20px;right:20px;bottom:20px}}
.work h3{{font:600 15px/18px var(--fh);letter-spacing:.01em;margin-bottom:12px}}
.work ul{{list-style:none;display:flex;flex-direction:column;gap:10px}}
.work li{{display:flex;align-items:center;gap:12px}}
.work li>div:last-child{{flex:1;min-width:0}}
.work li p{{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}}
.work li p+p{{margin-top:4px}}
.work b{{font-weight:600;margin-right:8px;display:none}}
.work .dates{{display:none;color:var(--muted)}}
.work .dur{{color:var(--muted)}}
.logo{{width:44px;height:44px;flex:none;border-radius:10px;overflow:hidden;background:rgba(111,118,120,.2)}}
@container (min-width:280px){{
  .work b,.work .dates{{display:inline}}
  .work .dur{{display:none}}
}}
html.dk,html.dk body{{background:#060606}}
html.shut body>*:not(.curtain){{visibility:hidden}}
/* preloader + page transition: a dark curtain that slides over the page and away */
.curtain{{position:fixed;top:auto;left:-8px;right:-8px;bottom:-160px;height:calc(100% + 320px);min-height:calc(100lvh + 320px);z-index:100;display:flex;align-items:center;justify-content:center;background:#060606;color:#fff;clip-path:inset(0);-webkit-clip-path:inset(0);isolation:isolate;pointer-events:all}}
.curtain.anim{{transition:clip-path .7s cubic-bezier(.76,0,.24,1),-webkit-clip-path .7s cubic-bezier(.76,0,.24,1)}}
.curtain.below{{clip-path:inset(calc(100% - 150px) 0 0 0);-webkit-clip-path:inset(calc(100% - 150px) 0 0 0)}}
.curtain.above{{clip-path:inset(0 0 calc(100% - 150px) 0);-webkit-clip-path:inset(0 0 calc(100% - 150px) 0)}}
.curtain.idle{{visibility:hidden}}
/* phones/tablets: the curtain appears at once (a static full-screen layer) and fades out, no sliding: iOS leaves a gap under the toolbar while a layer moves */
@media (pointer:coarse),(max-width:739px){{
.curtain.below,.curtain.above{{clip-path:inset(0);-webkit-clip-path:inset(0);opacity:0}}
.curtain.anim{{transition:opacity .4s ease}}
.curtain.anim.shut{{transition:none}}
}}
.curtain .pct,.curtain .ld{{position:absolute;bottom:180px;transition:opacity .45s ease;will-change:opacity;transform:translateZ(0);-webkit-font-smoothing:antialiased}}
.curtain .pct{{right:28px;font:600 15px/18px var(--fh);letter-spacing:.01em;font-variant-numeric:tabular-nums;text-align:right}}
.curtain .ld{{left:28px;display:flex;align-items:center;gap:6px;font-size:12px;line-height:17px;font-weight:400}}
.curtain .ld i{{position:relative;flex:none;width:24px;height:24px;opacity:0}}
.curtain .ld img{{position:absolute;left:-4px;top:-4px;width:32px;height:32px;display:block}}
.curtain .ldt{{opacity:0}}
.curtain.quiet .pct,.curtain.quiet .ld{{opacity:0}}
@media (prefers-reduced-motion:reduce){{.curtain.anim{{transition-duration:.01s}}}}
main{{min-width:0}}
.grid{{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:24px 2px;padding:2px 2px 24px}}
.card{{display:flex;flex-direction:column;gap:12px;color:inherit;text-decoration:none}}
.card.soon{{cursor:default}}
.lb{{position:fixed;inset:0;z-index:120;background:rgba(6,6,6,.9);display:flex;align-items:center;justify-content:center;opacity:0;visibility:hidden;transition:opacity .25s ease,visibility 0s .25s;overscroll-behavior:contain}}
.lb.on{{opacity:1;visibility:visible;transition:opacity .25s ease}}
.lb-m{{position:relative;max-width:100vw;max-height:100vh;display:flex;touch-action:none;will-change:transform}}
.lb-m img,.lb-m video{{display:block;max-width:100vw;max-height:100vh;width:auto;height:auto;object-fit:contain;-webkit-user-drag:none;user-select:none}}
.lb-m.snap{{transition:transform .3s cubic-bezier(.2,.8,.2,1)}}
.lb-x{{display:flex;align-items:center;justify-content:center;gap:4px;height:28px;padding:2px 10px;border-radius:6px;border:1px solid rgba(0,0,0,.1);background:var(--tag);color:var(--ink);font:500 12px/17px inherit;font-family:inherit;white-space:nowrap;cursor:none}}
.lb-x svg{{width:12px;height:12px}}
@media (hover:hover) and (pointer:fine){{
  .lb,.lb *{{cursor:none}}
  .lb-x{{position:fixed;left:0;top:0;pointer-events:none;opacity:0;will-change:transform}}
  .lb.on .lb-x.v{{opacity:1}}
  .gallery .wide:not(.blank):not(.empty),.gallery .square:not(.blank):not(.empty){{cursor:zoom-in}}
}}
@media (pointer:coarse),(max-width:739px){{
  .lb-m{{max-height:calc(100dvh - 2*(24px + 45px + 16px));max-width:100vw}}
  .lb-m img,.lb-m video{{max-width:100vw;max-height:calc(100dvh - 2*(24px + 45px + 16px))}}
  .lb-x{{position:absolute;top:calc(100% + 24px);left:50%;margin-left:0;transform:translateX(-50%);height:45px;padding:14px 15px;border-radius:10px;cursor:pointer;gap:4px}}
  .lb-x svg{{width:16px;height:16px}}
}}
.soon-tip{{position:fixed;left:0;top:0;z-index:150;display:flex;align-items:center;height:28px;padding:2px 10px;border-radius:6px;background:var(--tag);color:var(--ink);font:500 12px/17px inherit;font-family:inherit;white-space:nowrap;pointer-events:none;opacity:0;transition:opacity .15s ease;will-change:transform}}
.soon-tip.on{{opacity:1}}
.project{{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));column-gap:2px;padding-inline:2px;align-items:start}}
.info{{position:sticky;top:0;height:100vh;overflow-y:auto;padding:20px 0}}
.back{{display:inline-flex;align-items:center;justify-content:center;gap:4px;height:28px;padding:2px 10px 2px 8px;border-radius:6px;background:var(--ink);color:var(--bg);font-weight:500;line-height:17px;text-decoration:none;vertical-align:top}}
.back::before{{content:"";width:16px;height:16px;background:currentColor;-webkit-mask:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%23000' stroke-width='1.5' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M15 6l-6 6l6 6'/%3E%3C/svg%3E") center/16px no-repeat;mask:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%23000' stroke-width='1.5' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M15 6l-6 6l6 6'/%3E%3C/svg%3E") center/16px no-repeat}}
.err{{position:relative;height:max(100vh,840px);overflow:hidden}}
.err-text{{position:absolute;left:50%;top:18.8%;transform:translateX(-50%);width:420px;max-width:calc(100% - 24px);display:flex;flex-direction:column;align-items:center;gap:24px;text-align:center;z-index:1}}
.err-kicker{{margin:0 0 -16px;font-weight:500;color:var(--muted)}}
.err-title{{margin:0;font:600 20px/1.2 var(--fh);white-space:normal;text-wrap:balance;position:static;letter-spacing:0}}
.err-btn{{display:inline-flex;align-items:center;gap:4px;height:28px;padding:2px 8px 2px 10px;border-radius:6px;background:var(--ink);color:#fff;font-weight:500;text-decoration:none;cursor:pointer}}
.err-btn::after{{content:"";width:5px;height:5px;border:solid currentColor;border-width:1px 1px 0 0;transform:rotate(45deg);margin-left:-1px}}
.err-art{{position:absolute;left:52.3%;bottom:164px;width:min(92.7%,1057px);height:auto;transform:translate(-50%,50%) rotate(-2.24deg);user-select:none;pointer-events:none}}
.info h2{{max-width:none;font:800 40px/1.2 var(--fh);letter-spacing:-.01em;margin:16px 0 16px}}  /* Figma 436:8129: 40px, tracking -1%, 16px to the back button and to the table */
.row{{position:relative;display:grid;grid-template-columns:min(124px,40%) minmax(0,200px);column-gap:2px;padding:8px 0}}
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
.more-title{{max-width:350px;font:800 19px/1.2 var(--fh);letter-spacing:0;margin-bottom:12px}}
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
.about-box{{position:relative;width:251px;max-width:100%;background:var(--bg);border:1px solid var(--ink);padding:20px;display:flex;flex-direction:column;gap:12px;z-index:1}}
.about-box section{{display:flex;flex-direction:column;gap:6px}}
.about-box h3{{font:600 15px/18px var(--fh);letter-spacing:.01em}}
.about-box i{{position:absolute;box-sizing:border-box;width:9px;height:9px;border-radius:2px;background:var(--bg);border:1px solid var(--ink)}}
.about-box i:nth-of-type(1){{left:-5px;top:-5px}}.about-box i:nth-of-type(2){{right:-5px;top:-5px}}
.about-box i:nth-of-type(3){{left:-5px;bottom:-5px}}.about-box i:nth-of-type(4){{right:-5px;bottom:-5px}}
.about .info .rows{{display:none}}
.column{{display:flex;flex-direction:column;gap:2px}}
.photo{{aspect-ratio:377.5/287}}
.photo.tall{{aspect-ratio:377.5/576}}
.wide,.square,.photo{{border-radius:10px;overflow:hidden;background:var(--slot)}}
.wide img,.square img,.photo img,.wide video,.square video,.photo video{{width:100%;height:100%;object-fit:cover;display:block}}
.cover{{aspect-ratio:377/280;width:100%;overflow:hidden;border-radius:10px;background:var(--slot)}}
img{{display:block}}
.cover img,.portrait img{{width:100%;height:100%;object-fit:cover}}
.cover img{{transition:transform 1.4s cubic-bezier(.25,.1,.25,1)}}
@media (hover:hover){{.cover:hover img{{transform:scale(1.03)}}}}
@media (prefers-reduced-motion:reduce){{.cover img{{transition:none}}.cover:hover img{{transform:none}}}}
.logo img,.signature img{{width:100%;height:100%;object-fit:contain}}
h2{{font-size:12px;font-weight:600}}
.card>div:not(.cover){{display:flex;flex-direction:column;gap:4px;padding:0 6px}}
.kind{{font-weight:400}}
.services{{color:var(--muted);padding:0 6px;margin-top:-2px}}
.empty{{display:flex;align-items:center;justify-content:center;background:var(--slot);color:#5d6567;font-size:11px;text-align:center;overflow:hidden}}
.empty.on-dark{{color:#fff}}
.logo.empty span,.signature.empty span{{font-size:9px;line-height:11px;word-break:break-all}}
.signature.empty{{background:none;border:1px dashed var(--muted)}}
/* 1316 and narrower: 49px top bar (burger + name, three pages) and the 300px menu panel over a dimmed page */
@media (max-width:1316px){{
  .page{{display:block}}
  .page>aside.side{{display:none}}
  .topbar{{display:flex;align-items:center;gap:20px;position:sticky;top:0;z-index:30;height:var(--bar);padding:2px;background:var(--bg)}}
  .err{{height:max(calc(100dvh - var(--bar)),560px)}}
  .bar-left{{display:flex;align-items:center;gap:6px;flex:none}}
  .burger{{display:flex;align-items:center;justify-content:center;flex:none;width:45px;height:45px;border:0;border-radius:10px;background:var(--ink);color:#fff;cursor:pointer}}
  .bar-name{{display:flex;align-items:center;font:600 36px/1 var(--fh);letter-spacing:-.03em;color:inherit;text-decoration:none;white-space:nowrap}}
  .bar-logo{{flex:none;display:block;width:36px;height:36px}}
  .bar-name .short{{display:none}}
  .bar-pages{{flex:1;display:flex;gap:2px;min-width:0}}
  .bar-pages .nav{{flex:1}}
  .grid{{padding-top:0}}
  .gallery,.photos{{padding-top:0}}
  .info,.about-mid{{top:var(--bar);height:calc(100vh - var(--bar));height:calc(100dvh - var(--bar))}}
  .menu-open{{overflow:hidden}}
  .drawer{{position:fixed;inset:0;z-index:40;background:rgba(6,6,6,0);display:block;transition:background-color .7s cubic-bezier(.76,0,.24,1)}}
  .drawer.show{{background:rgba(6,6,6,.4)}}
  .drawer[hidden]{{display:none}}
  .drawer aside{{position:absolute;left:50%;top:var(--bar);width:300px;max-width:calc(100% - 4px);height:auto;max-height:calc(100dvh - var(--bar) - 8px);margin-left:-150px;border-radius:30px;background:var(--bg);overflow-x:hidden;overflow-y:auto;overscroll-behavior:contain;transform:translate3d(0,-120%,0);transition:transform .7s cubic-bezier(.76,0,.24,1);will-change:transform}}
  .drawer.show aside{{transform:translate3d(0,0,0)}}
  @media (prefers-reduced-motion:reduce){{.drawer,.drawer aside{{transition-duration:.01s}}}}
  .drawer aside.side{{display:block}}
  .in{{position:relative;height:748px;width:calc(300px / var(--k,1));zoom:var(--k,1)}}
  .in .portrait{{top:32px;width:60px;height:81px;margin-left:-30px;border-radius:18px}}
  .in .portrait img{{border-radius:18px}}
  .in .portrait img.glow{{left:-18px;top:-10px;width:calc(100% + 36px);height:calc(100% + 36px);padding:18px;filter:blur(8px);border-radius:0}}
  .in h1{{top:133px;font-size:36px;letter-spacing:-.03em}}
  .in .bio{{top:185px;width:194px}}
  .in .bio p{{text-wrap:balance}}
  .in .pages{{top:277px}}
  .in .social{{top:424px}}
  .in .signature{{display:none}}
  .in .work{{bottom:89px}}
  .in .work b,.in .work .dates{{display:inline}}
  .in .work .dur{{display:none}}
  .in .address{{top:56px}}
  .close{{left:20px;right:20px;bottom:20px;height:45px;display:flex;align-items:center;justify-content:center;gap:6px;padding:14px 15px;border:0;border-radius:10px;background:var(--ink);color:#fff;font:inherit;font-weight:500;cursor:pointer}}
}}
@media (max-width:739px){{
  .pair{{grid-template-columns:1fr}}
  .bar-name .full{{display:none}}
  .bar-name .short{{display:inline}}
  .bar-pages .nav{{justify-content:center;padding-inline:4px}}
  .bar-pages .nav .ic{{display:none}}
  .err-text{{top:calc(203 / 791 * 100%);width:290px}}
  .err-btn{{height:45px;gap:6px;padding:14px 15px;border-radius:10px}}
  .back{{height:45px;gap:6px;padding:14px 15px 14px 11px;border-radius:10px}}
  .err-art{{width:141.4%;max-width:none;bottom:132px;transform:translate(-50%,50%)}}
}}
@media (max-width:359px){{
  .bar-pages .nav{{justify-content:center;padding-inline:4px}}
  .bar-pages .nav .ic{{display:none}}
}}
/* 761: two home columns. Case 761 / 381 / 315: text first, gallery under it (About shares the same component) */
@media (max-width:999px){{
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
/* About: from ~1140px up the signature is 860px wide (Figma image incl. brush overflow), starts 10px left of the content and runs ~90px over the photos;
   it grows into that smoothly between 1000 and 1140px and below 1000px it is simply centred in the white area.
   On very wide screens (when the signature no longer reaches the photos) it is centred on the text box instead of sticking to the sidebar */
@media (min-width:660px){{
  .sig-big{{--o:clamp(0px,calc((100vw - 1000px) * .65),91px);--w:min(860px,calc(100% + var(--o) * 1.153));left:max(clamp(-10px,calc((1000px - 100vw) * .0715),0px),calc((100% - var(--w)) / 2));width:var(--w);max-width:none;transform:translateY(calc(-50% + clamp(0px,calc((100vw - 1000px) * .08),11px)))}}
}}
/* About: on tall screens the signature keeps growing with the window height (up to ~98% of it) and runs further over the photos */
@media (min-width:1140px) and (min-height:841px){{
  .sig-big{{--h:min(98vh,calc(748px + (100vh - 840px) * 1.54));--w:max(min(860px,calc(100% + var(--o) * 1.153)),min(calc(var(--h) * 1.1497),calc(100% + 230px)))}}
}}
/* About, 660-999: the left part stays fixed, only the photos scroll */
@media (min-width:660px) and (max-width:999px){{
  .about .info{{position:sticky;height:calc(100vh - var(--bar));height:calc(100dvh - var(--bar));overflow-y:auto;padding-bottom:20px}}
}}
/* 381 and 315: one column */
@media (max-width:639px){{
  .grid,.more-list{{grid-template-columns:minmax(0,1fr)}}
}}
</style>
{SIGINK}<noscript><style>.sigdraw mask path{{stroke-dashoffset:0}}</style></noscript>
<div class="curtain" id="curtain" aria-hidden="true"><span class="pct" id="pct">0%</span><div class="ld"><i><img src="data:image/webp;base64,UklGRowCAABXRUJQVlA4IIACAADwEwCdASpgAGAAPjEYiEOiIYo9mk4QAYJaQAQcBmLHwGcZ/u+HAT4ryN/LP65/AP/JP6V/vuBc/Y4bB5FB4+IRfzVOeesOWUHCiyIMYrIWYfYlKXHWxSjsPBZieGNB41L9IPI2BiuurYd4umbOwOYFxtz5BJ9O4gopNQ6n9ZizUzeVrEHv1N1CaMvsq0cVQVM2pSuJzYbUEPATcTOPgmxtoFnEwKJ2tIAA/v5YFgti+ZbpU8qTGBpo2oWkKKgao0LPgKeAyKSr/ieq7VYrJIDWH4FTm/uRuSs7wBfM/Hrrn/1rxVt6DrSqfVEYtV/8q/QXfd/rddJLZjC0lfzlLy9wLW/vaV8uTX5npevuM0HS2jk+WXwn/ABeXPBcO13ovhDPzj5ytscjCfDTquZ694gnPPtvb/MVFz2GFC7ozD7COPOglct1/z8CmSidqGE5BERddUZQsl/X6D9NB53o+I5MZAYht19+2WD6KOaHIs/nmrijWWlWqGWa6Vfkrae2EVfRa1LB1gKWXH3Sy7VkB3rqIYnF8Fcs2z5Einx50k/Wb2ZF+iZ2x+kq0f8Wbt0XD1Chj6K2Pqcytz4xyEfYTOxWxyY1H/Is3vlJ4m2XjHj/vZdR/efa+MOQlm5hLBy+QJqQnb27zFn2TL5Vk9ypfPaIdt+PhL+OOtGjabxv/h+aeXt/LgExvesxF8S8UrGolgkiEw5+V9U46eDQS3iYrbeBcd9ibPBXZY5ER6E9Kp+I7ZBxXct3bM1LLpI7P36pRw3sHAueJ4Eo//O///i5AFYfXtg9K/47/+LH712u87HkZ9KjVOWmohlC+8OKZoXuJmm97e3HGmYzoN/yR2qP8AAA" alt=""></i><span class="ldt" id="ldt"></span></div></div>
<div class="page">
<aside class="side">
{side}</aside>
<header class="topbar">
<div class="bar-left"><button class="burger" type="button" aria-label="Menu" aria-expanded="false" aria-controls="drawer">{ICON_BURGER}</button><a class="bar-name home-link" href="#home" aria-label="{NAME}"><svg class="bar-logo" width="36" height="36" viewBox="0 0 36 36" fill="none" aria-hidden="true"><path d="M19.4756 2.95117C19.4756 8.73499 19.476 11.6267 20.6016 13.8359C21.5917 15.7791 23.1711 17.3594 25.1143 18.3496C27.3235 19.4753 30.2159 19.4756 36 19.4756H33.0488C27.265 19.4756 24.3733 19.476 22.1641 20.6016C20.2208 21.5917 18.6406 23.1711 17.6504 25.1143C16.5247 27.3235 16.5244 30.2159 16.5244 36V33.0488C16.5244 27.2653 16.5248 24.3732 15.3994 22.1641C14.4093 20.2208 12.829 18.6406 10.8857 17.6504C8.67649 16.5247 5.78415 16.5244 0 16.5244H2.95117C8.73467 16.5244 11.6268 16.5248 13.8359 15.3994C15.7792 14.4093 17.3594 12.8289 18.3496 10.8857C19.4753 8.67649 19.4756 5.78415 19.4756 0V2.95117Z" fill="currentColor"/></svg><span class="full">{NAME}</span><span class="short" aria-hidden="true">{INITIALS}</span></a></div>
<nav class="bar-pages" aria-label="Pages"><a class="nav home-link" href="#home">{ICON_HOME}<span>Home</span></a><a class="nav" href="#about">{ICON_ABOUT}<span>About</span></a>{cv_link}</nav>
</header>
<div class="drawer" id="drawer" hidden><aside><div class="in">
{side}<button class="close" type="button">{ICON_CLOSE}Close Menu</button></div></aside></div>
<main>
<div class="grid view" data-view="home">
{cards}</div>
{"".join(project(k,p) for k,p in PROJECTS.items())}{about()}{ERR_VIEW}</main>
<template id="pool">{POOL}</template>
</div>
<script>
// mailto: can be blocked inside the claude.ai frame, so also reveal the address
document.querySelectorAll('a[href^="mailto:"]').forEach(function(a){{a.addEventListener('click',function(){{a.closest('aside,header').querySelector('.address').hidden=false}})}});
// narrow screens: the burger opens the full sidebar
var burger=document.querySelector('.burger'),drawer=document.getElementById('drawer');
var closer=drawer.querySelector('.close');
function fit(){{var h=window.innerHeight-49-16,k=Math.max(.6,Math.min(1,h/748));drawer.style.setProperty('--k',k.toFixed(3))}}
fit();addEventListener('resize',fit);addEventListener('orientationchange',fit);
var menuT=0;
// the menu comes down from the top with the same motion as the loader curtain, and goes back up the same way
function menu(open){{
  var inside=drawer.contains(document.activeElement),shown=drawer.classList.contains('show');
  if(open===shown&&(open||drawer.hidden))return;
  clearTimeout(menuT);
  burger.setAttribute('aria-expanded',open);
  document.documentElement.classList.toggle('menu-open',open);
  if(open){{drawer.hidden=false;drawer.scrollTop=0;void drawer.offsetWidth;drawer.classList.add('show');closer.focus({{preventScroll:true}})}}
  else{{drawer.classList.remove('show');menuT=setTimeout(function(){{drawer.hidden=true}},innerWidth>=1317?0:720);if(inside)burger.focus({{preventScroll:true}})}}
}}
closer.addEventListener('click',function(){{menu(false)}});
drawer.addEventListener('click',function(e){{if(e.target===drawer)menu(false)}});
burger.addEventListener('click',function(){{menu(!drawer.classList.contains('show'))}});
addEventListener('keydown',function(e){{if(e.key==='Escape')menu(false)}});
addEventListener('resize',function(){{if(innerWidth>=1317)menu(false)}});
drawer.querySelectorAll('.pages a,a.home-link').forEach(function(a){{a.addEventListener('click',function(){{menu(false)}})}});
// one file, several views: #home, #about and #<project>
var views=document.querySelectorAll('.view'),current='home',homeY=0;
if('scrollRestoration' in history)history.scrollRestoration='manual';
function route(){{
  var name=location.hash.slice(1);
  if(typeof ERR404!=='undefined')name='404';  // static 404.html: any wrong address
  else if(![].some.call(views,function(v){{return v.dataset.view===name}}))name=location.hash.length>1?'404':'home';  // unknown #page
  if(current==='home'&&name!=='home')homeY=scrollY;
  views.forEach(function(v){{v.hidden=v.dataset.view!==name}});
  if(name!==current)scrollTo(0,name==='home'?homeY:0);
  current=name;
  if(name!=='home'&&name!=='about'&&name!=='404')shuffleMore(name);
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
// full-screen viewer for case images / videos (Figma 595:7735 desktop, 595:7901 mobile); two-finger pinch zooms and springs back
(function(){{
  var lb=document.createElement('div');lb.className='lb';lb.setAttribute('role','dialog');lb.setAttribute('aria-modal','true');
  lb.innerHTML='<div class="lb-m"></div>';
  var box=lb.firstChild,btn=document.createElement('button');btn.type='button';btn.className='lb-x';btn.innerHTML='{ICON_CLOSE}<span>Close</span>';
  var fine=matchMedia('(hover:hover) and (pointer:fine)'),opened=false,pinched=0;
  document.body.appendChild(lb);
  function place(x,y){{btn.style.transform='translate('+Math.round(x-btn.offsetWidth/2)+'px,'+Math.round(y-btn.offsetHeight/2)+'px)';btn.classList.add('v')}}
  function open(el,x,y){{
    var v=el.querySelector('video'),i=el.querySelector('img'),n;
    if(v){{n=document.createElement('video');n.src=v.currentSrc||v.src;if(v.poster)n.poster=v.poster;n.muted=true;n.loop=true;n.autoplay=true;n.setAttribute('playsinline','');try{{n.currentTime=v.currentTime}}catch(e){{}}}}
    else if(i){{n=document.createElement('img');n.src=i.currentSrc||i.src;n.alt=i.alt||'';n.draggable=false}}
    else return;
    box.innerHTML='';box.style.transform='';box.appendChild(n);
    if(fine.matches){{lb.appendChild(btn);btn.classList.remove('v')}}else box.appendChild(btn);
    lb.classList.add('on');document.documentElement.style.overflow='hidden';opened=true;
    if(fine.matches&&x!=null)place(x,y);
    if(n.play)n.play().catch(function(){{}});
  }}
  function close(){{
    if(!opened)return;opened=false;lb.classList.remove('on');document.documentElement.style.overflow='';
    var v=box.querySelector('video');if(v)setTimeout(function(){{if(!opened)v.pause()}},260);
  }}
  document.addEventListener('click',function(e){{
    if(opened)return;
    var el=e.target.closest&&e.target.closest('.gallery .wide,.gallery .square');
    if(!el||el.classList.contains('blank')||el.classList.contains('empty')||el.closest('.more'))return;
    open(el,e.clientX,e.clientY);
  }});
  lb.addEventListener('click',function(e){{if(pinched&&Date.now()-pinched<400)return;close()}});
  lb.addEventListener('pointermove',function(e){{if(e.pointerType!=='touch'&&fine.matches)place(e.clientX,e.clientY)}});
  document.addEventListener('keydown',function(e){{if(e.key==='Escape')close()}});
  addEventListener('hashchange',close);
  // pinch: scale follows the fingers, letting go returns the picture to its place
  var d0=0,mx=0,my=0;
  function dist(t){{return Math.hypot(t[0].clientX-t[1].clientX,t[0].clientY-t[1].clientY)}}
  box.addEventListener('touchstart',function(e){{
    if(e.touches.length===2){{
      d0=dist(e.touches);var r=box.getBoundingClientRect();
      mx=(e.touches[0].clientX+e.touches[1].clientX)/2;my=(e.touches[0].clientY+e.touches[1].clientY)/2;
      box.classList.remove('snap');box.style.transformOrigin=(mx-r.left)+'px '+(my-r.top)+'px';
    }}
  }},{{passive:true}});
  box.addEventListener('touchmove',function(e){{
    if(e.touches.length!==2||!d0)return;
    e.preventDefault();
    var k=Math.max(1,Math.min(5,dist(e.touches)/d0));
    var cx=(e.touches[0].clientX+e.touches[1].clientX)/2,cy=(e.touches[0].clientY+e.touches[1].clientY)/2;
    box.style.transform='translate('+(cx-mx)+'px,'+(cy-my)+'px) scale('+k+')';pinched=Date.now();
  }},{{passive:false}});
  function end(e){{
    if(d0&&e.touches.length<2){{d0=0;pinched=Date.now();box.classList.add('snap');box.style.transform=''}}
  }}
  box.addEventListener('touchend',end);box.addEventListener('touchcancel',end);
}})();
// "Coming soon" tooltip next to the cursor (Figma 387:9025); on touch it shows at the tap point for a moment
(function(){{
  var tip=document.createElement('div');tip.className='soon-tip';tip.textContent='Coming soon';tip.setAttribute('aria-hidden','true');document.body.appendChild(tip);
  var tm=0;
  function put(x,y){{tip.style.transform='translate('+Math.round(x-tip.offsetWidth-3)+'px,'+Math.round(y-26)+'px)'}}
  function hide(){{tip.classList.remove('on')}}
  document.addEventListener('pointermove',function(e){{
    if(e.pointerType==='touch')return;
    var c=e.target.closest&&e.target.closest('.card.soon');
    if(c){{put(e.clientX,e.clientY);tip.classList.add('on')}}else hide();
  }});
  document.addEventListener('mouseleave',hide);
  document.addEventListener('click',function(e){{
    var c=e.target.closest&&e.target.closest('.card.soon');
    if(!c)return;
    e.preventDefault();
    if(e.pointerType==='mouse'&&matchMedia('(hover:hover)').matches)return;
    put(e.clientX,e.clientY);tip.classList.add('on');clearTimeout(tm);tm=setTimeout(hide,1500);
  }});
}})();
var INST=matchMedia('(pointer:coarse),(max-width:739px)').matches;
var curtain=document.getElementById('curtain'),pct=document.getElementById('pct'),busy=false,ours=false;
function setC(c,anim){{curtain.className='curtain'+(anim?' anim':'')+' '+c+' quiet'}}
var ldt=document.getElementById('ldt'),LD=['Drawing icons','Coming up with concepts','Writing project descriptions','Animating screens','Picking mockups','Improving user experience','Aligning pixels','Choosing the perfect shade of blue','Arguing about kerning','Nudging things 1px to the left','Adding rounded corners','Naming layers properly','Fixing spacing again','Testing buttons','Polishing micro-interactions','Making it look effortless','Tidying up the design system','Checking contrast ratios','Fetching coffee','Adding a little magic'],ldLast=-1,ldTimer=0;
function ldPick(){{var n;do{{n=Math.floor(Math.random()*LD.length)}}while(n===ldLast);ldLast=n;return LD[n]}}
// Figma motion "Loader" (527:7522): the star flies in from the left, drifts, flies out to the right while the phrase fades in and out; one phrase = 1.429s
var ldI=document.querySelector('.ld i'),LDT=1429.03,ldX=[[0,-130],[.07,-29.788],[.14,-12.066],[.204,-10],[.21,-9.769],[.28,-7.073],[.3498,-4.377],[.4198,-1.681],[.4898,1.015],[.5598,3.711],[.6298,6.407],[.6998,9.103],[.723,10],[.7232,10],[.7698,10.885],[.8398,22.414],[.9098,84.056],[.927,130],[1,130]];
function ldPlay(){{
  ldt.textContent=ldPick();
  var e=function(t){{return t?'cubic-bezier(.5,0,.5,1)':'linear'}};
  ldI.animate(ldX.map(function(k){{return {{offset:k[0],transform:'translateX('+k[1]+'px)'}}}}),{{duration:LDT,easing:'linear'}});
  ldI.animate([{{offset:0,opacity:0,easing:e(1)}},{{offset:.01854,opacity:1,easing:'linear'}},{{offset:.9085,opacity:1,easing:e(1)}},{{offset:.927,opacity:0,easing:'linear'}},{{offset:1,opacity:0}}],{{duration:LDT}});
  ldt.animate([{{offset:0,opacity:0,easing:e(1)}},{{offset:.082,opacity:1,easing:e(1)}},{{offset:.8786,opacity:1,easing:e(1)}},{{offset:.9158,opacity:0,easing:'linear'}},{{offset:1,opacity:0}}],{{duration:LDT}});
}}
function ldStart(){{clearInterval(ldTimer);if(!ldI.animate){{ldt.textContent=ldPick();ldt.style.opacity=1;ldI.style.opacity=1;return}}ldPlay();ldTimer=setInterval(ldPlay,LDT)}}
var lastPct=-1;function setPct(n){{if(n!==lastPct){{lastPct=n;pct.textContent=n+'%'}}}}
function wait(ms){{return new Promise(function(r){{setTimeout(r,ms)}})}}
// while the curtain is up the page scrollbar is hidden (it would show as a grey strip on the right); the width is kept so nothing shifts
function lock(on){{var d=document.documentElement,b=document.body;if(on){{var w=innerWidth-d.clientWidth;d.style.overflow='hidden';b.style.paddingRight=w+'px'}}else{{d.style.overflow='';b.style.paddingRight=''}}}}
lock(true);
function reveal(){{document.documentElement.classList.remove('shut','dk');document.documentElement.classList.add('go','goa');setC('above',true);return wait(INST?450:720).then(function(){{curtain.className='curtain below quiet idle';lock(false)}})}}
function cover(){{document.documentElement.classList.remove('goa');lock(true);curtain.className='curtain below quiet';void curtain.offsetWidth;setC('shut',true);return wait(INST?60:720).then(function(){{document.documentElement.classList.add('shut','dk')}})}}
// preload: everything of the page that is about to open (all its pictures and videos, not only the first screen) + fonts.
// The black curtain shows the real progress and only lifts when it is loaded (or after a safety timeout).
function media(){{return [].slice.call(document.querySelectorAll('img,video')).filter(function(m){{return !m.closest('[hidden]')}})}}
function boost(list){{list.forEach(function(m){{if(m.tagName==='IMG'){{if(m.loading==='lazy')m.loading='eager'}}else if(m.preload!=='auto'){{m.preload='auto'}}}})}}
function isReady(m){{return m.tagName==='VIDEO'?(m.readyState>=2||!!m.error):m.complete}}
function progress(minMs,capMs){{
  var list=media(),fontsOk=!document.fonts,shown=0,t0=performance.now();
  boost(list);
  if(document.fonts)document.fonts.ready.then(function(){{fontsOk=true}});
  curtain.classList.remove('quiet');lastPct=-1;setPct(0);ldStart();
  return new Promise(function(done){{
    (function tick(now){{
      var el=now-t0,ready=list.filter(isReady).length+(fontsOk?1:0),target=Math.min(ready/(list.length+1)*100,el/minMs*100);
      if(el>capMs)target=100;
      shown=Math.max(0,Math.min(target,shown+Math.max(.5,(target-shown)*.15)));
      setPct(Math.floor(shown));
      if(shown>=99.9){{setPct(100);wait(250).then(done);return}}
      requestAnimationFrame(tick);
    }})(t0);
  }}).then(function(){{curtain.classList.add('quiet');setTimeout(function(){{clearInterval(ldTimer)}},500);return wait(480)}});
}}
// after the first page is shown, quietly load the pictures of all other pages too, so later switches are instant
function prefetchRest(){{setTimeout(function(){{boost([].slice.call(document.querySelectorAll('.view[hidden] img,.view[hidden] video')))}},500)}}
function go(fn){{if(busy)return;busy=true;cover().then(function(){{fn();return wait(60)}}).then(function(){{return progress(600,8000)}}).then(reveal).then(function(){{busy=false}})}}
document.addEventListener('click',function(e){{
  var a=e.target.closest&&e.target.closest('a[href^="#"]');
  if(!a||e.metaKey||e.ctrlKey||e.shiftKey)return;
  var h=a.getAttribute('href').slice(1);
  e.preventDefault();
  if(typeof ERR404!=='undefined'){{location.href='/'+(h==='home'?'':'#'+h);return}}
  if(h===current||(h==='home'&&current==='home')){{menu(false);return}}
  go(function(){{ours=true;location.hash=h;menu(false);route()}});
}});
addEventListener('hashchange',function(){{if(ours){{ours=false;return}}go(function(){{menu(false);route()}})}});
// first load: the curtain is already up; wait for all pictures of the opening page and the fonts, then lift it
progress(1100,9000).then(function(){{busy=true;return reveal()}}).then(function(){{busy=false;prefetchRest()}});
// Home always opens the main page at the top (Back keeps the previous position)
document.querySelectorAll('.home-link').forEach(function(a){{a.addEventListener('click',function(){{homeY=0;if(current==='home')scrollTo(0,0)}})}});
</script>
'''
open('index.html','w').write(page)
# deploy folder: page + images + admin + favicons
os.makedirs('dist', exist_ok=True)
open('dist/index.html','w').write(page)
# 404.html: Cloudflare Pages serves it (status 404) for any unknown address; same page, forced to the 404 view, absolute asset paths because the URL can be any depth
p404 = page.replace('<meta charset="utf-8">', '<meta charset="utf-8"><meta name="robots" content="noindex"><script>var ERR404=1</script>', 1)
p404 = re.sub(r'((?:src|href|poster)=")(?!https?:|mailto:|data:|#|/)', r'\1/', p404)
p404 = p404.replace('url(fonts/', 'url(/fonts/').replace('<title>' + esc(SITE['title']) + '</title>', '<title>404 - ' + esc(SITE['title']) + '</title>', 1)
open('dist/404.html','w').write(p404)
for d in ('img','admin','fonts'):
    if os.path.isdir(d): shutil.copytree(d, 'dist/'+d, dirs_exist_ok=True)
if os.environ.get('CF_PAGES'):  # building on Cloudflare Pages: point the admin panel at our own GitHub login (functions/api/*)
    origin = os.environ.get('SITE_URL') or os.environ.get('CF_PAGES_URL') or ''
    p = 'dist/admin/config.yml'
    c = open(p).read()
    c = c.replace('base_url: https://api.netlify.com', 'base_url: ' + origin).replace('auth_endpoint: auth', 'auth_endpoint: api/auth')
    c = re.sub(r'^(site_url|display_url): .*$', lambda m: m.group(1) + ': ' + origin, c, flags=re.M)
    open(p, 'w').write(c)
for f in glob.glob('favicon/*'): shutil.copy(f, 'dist/')
print('built', len(page), 'bytes;', len(PROJECTS), 'case pages;', len(works), 'cards')
