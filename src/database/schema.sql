-- Parliament Productivity Tracker - Database Schema
-- Normalized relational design for Indian Parliamentary data analysis

PRAGMA journal_mode = WAL;
PRAGMA foreign_keys = ON;

-- Political parties
CREATE TABLE IF NOT EXISTS parties (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    abbreviation TEXT NOT NULL UNIQUE,
    alliance TEXT,          -- NDA, UPA, Third Front, Others
    founded_year INTEGER
);

-- Indian states and union territories
CREATE TABLE IF NOT EXISTS states (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    region TEXT NOT NULL,    -- North, South, East, West, Northeast, Central
    lok_sabha_seats INTEGER NOT NULL,
    population_millions REAL
);

-- Lok Sabha terms
CREATE TABLE IF NOT EXISTS lok_sabha_terms (
    number INTEGER PRIMARY KEY,
    start_date TEXT NOT NULL,
    end_date TEXT,
    pm_name TEXT NOT NULL,
    ruling_alliance TEXT NOT NULL,
    total_seats INTEGER DEFAULT 543
);

-- Parliament sessions
CREATE TABLE IF NOT EXISTS sessions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    lok_sabha_number INTEGER NOT NULL,
    session_number INTEGER NOT NULL,
    session_type TEXT NOT NULL,          -- Budget, Monsoon, Winter
    start_date TEXT NOT NULL,
    end_date TEXT NOT NULL,
    scheduled_days INTEGER NOT NULL CHECK(scheduled_days > 0),
    actual_sitting_days INTEGER NOT NULL CHECK(actual_sitting_days > 0 AND actual_sitting_days <= scheduled_days),
    total_hours_worked REAL NOT NULL CHECK(total_hours_worked >= 0),
    hours_lost_to_disruptions REAL DEFAULT 0 CHECK(hours_lost_to_disruptions >= 0),
    bills_introduced INTEGER DEFAULT 0 CHECK(bills_introduced >= 0),
    bills_passed INTEGER DEFAULT 0 CHECK(bills_passed >= 0 AND bills_passed <= bills_introduced),
    questions_raised INTEGER DEFAULT 0 CHECK(questions_raised >= 0),
    FOREIGN KEY (lok_sabha_number) REFERENCES lok_sabha_terms(number),
    UNIQUE(lok_sabha_number, session_number)
);

-- Members of Parliament
CREATE TABLE IF NOT EXISTS members (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    constituency TEXT NOT NULL,
    state_id INTEGER NOT NULL,
    party_id INTEGER NOT NULL,
    lok_sabha_number INTEGER NOT NULL,
    gender TEXT NOT NULL CHECK(gender IN ('Male', 'Female', 'Other')),
    age_at_election INTEGER,
    education TEXT,
    is_first_term INTEGER DEFAULT 0,
    FOREIGN KEY (state_id) REFERENCES states(id),
    FOREIGN KEY (party_id) REFERENCES parties(id),
    FOREIGN KEY (lok_sabha_number) REFERENCES lok_sabha_terms(number)
);

-- Bills introduced in Parliament
CREATE TABLE IF NOT EXISTS bills (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    bill_type TEXT NOT NULL,
    ministry TEXT NOT NULL,
    introduced_date TEXT NOT NULL,
    introduced_by_id INTEGER,
    lok_sabha_number INTEGER NOT NULL,
    session_id INTEGER,
    status TEXT NOT NULL DEFAULT 'Introduced',
    passage_date TEXT,
    days_to_pass INTEGER,
    referred_to_committee INTEGER DEFAULT 0,
    debate_hours REAL DEFAULT 0,
    FOREIGN KEY (introduced_by_id) REFERENCES members(id),
    FOREIGN KEY (lok_sabha_number) REFERENCES lok_sabha_terms(number),
    FOREIGN KEY (session_id) REFERENCES sessions(id)
);

-- Questions asked during Question Hour
CREATE TABLE IF NOT EXISTS questions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id INTEGER NOT NULL,
    member_id INTEGER NOT NULL,
    question_type TEXT NOT NULL CHECK(question_type IN ('Starred', 'Unstarred', 'Short Notice')),
    ministry TEXT NOT NULL,
    was_answered INTEGER DEFAULT 0,
    date_asked TEXT NOT NULL,
    FOREIGN KEY (session_id) REFERENCES sessions(id),
    FOREIGN KEY (member_id) REFERENCES members(id)
);

-- Parliamentary disruptions
CREATE TABLE IF NOT EXISTS disruptions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id INTEGER NOT NULL,
    date TEXT NOT NULL,
    house TEXT NOT NULL CHECK(house IN ('Lok Sabha', 'Rajya Sabha', 'Both')),
    duration_minutes INTEGER NOT NULL CHECK(duration_minutes > 0),
    reason TEXT,
    initiated_by_party_id INTEGER,
    FOREIGN KEY (session_id) REFERENCES sessions(id),
    FOREIGN KEY (initiated_by_party_id) REFERENCES parties(id)
);

-- MP attendance records per session
CREATE TABLE IF NOT EXISTS attendance (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    member_id INTEGER NOT NULL,
    session_id INTEGER NOT NULL,
    days_present INTEGER NOT NULL CHECK(days_present >= 0),
    days_absent INTEGER NOT NULL CHECK(days_absent >= 0),
    attendance_pct REAL NOT NULL CHECK(attendance_pct >= 0 AND attendance_pct <= 100),
    FOREIGN KEY (member_id) REFERENCES members(id),
    FOREIGN KEY (session_id) REFERENCES sessions(id),
    UNIQUE(member_id, session_id)
);

-- Performance indexes
CREATE INDEX IF NOT EXISTS idx_sessions_ls ON sessions(lok_sabha_number);
CREATE INDEX IF NOT EXISTS idx_members_party ON members(party_id);
CREATE INDEX IF NOT EXISTS idx_members_state ON members(state_id);
CREATE INDEX IF NOT EXISTS idx_members_ls ON members(lok_sabha_number);
CREATE INDEX IF NOT EXISTS idx_bills_ls ON bills(lok_sabha_number);
CREATE INDEX IF NOT EXISTS idx_bills_status ON bills(status);
CREATE INDEX IF NOT EXISTS idx_bills_ministry ON bills(ministry);
CREATE INDEX IF NOT EXISTS idx_questions_session ON questions(session_id);
CREATE INDEX IF NOT EXISTS idx_questions_member ON questions(member_id);
CREATE INDEX IF NOT EXISTS idx_disruptions_session ON disruptions(session_id);
CREATE INDEX IF NOT EXISTS idx_attendance_member ON attendance(member_id);
CREATE INDEX IF NOT EXISTS idx_attendance_session ON attendance(session_id);
