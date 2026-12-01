CREATE TABLE IF NOT EXISTS users (
 id TEXT PRIMARY KEY, email TEXT UNIQUE NOT NULL, password TEXT NOT NULL,
 role TEXT NOT NULL CHECK(role IN ('solicitante','transportador'))
);
CREATE TABLE IF NOT EXISTS sessions (
 token TEXT PRIMARY KEY, owner TEXT NOT NULL REFERENCES users(id), expires BIGINT NOT NULL
);
CREATE TABLE IF NOT EXISTS cargo (
 id TEXT PRIMARY KEY, owner TEXT NOT NULL REFERENCES users(id), origin TEXT NOT NULL,
 destination TEXT NOT NULL, weight INTEGER NOT NULL CHECK(weight>0), volume INTEGER NOT NULL CHECK(volume>0),
 open INTEGER NOT NULL DEFAULT 1
);
CREATE INDEX IF NOT EXISTS cargo_route ON cargo(origin,destination,open);
CREATE TABLE IF NOT EXISTS trips (
 id TEXT PRIMARY KEY, owner TEXT NOT NULL REFERENCES users(id), vehicle TEXT NOT NULL,
 origin TEXT NOT NULL, destination TEXT NOT NULL, weight INTEGER NOT NULL CHECK(weight>=0),
 volume INTEGER NOT NULL CHECK(volume>=0)
);
CREATE TABLE IF NOT EXISTS offers (
 id TEXT PRIMARY KEY, trip TEXT NOT NULL REFERENCES trips(id), cargo TEXT NOT NULL REFERENCES cargo(id),
 price INTEGER NOT NULL CHECK(price>0), UNIQUE(trip,cargo)
);
CREATE TABLE IF NOT EXISTS transports (
 cargo TEXT PRIMARY KEY REFERENCES cargo(id), offer TEXT UNIQUE NOT NULL REFERENCES offers(id)
);

CREATE TABLE IF NOT EXISTS vehicles (
    id TEXT PRIMARY KEY,
    owner TEXT NOT NULL REFERENCES users(id),
    model TEXT NOT NULL,
    plate TEXT NOT NULL,
    max_weight INTEGER NOT NULL CHECK (max_weight > 0),
    max_volume INTEGER NOT NULL CHECK (max_volume > 0),
    photo TEXT NOT NULL DEFAULT '',
    UNIQUE(owner, plate)
);
CREATE TABLE IF NOT EXISTS trip_details (
    trip TEXT PRIMARY KEY REFERENCES trips(id),
    vehicle_id TEXT NOT NULL REFERENCES vehicles(id),
    departure TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS cargo_details (
    cargo TEXT PRIMARY KEY REFERENCES cargo(id),
    description TEXT NOT NULL,
    pickup TEXT NOT NULL,
    photo TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS chats (
 id TEXT PRIMARY KEY, kind TEXT NOT NULL, listing TEXT NOT NULL,
 guest TEXT NOT NULL REFERENCES users(id), owner TEXT NOT NULL REFERENCES users(id),
 title TEXT NOT NULL, UNIQUE(kind,listing,guest), CHECK(guest<>owner)
);
CREATE TABLE IF NOT EXISTS chat_messages (
 id TEXT PRIMARY KEY, chat TEXT NOT NULL REFERENCES chats(id),
 sender TEXT NOT NULL REFERENCES users(id), body TEXT NOT NULL, sent BIGINT NOT NULL
);
CREATE INDEX IF NOT EXISTS chat_time ON chat_messages(chat,sent,id);
