#!/usr/bin/env bash
# Apply the migrations to a throwaway Postgres in Docker, with Supabase's API
# roles and default grants imitated, then run check_migration.sql.
set -euo pipefail
cd "$(dirname "$0")/.."
name=hub-migration-check
docker rm -f "$name" >/dev/null 2>&1 || true
docker run -d --name "$name" -e POSTGRES_PASSWORD=check postgres:17 >/dev/null
trap 'docker rm -f "$name" >/dev/null' EXIT
until docker exec "$name" pg_isready -U postgres >/dev/null 2>&1; do sleep 1; done
sleep 1
psql_() { docker exec -i "$name" psql -q -U postgres -v ON_ERROR_STOP=1 "$@"; }
psql_ <<'SQL'
create role anon nologin; create role authenticated nologin;
grant usage on schema public to anon, authenticated;
alter default privileges in schema public grant all on tables to anon, authenticated;
-- Supabase revokes create on public from ordinary roles.
revoke create on schema public from public;
-- Supabase's auth.uid(): the logged-in user, from the request's JWT.
create schema auth; grant usage on schema auth to authenticated;
create function auth.uid() returns uuid language sql stable as
  $f$ select nullif(current_setting('request.jwt.claim.sub', true), '')::uuid $f$;
SQL
for f in migrations/*.sql; do psql_ < "$f"; done
psql_ < tests/check_migration.sql
