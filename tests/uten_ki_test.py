"""KI-illustrasjonene er fjernet fra appen (9. desember 2026): de kan ikke velges i Innstillinger eller i fullskjerm, og
filene er borte. Et lagret KI-valg slettes, så standarden (Fotografier) gjelder. Et kort uten fotografi viser
illustrasjonen med Fotografier valgt. Fra 10. desember 2026 har alle dyrekortene fotografi, så testen tar bort
fotografiet til b16 Stålorm i en kopi av siden for å prøve det, og sjekker at det ekte b16 viser fotografiet.
Run from the repo after python3 build.py:   python3 tests/uten_ki_test.py [MAPPE_FOR_SKJERMBILDER]
"""
import asyncio, json, subprocess, sys, pathlib
from playwright.async_api import async_playwright

ROT = pathlib.Path(__file__).resolve().parent.parent
BILDER = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1] else None
URL = 'http://localhost:8797/'
FEIL = []


def sjekk(navn, ok, info=''):
    print(('  OK   ' if ok else '  FEIL ') + navn + (f'  ({info})' if not ok and info != '' else ''))
    if not ok: FEIL.append(navn)


def lager(**x):
    d = {'hagefugler:testmerke': '2026-09-30-pluss', 'fuglekort:intro': 'ferdig', 'hagefugler-oslo:hint': 'ok', 'fuglekort:deling': 'nei',
         'fuglekort:tittel:v2': '99', 'hagefugler:varsler-spurt': '1',
         'fuglekort:oppdrag': json.dumps({k: '2026-08-14' for k in ('forste', 'sok', 'arter3', 'tavle', 'dager2', 'kjop', 'arter5', 'dager3')}),
         'hagefugler-oslo:sett:v1': json.dumps({'turdus-merula': {'date': '2026-11-02', 'dager': ['2026-11-02'], 'ts': 1}}),
         'hagefugler:kjop:v1': json.dumps({f'dyr-{k}': {'pris': 12000, 'dato': '2026-10-01', 'ts': 1} for k in ('sciurus-vulgaris', 'erinaceus-europaeus', 'anguis-fragilis')}),
         'hagefugler:bonusvist:v1': json.dumps({k: {'ts': 1} for k in ('sciurus-vulgaris', 'erinaceus-europaeus', 'anguis-fragilis')})}
    d.update(x); return d


async def side(b, ls, hash='', uten_foto=None):
    ctx = await b.new_context(viewport={'width': 390, 'height': 800}, device_scale_factor=2, has_touch=True, is_mobile=True, service_workers='block')
    await ctx.route('https://qfustbltxgbpwsntcrpd.supabase.co/**', lambda r: r.abort())
    if uten_foto:                                          # the page as if this card had no photograph
        side_html = (ROT / 'docs' / 'index.html').read_text(encoding='utf-8')
        bort = f',"bildeFoto":"cards-foto/{uten_foto}.webp"'
        assert bort in side_html, bort
        await ctx.route(URL, lambda r: r.fulfill(status=200, content_type='text/html; charset=utf-8', body=side_html.replace(bort, '')))
    await ctx.add_init_script("if (!sessionStorage.getItem('s')) { sessionStorage.setItem('s', '1'); localStorage.clear();"
                              + ''.join(f'localStorage.setItem({json.dumps(k)}, {json.dumps(v)});' for k, v in ls.items()) + '}')
    pg = await ctx.new_page(); js = []
    pg.on('pageerror', lambda e: js.append(str(e)))
    await pg.goto(URL + hash, wait_until='networkidle'); await pg.wait_for_timeout(1200)
    return ctx, pg, js


async def klikk(pg, sel, ms=500):
    await pg.evaluate(f"document.querySelector({json.dumps(sel)}).click()"); await pg.wait_for_timeout(ms)


INNST = """(() => { const s = document.querySelector('#settingsSheet'), sek = document.querySelector('#bildeSek');
  return { alle: [...s.querySelectorAll('[data-bilder]')].map(b => b.dataset.bilder), synlige: [...s.querySelectorAll('[data-bilder]')].filter(b => !b.hidden).map(b => b.dataset.bilder),
    valgt: [...s.querySelectorAll('[data-bilder][aria-checked=true]')].map(b => b.dataset.bilder), tekst: sek.textContent.replace(/\\s+/g, ' ').trim(), skjult: sek.hidden,
    lagret: localStorage.getItem('hagefugler:bilder'), sprite: getComputedStyle(document.documentElement).getPropertyValue('--cardsprite') }; })()"""

STOR = """(() => { const e = document.querySelector('#storbilde'), sti = img => new URL(img.src).pathname.replace(/^\\//, '');
  const nabo = k => { const n = e.querySelector('.sb-nabo.' + k); return n.hidden ? null : sti(n.querySelector('img')).split('/')[0].replace(/^pictures-?/, '') || 'ki'; };   // «ki» would be the old folder pictures/   // the folder gives the set
  return { apen: !e.hidden, synlige: [...e.querySelectorAll('[data-sb]')].filter(b => !b.hidden).map(b => b.dataset.sb),
    av: [...e.querySelectorAll('[data-sb][aria-disabled=true]')].filter(b => !b.hidden).map(b => b.dataset.sb),
    vis: [...e.querySelectorAll('[data-sb][aria-checked=true]')].map(b => b.dataset.sb).join(),
    src: sti(document.querySelector('#sbImg')), hint: document.querySelector('#sbHint').textContent,
    forrige: nabo('forrige'), neste: nabo('neste'), kort: document.querySelector('#sbNavn').textContent }; })()"""


async def apne_storbilde(pg):
    r = await pg.evaluate("(() => { const r = document.querySelector('.card.is-top .front').getBoundingClientRect(); return [r.left, r.top, r.width, r.height]; })()")
    await pg.touchscreen.tap(r[0] + r[2] * .5, r[1] + r[3] * .35); await pg.wait_for_timeout(800)


async def main():
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', '8797', '-d', str(ROT / 'docs')], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        async with async_playwright() as pw:
            b = await pw.chromium.launch()

            print('=== KI valgt fra før: blir Fotografier, og KI finnes ikke i Innstillinger')
            ctx, pg, js = await side(b, lager(**{'hagefugler:bilder': 'ki'}))
            await klikk(pg, '#openSettings', 700)
            t = await pg.evaluate(INNST)
            sjekk('det lagrede KI-valget er slettet, og kortene viser fotografier', t['lagret'] is None and 'cards-foto' in t['sprite'], t)
            sjekk('Innstillinger: bare Fotografier og Illustrasjoner, Fotografier valgt', t['alle'] == ['foto', 'tegneserie'] and t['synlige'] == ['foto', 'tegneserie']
                  and t['valgt'] == ['foto'] and not t['skjult'], t)
            sjekk('ingen KI i teksten, og «alle de 73 fuglene» under begge valgene', 'KI' not in t['tekst'] and t['tekst'].count('alle de 73 fuglene') == 2, t['tekst'])
            if BILDER: await pg.screenshot(path=str(BILDER / 'uten_ki_innstillinger.png'))
            await klikk(pg, '[data-bilder="tegneserie"]')
            t = await pg.evaluate(INNST)
            sjekk('Illustrasjoner kan velges', t['lagret'] == 'tegneserie' and t['valgt'] == ['tegneserie'] and 'cards-tegneserie' in t['sprite'], t)
            await pg.focus('[data-bilder="tegneserie"]')
            rekke = []
            for _ in range(3):
                await pg.keyboard.press('ArrowDown'); await pg.wait_for_timeout(250); rekke.append((await pg.evaluate(INNST))['valgt'][0])
            sjekk('piltastene går rundt Fotografier og Illustrasjoner', rekke == ['foto', 'tegneserie', 'foto'], rekke)
            sjekk('ingen JS-feil', not js, js); await ctx.close()

            print('=== fullskjerm på et fuglekort: Foto og Illustrasjon, ikke KI')
            ctx, pg, js = await side(b, lager(), '#k1')
            await apne_storbilde(pg)
            s = await pg.evaluate(STOR)
            sjekk('Kjøttmeis: knappene Foto og Illustrasjon, fotografiet vises, «det andre bildet»', s['apen'] and s['kort'] == 'Kjøttmeis' and s['synlige'] == ['foto', 'tegneserie']
                  and s['vis'] == 'foto' and s['src'].startswith('pictures-foto/') and 'Sveip for å se det andre bildet.' in s['hint'], s)
            sjekk('naboene: ingen før fotografiet, illustrasjonen etter', s['forrige'] is None and s['neste'] == 'tegneserie', s)
            if BILDER: await pg.screenshot(path=str(BILDER / 'uten_ki_fullskjerm.png'))
            sjekk('ingen KI-knapp i fullskjerm', await pg.evaluate("!document.querySelector('#storbilde [data-sb=\"ki\"]')"))
            await klikk(pg, '#storbilde [data-sb="tegneserie"]', 800)
            s = await pg.evaluate(STOR)
            sjekk('Illustrasjon kan velges, og etter den kommer ingenting', s['vis'] == 'tegneserie' and s['src'].startswith('pictures-tegneserie/') and s['neste'] is None
                  and s['forrige'] == 'foto', s)
            sjekk('ingen JS-feil', not js, js); await ctx.close()

            print('=== dyrekortene: illustrasjonen der fotografi mangler, ingen KI')
            KORT = "(() => [document.querySelector('.card.is-top .front img').alt.split(':')[1].split(',')[0].trim(), new URL(document.querySelector('.card.is-top .front img').src).pathname.replace(/^\\//, '')])()"
            ctx, pg, js0 = await side(b, lager(), '#b16')
            kort = await pg.evaluate(KORT)
            sjekk('Stålorm har fotografi (fra 10. desember 2026)', kort == ['Stålorm', 'cards-foto/b16.webp'], kort)
            sjekk('ingen JS-feil', not js0, js0); await ctx.close()
            ctx, pg, js = await side(b, lager(), '#b16', uten_foto='b16')
            kort = await pg.evaluate(KORT)
            sjekk('Stålorm uten fotografi viser illustrasjonen med Fotografier valgt', kort == ['Stålorm', 'cards-tegneserie/b16.webp'], kort)
            await apne_storbilde(pg)
            s = await pg.evaluate(STOR)
            sjekk('fullskjerm: Foto mangler, illustrasjonen vises, ingen naboer', s['synlige'] == ['foto', 'tegneserie'] and s['av'] == ['foto'] and s['vis'] == 'tegneserie'
                  and s['src'].startswith('pictures-tegneserie/') and s['forrige'] is None and s['neste'] is None and 'har ikke fotografi ennå.' in s['hint']
                  and 'Sveip' not in s['hint'], s)
            await ctx.close()
            ctx, pg, js2 = await side(b, lager(), '#b01')
            await apne_storbilde(pg)
            s = await pg.evaluate(STOR)
            sjekk('Ekorn: Foto og Illustrasjon i fullskjerm', s['kort'] == 'Ekorn' and s['synlige'] == ['foto', 'tegneserie'] and not s['av']
                  and s['vis'] == 'foto' and s['forrige'] is None and s['neste'] == 'tegneserie' and 'Sveip for å se det andre bildet.' in s['hint'], s)
            sjekk('KI-filene er borte', await pg.evaluate("Promise.all(['cards/b12.webp', 'pictures/b12.webp', 'sprites/cards.webp', 'cards/001.webp'].map(u => fetch(u).then(r => r.status)))") == [404] * 4)
            sjekk('ingen JS-feil', not js and not js2, js + js2); await ctx.close()
            await b.close()
    finally:
        srv.terminate()
    print('\nFEIL:', FEIL or 'ingen')
    sys.exit(1 if FEIL else 0)


asyncio.run(main())
