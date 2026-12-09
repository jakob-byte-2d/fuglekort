// Livslisten på tavla (tabellen forsett og profil_arter) i en Postgres i minnet (PGlite): hele supabase/fuglekort.sql
// med stand-ins for auth, pg_cron og pg_net, og så supabase/forsett.sql (fila som kjøres i Supabase) to ganger til.
// Sjekker formen på artsnavnet, at hver bruker bare når sine egne rader (RLS), at profil_arter sender «for» (bare
// artene som ikke er registrert i appen, uten dyrekort) og «antall_for», at vis_arter skjuler lista men ikke antallet,
// og at radene forsvinner med brukeren.
// Kjør (pakken må ligge ved siden av fila):  mkdir -p /tmp/pgl && cd /tmp/pgl && npm install @electric-sql/pglite
//        cp REPO/tests/forsett_sql_test.mjs . && node forsett_sql_test.mjs REPO
import { PGlite } from '@electric-sql/pglite';
import fs from 'fs';
const REPO = process.argv[2] || new URL('..', import.meta.url).pathname;
const db = new PGlite();
const q = (s, p) => db.query(s, p);
const fjern = t => t.replace(/^create extension.*$/gm, '');
await db.exec(`
  create role anon; create role authenticated; create role service_role;
  create schema auth; create table auth.users (id uuid primary key);
  create table public.innlogget (id uuid);
  create function auth.uid() returns uuid language sql stable as $$ select id from public.innlogget limit 1 $$;
  create schema net; create function net.http_post(url text, body jsonb default '{}', params jsonb default '{}', headers jsonb default '{}', timeout_milliseconds integer default 5000)
    returns bigint language sql as $$ select 1::bigint $$;
  create schema cron; create function cron.schedule(a text, b text, c text) returns bigint language sql as $$ select 1::bigint $$;
  set timezone = 'UTC';
`);
await db.exec(fjern(fs.readFileSync(`${REPO}/supabase/fuglekort.sql`, 'utf8')));
for (let i = 0; i < 2; i++) await db.exec(fs.readFileSync(`${REPO}/supabase/forsett.sql`, 'utf8'));   // the file run in Supabase, twice
await db.exec(`grant select on public.innlogget to authenticated, anon; grant usage on schema auth to authenticated, anon; grant execute on function auth.uid() to authenticated, anon;`);
let feil = 0; const sjekk = (navn, ok, info) => { console.log((ok ? '  OK   ' : '  FEIL ') + navn + (ok ? '' : '  ' + JSON.stringify(info))); if (!ok) feil++; };
const som = async (uid, rolle = 'authenticated') => { await q('reset role'); await q(`delete from public.innlogget`); if (uid) await q(`insert into public.innlogget values ($1)`, [uid]); if (rolle) await q(`set role ${rolle}`); };
const U = ['11111111-1111-1111-1111-111111111111', '22222222-2222-2222-2222-222222222222', '33333333-3333-3333-3333-333333333333'];
await q('reset role');
for (const u of U) await q(`insert into auth.users values ($1)`, [u]);
await q(`insert into public.dyrearter values ('sciurus-vulgaris') on conflict do nothing`);
for (const [u, navn, vis] of [[U[0], 'Kjøttmeisen', true], [U[1], 'Skjult liste', false]])
  await q(`insert into public.ledertavle (user_id, navn, fro, arter, dager, tittel, vis_arter) values ($1, $2, 100, 2, 2, 1, $3)`, [u, navn, vis]);

// the app writes its own rows (as authenticated, with RLS)
await som(U[0]);
await q(`insert into public.sett (art, dager) values ('parus-major', '{2026-12-01}'), ('turdus-merula', '{2026-12-02}')`);
await q(`insert into public.forsett (art) values ('pica-pica'), ('turdus-merula'), ('sciurus-vulgaris'), ('bubo-bubo')`);
const egne = (await q(`select art from public.forsett order by art`)).rows.map(r => r.art);
sjekk('appen skriver sine egne rader i forsett', egne.join() === 'bubo-bubo,pica-pica,sciurus-vulgaris,turdus-merula', egne);
await q(`insert into public.forsett (art) values ('pica-pica') on conflict (user_id, art) do update set art = excluded.art`);
sjekk('   og samme art igjen (on conflict, som appen sender) gir ingen ny rad', (await q(`select count(*)::int n from public.forsett`)).rows[0].n === 4);
for (const [v, navn] of [['Pica-pica', 'store bokstaver'], ['pica pica', 'mellomrom'], ['pica', 'bare ett ord'], ['<script>', 'tegn']]) {
  let avvist = false; try { await q(`insert into public.forsett (art) values ($1)`, [v]); } catch (e) { avvist = /check/i.test(e.message); }
  sjekk(`ugyldig artsnavn avvises: ${navn}`, avvist);
}
let fremmed = false; try { await q(`insert into public.forsett (user_id, art) values ($1, 'pica-pica')`, [U[1]]); } catch (e) { fremmed = /row-level security/i.test(e.message); }
sjekk('kan ikke skrive rader for en annen bruker', fremmed);
await som(U[1]);
await q(`insert into public.forsett (art) values ('erithacus-rubecula')`);
sjekk('en annen bruker ser bare sine egne rader', (await q(`select art from public.forsett`)).rows.map(r => r.art).join() === 'erithacus-rubecula');
await q(`delete from public.forsett where user_id = $1`, [U[0]]);
await som(null, null);
sjekk('   og kan ikke slette andres', (await q(`select count(*)::int n from public.forsett where user_id = $1`, [U[0]])).rows[0].n === 4);
await som(null, 'anon');
let anon = false; try { await q(`select * from public.forsett`); } catch (e) { anon = /permission denied/i.test(e.message); }
sjekk('anon kan ikke lese forsett', anon);

// profil_arter, seen by someone else
await som(U[1]);
const p0 = (await q(`select public.profil_arter($1) p`, [U[0]])).rows[0].p;
sjekk('profil_arter: «for» har bare artene som ikke er registrert i appen, uten dyrekort', JSON.stringify(p0.for) === '["bubo-bubo","pica-pica"]' && p0.antall_for === 2, p0);
sjekk('   og artene fra appen som før', JSON.stringify(p0.arter) === '["parus-major","turdus-merula"]' && p0.antall === 2 && p0.vis === true, p0);
await som(U[0]);
const p1 = (await q(`select public.profil_arter($1) p`, [U[1]])).rows[0].p;
sjekk('vis_arter = false: ingen lister, men antallet sett før', p1.vis === false && p1.for === null && p1.arter === null && p1.antall_for === 1, p1);
await som(U[1]);
const p1s = (await q(`select public.profil_arter($1) p`, [U[1]])).rows[0].p;
sjekk('   en selv ser sin egen liste', JSON.stringify(p1s.for) === '["erithacus-rubecula"]', p1s);
await som(null, 'anon');
sjekk('anon kan bruke profil_arter', (await q(`select public.profil_arter($1) p`, [U[0]])).rows[0].p.antall_for === 2);
await som(null, null);
await q(`delete from auth.users where id = $1`, [U[0]]);
sjekk('radene forsvinner med brukeren (slett_meg)', (await q(`select count(*)::int n from public.forsett where user_id = $1`, [U[0]])).rows[0].n === 0);
console.log(feil ? `FEIL: ${feil}` : 'FEIL: ingen');
process.exit(feil ? 1 : 0);
