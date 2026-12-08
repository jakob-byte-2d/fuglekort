"""Foto med tillatelse fra fotografen (Fuglekort-builder 5b83249, 8. desember 2026): lisensen «Med tillatelse» i kort.json
blir «Med tillatelse fra fotografen» i data/cards.json og i fullskjerm, uten lenker. De nye fotoene har riktig fotograf.
På en smal telefon brytes krediteringen foran lisensen i stedet for å kuttes.
Run from the repo after python3 build.py:   python3 tests/foto_tillatelse_test.py
"""
import asyncio, json, subprocess, sys, pathlib
from playwright.async_api import async_playwright

ROT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROT))
URL = 'http://localhost:8798/'
FEIL = []
TILLATELSE = 'Med tillatelse fra fotografen'
NYE = {'002': ('Blåmeis', 'Shirley Løvtangen', TILLATELSE), '005': ('Skjære', 'Svein Bjelland', 'CC BY 4.0'),
       '016': ('Pilfink', 'Marius Grøtterud Johnsen', TILLATELSE), '018': ('Flaggspett', 'Shirley Løvtangen', TILLATELSE),
       '025': ('Gulspurv', 'Eirik Røtnes', 'CC BY 4.0'), '046': ('Spurvehauk', 'Josephine Moxness', TILLATELSE)}


def sjekk(navn, ok, info=''):
    print(('  OK   ' if ok else '  FEIL ') + navn + (f'  ({info})' if not ok and info != '' else ''))
    if not ok: FEIL.append(navn)


LS = {'hagefugler:testmerke': '2026-09-30-pluss', 'fuglekort:intro': 'ferdig', 'hagefugler-oslo:hint': 'ok', 'fuglekort:deling': 'nei',
      'fuglekort:tittel:v2': '99', 'hagefugler:varsler-spurt': '1',
      'fuglekort:oppdrag': json.dumps({k: '2026-08-14' for k in ('forste', 'sok', 'arter3', 'tavle', 'dager2', 'kjop', 'arter5', 'dager3')})}


async def fullskjerm(b, nr, bredde):
    ctx = await b.new_context(viewport={'width': bredde, 'height': 720}, device_scale_factor=2, has_touch=True, is_mobile=True, service_workers='block')
    await ctx.route('https://qfustbltxgbpwsntcrpd.supabase.co/**', lambda r: r.abort())
    await ctx.add_init_script("if (!sessionStorage.getItem('s')) { sessionStorage.setItem('s', '1'); localStorage.clear();"
                              + ''.join(f'localStorage.setItem({json.dumps(k)}, {json.dumps(v)});' for k, v in LS.items()) + '}')
    pg = await ctx.new_page(); js = []
    pg.on('pageerror', lambda e: js.append(str(e)))
    await pg.goto(f'{URL}#k{int(nr)}', wait_until='networkidle'); await pg.wait_for_timeout(1000)
    kort = await pg.evaluate("new URL(document.querySelector('.card.is-top .front img').src).pathname")
    r = await pg.evaluate("(() => { const r = document.querySelector('.card.is-top .front').getBoundingClientRect(); return [r.left, r.top, r.width, r.height]; })()")
    await pg.touchscreen.tap(r[0] + r[2] * .5, r[1] + r[3] * .35); await pg.wait_for_timeout(800)
    s = await pg.evaluate("""(() => { const k = document.querySelector('#sbKred'), l = k.querySelector('.nb'), kr = k.getBoundingClientRect(), b = document.querySelector('#sbBilde').getBoundingClientRect();
      return { tekst: k.textContent, skjult: k.hidden, lenker: [...document.querySelectorAll('#storbilde a')].length, kuttet: k.scrollWidth > k.clientWidth + 1,
        lisensEnLinje: !l || l.getClientRects().length === 1, inni: kr.left >= b.left && kr.right <= b.right + 1,
        bilde: new URL(document.querySelector('#sbImg').src).pathname }; })()""")
    await ctx.close()
    return kort, s, js


async def main():
    import importer_fuglekort as imp
    sjekk('lisens_tekst: «Med tillatelse» blir «Med tillatelse fra fotografen», andre lisenser er som før',
          imp.lisens_tekst('Med tillatelse') == TILLATELSE and imp.lisens_tekst(' med tillatelse ') == TILLATELSE and imp.lisens_tekst('CC BY 4.0') == 'CC BY 4.0'
          and imp.lisens_tekst(None) == '')
    data = json.loads((ROT / 'data' / 'cards.json').read_text(encoding='utf-8'))
    kort = {c['id']: c for c in data['kort']}
    for nr, (navn, fotograf, lisens) in NYE.items():
        c = kort[nr]
        sjekk(f'cards.json {nr} {navn}: {fotograf}, {lisens}', c['navn'] == navn and c.get('fotograf') == fotograf and c.get('lisens') == lisens
              and c.get('bildeFoto') == f'cards-foto/{nr}.webp', {k: c.get(k) for k in ('navn', 'fotograf', 'lisens', 'bildeFoto')})
    med_foto = [c for c in data['kort'] if c.get('bildeFoto')]
    sjekk('ingen tom fotograf eller lisens, og ingen «Med tillatelse» uten «fra fotografen»',
          all(c.get('fotograf') and c.get('lisens') for c in med_foto) and not [c['id'] for c in med_foto if c['lisens'] == 'Med tillatelse'])
    sjekk('ingen lenkefelt for fotoene i cards.json', not [c['id'] for c in data['kort'] if 'bildelenke' in c or 'artsside' in c])

    srv = subprocess.Popen([sys.executable, '-m', 'http.server', '8798', '-d', str(ROT / 'docs')], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        async with async_playwright() as pw:
            b = await pw.chromium.launch()
            for nr, (navn, fotograf, lisens) in NYE.items():
                k, s, js = await fullskjerm(b, nr, 390)
                sjekk(f'{nr} {navn}: fotokortet og fotografiet, «Foto: {fotograf} · {lisens}», ingen lenker',
                      k == f'/cards-foto/{nr}.webp' and s['bilde'] == f'/pictures-foto/{nr}.webp' and s['tekst'] == f'Foto: {fotograf} · {lisens}'
                      and not s['skjult'] and s['lenker'] == 0 and not js, (k, s, js))
            k, s, js = await fullskjerm(b, '016', 320)
            sjekk('smal telefon (320 px): Pilfink-krediteringen brytes foran lisensen og kuttes ikke',
                  not s['kuttet'] and s['lisensEnLinje'] and s['inni'] and s['tekst'].endswith(TILLATELSE) and not js, s)
            await b.close()
    finally:
        srv.terminate()
    print('\nFEIL:', FEIL or 'ingen')
    sys.exit(1 if FEIL else 0)


asyncio.run(main())
