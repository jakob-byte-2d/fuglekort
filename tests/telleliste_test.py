"""Hagefugltellingen skjer i Telleliste (fra 14. desember 2026): «Start telling» åpner lista med en gang, ikke kortstokken.
Øverst i lista står «Slik teller du» (instruksjonene i en liten boks) og den samme stripa som på kortstokken: klokka,
antall arter, Kortstokken og Avslutt. Stripa og søket blir stående når lista rulles. Kortstokken går til kortene med
telleren under kortet, og Telleliste i stripa der tar deg tilbake. Mens tellingen pågår, går menyen rett til lista, og
appen åpner lista når den startes på nytt (ikke med en lenke til et kort). «Fortsett tellingen», Esc og tilbakeknappen i
oppsummeringen går tilbake dit tellingen var (lista eller kortstokken). Når tellingen er lagret, viser menyen startsiden igjen.
Kjør fra repoet etter python3 build.py:   python3 tests/telleliste_test.py [MAPPE_FOR_SKJERMBILDER]
"""
import asyncio, json, subprocess, sys, pathlib
from playwright.async_api import async_playwright

ROT = pathlib.Path(__file__).resolve().parent.parent
BILDER = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1] else None
URL = 'http://localhost:8799/'
FEIL = []


def sjekk(navn, ok, info=''):
    print(('  OK   ' if ok else '  FEIL ') + navn + (f'  ({info})' if not ok and info != '' else ''))
    if not ok: FEIL.append(navn)


LAGER = {'hagefugler:testmerke': '2026-09-30-pluss', 'fuglekort:intro': 'ferdig', 'hagefugler-oslo:hint': 'ok', 'fuglekort:deling': 'nei',
         'fuglekort:tittel:v2': '99', 'hagefugler:varsler-spurt': '1'}
APEN = "(document.querySelector('.sheet.on') || {}).id || null"


async def vent(pg, ms=500): await pg.wait_for_timeout(ms)


async def meny_telling(pg):
    await pg.evaluate("document.querySelector('#openMeny').click()"); await vent(pg, 300)
    await pg.evaluate("document.querySelector('#openTelling').click()"); await vent(pg, 600)


async def stripe(pg):
    return await pg.evaluate("""[document.querySelector('#listeTitle').textContent, document.querySelector('#tlHjelp').textContent,
      [...document.querySelectorAll('#listebar .tb-btn')].map(b => b.textContent), /^0:0\\d$/.test(document.querySelector('#lTid').textContent),
      document.querySelector('#lInfo').textContent, document.querySelector('#tInfo').textContent]""")


async def main():
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', '8799', '-d', str(ROT / 'docs')], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        async with async_playwright() as pw:
            b = await pw.chromium.launch()
            ctx = await b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, has_touch=True, is_mobile=True, service_workers='block')
            await ctx.route('https://qfustbltxgbpwsntcrpd.supabase.co/**', lambda r: r.abort())
            await ctx.add_init_script("if (!sessionStorage.getItem('s')) { sessionStorage.setItem('s', '1'); localStorage.clear();"
                                      + ''.join(f'localStorage.setItem({json.dumps(k)}, {json.dumps(v)});' for k, v in LAGER.items()) + '}')
            pg = await ctx.new_page(); js = []; pg.on('pageerror', lambda e: js.append(str(e)))
            await pg.goto(URL, wait_until='networkidle'); await vent(pg, 1500)

            print('=== start')
            sjekk('ingen telling: appen åpner på kortstokken', await pg.evaluate(APEN) is None)
            await meny_telling(pg)
            r = await pg.evaluate(f"[{APEN}, (document.querySelector('#tStart') || {{}}).textContent, document.querySelectorAll('#tellBody .fakta li').length]")
            sjekk('Hagefugltelling viser startsiden med instruksjonene og «Start telling»', r == ['tellSheet', 'Start telling', 3], r)
            tekst = await pg.evaluate("document.querySelectorAll('#tellBody .fakta li')[1].textContent")
            sjekk('   instruksjonen sier at du teller i telleliste, og at Kortstokken går til kortene',
                  tekst == 'Du teller i telleliste: trykk + ved arten, eller skriv inn tallet. Vil du heller bla i kortene, trykker du Kortstokken og teller under kortet.', tekst)
            await pg.evaluate("document.querySelector('#tStart').click()"); await vent(pg, 800)
            r = await pg.evaluate(f"[{APEN}, document.activeElement && document.activeElement.id, !document.querySelector('#tellebar').hidden, !document.querySelector('#teller').hidden]")
            sjekk('«Start telling» åpner telleliste med en gang (markøren på Kortstokken)', r == ['listeSheet', 'lKort', True, True], r)
            s = await stripe(pg)
            sjekk('   øverst: «Telleliste», «Slik teller du» og stripa med klokka, «ingen talt», Kortstokken og Avslutt',
                  s == ['Telleliste', 'Slik teller du', ['Kortstokken', 'Avslutt'], True, 'ingen talt', 'ingen talt'], s)
            if BILDER: await pg.screenshot(path=str(BILDER / 'telleliste_start.png'))

            print('=== telle i lista')
            await pg.evaluate("document.querySelector('#tliste li[data-k=\"cyanistes-caeruleus\"] [data-d=\"1\"]').click()"); await vent(pg, 200)
            await pg.evaluate("document.querySelector('#tliste li[data-k=\"cyanistes-caeruleus\"] [data-d=\"1\"]').click()"); await vent(pg, 200)
            await pg.evaluate("document.querySelector('#tliste li[data-k=\"parus-major\"] [data-d=\"1\"]').click()"); await vent(pg, 300)
            s = await stripe(pg)
            sjekk('+ i lista: «2 arter» i stripa i lista og på kortstokken', s[4:] == ['2 arter', '2 arter'], s)
            await pg.evaluate("document.querySelector('#listeSheet').scrollTop = 1500"); await vent(pg, 300)
            r = await pg.evaluate("""(() => { const l = document.querySelector('#listeSheet').getBoundingClientRect(), b = document.querySelector('#listebar').getBoundingClientRect(),
                q = document.querySelector('#lq').getBoundingClientRect(); return [document.querySelector('#listeSheet').scrollTop > 1000, b.top - l.top < 140, q.top - l.top < 260]; })()""")
            sjekk('   rullet ned: stripa og søket står fortsatt øverst', r == [True, True, True], r)
            if BILDER: await pg.screenshot(path=str(BILDER / 'telleliste_rullet.png'))
            await pg.evaluate("document.querySelector('#listeSheet').scrollTop = 0")

            print('=== Slik teller du')
            await pg.click('#tlHjelp'); await vent(pg, 400)
            r = await pg.evaluate("""[!document.querySelector('#dlg').hidden, document.querySelector('#dlgT').textContent, document.querySelectorAll('#dlgTekst .fakta li').length,
              !!document.querySelector('#dlgTekst .tl-birdlife') && document.querySelector('#dlgTekst .tl-birdlife').textContent.startsWith('Hagefugltellingen arrangeres av BirdLife Norge'),
              [...document.querySelectorAll('#dlgKnapper .btn')].map(b => b.textContent)]""")
            sjekk('«Slik teller du» åpner instruksjonene og BirdLife Norge i en boks med OK', r == [True, 'Slik teller du', 3, True, ['OK']], r)
            if BILDER: await pg.screenshot(path=str(BILDER / 'telleliste_hjelp.png'))
            await pg.evaluate("document.querySelector('#dlgKnapper .btn').click()"); await vent(pg, 400)
            r = await pg.evaluate(f"[document.querySelector('#dlg').hidden, {APEN}, document.activeElement && document.activeElement.id]")
            sjekk('   OK lukker boksen, og lista står (markøren tilbake på «Slik teller du»)', r == [True, 'listeSheet', 'tlHjelp'], r)

            print('=== Kortstokken og tilbake')
            await pg.evaluate("document.querySelector('#lKort').click()"); await vent(pg)
            r = await pg.evaluate(f"[{APEN}, !document.querySelector('#teller').hidden, document.activeElement && document.activeElement.id, document.querySelector('#tListe').textContent]")
            sjekk('Kortstokken går til kortene med telleren under kortet (markøren på Telleliste)', r == [None, True, 'tListe', 'Telleliste'], r)
            if BILDER: await pg.screenshot(path=str(BILDER / 'telleliste_kortstokken.png'))
            for_ = await pg.evaluate("[document.querySelector('#tlNavn').textContent, +document.querySelector('#tlAnt').value]")
            await pg.evaluate("document.querySelector('#teller [data-d=\"1\"]').click()"); await vent(pg, 300)
            etter = await pg.evaluate("+document.querySelector('#tlAnt').value")
            await pg.evaluate("document.querySelector('#tListe').click()"); await vent(pg)
            r = await pg.evaluate(f"[{APEN}, document.querySelector('#lInfo').textContent]")
            sjekk(f'   + under kortet teller ({for_[0]}: {for_[1]} → {etter}), og Telleliste tar deg tilbake til lista', etter == for_[1] + 1 and r[0] == 'listeSheet' and r[1] in ('2 arter', '3 arter'), [for_, etter, r])
            await pg.evaluate("[...document.querySelectorAll('#tliste li[data-k]')].find(li => li.dataset.k === 'cyanistes-caeruleus').querySelector('[data-go]').click()"); await vent(pg)
            r = await pg.evaluate(f"[{APEN}, document.querySelector('#tlNavn').textContent, document.querySelector('#tlAnt').value]")
            sjekk('   et trykk på navnet i lista viser kortet (Blåmeis, 2)', r == [None, 'Blåmeis', '2'], r)
            await meny_telling(pg)
            r = await pg.evaluate(f"[{APEN}, document.querySelector('#tellSheet').classList.contains('on')]")
            sjekk('mens tellingen pågår, går Hagefugltelling i menyen rett til lista', r == ['listeSheet', False], r)
            await pg.evaluate("history.back()"); await vent(pg, 700)
            sjekk('   tilbakeknappen i lista går til kortstokken', await pg.evaluate(APEN) is None)

            print('=== oppsummeringen')
            await pg.evaluate("document.querySelector('#tListe').click()"); await vent(pg)
            await pg.evaluate("document.querySelector('#lSlutt').click()"); await vent(pg)
            r = await pg.evaluate(f"[{APEN}, document.querySelector('#sumTitle').textContent, !!document.querySelector('#sumFortsett')]")
            sjekk('Avslutt i lista åpner oppsummeringen («Avslutte tellingen?»)', r == ['sumSheet', 'Avslutte tellingen?', True], r)
            await pg.evaluate("document.querySelector('#sumFortsett').click()"); await vent(pg)
            sjekk('   «Fortsett tellingen» går tilbake til lista', await pg.evaluate(APEN) == 'listeSheet')
            await pg.evaluate("document.querySelector('#lSlutt').click()"); await vent(pg)
            await pg.keyboard.press('Escape'); await vent(pg)
            sjekk('   Esc går tilbake til lista', await pg.evaluate(APEN) == 'listeSheet')
            await pg.evaluate("document.querySelector('#lSlutt').click()"); await vent(pg)
            await pg.evaluate("history.back()"); await vent(pg, 700)
            sjekk('   tilbakeknappen går tilbake til lista', await pg.evaluate(APEN) == 'listeSheet')
            await pg.evaluate("document.querySelector('#lKort').click()"); await vent(pg)
            await pg.evaluate("document.querySelector('#tSlutt').click()"); await vent(pg)
            await pg.evaluate("document.querySelector('#sumFortsett').click()"); await vent(pg)
            sjekk('   Avslutt på kortstokken og «Fortsett tellingen»: tilbake til kortstokken', await pg.evaluate(APEN) is None)

            print('=== appen åpnet på nytt midt i en telling')
            await pg.reload(wait_until='networkidle'); await vent(pg, 1200)
            r = await pg.evaluate(f"[{APEN}, document.activeElement && document.activeElement.id, !document.querySelector('#tellebar').hidden]")
            sjekk('appen åpner på lista', r == ['listeSheet', 'lKort', True], r)
            await pg.goto(URL + '#k5', wait_until='networkidle'); await pg.reload(wait_until='networkidle'); await vent(pg, 1200)
            r = await pg.evaluate(f"[{APEN}, document.querySelector('#tlNavn').textContent, !document.querySelector('#tellebar').hidden]")
            sjekk('   men ikke med en lenke til et kort (#k5): kortet, med stripa', r[0] is None and r[2] and r[1] != '', r)
            await pg.goto(URL, wait_until='networkidle'); await pg.reload(wait_until='networkidle'); await vent(pg, 1200)

            print('=== lagre tellingen')
            sjekk('lista er åpen', await pg.evaluate(APEN) == 'listeSheet')
            await pg.evaluate("document.querySelector('#lSlutt').click()"); await vent(pg)
            await pg.evaluate("document.querySelector('#sumAvslutt').click()"); await vent(pg, 1200)
            for _ in range(8):
                await pg.evaluate("for (const id of ['#fest', '#bfest']) { const e = document.querySelector(id); if (e && e.classList.contains('on')) e.click(); } const v = document.querySelector('#festVent'); if (v && !v.hidden) v.click();"); await vent(pg, 200)
            if await pg.evaluate(APEN) == 'sumSheet':
                await pg.evaluate("document.querySelector('#closeSum').click()"); await vent(pg)
            r = await pg.evaluate(f"[{APEN}, document.querySelector('#tellebar').hidden, Object.values(JSON.parse(localStorage.getItem('hagefugler:tellinger:v1'))).every(v => v.slutt > 0)]")
            sjekk('lagret: ingen stripe, ingen telling pågår', r == [None, True, True], r)
            await meny_telling(pg)
            r = await pg.evaluate(f"[{APEN}, (document.querySelector('#tStart') || {{}}).textContent, document.querySelectorAll('#tellBody .tl-hist li').length]")
            sjekk('   menyen viser startsiden igjen, med tellingen under «Tidligere tellinger»', r == ['tellSheet', 'Start telling', 1], r)
            await pg.evaluate("document.querySelector('#closeTell').click()"); await vent(pg)
            await pg.evaluate("document.querySelector('#tListe').click()"); await vent(pg)
            sjekk('   og lista åpnes ikke uten en telling', await pg.evaluate(APEN) is None)
            await pg.reload(wait_until='networkidle'); await vent(pg, 1200)
            sjekk('   etter omstart: kortstokken', await pg.evaluate(APEN) is None)
            sjekk('ingen JS-feil', not js, js)
            await b.close()
    finally:
        srv.terminate()
    print('FEIL: ' + (', '.join(FEIL) if FEIL else 'ingen'))
    sys.exit(1 if FEIL else 0)

asyncio.run(main())
