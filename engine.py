"""Motion-designed story renderer. Each story is a deterministic animation seek(t);
videos = 30fps frames captured with Playwright, encoded with ffmpeg. Statics = the final frame."""
import os, base64, html, json, re, subprocess, shutil, tempfile
from playwright.sync_api import sync_playwright

D = os.path.dirname(os.path.abspath(__file__))
LOGO = "data:image/png;base64," + base64.b64encode(open(f"{D}/logo.png", "rb").read()).decode()
FPS = 30
BRAND = {"aba": ("Maple Street ABA", "maplestreetaba.com"), "acad": ("Maple Street Academy", "Training for ABA teams")}

def title_words(title):
    """Split title HTML into word spans; words inside <span> become accent words."""
    out, acc = [], False
    for part in re.split(r"(<span>|</span>)", title):
        if part == "<span>": acc = True; continue
        if part == "</span>": acc = False; continue
        for w in part.split():
            out.append(f'<i class="w{" acc" if acc else ""}">{w}</i>')
    return " ".join(out)

def build(story, brand, accent):
    if len(story) == 3:
        tag, title, body = story
        story = (tag, title, [], "", "")
        big = f'<div class="bar"></div><div class="bd">{html.escape(body)}</div>'
    else:
        big = ""
    tag, title, cards, callout, note = story
    name, sub = BRAND[brand]
    cs = "".join(f'<div class="card"><div class="n"><span>{html.escape(m)}</span></div><div class="ct"><b>{html.escape(b)}</b><p>{html.escape(t)}</p></div></div>' for m, b, t in cards)
    co = f'<div class="ex">{callout}</div>' if callout else ""
    nt = f'<div class="note">{html.escape(note)}</div>' if note else ""
    hs = 74 if len(re.sub("<.*?>", "", title)) > 34 else 88
    if big: hs = 108 if len(re.sub("<.*?>", "", title)) < 40 else 92
    return f'''<!DOCTYPE html><html><head><meta charset="utf-8"><style>
*{{margin:0;box-sizing:border-box}}
html,body{{width:1080px;height:1920px;overflow:hidden;background:#FAF6EF}}
body{{font-family:-apple-system,"SF Pro Display","Helvetica Neue",sans-serif;color:#1f2a1c;-webkit-font-smoothing:antialiased}}
#bg{{position:absolute;inset:0;overflow:hidden}}
.blob{{position:absolute;border-radius:50%;filter:blur(110px);opacity:.30}}
#b1{{width:760px;height:760px;background:{accent}}} #b2{{width:680px;height:680px;background:#4E9A47}} #b3{{width:520px;height:520px;background:#E8B84A}}
#grain{{position:absolute;inset:0;opacity:.05;background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='240' height='240'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='.9' numOctaves='2'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23n)'/%3E%3C/svg%3E")}}
#cam{{position:absolute;inset:0;padding:120px 84px 300px;display:flex;flex-direction:column;justify-content:center;transform-origin:50% 45%}}
.top{{display:flex;align-items:center;justify-content:center;gap:22px}}
.logo{{width:116px;height:116px;border-radius:50%;background:#fff;box-shadow:0 10px 30px rgba(0,0,0,.08)}}
.tag{{background:{accent};color:#fff;font-weight:800;font-size:30px;letter-spacing:4px;padding:14px 30px;border-radius:40px}}
h1{{font-size:{hs}px;line-height:1.06;letter-spacing:-1.5px;text-align:center;margin:56px 0 52px;font-weight:850}}
.w{{display:inline-block;font-style:normal;position:relative}}
.w.acc{{color:{accent}}}
.card{{background:rgba(255,255,255,.92);border-radius:36px;padding:36px 40px;margin-bottom:24px;box-shadow:0 14px 40px rgba(31,42,28,.08);display:flex;gap:30px;align-items:center;border:1px solid rgba(31,42,28,.05)}}
.n{{flex:none;width:78px;height:78px;border-radius:24px;background:{accent};color:#fff;font-size:40px;font-weight:850;display:flex;align-items:center;justify-content:center}}
.ct b{{display:block;font-size:42px;letter-spacing:-.5px;margin-bottom:8px}}
.ct p{{font-size:33px;line-height:1.35;color:#4d584a}}
.ex{{font-size:50px;font-weight:850;letter-spacing:-.5px;text-align:center;background:#1f2a1c;color:#fff;border-radius:36px;padding:40px 30px;margin-top:10px;line-height:1.2}}
.ex span{{color:#F3C969}}
.bar{{width:120px;height:12px;border-radius:6px;background:{accent};margin:0 auto 44px}}
.bd{{font-size:46px;line-height:1.4;color:#4d584a;text-align:center;padding:0 30px}}
.note{{text-align:center;font-size:29px;color:#5d6759;margin-top:26px;line-height:1.4}}
.foot{{position:absolute;left:0;right:0;bottom:240px;display:flex;align-items:center;justify-content:center;gap:18px;font-size:30px;color:#5d6759}}
.foot b{{color:#1f2a1c;font-size:34px}} .dot{{width:10px;height:10px;border-radius:50%;background:{accent}}}
</style></head><body>
<div id="bg"><div class="blob" id="b1"></div><div class="blob" id="b2"></div><div class="blob" id="b3"></div><div id="grain"></div></div>
<div id="cam">
 <div class="top"><img class="logo" src="{LOGO}"><div class="tag">{html.escape(tag)}</div></div>
 <h1>{title_words(title)}</h1>
 {cs}{co}{nt}{big}
 <div class="foot"><b>{html.escape(name)}</b><span class="dot"></span><span>{html.escape(sub)}</span></div>
</div>
<script>
const $=s=>document.querySelector(s),$$=s=>[...document.querySelectorAll(s)];
const cl=x=>Math.max(0,Math.min(1,x));
const eo=x=>1-Math.pow(1-cl(x),4);                       // ease-out quart
const back=x=>{{x=cl(x);const c1=1.45,c3=c1+1;return 1+c3*Math.pow(x-1,3)+c1*Math.pow(x-1,2)}};
const words=$$('.w'),cards=$$('.card'),ex=$('.ex'),note=$('.note'),foot=$('.foot');
const T0=0.35, TW=0.5+words.length*0.07+0.5, STEP=2.6;
const tCard=i=>TW+0.2+i*STEP;
const tEx=tCard(cards.length), tFoot=tEx+(ex?STEP:0.1);
window.DURATION=tFoot+3.2;
function seek(t){{
  // background drift + camera push
  $('#b1').style.transform=`translate(${{-180+90*Math.sin(t*.35)}}px,${{-160+70*Math.cos(t*.28)}}px)`;
  $('#b2').style.transform=`translate(${{560+80*Math.cos(t*.3)}}px,${{1300+90*Math.sin(t*.33)}}px)`;
  $('#b3').style.transform=`translate(${{620+70*Math.sin(t*.25)}}px,${{240+60*Math.cos(t*.4)}}px)`;
  $('#cam').style.transform=`scale(${{1+0.025*cl(t/window.DURATION)}})`;
  // logo + tag
  const lg=back((t-T0)/0.7); $('.logo').style.transform=`scale(${{.4+.6*lg}}) rotate(${{(1-lg)*-40}}deg)`; $('.logo').style.opacity=cl((t-T0)/0.3);
  const tg=eo((t-T0-0.2)/0.6); $('.tag').style.transform=`translateX(${{(1-tg)*60}}px)`; $('.tag').style.opacity=tg;
  // kinetic title
  words.forEach((w,i)=>{{const p=eo((t-0.8-i*0.07)/0.55);w.style.opacity=p;w.style.transform=`translateY(${{(1-p)*46}}px)`;w.style.filter=`blur(${{(1-p)*10}}px)`}});
  // cards: spring in from right, badge pops, previous cards dim while a new one is being read
  const active=cards.findIndex((c,i)=>t<tCard(i+1));
  cards.forEach((c,i)=>{{
    const p=back((t-tCard(i))/0.75), o=cl((t-tCard(i))/0.35);
    const dim=(t<tFoot && i<active && active>=0)?0.55:1;
    c.style.opacity=o*dim; c.style.transform=`translateX(${{(1-p)*140}}px)`;
    const b=back((t-tCard(i)-0.15)/0.6); c.querySelector('.n').style.transform=`scale(${{b}}) rotate(${{(1-b)*-30}}deg)`;
    const tx=eo((t-tCard(i)-0.25)/0.6); c.querySelector('.ct').style.opacity=tx; c.querySelector('.ct').style.transform=`translateY(${{(1-tx)*14}}px)`;
  }});
  if(ex){{const p=back((t-tEx)/0.8);ex.style.opacity=cl((t-tEx)/0.3);ex.style.transform=`scale(${{.85+.15*p}})`}}
  if(note){{note.style.opacity=eo((t-tFoot)/0.6)}}
  const f=eo((t-tFoot)/0.7); foot.style.opacity=f; foot.style.transform=`translateY(${{(1-f)*24}}px)`;
}}
window.seek=seek; seek(0);
</script></body></html>'''

class Renderer:
    def __init__(self):
        self.pw = sync_playwright().start()
        self.br = self.pw.chromium.launch()
        self.pg = None
    def close(self): self.br.close(); self.pw.stop()
    def load(self, story, brand, accent):
        if self.pg: self.pg.close()
        self.pg = self.br.new_page(viewport={"width": 1080, "height": 1920}, device_scale_factor=1)
        self.pg.set_content(build(story, brand, accent)); self.pg.wait_for_timeout(150)
        return self.pg.evaluate("window.DURATION")
    def static(self, story, brand, accent, out):
        dur = self.load(story, brand, accent)
        self.pg.evaluate(f"seek({dur})"); self.pg.screenshot(path=out)
    def video(self, story, brand, accent, out):
        dur = self.load(story, brand, accent)
        tmp = tempfile.mkdtemp()
        n = int(dur * FPS)
        for i in range(n):
            self.pg.evaluate(f"seek({i / FPS})")
            self.pg.screenshot(path=f"{tmp}/{i:05d}.jpg", type="jpeg", quality=95)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", f"{tmp}/%05d.jpg",
                        "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo", "-shortest",
                        "-c:v", "libx264", "-preset", "slow", "-crf", "17", "-pix_fmt", "yuv420p", "-profile:v", "high",
                        "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", out], check=True)
        shutil.rmtree(tmp)
        return dur
