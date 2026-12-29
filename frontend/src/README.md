# Film Club App Frontend

## Project Structure

```
src/
├── components/          # Reusable Vue components
│   ├── ReviewComponent.vue      # Display user reviews
│   └── SkipLogComponent.vue     # Display skip log entries
├── views/               # Page-level view components
│   ├── HomeView.vue                  # Landing page with stats and actions
│   ├── MoviesView.vue                # Movie listing grid
│   ├── MovieDetailView.vue           # Single movie details
│   ├── ActivityOverview.vue          # Unified activity dashboard
│   └── UserProfileView.vue           # Individual user profile
├── App.vue              # Main app with router integration
├── router/              # Vue Router configuration
│   └── index.ts         # Route definitions and navigation
└── services/            # API service layer
    └── api.js           # HTTP client functions (will integrate with Pinia)
```

## Features Implemented (Stage 4)

### User Activity Overview
- `/activity` - Unified view of all user activity logs
- Shows ratings, reviews, and skips in chronological order
- Can filter by action type or time range

### User Profile
- `/activity/profile/:userId` - Individual user profile page
- Displays user's complete activity history
- Includes skip logs with timestamps

### Movie Actions
- View existing ratings with watched status
- Add/delete ratings
- Submit and view reviews
- Record movie skips

## Routes

| Path | Component | Description |
|------|-----------|-------------|
| `/` | HomeView | Landing page |
| `/movies` | MoviesView | Movie listing |
| `/movies/:id` | MovieDetailView | Movie details with actions |
| `/activity` | ActivityOverview | Unified activity view |
| `/activity/profile/:userId` | UserProfileView | User profile page |

## API Integration

The `src/services/api.js` module provides functions to interact with the backend:

- `fetchMovies()` - Get all available movies
- `fetchMovie(id)` - Get a single movie
- `addRating(movieId, userId, score, watched)` - Add rating
- `getRating(movieId, userId)` - Get user's rating for a movie
- `deleteRating(movieId, userId)` - Remove rating
- `addReview(movieId, userId, content)` - Submit review
- `getReview(movieId, userId)` - Get user's review
- `deleteReview(movieId, userId)` - Remove review
- `getMovieRatings(movieId, limit)` - Get top ratings for a movie
- `getMovieReviews(movieId, limit)` - Get reviews for a movie
- `addSkipLog(userId, movieId)` - Log a skip
- `getUserActivity(userId, limit)` - Get user's activity logs
- `getUserSkips(userId)` - Get all skips by a user

## Notes

- Currently uses mocked data for development
- Auth headers integration planned for later
- Pinia stores can be added for state management if needed
- Backend routes are preserved as-is (Stage 1-4 features complete)
