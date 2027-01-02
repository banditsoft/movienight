export interface UserBrief {
  id: number
  display_name: string
  avatar_color: string
  is_admin: boolean
  is_online: boolean
}

export interface User extends UserBrief {
  email: string
  is_active: boolean
  last_seen_at: string | null
  created_at: string
}

export interface AuthResponse {
  access_token: string
  token_type: string
  user: User
  joined_group_id?: number | null
}

export type GroupLogoBg = 'none' | 'light' | 'dark'

export interface GroupSummary {
  id: number
  name: string
  movie_list_heading: string
  logo_url: string
  logo_bg: GroupLogoBg
  picker_max_nominations: number
  is_admin: boolean
  is_member: boolean
  member_count: number
  movie_count: number
  created_at: string
}

export interface GroupCreatePayload {
  name: string
  movie_list_heading?: string
  logo_url?: string
  logo_bg?: GroupLogoBg
  picker_max_nominations?: number
  include_self?: boolean
  member_ids?: number[]
}

export interface GroupUpdatePayload {
  name?: string
  movie_list_heading?: string
  logo_url?: string
  logo_bg?: GroupLogoBg
  picker_max_nominations?: number
}

export interface UserGroupBadge {
  id: number
  name: string
  is_admin: boolean
}

export interface ServerUser extends User {
  groups: UserGroupBadge[]
}

export interface Invite {
  id: number
  group_id: number
  group_name: string
  token: string
  display_name: string
  email: string | null
  invite_url: string
  invited_by: UserBrief
  expires_at: string
  used_at: string | null
  is_expired: boolean
  is_used: boolean
  email_sent?: boolean
  email_sent_at?: string | null
  created_at: string
}

export interface InviteValidation {
  valid: boolean
  group_id: number | null
  group_name: string | null
  display_name: string | null
  email: string | null
  expires_at: string | null
  account_exists?: boolean
  message: string | null
}

export interface InviteAcceptResponse {
  group: GroupSummary
  already_member: boolean
}

export interface MovieSummary {
  id: number
  title: string
  release_year: number | null
  release_date: string | null
  poster_url: string | null
  genres: string[]
  runtime: number | null
  tmdb_id: number | null
  imdb_id: string | null
  tmdb_rating: number | null
  added_by: UserBrief
  watched_by: UserBrief[]
  my_watched: boolean
  my_rating: number | null
  my_skipped: boolean
  rating_count: number
  review_count: number
  skip_count: number
  average_rating: number | null
  created_at: string
}

export interface MovieDetail extends MovieSummary {
  original_title: string | null
  overview: string | null
  backdrop_url: string | null
  my_review: string | null
  my_skip_reason: string | null
  ratings_revealed: boolean
}

export interface MovieCounts {
  all: number
  watched: number
  unwatched: number
}

export interface MovieListResponse {
  items: MovieSummary[]
  total: number
  page: number
  page_size: number
  total_pages: number
  counts: MovieCounts
}

export interface WatchToggleResponse {
  movie_id: number
  watched: boolean
  watched_at: string | null
  watched_by: UserBrief[]
}

export interface TMDBSearchResult {
  tmdb_id: number
  title: string
  original_title: string | null
  release_year: number | null
  release_date: string | null
  overview: string | null
  poster_url: string | null
  tmdb_rating: number | null
  already_added: boolean
  existing_movie_id: number | null
}

export interface TMDBSearchResponse {
  configured: boolean
  results: TMDBSearchResult[]
  message: string | null
}

export interface MovieCreatePayload {
  title: string
  release_year?: number | null
  overview?: string | null
  poster_url?: string | null
  genres?: string[]
  runtime?: number | null
}

export interface RatingEntry {
  user: UserBrief
  rating_value: number | null
  is_me: boolean
  blind_locked: boolean
  updated_at: string
}

export interface MovieRatingsResponse {
  movie_id: number
  viewer_has_rated: boolean
  viewer_rating: number | null
  ratings_revealed: boolean
  rating_count: number
  average_rating: number | null
  ratings: RatingEntry[]
}

export interface ReviewItem {
  id: number
  movie_id: number
  user: UserBrief
  review_text: string
  is_me: boolean
  created_at: string
  updated_at: string
}

export interface SkipItem {
  id: number
  movie_id: number
  user: UserBrief
  reason: string | null
  is_me: boolean
  skipped_at: string
}

export interface Member extends UserBrief {
  email: string | null
  is_group_admin: boolean
  is_active: boolean
  last_seen_at: string | null
  created_at: string
  movies_added: number
  movies_watched: number
  ratings_count: number
  reviews_count: number
  skips_count: number
}

export interface ActivityMovieRef {
  id: number
  title: string
  release_year: number | null
  poster_url: string | null
}

export interface MemberProfile {
  member: Member
  watched: { movie: ActivityMovieRef; watched_at: string }[]
  ratings: { movie: ActivityMovieRef; rating_value: number | null; blind_locked: boolean; updated_at: string }[]
  reviews: { id: number; movie: ActivityMovieRef; review_text: string; updated_at: string }[]
  skips: { id: number; movie: ActivityMovieRef; reason: string | null; skipped_at: string }[]
}

export interface UserSettings {
  notification_new_movies: boolean
  notification_new_ratings: boolean
  notification_new_reviews: boolean
}

export interface NotificationItem {
  id: number
  group_id: number | null
  group_name: string | null
  type: 'new_movie' | 'new_rating' | 'new_review' | string
  title: string
  body: string
  link: string
  movie_id: number | null
  actor: UserBrief | null
  is_read: boolean
  created_at: string
}

export interface NotificationListResponse {
  items: NotificationItem[]
  unread_count: number
}

export interface PushPublicKeyResponse {
  configured: boolean
  public_key: string | null
}

export interface PushStatusResponse {
  configured: boolean
  subscription_count: number
}

export interface EmailStatusResponse {
  configured: boolean
  host: string | null
  port: number | null
  from_email: string | null
  use_tls: boolean
  use_ssl: boolean
}

export interface AdminSettingsResponse {
  sidebar_heading: string
  movie_list_heading: string
  sidebar_logo_url: string
  smtp_host: string
  smtp_port: number
  smtp_username: string
  smtp_password_set: boolean
  smtp_from_email: string
  smtp_from_name: string
  smtp_use_tls: boolean
  smtp_use_ssl: boolean
  smtp_configured: boolean
  tmdb_api_key_set: boolean
  tmdb_configured: boolean
  vapid_subject: string
  session_expire_days: number
}

export interface AdminSettingsUpdate {
  sidebar_heading?: string
  movie_list_heading?: string
  sidebar_logo_url?: string
  smtp_host?: string
  smtp_port?: number
  smtp_username?: string
  smtp_password?: string
  clear_smtp_password?: boolean
  smtp_from_email?: string
  smtp_from_name?: string
  smtp_use_tls?: boolean
  smtp_use_ssl?: boolean
  tmdb_api_key?: string
  clear_tmdb_api_key?: boolean
  vapid_subject?: string
  session_expire_days?: number
}

export interface PickerParticipant {
  user: UserBrief
  ready: boolean
  nomination_count: number
}

export interface PickerNomination {
  id: number
  movie: ActivityMovieRef
  user: UserBrief
  created_at: string
}

export interface PickerRound {
  id: number
  status: 'open' | 'spinning' | 'completed' | string
  created_by: UserBrief
  max_nominations: number
  participants: PickerParticipant[]
  nominations: PickerNomination[]
  winner_movie: ActivityMovieRef | null
  winner_nominated_by: UserBrief | null
  winner_index: number | null
  spin_started_at: string | null
  spin_duration_ms: number
  completed_at: string | null
  created_at: string
}

export interface PickerHistoryEntry {
  id: number
  movie: ActivityMovieRef
  nominated_by: UserBrief | null
  participant_count: number
  nomination_count: number
  picked_at: string
}

export interface PickerStateResponse {
  active_round: PickerRound | null
  last_completed_round: PickerRound | null
  history: PickerHistoryEntry[]
  max_nominations: number
  online_count: number
  can_start_poll: boolean
  server_time: string
}

export interface PickerSettingsResponse {
  max_nominations: number
}
