-- CS306 Project Phase 2: Konserta (Music, Podcasts, and Concert Management Platform)
-- Group 16 | Target: MySQL 8.0.16 or later (CHECK enforcement)
-- Running this script RESETS the database (drops and recreates it).
SET NAMES utf8mb4;
DROP DATABASE IF EXISTS konserta_db;
CREATE DATABASE konserta_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE konserta_db;
-- ===================== Entities =====================

CREATE TABLE Country (
    country_code CHAR(2) PRIMARY KEY,
    name         VARCHAR(100) NOT NULL UNIQUE
);

CREATE TABLE SubscriptionPlan (
    plan_id       INT PRIMARY KEY,
    name          VARCHAR(50) NOT NULL UNIQUE,
    monthly_price DECIMAL(6,2) NOT NULL CHECK (monthly_price >= 0),
    max_devices   INT NOT NULL CHECK (max_devices > 0)
);

CREATE TABLE Users (
    user_id      INT PRIMARY KEY,
    name         VARCHAR(100) NOT NULL,
    email        VARCHAR(150) NOT NULL UNIQUE,
    reg_date     DATE NOT NULL,
    country_code CHAR(2) NOT NULL,
    plan_id      INT NOT NULL,
    FOREIGN KEY (country_code) REFERENCES Country(country_code),
    FOREIGN KEY (plan_id) REFERENCES SubscriptionPlan(plan_id)
);

CREATE TABLE Device (
    device_id   INT PRIMARY KEY,
    name        VARCHAR(100) NOT NULL,
    device_type VARCHAR(30) NOT NULL,
    os          VARCHAR(30),
    user_id     INT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES Users(user_id) ON DELETE CASCADE
);

CREATE TABLE Payment (
    payment_id     INT PRIMARY KEY,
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
    label_id      INT PRIMARY KEY,
    name          VARCHAR(100) NOT NULL,
    founding_year INT
);

CREATE TABLE Artist (
    artist_id  INT PRIMARY KEY,
    stage_name VARCHAR(100) NOT NULL,
    biography  TEXT,
    label_id   INT,                 -- NULL for independent artists
    FOREIGN KEY (label_id) REFERENCES RecordLabel(label_id) ON DELETE SET NULL
);

CREATE TABLE Album (
    album_id     INT PRIMARY KEY,
    title        VARCHAR(200) NOT NULL,
    release_date DATE
);

CREATE TABLE Song (
    song_id      INT PRIMARY KEY,
    title        VARCHAR(200) NOT NULL,
    duration     INT NOT NULL CHECK (duration > 0),  -- seconds
    release_date DATE,
    album_id     INT,               -- NULL for standalone singles
    FOREIGN KEY (album_id) REFERENCES Album(album_id) ON DELETE SET NULL
);

CREATE TABLE Genre (
    genre_id    INT PRIMARY KEY,
    name        VARCHAR(50) NOT NULL UNIQUE,
    description TEXT
);

CREATE TABLE Playlist (
    playlist_id   INT PRIMARY KEY,
    name          VARCHAR(100) NOT NULL,
    creation_date DATE NOT NULL,
    visibility    VARCHAR(10) NOT NULL DEFAULT 'private'
                  CHECK (visibility IN ('public', 'private')),
    user_id       INT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES Users(user_id) ON DELETE CASCADE
);

CREATE TABLE Podcast (
    podcast_id  INT PRIMARY KEY,
    title       VARCHAR(200) NOT NULL,
    description TEXT,
    language    VARCHAR(30)
);

CREATE TABLE Host (
    host_id   INT PRIMARY KEY,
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
    venue_id     INT PRIMARY KEY,
    name         VARCHAR(100) NOT NULL,
    address      VARCHAR(255) NOT NULL,
    capacity     INT NOT NULL CHECK (capacity > 0),
    country_code CHAR(2) NOT NULL,
    FOREIGN KEY (country_code) REFERENCES Country(country_code)
);

CREATE TABLE Concert (
    concert_id   INT PRIMARY KEY,
    title        VARCHAR(200) NOT NULL,
    concert_date DATE NOT NULL,
    start_time   TIME NOT NULL,
    venue_id     INT NOT NULL,
    FOREIGN KEY (venue_id) REFERENCES Venue(venue_id)
);

CREATE TABLE Ticket (
    ticket_id      INT PRIMARY KEY,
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

-- =====================================================================
-- SAMPLE DATA
-- Each page owner adds the rows for their own tables below.
-- Insert order matters because of foreign keys.
-- =====================================================================

-- ---------- Podcasts section (Member 3) ----------
INSERT INTO Podcast (podcast_id, title, description, language) VALUES
(1, 'Backstage Stories', 'Musicians talk about life on tour and behind the scenes.', 'English'),
(2, 'Sound of Anatolia', 'Weekly conversations about Turkish music and its history.', 'Turkish'),
(3, 'The Producer''s Chair', 'Interviews with record producers about how hits are made.', 'English'),
(4, 'Jazz After Midnight', 'Late-night conversations on jazz history and new releases.', 'English'),
(5, 'Concert Notes', 'This week''s concerts, festival news and live show picks.', 'Turkish'),
(6, 'Indie Radar', 'New independent artists worth your attention.', 'English'),
(7, 'Classical Music 101', 'A beginner-friendly series on classical music.', 'Spanish'),
(8, 'Charts & Numbers', 'Streaming data, charts and the music business.', 'English');

INSERT INTO Host (host_id, name, biography) VALUES
(1, 'Emma Clarke', 'Music journalist and former tour manager.'),
(2, 'Deniz Aydin', 'Radio presenter and music critic.'),
(3, 'Marcus Lee', 'Grammy-nominated record producer.'),
(4, 'Selin Kaya', 'Concert promoter and festival organizer.'),
(5, 'Oliver Grant', 'Jazz pianist and educator.'),
(6, 'Priya Nair', 'Data analyst covering the music industry.');

INSERT INTO Hosts (host_id, podcast_id) VALUES
(1, 1), (2, 2), (3, 3), (1, 3), (5, 4), (4, 5), (2, 5),
(1, 6), (5, 7), (6, 8);

INSERT INTO Episode (podcast_id, episode_no, title, duration, publication_date) VALUES
(1, 1, 'Ten Cities in Twelve Days', 2700, '2026-09-01'),
(1, 2, 'When the Gear Never Arrives', 3120, '2026-09-15'),
(1, 3, 'Opening Acts', 2580, '2026-10-01'),
(2, 1, 'The Story of Arabesque', 3300, '2026-09-05'),
(2, 2, 'Anatolian Rock', 3600, '2026-09-19'),
(3, 1, 'Building a Beat from Scratch', 2940, '2026-08-20'),
(3, 2, 'Mixing vs Mastering', 3180, '2026-09-10'),
(4, 1, 'Blue Note Years', 3900, '2026-07-30'),
(5, 1, 'Autumn Festivals', 1800, '2026-10-05'),
(5, 2, 'Winter Concert Calendar', 2100, '2026-11-02'),
(6, 1, 'Bedroom Pop Rising', 2400, '2026-10-12'),
(7, 1, 'The Baroque Era', 2700, '2026-09-25'),
(8, 1, 'How Streams Turn into Royalties', 2850, '2026-11-10');

-- ---------- Artists & Songs section (Member 2) ----------
-- TODO

-- ---------- Concerts section (Member 4) ----------
-- TODO (Country -> Venue -> Concert -> Ticket; Ticket also needs Users)
