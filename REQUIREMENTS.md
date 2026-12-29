# The Fellowship of the Reel
## Project Requirements and Technical Specification

**Document version:** 2.2
**Last updated:** 29 December 2026
**Status:** Stage 4 complete, ready for Stage 5

---

## Version History

| Version | Date | Changes |
|---|---|---|
| 2.2 | 29/12/2026 | Stage 4 complete: Review endpoints implemented with character limits (140 chars), duplicate prevention, and all CRUD operations; ready for Stage 5 movie night features |
| 2.1 | 29/12/2026 | Stage 4 completed: Implemented complete Invite Management with expiration handling, user creation from invites, list filtering, and email notification placeholders |
| 2.0 | 29/12/2026 | Initial implementation complete: Docker Compose deployment configured (PostgreSQL, FastAPI backend, Vue 3 frontend, Nginx), database models created for all entities, admin initialization script added to backend |
| 1.0 | 29/12/2026 | Initial requirements specification |

---

**Project type:** Self-hosted private movie club application  
**Platforms:** Web and mobile (Progressive Web App)  
**Development approach:** Incremental development using an AI coding agent  
**Deployment:** Docker Compose

---

# 1. Project Overview

The Fellowship of the Reel is a private, shared movie club application where invited members can maintain movie watchlists, track their viewing activity, rate and review movies.

The application should be lightweight, responsive, easy to use and straightforward to maintain.

It should be accessible through desktop and mobile browsers, with the ability to install it on mobile devices as a Progressive Web App (PWA).

The application will be self-hosted. There should be no ongoing subscription costs for hosting or software, although external services such as TMDB may have their own terms and requirements.

The application will initially be developed and tested on a local Debian desktop before being deployed to a Linux server running Docker.

# 2. Proposed Technology Stack

The following technologies are the proposed foundation:

| Component | Technology |
|---|---|
| Backend | Python with FastAPI |
| Frontend | Vue 3 with Vite |
| Frontend language | TypeScript |
| Database | PostgreSQL |
| Database ORM | SQLAlchemy |
| Database migrations | Alembic |
| Styling | Tailwind CSS |
| API communication | REST API |
| Deployment | Docker Compose |
| Production frontend server | Nginx or equivalent lightweight web server |
| Movie metadata | TMDB API |

The architecture should remain lightweight and avoid unnecessary dependencies or services.

If a different technology or library is recommended during development, explain the advantages and disadvantages before making significant architectural changes.

# 3. User Accounts and Authentication

The application must be invite-only.

Requirements:

- Public registration must not be available.
- An administrator must be able to create and send invitations to new members.
- Invitations should contain a unique registration link or token.
- Invitations should expire after a configurable period.
- Invitations should only be usable once.
- Members should be able to create their own account using a valid invitation.
- Members must be able to log in and log out securely.
- Passwords must be stored using secure password hashing.
- Members should be able to change their passwords.
- The application should support password recovery through a suitable mechanism.

### Account roles

At minimum, support two account roles:

**Administrator**
- Manage member accounts.
- Invite new members.
- Disable or remove members.
- Create and manage movie lists.
- Manage application-wide settings where appropriate.

**Member**
- View accessible movie lists.
- Add movies.
- Track their own viewing activity.
- Rate and review movies.
- Skip movies.

The application must enforce permissions on the backend, not just hide unavailable features in the frontend.

# 4. Movie Lists

The application should support multiple shared movie lists.

Examples:
- Main Watchlist
- Horror Movies
- Christmas Movies
- Movie Night Selections
- Classics

Requirements:

- Administrators can create, rename and delete lists.
- Members can view lists they have permission to access.
- Members can add movies to lists.
- Members should be able to see who originally added each movie.
- Movies should be removable from lists by authorised users.
- Avoid duplicate movie entries within the same list.
- A movie may appear in more than one list.
- Each list should have a clear indication of its contents and activity.

A default main club watchlist should be available.

# 5. Movie Management and Metadata

Members should be able to search for and add movies using movie metadata retrieved automatically from TMDB.

### Adding movies

- Provide a movie search interface.
- Search TMDB for matching movies.
- Display search results with poster artwork, movie title and release year.
- Allow members to select the correct movie.
- Automatically populate available metadata when a movie is added.

### Movie information

Store and display relevant information including:

- Movie title.
- Release year.
- Poster artwork.
- Backdrop artwork where available.
- Plot overview or synopsis.
- Director where available.
- Runtime.
- Genres.
- TMDB rating.
- IMDb rating where legitimately obtainable.
- IMDb identifier and direct IMDb page link.
- TMDB identifier and direct TMDB page link.

TMDB should be the primary source of movie metadata.

Relevant metadata should be stored locally in PostgreSQL rather than requiring a live TMDB request every time a movie is displayed.

The application should handle missing metadata, unavailable artwork and external API failures gracefully.

Do not assume unrestricted access to IMDb's data or API. Investigate legitimate ways of retrieving IMDb ratings and clearly distinguish unavailable ratings from actual zero ratings.

TMDB API keys must be stored securely and never exposed unnecessarily through the frontend.

# 6. Individual Member Viewing Activity

Each member must be able to independently track their activity for every movie.

The following information must be associated with the individual member, not stored as a single shared movie status.

### Watched status

- Members can mark a movie as watched.
- Members can change their watched status if necessary.
- Members can see which other members have watched a movie.
- The application should display each member's watched status clearly.

### Ratings

- Members can rate movies on a scale of 1–10.
- Ratings must be associated with the member who submitted them.
- Members can change their own ratings.
- The number of submitted member ratings should be displayed.

### Reviews

- Members can write a short one-line review or personal take (optional).
- Reviews must have a maximum length of eg 140 characters.
- Members can edit their own reviews.
- Reviews should be associated with the member's rating.
- Reviews should be visible according to the blind-rating rules below.

### Skipping movies

- Members can mark a movie as skipped if they do not want to watch it.
- Skipping must be independent of other members' activity.
- Members should be able to change their skip status.
- A skipped movie should remain visible in the shared list.
- Skipping a movie must not count as watching or rating it.

The interface should make watched, unwatched and skipped states easy to distinguish.

# 7. Blind Ratings and Reviews

This is an important feature of the application.

Members must not be influenced by other members' ratings before submitting their own.

Requirements:

- Members can always see their own rating and review.
- Members cannot see other members' ratings or reviews for a movie until they have submitted their own rating for that movie.
- Once a member submits their rating, the other members' ratings and reviews for that movie become visible to them.
- The member should then be able to see individual ratings, reviews and the club average.
- Members who have not yet rated a movie must not be able to retrieve other members' ratings through the API.

Blind-rating restrictions must be enforced by the backend API, not simply by hiding information in the frontend.

The application should clearly communicate when ratings are hidden and what the member needs to do to reveal them.

# 8. Shared Activity and Visibility

All members should be able to see relevant activity across the shared movie lists.

For each movie, members should be able to identify:

- Who added the movie.
- Who has watched it.
- Who has not watched it.
- Who has skipped it.
- Who has submitted a rating, subject to blind-rating rules.
- Who has submitted a review, subject to blind-rating rules.

Member activity should be presented clearly without making the interface unnecessarily cluttered.

# 9. Random Movie Picker

Include a random movie picker for movie nights.

The feature should provide a visual spinning wheel containing eligible movies from a selected list.

Requirements:

- Allow members to select which movie list to use.
- Provide a button to spin the wheel.
- Randomly select one movie from the eligible entries.
- Display the selected movie clearly when the wheel stops.
- Show the movie poster, title and relevant details.
- Allow members to view the selected movie's details.
- Provide an option to spin again.

The picker should be visually engaging but lightweight.

Consider allowing watched or skipped movies to be excluded from the selection.

# 10. Notifications

The application should support notifications for relevant movie club activity.

Initial notification categories:

- New movies added to a list.
- New member ratings.
- New member reviews.

### Notification preferences

Each member must be able to configure their own notification preferences independently.

Members should be able to enable or disable each notification category separately.

Notification preferences must not affect other members.

The notification system should be designed so additional categories and delivery methods can be introduced later.

Potential future notification methods include:

- In-app notifications.
- Browser push notifications.
- Email notifications.

These methods do not all need to be implemented in the initial version.

# 11. User Interface and Experience

The application should have a modern, clean and intuitive interface.

Requirements:

- Responsive desktop and mobile layouts.
- Easy navigation between movie lists.
- Clear movie cards with poster artwork.
- Search and filtering functionality.
- Clear watched, unwatched and skipped indicators.
- Easy access to member activity.
- Simple movie detail views.
- Accessible forms and controls.
- Consistent styling throughout the application.

The interface should prioritise usability over unnecessary visual effects.

### Progressive Web App

The application should be designed as a Progressive Web App.

Requirements:

- Installable on supported mobile devices.
- Appropriate application icons and manifest.
- Mobile-friendly layouts.
- Suitable offline fallback experience where practical.

Full offline movie management is not required initially.

# 12. Security and Data Protection

Security must be considered throughout development.

Requirements:

- Secure password hashing.
- Proper authentication and authorisation.
- Role-based access control.
- Backend enforcement of permissions.
- Secure handling of API keys and secrets.
- No credentials hardcoded into source code.
- Protection against common web application vulnerabilities.
- Appropriate input validation.
- Protection against unauthorised access to member information.
- Blind-rating restrictions enforced server-side.
- Secure session or token handling.

Only authenticated members should be able to access private club information.

# 13. Database and Data Management

PostgreSQL should be used from the beginning, including local development.

Requirements:

- Use SQLAlchemy for database interaction.
- Use Alembic for database migrations.
- Keep database models organised and maintainable.
- Ensure member-specific activity is modelled independently.
- Maintain appropriate relationships between users, lists, movies and member activity.
- Prevent duplicate movie entries within individual lists.
- Ensure database changes can be migrated safely.

Database structure should accommodate future features without unnecessary complexity.

# 14. Docker and Deployment Requirements

The finished application must be self-hosted and deployed entirely using Docker.

Docker Compose should manage the application and its dependencies.

### Production containers

The production deployment should include separate containers for:

1. Backend: FastAPI application.
2. Frontend: Vue 3 application, built for production and served using Nginx or an equivalent lightweight web server.
3. Database: PostgreSQL.

Additional services should only be introduced when genuinely required.

### Development and production environments

- Use Docker Compose for local development as well as production deployment.
- Provide separate development and production configurations where appropriate.
- Ensure the application can be built and started using straightforward Docker Compose commands.
- Do not require Python, Node.js or PostgreSQL to be installed directly on the production host.
- All application dependencies must be contained within their respective containers.

### Persistent storage and data protection

- PostgreSQL data must be stored in a persistent Docker volume.
- Application data must survive container restarts, image updates and container recreation.
- Configuration and secrets must be supplied through environment variables or environment files.
- Provide an example environment file without real credentials.
- Include instructions for backing up and restoring the PostgreSQL database.

### Deployment requirements

The finished project must include:

- Dockerfiles for the backend and frontend.
- A production-ready Docker Compose configuration.
- A documented environment configuration.
- Health checks for relevant services.
- Restart policies for production containers.
- Instructions for updating the application without losing database data.
- Instructions for deploying the application to a Linux server running Docker.
- Instructions for database backup and restoration.
- Clear instructions for rebuilding and restarting containers after application updates.

### Portability

Design the application so it can be moved from my local Debian development machine to another Linux server without changing application code.

The eventual deployment target will be my self-hosted homelab.

Keep the deployment lightweight. Avoid Kubernetes or other unnecessary orchestration systems.

All development should take the eventual Docker production deployment into account from the beginning.

# 15. Testing and Quality Assurance

The application should be tested throughout development.

Requirements:

- Automated backend tests.
- Frontend tests for important functionality.
- API tests.
- Authentication and authorisation tests.
- Blind-rating permission tests.
- Database integrity tests.
- Tests for movie metadata retrieval.
- Tests for individual member activity.
- Tests for notification preferences.

The application should be verified using realistic member accounts and sample movies before production deployment.

# 16. Development Approach and Project Management

Development should be incremental.

Do not attempt to implement the entire application in one large operation.

Work through logical development milestones, ensuring each stage works before moving to the next.

Suggested development stages:

**Stage 1 – Foundation**
- Project structure.
- FastAPI backend.
- Vue frontend.
- PostgreSQL database.
- Docker Compose development environment.
- Basic application startup.

**Stage 2 – Authentication**
- Member registration through invitations.
- Login and logout.
- Administrator account.
- Member management.
- Permissions.

**Stage 3 – Movie management**
- TMDB integration.
- Movie search.
- Add movies.
- Movie lists.
- Movie details and artwork.

**Stage 4 – Member activity**
- Watched status.
- Individual ratings.
- Reviews.
- Skipped status.
- Shared activity display.
- Blind-rating logic.

**Stage 5 – Movie night**
- Random movie picker.
- Spinning wheel interface.
- Selection rules.

**Stage 6 – Notifications**
- In-app notifications.
- Individual notification preferences.
- Additional delivery methods where appropriate.

**Stage 7 – Finalisation**
- PWA support.
- Responsive design refinement.
- Security review.
- Automated testing.
- Production Docker configuration.
- Backup and restore documentation.
- Deployment to the homelab.

The development order may be adjusted where there is a good technical reason.

# 17. Working with the AI Coding Agent

I am relatively new to software development and want to understand the application as it is built.

Please follow these guidelines:

- Explain technical decisions in plain English.
- Explain why particular technologies or approaches are preferred over alternatives.
- Do not assume I understand programming terminology.
- Make sensible implementation decisions independently within the agreed architecture.
- Do not ask for approval on every minor implementation detail.
- Ask me when a decision genuinely affects functionality, security, architecture or user experience.
- Work incrementally and test changes.
- Modify project files directly rather than simply providing large blocks of code for me to copy.
- Avoid enormous single responses that exceed model output limits.
- Keep documentation up to date.
- Maintain a development roadmap and track completed and outstanding work.
- Do not discard or overwrite existing work without a good reason.

I want the AI coding agent to act as both a development assistant and a tutor.

# 18. Current Instruction

**This document describes the complete intended scope of The Fellowship of the Reel. It is a product and technical requirements specification, not an instruction to implement everything immediately.**

Use it as the long-term reference for the project.

Do not modify files, install dependencies or start implementation simply because this document has been supplied.

For now, review the requirements, identify any conflicts or missing architectural decisions, and explain how you propose to approach the project.

Wait for my explicit approval before beginning development.
