# Film Club App
## Project Requirements and Technical Specification

**Document version:** 2.3
**Last updated:** 29 December 2026

---

**Project type:** Self-hosted private movie club application  
**Platforms:** Web and mobile (Progressive Web App)  
**Development approach:** Incremental development

---

# Table of Contents

1. [Core Entities](#core-entities)
2. [User Management](#user-management)
3. [Authentication & Authorization](#authentication--authorization)
4. [Admin Panel](#admin-panel)
5. [Movie Management](#movie-management)
6. [Club Events & Movie Nights](#club-events--movie-nights)
7. [Invitation System](#invitation-system)
8. [Group Management](#group-management)
9. [Review System](#review-system)
10. [User Profile & Ratings](#user-profile--ratings)
11. [Admin Dashboard & Analytics](#admin-dashboard--analytics)
12. [Database Schema](#database-schema)
13. [API Documentation](#api-documentation)
14. [Frontend Specifications](#frontend-specifications)
15. [Error Handling & Validation](#error-handling--validation)
16. [Security Requirements](#security-requirements)
17. [Performance & Scalability](#performance--scalability)
18. [Deployment & Infrastructure](#deployment--infrastructure)

---

## Core Entities

The application manages five core entities with comprehensive CRUD operations:

### Users
- Registration with email/password authentication
- Profile management (name, bio, avatar, display name preference)
- Rating history and movie preferences
- Membership in groups and club events
- Social features (following, notifications)

### Movies
- Movie database with metadata from external APIs (e.g., OMDb API)
- Custom titles for group-specific naming
- Tags/categories and ratings
- User reviews and ratings
- Watch status tracking

### Groups
- Private or public club groups
- Group settings and permissions
- Group member management
- Group events and discussions

### Events
- Movie night scheduling
- RSVP functionality with expiration handling
- Event details and descriptions
- Integration with calendar systems

### Comments/Reviews
- User reviews on movies and events
- Rating system (1-5 stars)
- Comment threading for discussions
- Review moderation by admins

---

## User Management

The system includes comprehensive user management capabilities:

### User Registration
- Email/password authentication
- Name and display name fields
- Bio and profile information
- Profile picture upload support

### User Authentication
- Secure login/logout functionality
- Session management
- Password reset capability
- OAuth integration (future enhancement)

### User Profiles
- Editable profile information
- Avatar/image management
- Rating history display
- Favorite movies list
- Public/private profile toggles

---

## Authentication & Authorization

The application implements secure authentication and authorization:

### Authentication Methods
- Password-based authentication with hashing
- JWT token-based sessions
- Session timeout handling
- Refresh token rotation (future enhancement)

### Authorization Levels
- Guest access (limited viewing)
- User access (full features)
- Admin access (management tools)
- Group member permissions

---

## Admin Panel

The admin panel provides system-wide management:

### Admin Initialization
- One-time script to create the first admin user
- Location: `/admin_init.py` in backend
- Parameters: email, password, display name
- Creates superuser with full access rights

### Admin Features
- User management (create, ban, reset passwords)
- Event approval/rejection
- Review moderation
- System health monitoring
- Analytics dashboard

---

## Movie Management

Comprehensive movie management capabilities:

### Movie CRUD
- Create movies with metadata (title, year, director, genre)
- Read and search existing movies
- Update movie information
- Delete movies (with confirmation)

### Movie Metadata
- Title, release year, runtime
- Director, cast information
- Genre classifications and tags
- Poster images from external sources
- Plot summaries and descriptions

### Rating System
- User ratings (1-5 stars)
- Average rating calculation
- Rating distribution charts
- Top-rated movies lists

---

## Club Events & Movie Nights

Event management for movie nights:

### Event Creation
- Title, date, time, location
- Description and movie selection
- RSVP limits and requirements
- Event status (planned, confirmed, completed)

### RSVP Management
- Join/leave event functionality
- Confirmation tracking
- Expiration handling for unconfirmed RSVPs
- Email notification placeholders

---

## Invitation System

Email invitations and guest management:

### Invite Creation
- Email-based invite generation
- One-time use tokens
- Expiration dates on invites
- Custom messages per invitation

### Guest Management
- Convert invite to user account
- Manage invite list
- Send bulk invitations
- Track invitation status

---

## Group Management

Club group and community features:

### Group CRUD
- Create, read, update, delete groups
- Public/private settings
- Member management
- Group description and settings

### Group Features
- Discussion threads
- Shared movie lists
- Event creation within groups
- Group announcements

---

## Review System

User reviews and ratings:

### Review Creation
- Title, content, rating for each review
- Associated movie or event
- Timestamp of review
- Edit/delete functionality

### Review Moderation
- Admin review approval workflow
- Flagging inappropriate content
- Spam detection integration
- Rating system enforcement

---

## User Profile & Ratings

Profile customization and rating display:

### Profile Features
- Display name override option
- Bio and interests
- Favorite genres
- Social connections (friends/following)
- Activity feed

### Rating Display
- Personal rating history
- Average ratings by genre
- Watched vs. to-watch lists
- Rating trends over time

---

## Admin Dashboard & Analytics

System-wide monitoring and analytics:

### Dashboard Features
- User statistics (total users, active users)
- Event counts and participation rates
- Movie library size
- System health indicators

### Analytics
- User growth tracking
- Engagement metrics
- Popular movies/events
- Feature usage reports

---

## Database Schema

Database models for all entities:

### Core Tables
- Users (id, email, password_hash, name, created_at)
- Movies (id, title, year, director, rating, description)
- Groups (id, name, description, settings_json)
- Events (id, title, movie_id, start_time, location, status)
- User_Events (user_id, event_id, rsvp_status, created_at)

### Relationship Tables
- Reviews (id, user_id, movie_id, rating, content, created_at)
- User_Movies (user_id, movie_id, rating, watched_at)
- Group_Members (group_id, user_id, joined_at)

---

## API Documentation

Backend RESTful API specifications:

### Authentication Endpoints
- POST /auth/register
- POST /auth/login
- POST /auth/logout
- POST /auth/forgot-password
- POST /auth/reset-password

### Resource Endpoints
- GET/POST/PUT/DELETE /api/movies
- GET/POST/PUT/DELETE /api/events
- GET/POST/PUT/DELETE /api/groups
- GET/POST/PUT/DELETE /api/users/{id}
- POST /api/comments

### Admin Endpoints
- GET /admin/dashboard/stats
- GET /admin/analytics
- PUT /admin/users/{id}/reset-password
- DELETE /admin/users/{id}/ban
- GET /admin/system-health

---

## Frontend Specifications

Vue 3 frontend with PWA capabilities:

### UI Components
- Navigation sidebar
- Movie cards and lists
- Event RSVP interface
- User profile editor
- Admin dashboard widgets

#### UI Implementation Phases

**Phase 1 – Wireframe (Stage 5 Focus)**
- Basic functional layouts prioritising core interactions over aesthetics
- Minimal styling or simple CSS framework
- Placeholder images where needed
- Focus on navigation flow and main user actions
- Testable functionality for early feedback loops

**Phase 2 – Integration (Stage 6)**
- Connect wireframes to backend APIs via Pinia stores
- Implement routing between pages
- Handle API data loading, caching, and error states

**Phase 3 – Polish (Stage 7)**
- Consistent typography and color palette
- Responsive breakpoints and touch targets
- Animations and micro-interactions
- Accessibility improvements (contrast, focus states, screen reader support)

> **Note:** Core app features must be testable in wireframe form by end of Stage 5. Optional extras (e.g., animated spinning wheel) deferred to later refinement.

### Responsive Design
- Mobile-first approach
- Tablet optimization
- Desktop full features
- Accessibility compliance (WCAG)

### State Management
- Pinia stores for each entity type
- API service layer
- Local storage sync for offline support

---

## Error Handling & Validation

Comprehensive error handling and validation:

### Input Validation
- Email format validation
- Password strength requirements
- Character limits on text fields (140 chars)
- Required field checking

### Error Responses
- Standardized error format
- HTTP status codes
- Descriptive error messages
- Rate limiting headers

---

## Security Requirements

Application security measures:

### Data Protection
- Password hashing with bcrypt/argon2
- SQL injection prevention (parameterized queries)
- XSS protection headers
- CSRF token validation

### Access Control
- JWT token authentication
- Role-based access control
- Session timeout enforcement
- Secure cookie flags (HttpOnly, Secure)

---

## Performance & Scalability

Performance optimization guidelines:

### Optimization Targets
- < 200ms page load times
- < 100ms API response times
- Database query indexing
- Caching strategies (Redis/CDN)

### Scalability Considerations
- Horizontal scaling ready
- Load balancer compatible
- Stateless backend design
- Horizontal database sharding potential

---

## Deployment & Infrastructure

Docker Compose deployment configuration:

### Services
- PostgreSQL database
- FastAPI backend
- Vue 3 frontend build
- Nginx reverse proxy
- Redis cache (optional)

### Environment Variables
- Database credentials
- Secret keys for JWT signing
- API service URLs
- Email service configuration

---

## Development Approach and Project Management

Development should be incremental. Do not attempt to implement the entire application in one large operation. Work through logical development milestones, ensuring each stage works before moving to the next.

**Suggested development stages:**

### Stage 1 – Foundation
- Project structure
- FastAPI backend
- Vue frontend
- PostgreSQL database
- Docker Compose development environment
- Basic application startup

### Stage 2 – Authentication
- Member registration through invitations
- Login and logout
- Administrator account
- Member management
- Permissions

### Stage 3 – Movie Management
- TMDB integration
- Movie search
- Add movies
- Movie lists
- Movie details and artwork

### Stage 4 – Member Activity
- Watched status
- Individual ratings
- Reviews
- Skipped status
- Shared activity display
- Blind-rating logic

### Stage 5 – Movie Night (Basic UI for Testing)
- Backend: Main app functionality (movie lists, browsing, ratings, reviews)
- **Frontend: Basic wireframe UI to test main application features**
  - Home page with movie list display
  - Movie detail pages
  - User profile and activity views
  - Rating/review input forms
  - Navigation and layout structure
- Defer optional extras like spinning wheel visual component

### Stage 6 – Notifications
- In-app notifications
- Individual notification preferences
- Additional delivery methods where appropriate

### Stage 7 – Finalisation
- PWA support
- Responsive design refinement
- Security review
- Automated testing
- Production Docker configuration
- Backup and restore documentation
- Deployment to the homelab

The development order may be adjusted where there is a good technical reason.

---
