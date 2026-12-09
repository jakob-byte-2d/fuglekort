-- Livslisten på tavla (9. desember 2026): artene brukeren har sett før appen («sett før appen» i appen), uten årstall.
-- Kjør hele fila én gang i SQL Editor i Supabase. Den kan kjøres flere ganger. Det samme står i fuglekort.sql.
--   forsett      én rad per art på livslisten (bare fugler), uten årstall   bare eieren skriver; profil_arter viser dem
--   profil_arter sender også «for» (artene sett før, som ikke er registrert i appen) og «antall_for». Lista følger
--                vis_arter som artene i appen; antallet vises alltid. Teller ikke på tavla, i frøene eller noe annet.

create table if not exists public.forsett (
  user_id   uuid not null default auth.uid() references auth.users (id) on delete cascade,
  art       text not null check (art ~ '^[a-z]+(-[a-z]+){1,3}$' and length(art) <= 50),   -- f.eks. parus-major
  oppdatert timestamptz not null default now(),
  primary key (user_id, art)
);
drop trigger if exists forsett_oppdatert on public.forsett;
create trigger forsett_oppdatert before insert or update on public.forsett for each row execute function public.sett_oppdatert();
alter table public.forsett enable row level security;
drop policy if exists "egne rader" on public.forsett;
create policy "egne rader" on public.forsett for all to authenticated using ((select auth.uid()) = user_id) with check ((select auth.uid()) = user_id);
grant select, insert, update, delete on public.forsett to authenticated;

create or replace function public.profil_arter(uid uuid) returns jsonb
language plpgsql stable security definer set search_path = '' as $$
declare l public.ledertavle; arter jsonb; forsett jsonb; vis boolean;
begin
  select * into l from public.ledertavle where user_id = uid;
  if not found then return null; end if;
  select coalesce(jsonb_agg(st.art order by st.art), '[]'::jsonb) into arter
  from public.sett st where st.user_id = uid and not exists (select 1 from public.dyrearter da where da.art = st.art);
  -- livslisten: sett før appen, men ikke registrert i appen ennå
  select coalesce(jsonb_agg(fs.art order by fs.art), '[]'::jsonb) into forsett
  from public.forsett fs where fs.user_id = uid and not exists (select 1 from public.dyrearter da where da.art = fs.art)
    and not exists (select 1 from public.sett st where st.user_id = uid and st.art = fs.art);
  vis := l.vis_arter or uid = (select auth.uid());
  return jsonb_build_object('user_id', uid, 'navn', l.navn, 'antall', jsonb_array_length(arter), 'vis', vis,
                            'arter', case when vis then arter end, 'antall_for', jsonb_array_length(forsett),
                            'for', case when vis then forsett end, 'profilfugl', l.profilfugl, 'profilsett', l.profilsett);
end $$;
grant execute on function public.profil_arter(uuid) to anon, authenticated;
