-- Supabase schema for NutriDish
-- Run in Supabase SQL editor or via CLI.

-- Profiles
create table if not exists public.profiles (
  user_id uuid primary key references auth.users(id) on delete cascade,
  age int not null,
  weight_kg numeric not null,
  height_cm numeric not null,
  gender text not null check (gender in ('male','female')),
  activity text not null default 'moderate',
  targets jsonb not null,
  created_at timestamp with time zone default now(),
  updated_at timestamp with time zone default now()
);

-- Logs for meals
create table if not exists public.food_logs (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  meal_type text not null default 'unspecified',
  image_url text,
  food_name text,
  class_name text,
  confidence numeric,
  servings numeric default 1,
  calories numeric default 0,
  protein numeric default 0,
  fat numeric default 0,
  carbs numeric default 0,
  fiber numeric default 0,
  created_at timestamp with time zone default now()
);

-- Daily summaries and streak tracking
create table if not exists public.daily_summaries (
  user_id uuid not null references auth.users(id) on delete cascade,
  day date not null,
  totals jsonb not null,
  complete boolean not null default false,
  updated_at timestamp with time zone default now(),
  primary key (user_id, day)
);

-- Enable Row Level Security
alter table public.profiles enable row level security;
alter table public.food_logs enable row level security;
alter table public.daily_summaries enable row level security;

-- RLS: users can read/write their own rows
create policy if not exists "Profiles own" on public.profiles
  for all using (auth.uid() = user_id) with check (auth.uid() = user_id);

create policy if not exists "Food logs own" on public.food_logs
  for all using (auth.uid() = user_id) with check (auth.uid() = user_id);

create policy if not exists "Daily summaries own" on public.daily_summaries
  for all using (auth.uid() = user_id) with check (auth.uid() = user_id);

-- Storage bucket (create from UI or CLI). Name: food-uploads (public)
