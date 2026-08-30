-- NetSage AI — Supabase schema. Verbatim from scheme.md (tables) plus RLS on cases & reviews.

create extension if not exists pgcrypto; -- gen_random_uuid() guard for older PG

create table profiles (
  id uuid primary key references auth.users(id) on delete cascade,
  display_name text,
  role text default 'student',
  created_at timestamptz default now()
);

create table cases (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  title text not null,
  symptom text not null,
  topology_note text,
  show_outputs text,
  severity text default 'medium',
  status text default 'draft',
  created_at timestamptz default now(),
  updated_at timestamptz default now()
);

create table messages (
  id uuid primary key default gen_random_uuid(),
  case_id uuid not null references cases(id) on delete cascade,
  user_id uuid references auth.users(id) on delete cascade,
  role text not null,
  content text not null,
  created_at timestamptz default now()
);

create table diagnoses (
  id uuid primary key default gen_random_uuid(),
  case_id uuid not null references cases(id) on delete cascade,
  model_name text not null,
  root_cause text,
  confidence text,
  confidence_reason text,
  osi_layer text,
  concept text,
  evidence jsonb,
  missing_evidence jsonb,
  next_command text,
  next_command_reason text,
  fix_steps jsonb,
  verification_steps jsonb,
  alternative_causes jsonb,
  safety_note text,
  raw_response jsonb,
  created_at timestamptz default now()
);

create table rule_results (
  id uuid primary key default gen_random_uuid(),
  case_id uuid not null references cases(id) on delete cascade,
  rule_name text not null,
  status text not null,
  severity text,
  evidence text,
  details jsonb,
  created_at timestamptz default now()
);

create table reviews (
  id uuid primary key default gen_random_uuid(),
  diagnosis_id uuid not null references diagnoses(id) on delete cascade,
  reviewer_id uuid not null references auth.users(id),
  decision text not null,
  edited_root_cause text,
  edited_fix_steps jsonb,
  reviewer_comment text,
  created_at timestamptz default now()
);

create table verification_results (
  id uuid primary key default gen_random_uuid(),
  case_id uuid not null references cases(id) on delete cascade,
  reviewer_id uuid references auth.users(id),
  verification_command text,
  result text,
  success boolean,
  notes text,
  created_at timestamptz default now()
);

create table dataset_cases (
  id uuid primary key default gen_random_uuid(),
  case_id text unique not null,
  title text not null,
  symptom text not null,
  topology_note text,
  show_outputs text,
  expected_fault text not null,
  osi_layer text,
  concept text,
  severity text,
  expected_next_command text,
  expected_fix text,
  verification text,
  tags text,
  created_at timestamptz default now()
);

-- RLS: cases and reviews only, enforced with auth.uid() = {owner column}.
alter table cases enable row level security;
drop policy if exists cases_user_isolation on cases;
create policy cases_user_isolation on cases
  for all using (auth.uid() = user_id) with check (auth.uid() = user_id);

alter table reviews enable row level security;
drop policy if exists reviews_user_isolation on reviews;
create policy reviews_user_isolation on reviews
  for all using (auth.uid() = reviewer_id) with check (auth.uid() = reviewer_id);