"""Builds the ARL TV site from content/ into _site/.

Articles live in content/news/*.md (edited from /admin). Each one sets its own
section (category) and where it shows on the home page (placement).
"""
import glob, html, os, re, shutil, urllib.parse
from datetime import datetime, timezone, timedelta

import markdown
import yaml

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, '_site')
SITE = 'https://arltv.pk'
PKT = timezone(timedelta(hours=5))
MONTHS = ['جنوری', 'فروری', 'مارچ', 'اپریل', 'مئی', 'جون', 'جولائی', 'اگست', 'ستمبر', 'اکتوبر', 'نومبر', 'دسمبر']
CATS = [('مقامی خبریں', 'مقامی-خبریں'), ('سیاست', 'سیاست'), ('عالمی خبریں', 'عالمی-خبریں'),
        ('کھیل', 'کھیل'), ('کاروبار', 'کاروبار'), ('بولتا کالم', 'بولتا-کالم')]
CSLUG = dict(CATS)
TV_URL = '/لائیو-ٹی-وی/'
esc = html.escape


def slugify(text):
    s = re.sub(r'[^\w\s-]', '', text, flags=re.UNICODE)
    s = re.sub(r'[\s_]+', '-', s.strip())
    return s[:60].strip('-') or 'khabar'


def parse_date(v):
    if isinstance(v, datetime):
        d = v
    else:
        d = datetime.fromisoformat(str(v).replace('Z', '+00:00'))
    if d.tzinfo is None:
        d = d.replace(tzinfo=PKT)
    return d.astimezone(PKT)


def udate(d):
    return f'{d.day} {MONTHS[d.month - 1]} {d.year}'


def load_posts():
    posts = []
    files = [(f, None) for f in glob.glob(os.path.join(ROOT, 'content/news/*.md'))]
    files += [(f, 'بولتا کالم') for f in glob.glob(os.path.join(ROOT, 'content/columns/*.md'))]
    for f, forced in files:
        raw = open(f, encoding='utf8').read()
        if not raw.startswith('---'):
            continue
        _, fm, body = raw.split('---', 2)
        d = yaml.safe_load(fm) or {}
        if d.get('draft'):
            continue
        name = os.path.splitext(os.path.basename(f))[0]
        slug = d.get('slug') or name
        dt = parse_date(d.get('date') or datetime.now(PKT))
        body_html = markdown.markdown(body.strip(), extensions=['extra', 'nl2br'])
        body_html = re.sub(r'<a href="(https?://)', r'<a target="_blank" rel="noopener" href="\1', body_html)
        text = re.sub(r'<[^>]+>', ' ', body_html)
        summary = (d.get('summary') or '').strip() or ' '.join(text.split()[:40]) + '…'
        cat = forced or d.get('category') or 'مقامی خبریں'
        img = d.get('image') or '/assets/img/logo.avif'
        if img.startswith('/uploads/') and not os.path.exists(os.path.join(ROOT, 'static', img.lstrip('/'))):
            img = '/assets/img/logo.avif'  # photo not downloaded yet
        posts.append({
            'slug': slug, 'url': '/' + slug + '/', 'title': d.get('title', ''), 't': esc(d.get('title', '')),
            'dt': dt, 'd': udate(dt), 'cat': cat, 'placement': d.get('placement') or 'normal',
            'breaking': d.get('breaking', True), 'img': img,
            'e': esc(summary), 'body': body_html,
            'author': esc(str(d.get('author') or '').strip()), 'aimg': d.get('author_image') or '',
        })
    posts.sort(key=lambda p: p['dt'], reverse=True)
    return posts


def make_player(url, domain):
    """Turn any pasted video link into an auto-playing, looping, muted player."""
    IFR = 'title="ARL TV لائیو" allow="accelerometer; autoplay; encrypted-media; gyroscope; picture-in-picture; fullscreen" allowfullscreen'
    logo = '/assets/img/logo.avif'
    if not url:
        return '<div class="noplayer">لائیو نشریات جلد</div>', logo
    u = urllib.parse.urlparse(url if '://' in url else 'https://' + url)
    host = u.netloc.lower().replace('www.', '').replace('m.', '')
    q = urllib.parse.parse_qs(u.query)
    path = u.path.rstrip('/')
    yt = '&autoplay=1&mute=1&playsinline=1&rel=0&modestbranding=1&controls=0&iv_load_policy=3&disablekb=1&enablejsapi=1'
    # YouTube in all its forms
    if host in ('youtube.com', 'youtu.be', 'youtube-nocookie.com', 'music.youtube.com'):
        vid = ''
        if host == 'youtu.be':
            vid = path.strip('/').split('/')[0]
        elif q.get('v'):
            vid = q['v'][0]
        else:
            m = re.match(r'/(?:live|embed|shorts|v)/([\w-]{6,})', path)
            if m and m.group(1) != 'live_stream':
                vid = m.group(1)
        plist = q.get('list', [''])[0]
        chan = (re.match(r'/channel/(UC[\w-]+)', path) or [None, None])[1] or q.get('channel', [''])[0]
        if vid:
            src = f'https://www.youtube-nocookie.com/embed/{vid}?loop=1{yt}' + (f'&list={plist}' if plist else f'&playlist={vid}')
            return f'<iframe src="{esc(src)}" {IFR}></iframe>', f'https://i.ytimg.com/vi/{vid}/hqdefault.jpg'
        if plist:
            src = f'https://www.youtube-nocookie.com/embed/videoseries?list={plist}&loop=1{yt}'
            return f'<iframe src="{esc(src)}" {IFR}></iframe>', logo
        if chan:
            src = f'https://www.youtube-nocookie.com/embed/live_stream?channel={chan}{yt}'
            return f'<iframe src="{esc(src)}" {IFR}></iframe>', logo
    # Facebook video or live
    if host.endswith('facebook.com') or host == 'fb.watch':
        src = 'https://www.facebook.com/plugins/video.php?autoplay=true&mute=true&href=' + urllib.parse.quote(url, safe='')
        return f'<iframe src="{esc(src)}" {IFR}></iframe>', logo
    # Vimeo
    if host.endswith('vimeo.com'):
        m = re.search(r'/(\d+)', path)
        if m:
            src = f'https://player.vimeo.com/video/{m.group(1)}?autoplay=1&muted=1&loop=1'
            return f'<iframe src="{esc(src)}" {IFR}></iframe>', logo
    # Twitch channel
    if host.endswith('twitch.tv') and path:
        src = f'https://player.twitch.tv/?channel={path.strip("/").split("/")[0]}&parent={domain}&parent=www.{domain}&muted=true'
        return f'<iframe src="{esc(src)}" {IFR}></iframe>', logo
    # Dailymotion
    if 'dailymotion.com' in host or host == 'dai.ly':
        vid = path.strip('/').split('/')[-1].split('_')[0]
        src = f'https://geo.dailymotion.com/player.html?video={vid}&mute=true&autoplay=true&loop=true'
        return f'<iframe src="{esc(src)}" {IFR}></iframe>', logo
    # Direct stream or video file (HLS .m3u8, .mp4, .webm)
    low = path.lower()
    if low.endswith('.m3u8'):
        return (f'<video id="hlsv" autoplay muted loop playsinline controls data-src="{esc(url)}"></video>'
                '<script src="https://cdn.jsdelivr.net/npm/hls.js@1/dist/hls.min.js"></script>'
                '<script>(function(){var v=document.getElementById("hlsv"),s=v.dataset.src;'
                'if(v.canPlayType("application/vnd.apple.mpegurl")){v.src=s}else if(window.Hls&&Hls.isSupported()){var h=new Hls();h.loadSource(s);h.attachMedia(v)}})()</script>'), logo
    if low.endswith(('.mp4', '.webm', '.ogg', '.mov')):
        return f'<video src="{esc(url)}" autoplay muted loop playsinline controls></video>', logo
    # Anything else: show the page itself in the player
    return f'<iframe src="{esc(url)}" {IFR}></iframe>', logo


def main():
    S = yaml.safe_load(open(os.path.join(ROOT, 'content/settings.yml'), encoding='utf8')) or {}
    posts = load_posts()
    if os.path.exists(OUT):
        shutil.rmtree(OUT)
    shutil.copytree(os.path.join(ROOT, 'static'), OUT)
    shutil.copytree(os.path.join(ROOT, 'admin'), os.path.join(OUT, 'admin'))
    open(os.path.join(OUT, '.nojekyll'), 'w').close()
    cname = S.get('domain') or 'arltv.pk'
    if S.get('use_custom_domain', True):
        open(os.path.join(OUT, 'CNAME'), 'w').write(cname + '\n')

    tagline = S.get('tagline', 'مستند خبروں کے لیے بہترین چینل')
    live_url = (S.get('live_url') or '').strip()
    if not live_url and S.get('live_video_id'):
        live_url = f"https://www.youtube.com/watch?v={S['live_video_id']}" + (f"&list={S['live_playlist_id']}" if S.get('live_playlist_id') else '')
    player_html, thumb = make_player(live_url, S.get('domain') or 'arltv.pk')
    live_title = esc(S.get('live_title', 'اے آر ایل ٹی وی لائیو'))
    live_desc = esc(S.get('live_description', ''))

    COL = 'بولتا کالم'
    columns = [p for p in posts if p['cat'] == COL]
    allposts = posts
    posts = [p for p in posts if p['cat'] != COL]
    cats_used = [c for c, _ in CATS if c != COL and any(p['cat'] == c for p in posts)]
    nav = [('ہوم', '/')] + [(c, f'/category/{CSLUG[c]}/') for c in cats_used] + [(COL, f'/category/{CSLUG[COL]}/')]
    ticker_posts = [p for p in posts if p['breaking']][:10] or posts[:10]
    socials = [(n, S.get(k)) for n, k in [('فیس بک', 'facebook'), ('یوٹیوب', 'youtube'), ('X', 'x')] if S.get(k)]

    KC = {'مقامی خبریں': 'k-local', 'سیاست': 'k-politics', 'عالمی خبریں': 'k-world', 'کاروبار': 'k-business', 'کھیل': 'k-sports', 'بولتا کالم': 'k-column'}
    kc = lambda c: KC.get(c, '')
    days = ['پیر', 'منگل', 'بدھ', 'جمعرات', 'جمعہ', 'ہفتہ', 'اتوار']
    now = datetime.now(PKT)
    today = f'{days[now.weekday()]}، {udate(now)}'

    HDR = os.environ.get('HDR', '3')
    cal = '<svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2"><rect x="3" y="5" width="18" height="16" rx="2"/><path d="M3 10h18M8 3v4M16 3v4"/></svg>'

    def header_html(navl, soc):
        logo = '<a class="logo" href="/" aria-label="ARL TV ہوم"><img src="/assets/img/logo.avif" alt="ARL TV"></a>'
        live = f'<a class="live" href="{TV_URL}"><i></i>لائیو ٹی وی</a>'
        datec = f'<span class="dt">{cal}{today}</span>'
        if HDR == '2':
            return f'''<div class="nav hdr2"><div class="wrap">{logo}<a class="mlogo" href="/"><img src="/assets/img/logo.avif" alt="ARL TV"></a><nav aria-label="مرکزی مینو">{navl}</nav><div class="hx">{datec}</div>'''
        if HDR == '3':
            return f'''<header class="mast hdr3"><div class="wrap">{logo}<div class="brand"><strong>اے آر ایل ٹی وی</strong><span>{esc(tagline)}</span></div><div class="hx">{datec}<span class="clock" id="clk"></span>{live}</div></div></header>
<div class="nav hdr3n"><div class="wrap"><a class="mlogo" href="/"><img src="/assets/img/logo.avif" alt="ARL TV"></a><nav aria-label="مرکزی مینو">{navl}</nav>'''
        return f'''<header class="mast hdr1"><div class="wrap"><div class="brand">{logo}<div><strong>اے آر ایل ٹی وی</strong><span>{esc(tagline)}</span></div></div><div class="hx">{datec}{soc and f'<span class="soc">{soc}</span>'}{live}</div></div></header>
<div class="nav"><div class="wrap"><a class="mlogo" href="/"><img src="/assets/img/logo.avif" alt="ARL TV"></a><nav aria-label="مرکزی مینو">{navl}</nav>'''

    def shell(title, desc, img, active, main, path):
        navl = ''.join(f'<a href="{u}"{" class=on" if active == n else ""}>{n}</a>' for n, u in nav)
        navl += f'<a class="tv{" on" if active == "tv" else ""}" href="{TV_URL}"><i></i>لائیو ٹی وی</a>'
        drawer = ''.join(f'<a href="{u}">{n}</a>' for n, u in nav) + f'<a href="{TV_URL}">لائیو ٹی وی</a>'
        tick = ''.join(f'<a href="{p["url"]}">{p["t"]}</a>' for p in ticker_posts) * 2
        fnav = ''.join(f'<a href="{u}">{n}</a>' for n, u in nav) + f'<a href="{TV_URL}">لائیو ٹی وی</a>'
        soc = ''.join(f'<a href="{esc(u)}" target="_blank" rel="noopener">{n}</a>' for n, u in socials)
        full = esc(title + ' | ARL TV') if title else esc('ARL TV | ' + tagline)
        og = img if img.startswith('http') else SITE + img
        return f'''<!doctype html><html lang="ur" dir="rtl"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{full}</title>
<meta name="description" content="{desc}"><link rel="canonical" href="{SITE}{urllib.parse.quote(path)}">
<meta property="og:site_name" content="ARL TV"><meta property="og:title" content="{full}"><meta property="og:description" content="{desc}">
<meta property="og:image" content="{og}"><meta property="og:locale" content="ur_PK"><meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#0A2463"><link rel="icon" href="/assets/img/icon.avif">
<link rel="preload" href="/assets/fonts/Jameel-Noori-Nastaleeq.ttf" as="font" crossorigin>
<link rel="stylesheet" href="/assets/site.css?v=11"><script src="/assets/site.js?v=3" defer></script></head><body>
{header_html(navl, soc)}<button class="menu" aria-label="مینو کھولیں" aria-expanded="false"><span></span></button></div><nav class="drawer" aria-label="موبائل مینو">{drawer}</nav></div>
<div class="tick"><div class="wrap"><b>تازہ ترین</b><div class="rw"><div class="run">{tick}</div></div></div></div>
<main>{main}</main>
<footer><div class="wrap"><div class="ft"><a class="logo" href="/"><img src="/assets/img/logo.avif" alt="ARL TV"></a><nav>{fnav}{soc}</nav></div>
<div class="copy">© {now.year} ARL TV، {esc(tagline)}</div></div></footer></body></html>'''

    def write(path, content):
        fp = OUT + path + ('index.html' if path.endswith('/') else '')
        os.makedirs(os.path.dirname(fp), exist_ok=True)
        open(fp, 'w', encoding='utf8').write(content)

    def card(p):
        return f'<a class="card {kc(p["cat"])}" href="{p["url"]}"><div class="im"><img src="{p["img"]}" alt="" loading="lazy"></div><span class="kick">{p["cat"]}</span><h3>{p["t"]}</h3><p>{p["e"]}</p><time class="date">{p["d"]}</time></a>'

    def st(p):
        return f'<a class="st {kc(p["cat"])}" href="{p["url"]}"><div class="im"><img src="{p["img"]}" alt="" loading="lazy"></div><span class="kick">{p["cat"]}</span><h3>{p["t"]}</h3><time class="date">{p["d"]}</time></a>'

    def si(p):
        return f'<a class="si {kc(p["cat"])}" href="{p["url"]}"><div class="im"><img src="{p["img"]}" alt="" loading="lazy"></div><div><span class="kick">{p["cat"]}</span><h3>{p["t"]}</h3><time class="date">{p["d"]}</time></div></a>'

    def mostread(items, title='سب سے زیادہ پڑھی گئی'):
        return f'<div class="box mr"><h4>{title}</h4>' + ''.join(f'<a href="{p["url"]}"><span>{i + 1}</span><div>{p["t"]}<time class="date">{p["d"]}</time></div></a>' for i, p in enumerate(items)) + '</div>'

    def sec(name, items, link=None, cls=None):
        if not items:
            return ''
        more = f'<a href="{link}">مزید خبریں ←</a>' if link else ''
        return f'<section class="wrap sec {cls if cls is not None else kc(name)}"><div class="sh"><h2>{name}</h2>{more}</div><div class="g4{" feat" if len(items) in (3, 5) else ""}">{"".join(card(p) for p in items)}</div></section>'

    video_band = f'''<section class="tvfull"><div class="player">{player_html}</div>
<div class="wrap tvinfo"><span class="badge"><i></i>لائیو</span><h2>{live_title}</h2><p class="lede">{live_desc}</p><a class="live" href="{TV_URL}"><i></i>لائیو ٹی وی</a></div></section>'''

    def avatar(p, size=''):
        if p['aimg']:
            return f'<span class="av {size}"><img src="{p["aimg"]}" alt="{p["author"]}"></span>'
        ini = (p['author'] or 'ک')[:1]
        return f'<span class="av {size} ini">{ini}</span>'

    def colcard(p):
        return f'''<a class="colc" href="{p["url"]}">{avatar(p)}<span class="cw">{p["author"] or "کالم نگار"}</span><h3>{p["t"]}</h3><time class="date">{p["d"]}</time></a>'''

    def colrow(p):
        return f'''<a class="colr" href="{p["url"]}">{avatar(p, 'sm')}<div><span class="cw">{p["author"] or "کالم نگار"}</span><h3>{p["t"]}</h3></div></a>'''

    colurl = f'/category/{CSLUG[COL]}/'
    colhead = f'<div class="colhd"><h2>{COL}</h2><a href="{colurl}">تمام کالم ←</a></div>'
    col_rail = col_right = ''
    col_left = ''
    if columns:
        f0 = columns[0]
        feat = f'''<a class="colf" href="{f0["url"]}">{avatar(f0, 'lg')}<span class="cw">{f0["author"] or "کالم نگار"}</span><h3>{f0["t"]}</h3><p>{f0["e"]}</p></a>'''
        col_left = '' if S.get('home_left_box') == 'latest' else f'<div class="colbox main {os.environ.get("COLSTYLE", "cs1")}">{colhead}{feat}{"".join(colrow(p) for p in columns[1:4])}</div>'

    # ---------- home ----------
    if posts:
        lead = next((p for p in posts if p['placement'] == 'lead'), posts[0])
        rest = [p for p in posts if p is not lead]
        top = [p for p in rest if p['placement'] == 'top'][:2]
        top += [p for p in rest if p not in top][:2 - len(top)]
        mr = [p for p in rest if p not in top][:5]
        sections = [sec(c, [p for p in posts if p['cat'] == c][:5], f'/category/{CSLUG[c]}/') for c in cats_used]
        mid = cats_used.index('سیاست') if 'سیاست' in cats_used else (len(sections) // 2 or 1)
        ntop = 1 if col_right else 2
        mrn = 5
        home = f'''{col_rail}<section class="wrap top"><div class="col"><div class="minitv"><div class="mt-h"><span class="badge"><i></i>لائیو</span><a href="{TV_URL}">لائیو ٹی وی ←</a></div><div class="mt-p">{player_html}</div></div>{"".join(st(p) for p in top[:ntop])}{col_right}</div>
<div class="col lead {kc(lead["cat"])}"><a href="{lead["url"]}"><div class="im"><img src="{lead["img"]}" alt=""></div><span class="kick">{lead["cat"]}</span><h1>{lead["t"]}</h1><p>{lead["e"]}</p><time class="date">{lead["d"]}</time></a></div>
<div class="col">{col_left or mostread(mr[:mrn], 'تازہ ترین خبریں')}</div></section>
{"".join(sections[:mid])}{video_band}{"".join(sections[mid:])}'''
        lead_img = lead['img']
    else:
        home = video_band
        lead_img = '/assets/img/logo.avif'
    write('/', shell('', esc('ARL TV: پاکستان اور دنیا بھر کی مستند خبریں، سیاست، کھیل، معیشت اور لائیو ٹی وی۔'), lead_img, 'ہوم', home, '/'))

    # ---------- articles ----------
    for p in posts + columns:
        others = [q for q in posts if q is not p]
        share_url = urllib.parse.quote(SITE + p['url'], safe='')
        txt = urllib.parse.quote(p['title'] + ' ' + SITE + p['url'], safe='')
        caturl = f'/category/{CSLUG[p["cat"]]}/' if p['cat'] in CSLUG else '/'
        same = [q for q in (columns if p['cat'] == COL else others) if q is not p]
        main = f'''<div class="wrap art {kc(p["cat"])}"><article class="post"><div class="crumbs"><a href="/">ہوم</a> / <a href="{caturl}">{p["cat"]}</a></div>
<h1>{p["t"]}</h1>{f'<div class="byline">{avatar(p, "lg")}<div><span class="cw">{p["author"] or "کالم نگار"}</span><small>{COL}</small></div></div>' if p["cat"] == COL else ''}<div class="meta"><span>{p["d"]}</span><span>{p["author"] if p["cat"] == COL and p["author"] else "اے آر ایل نیوز ڈیسک"}</span>
<div class="share"><a class="wa" href="https://wa.me/?text={txt}" target="_blank" rel="noopener">واٹس ایپ</a><a class="fb" href="https://www.facebook.com/sharer/sharer.php?u={share_url}" target="_blank" rel="noopener">فیس بک</a><a class="x" href="https://x.com/intent/post?url={share_url}" target="_blank" rel="noopener">X</a></div></div>
{'' if p["cat"] == COL and p["img"].endswith('logo.avif') else f'<div class="fi"><img src="{p["img"]}" alt=""></div>'}<div class="body">{p["body"]}</div></article>
<aside class="side">{mostread(others[:5])}<div>{"".join(si(q) for q in (same or others)[:4])}</div></aside></div>
{sec("مزید خبریں", (same[4:] or others)[:5] if len(same) > 4 else [q for q in others if q not in same][:5], None, kc(p["cat"]))}'''
        write(p['url'], shell(p['title'], p['e'], p['img'], p['cat'], main, p['url']))

    # ---------- sections (plus the old WordPress section addresses) ----------
    for c, slug in CATS:
        items = [p for p in allposts if p['cat'] == c]
        if c == COL:
            if items:
                main = f'''<section class="chead {kc(c)}"><div class="wrap"><h1>{c}</h1><p>ہمارے کالم نگاروں کی تحریریں اور تجزیے</p></div></section>
<section class="wrap colpage"><div class="colgrid">{"".join(colcard(p) for p in items)}</div></section>'''
            else:
                main = f'<section class="chead {kc(c)}"><div class="wrap"><h1>{c}</h1><p>ہمارے کالم نگاروں کی تحریریں اور تجزیے</p></div></section><section class="wrap"><div class="empty"><p>کالم جلد شائع کیے جائیں گے۔</p><a class="live" href="/"><i></i>تازہ خبریں دیکھیں</a></div></section>'
        elif items:
            lead = items[0]
            others = [q for q in posts if q['cat'] != c][:5]
            main = f'''<section class="chead {kc(c)}"><div class="wrap"><h1>{c}</h1><p>{len(items)} خبریں</p></div></section>
<section class="wrap cat-top {kc(c)}"><div class="lead"><a href="{lead["url"]}"><div class="im"><img src="{lead["img"]}" alt=""></div><h1>{lead["t"]}</h1><p>{lead["e"]}</p><time class="date">{lead["d"]}</time></a></div>
<aside>{mostread(others, 'دیگر اہم خبریں')}</aside></section>
{sec('مزید ' + c, items[1:], None, kc(c)) if len(items) > 1 else ''}'''
        else:
            main = f'<section class="wrap"><div class="empty"><h1>{c}</h1><p>اس زمرے میں جلد نئی خبریں شامل کی جائیں گی۔</p><a class="live" href="/"><i></i>تازہ خبریں دیکھیں</a></div></section>'
        page = shell(c, esc(f'ARL TV پر {c} کی تازہ ترین اور مستند خبریں۔'), items[0]['img'] if items else '/assets/img/logo.avif', c, main, f'/category/{slug}/')
        write(f'/category/{slug}/', page)
        write(f'/{slug}/', page)

    # ---------- live tv ----------
    tvmain = f'''<section class="tvfull"><div class="player">{player_html}</div>
<div class="wrap tvinfo"><span class="badge"><i></i>لائیو</span><h1>{live_title}</h1><p class="lede">{live_desc}</p><p class="hint">آواز کے لیے پلیئر پر ٹیپ کریں</p></div></section>
{sec("تازہ ترین خبریں", posts[:5], None, '')}'''
    write(TV_URL, shell('لائیو ٹی وی', live_desc, thumb, 'tv', tvmain, TV_URL))

    # ---------- 404, robots, sitemap, old addresses ----------
    nf = '<section class="wrap"><div class="empty"><h1>یہ صفحہ موجود نہیں</h1><p>جو صفحہ آپ تلاش کر رہے ہیں وہ ہٹا دیا گیا ہے یا اس کا پتہ بدل گیا ہے۔</p><a class="live" href="/"><i></i>ہوم پیج پر جائیں</a></div></section>'
    open(os.path.join(OUT, '404.html'), 'w', encoding='utf8').write(shell('صفحہ نہیں ملا', 'صفحہ نہیں ملا', '/assets/img/logo.avif', '', nf, '/404'))
    open(os.path.join(OUT, 'robots.txt'), 'w').write(f'User-agent: *\nDisallow: /admin/\nAllow: /\nSitemap: {SITE}/sitemap.xml\n')
    urls = ['/', TV_URL] + [p['url'] for p in allposts] + [f'/category/{s}/' for c, s in CATS if c in cats_used]
    open(os.path.join(OUT, 'sitemap.xml'), 'w', encoding='utf8').write(
        '<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
        + ''.join(f'<url><loc>{SITE}{urllib.parse.quote(u)}</loc></url>' for u in urls) + '</urlset>')
    write('/author/admin/', f'<!doctype html><meta http-equiv="refresh" content="0;url=/"><link rel="canonical" href="{SITE}/">')
    print(f'built {len(posts)} articles')


if __name__ == '__main__':
    main()
