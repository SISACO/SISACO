#!/usr/bin/env python3
"""Redraws the stat cards and the banner's live line from your real GitHub data."""
import datetime as dt, json, math, os, pathlib, random, re, sys, urllib.request
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen

HERE = pathlib.Path(__file__).resolve().parent
ASSETS = HERE.parent / 'assets'
LOGIN = os.environ.get('PROFILE_LOGIN', 'sisaco')
FONT = lambda n: TTFont(HERE / 'fonts' / n)
fonts = {'bold': FONT('grenze-gotisch-latin-800-normal.woff2'),
         'med': FONT('grenze-gotisch-latin-600-normal.woff2'),
         'serif': FONT('grenze-latin-500-normal.woff2')}

def text(s,x,y,size,font='med',fill='#fff',anchor='start',extra=''):
    f=fonts[font];gs=f.getGlyphSet();cm=f.getBestCmap();k=size/f['head'].unitsPerEm
    adv=0;parts=[]
    for c in s:
        g=cm.get(ord(c),'.notdef');p=SVGPathPen(gs);gs[g].draw(p)
        if p.getCommands(): parts.append(f'<path transform="translate({adv} 0)" d="{p.getCommands()}"/>')
        adv+=gs[g].width
    w=adv*k
    x-= {'start':0,'middle':w/2,'end':w}[anchor]
    return f'<g transform="translate({x:.1f} {y}) scale({k:.5f} {-k:.5f})" fill="{fill}" {extra}>{"".join(parts)}</g>'
D={'0':'01110 10001 10011 10101 11001 10001 01110','1':'00100 01100 00100 00100 00100 00100 01110',
'2':'01110 10001 00001 00010 00100 01000 11111','3':'11110 00001 00001 01110 00001 00001 11110',
'4':'00010 00110 01010 10010 11111 00010 00010','5':'11111 10000 11110 00001 00001 10001 01110',
'6':'00110 01000 10000 11110 10001 10001 01110','7':'11111 00001 00010 00100 01000 01000 01000',
'8':'01110 10001 10001 01110 10001 10001 01110','9':'01110 10001 10001 01111 00001 00010 01100'}
random.seed(7)
def scatter(): return f'--x:{random.randint(-40,40)}px;--y:{random.randint(-40,40)}px'
def digits(s,x,y,p,fill):
    o=[];cx=x
    for ch in s:
        for r,row in enumerate(D[ch].split()):
            for c,b in enumerate(row):
                if b=='1': o.append(f'<circle class="fly" style="{scatter()};animation-delay:{c*.05+r*.02:.2f}s" cx="{cx+c*p}" cy="{y+r*p}" r="{p*.43:.1f}" fill="{fill}"/>')
        cx+=6*p
    return ''.join(o)
def star(x,y,r,fill,cls='tw',d=0):
    q=r*.14
    return f'<path class="{cls}" style="animation-delay:{d}s" fill="{fill}" d="M{x} {y-r}C{x+q} {y-q} {x+q} {y-q} {x+r} {y}C{x+q} {y+q} {x+q} {y+q} {x} {y+r}C{x-q} {y+q} {x-q} {y+q} {x-r} {y}C{x-q} {y-q} {x-q} {y-q} {x} {y-r}Z"/>'
def frame(x,y,w,h,c=18):  # notched gothic plate
    return (f'M{x+c} {y}H{x+w-c}Q{x+w-c} {y+c} {x+w} {y+c}V{y+h-c}Q{x+w-c} {y+h-c} {x+w-c} {y+h}'
            f'H{x+c}Q{x+c} {y+h-c} {x} {y+h-c}V{y+c}Q{x+c} {y+c} {x+c} {y}Z')
CSS='''
.fly{animation:fly 8s cubic-bezier(.2,.8,.2,1) infinite both}
@keyframes fly{0%{transform:translate(var(--x),var(--y));opacity:0}14%,88%{transform:none;opacity:1}100%{transform:translate(var(--x),var(--y));opacity:0}}
.tw{transform-box:fill-box;transform-origin:center;animation:tw 2.6s ease-in-out infinite}
@keyframes tw{50%{transform:scale(.45) rotate(45deg);opacity:.5}}
.tick{animation:tick 18s linear infinite}@keyframes tick{to{transform:translateX(-50%)}}
.sweep{animation:sweep 4s linear infinite}@keyframes sweep{from{transform:translateX(0)}to{transform:translateX(262px)}}
.on{animation:on 8s steps(1) infinite both}@keyframes on{0%{opacity:.08}8%,92%{opacity:1}}
@media (prefers-reduced-motion:reduce){*{animation:none!important}}
'''
def build(mode,d):
    random.seed(7)
    dk=mode=='dark'
    bg='#070707' if dk else '#f3f2f0'; card='#0f0f10' if dk else '#f4f4f5'; line='#2c2c2f' if dk else '#cfcfd4'
    ink='#f4f4f4' if dk else '#0a0a0a'; grey='#8a8a90' if dk else '#66666e'; dim='#232326' if dk else '#dcdce0'; red='#e10a17'
    W,H=1000,584
    o=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 350 {W} {H}"><style>{CSS}</style>',
       f'<rect y="350" width="{W}" height="{H}" fill="{bg}"/>']
    # cards
    pos=[(10+i*330,356+j*284) for j in range(2) for i in range(3)]
    def head(i,title,sub):
        x,y=pos[i]
        o.append(f'<path d="{frame(x,y,320,274)}" fill="{card}" stroke="{line}"/>')
        o.append(text(title,x+28,y+44,28,'bold',ink)); o.append(text(sub,x+28,y+66,17,'med',grey))
        o.append(star(x+288,y+36,10,red,d=i*.3)); return x,y
    def foot(x,y,a,b): o.append(text(a,x+28,y+250,16,'med',grey)); o.append(text(b,x+292,y+250,17,'bold',ink,'end'))
    x,y=head(0,'Commits','This year')
    o.append(num(d['commits'],x+32,y+92,11,ink))
    for c in range(24):
        h=level(d['weeks'][c],max(d['weeks']),6)
        for r in range(6):
            o.append(f'<circle cx="{x+33+c*11}" cy="{y+226-r*10}" r="3.6" fill="{red if r<h else dim}"/>')
    foot(x,y,'All contributions',f"{d['total']:,}")
    x,y=head(1,'Languages','By bytes of code')
    for k,(n,h,col) in enumerate((n,level(v,100,14),c) for (n,v),c in zip(d['langs'],[red,ink,grey,line])):
        bx=x+34+k*69
        for r in range(14):
            for c in range(4):
                px,py=bx+c*10,y+216-r*10
                o.append(f'<circle cx="{px}" cy="{py}" r="2" fill="{dim}"/>')
                if r<h:o.append(f'<circle class="fly" style="{scatter()};animation-delay:{k*.15+r*.04:.2f}s" cx="{px}" cy="{py}" r="4.2" fill="{col}"/>')
        o.append(text(n,bx+15,y+250,16,'bold',ink,'middle'))
    x,y=head(2,'Pulse','Activity, last 30 days')
    o.append(num(d['month_total'],x+32,y+90,8,ink)); o.append(text('contributions',x+44+len(str(d['month_total']))*48,y+140,19,'med',grey))
    top=max(d['month']) or 1
    pts=[round(v/top*11) for v in d['month']]
    path='M'+'L'.join(f'{x+28+i*(264/29):.1f} {y+205-v*5}' for i,v in enumerate(pts))
    o.append(f'<path d="{path}" fill="none" stroke="{grey}" stroke-width="3" stroke-linecap="round" stroke-dasharray="0 6"/>')
    o.append(f'<clipPath id="sw"><rect class="sweep" x="{x-12}" y="{y+140}" width="40" height="90"/></clipPath><path clip-path="url(#sw)" d="{path}" fill="none" stroke="{red}" stroke-width="6" stroke-linecap="round" stroke-dasharray="0 6"/>')
    foot(x,y,'Peak day: '+d['peak'],'Alive' if d['month_total'] else 'Quiet')
    x,y=head(3,'Streak','Days in a row')
    o.append(num(d['streak'],x+32,y+90,10,red))
    for k,(dname,v) in enumerate(d['week']):
        bx=x+40+k*40
        for r in range(8): o.append(f'<circle cx="{bx}" cy="{y+224-r*8}" r="{3 if r<level(v,max(c for _,c in d['week']),8) else 1.6}" fill="{(red if k==6 else ink) if r<level(v,max(c for _,c in d['week']),8) else line}"/>')
        o.append(text(dname,bx,y+250,15,'bold',ink,'middle'))
    x,y=head(4,'Pull requests','All time')
    o.append(num(d['prs'],x+32,y+92,10,ink))
    n=0; share=level(d['merged'],d['prs'],36)
    for r in range(3):
        for c in range(12):
            on=n<share
            o.append(f'<rect class="{"on" if on else ""}" style="animation-delay:{n*.05:.2f}s" x="{x+30+c*22}" y="{y+170+r*20}" width="18" height="16" rx="3" fill="{(red if n==share-1 else ink) if on else dim}"/>');n+=1
    foot(x,y,'Merged',f"{round(100*d['merged']/d['prs']) if d['prs'] else 0}%")
    x,y=head(5,'Stars','Across public repos')
    o.append(num(d['stars'],x+32,y+92,11,ink))
    for k in range(7):
        o.append(star(x+45+k*38,y+200,17 if k%2==0 else 11,red if k%2==0 else grey,d=k*.25))
    foot(x,y,'Followers',f"{d['followers']:,}")
    o.append('</svg>')
    (ASSETS/f'stats-{mode}.svg').write_text(''.join(o))

def level(value, top, steps):
    """Scale value to 0..steps, keeping anything above zero visible."""
    return 0 if not value or not top else max(1, round(value / top * steps))

def num(value, x, y, pitch, fill):
    s = str(value)
    return digits(s, x, y, min(pitch, round(264 / (6 * len(s)), 1)), fill)

def gql(query, **variables):
    req = urllib.request.Request('https://api.github.com/graphql',
        json.dumps({'query': query, 'variables': variables}).encode(),
        {'Authorization': 'bearer ' + os.environ['GH_TOKEN'], 'User-Agent': 'profile-readme'})
    with urllib.request.urlopen(req, timeout=30) as r:
        out = json.load(r)
    if out.get('errors'):
        sys.exit(f"GitHub API error: {out['errors']}")
    return out['data']

def calendar(start, end):
    c = gql("""query($l:String!,$f:DateTime!,$t:DateTime!){user(login:$l){contributionsCollection(from:$f,to:$t){
      totalCommitContributions contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}""",
      l=LOGIN, f=start.isoformat(), t=end.isoformat())['user']['contributionsCollection']
    days = {d['date']: d['contributionCount'] for w in c['contributionCalendar']['weeks'] for d in w['contributionDays']}
    return c, days

def fetch():
    now = dt.datetime.now(dt.timezone.utc)
    year, _ = calendar(now.replace(month=1, day=1, hour=0, minute=0, second=0, microsecond=0), now)
    _, days = calendar(now - dt.timedelta(days=364), now)
    u = gql("""query($l:String!){user(login:$l){followers{totalCount}
      all:pullRequests{totalCount} merged:pullRequests(states:MERGED){totalCount}}}""", l=LOGIN)['user']
    stars, sizes, after = 0, {}, None
    while True:
        r = gql("""query($l:String!,$a:String){user(login:$l){repositories(first:100,after:$a,ownerAffiliations:OWNER,isFork:false,privacy:PUBLIC){
          pageInfo{hasNextPage endCursor} nodes{stargazerCount languages(first:10){edges{size node{name}}}}}}}""", l=LOGIN, a=after)['user']['repositories']
        for repo in r['nodes']:
            stars += repo['stargazerCount']
            for e in repo['languages']['edges']:
                sizes[e['node']['name']] = sizes.get(e['node']['name'], 0) + e['size']
        if not r['pageInfo']['hasNextPage']:
            break
        after = r['pageInfo']['endCursor']
    return shape(now.date(), days, year, u, stars, sizes)

def shape(today, days, year, u, stars, sizes):
    seq = [days.get((today - dt.timedelta(days=i)).isoformat(), 0) for i in range(364, -1, -1)]
    streak = 0
    # an empty today does not break the streak until the day is over
    for v in reversed(seq if seq[-1] else seq[:-1]):
        if not v:
            break
        streak += 1
    month = seq[-30:]
    names = {'TypeScript': 'TS', 'JavaScript': 'JS', 'Jupyter Notebook': 'Jupyter'}
    top = sorted(sizes.items(), key=lambda kv: -kv[1])[:4]
    day = lambda i: today - dt.timedelta(days=i)
    peak = day(29 - month.index(max(month))).strftime('%A') if any(month) else 'none yet'
    return {'commits': year['totalCommitContributions'],
            'total': year['contributionCalendar']['totalContributions'],
            'weeks': [sum(seq[-168:][i * 7:i * 7 + 7]) for i in range(24)],
            'langs': [(names.get(n, n[:7]), v * 100 / top[0][1]) for n, v in top],
            'month': month, 'month_total': sum(month), 'peak': peak, 'streak': streak,
            'week': [(day(i).strftime('%a')[0], seq[-1 - i]) for i in range(6, -1, -1)],
            'prs': u['all']['totalCount'], 'merged': u['merged']['totalCount'],
            'stars': stars, 'followers': u['followers']['totalCount'],
            'stamp': today.strftime('%d %b %Y')}

def live_line(mode, d):
    path = ASSETS / f'banner-{mode}.svg'
    ink = '#e9e7e4' if mode == 'dark' else '#0b0b0b'
    line = text(f"{d['total']:,} contributions this year, {d['stamp']}", 500, 736, 13, 'serif', ink)
    path.write_text(re.sub(r'<!--live-->.*?<!--/live-->', lambda _: f'<!--live-->{line}<!--/live-->', path.read_text(), flags=re.S))

if __name__ == '__main__':
    data = fetch()
    for mode in ('dark', 'light'):
        build(mode, data)
        live_line(mode, data)
