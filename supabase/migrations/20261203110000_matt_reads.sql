-- The web app reads as Matt's logged-in user: select only, and only for his user id.
-- Any other account that signs in (sign-ups are off, but belt and braces) sees no rows,
-- and nobody but hub_ingest can write. current_items is security_invoker, so it inherits
-- the items policy.
grant select on items, runs, outputs, current_items to authenticated;

create policy matt_select on items   for select to authenticated
  using ((select auth.uid()) = '2af82c33-3130-42cd-8112-12164cb3a962'::uuid);
create policy matt_select on runs    for select to authenticated
  using ((select auth.uid()) = '2af82c33-3130-42cd-8112-12164cb3a962'::uuid);
create policy matt_select on outputs for select to authenticated
  using ((select auth.uid()) = '2af82c33-3130-42cd-8112-12164cb3a962'::uuid);
