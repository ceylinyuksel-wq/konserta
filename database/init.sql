-- Konserta | CS306 Project Part 1 | Group 16
-- init.sql: sema + ornek veri (MySQL 8.0.16+)
-- Dosya tekrar calistirilabilir: veritabani sifirdan olusturulur.
-- Calistirma:  mysql -u root -p < init.sql

DROP DATABASE IF EXISTS konserta_db;
CREATE DATABASE konserta_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE konserta_db;

-- ===================== Entities =====================
-- Not: Tek kolonlu surrogate PK'ler AUTO_INCREMENT yapildi, boylece web
-- arayuzunden yeni kayit eklerken ID elle girilmez. Phase 2 semasindan tek fark budur.

CREATE TABLE Country (
    country_code CHAR(2) PRIMARY KEY,
    name         VARCHAR(100) NOT NULL UNIQUE
);

CREATE TABLE SubscriptionPlan (
    plan_id       INT AUTO_INCREMENT PRIMARY KEY,
    name          VARCHAR(50) NOT NULL UNIQUE,
    monthly_price DECIMAL(6,2) NOT NULL CHECK (monthly_price >= 0),
    max_devices   INT NOT NULL CHECK (max_devices > 0)
);

CREATE TABLE Users (
    user_id      INT AUTO_INCREMENT PRIMARY KEY,
    name         VARCHAR(100) NOT NULL,
    email        VARCHAR(150) NOT NULL UNIQUE,
    reg_date     DATE NOT NULL,
    country_code CHAR(2) NOT NULL,
    plan_id      INT NOT NULL,
    FOREIGN KEY (country_code) REFERENCES Country(country_code),
    FOREIGN KEY (plan_id) REFERENCES SubscriptionPlan(plan_id)
);

CREATE TABLE Device (
    device_id   INT AUTO_INCREMENT PRIMARY KEY,
    name        VARCHAR(100) NOT NULL,
    device_type VARCHAR(30) NOT NULL,
    os          VARCHAR(30),
    user_id     INT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES Users(user_id) ON DELETE CASCADE
);

CREATE TABLE Payment (
    payment_id     INT AUTO_INCREMENT PRIMARY KEY,
    payment_date   DATE NOT NULL,
    amount         DECIMAL(8,2) NOT NULL CHECK (amount >= 0),
    payment_method VARCHAR(30) NOT NULL,
    period_start   DATE NOT NULL,
    period_end     DATE NOT NULL,
    user_id        INT NOT NULL,
    plan_id        INT NOT NULL,
    CHECK (period_end >= period_start),
    FOREIGN KEY (user_id) REFERENCES Users(user_id),
    FOREIGN KEY (plan_id) REFERENCES SubscriptionPlan(plan_id)
);

CREATE TABLE RecordLabel (
    label_id      INT AUTO_INCREMENT PRIMARY KEY,
    name          VARCHAR(100) NOT NULL,
    founding_year INT
);

CREATE TABLE Artist (
    artist_id  INT AUTO_INCREMENT PRIMARY KEY,
    stage_name VARCHAR(100) NOT NULL,
    biography  TEXT,
    label_id   INT,                 -- NULL for independent artists
    FOREIGN KEY (label_id) REFERENCES RecordLabel(label_id) ON DELETE SET NULL
);

CREATE TABLE Album (
    album_id     INT AUTO_INCREMENT PRIMARY KEY,
    title        VARCHAR(200) NOT NULL,
    release_date DATE
);

CREATE TABLE Song (
    song_id      INT AUTO_INCREMENT PRIMARY KEY,
    title        VARCHAR(200) NOT NULL,
    duration     INT NOT NULL CHECK (duration > 0),  -- seconds
    release_date DATE,
    album_id     INT,               -- NULL for standalone singles
    FOREIGN KEY (album_id) REFERENCES Album(album_id) ON DELETE SET NULL
);

CREATE TABLE Genre (
    genre_id    INT AUTO_INCREMENT PRIMARY KEY,
    name        VARCHAR(50) NOT NULL UNIQUE,
    description TEXT
);

CREATE TABLE Playlist (
    playlist_id   INT AUTO_INCREMENT PRIMARY KEY,
    name          VARCHAR(100) NOT NULL,
    creation_date DATE NOT NULL,
    visibility    VARCHAR(10) NOT NULL DEFAULT 'private'
                  CHECK (visibility IN ('public', 'private')),
    user_id       INT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES Users(user_id) ON DELETE CASCADE
);

CREATE TABLE Podcast (
    podcast_id  INT AUTO_INCREMENT PRIMARY KEY,
    title       VARCHAR(200) NOT NULL,
    description TEXT,
    language    VARCHAR(30)
);

CREATE TABLE Host (
    host_id   INT AUTO_INCREMENT PRIMARY KEY,
    name      VARCHAR(100) NOT NULL,
    biography TEXT
);

-- Weak entity: identified by (podcast_id, episode_no)
CREATE TABLE Episode (
    podcast_id       INT NOT NULL,
    episode_no       INT NOT NULL,
    title            VARCHAR(200) NOT NULL,
    duration         INT CHECK (duration > 0),       -- seconds
    publication_date DATE NOT NULL,
    PRIMARY KEY (podcast_id, episode_no),
    FOREIGN KEY (podcast_id) REFERENCES Podcast(podcast_id) ON DELETE CASCADE
);

CREATE TABLE Venue (
    venue_id     INT AUTO_INCREMENT PRIMARY KEY,
    name         VARCHAR(100) NOT NULL,
    address      VARCHAR(255) NOT NULL,
    capacity     INT NOT NULL CHECK (capacity > 0),
    country_code CHAR(2) NOT NULL,
    FOREIGN KEY (country_code) REFERENCES Country(country_code)
);

CREATE TABLE Concert (
    concert_id   INT AUTO_INCREMENT PRIMARY KEY,
    title        VARCHAR(200) NOT NULL,
    concert_date DATE NOT NULL,
    start_time   TIME NOT NULL,
    venue_id     INT NOT NULL,
    FOREIGN KEY (venue_id) REFERENCES Venue(venue_id)
);

CREATE TABLE Ticket (
    ticket_id      INT AUTO_INCREMENT PRIMARY KEY,
    seat_no        VARCHAR(10) NOT NULL,
    purchase_date  DATE NOT NULL,
    purchase_price DECIMAL(8,2) NOT NULL CHECK (purchase_price >= 0),
    user_id        INT NOT NULL,
    concert_id     INT NOT NULL,
    UNIQUE (concert_id, seat_no),   -- a seat is sold at most once per concert
    FOREIGN KEY (user_id) REFERENCES Users(user_id),
    FOREIGN KEY (concert_id) REFERENCES Concert(concert_id)
);

-- ===================== Many-to-many relationships =====================

CREATE TABLE Performs_On (
    artist_id INT NOT NULL,
    song_id   INT NOT NULL,
    role      VARCHAR(10) NOT NULL CHECK (role IN ('main', 'featured')),
    PRIMARY KEY (artist_id, song_id),
    FOREIGN KEY (artist_id) REFERENCES Artist(artist_id) ON DELETE CASCADE,
    FOREIGN KEY (song_id) REFERENCES Song(song_id) ON DELETE CASCADE
);

CREATE TABLE Contributes_To (
    artist_id INT NOT NULL,
    album_id  INT NOT NULL,
    PRIMARY KEY (artist_id, album_id),
    FOREIGN KEY (artist_id) REFERENCES Artist(artist_id) ON DELETE CASCADE,
    FOREIGN KEY (album_id) REFERENCES Album(album_id) ON DELETE CASCADE
);

CREATE TABLE Song_Genre (
    song_id  INT NOT NULL,
    genre_id INT NOT NULL,
    PRIMARY KEY (song_id, genre_id),
    FOREIGN KEY (song_id) REFERENCES Song(song_id) ON DELETE CASCADE,
    FOREIGN KEY (genre_id) REFERENCES Genre(genre_id) ON DELETE CASCADE
);

CREATE TABLE Listens (
    user_id        INT NOT NULL,
    song_id        INT NOT NULL,
    play_count     INT NOT NULL DEFAULT 1 CHECK (play_count > 0),
    last_listened  DATETIME NOT NULL,
    PRIMARY KEY (user_id, song_id),
    FOREIGN KEY (user_id) REFERENCES Users(user_id) ON DELETE CASCADE,
    FOREIGN KEY (song_id) REFERENCES Song(song_id) ON DELETE CASCADE
);

CREATE TABLE Playlist_Song (
    playlist_id INT NOT NULL,
    song_id     INT NOT NULL,
    position    INT NOT NULL CHECK (position > 0),
    added_date  DATE NOT NULL,
    PRIMARY KEY (playlist_id, song_id),      -- a song appears once per playlist
    UNIQUE (playlist_id, position),          -- each position is unique in a playlist
    FOREIGN KEY (playlist_id) REFERENCES Playlist(playlist_id) ON DELETE CASCADE,
    FOREIGN KEY (song_id) REFERENCES Song(song_id) ON DELETE CASCADE
);

CREATE TABLE Hosts (
    host_id    INT NOT NULL,
    podcast_id INT NOT NULL,
    PRIMARY KEY (host_id, podcast_id),
    FOREIGN KEY (host_id) REFERENCES Host(host_id) ON DELETE CASCADE,
    FOREIGN KEY (podcast_id) REFERENCES Podcast(podcast_id) ON DELETE CASCADE
);

CREATE TABLE Performs_At (
    artist_id  INT NOT NULL,
    concert_id INT NOT NULL,
    PRIMARY KEY (artist_id, concert_id),
    FOREIGN KEY (artist_id) REFERENCES Artist(artist_id) ON DELETE CASCADE,
    FOREIGN KEY (concert_id) REFERENCES Concert(concert_id) ON DELETE CASCADE
);

-- ===================== Sample data =====================

INSERT INTO Country (country_code, name) VALUES
('TR', 'Turkey'),
('US', 'United States'),
('GB', 'United Kingdom'),
('DE', 'Germany'),
('FR', 'France');

INSERT INTO SubscriptionPlan (plan_id, name, monthly_price, max_devices) VALUES
(1, 'Free',    0.00,  1),
(2, 'Premium', 9.99,  3),
(3, 'Family',  14.99, 6),
(4, 'Student', 4.99,  2);

INSERT INTO Users (user_id, name, email, reg_date, country_code, plan_id) VALUES
(1, 'Ayse Demir',    'ayse.demir@example.com',    '2025-01-10', 'TR', 2),
(2, 'Mehmet Kaya',   'mehmet.kaya@example.com',   '2025-02-18', 'TR', 1),
(3, 'John Smith',    'john.smith@example.com',    '2025-03-05', 'US', 3),
(4, 'Emma Brown',    'emma.brown@example.com',    '2025-04-22', 'GB', 2),
(5, 'Lena Mueller',  'lena.mueller@example.com',  '2025-06-01', 'DE', 4),
(6, 'Pierre Dubois', 'pierre.dubois@example.com', '2025-07-14', 'FR', 1),
(7, 'Zeynep Arslan', 'zeynep.arslan@example.com', '2025-09-09', 'TR', 4),
(8, 'Can Yildiz',    'can.yildiz@example.com',    '2025-11-30', 'TR', 2);

INSERT INTO Device (device_id, name, device_type, os, user_id) VALUES
(1,  'iPhone 14',     'phone',   'iOS',      1),
(2,  'Galaxy Tab S8', 'tablet',  'Android',  1),
(3,  'Pixel 8',       'phone',   'Android',  2),
(4,  'MacBook Pro',   'laptop',  'macOS',    3),
(5,  'iPad Air',      'tablet',  'iPadOS',   3),
(6,  'Echo Dot',      'speaker', 'Alexa',    3),
(7,  'ThinkPad X1',   'laptop',  'Windows',  4),
(8,  'Galaxy S23',    'phone',   'Android',  5),
(9,  'Desktop PC',    'desktop', 'Windows',  5),
(10, 'iPhone 13',     'phone',   'iOS',      7),
(11, 'Pixel 7',       'phone',   'Android',  8),
(12, 'Smart TV',      'tv',      'Tizen',    8);

INSERT INTO Payment (payment_id, payment_date, amount, payment_method, period_start, period_end, user_id, plan_id) VALUES
(1, '2026-10-10', 9.99,  'Credit Card', '2026-10-10', '2026-11-09', 1, 2),
(2, '2026-11-10', 9.99,  'Credit Card', '2026-11-10', '2026-12-09', 1, 2),
(3, '2026-11-15', 14.99, 'PayPal',      '2026-11-15', '2026-12-14', 3, 3),
(4, '2026-11-20', 9.99,  'Debit Card',  '2026-11-20', '2026-12-19', 4, 2),
(5, '2026-11-05', 4.99,  'Credit Card', '2026-11-05', '2026-12-04', 5, 4),
(6, '2026-12-05', 4.99,  'Credit Card', '2026-12-05', '2027-01-04', 5, 4),
(7, '2026-11-12', 4.99,  'Debit Card',  '2026-11-12', '2026-12-11', 7, 4),
(8, '2026-11-18', 9.99,  'Credit Card', '2026-11-18', '2026-12-17', 8, 2);

INSERT INTO RecordLabel (label_id, name, founding_year) VALUES
(1, 'Anatolia Records',      1998),
(2, 'Blue Harbor Music',     2005),
(3, 'Nightfall Entertainment', 2012),
(4, 'Echo Valley Records',   1985);

INSERT INTO Artist (artist_id, stage_name, biography, label_id) VALUES
(1, 'Selin Aydin',       'Istanbul-born pop singer-songwriter known for atmospheric ballads.', 1),
(2, 'The Midnight Owls', 'London indie rock band formed in 2016.',                             2),
(3, 'DJ Kaan',           'Electronic producer and festival headliner from Izmir.',             3),
(4, 'Luna Rivera',       'New York singer with a soft, acoustic-leaning sound.',               2),
(5, 'Marcus Hale',       'Folk and jazz guitarist from Nashville.',                            4),
(6, 'Elif Su',           'Independent folk artist writing in Turkish and English.',            NULL),
(7, 'Neon Pulse',        'Berlin synthwave duo.',                                              3),
(8, 'Baran Tekin',       'Rapper and producer from Ankara.',                                   1);

INSERT INTO Album (album_id, title, release_date) VALUES
(1, 'Gece Yolcusu',      '2024-03-15'),
(2, 'City Lights',       '2023-09-01'),
(3, 'Electric Dreams',   '2025-05-20'),
(4, 'Acoustic Mornings', '2022-11-11');

INSERT INTO Song (song_id, title, duration, release_date, album_id) VALUES
(1,  'Gece Yolcusu',      215, '2024-03-15', 1),
(2,  'Yildizlar Altinda', 198, '2024-03-15', 1),
(3,  'Sahil',             241, '2024-03-15', 1),
(4,  'City Lights',       232, '2023-09-01', 2),
(5,  'Midnight Drive',    208, '2023-09-01', 2),
(6,  'Neon Rain',         189, '2023-09-01', 2),
(7,  'Electric Dreams',   255, '2025-05-20', 3),
(8,  'Pulse',             201, '2025-05-20', 3),
(9,  'Digital Love',      223, '2025-05-20', 3),
(10, 'Morning Coffee',    176, '2022-11-11', 4),
(11, 'Quiet River',       194, '2022-11-11', 4),
(12, 'Summer Haze',       212, '2025-07-04', NULL),
(13, 'Kalbimin Sesi',     227, '2025-09-12', NULL),
(14, 'Run Away',          205, '2026-01-16', NULL);

INSERT INTO Genre (genre_id, name, description) VALUES
(1, 'Pop',        'Catchy, mainstream-oriented popular music.'),
(2, 'Rock',       'Guitar-driven music with strong rhythm.'),
(3, 'Electronic', 'Music produced with synthesizers and digital tools.'),
(4, 'Jazz',       'Improvisation-focused genre with swing and blues roots.'),
(5, 'Folk',       'Traditional and acoustic storytelling music.'),
(6, 'Hip-Hop',    'Rhythmic vocal delivery over beats.');

INSERT INTO Performs_On (artist_id, song_id, role) VALUES
(1, 1,  'main'),
(1, 2,  'main'),
(1, 3,  'main'),
(8, 3,  'featured'),
(2, 4,  'main'),
(2, 5,  'main'),
(2, 6,  'main'),
(4, 6,  'featured'),
(7, 7,  'main'),
(3, 7,  'featured'),
(3, 9,  'main'),
(7, 9,  'featured'),
(7, 8,  'main'),
(5, 10, 'main'),
(5, 11, 'main'),
(6, 11, 'featured'),
(4, 12, 'main'),
(6, 13, 'main'),
(8, 14, 'main'),
(1, 14, 'featured');

INSERT INTO Contributes_To (artist_id, album_id) VALUES
(1, 1), (8, 1),
(2, 2), (4, 2),
(7, 3), (3, 3),
(5, 4), (6, 4);

INSERT INTO Song_Genre (song_id, genre_id) VALUES
(1, 1), (2, 1), (2, 5), (3, 1),
(4, 2), (5, 2), (6, 2), (6, 1),
(7, 3), (8, 3), (9, 3), (9, 1),
(10, 5), (10, 4), (11, 5),
(12, 1), (13, 5), (13, 1),
(14, 6), (14, 1);

INSERT INTO Playlist (playlist_id, name, creation_date, visibility, user_id) VALUES
(1, 'Morning Vibes', '2026-02-01', 'public',  1),
(2, 'Workout Mix',   '2026-03-10', 'private', 3),
(3, 'Chill Evening', '2026-04-22', 'public',  4),
(4, 'Road Trip',     '2026-05-15', 'private', 8);

INSERT INTO Playlist_Song (playlist_id, song_id, position, added_date) VALUES
(1, 10, 1, '2026-02-01'),
(1, 11, 2, '2026-02-02'),
(1, 1,  3, '2026-02-10'),
(2, 7,  1, '2026-03-10'),
(2, 8,  2, '2026-03-11'),
(2, 14, 3, '2026-03-20'),
(3, 5,  1, '2026-04-22'),
(3, 4,  2, '2026-04-25'),
(4, 12, 1, '2026-05-15'),
(4, 13, 2, '2026-05-16'),
(4, 2,  3, '2026-05-20');

INSERT INTO Listens (user_id, song_id, play_count, last_listened) VALUES
(1, 1,  42, '2026-12-10 08:15:00'),
(1, 10, 18, '2026-12-12 07:45:00'),
(1, 11, 9,  '2026-12-12 07:50:00'),
(2, 13, 25, '2026-12-11 21:30:00'),
(3, 7,  31, '2026-12-13 18:05:00'),
(3, 14, 12, '2026-12-13 18:20:00'),
(4, 4,  20, '2026-12-09 22:10:00'),
(4, 5,  14, '2026-12-09 22:15:00'),
(5, 9,  7,  '2026-12-08 13:00:00'),
(6, 6,  3,  '2026-11-28 19:40:00'),
(7, 2,  16, '2026-12-14 09:30:00'),
(7, 3,  11, '2026-12-14 09:35:00'),
(8, 12, 22, '2026-12-14 23:10:00'),
(8, 13, 8,  '2026-12-14 23:15:00');

INSERT INTO Podcast (podcast_id, title, description, language) VALUES
(1, 'Tech Talk Turkiye', 'Weekly discussion on technology and startups in Turkey.', 'Turkish'),
(2, 'History Unwrapped',  'Short stories from the most surprising moments in history.', 'English'),
(3, 'Music Minds',        'Interviews with musicians and producers about their craft.', 'English');

INSERT INTO Host (host_id, name, biography) VALUES
(1, 'Burak Celik',   'Software engineer and tech commentator.'),
(2, 'Sarah Collins', 'Historian and former BBC radio producer.'),
(3, 'David Park',    'Music journalist and podcast host.');

INSERT INTO Hosts (host_id, podcast_id) VALUES
(1, 1), (2, 2), (3, 3), (1, 3);

INSERT INTO Episode (podcast_id, episode_no, title, duration, publication_date) VALUES
(1, 1, 'Yapay Zeka ve Gelecek',          2700, '2026-01-10'),
(1, 2, 'Girisim Ekosistemi',             3100, '2026-01-17'),
(1, 3, 'Acik Kaynak Dunyasi',            2900, '2026-01-24'),
(2, 1, 'The Fall of Constantinople',     2400, '2026-02-03'),
(2, 2, 'The Silk Road Revisited',        2650, '2026-02-10'),
(2, 3, 'Ancient Engineering Marvels',    2500, '2026-02-17'),
(3, 1, 'Inside the Studio',              3300, '2026-03-05'),
(3, 2, 'From Bedroom to Stage',          3050, '2026-03-12');

INSERT INTO Venue (venue_id, name, address, capacity, country_code) VALUES
(1, 'Kucukciftlik Park',  'Macka Cd., Sisli, Istanbul',        8000,  'TR'),
(2, 'Madison Hall',       '4 Pennsylvania Plaza, New York',    12000, 'US'),
(3, 'Royal Arena',        '1 Arena Way, London',               15000, 'GB'),
(4, 'Waldbuehne Berlin',  'Glockenturmstrasse 1, Berlin',      20000, 'DE');

INSERT INTO Concert (concert_id, title, concert_date, start_time, venue_id) VALUES
(1, 'Selin Aydin Live in Istanbul',      '2027-02-14', '20:00:00', 1),
(2, 'The Midnight Owls World Tour',      '2027-03-20', '19:30:00', 3),
(3, 'Electric Dreams Festival',          '2027-06-05', '18:00:00', 4),
(4, 'Luna Rivera Acoustic Night',        '2027-01-25', '21:00:00', 2);

INSERT INTO Performs_At (artist_id, concert_id) VALUES
(1, 1), (8, 1),
(2, 2),
(7, 3), (3, 3), (4, 3),
(4, 4), (5, 4);

INSERT INTO Ticket (ticket_id, seat_no, purchase_date, purchase_price, user_id, concert_id) VALUES
(1, 'A-12', '2026-11-20', 75.00,  1, 1),
(2, 'A-13', '2026-11-20', 75.00,  1, 1),
(3, 'B-05', '2026-11-25', 60.00,  2, 1),
(4, 'C-21', '2026-12-01', 95.00,  4, 2),
(5, 'C-22', '2026-12-01', 95.00,  3, 2),
(6, 'F-101','2026-12-03', 120.00, 5, 3),
(7, 'F-102','2026-12-03', 120.00, 7, 3),
(8, 'D-07', '2026-12-08', 85.00,  3, 4);
