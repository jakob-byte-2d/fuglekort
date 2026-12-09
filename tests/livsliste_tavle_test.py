"""Livslisten på tavla (9. desember 2026): med deling på sendes artene i livslisten («sett før appen») til Supabase
(tabellen forsett), bare arten og aldri årstallet; første gang alle som ligger på telefonen. Profilen på tavla viser
«Livslisten: M arter (N i appen og K sett før)» og seksjonen «Sett før appen» (profil_arter: «for» og «antall_for»).
Skjult artsliste: bare antallene. En eldre server (uten «for»): som før. Mangler tabellen (404), sendes ingenting, og
det prøves igjen etter 6 timer; resten sendes som før.
Kjør fra repoet etter python3 build.py:   python3 tests/livsliste_tavle_test.py [MAPPE_FOR_SKJERMBILDER]
"""
import asyncio, json, subprocess, sys, time, uuid, pathlib
from urllib.parse import urlparse, parse_qs
from playwright.async_api import async_playwright

ROT = pathlib.Path(__file__).resolve().parent.parent
BILDER = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1] else None
URL = 'http://localhost:8793/'
SUPA = 'qfustbltxgbpwsntcrpd.supabase.co'
FEIL = []
ANDRE = [
    {'user_id': 'u1', 'navn': 'Kjøttmeisen', 'tittel': 6, 'fro': 90000, 'arter': 2, 'dager': 80, 'merket': False},
    {'user_id': 'u2', 'navn': 'Skjult liste', 'tittel': 3, 'fro': 50000, 'arter': 5, 'dager': 40, 'merket': False},
    {'user_id': 'u3', 'navn': 'Gammel server', 'tittel': 2, 'fro': 30000, 'arter': 2, 'dager': 20, 'merket': False},
]
PROFIL = {
    'u1': {'antall': 2, 'vis': True, 'arter': ['parus-major', 'turdus-merula'], 'antall_for': 3, 'for': ['pica-pica', 'erithacus-rubecula', 'finnes-ikke']},
    'u2': {'antall': 5, 'vis': False, 'arter': None, 'antall_for': 3, 'for': None},
    'u3': {'antall': 2, 'vis': True, 'arter': ['parus-major', 'turdus-merula']},
}


def sjekk(navn, ok, info=''):
    print(('  OK   ' if ok else '  FEIL ') + navn + (f'  ({info})' if not ok and info != '' else ''))
    if not ok: FEIL.append(navn)


class Supa:
    def __init__(self, tabell=True):
        self.tabell, self.forsett, self.slettet, self.sett, self.avvist = tabell, [], [], [], 0

    async def handle(self, route):
        req = route.request; u = urlparse(req.url); m = req.method
        h = {'access-control-allow-origin': '*', 'access-control-allow-headers': '*', 'access-control-allow-methods': '*',
             'access-control-expose-headers': 'content-range', 'content-type': 'application/json'}
        if m == 'OPTIONS': return await route.fulfill(status=204, headers=h)
        svar = lambda st, b=None, ekstra=None: route.fulfill(status=st, headers={**h, **(ekstra or {})}, body='' if b is None else json.dumps(b))
        body = json.loads(req.post_data) if req.post_data else None
        if u.path in ('/auth/v1/signup', '/auth/v1/token'):
            uid = str(uuid.uuid4())
            return await svar(200, {'access_token': 'tok-' + uid[:8], 'refresh_token': 'ref-' + uid[:8], 'expires_in': 3600, 'expires_at': int(time.time()) + 3600, 'user': {'id': uid}})
        fn = u.path.rsplit('/', 1)[-1]
        if u.path == '/rest/v1/forsett':
            if not self.tabell:
                self.avvist += 1
                return await svar(404, {'code': 'PGRST205', 'message': "Could not find the table 'public.forsett' in the schema cache"})
            if m == 'POST': self.forsett += body; return await svar(201)
            if m == 'DELETE': self.slettet.append(parse_qs(u.query).get('art', [''])[0]); return await svar(204)
        if u.path == '/rest/v1/sett' and m == 'POST': self.sett += body; return await svar(201)
        if u.path == '/rest/v1/ledertavle' and m == 'GET':
            sel = parse_qs(u.query).get('select', [''])[0]
            if sel == 'user_id': return await svar(200, [], {'content-range': '*/0'})
            return await svar(200, ANDRE, {'content-range': f'0-{len(ANDRE) - 1}/{len(ANDRE)}'})
        if fn == 'profil_arter':
            r = next(x for x in ANDRE if x['user_id'] == body['uid'])
            return await svar(200, {'user_id': r['user_id'], 'navn': r['navn'], 'profilfugl': None, 'profilsett': None, **PROFIL[r['user_id']]})
        if fn in ('tavle_arter', 'tavle'):
            return await svar(200, {'periode': None, 'fra': None, 'til': None, 'antall': len(ANDRE), 'plass': None, 'meg': None, 'premier': [2000, 1000, 500], 'forrige': [],
                                    'rader': [{**r, 'n': r['arter'], 'plass': i + 1} for i, r in enumerate(ANDRE)]})
        if u.path.startswith('/rest/v1/rpc/'):
            return await svar(200, {'navn_status': 'ledig', 'mine_grupper': [], 'gruppe_fra_kode': None}.get(fn, None))
        if m == 'GET': return await svar(200, [], {'content-range': '*/0'})
        return await svar(201 if m == 'POST' else 204)


def lager(**x):
    d = {'hagefugler:testmerke': '2026-09-30-pluss', 'fuglekort:intro': 'ferdig', 'hagefugler-oslo:hint': 'ok', 'fuglekort:tittel:v2': '99', 'hagefugler:varsler-spurt': '1',
         'fuglekort:oppdrag': json.dumps({k: '2026-08-14' for k in ('forste', 'sok', 'arter3', 'tavle', 'dager2', 'kjop', 'arter5', 'dager3')}),
         'fuglekort:deling': 'ja', 'fuglekort:kallenavn': json.dumps({'navn': 'Test Meis 1', 'forslag': False}),
         'fuglekort:forsett:v1': json.dumps({'pica-pica': {'svar': 'for', 'aar': 2015, 'ts': 1}, 'cyanistes-caeruleus': {'svar': 'for', 'aar': None, 'ts': 1},
                                             'turdus-merula': {'svar': 'for', 'aar': 2001, 'ts': 1}}),
         'hagefugler-oslo:sett:v1': json.dumps({'turdus-merula': {'date': '2026-11-02', 'dager': ['2026-11-02'], 'ts': 1}})}
    d.update(x); return d


async def side(b, sb, ls, vent=lambda sb: sb.forsett or sb.avvist):
    ctx = await b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, has_touch=True, is_mobile=True, service_workers='block')
    await ctx.route(f'https://{SUPA}/**', sb.handle)
    await ctx.add_init_script("if (!sessionStorage.getItem('s')) { sessionStorage.setItem('s', '1'); localStorage.clear();"
                              + ''.join(f'localStorage.setItem({json.dumps(k)}, {json.dumps(v)});' for k, v in ls.items()) + '}')
    pg = await ctx.new_page(); js = []; pg.on('pageerror', lambda e: js.append(str(e)))
    await pg.goto(URL, wait_until='networkidle')
    for _ in range(40):
        await pg.wait_for_timeout(250)
        if vent(sb): break
    await pg.wait_for_timeout(500)
    return ctx, pg, js


async def klikk(pg, sel, ms=500):
    await pg.evaluate(f"document.querySelector({json.dumps(sel)}).click()"); await pg.wait_for_timeout(ms)


async def apne_tavla(pg):
    await klikk(pg, '#openMeny', 300); await klikk(pg, '#openTavle', 600)
    for _ in range(20):
        if await pg.evaluate("document.querySelectorAll('#tavleBody [data-tavle-rad]').length > 1"): break
        await pg.wait_for_timeout(250)


PROFILEN = """(() => { const b = document.querySelector('#tavleBody'), t = s => { const e = b.querySelector(s); return e ? e.textContent.trim() : null; };
  const lister = [...b.querySelectorAll('.profil-arter')].map(l => [...l.querySelectorAll('button')].map(x => x.textContent.trim()));
  return { navn: t('#profilNavn'), antall: t('.profil-antall'), livsliste: t('.profil-livsliste'), for: t('.profil-for'), lister,
           merk: [...b.querySelectorAll('.cap')].map(c => c.textContent.trim()).join(' | ') }; })()"""


async def profil(pg, uid):
    if uid == 'meg':        # my own profile: the same button as my row on the board
        await pg.evaluate("(() => { const b = document.createElement('button'); b.dataset.tavleRad = 'meg'; b.id = 'testMeg'; document.querySelector('#tavleBody').append(b); })()")
        await klikk(pg, '#testMeg', 700)
    else:
        await klikk(pg, f'#tavleBody [data-tavle-rad="{uid}"]', 900)
    return await pg.evaluate(PROFILEN)


async def main():
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', '8793', '-d', str(ROT / 'docs')], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        async with async_playwright() as pw:
            b = await pw.chromium.launch()

            print('=== sendingen: livslisten til forsett (med tabellen)')
            sb = Supa(True)
            ctx, pg, js = await side(b, sb, lager())
            arter = sorted(r.get('art') for r in sb.forsett)
            sjekk('første gang sendes hele livslisten, én rad per art', arter == ['cyanistes-caeruleus', 'pica-pica', 'turdus-merula'], sb.forsett)
            sjekk('   bare arten (og brukeren), aldri årstallet', all(set(r) == {'user_id', 'art'} for r in sb.forsett), sb.forsett)
            sjekk('   observasjonene sendes som før', any(r.get('art') == 'turdus-merula' for r in sb.sett), sb.sett)
            print('=== profilen til en annen på tavla')
            await apne_tavla(pg)
            p = await profil(pg, 'u1')
            sjekk('«Livslisten: 4 arter (2 i appen og 2 sett før)» (en ukjent art telles ikke)', p['livsliste'] == 'Livslisten: 4 arter (2 i appen og 2 sett før)', p)
            sjekk('   «2 fugler observert i hagen» som før', p['antall'] == '2 fugler observert i hagen', p)
            sjekk('   seksjonen «Sett før appen» med rødstrupe og skjære, alfabetisk', p['for'] == 'Sett før appen' and len(p['lister']) == 2 and p['lister'][1] == ['Rødstrupe', 'Skjære'], p)
            sjekk('   og artene fra appen først', p['lister'][0] == ['Kjøttmeis', 'Svarttrost'], p)
            if BILDER: await pg.screenshot(path=str(BILDER / 'livsliste_profil.png'), full_page=True)
            await klikk(pg, '#tavleBody [data-profillukk]', 500)
            p = await profil(pg, 'u2')
            sjekk('skjult artsliste: antallene, ingen lister', p['antall'] == '5 fugler observert i hagen' and p['livsliste'] == 'Livslisten: 8 arter (5 i appen og 3 sett før)'
                  and not p['lister'] and p['for'] is None and 'Artslista er skjult.' in p['merk'], p)
            await klikk(pg, '#tavleBody [data-profillukk]', 500)
            p = await profil(pg, 'u3')
            sjekk('eldre server (uten «for»): som før, uten livslistelinja', p['antall'] == '2 fugler observert i hagen' and p['livsliste'] is None and p['for'] is None and len(p['lister']) == 1, p)
            await klikk(pg, '#tavleBody [data-profillukk]', 500)

            print('=== min egen profil (fra telefonen)')
            p = await profil(pg, 'meg')
            sjekk('egen profil: «Livslisten: 3 arter (1 i appen og 2 sett før)», og svarttrosten bare i appen', p['livsliste'] == 'Livslisten: 3 arter (1 i appen og 2 sett før)'
                  and p['lister'] == [['Svarttrost'], ['Blåmeis', 'Skjære']], p)
            sjekk('ingen JS-feil', not js, js); await ctx.close()

            print('=== uten tabellen (forsett.sql ikke kjørt)')
            sb = Supa(False)
            ctx, pg, js = await side(b, sb, lager(), vent=lambda sb: sb.avvist and sb.sett)
            uten = await pg.evaluate("localStorage.getItem('fuglekort:uten-forsett')")
            ko = await pg.evaluate("JSON.parse(localStorage.getItem('fuglekort:usendt:forsett') || '[]').sort()")
            sjekk('404 fra forsett: merket, og prøves ikke igjen på 6 timer', sb.avvist == 1 and uten and abs(int(uten) / 1000 - time.time()) < 60, [sb.avvist, uten])
            sjekk('   køen beholdes til tabellen finnes', ko == ['cyanistes-caeruleus', 'pica-pica', 'turdus-merula'], ko)
            sjekk('   observasjonene sendes som før', any(r.get('art') == 'turdus-merula' for r in sb.sett), sb.sett)
            sjekk('ingen JS-feil', not js, js); await ctx.close()
            await b.close()
    finally:
        srv.terminate()
    print('\nFEIL:', FEIL or 'ingen')
    sys.exit(1 if FEIL else 0)


asyncio.run(main())
