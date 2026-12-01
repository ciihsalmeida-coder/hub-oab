-- Kit dos patrocinadores: cada foto do fotógrafo (pastas do Drive) com as marcas que a IA viu nela.
create table if not exists public.marcas_fotos (
  drive_id text primary key,
  nome text not null,
  pasta_id text not null,
  url text,
  marcas jsonb not null default '[]'::jsonb,
  erro text,
  analisado_em timestamptz not null default now()
);
alter table public.marcas_fotos enable row level security;
-- Sem políticas: só o service role (robô e área admin no servidor) lê e grava.
