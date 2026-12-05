#!/usr/bin/env python3
"""Render every profile card into profile/cards/, using only SVG, CSS keyframes and SMIL.

Edit CONFIG below. STATIC=1 renders the final frame of every animation.
Without GITHUB_TOKEN (or if a request fails) cards are built from SAMPLE data and say so.
"""
import base64, io, json, math, os, random, re, urllib.request
from datetime import date, timedelta
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools import subset
from PIL import Image, ImageDraw

CONFIG = {
    "user": "sainivedhh",
    "name": "Sai Nivedh S",
    "roles": ["Cyber Security Student", "Red Hat Certified System Administrator", "Security Tool Builder", "Creator of VibeBird"],
    "location": "Chennai, India",
    "college": "B.Tech CSE (Cyber Security), Amrita, 2023-2027",
    "learning": "Learning: C++, Python, Linux",
    "chat": [
        ("Who are you?", "Sai Nivedh, final-year cyber security student."),
        ("What do you build?", "Security tools: scanners, triage and detection."),
        ("What are you learning?", "Going deeper into C++, Python and Linux."),
        ("Anything outside code?", "VibeBird, my lyrics channel: 1.6M+ YouTube subs."),
    ],
    # (name, line 1, line 2, language, tech icon slugs)
    "projects": [
        ("APIEndpointVulnScanner", "Finds auth bypass and privilege escalation", "across JWT, HMAC, OAuth 2.0 and more.", "Python", ["python", "jsonwebtokens"]),
        ("VulnPilot", "AI-assisted DevSecOps pipeline enforcing", "security policy on Kubernetes apps.", "Python", ["python", "docker", "kubernetes"]),
        ("CrateShield-LLM", "Labels Rust crate versions without running", "them; an LLM checks taint-selected code.", "Rust", ["rust"]),
        ("E2EEMemoryForensicsWithYARA", "Extracts plaintext artifacts, IOCs and", "YARA-validated threats from RAM.", "Python", ["python", "linux"]),
    ],
    # (platform, slug, handle, solved, goal). Put real handles and counts here; None shows a placeholder.
    "coding": [
        ("LeetCode", "leetcode", "sainivedh", 0, 500),
        ("CodeChef", "codechef", "sainivedhh", 0, 300),
        ("GeeksforGeeks", "geeksforgeeks", "sainivedh", 0, 300),
        ("HackerRank", "hackerrank", "sainivedhh", 0, 200),
    ],
    # Empty URL = button is drawn but not linked.
    "links": [
        ("Email", "gmail", "mailto:sainivedh273@gmail.com"), ("LinkedIn", "linkedin", "https://www.linkedin.com/in/sainivedhh/"), ("LeetCode", "leetcode", "https://leetcode.com/u/sainivedh/"),
        ("CodeChef", "codechef", "https://www.codechef.com/users/sainivedhh"), ("GfG", "geeksforgeeks", "https://www.geeksforgeeks.org/profile/sainivedh"), ("HackerRank", "hackerrank", "https://www.hackerrank.com/profile/sainivedhh"),
        ("YouTube", "youtube", "https://www.youtube.com/@VibeBird./"),
    ],
}
RINGS = [
    ("LANGUAGES & WEB", "#FF8A3D", "python cplusplus c go rust javascript typescript dart flutter html5 css nodedotjs".split()),
    ("SECURITY & LINUX", "#FFD45C", "linux redhat gnubash kalilinux wireshark burpsuite owasp metasploit jsonwebtokens ubuntu arduino espressif".split()),
    ("CLOUD & DATA", "#8FD694", "docker kubernetes githubactions git fastapi flask postgresql redis sqlite rabbitmq mqtt scikitlearn".split()),
]

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "cards"
STATIC = os.environ.get("STATIC") == "1"
BG, BORDER, TEXT, MUTED = "#0F1012", "#26292E", "#F3EEE6", "#A29C94"
TAN, BUT, SAGE, BLUSH = "#FF8A3D", "#FFD45C", "#8FD694", "#FF9EB1"
HEAT = ["#1C1E22", "#2E4429", "#4C7A38", "#8FD694", "#FFD45C", "#FF8A3D"]
SOLID = [TAN, BLUSH, SAGE, BUT]
ICONS = json.loads((ROOT / "icons.json").read_text())
FONTS = {k: ROOT / "fonts" / f for k, f in {
    "r": "bricolage-grotesque-latin-500-normal.woff", "b": "bricolage-grotesque-latin-700-normal.woff",
    "x": "bricolage-grotesque-latin-800-normal.woff", "m": "fragment-mono-latin-400-normal.woff"}.items()}
_METRICS = {}


def esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def width(s, f, size):
    if f not in _METRICS:
        t = TTFont(FONTS[f])
        _METRICS[f] = (t.getBestCmap(), t["hmtx"], t["head"].unitsPerEm)
    cmap, hmtx, upm = _METRICS[f]
    return sum(hmtx[cmap.get(ord(c), ".notdef")][0] for c in str(s)) * size / upm


class Card:
    def __init__(self, w, h, label, frame=True):
        self.w, self.h, self.label, self.frame = w, h, label, frame
        self.body, self.css, self.defs, self.chars = [], [], [], {k: set() for k in FONTS}

    def add(self, *s):
        self.body.extend(s)

    def t(self, x, y, s, f="r", size=18, fill=TEXT, anchor="start", extra=""):
        self.chars[f].update(str(s))
        return f'<text x="{x:.1f}" y="{y:.1f}" class="f{f}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" {extra}>{esc(s)}</text>'

    def text(self, *a, **k):
        self.add(self.t(*a, **k))

    def anim(self, cls, frames, rule):
        """Register a keyframe animation. In STATIC mode elements keep their base (final) state."""
        if not STATIC:
            self.css.append(f"@keyframes {cls}{{{frames}}}.{cls}{{animation:{rule.replace('N', cls, 1)}}}")

    def smil(self, tag):
        return "" if STATIC else tag

    def save(self, name):
        faces = []
        for k, used in self.chars.items():
            if not used:
                continue
            font = TTFont(FONTS[k])
            opt = subset.Options()
            opt.flavor = "woff"
            sub = subset.Subsetter(opt)
            sub.populate(text="".join(sorted(used)))
            sub.subset(font)
            buf = io.BytesIO()
            font.flavor = "woff"
            font.save(buf)
            data = base64.b64encode(buf.getvalue()).decode()
            faces.append(f"@font-face{{font-family:F{k};src:url(data:font/woff;base64,{data}) format('woff')}}.f{k}{{font-family:F{k},{'monospace' if k == 'm' else 'sans-serif'}}}")
        frame = f'<rect x=".5" y=".5" width="{self.w-1}" height="{self.h-1}" rx="18" fill="{BG}" stroke="{BORDER}"/>' if self.frame else ""
        # SMIL ignores media queries, so animations are switched off in CSS; base states are the final frame.
        reduce = "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" viewBox="0 0 {self.w} {self.h}" role="img" aria-label="{esc(self.label)}">'
               f'<style>{"".join(faces)}{"".join(self.css)}{reduce}</style><defs>{"".join(self.defs)}</defs>{frame}{"".join(self.body)}</svg>')
        (OUT / f"{name}.svg").write_text(svg)


def icon(card, slug, x, y, size, fill=None, extra=""):
    """simple-icons logo, or a lettered stand-in for brands the package does not ship."""
    if slug in ICONS:
        i = ICONS[slug]
        return f'<path transform="translate({x:.1f} {y:.1f}) scale({size/24:.3f})" d="{i["path"]}" fill="{fill or "#"+i["hex"]}" {extra}/>'
    return card.t(x + size / 2, y + size * .82, "in", "x", round(size * .95), fill or "#0A66C2", "middle")


def ball_colour(slug):
    h = ICONS[slug]["hex"]
    r, g, b = (int(h[i:i+2], 16) for i in (0, 2, 4))
    if .299*r + .587*g + .114*b > 165:
        r, g, b = int(r*.55), int(g*.55), int(b*.55)
    return f"#{r:02x}{g:02x}{b:02x}"


# ---------------------------------------------------------------- data
def sample():
    rnd = random.Random(7)
    end = date.today()
    start = end - timedelta(days=52*7 + (end.weekday()+1) % 7)
    days = [(start + timedelta(i), max(0, int(rnd.gauss(2, 3)))) for i in range((end-start).days+1)]
    return {"sample": True, "days": days, "total": sum(c for _, c in days), "commits": 420, "prs": 24, "issues": 11,
            "stars": 18, "followers": 25, "repos": 30, "contrib": 4, "years": 3,
            "langs": [("Python", 52), ("C++", 16), ("JavaScript", 12), ("Rust", 9), ("Go", 6), ("Other", 5)],
            "achievements": [("Pull Shark", 2), ("Quickdraw", 1), ("YOLO", 1)], "ach_sample": True}


def fetch(url, data=None, headers=None):
    req = urllib.request.Request(url, data=data, headers={"User-Agent": "profile-cards", **(headers or {})})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read()


def load():
    d, token, user = sample(), os.environ.get("GITHUB_TOKEN"), CONFIG["user"]
    if token:
        q = """query($u:String!){user(login:$u){createdAt followers{totalCount} pullRequests{totalCount} issues{totalCount}
        repositoriesContributedTo(contributionTypes:[COMMIT,PULL_REQUEST,ISSUE]){totalCount}
        repositories(first:100,ownerAffiliations:OWNER,isFork:false,privacy:PUBLIC){totalCount nodes{stargazerCount languages(first:10){edges{size node{name}}}}}
        contributionsCollection{totalCommitContributions contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}"""
        try:
            r = json.loads(fetch("https://api.github.com/graphql", json.dumps({"query": q, "variables": {"u": user}}).encode(), {"Authorization": "bearer " + token}))
            u = r["data"]["user"]
            cc, repos = u["contributionsCollection"], u["repositories"]
            langs = {}
            for n in repos["nodes"]:
                for e in n["languages"]["edges"]:
                    langs[e["node"]["name"]] = langs.get(e["node"]["name"], 0) + e["size"]
            total = sum(langs.values()) or 1
            top = sorted(langs.items(), key=lambda x: -x[1])
            pct = [(k, 100*v/total) for k, v in top[:5]]
            if top[5:]:
                pct.append(("Other", 100*sum(v for _, v in top[5:])/total))
            d.update(sample=False, days=[(date.fromisoformat(x["date"]), x["contributionCount"]) for w in cc["contributionCalendar"]["weeks"] for x in w["contributionDays"]],
                     total=cc["contributionCalendar"]["totalContributions"], commits=cc["totalCommitContributions"], prs=u["pullRequests"]["totalCount"],
                     issues=u["issues"]["totalCount"], stars=sum(n["stargazerCount"] for n in repos["nodes"]), followers=u["followers"]["totalCount"],
                     repos=repos["totalCount"], contrib=u["repositoriesContributedTo"]["totalCount"],
                     years=max(0, (date.today()-date.fromisoformat(u["createdAt"][:10])).days//365), langs=pct or [("None", 100)])
        except Exception as e:
            print("GraphQL failed, using sample data:", e)
    try:
        html = fetch(f"https://github.com/{user}?tab=achievements").decode()
        found = {}
        for m in re.finditer(r'alt="Achievement: ([^"]+)"(.{0,600})', html, re.S):
            tier = re.search(r'achievement-tier-label[^>]*>\s*x(\d)', m.group(2).split('alt="Achievement:')[0])
            found[m.group(1)] = max(found.get(m.group(1), 1), int(tier.group(1)) if tier else 1)
        if found:
            d.update(achievements=list(found.items())[:6], ach_sample=False)
    except Exception as e:
        print("Achievements unavailable:", e)
    try:
        d["avatar"] = Image.open(io.BytesIO(fetch(f"https://avatars.githubusercontent.com/{user}?s=300"))).convert("RGB").resize((300, 300))
    except Exception as e:
        print("Avatar unavailable, using placeholder:", e)
        im = Image.new("RGB", (300, 300))
        dr = ImageDraw.Draw(im)
        for y in range(300):
            dr.line([(0, y), (300, y)], fill=(255, 138 + y*74//300, 61 + y*31//300))
        dr.ellipse((100, 62, 200, 162), fill=(15, 16, 18))
        dr.ellipse((55, 178, 245, 370), fill=(15, 16, 18))
        d["avatar"] = im
    return d


def title(c, s, d=None, sample_flag=None):
    c.text(32, 48, s, "x", 26)
    if sample_flag if sample_flag is not None else (d and d["sample"]):
        c.text(c.w-32, 46, "SAMPLE DATA", "m", 13, BUT, "end")


def jpeg(im):
    b = io.BytesIO()
    im.save(b, "JPEG", quality=85)
    return "data:image/jpeg;base64," + base64.b64encode(b.getvalue()).decode()


# ---------------------------------------------------------------- 1 header
def header(d):
    c = Card(1280, 520, f"{CONFIG['name']} profile header")
    cx, cy, r = 260, 260, 118
    weeks = [sum(n for _, n in d["days"][i:i+7]) for i in range(0, len(d["days"]), 7)][-52:]
    top = max(weeks) or 1
    for i, v in enumerate(weeks):
        a, ln = i*360/52, 6 + 30*v/top
        c.add(f'<rect x="{cx-2}" y="{cy-152-ln:.1f}" width="4" height="{ln:.1f}" rx="2" fill="{HEAT[min(5, 1+int(v/top*4.99)) if v else 0]}" transform="rotate({a:.2f} {cx} {cy})"/>')
    c.defs.append(f'<clipPath id="av"><circle cx="{cx}" cy="{cy}" r="{r}"/></clipPath><linearGradient id="ring" x1="0" y1="0" x2="1" y2="1"><stop stop-color="{TAN}"/><stop offset=".5" stop-color="{BUT}"/><stop offset="1" stop-color="{SAGE}"/></linearGradient>'
                  '<linearGradient id="scan" x1="0" y1="0" x2="0" y2="1"><stop stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".45"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>')
    c.anim("spin", "to{transform:rotate(360deg)}", "N 8s linear infinite")
    c.add(f'<g class="spin" style="transform-origin:{cx}px {cy}px"><circle cx="{cx}" cy="{cy}" r="{r+9}" fill="none" stroke="url(#ring)" stroke-width="6" stroke-dasharray="560 40 120 78"/></g>')
    if not STATIC:  # tiles assemble, then hand over to the photo
        rnd = random.Random(3)
        small = d["avatar"].resize((24, 24), Image.LANCZOS)
        step = 2*r/24
        c.anim("tile", "0%{transform:translate(var(--dx),var(--dy)) rotate(var(--r));opacity:0}18%,82%{transform:none;opacity:1}96%,100%{transform:translate(var(--dx),var(--dy)) rotate(var(--r));opacity:0}", "N 14s cubic-bezier(.2,.8,.2,1) infinite both")
        c.add('<g clip-path="url(#av)">')
        for j in range(24):
            for i in range(24):
                if math.hypot(i-11.5, j-11.5) > 12.2:
                    continue
                c.add(f'<rect class="tile" x="{cx-r+i*step:.1f}" y="{cy-r+j*step:.1f}" width="{step+.4:.1f}" height="{step+.4:.1f}" fill="#%02x%02x%02x" style="--dx:{rnd.randint(-90,90)}px;--dy:{rnd.randint(-90,90)}px;--r:{rnd.randint(-180,180)}deg;transform-box:fill-box;transform-origin:center;animation-delay:{rnd.random()*.7:.2f}s"/>' % small.getpixel((i, j)))
        c.add('</g>')
    c.anim("photo", "0%,22%{opacity:0}30%,76%{opacity:1}84%,100%{opacity:0}", "N 14s linear infinite")
    c.add(f'<image class="photo" href="{jpeg(d["avatar"])}" x="{cx-r}" y="{cy-r}" width="{2*r}" height="{2*r}" clip-path="url(#av)"/>')
    c.anim("scan", f"0%,35%{{transform:translateY(0);opacity:0}}37%{{opacity:1}}60%{{transform:translateY({2*r+60}px);opacity:1}}62%,100%{{opacity:0}}", "N 14s linear infinite")
    c.add(f'<g clip-path="url(#av)"><rect class="scan" x="{cx-r}" y="{cy-r-60}" width="{2*r}" height="60" fill="url(#scan)" opacity="0"/></g>')
    c.add(f'<circle cx="{cx}" cy="{cy}" r="210" fill="none" stroke="{BORDER}" stroke-dasharray="4 7"/>')
    c.anim("orbit", "to{transform:rotate(360deg)}", "N 40s linear infinite")
    c.anim("counter", "to{transform:rotate(-360deg)}", "N 40s linear infinite")
    c.add(f'<g class="orbit" style="transform-origin:{cx}px {cy}px">')
    for k, s in enumerate("python cplusplus linux redhat go rust docker git".split()):
        a = math.radians(k*45+22)
        x, y = cx+210*math.cos(a), cy+210*math.sin(a)
        c.add(f'<g class="counter" style="transform-origin:{x:.1f}px {y:.1f}px"><circle cx="{x:.1f}" cy="{y:.1f}" r="22" fill="#F3EEE6"/>{icon(c, s, x-12, y-12, 24, ball_colour(s))}</g>')
    c.add('</g>')
    bubble = "open to work"
    bw = width(bubble, "m", 14)+38
    c.add(f'<rect x="{cx+40}" y="{cy+88}" width="{bw:.0f}" height="30" rx="15" fill="{BG}" stroke="{SAGE}"/><circle cx="{cx+56}" cy="{cy+103}" r="4" fill="{SAGE}"/>')
    c.text(cx+68, cy+108, bubble, "m", 14)
    X = 540
    c.text(X, 100, "~/github $ whoami", "m", 20, SAGE)
    c.text(X-3, 180, CONFIG["name"], "x", 70)
    roles = CONFIG["roles"]
    total = 4*len(roles)
    for i, role in enumerate(roles):
        w = width(role, "m", 24)
        a, b = i/len(roles)*100, (i+1)/len(roles)*100
        span = b-a
        c.anim(f"role{i}", f"0%{{opacity:0}}{a:.2f}%{{opacity:0}}{a+.01:.2f}%,{b-.01:.2f}%{{opacity:1}}{b:.2f}%,100%{{opacity:0}}", f"N {total}s linear infinite")
        c.anim(f"type{i}", f"0%,{a:.2f}%{{transform:translateX(0)}}{a+span*.4:.2f}%,{a+span*.8:.2f}%{{transform:translateX({w:.1f}px)}}{b:.2f}%,100%{{transform:translateX(0)}}", f"N {total}s steps({len(role)*2},end) infinite")
        hidden = "" if i == 0 else 'opacity="0"'
        # the cover slides right in steps to reveal the text; at rest (static) it sits past the text
        c.add(f'<g class="role{i}" {hidden}>{c.t(X, 230, role, "m", 24, BUT)}<g class="type{i}" transform="translate({w+3:.1f} 0)">'
              f'{"" if STATIC else f"<rect x={chr(34)}{X}{chr(34)} y={chr(34)}206{chr(34)} width={chr(34)}{w+4:.0f}{chr(34)} height={chr(34)}32{chr(34)} fill={chr(34)}{BG}{chr(34)}/>"}'
              f'<rect x="{X}" y="209" width="12" height="26" fill="{TAN}"/></g></g>')
    for k, (kind, s) in enumerate([("pin", CONFIG["location"]), ("cap", CONFIG["college"]), ("book", CONFIG["learning"])]):
        y = 286+k*38
        path = {"pin": "M10 1a7 7 0 0 1 7 7c0 5-7 11-7 11S3 13 3 8a7 7 0 0 1 7-7zm0 4a3 3 0 1 0 0 6 3 3 0 0 0 0-6z",
                "cap": "M10 3l10 5-10 5L0 8zM4 11v4c3 3 9 3 12 0v-4l-6 3z",
                "book": "M1 3c3-2 6-1 8 1v14c-2-2-5-2-8-1zM19 3c-3-2-6-1-8 1v14c2-2 5-2 8-1z"}[kind]
        c.add(f'<path transform="translate({X} {y-16})" d="{path}" fill="{TAN}" fill-rule="evenodd"/>')
        c.text(X+34, y, s, "r", 20, MUTED)
    for k, (v, lab) in enumerate([(d["followers"], "followers"), (d["stars"], "stars"), (d["repos"], "repos"), (d["total"], "contributions / yr")]):
        x = X+k*175
        c.text(x, 440, f"{v:,}", "x", 38, [TAN, BUT, SAGE, BLUSH][k])
        c.text(x, 466, lab, "m", 14, MUTED)
    if d["sample"]:
        c.text(1248, 40, "SAMPLE DATA", "m", 13, BUT, "end")
    c.save("header")


# ---------------------------------------------------------------- 2 chat
def about(d):
    msgs = [m for pair in CONFIG["chat"] for m in pair]
    h = 120 + len(msgs)*62
    c = Card(1280, h, "About me, as a chat")
    c.defs.append('<clipPath id="mini"><circle cx="62" cy="48" r="28"/></clipPath>')
    c.add(f'<image href="{jpeg(d["avatar"].resize((80, 80)))}" x="34" y="20" width="56" height="56" clip-path="url(#mini)"/><circle cx="84" cy="68" r="7" fill="{SAGE}" stroke="{BG}" stroke-width="3"/>')
    c.text(106, 44, CONFIG["name"], "b", 22)
    c.text(106, 70, "online · usually replies in a commit", "m", 14, MUTED)
    c.add(f'<path d="M1 96H1279" stroke="{BORDER}"/>')
    for i, m in enumerate(msgs):
        mine = i % 2 == 1
        w = width(m, "r", 19)+44
        x, y = (1248-w if mine else 32), 114+i*62
        s, p = (i*2.2+.3)/22*100, (i*2.2+1.4)/22*100
        c.anim(f"msg{i}", f"0%,{p:.2f}%{{opacity:0;transform:translateY(10px)}}{p+1.5:.2f}%,96%{{opacity:1;transform:none}}100%{{opacity:0}}", "N 22s ease-out infinite")
        c.add(f'<g class="msg{i}"><rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="46" rx="23" fill="{TAN if mine else "#22252A"}"/>{c.t(x+22, y+30, m, "r", 19, BG if mine else TEXT)}</g>')
        if not STATIC:
            c.anim(f"typ{i}", f"0%,{s:.2f}%{{opacity:0}}{s+.1:.2f}%,{p-.1:.2f}%{{opacity:1}}{p:.2f}%,100%{{opacity:0}}", "N 22s linear infinite")
            tx = 1176 if mine else 32
            dots = "".join(f'<circle cx="{tx+20+k*16}" cy="{y+23}" r="5" fill="{MUTED}"><animate attributeName="cy" values="{y+23};{y+16};{y+23};{y+23}" dur="1s" begin="{k*.15}s" repeatCount="indefinite"/></circle>' for k in range(3))
            c.add(f'<g class="typ{i}" opacity="0"><rect x="{tx}" y="{y}" width="72" height="46" rx="23" fill="#22252A"/>{dots}</g>')
    c.save("about")


# ---------------------------------------------------------------- 3 tech rings
def stack():
    c = Card(1280, 780, "Tech stack: " + ", ".join(ICONS[s]["title"] for _, _, l in RINGS for s in l))
    c.text(32, 48, "Tech Stack", "x", 26)
    c.defs.append('<radialGradient id="ball" cx=".38" cy=".32" r=".75"><stop stop-color="#fff"/><stop offset=".55" stop-color="#EAE3D6"/><stop offset="1" stop-color="#B7AD9E"/></radialGradient>')
    for n, (name, col, slugs) in enumerate(RINGS):
        cy, rx, ry, tilt = 180+n*235, 500, 58, (-3, 3, -3)[n]
        c.text(640, cy-92, name, "m", 15, col, "middle")
        back, front = [], []
        for k, s in enumerate(slugs):
            N, dur = 48, 26+n*4
            pts, scales, ops, vis = [], [], [], []
            for q in range(N+1):
                a = 2*math.pi*(k/len(slugs) + (q/N)*(-1 if n == 1 else 1))
                z = math.sin(a)
                x, y = rx*math.cos(a), ry*z
                t = math.radians(tilt)
                pts.append(f"{640+x*math.cos(t)-y*math.sin(t):.1f} {cy+x*math.sin(t)+y*math.cos(t):.1f}")
                scales.append(f"{.82+.24*z:.3f}")
                ops.append(f"{.72+.28*z:.2f}")
                vis.append(z >= 0)
            ball = (f'<ellipse cy="36" rx="22" ry="5" fill="#000" opacity=".45"/><circle r="30" fill="url(#ball)" stroke="#8D8374" stroke-width="1.5"/>'
                    f'{icon(c, s, -15, -15, 30, ball_colour(s))}<ellipse cx="-10" cy="-18" rx="9" ry="5" fill="#fff" opacity=".7"/>')
            for layer, is_front in ((back, False), (front, True)):
                show = ";".join("1" if v == is_front else "0" for v in vis)
                kw = f'dur="{dur}s" repeatCount="indefinite"'
                layer.append(f'<g transform="translate({pts[0]})" opacity="{1 if vis[0] == is_front else 0}">'
                             + c.smil(f'<animateTransform attributeName="transform" type="translate" values="{";".join(pts)}" {kw}/><animate attributeName="opacity" values="{show}" calcMode="discrete" {kw}/>')
                             + f'<g opacity="{ops[0]}">' + c.smil(f'<animate attributeName="opacity" values="{";".join(ops)}" {kw}/>')
                             + f'<g transform="scale({scales[0]})">' + c.smil(f'<animateTransform attributeName="transform" type="scale" values="{";".join(scales)}" {kw}/>')
                             + f'<title>{esc(ICONS[s]["title"])}</title>{ball}</g></g></g>')
        ring = f'transform="rotate({tilt} 640 {cy})" fill="none" stroke="{col}"'
        c.add(f'<path d="M140 {cy}A500 58 0 0 1 1140 {cy}" {ring} opacity=".25"/>', *back,
              f'<ellipse cx="640" cy="{cy}" rx="150" ry="14" fill="{col}" opacity=".07"/>',
              f'<path d="M1140 {cy}A500 58 0 0 1 140 {cy}" {ring} opacity=".7" stroke-width="2"/>', *front)
    c.save("stack")


# ---------------------------------------------------------------- 4 stats + languages
def stats(d):
    c = Card(630, 400, "GitHub stats")
    title(c, "GitHub Stats", d)
    vals = [("commits", d["commits"]), ("PRs", d["prs"]), ("issues", d["issues"]), ("stars", d["stars"]), ("contrib to", d["contrib"])]
    top = math.log1p(max(v for _, v in vals)) or 1
    for i, (lab, v) in enumerate(vals):
        x, base, h = 38+i*76, 340, 14+200*math.log1p(v)/top
        col = [TAN, BUT, SAGE, BLUSH, TAN][i]
        c.anim(f"bar{i}", "0%{transform:scaleY(0)}18%,92%{transform:scaleY(1)}100%{transform:scaleY(0)}", f"N 10s {i*.12}s cubic-bezier(.2,.9,.3,1.2) infinite both")
        c.anim(f"val{i}", "0%,16%{opacity:0;transform:translateY(12px)}24%,92%{opacity:1;transform:none}100%{opacity:0}", f"N 10s {i*.12}s infinite both")
        y = base-h
        c.add(f'<g class="bar{i}" style="transform-origin:{x}px {base}px"><path d="M{x} {y}h36v{h}h-36z" fill="{col}"/><path d="M{x+36} {y}l14-9v{h}l-14 9z" fill="{col}" opacity=".55"/><path d="M{x} {y}l14-9h36l-14 9z" fill="{col}"/><path d="M{x} {y}l14-9h36l-14 9z" fill="#fff" opacity=".35"/></g>')
        c.add(f'<g class="val{i}">{c.t(x+22, y-18, f"{v:,}", "b", 18, TEXT, "middle")}</g>')
        c.text(x+22, 372, lab, "m", 11, MUTED, "middle")
    score = d["commits"] + d["prs"]*3 + d["issues"] + d["stars"]*4 + d["followers"]*2
    rank = next(r for lim, r in [(2000, "S"), (1200, "A+"), (700, "A"), (400, "A-"), (200, "B+"), (0, "B")] if score >= lim)
    c.defs.append('<linearGradient id="gold" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#FFF1B8"/><stop offset=".45" stop-color="#FFD45C"/><stop offset="1" stop-color="#A86B14"/></linearGradient>')
    c.anim("flip", "0%,70%{transform:scaleX(1)}80%{transform:scaleX(.04)}90%,100%{transform:scaleX(1)}", "N 6s ease-in-out infinite")
    c.add(f'<g class="flip" style="transform-origin:530px 200px"><circle cx="536" cy="204" r="70" fill="#7A4D0E"/><circle cx="530" cy="200" r="70" fill="url(#gold)"/><circle cx="530" cy="200" r="56" fill="none" stroke="#A86B14" stroke-width="3"/>{c.t(530, 220, rank, "x", 56, "#4A2E05", "middle")}</g>')
    c.text(530, 308, "RANK", "m", 13, MUTED, "middle")
    c.save("stats")


def languages(d):
    c = Card(630, 400, "Most used languages")
    title(c, "Most Used Languages", d)
    cx, cy, R, r, k, depth = 190, 215, 150, 70, .58, 28
    cols = [TAN, BUT, SAGE, BLUSH, "#C9A27A", "#6F6A63"]
    a = -math.pi/2
    slices = []
    for i, (name, p) in enumerate(d["langs"]):
        b = a + 2*math.pi*min(p, 99.9)/100
        slices.append((i, a, b, cols[i % 6]))
        a = b

    def pt(ang, rad, dy=0):
        return f"{cx+rad*math.cos(ang):.1f} {cy+rad*k*math.sin(ang)+dy:.1f}"

    for i, a, b, col in sorted(slices, key=lambda s: math.sin((s[1]+s[2])/2)):
        big = 1 if b-a > math.pi else 0
        shape = f"M{pt(a,R)}A{R} {R*k} 0 {big} 1 {pt(b,R)}L{pt(b,r)}A{r} {r*k} 0 {big} 0 {pt(a,r)}Z"
        g = [f'<path d="{shape}" transform="translate(0 {z})" fill="{col}"/><path d="{shape}" transform="translate(0 {z})" fill="#000" opacity=".4"/>' for z in range(depth, 0, -3)]
        g.append(f'<path d="{shape}" fill="{col}" stroke="{BG}" stroke-width="1.5"/>')
        c.anim(f"sl{i}", "0%{transform:translateY(-60px);opacity:0}10%,90%{transform:none;opacity:1}100%{opacity:0}", f"N 12s {i*.18}s cubic-bezier(.3,1.4,.5,1) infinite both")
        inner = "".join(g)
        if i == 0:
            c.anim("lift", "0%,35%,75%,100%{transform:none}45%,65%{transform:translateY(-18px)}", "N 6s ease-in-out infinite")
            inner = f'<g class="lift">{inner}</g>'
        c.add(f'<g class="sl{i}">{inner}</g>')
    for i, (name, p) in enumerate(d["langs"]):
        y = 130+i*38
        c.add(f'<rect x="378" y="{y-12}" width="13" height="13" rx="4" fill="{cols[i%6]}"/>')
        c.text(402, y, name[:14], "r", 17)
        c.text(598, y, f"{p:.1f}%", "m", 14, MUTED, "end")
    c.save("languages")


# ---------------------------------------------------------------- 5 streak
def streaks(days):
    best = cur = (0, None, None)
    run = 0
    for i, (day, n) in enumerate(days):
        if n:
            run += 1
            start = days[i-run+1][0]
            if run > best[0]:
                best = (run, start, day)
            cur = (run, start, day)
        else:
            run = 0
            if i != len(days)-1:  # an empty "today" does not break the streak yet
                cur = (0, None, None)
    return cur, best


def streak(d):
    c = Card(1280, 300, "Contribution streak")
    title(c, "Streak", d)
    cur, best = streaks(d["days"])
    fmt = lambda a, b: f"{a:%d %b %Y} - {b:%d %b %Y}" if a else "no active streak"
    for x, v, lab, rng, col in [(215, d["total"], "total contributions", fmt(d["days"][0][0], d["days"][-1][0]), SAGE), (1065, best[0], "longest streak", fmt(best[1], best[2]), BUT)]:
        c.text(x, 150, f"{v:,}", "x", 62, col, "middle")
        c.text(x, 195, lab, "b", 19, TEXT, "middle")
        c.text(x, 225, rng, "m", 13, MUTED, "middle")
    circ = 2*math.pi*72
    off = circ*(1-(min(1, cur[0]/best[0]) if best[0] else 0))
    c.anim("prog", f"0%{{stroke-dashoffset:{circ:.0f}}}30%,100%{{stroke-dashoffset:{off:.0f}}}", "N 8s ease-out infinite")
    c.add(f'<path d="M430 80V250M850 80V250" stroke="{BORDER}"/><circle cx="640" cy="130" r="72" fill="none" stroke="{BORDER}" stroke-width="10"/>'
          f'<circle class="prog" cx="640" cy="130" r="72" fill="none" stroke="{TAN}" stroke-width="10" stroke-linecap="round" stroke-dasharray="{circ:.1f}" stroke-dashoffset="{off:.1f}" transform="rotate(-90 640 130)"/>')
    c.anim("fl", "0%,100%{transform:scale(1) rotate(-3deg)}50%{transform:scale(1.12,.92) rotate(4deg)}", "N .9s ease-in-out infinite")
    c.add(f'<circle cx="640" cy="58" r="20" fill="{BG}"/><g class="fl" style="transform-origin:640px 76px"><path d="M640 34c4 12 18 17 18 30a18 18 0 0 1-36 0c0-8 5-13 9-16 0 6 3 8 5 8-2-9 0-16 4-22z" fill="{TAN}"/><path d="M640 56c8 7 9 11 9 15a9 9 0 0 1-18 0c0-5 5-8 9-15z" fill="{BUT}"/></g>')
    c.text(640, 148, cur[0], "x", 50, TEXT, "middle")
    c.text(640, 238, "current streak", "b", 19, TAN, "middle")
    c.text(640, 264, fmt(cur[1], cur[2]), "m", 13, MUTED, "middle")
    c.save("streak")


# ---------------------------------------------------------------- 6 tetris
def heat(n, top):
    return HEAT[0] if not n else HEAT[min(5, 1 + int(4.99*math.sqrt(n/top)))]


def tetris(d):
    c = Card(1280, 380, f"Contribution grid, {d['total']} contributions in the last year")
    title(c, "Contribution Tetris", d)
    days = d["days"]
    first = days[0][0] - timedelta(days=(days[0][0].weekday()+1) % 7)
    top = max(n for _, n in days) or 1
    X, Y, S = 70, 156, 22
    busiest = max(days, key=lambda x: x[1])
    cells, month = [], None
    for day, n in days:
        col, row = (day-first).days//7, (day.weekday()+1) % 7
        if col > 52:
            continue
        x, y = X+col*S, Y+row*S
        if row == 0 or day == days[0][0]:
            if day.month != month and col < 51 and day.day <= 14:
                c.text(x, Y-10, f"{day:%b}", "m", 12, MUTED)
                month = day.month
        # one keyframe set per column keeps the file small; rows add a short delay
        cells.append(f'<g class="c{col}" style="animation-delay:{(6-row)*.06:.2f}s"><rect class="cell" x="{x}" y="{y}" width="18" height="18" rx="4" fill="{heat(n, top)}"/></g>')
        if day == days[-1][0]:
            today = (x, y)
        if day == busiest[0]:
            peak = (x, y)
    for col in range(53):
        s = col/53*38
        c.anim(f"c{col}", f"0%,{s:.2f}%{{transform:translateY(-52px);opacity:0}}{s+3:.2f}%{{transform:translateY(0);opacity:1}}{s+4.2:.2f}%{{transform:translateY(-6px)}}{s+5.4:.2f}%,84%{{transform:none;opacity:1}}90%{{transform:scale(1.04);opacity:.8}}94%,100%{{transform:translateY(6px);opacity:0}}", "N 16s linear infinite backwards")
    for lab, row in [("Mon", 1), ("Wed", 3), ("Fri", 5)]:
        c.text(30, Y+row*S+14, lab, "m", 11, MUTED)
    c.anim("swell", "0%,84%{transform:scale(1)}89%{transform:scale(1.35)}94%,100%{transform:scale(0)}", "N 16s ease-in infinite")
    c.css.append(".cell{transform-box:fill-box;transform-origin:center}")
    if not STATIC:
        cells = [s.replace('class="cell"', 'class="cell swell"') for s in cells]
    c.defs.append(f'<linearGradient id="sw"><stop stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".4"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient><mask id="gm">' +
                  "".join(f'<rect x="{X+i*S}" y="{Y+j*S}" width="18" height="18" rx="4" fill="#fff"/>' for i in range(53) for j in range(7)) + '</mask>')
    c.add(*cells)
    if not STATIC:
        c.anim("sweep", "0%,45%{transform:translateX(-200px)}75%,100%{transform:translateX(1300px)}", "N 16s linear infinite")
        c.add(f'<g mask="url(#gm)"><rect class="sweep" x="0" y="{Y}" width="160" height="154" fill="url(#sw)" transform="translate(-200 0)"/></g>')
        c.anim("crane", f"0%{{transform:translateX(0)}}38%{{transform:translateX({52*S}px)}}46%,92%{{transform:translateX({52*S}px)}}100%{{transform:translateX(0)}}", "N 16s linear infinite")
    c.add(f'<path d="M60 80H1240M60 86H1240" stroke="#4A4E55" stroke-width="2"/><g class="crane"><rect x="{X-6}" y="74" width="30" height="18" rx="4" fill="{BUT}"/><circle cx="{X}" cy="76" r="4" fill="{BG}"/><circle cx="{X+18}" cy="76" r="4" fill="{BG}"/><path d="M{X+9} 92v14m0 0l-9 8v6m9-14l9 8v6" stroke="{MUTED}" stroke-width="2" fill="none"/><rect x="{X}" y="113" width="18" height="18" rx="4" fill="{TAN}"/></g>')
    c.anim("pulse", "0%,100%{opacity:1}50%{opacity:.15}", "N 1.4s ease-in-out infinite")
    c.add(f'<rect class="pulse" x="{today[0]-2}" y="{today[1]-2}" width="22" height="22" rx="6" fill="none" stroke="{TEXT}" stroke-width="2"/>')
    tip = f"busiest: {busiest[1]} on {busiest[0]:%d %b}"
    tw = width(tip, "m", 13)+24
    tx = max(24, min(1256-tw, peak[0]+9-tw/2))
    c.anim("tip", "0%,46%{opacity:0}50%,82%{opacity:1}86%,100%{opacity:0}", "N 16s infinite")
    c.add(f'<g class="tip"><path d="M{peak[0]+9} {peak[1]-1}V322" stroke="{TAN}" stroke-dasharray="2 3" opacity="0"/><rect x="{tx:.0f}" y="324" width="{tw:.0f}" height="28" rx="8" fill="#22252A" stroke="{TAN}"/>{c.t(tx+12, 343, tip, "m", 13)}<rect x="{peak[0]-2}" y="{peak[1]-2}" width="22" height="22" rx="6" fill="none" stroke="{TAN}" stroke-width="2"/></g>')
    c.text(1082, 343, "Less", "m", 12, MUTED, "end")
    c.add(*[f'<rect x="{1092+i*S}" y="330" width="17" height="17" rx="4" fill="{h}"/>' for i, h in enumerate(HEAT)])
    c.text(1232, 343, "More", "m", 12, MUTED)
    c.save("tetris")


# ---------------------------------------------------------------- 7 ribbon
def activity(d):
    c = Card(1280, 400, "Contribution activity, last 60 days")
    title(c, "Contribution Activity · last 60 days", d)
    last = d["days"][-60:]
    top = max(n for _, n in last) or 1
    base, step = 330, 1150/max(1, len(last)-1)
    P = [(50+i*step, base-n/top*200) for i, (_, n) in enumerate(last)]
    for i in range(13):
        c.add(f'<path d="M{50+i*95.8:.0f} {base}l34-24" stroke="{BORDER}"/>')
    c.add("".join(f'<path d="M{50+o} {base-o*.7:.0f}h1150" stroke="{BORDER}"/>' for o in (0, 17, 34)))
    c.defs.append(f'<linearGradient id="front" x1="0" y1="0" x2="0" y2="1" gradientUnits="objectBoundingBox"><stop stop-color="{TAN}" stop-opacity=".85"/><stop offset="1" stop-color="{TAN}" stop-opacity=".12"/></linearGradient>')
    c.anim("rise", "0%{transform:scaleY(0)}20%,94%{transform:scaleY(1)}100%{transform:scaleY(0)}", "N 14s cubic-bezier(.2,.8,.2,1) infinite")
    g = [f'<path d="M{a[0]:.1f} {a[1]:.1f}L{b[0]:.1f} {b[1]:.1f}l22-15L{a[0]+22:.1f} {a[1]-15:.1f}Z" fill="{BUT if (a[1]+b[1])/2 > base-100 else TAN}" stroke="{BG}" stroke-width=".5"/>' for a, b in zip(P, P[1:])]
    line = "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in P)
    g.append(f'<path d="{line}L{P[-1][0]:.1f} {base}H50Z" fill="url(#front)"/><path d="{line}" fill="none" stroke="{BUT}" stroke-width="2"/>')
    g.append(f'<circle r="7" fill="{TEXT}" stroke="{TAN}" stroke-width="3" {f"cx={chr(34)}{P[-1][0]:.0f}{chr(34)} cy={chr(34)}{P[-1][1]:.0f}{chr(34)}" if STATIC else ""}>' + c.smil(f'<animateMotion path="{line}" dur="9s" repeatCount="indefinite"/>') + '</circle>')
    i = max(range(len(last)), key=lambda j: last[j][1])
    tag = f"peak {last[i][1]} · {last[i][0]:%d %b}"
    tw = width(tag, "m", 13)+22
    tx = max(24, min(1256-tw, P[i][0]-tw/2))
    c.add(f'<g class="rise" style="transform-origin:0 {base}px">{"".join(g)}</g>')
    c.add(f'<rect x="{tx:.0f}" y="72" width="{tw:.0f}" height="28" rx="8" fill="{TAN}"/>')
    c.text(tx+11, 91, tag, "m", 13, BG)
    for j in range(0, len(last), 10):
        c.text(P[j][0], 366, f"{last[j][0]:%d %b}", "m", 12, MUTED, "middle")
    c.save("activity")


# ---------------------------------------------------------------- 8 trophies
def trophies(d):
    c = Card(1280, 370, "Trophy cabinet")
    title(c, "Trophy Cabinet", d)
    items = [("Commits", d["commits"], 100, 500, 1000), ("Stars", d["stars"], 10, 50, 200), ("PRs", d["prs"], 10, 50, 150), ("Repos", d["repos"], 10, 30, 60),
             ("Followers", d["followers"], 10, 50, 200), ("Issues", d["issues"], 5, 25, 100), ("Years", d["years"], 1, 3, 6)]
    metals = {"G": ("#7A4D0E", "#FFD45C", "#FFF4C4"), "S": ("#565C66", "#C3C9D2", "#F7F9FC"), "B": ("#5E3116", "#C9783F", "#F6C39B")}
    for k, (m, (dk, mid, lt)) in enumerate(metals.items()):
        mv = c.smil('<animateTransform attributeName="gradientTransform" type="translate" values="-1 0;1 0" dur="4s" repeatCount="indefinite"/>')
        c.defs.append(f'<linearGradient id="m{m}" x1="0" x2="1" spreadMethod="reflect"><stop stop-color="{dk}"/><stop offset=".35" stop-color="{mid}"/><stop offset=".5" stop-color="{lt}"/><stop offset=".7" stop-color="{mid}"/><stop offset="1" stop-color="{dk}"/>{mv}</linearGradient>')
    c.defs.append('<linearGradient id="spot" x1="0" y1="0" x2="0" y2="1"><stop stop-color="#FFF1C9" stop-opacity=".16"/><stop offset="1" stop-color="#FFF1C9" stop-opacity="0"/></linearGradient>')
    for i, (lab, v, b, s, g) in enumerate(items):
        x = 100+i*180
        m = "G" if v >= g else "S" if v >= s else "B"
        rank = {"G": "I", "S": "II", "B": "III"}[m]
        nxt = g if v >= s else s if v >= b else b
        frac = min(1, v/nxt)
        c.anim(f"float{i}", "0%,100%{transform:none}50%{transform:translateY(-9px)}", f"N 3.6s {-i*.5}s ease-in-out infinite")
        c.add(f'<path d="M{x-14} 66h28l50 190h-128z" fill="url(#spot)"/>')
        c.add(f'<g class="float{i}"><path d="M{x-34} 104h68c0 38-13 60-28 66v20h20v13h-52v-13h20v-20c-15-6-28-28-28-66z" fill="url(#m{m})"/><path d="M{x-33} 112c-26-2-24 36 8 38M{x+33} 112c26-2 24 36-8 38" fill="none" stroke="url(#m{m})" stroke-width="7"/><ellipse cx="{x}" cy="104" rx="34" ry="7" fill="{metals[m][0]}"/>{c.t(x, 142, rank, "x", 22, "#1B1206", "middle")}</g>')
        c.add(f'<ellipse cx="{x}" cy="232" rx="54" ry="11" fill="#3A3E45"/><path d="M{x-54} 232v20a54 11 0 0 0 108 0v-20a54 11 0 0 1-108 0z" fill="#26292E"/>')
        c.text(x, 292, f"{v:,}", "x", 24, TEXT, "middle")
        c.text(x, 314, lab, "m", 13, MUTED, "middle")
        c.anim(f"fill{i}", "0%{transform:scaleX(0)}25%,100%{transform:scaleX(1)}", "N 8s ease-out infinite")
        c.add(f'<rect x="{x-52}" y="330" width="104" height="7" rx="3.5" fill="{BORDER}"/><rect class="fill{i}" style="transform-origin:{x-52}px 0" x="{x-52}" y="330" width="{104*frac:.1f}" height="7" rx="3.5" fill="{metals[m][1]}"/>')
    c.save("trophies")


# ---------------------------------------------------------------- 9 achievements
def achievements(d):
    c = Card(1280, 290, "GitHub achievements: " + ", ".join(n for n, _ in d["achievements"]))
    title(c, "GitHub Achievements", sample_flag=d["ach_sample"])
    glyphs = ["M-22 8c10-30 34-30 44 0l-14-6-8 14-8-14z", "M6-30L-18 6h14l-8 26L20-8H4z", "M0-28l8 19 20 2-15 13 5 21L0 16l-18 11 5-21-15-13 20-2z",
              "M-24-10h48L0 28zM-14-26h28l10 12h-48z", "M-22-4l14 14 30-30 6 8-36 36-22-20z", "M0-28a28 28 0 1 0 .1 0zm0 14a14 14 0 1 1-.1 0z"]
    items = d["achievements"]
    gap = 1200/max(1, len(items))
    for i, (name, tier) in enumerate(items):
        x, col = 40+gap*(i+.5), SOLID[i % 4]
        c.anim(f"hx{i}", "0%{transform:rotate(-180deg) scale(0)}8%,60%{transform:none}66%{transform:scaleX(.05)}72%,100%{transform:none}", f"N 12s {i*.25}s cubic-bezier(.3,1.3,.5,1) infinite both")
        chip = f'<rect x="{x+24}" y="162" width="40" height="24" rx="12" fill="{TEXT}"/>{c.t(x+44, 179, f"x{tier}", "m", 14, BG, "middle")}' if tier > 1 else ""
        c.add(f'<g class="hx{i}" style="transform-origin:{x}px 135px"><path d="M{x} 74l53 30v62l-53 30-53-30v-62z" fill="{col}"/><path d="M{x} 85l43 25v50l-43 25-43-25v-50z" fill="{BG}"/><path transform="translate({x} 135)" d="{glyphs[i%6]}" fill="{col}" fill-rule="evenodd"/>{chip}</g>')
        c.text(x, 238, name, "b", 17, TEXT, "middle")
    c.save("achievements")


# ---------------------------------------------------------------- 10 coding platforms
def coding():
    c = Card(1280, 270, "Competitive programming profiles", frame=False)
    for i, (name, slug, handle, solved, goal) in enumerate(CONFIG["coding"]):
        x, w = i*325, 305
        c.defs.append(f'<clipPath id="k{i}"><rect x="{x}" y="14" width="{w}" height="240" rx="18"/></clipPath>')
        c.anim(f"bob{i}", "0%,100%{transform:none}50%{transform:translateY(-8px)}", f"N 5s {-i*1.1}s ease-in-out infinite")
        c.anim(f"sh{i}", "0%,60%{transform:translateX(0)}85%,100%{transform:translateX(620px)}", f"N 7s {i*.4}s ease-in-out infinite")
        frac = min(1, (solved or 0)/goal)
        c.add(f'<g class="bob{i}"><g clip-path="url(#k{i})"><rect x="{x}" y="14" width="{w}" height="240" fill="{SOLID[i]}"/>{icon(c, slug, x+150, 80, 200, "#17120C", "opacity=" + chr(34) + ".1" + chr(34))}'
              f'<path class="sh{i}" d="M{x-170} 14h60l-70 240h-60z" fill="#fff" opacity=".28"/></g>{icon(c, slug, x+24, 40, 34, "#17120C")}'
              f'{c.t(x+70, 65, name, "b", 22, "#17120C")}{c.t(x+24, 150, solved if solved is not None else "--", "x", 62, "#17120C")}'
              f'{c.t(x+24, 178, "problems solved" if solved is not None else "add count in render.py", "m", 13, "#17120C")}'
              f'<rect x="{x+24}" y="198" width="257" height="9" rx="4.5" fill="#17120C" opacity=".2"/><rect x="{x+24}" y="198" width="{257*frac:.1f}" height="9" rx="4.5" fill="#17120C"/>'
              f'{c.t(x+24, 233, "@" + handle if handle else "handle not set", "m", 13, "#17120C")}{c.t(x+281, 233, f"goal {goal}", "m", 13, "#17120C", "end")}</g>')
    c.save("coding")


# ---------------------------------------------------------------- 11 projects
def projects():
    for i, (name, l1, l2, lang, slugs) in enumerate(CONFIG["projects"]):
        c = Card(630, 250, f"{name}: {l1} {l2}", frame=False)
        ink = "#17120C"
        size = min(27, int(27*470/width(name, "x", 27)))
        c.add(f'<rect width="630" height="250" rx="18" fill="{SOLID[i]}"/>')
        c.text(32, 58, name, "x", size, ink)
        c.add(f'<rect x="530" y="34" width="70" height="28" rx="14" fill="none" stroke="{ink}"/>')
        c.text(565, 53, "Public", "m", 13, ink, "middle")
        c.text(32, 108, l1, "r", 21, ink)
        c.text(32, 138, l2, "r", 21, ink)
        w = width(lang, "m", 14)+46
        c.add(f'<rect x="32" y="180" width="{w:.0f}" height="34" rx="17" fill="{ink}"/><circle cx="50" cy="197" r="6" fill="{SOLID[i]}"/>')
        c.text(64, 202, lang, "m", 14, TEXT)
        for k, s in enumerate(slugs):
            x = 58+w+k*46
            c.add(f'<circle cx="{x:.0f}" cy="197" r="18" fill="{TEXT}"/>{icon(c, s, x-11, 186, 22, ball_colour(s))}')
        c.save(f"project-{i+1}")


# ---------------------------------------------------------------- 12 buttons + footer
def buttons():
    for i, (label, slug, _) in enumerate(CONFIG["links"]):
        c = Card(170, 110, label)
        c.anim("glow", "0%,100%{opacity:.35}50%{opacity:1}", f"N 2.8s {i*.3}s ease-in-out infinite")
        c.add(icon(c, slug, 69, 20, 32, TEXT if slug else None))
        c.text(85, 77, label, "b", 17, TEXT, "middle")
        c.add(f'<g class="glow"><rect x="45" y="89" width="80" height="9" rx="4.5" fill="{SOLID[i%4]}" opacity=".25"/><rect x="50" y="92" width="70" height="3" rx="1.5" fill="{SOLID[i%4]}"/></g>')
        c.save(f"btn-{i+1}")


def footer():
    s = "Thanks for stopping by — let's build something that scales."
    c = Card(1280, 100, s)
    w = width(s, "m", 22)
    x = (1280-w)/2
    c.text(x, 58, s, "m", 22)
    c.anim("tp", f"0%{{transform:translateX(0)}}55%,92%{{transform:translateX({w:.1f}px)}}100%{{transform:translateX(0)}}", f"N 10s steps({len(s)},end) infinite")
    cover = "" if STATIC else f'<rect x="{x:.1f}" y="34" width="{w+4:.0f}" height="32" fill="{BG}"/>'
    c.add(f'<g class="tp" transform="translate({w+4:.1f} 0)">{cover}<rect x="{x:.1f}" y="37" width="11" height="26" fill="{TAN}"/></g>')
    c.save("footer")


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    data = load()
    header(data); about(data); stack(); stats(data); languages(data); streak(data); tetris(data)
    activity(data); trophies(data); achievements(data); coding(); projects(); buttons(); footer()
    print("rendered", len(list(OUT.glob("*.svg"))), "cards;", "SAMPLE data" if data["sample"] else "live data")
