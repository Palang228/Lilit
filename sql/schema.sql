-- A_ljurnal / Lilit MVP
-- Выполнять в Supabase SQL Editor.
create extension if not exists pgcrypto;

create table if not exists public.subjects (
  id uuid primary key default gen_random_uuid(),
  name text not null unique
);

create table if not exists public.profiles (
  id uuid primary key references auth.users(id) on delete cascade,
  full_name text not null default 'Пользователь',
  role text not null check (role in ('admin','teacher','student','parent')),
  class_name text,
  parent_id uuid references public.profiles(id) on delete set null,
  subject_id uuid references public.subjects(id) on delete set null,
  avatar_url text,
  phone text,
  created_at timestamptz not null default now()
);

create table if not exists public.timetable (
  id uuid primary key default gen_random_uuid(),
  class_name text not null,
  day_of_week int not null check (day_of_week between 1 and 6),
  lesson_number int not null check (lesson_number > 0),
  subject_id uuid not null references public.subjects(id) on delete restrict,
  unique(class_name, day_of_week, lesson_number)
);

create table if not exists public.homeworks (
  id uuid primary key default gen_random_uuid(),
  class_name text not null,
  subject_id uuid not null references public.subjects(id) on delete restrict,
  teacher_id uuid references public.profiles(id) on delete set null,
  topic text not null,
  paragraph text,
  exercise text not null,
  note text,
  created_at timestamptz not null default now(),
  due_date timestamptz,
  ai_questions jsonb default '[]'::jsonb
);

create table if not exists public.submissions (
  id uuid primary key default gen_random_uuid(),
  homework_id uuid not null references public.homeworks(id) on delete cascade,
  student_id uuid not null references public.profiles(id) on delete cascade,
  photo_url text,
  answer_text text,
  is_completed boolean not null default false,
  status text not null default 'submitted' check (status in ('submitted','checked','returned')),
  ai_feedback text,
  score int check (score between 0 and 100),
  extra_tasks jsonb default '[]'::jsonb,
  submitted_at timestamptz not null default now(),
  unique(homework_id, student_id)
);

create table if not exists public.marks (
  id uuid primary key default gen_random_uuid(),
  student_id uuid not null references public.profiles(id) on delete cascade,
  subject_id uuid not null references public.subjects(id) on delete restrict,
  teacher_id uuid references public.profiles(id) on delete set null,
  class_name text not null,
  value numeric(3,1) not null check (value between 2 and 5),
  category text not null check (category in ('homework','classwork','quarterly','annual','behavior')),
  comment text,
  created_at timestamptz not null default now()
);

create table if not exists public.notifications (
  id uuid primary key default gen_random_uuid(),
  parent_id uuid not null references public.profiles(id) on delete cascade,
  message text not null,
  is_read boolean not null default false,
  created_at timestamptz not null default now()
);

create table if not exists public.xp_log (
  id uuid primary key default gen_random_uuid(),
  student_id uuid not null references public.profiles(id) on delete cascade,
  xp_amount int not null,
  reason text,
  created_at timestamptz not null default now()
);

create index if not exists idx_homeworks_class_due on public.homeworks(class_name, due_date);
create index if not exists idx_submissions_student on public.submissions(student_id);
create index if not exists idx_marks_student_subject on public.marks(student_id, subject_id);
create index if not exists idx_notifications_parent on public.notifications(parent_id, created_at desc);
create index if not exists idx_xp_student on public.xp_log(student_id);



-- Безопасные миграции для уже созданного MVP.
alter table public.homeworks add column if not exists teacher_id uuid references public.profiles(id) on delete set null;
alter table public.submissions add column if not exists status text default 'submitted';
alter table public.submissions add column if not exists submitted_at timestamptz default now();
alter table public.submissions add column if not exists is_completed boolean default false;
alter table public.submissions add column if not exists extra_tasks jsonb default '[]'::jsonb;

-- Автоматическое создание профиля после регистрации через Supabase Auth.
create or replace function public.handle_new_user()
returns trigger language plpgsql security definer set search_path = public as $$
begin
  insert into public.profiles(id, full_name, role)
  values (
    new.id,
    coalesce(new.raw_user_meta_data->>'full_name', split_part(coalesce(new.email,''),'@',1), 'Пользователь'),
    coalesce(new.raw_user_meta_data->>'role', 'student')
  )
  on conflict (id) do nothing;
  return new;
end;
$$;

drop trigger if exists on_auth_user_created on auth.users;
create trigger on_auth_user_created
after insert on auth.users
for each row execute procedure public.handle_new_user();

-- RLS включён. Административные операции из Python выполняются service role.
alter table public.profiles enable row level security;
alter table public.subjects enable row level security;
alter table public.timetable enable row level security;
alter table public.homeworks enable row level security;
alter table public.submissions enable row level security;
alter table public.marks enable row level security;
alter table public.notifications enable row level security;
alter table public.xp_log enable row level security;

-- Минимальные политики. Перед production-аудитом их следует расширить под вашу модель школы.
create or replace function public.current_profile()
returns public.profiles language sql stable security definer set search_path=public as $$
  select * from public.profiles where id=auth.uid() limit 1
$$;

create policy "profiles own" on public.profiles for select using (
  auth.uid() = id or auth.uid() = parent_id
  or (select role from public.current_profile())='admin'
  or ((select role from public.current_profile())='teacher' and (select class_name from public.current_profile())=profiles.class_name)
);
create policy "subjects authenticated read" on public.subjects for select to authenticated using (true);
create policy "timetable authenticated read" on public.timetable for select to authenticated using (true);
create policy "homeworks class read" on public.homeworks for select to authenticated using (
  (select class_name from public.current_profile())=homeworks.class_name
);
create policy "homeworks teacher insert" on public.homeworks for insert to authenticated with check (
  teacher_id=auth.uid() and (select role from public.current_profile())='teacher'
);
create policy "submissions own or teacher" on public.submissions for select to authenticated using (
  student_id=auth.uid() or exists(
    select 1 from public.homeworks h
    where h.id=submissions.homework_id
      and (select role from public.current_profile())='teacher'
      and (select class_name from public.current_profile())=h.class_name
      and ((select subject_id from public.current_profile()) is null or (select subject_id from public.current_profile())=h.subject_id)
  )
);
create policy "submissions own insert" on public.submissions for insert to authenticated with check (student_id=auth.uid());
create policy "submissions own update" on public.submissions for update to authenticated using (student_id=auth.uid());
create policy "marks own or teacher class" on public.marks for select to authenticated using (
  student_id=auth.uid() or teacher_id=auth.uid() or (select role from public.current_profile())='parent' and
  (select id from public.current_profile())=(select parent_id from public.profiles where id=marks.student_id)
);
create policy "marks teacher insert" on public.marks for insert to authenticated with check (teacher_id=auth.uid());
create policy "notifications own" on public.notifications for select to authenticated using (parent_id=auth.uid());
create policy "notifications own update" on public.notifications for update to authenticated using (parent_id=auth.uid());
create policy "xp own read" on public.xp_log for select to authenticated using (student_id=auth.uid());


-- Необязательная автоматизация уведомлений (если в проекте включён pg_cron).
create or replace function public.notify_parents_about_due_homeworks()
returns void language plpgsql security definer set search_path=public as $$
declare
  next_school_day date := current_date + 1;
begin
  if extract(isodow from current_date)=5 then next_school_day := current_date + 3; end if;
  if extract(isodow from current_date)=6 then next_school_day := current_date + 2; end if;
  insert into public.notifications(parent_id,message)
  select distinct p.parent_id,
    'Напоминание: у ученика есть невыполненное домашнее задание на следующий учебный день.'
  from public.homeworks h
  join public.profiles child on child.class_name=h.class_name and child.role='student'
  join public.profiles p on p.id=child.parent_id
  where h.due_date::date=next_school_day
    and not exists (
      select 1 from public.submissions s
      where s.homework_id=h.id and s.student_id=child.id
    )
    and not exists (
      select 1 from public.notifications n
      where n.parent_id=p.parent_id
        and n.created_at::date=current_date
        and n.message like 'Напоминание:%'
    );
end;
$$;

-- После включения pg_cron в Supabase можно создать:
-- select cron.schedule('lilit-homework-reminders','0 20 * * *',
--   $$select public.notify_parents_about_due_homeworks();$$);
