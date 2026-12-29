-- LOCAL — Explore Visakhapatnam
-- Supabase (pgvector) Schema for Local Community Stories & Semantic Search
-- Run this once in your Supabase SQL Editor.

-- 1. Enable pgvector extension
create extension if not exists vector;

-- 2. Stories table (768-dim matches Gemini text-embedding-004)
create table if not exists public.stories (
  id text primary key,
  title text not null,
  title_te text,
  kind text not null check (kind in ('oral', 'verified')),
  category text not null default 'oral',
  badge_label text not null,
  location text,
  distance_label text,
  duration text,
  duration_sec integer default 120,
  lang_meta text,
  audio_dialect text,
  image_url text,
  fallback_image text,
  image_alt text,
  summary text not null,
  speaker_name text,
  speaker_initials text,
  speaker_role text,
  transcript_en jsonb default '[]'::jsonb,
  transcript_te jsonb default '[]'::jsonb,
  note_label text,
  note_body text,
  route_cta_label text,
  route_cta_dur text default '4h',
  embedding vector(768),
  created_at timestamptz default now()
);

-- 3. Fast cosine similarity index (HNSW)
create index if not exists stories_embedding_hnsw_idx
  on public.stories
  using hnsw (embedding vector_cosine_ops);

-- 4. Semantic similarity RPC used by Back end/services/supabase_vector.py
create or replace function public.match_stories(
  query_embedding vector(768),
  match_threshold float default 0.35,
  match_count int default 5
)
returns table (
  id text,
  title text,
  kind text,
  category text,
  badge_label text,
  location text,
  duration text,
  image_url text,
  summary text,
  speaker_name text,
  transcript_en jsonb,
  transcript_te jsonb,
  note_label text,
  note_body text,
  route_cta_label text,
  route_cta_dur text,
  similarity float
)
language sql stable
as $$
  select
    s.id,
    s.title,
    s.kind,
    s.category,
    s.badge_label,
    s.location,
    s.duration,
    s.image_url,
    s.summary,
    s.speaker_name,
    s.transcript_en,
    s.transcript_te,
    s.note_label,
    s.note_body,
    s.route_cta_label,
    s.route_cta_dur,
    1 - (s.embedding <=> query_embedding) as similarity
  from public.stories s
  where s.embedding is not null
    and 1 - (s.embedding <=> query_embedding) >= match_threshold
  order by s.embedding <=> query_embedding
  limit match_count;
$$;

-- 5. Enable Row-Level Security (public read for published community stories)
alter table public.stories enable row level security;

drop policy if exists "Public can read stories" on public.stories;
create policy "Public can read stories"
  on public.stories for select
  using (true);

-- Note: inserts/upserts should use your SUPABASE_SERVICE_ROLE_KEY on the backend,
-- or you can add an insert policy if using the anon key in development:
drop policy if exists "Backend can insert stories" on public.stories;
create policy "Backend can insert stories"
  on public.stories for insert
  with check (true);
