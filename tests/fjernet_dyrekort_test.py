"""Et dyrekort som er tatt ut av kortstokken (b13 Krattspissmus, 10. desember 2026: sorex-araneus finnes ikke lenger i
cards.json) må ikke ødelegge noe for den som allerede har det: avkrysninger, kjøpet, avsløringen, en multiplikator på
kortet og en telling med arten. Appen åpner uten JS-feil i alle vinduene, kortet vises ingen steder, kjøpet av kortet
og multiplikatoren som sto på det regnes ikke som brukt (frøene kommer tilbake), og kortene som er igjen er som før. Krediteringen for dyrekortene (b00) står under Om kortene
selv om ikke alle dyrekortene er kjøpt (fra 10. desember 2026).
Kjør fra repoet etter python3 build.py:   python3 tests/fjernet_dyrekort_test.py
"""
import asyncio, json, subprocess, sys, pathlib
from playwright.async_api import async_playwright

ROT = pathlib.Path(__file__).resolve().parent.parent
URL = 'http://localhost:8798/'
FEIL = []
BORTE = 'sorex-araneus'


def sjekk(navn, ok, info=''):
    print(('  OK   ' if ok else '  FEIL ') + navn + (f'  ({info})' if not ok and info != '' else ''))
    if not ok: FEIL.append(navn)


def lager(borte=True):
    dyr = ['sciurus-vulgaris'] + ([BORTE] if borte else [])
    sett = {'turdus-merula': {'date': '2026-11-02', 'dager': ['2026-11-02'], 'ts': 1}, 'sciurus-vulgaris': {'date': '2026-11-03', 'dager': ['2026-11-03'], 'ts': 1}}
    kjop = {f'dyr-{k}': {'pris': 12000, 'dato': '2026-10-01', 'ts': 1} for k in dyr}
    if borte:
        sett[BORTE] = {'date': '2026-11-04', 'dager': ['2026-11-04', '2026-11-05'], 'ts': 1}
        kjop['x-2'] = {'pris': 5000, 'dato': '2026-11-01', 'ts': 1, 'faktor': 2, 'kort': [{'key': BORTE, 'fra': '2026-11-01', 'pris': 0, 'ts': 1}]}
    t = 1764500000000
    return {'hagefugler:testmerke': '2026-09-30-pluss', 'fuglekort:intro': 'ferdig', 'hagefugler-oslo:hint': 'ok', 'fuglekort:deling': 'nei',
            'fuglekort:tittel:v2': '99', 'hagefugler:varsler-spurt': '1',
            'fuglekort:oppdrag': json.dumps({k: '2026-08-14' for k in ('forste', 'sok', 'arter3', 'tavle', 'dager2', 'kjop', 'arter5', 'dager3')}),
            'hagefugler-oslo:sett:v1': json.dumps(sett), 'hagefugler:kjop:v1': json.dumps(kjop),
            'hagefugler:bonusvist:v1': json.dumps({k: {'ts': 1} for k in dyr}),
            'hagefugler:tellinger:v1': json.dumps({f't{t}': {'start': t, 'slutt': t + 3600e3, 'omrade': 'Hagen', 'arter': {'turdus-merula': 2, **({BORTE: 1} if borte else {})}, 'egne': {}, 'ts': t}})}


async def side(b, ls):
    ctx = await b.new_context(viewport={'width': 390, 'height': 800}, device_scale_factor=1, has_touch=True, is_mobile=True, service_workers='block')
    await ctx.route('https://qfustbltxgbpwsntcrpd.supabase.co/**', lambda r: r.abort())
    await ctx.add_init_script("if (!sessionStorage.getItem('s')) { sessionStorage.setItem('s', '1'); localStorage.clear();"
                              + ''.join(f'localStorage.setItem({json.dumps(k)}, {json.dumps(v)});' for k, v in ls.items()) + '}')
    pg = await ctx.new_page(); js = []
    pg.on('pageerror', lambda e: js.append(str(e)))
    await pg.goto(URL, wait_until='networkidle'); await pg.wait_for_timeout(1200)
    return ctx, pg, js


async def klikk(pg, sel, ms=500):
    await pg.evaluate(f"(() => {{ const e = document.querySelector({json.dumps(sel)}); if (e) e.click(); }})()"); await pg.wait_for_timeout(ms)


async def rundtur(pg):
    """every window that lists cards, species or seeds; gives the text of the seed account and whether «Krattspissmus» shows anywhere"""
    tekst = []
    for apne, faner in (('#openStats', ['fane-kort', 'fane-statistikk', 'fane-merker', 'fane-profil']), ('#openSearch', []), ('#openTelling', []), ('#openFro', []), ('#openSettings', [])):
        await klikk(pg, apne, 700)
        for f in faner: await klikk(pg, f'#{f}', 500); tekst.append(await pg.evaluate("document.body.innerText"))
        tekst.append(await pg.evaluate("document.body.innerText"))
        await pg.keyboard.press('Escape'); await pg.wait_for_timeout(400)
    fro = await pg.evaluate("(() => { document.querySelector('#openFro') && document.querySelector('#openFro').click(); return new Promise(r => setTimeout(() => { const t = document.body.innerText; r(t); }, 700)); })()")
    await pg.keyboard.press('Escape'); await pg.wait_for_timeout(300)
    return '\n'.join(tekst), fro


async def main():
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', '8798', '-d', str(ROT / 'docs')], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        async with async_playwright() as pw:
            b = await pw.chromium.launch()
            ikke = await pw.chromium.launch()
            data = json.loads((ROT / 'data' / 'cards.json').read_text(encoding='utf-8'))
            sjekk('krattspissmus finnes ikke lenger i kortdataene', all(c['key'] != BORTE for c in data['kort']) and not any(c['id'] == 'b13' for c in data['kort']))

            print('=== med krattspissmus fra før (sett, kjøpt, avslørt, multiplikator, telling)')
            ctx, pg, js = await side(b, lager(True))
            tekst, _ = await rundtur(pg)
            kjop = await pg.evaluate("Object.keys(JSON.parse(localStorage.getItem('hagefugler:kjop:v1') || '{}')).sort()")
            sjekk('appen åpner, og alle vinduene virker uten JS-feil', not js, js)
            sjekk('«Krattspissmus» vises ingen steder', 'Krattspissmus' not in tekst)
            sjekk('kjøpet av kortet og multiplikatoren på det er borte (frøene kommer tilbake)', kjop == ['dyr-sciurus-vulgaris'], kjop)
            saldo1 = await pg.evaluate("document.querySelector('#openFro') ? document.querySelector('#openFro').textContent.replace(/\\D/g, '') : ''")
            await ctx.close()

            print('=== uten krattspissmus: samme saldo som over pluss kjøpene som ble regnet tilbake')
            ctx, pg, js2 = await side(b, lager(False))
            saldo2 = await pg.evaluate("document.querySelector('#openFro') ? document.querySelector('#openFro').textContent.replace(/\\D/g, '') : ''")
            sjekk('frøene er de samme som for en som aldri hadde kortet', saldo1 and saldo1 == saldo2, [saldo1, saldo2])
            await pg.evaluate("document.querySelector('#openHelp').click()"); await pg.wait_for_timeout(400)
            hjelp = await pg.evaluate("[...document.querySelectorAll('#helpDots [aria-label]')].map(x => x.getAttribute('aria-label'))")
            sjekk('Om kortene har krediteringen for dyrekortene, selv om bare ett er kjøpt', 'Bildekreditering dyrekort' in hjelp, hjelp)
            sjekk('ingen JS-feil', not js2, js2); await ctx.close()
            await b.close(); await ikke.close()
    finally:
        srv.terminate()
    print('\nFEIL:', FEIL or 'ingen')
    sys.exit(1 if FEIL else 0)


asyncio.run(main())
