# Movie Night

A self-hosted app for you and your friends to run movie groups together. Build a shared watchlist, suggest films, track what you've seen, leave spoiler-free ratings and short reviews, and roll the vintage cinema projector to pick what to watch next.

## Screenshots

| Watchlist | Movie Details & Blind Ratings |
| :---: | :---: |
| ![Watchlist](docs/screenshots/movies-list.png) | ![Movie Details & Blind Ratings](docs/screenshots/movie-detail.png) |

| Feature Film |
| :---: |
| ![Feature Film](docs/screenshots/picker-lobby.png) |

## Core Features

- **Watchlist & film suggestions:** Search via the TMDB API to auto-populate metadata or suggest a film manually. Filter by watched or unwatched, and search by title, genre, year, or member.
- **Multi-group support:** Host multiple isolated groups (e.g. Friends, Family) on a single server, each with its own watchlist, members, Group Admin permissions, and optional uploaded group logo (with light/dark backing options).
- **Feature Film:** Nominate movies in a live group poll with a vintage 35mm cinema projector, curtains, SMPTE `8 → 2` countdown, and focus-pull reveal — or roll a solo feature with filtered reel counts.
- **Friends-only invites:** Keep groups private with one-time invite links, persisted email delivery status & resend controls, automatic in-app notifications for existing members invited to a new group, and live online status.
- **Notifications:** In-app notification feed with unread badges, optional Web Push alerts (PWA), Android app background polling, and per-user preferences — always blind-rating safe.
- **Member profiles:** Profile pages showing each member's group-scoped activity, watched list, ratings, and reviews.
- **Spoiler-free ratings & quick reviews:** Blind 1–10 ratings (hidden until you rate) plus short reviews of up to 140 characters.
- **Personal watch history:** Mark movies as watched or skipped without affecting anyone else's list.
- **Themes & appearance:** Customize your avatar color, theme (light, dark, or system), preset or custom hex accent color, and page size.
- **Backup & restore:** Export/import a group's movie list (`.json`) or run a full Server Admin database backup and restore from Settings.
- **Email (SMTP):** Optional SMTP relay support for tailored new/existing user invite emails and password reset links.

## Installation

See the **[Installation & Technical Guide](docs/INSTALLATION.md)** for Docker setup, first-run configuration, backup & restore, running tests, and deployment notes.

For the companion Android app, see **[android/README.md](android/README.md)**.

## Tech Stack

- **Backend:** FastAPI, SQLModel, PostgreSQL, Alembic, Pillow
- **Frontend:** Vue 3, TypeScript, Pinia, Tailwind CSS
- **Deployment:** Docker Compose
