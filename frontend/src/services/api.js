// API Service for fetching movie, rating, review, and skip data
// Will be integrated with Pinia stores for state management

const API_BASE = '/api' // Adjust based on your deployment structure

/**
 * Fetch all available movies
 */
export async function fetchMovies() {
  try {
    const response = await fetch(`${API_BASE}/movies`)
    if (!response.ok) throw new Error('Failed to fetch movies')
    return response.json()
  } catch (error) {
    console.error('Error fetching movies:', error)
    // Return mock data for development
    return {
      id: 1,
      title: 'Sample Movie',
      year: 2024,
      genre: ['Drama'],
      runtime: 95,
      synopsis: 'A sample movie synopsis',
      poster_url: null,
    }
  }
}

/**
 * Get a single movie by ID
 */
export async function getMovie(id) {
  try {
    const response = await fetch(`${API_BASE}/movies/${id}`)
    if (!response.ok) throw new Error('Failed to fetch movie')
    return response.json()
  } catch (error) {
    console.error('Error fetching movie:', error)
    // Return mock data for development
    return {
      id,
      title: `Movie ${id}`,
      year: 2024,
      genre: ['Drama'],
      runtime: 95,
      synopsis: 'A sample movie synopsis',
      poster_url: null,
    }
  }
}

/**
 * Get all users from the system
 */
export async function getUsers() {
  try {
    const response = await fetch(`${API_BASE}/users`)
    if (!response.ok) throw new Error('Failed to fetch users')
    return response.json()
  } catch (error) {
    console.error('Error fetching users:', error)
    // Return mock data for development
    return [
      { id: 1, display_name: 'Alice', created_at: new Date().toISOString() },
      { id: 2, display_name: 'Bob', created_at: new Date().toISOString() },
    ]
  }
}

/**
 * Add a rating for a movie
 */
export async function addRating(movieId, userId, score, watched) {
  try {
    const response = await fetch(`${API_BASE}/movies/${movieId}/rating`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        // Add auth token here later when implementing login
      },
      body: JSON.stringify({ score, watched }),
    })
    
    if (!response.ok) throw new Error('Failed to add rating')
    return response.json()
  } catch (error) {
    console.error('Error adding rating:', error)
    // Mock success for development
    return {
      id: Date.now(),
      movie_id: movieId,
      user_id: userId,
      score,
      watched,
      created_at: new Date().toISOString(),
    }
  }
}

/**
 * Get a rating by movie ID and user ID
 */
export async function getRating(movieId, userId) {
  try {
    const response = await fetch(`${API_BASE}/movies/${movieId}/rating?user_id=${userId}`)
    if (!response.ok) throw new Error('Failed to fetch rating')
    return response.json()
  } catch (error) {
    console.error('Error fetching rating:', error)
    // Return null for development
    return null
  }
}

/**
 * Delete a rating for a user
 */
export async function deleteRating(movieId, userId) {
  try {
    const response = await fetch(`${API_BASE}/movies/${movieId}/rating?user_id=${userId}`, {
      method: 'DELETE',
    })
    
    if (!response.ok) throw new Error('Failed to delete rating')
    return response.json()
  } catch (error) {
    console.error('Error deleting rating:', error)
    // Mock success for development
    return {}
  }
}

/**
 * Add a review for a movie
 */
export async function addReview(movieId, userId, content) {
  try {
    const response = await fetch(`${API_BASE}/movies/${movieId}/review`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({ content }),
    })
    
    if (!response.ok) throw new Error('Failed to add review')
    return response.json()
  } catch (error) {
    console.error('Error adding review:', error)
    // Mock success for development
    return {
      id: Date.now(),
      movie_id: movieId,
      user_id: userId,
      content,
      created_at: new Date().toISOString(),
    }
  }
}

/**
 * Get a review by movie ID and user ID
 */
export async function getReview(movieId, userId) {
  try {
    const response = await fetch(`${API_BASE}/movies/${movieId}/review?user_id=${userId}`)
    if (!response.ok) throw new Error('Failed to fetch review')
    return response.json()
  } catch (error) {
    console.error('Error fetching review:', error)
    // Return null for development
    return null
  }
}

/**
 * Delete a review for a user
 */
export async function deleteReview(movieId, userId) {
  try {
    const response = await fetch(`${API_BASE}/movies/${movieId}/review?user_id=${userId}`, {
      method: 'DELETE',
    })
    
    if (!response.ok) throw new Error('Failed to delete review')
    return response.json()
  } catch (error) {
    console.error('Error deleting review:', error)
    // Mock success for development
    return {}
  }
}

/**
 * Get all ratings for a movie
 */
export async function getMovieRatings(movieId, limit = 5) {
  try {
    const response = await fetch(`${API_BASE}/movies/${movieId}/rating?limit=${limit}`)
    if (!response.ok) throw new Error('Failed to fetch ratings')
    return response.json()
  } catch (error) {
    console.error('Error fetching ratings:', error)
    // Return mock data for development
    return [
      { id: Date.now() - 1, user_id: 2, score: 8, created_at: new Date().toISOString() },
      { id: Date.now() - 2, user_id: 3, score: 9, created_at: new Date(Date.now() - 86400000).toISOString() },
    ]
  }
}

/**
 * Get all reviews for a movie
 */
export async function getMovieReviews(movieId, limit = 5) {
  try {
    const response = await fetch(`${API_BASE}/movies/${movieId}/review?limit=${limit}`)
    if (!response.ok) throw new Error('Failed to fetch reviews')
    return response.json()
  } catch (error) {
    console.error('Error fetching reviews:', error)
    // Return mock data for development
    return [
      { id: Date.now() - 1, user_id: 2, content: 'Great movie!', created_at: new Date().toISOString() },
      { id: Date.now() - 2, user_id: 3, content: 'Not bad.', created_at: new Date(Date.now() - 86400000).toISOString() },
    ]
  }
}

/**
 * Add a skip log entry
 */
export async function addSkipLog(userId, movieId) {
  try {
    const response = await fetch(`${API_BASE}/movies/${movieId}/skip`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({ user_id: userId }),
    })
    
    if (!response.ok) throw new Error('Failed to add skip log')
    return response.json()
  } catch (error) {
    console.error('Error adding skip log:', error)
    // Mock success for development
    return {
      id: Date.now(),
      movie_id: movieId,
      user_id: userId,
      created_at: new Date().toISOString(),
    }
  }
}

/**
 * Get a skip log entry by IDs
 */
export async function getSkipLog(userId, movieId) {
  try {
    const response = await fetch(`${API_BASE}/movies/${movieId}/skip?user_id=${userId}`)
    if (!response.ok) throw new Error('Failed to fetch skip log')
    return response.json()
  } catch (error) {
    console.error('Error fetching skip log:', error)
    // Return null for development
    return null
  }
}

/**
 * Default export providing an Axios-like API interface
 */
export default {
  get: async (url, options = {}) => {
    const response = await fetch(`${API_BASE}${url}`, {
      ...options,
      headers: {
        'Content-Type': 'application/json',
        ...options.headers
      }
    })
    if (!response.ok) throw new Error(`Request failed: ${response.status}`)
    return response.json()
  },
  
  post: async (url, data = null, options = {}) => {
    const response = await fetch(`${API_BASE}${url}`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        ...options.headers
      },
      body: data ? JSON.stringify(data) : null,
      ...options
    })
    if (!response.ok) throw new Error(`Request failed: ${response.status}`)
    return response.json()
  },
  
  put: async (url, data = null, options = {}) => {
    const response = await fetch(`${API_BASE}${url}`, {
      method: 'PUT',
      headers: {
        'Content-Type': 'application/json',
        ...options.headers
      },
      body: data ? JSON.stringify(data) : null,
      ...options
    })
    if (!response.ok) throw new Error(`Request failed: ${response.status}`)
    return response.json()
  },
  
  delete: async (url, options = {}) => {
    const response = await fetch(`${API_BASE}${url}`, {
      method: 'DELETE',
      ...options
    })
    if (!response.ok) throw new Error(`Request failed: ${response.status}`)
    return response.json()
  }
}

/**
 * Delete a skip log entry
 */
export async function deleteSkipLog(userId, movieId) {
  try {
    const response = await fetch(`${API_BASE}/movies/${movieId}/skip?user_id=${userId}`, {
      method: 'DELETE',
    })
    
    if (!response.ok) throw new Error('Failed to delete skip log')
    return response.json()
  } catch (error) {
    console.error('Error deleting skip log:', error)
    // Mock success for development
    return {}
  }
}

/**
 * Get user activity logs for a specific user
 */
export async function getUserActivity(userId, limit = 20) {
  try {
    const response = await fetch(`${API_BASE}/users/${userId}/activity?limit=${limit}`)
    if (!response.ok) throw new Error('Failed to fetch user activity')
    return response.json()
  } catch (error) {
    console.error('Error fetching user activity:', error)
    // Return mock data for development
    return [
      { id: Date.now(), action: 'rate', movie_id: 1, created_at: new Date().toISOString() },
      { id: Date.now() - 1000, action: 'review', movie_id: 2, created_at: new Date(Date.now() - 86400000).toISOString() },
      { id: Date.now() - 2000, action: 'skip', movie_id: 3, skipped_at: new Date().toISOString(), created_at: new Date(Date.now() - 172800000).toISOString() },
    ]
  }
}

/**
 * Get all skip logs for a specific user
 */
export async function getUserSkips(userId) {
  try {
    const response = await fetch(`${API_BASE}/users/${userId}/skips`)
    if (!response.ok) throw new Error('Failed to fetch user skips')
    return response.json()
  } catch (error) {
    console.error('Error fetching user skips:', error)
    // Return mock data for development
    return [
      { id: Date.now(), movie_id: 1, title: 'Sample Movie', created_at: new Date().toISOString(), skipped_at: new Date().toISOString() },
      { id: Date.now() - 5000, movie_id: 2, title: 'Another Movie', created_at: new Date(Date.now() - 86400000).toISOString(), skipped_at: new Date(Date.now() - 172800000).toISOString() },
    ]
  }
}
