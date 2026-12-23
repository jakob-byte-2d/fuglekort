# CLAUDE.md – fuglekort (appen Hagefugler)

Appen **Hagefugler**: kortstokken med 73 hagefugler og 16 dyrekort, med registrering, Hagefugltelling, ledertavle,
titler og glinskort. Hele appen er én fil, `src/app.html`, som `build.py` bygger til `docs/` (GitHub Pages,
https://jakob-byte-2d.github.io/fuglekort/). Play-versjonen (TWA, pakkenavn `no.fuglekort.hagefugler`) ligger på
fuglekort.no/app/, med en kopi på hagefugler.no/app/. Alt er på norsk (bokmål). README.md har detaljene; denne fila er
det du må vite før du endrer noe. Repoet heter `fuglekort` på GitHub, men ligger ofte i en mappe som heter `hagefugler`.

## Slik jobber Jakob

- Han ber ofte om en plan først: «Hvordan har du tenkt å gjøre dette? Ikke endre noe enda.» Da svarer du med planen
  og venter på «gjennomfør».
- Egen gren → PR → slå sammen først når han sier «slå sammen» (eller «ja» når han har bedt om det). Ikke push rett til `main`.
- Korte svar på norsk; han leser ofte på mobil. Skjermbilder når han ber om dem (Playwright, mobil 390 px).
- Ting han vil ta senere, står under «Åpne punkter» nederst.

## Faste regler

- **Ikke endre Fuglekort-builder** (den private kortfabrikken). Lese er greit.
- **Ny SQL:** legg den i `supabase/` (egen fil, og inn i `fuglekort.sql`). Jakob limer den inn i SQL Editor selv, og
  appkode som trenger den publiseres først etterpå. Ha en reserve hvis tabellen eller kolonnen mangler (mønsteret
  `fuglekort:uten-profilfugl`: prøv igjen etter 6 timer). Supabase-prosjektet heter «Fuglekort» (id `qfustbltxgbpwsntcrpd`).
- **Endres hva appen lagrer eller deler:** personvernerklæringen (hagefugler-nettside, `personvern/`) må endres, og
  Jakob må sjekke datasikkerhetsskjemaet i Play Console.
- **Hver endring i appen bygges til tre steder** (den siste er lett å glemme):
  1. `python3 build.py` → `docs/`
  2. `python3 build.py --play ../fuglekort_nettside/app` → fuglekort.no/app/ (det Play-appen åpner)
  3. `python3 build.py --play ../hagefugler-nettside/app` → hagefugler.no/app/; bytt så de to
     `https://fuglekort.no/personvern/` til `https://hagefugler.no/personvern/` i `app/index.html`.
  Én PR per repo. `fuglekort` slås sammen med squash, nettside-repoene med merge commit.
- **fuglekort.no/app/ skal ikke videresendes** til hagefugler.no; Play-appen åpner den.
- **iPhone-tilpasninger** skal ikke endre noe på Android.
- **PWABuilder-pakken** har signeringsnøkkelen og passordene: aldri vis eller gjenta dem, og ikke rør nøkkelen.
- Ikke tegn merkelogoer (Google Play, Vipps …) for hånd. Ikke skriv Jakobs hjemmeadresse på offentlige sider.
- Mot de publiserte sidene: bare GET.
- **Fjernede kort:** b13 Krattspissmus ble tatt ut 10. desember 2026 (numrene b14–b17 står). Et kort som
  forsvinner fra `cards.json`, må appen tåle hos dem som har det: `tests/fjernet_dyrekort_test.py`.
- **Bildene på kortene:** Fotografier (standard) eller Illustrasjoner (id `tegneserie`). KI-illustrasjonene er fjernet
  fra appen (9. desember 2026): importen tar dem ikke med, og kortene har ikke feltet `bilde`. Et kort uten bilde i det
  valgte settet viser det andre settet. Fra 10. desember 2026 har alle 73 fuglene og alle 16 dyrekortene både fotografi og illustrasjon.
- **Kortdesignet** kommer fra Fuglekort-builder (trykkmalen, samme som de trykte kortene, fra 23. desember 2026). Flytter fotoet seg på kortet, rett `BILDEFELT` i `src/app.html`.
- Ord: appen og kortstokken heter **Hagefugler**; den tegnede versjonen heter **Illustrasjoner**.

## Hvor ting ligger

- `src/app.html`: hele appen, i én funksjon (ingen globale variabler; testene går gjennom DOM-en).
  `src/sw.template.js`: service workeren. Hurtigbufferen får navn etter innholdet, så nye filer gir ny versjon av seg selv.
- `data/cards.json` (fra importen), `data/kortstokk.json` (de 73 fuglene, `velg_kortstokk.py`).
- `supabase/`: SQL-en og `functions/` (varslene). Appen speiler `sett`, `tellinger`, `kjop` og livslisten
  (`ForSett` → `forsett`, bare arten, ikke året; fra 9. desember 2026) til Supabase. Profilen på tavla viser livslisten.
- `tests/`: `python3 tests/alle.py` kjører alle (bygger `docs/` og Play-versjonen i en midlertidig mappe);
  `--sql` tar med Node/PGlite-testene. Alle var grønne 8. desember 2026.
- **Nye kort fra Fuglekort-builder:** `python3 importer_fuglekort.py <Fuglekort-builder/ut/app>`. Artefakten «app» fra
  GitHub Actions kan ikke lastes ned fra Claude-arbeidsflaten (lagringstjenesten er sperret). Bygg den fra samme commit
  i en egen kopi: `git -C <Fuglekort-builder> archive <commit> | tar -x -C <ny mappe>`, så `python3 bygg.py --uten-pdf`
  der. Se README («Hente nye kort fra Fuglekort-builder»). Foto med lisensen «Med tillatelse» vises som «Med tillatelse
  fra fotografen», uten lenke.

## I Claude-arbeidsflaten

- Nettside-repoene må ligge ved siden av dette: `../fuglekort_nettside` og `../hagefugler-nettside`.
- Ny gren: `git config --add remote.origin.fetch +refs/heads/<gren>:refs/remotes/origin/<gren>`, og push med
  `git -c push.negotiate=true push -u origin <gren>`. Ikke la noe ligge ucommittet eller upushet.

## Andre repoer (jakob-byte-2d)

- `Fuglekort-builder` (privat): kortfabrikken. Regnearket, fotoene, trykkfilene og appbildene.
- `fuglekort_nettside`: fuglekort.no, oversikten over kortstokk-serien. `/app/` er Play-appen, og
  `.well-known/assetlinks.json` hører til den.
- `hagefugler-nettside`: hagefugler.no (hjemmesiden, bestillingen, vilkår og personvern). `/app/` er en kopi av
  Play-appen. Har egen CLAUDE.md.

## Åpne punkter (desember 2026)

- Ingen akkurat nå.
