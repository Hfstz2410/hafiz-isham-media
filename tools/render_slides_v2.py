"""Carousel design v2 (prototype, 5 Dec 2026). Learned from a cindie.zhu tutorial study; our own brand and code.
Usage: python3 tools/render_slides_v2.py slides.json OUT_DIR
slides.json: {"handle":"@hafiz.isham","kicker":"...","slides":[{
  "bg":"dark"|"light", "kicker":"FRIDAY, 11:40 A.M.", "head":"...<em>accent</em>...", "body":"...",
  "card":{"type":"bubble","who":"Amir","text":"..."} | {"type":"sheet","item":"Fresh milk","qty":"2","note":"should be 20"}
       | {"type":"note","label":"Idea","text":"..."} | {"type":"script","no":"...","yes":"..."} | {"type":"cta","word":"SAFE","text":"..."},
  "src":"...", "swipe":true,
  "bg_image":"assets/2026-W51/tip-01.jpg" (optional: path relative to slides.json, or https URL; photo sits under a navy/paper tint) }]}
<em> = Gelasio italic accent (the Vol. 1 book font): gold on dark, ink + gold underline on light.
Setup: same as render_slides.py, plus: cd /tmp && npm pack -q @fontsource/gelasio && (untar into /tmp/fonts like the others)
"""
import asyncio, json, sys, glob, os, pathlib
from playwright.async_api import async_playwright
INK="#0E1F33";GOLD="#F2B134";PAPER="#F5F6F3";SLATE="#4A5868"
def font(fam,w,st="normal"):
    m=glob.glob(f"/tmp/fonts/fontsource-{fam}*/package/files/{fam}-latin-{w}-{st}.woff2")
    return f"@font-face{{font-family:{fam.title()};font-weight:{w};font-style:{st};src:url(file://{m[0]})}}" if m else ""
FF="".join(font(f,w) for f,ws in (("archivo",(600,800)),("inter",(400,600))) for w in ws)+font("gelasio",500,"italic")+font("gelasio",600,"italic")+font("gelasio",400,"italic")
CSS=FF+f"""*{{box-sizing:border-box;margin:0}}body{{width:1080px;height:1350px;font-family:Inter,sans-serif}}
.s{{width:1080px;height:1350px;padding:150px 110px 170px;display:flex;flex-direction:column;justify-content:center;position:relative;overflow:hidden;isolation:isolate}}
.img{{position:absolute;inset:0;z-index:-1;background-size:cover;background-position:center}}
.img:after{{content:"";position:absolute;inset:0}}
.dark .img:after{{background:linear-gradient(180deg,rgba(14,31,51,.94) 0%,rgba(14,31,51,.82) 50%,rgba(14,31,51,.55) 100%)}}
.light .img:after{{background:linear-gradient(180deg,rgba(245,246,243,.96) 0%,rgba(245,246,243,.86) 50%,rgba(245,246,243,.55) 100%)}}
.dark{{background:radial-gradient(120% 80% at 85% 0%,#1B3352 0%,{INK} 55%);color:#EDEFEA}}
.light{{background:{PAPER};color:{INK}}}
.light:before{{content:"";position:absolute;inset:0;background:repeating-linear-gradient(0deg,rgba(14,31,51,.025) 0 2px,transparent 2px 6px);pointer-events:none}}
.kick{{font:600 28px Inter;letter-spacing:4px;text-transform:uppercase;color:{SLATE};margin-bottom:34px}}.dark .kick{{color:{GOLD}}}
h1{{font:800 86px/1.06 Archivo,sans-serif;letter-spacing:-1.5px}}.light h1{{font-size:74px}}
em{{font:italic 600 1.08em/1 Gelasio,serif;letter-spacing:0;color:{GOLD}}}
.light em{{color:{INK};background:linear-gradient(transparent 70%,{GOLD}AA 70%)}}
p{{font-size:42px;line-height:1.4;margin-top:40px}}.dark p{{color:#C9D1DA}}
.src{{font-size:26px;color:{SLATE};margin-top:36px}}.dark .src{{color:#93A2B6}}
.card{{margin-top:56px}}
.bubble{{background:#fff;border-radius:44px 44px 44px 10px;padding:40px 48px;box-shadow:0 14px 40px rgba(14,31,51,.12);font:500 48px/1.38 Inter;color:{INK};max-width:860px}}
.dark .bubble{{background:#18304D;color:#F1F3EF;box-shadow:none;border:2px solid #2B4566}}
.who{{display:block;font:600 26px Inter;letter-spacing:3px;text-transform:uppercase;color:{SLATE};margin-bottom:14px}}.dark .who{{color:{GOLD}}}
.sheet{{background:#FFFDF6;border:2px solid #D9D4C4;padding:36px 46px;width:760px;transform:rotate(-2deg);box-shadow:0 18px 40px rgba(14,31,51,.14);font:400 36px Inter;color:{SLATE}}}
.sheet .row{{display:flex;justify-content:space-between;border-bottom:2px dashed #D9D4C4;padding:18px 0}}
.sheet .qty{{font:italic 600 80px/1 Gelasio;color:{INK};position:relative;padding:0 30px}}
.sheet .qty:after{{content:"";position:absolute;inset:-14px -6px;border:6px solid {GOLD};border-radius:50%}}
.sheet .nt{{font:italic 500 34px Gelasio;color:#B2452E;margin-top:22px;text-align:right}}
.note{{background:#FFF3CF;padding:36px 44px;width:820px;transform:rotate(1.5deg);box-shadow:0 18px 40px rgba(14,31,51,.12);font:500 38px/1.4 Inter;color:{INK}}}
.note b{{display:block;font:600 26px Inter;letter-spacing:3px;text-transform:uppercase;color:#8A6A12;margin-bottom:12px}}
.script{{display:flex;flex-direction:column;gap:26px}}
.sc{{border-radius:26px;padding:30px 40px;font:600 42px/1.3 Inter}}.sc i{{font:600 26px Inter;letter-spacing:3px;display:block;margin-bottom:10px;font-style:normal}}
.no{{background:#F6E3DE;color:#7A2E1E}}.no u{{text-decoration:line-through;text-decoration-thickness:3px}}.no i{{color:#B2452E}}
.yes{{background:#E2EEDF;color:#1F4A26}}.yes i{{color:#2E7D3A}}
.cta{{border:3px dashed {GOLD};border-radius:30px;padding:44px;text-align:center;font:500 40px/1.4 Inter;color:#EDEFEA}}
.cta .w{{display:inline-block;background:{GOLD};color:{INK};font:800 72px Archivo;padding:6px 34px;border-radius:16px;margin:10px 0 18px;letter-spacing:2px}}
.top{{position:absolute;top:64px;left:110px;right:110px;display:flex;justify-content:space-between;align-items:center}}
.pill{{font:600 26px Inter;padding:10px 22px;border-radius:40px;background:rgba(14,31,51,.08);color:{SLATE}}}.dark .pill{{background:rgba(255,255,255,.1);color:#C9D1DA}}
.handle{{font:600 26px Inter;color:{SLATE}}}.dark .handle{{color:#8A9BB2}}
.bar{{position:absolute;left:110px;right:110px;bottom:84px;height:6px;border-radius:6px;background:rgba(74,88,104,.18)}}
.bar span{{display:block;height:100%;border-radius:6px;background:{GOLD}}}
.swipe{{position:absolute;right:110px;bottom:110px;font:600 30px Inter;color:{GOLD}}}
.fine{{position:absolute;left:110px;bottom:110px;font:400 24px Inter;color:#8A9BB2}}"""
def card(c):
    t=c.get("type")
    if t=="bubble": return f"<div class='card bubble'><span class='who'>{c.get('who','')}</span>{c['text']}</div>"
    if t=="sheet": return f"<div class='card sheet'><div style='font:600 26px Inter;letter-spacing:3px'>WEEKLY ORDER</div><div class='row'><span>{c['item']}</span><span class='qty'>{c['qty']}</span></div><div class='nt'>{c.get('note','')}</div></div>"
    if t=="note": return f"<div class='card note'><b>{c.get('label','')}</b>{c['text']}</div>"
    if t=="script": return f"<div class='card script'><div class='sc no'><i>✕ NOT THIS</i><u>{c['no']}</u></div><div class='sc yes'><i>✓ SAY THIS</i>{c['yes']}</div></div>"
    if t=="cta": return f"<div class='card cta'>Comment<br><span class='w'>{c['word']}</span><br>{c['text']}</div>"
    return ""
async def main(spec,out):
    d=json.load(open(spec));S=d["slides"];h=d.get("handle","@hafiz.isham");n=len(S);os.makedirs(out,exist_ok=True)
    async with async_playwright() as p:
        b=await p.chromium.launch();pg=await b.new_page(viewport={'width':1080,'height':1350})
        for i,s in enumerate(S,1):
            body=(f"<div class='kick'>{s['kicker']}</div>" if s.get('kicker') else "")+f"<h1>{s['head']}</h1>"
            body+=(f"<p>{s['body']}</p>" if s.get('body') else "")+(card(s['card']) if s.get('card') else "")+(f"<div class='src'>{s['src']}</div>" if s.get('src') else "")
            bi=s.get("bg_image");bu=(bi if bi and bi.startswith("http") else pathlib.Path(os.path.dirname(os.path.abspath(spec)),bi).resolve().as_uri()) if bi else ""
            img=(f"<div class='img' style=\"background-image:url('{bu}')\"></div>" if bi else "")
            extra=(f"<div class='swipe'>Save this · swipe →</div>" if s.get('swipe') else "")+(f"<div class='fine'>{s['fine']}</div>" if s.get('fine') else "")
            doc=f"<html><head><style>{CSS}</style></head><body><div class='s {s.get('bg','light')}'>{img}<div class='top'><span class='handle'>{h}</span><span class='pill'>{i}/{n}</span></div>{body}{extra}<div class='bar'><span style='width:{i/n*100:.1f}%'></span></div></div></body></html>"
            open('/tmp/_slide2.html','w').write(doc);await pg.goto('file:///tmp/_slide2.html');await pg.wait_for_timeout(400)
            await pg.screenshot(path=f'{out}/slide-{i}.jpg',type='jpeg',quality=90)
        await b.close()
    print(f"rendered {n} slides to {out}")
if __name__=="__main__":
    if not FF: print("WARNING: brand fonts missing, see setup in docstring")
    asyncio.run(main(sys.argv[1],sys.argv[2]))
