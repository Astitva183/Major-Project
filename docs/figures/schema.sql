-- Reference only. Let the application manage migrations.
PRAGMA foreign_keys=ON;

CREATE TABLE students (
 id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT NOT NULL UNIQUE,
 password_hash TEXT NOT NULL, created INTEGER NOT NULL
);
CREATE TABLE sessions (
 digest TEXT PRIMARY KEY, owner INTEGER NOT NULL REFERENCES students ON DELETE CASCADE,
 csrf TEXT NOT NULL, expires INTEGER NOT NULL, idle_until INTEGER NOT NULL
);
CREATE TABLE throttle (bucket TEXT PRIMARY KEY, until INTEGER NOT NULL, attempts INTEGER NOT NULL);
CREATE TABLE consents (
 owner INTEGER NOT NULL REFERENCES students ON DELETE CASCADE, purpose TEXT NOT NULL,
 granted INTEGER NOT NULL, version TEXT NOT NULL, changed INTEGER NOT NULL,
 PRIMARY KEY(owner,purpose)
);
CREATE TABLE profiles (
 owner INTEGER PRIMARY KEY REFERENCES students ON DELETE CASCADE,
 details TEXT NOT NULL, updated INTEGER NOT NULL
);
CREATE TABLE skills (
 owner INTEGER REFERENCES profiles ON DELETE CASCADE, position INTEGER, name TEXT NOT NULL,
 possession TEXT NOT NULL, proficiency TEXT NOT NULL, PRIMARY KEY(owner,position)
);
CREATE TABLE preferences (
 owner INTEGER PRIMARY KEY REFERENCES profiles ON DELETE CASCADE, details TEXT NOT NULL
);

CREATE TABLE saved (
 id INTEGER PRIMARY KEY AUTOINCREMENT, owner INTEGER NOT NULL REFERENCES students ON DELETE CASCADE,
 kind TEXT NOT NULL CHECK(kind IN ('recommendation','roadmap','bookmark')),
 career TEXT NOT NULL, title TEXT NOT NULL, strategy TEXT NOT NULL,
 version TEXT NOT NULL, generation TEXT NOT NULL, payload TEXT NOT NULL, created INTEGER NOT NULL,
 UNIQUE(owner,id)
);
CREATE UNIQUE INDEX bookmark ON saved(owner,career) WHERE kind='bookmark';
CREATE TABLE progress (
 owner INTEGER NOT NULL, item INTEGER NOT NULL, resource TEXT NOT NULL,
 state TEXT NOT NULL CHECK(state IN ('not_started','in_progress','completed')),
 milestone INTEGER NOT NULL CHECK(milestone IN (0,1)), updated INTEGER NOT NULL,
 PRIMARY KEY(owner,item,resource),
 FOREIGN KEY(owner,item) REFERENCES saved(owner,id) ON DELETE CASCADE
);
CREATE TABLE feedback (
 owner INTEGER NOT NULL, item INTEGER NOT NULL, target TEXT NOT NULL,
 rating INTEGER NOT NULL CHECK(rating BETWEEN 1 AND 5), comment TEXT,
 strategy TEXT NOT NULL, version TEXT NOT NULL, generation TEXT NOT NULL,
 consent_version TEXT NOT NULL, submitted INTEGER NOT NULL,
 PRIMARY KEY(owner,item,target),
 FOREIGN KEY(owner,item) REFERENCES saved(owner,id) ON DELETE CASCADE
);

ALTER TABLE skills ADD COLUMN source TEXT NOT NULL DEFAULT 'self_reported';
ALTER TABLE skills ADD COLUMN canonical_element_id TEXT;
