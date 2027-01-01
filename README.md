# Movie Night

A self-hosted app for you and your friends to run a movie club together. Build a shared watchlist, track what you've seen, leave spoiler-free ratings and short reviews, and spin the wheel to pick what to watch next.

## Screenshots

| Shared Movie List | Movie Details & Blind Ratings |
| :---: | :---: |
| ![Shared Movie List](docs/screenshots/movies-list.png) | ![Movie Details & Blind Ratings](docs/screenshots/movie-detail.png) |

| Feature Film |
| :---: |
| ![Feature Film](docs/screenshots/picker-lobby.png) |

## Core Features

- **Shared watchlist:** Search movies via the TMDB API to auto-populate metadata, or add them manually. Filter by watched or unwatched, and search by title, genre, year, or member.
- **Feature Film:** Nominate movies in a live group poll and auto-spin the wheel when everyone is ready, or do a solo spin.
- **Friends-only:** Keep your club private with one-time invite links, simple member controls, and live online status in the sidebar.
- **Notifications:** In-app notification feed with unread badges, optional Web Push alerts (PWA), and per-user preferences — always blind-rating safe.
- **Member profiles:** Profile pages showing each member's activity, watched list, ratings, and reviews.
- **Spoiler-free ratings & quick reviews:** Blind 1–10 ratings (hidden until you rate) plus short reviews of up to 140 characters.
- **Personal watch history:** Mark movies as watched or skipped without affecting anyone else's list.
- **Themes & appearance:** Customize your avatar color, theme (light, dark, or system), and accent color.
- **Backup & restore:** Export your movie list or run a full admin backup and restore from Settings.
- **Custom branding & email:** Optional custom app branding and SMTP support for invite and password reset emails (using your own mail relay).

## Installation

See the **[Installation & Technical Guide](docs/INSTALLATION.md)** for Docker setup, first-run configuration, backup & restore, running tests, and deployment notes.

## Tech Stack

- **Backend:** FastAPI, SQLModel, PostgreSQL, Alembic
- **Frontend:** Vue 3, TypeScript, Pinia, Tailwind CSS
- **Deployment:** Docker Compose
