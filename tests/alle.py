"""Kjører alle testene og viser resultatet til slutt.

    python3 tests/alle.py            # appen og nettsidene (Playwright)
    python3 tests/alle.py --sql      # også SQL- og push-testene (Node; pakkene installeres i ~/.cache/hagefugler-tester)

Bygger docs/ først, og Play-versjonen i en midlertidig mappe (nettside-repoene røres ikke). nettside_test kjøres mot
../fuglekort_nettside hvis den finnes. Avslutter med 1 hvis noe feilet.
"""
import pathlib, shutil, subprocess, sys, tempfile, time

ROT = pathlib.Path(__file__).resolve().parent.parent
NETTSIDE = ROT.parent / 'fuglekort_nettside'
PY = ['egne_arter_test', 'fjernet_dyrekort_test', 'foto_tillatelse_test', 'livsliste_tavle_test', 'mange_arter_test', 'meny_test', 'oppdrag_test', 'profilbilde_test',
      'tavle_profilfugl_test', 'telleliste_test', 'uten_ki_test', 'varsler_test']
PGLITE = ['egne_arter_sql_test', 'forsett_sql_test', 'merket_sql_test', 'profilfugl_sql_test', 'varsler_sql_test']
RESULTAT = []


def kjor(navn, cmd, cwd=ROT, timeout=900):
    t = time.time()
    try:
        r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout)
        ok, ut = r.returncode == 0, (r.stdout + r.stderr)
    except subprocess.TimeoutExpired:
        ok, ut = False, f'tidsavbrudd etter {timeout} s'
    RESULTAT.append((navn, ok, time.time() - t))
    print(f"{'OK  ' if ok else 'FEIL'} {navn} ({time.time() - t:.0f} s)", flush=True)
    if not ok:
        print('\n'.join('     ' + l for l in ut.strip().splitlines()[-15:]), flush=True)
    return ok


def node_pakker():
    """PGlite og http_ece til Node-testene, installert én gang."""
    mappe = pathlib.Path.home() / '.cache' / 'hagefugler-tester'
    if not (mappe / 'node_modules' / '@electric-sql' / 'pglite').is_dir() or not (mappe / 'node_modules' / 'http_ece').is_dir():
        mappe.mkdir(parents=True, exist_ok=True)
        subprocess.run(['npm', 'install', '--silent', '--no-audit', '--no-fund', '@electric-sql/pglite', 'http_ece'], cwd=mappe, check=True)
    return mappe


def main():
    if not kjor('build.py (docs/)', [sys.executable, 'build.py']):
        sys.exit(1)
    with tempfile.TemporaryDirectory(prefix='hagefugler-play-') as tmp:
        play = pathlib.Path(tmp)
        if kjor('build.py --play (midlertidig mappe)', [sys.executable, 'build.py', '--play', str(play / 'app')]):
            kjor('play_test', [sys.executable, 'tests/play_test.py', str(play)])
            kjor('forsett_test', [sys.executable, 'tests/forsett_test.py', str(play)])
    for t in PY:
        kjor(t, [sys.executable, f'tests/{t}.py'])
    if NETTSIDE.is_dir():
        kjor('nettside_test (fuglekort_nettside)', [sys.executable, 'tests/nettside_test.py', str(NETTSIDE)])
    else:
        print(f'HOPPET OVER nettside_test: fant ikke {NETTSIDE}')
    if '--sql' in sys.argv:
        mappe = node_pakker()
        for t in PGLITE:
            shutil.copy(ROT / 'tests' / f'{t}.mjs', mappe)
            kjor(t, ['node', f'{t}.mjs', str(ROT)], cwd=mappe)
        shutil.copy(ROT / 'tests' / 'varsler_push_test.mjs', mappe)
        kjor('varsler_push_test', ['node', '--experimental-strip-types', '--no-warnings', 'varsler_push_test.mjs', str(ROT)], cwd=mappe)
    feil = [n for n, ok, _ in RESULTAT if not ok]
    print(f'\n{len(RESULTAT) - len(feil)} av {len(RESULTAT)} grønne.' + (f' Feilet: {", ".join(feil)}' if feil else ''))
    sys.exit(1 if feil else 0)


main()
