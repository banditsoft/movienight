/**
 * Core type definitions for The Fellowship of the Reel
 */

import { Definition } from 'pinia'

export interface User {
  id: number
  email: string
  username: string
  display_name: string
  is_active: boolean
  is_admin: boolean
  created_at: string
  updated_at: string
}

export interface Movie {
  id: number
  title: string
  tmdb_id?: number
  original_title?: string
  overview?: string
  poster_path?: string
  backdrop_path?: string
  release_date?: string
  vote_average?: number
  runtime?: number
  genre_ids?: string[]
  imdb_id?: string
  added_by_user_id: number
  is_active: boolean
  created_at: string
  updated_at: string
}

export interface Rating {
  id: number
  user_id: number
  movie_id: number
  rating_value: number
  reviewed_at: string
}

export interface Review {
  id: number
  user_id: number
  movie_id: number
  review_text: string
  created_at: string
}

export interface SkipLog {
  id: number
  user_id: number
  movie_id: number
  created_at: string
}
