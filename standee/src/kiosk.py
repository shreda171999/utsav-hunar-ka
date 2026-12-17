"""Finishes the deck for an unattended standee screen.

- every slide fades in and advances on its own (seconds from build/timings.json)
- the show loops in kiosk mode (Slide Show > Set Up Slide Show > Browsed at a kiosk)
- the theme gets the deck's palette and fonts, so they show in PowerPoint's pickers

Usage: python3 src/kiosk.py build/deck.pptx
"""
import json, os, re, sys, zipfile

deck = sys.argv[1]
timings = json.load(open(os.path.join(os.path.dirname(deck), 'timings.json')))

PALETTE = dict(dk1='0E1A33', lt1='FFFFFF', dk2='1D3F73', lt2='EEF3FA', accent1='2E5C96', accent2='D9480F',
               accent3='C2185B', accent4='FFC928', accent5='6BAF5B', accent6='D7E3F4', hlink='2E5C96', folHlink='1D3F73')

src = zipfile.ZipFile(deck)
items = {i.filename: src.read(i.filename) for i in src.infolist() if not i.filename.endswith('/')}
src.close()

# slide order from presentation.xml.rels / sldIdLst
pres = items['ppt/presentation.xml'].decode()
rels = items['ppt/_rels/presentation.xml.rels'].decode()
rid2target = dict(re.findall(r'Id="(rId\d+)"[^>]*Target="(slides/slide\d+\.xml)"', rels))
rid2target.update({k: v for v, k in re.findall(r'Target="(slides/slide\d+\.xml)"[^>]*Id="(rId\d+)"', rels)})
order = [rid2target[r] for r in re.findall(r'<p:sldId [^>]*r:id="(rId\d+)"', pres)]
assert len(order) == len(timings), (len(order), len(timings))

for target, secs in zip(order, timings):
    name = 'ppt/' + target
    xml = items[name].decode()
    xml = re.sub(r'<p:transition.*?</p:transition>|<p:transition[^>]*/>', '', xml, flags=re.S)
    trans = f'<p:transition spd="slow" advTm="{int(secs * 1000)}"><p:fade/></p:transition>'
    if '</p:clrMapOvr>' in xml:
        xml = xml.replace('</p:clrMapOvr>', '</p:clrMapOvr>' + trans, 1)
    else:
        xml = xml.replace('</p:cSld>', '</p:cSld>' + trans, 1)
    items[name] = xml.encode()

pp = items['ppt/presProps.xml'].decode()
pp = re.sub(r'<p:showPr.*?</p:showPr>|<p:showPr[^>]*/>', '', pp, flags=re.S)
show = '<p:showPr loop="1" useTimings="1"><p:kiosk/><p:sldAll/></p:showPr>'
m = re.search(r'<p:presentationPr([^>]*?)(/?)>', pp)
if m.group(2):  # self-closing element
    pp = pp[:m.start()] + f'<p:presentationPr{m.group(1)}>{show}</p:presentationPr>' + pp[m.end():]
else:
    pp = pp[:m.end()] + show + pp[m.end():]
items['ppt/presProps.xml'] = pp.encode()

theme_name = next(n for n in items if re.match(r'ppt/theme/theme\d+\.xml', n))
for n in [n for n in items if re.match(r'ppt/theme/theme\d+\.xml', n)]:
    th = items[n].decode()
    for k, v in PALETTE.items():
        th = re.sub(rf'(<a:{k}>)(.*?)(</a:{k}>)', rf'\1<a:srgbClr val="{v}"/>\3', th, count=1, flags=re.S)
    th = re.sub(r'(<a:majorFont>\s*<a:latin typeface=")[^"]*', r'\1Kalam', th, count=1)
    th = re.sub(r'(<a:minorFont>\s*<a:latin typeface=")[^"]*', r'\1Mukta', th, count=1)
    th = re.sub(r'(<a:clrScheme name=")[^"]*', r'\1Stories of Change', th, count=1)
    items[n] = th.encode()

tmp = deck + '.tmp'
with zipfile.ZipFile(tmp, 'w', zipfile.ZIP_DEFLATED) as z:
    # [Content_Types].xml first, as Office expects
    for n in sorted(items, key=lambda n: n != '[Content_Types].xml'):
        z.writestr(n, items[n])
os.replace(tmp, deck)
print('kiosk loop, fades and theme applied:', sum(timings), 'seconds per loop incl. hidden slides')
