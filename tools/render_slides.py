"""Render Instagram carousel slides (1080x1350 JPEG) in the Hafiz Isham brand.
Usage: python3 tools/render_slides.py slides.json OUT_DIR
slides.json: {"handle":"@hafiz.isham","slides":[{"bg":"dark"|"light","head":"...","body":"...","src":"..."}]}
Text may use <g>gold words</g> (dark slides), <big>58%</big>, <s>LABEL</s>, <b>, <br>.
Setup once per machine:
  pip install --break-system-packages playwright && python3 -m playwright install chromium
  cd /tmp && npm pack -q @fontsource/archivo @fontsource/inter && mkdir -p fonts && for f in fontsource-*.tgz; do mkdir -p fonts/${f%.tgz} && tar xzf $f -C fonts/${f%.tgz}; done
"""
import asyncio, json, sys, glob, os
from playwright.async_api import async_playwright
INK="#0E1F33";GOLD="#F2B134";PAPER="#F5F6F3";SLATE="#4A5868"
def font(fam,w):
    m=glob.glob(f"/tmp/fonts/fontsource-{fam}*/package/files/{fam}-latin-{w}-normal.woff2")
    return f"@font-face{{font-family:{fam.title()};font-weight:{w};src:url(file://{m[0]})}}" if m else ""
FF="".join(font(f,w) for f,ws in (("archivo",(600,800)),("inter",(400,600))) for w in ws)
CSS=FF+f"""*{{box-sizing:border-box;margin:0}}body{{width:1080px;height:1350px;font-family:Inter,sans-serif}}
.s{{width:1080px;height:1350px;padding:130px 120px;display:flex;flex-direction:column;justify-content:center;position:relative}}
.dark{{background:{INK};color:#EDEFEA}}.light{{background:{PAPER};color:{INK}}}
h1{{font:800 84px/1.08 Archivo,sans-serif;letter-spacing:-1px}}.light h1{{font-size:72px}}
g{{color:{GOLD}}}.light g{{color:{INK};text-decoration:underline {GOLD} 10px}}big{{display:block;font:800 220px/1 Archivo;color:{INK}}}.dark big{{color:{GOLD}}}
p{{font-size:44px;line-height:1.35;margin-top:44px}}.dark p{{color:#C9D1DA}}
s{{text-decoration:none;display:block;font:600 30px Inter;letter-spacing:2px;color:{SLATE};margin-bottom:8px}}
.src{{font-size:30px;color:{SLATE};margin-top:44px}}.dark .src{{color:#AEB8C4}}
.ft{{position:absolute;left:120px;right:120px;bottom:70px;display:flex;justify-content:space-between;font:600 28px Inter;color:{SLATE}}}.dark .ft{{color:#8A9BB2}}
.logo{{position:absolute;top:70px;left:120px}}"""
LOGO=f'<svg class="logo" width="70" height="60" viewBox="-40 -60 80 70"><rect x="-38" y="-10" width="76" height="16" rx="2" fill="{SLATE}"/><rect x="-28" y="-26" width="56" height="16" rx="2" fill="#56667b"/><rect x="-18" y="-42" width="36" height="16" rx="2" fill="#6a7b92"/><circle cx="0" cy="-52" r="7" fill="{GOLD}"/></svg>'
async def main(spec,out):
    d=json.load(open(spec));S=d["slides"];h=d.get("handle","@hafiz.isham");os.makedirs(out,exist_ok=True)
    async with async_playwright() as p:
        b=await p.chromium.launch();pg=await b.new_page(viewport={'width':1080,'height':1350})
        for i,s in enumerate(S,1):
            doc=f"<html><head><style>{CSS}</style></head><body><div class='s {s.get('bg','light')}'>{LOGO}<h1>{s['head']}</h1>"+(f"<p>{s['body']}</p>" if s.get('body') else "")+(f"<div class='src'>{s['src']}</div>" if s.get('src') else "")+f"<div class='ft'><span>{h}</span><span>{i}/{len(S)}</span></div></div></body></html>"
            open('/tmp/_slide.html','w').write(doc);await pg.goto('file:///tmp/_slide.html');await pg.wait_for_timeout(500)
            await pg.screenshot(path=f'{out}/slide-{i}.jpg',type='jpeg',quality=90)
        await b.close()
    print(f"rendered {len(S)} slides to {out}")
if __name__=="__main__":
    if not FF: print("WARNING: brand fonts missing, see setup in docstring")
    asyncio.run(main(sys.argv[1],sys.argv[2]))
