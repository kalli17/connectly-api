# News Feed API - Complete Guide

## Overview
The Connectly API now includes a personalized news feed system that allows users to:
- View all posts with sorting and pagination
- Follow/unfollow other users
- Filter feed to show only posts from followed users
- View follower/following lists

---

## Authentication
Most feed endpoints require authentication using Token-based authentication.

**Header Format:**
```
Authorization: Token YOUR_AUTH_TOKEN
```

Get your token by logging in with Google OAuth:
```http
POST http://localhost:8000/posts/auth/google/login/
Content-Type: application/json

{
    "token": "GOOGLE_ID_TOKEN"
}
```

---

## Feed Endpoints

### 1. Get News Feed
Retrieve posts with sorting, pagination, and filtering options.

**Endpoint:** `GET /posts/feed/`

**Authentication:** Optional (required for `filter=following`)

**Query Parameters:**
| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| page | integer | 1 | Page number |
| page_size | integer | 10 | Items per page (max: 100) |
| filter | string | 'all' | 'all' or 'following' |
| sort | string | 'recent' | 'recent' or 'oldest' |

### Performance Enhancements

1. `GET /posts/feed/` uses pagination to return only a subset of posts per request.
2. Feed responses are cached for 60 seconds with user-aware cache keys.
3. Any write action that affects feed data invalidates cached feed pages using cache versioning.
4. Feed queries use `select_related('author')` and `prefetch_related('likes', 'comments')` to reduce query overhead.

**Examples:**

**Get all posts (default):**
```http
GET http://localhost:8000/posts/feed/
```

**With pagination:**
```http
GET http://localhost:8000/posts/feed/?page=1&page_size=5
```

**Oldest first:**
```http
GET http://localhost:8000/posts/feed/?sort=oldest
```

**Following only (requires auth):**
```http
GET http://localhost:8000/posts/feed/?filter=following
Authorization: Token YOUR_TOKEN
```

**Response:**
```json
{
    "total_posts": 25,
    "total_pages": 3,
    "current_page": 1,
    "page_size": 10,
    "has_next": true,
    "has_previous": false,
    "filter": "all",
    "sort": "recent",
    "cache_status": "miss",
    "posts": [
        {
            "id": 10,
            "content": "Hello world!",
            "author": 2,
            "author_username": "kate",
            "created_at": "2026-01-22T10:30:00Z",
            "like_count": 5,
            "comment_count": 3
        }
    ]
}
```

`cache_status` meanings:
1. `miss`: Data was generated from database and written to cache.
2. `hit`: Data was served directly from cache.

### Privacy Behavior in Feed

1. Anonymous users see only `public` posts.
2. Authenticated non-admin users see:
    - all `public` posts
    - their own `private` posts
3. Admin users can see all posts, including private posts from other users.
4. With `filter=following`, results are still privacy-filtered.
5. Private posts from other users are excluded from non-admin feeds.

---

## Follow Management Endpoints

### 2. Follow a User
Create a follow relationship with another user.

**Endpoint:** `POST /posts/users/{user_id}/follow/`

**Authentication:** Required

**Example:**
```http
POST http://localhost:8000/posts/users/1/follow/
Authorization: Token YOUR_TOKEN
```

**Success Response (201):**
```json
{
    "message": "You are now following alice",
    "follow": {
        "id": 1,
        "follower": 2,
        "follower_username": "kate",
        "following": 1,
        "following_username": "alice",
        "created_at": "2026-01-22T10:35:00Z"
    }
}
```

**Error Responses:**
- **400:** Already following or attempting self-follow
- **401:** Invalid/missing token
- **404:** User not found

---

### 3. Unfollow a User
Remove a follow relationship.

**Endpoint:** `POST /posts/users/{user_id}/unfollow/`

**Authentication:** Required

**Example:**
```http
POST http://localhost:8000/posts/users/1/unfollow/
Authorization: Token YOUR_TOKEN
```

**Success Response (200):**
```json
{
    "message": "You have unfollowed alice"
}
```

**Error Responses:**
- **400:** Not following this user
- **401:** Invalid/missing token
- **404:** User not found

---

### 4. Get User's Followers
View all users following a specific user.

**Endpoint:** `GET /posts/users/{user_id}/followers/`

**Authentication:** Not required

**Example:**
```http
GET http://localhost:8000/posts/users/1/followers/
```

**Response:**
```json
{
    "user_id": 1,
    "username": "alice",
    "follower_count": 3,
    "followers": [
        {
            "id": 1,
            "follower": 2,
            "follower_username": "kate",
            "following": 1,
            "following_username": "alice",
            "created_at": "2026-01-22T10:35:00Z"
        }
    ]
}
```

---

### 5. Get User's Following List
View all users that a specific user is following.

**Endpoint:** `GET /posts/users/{user_id}/following/`

**Authentication:** Not required

**Example:**
```http
GET http://localhost:8000/posts/users/1/following/
```

**Response:**
```json
{
    "user_id": 1,
    "username": "alice",
    "following_count": 2,
    "following": [
        {
            "id": 2,
            "follower": 1,
            "follower_username": "alice",
            "following": 3,
            "following_username": "bob",
            "created_at": "2026-01-22T10:40:00Z"
        }
    ]
}
```

---

## Complete Testing Workflow

### Step 1: Setup
1. Create multiple users
2. Create multiple posts from different users
3. Login with Google OAuth to get auth token

### Step 2: Test Feed (Basic)
```http
GET http://localhost:8000/posts/feed/
```
Expected: All posts, newest first

### Step 3: Test Pagination
```http
GET http://localhost:8000/posts/feed/?page=1&page_size=3
```
Expected: Only 3 posts with pagination metadata

### Step 4: Test Sorting
```http
GET http://localhost:8000/posts/feed/?sort=oldest
```
Expected: Posts sorted by oldest first

### Step 5: Follow Users
```http
POST http://localhost:8000/posts/users/1/follow/
Authorization: Token YOUR_TOKEN
```
Expected: Success message

### Step 6: Test Following Filter
```http
GET http://localhost:8000/posts/feed/?filter=following
Authorization: Token YOUR_TOKEN
```
Expected: Only posts from user 1 (whom you followed)

### Step 7: View Followers
```http
GET http://localhost:8000/posts/users/1/followers/
```
Expected: List includes you

### Step 8: Unfollow
```http
POST http://localhost:8000/posts/users/1/unfollow/
Authorization: Token YOUR_TOKEN
```
Expected: Success message

### Step 9: Verify Unfollow
```http
GET http://localhost:8000/posts/feed/?filter=following
Authorization: Token YOUR_TOKEN
```
Expected: Empty posts array (no longer following anyone)

---

## Error Handling

### Common Errors

**401 Unauthorized:**
```json
{
    "detail": "Invalid token."
}
```
**Solution:** Get a fresh token via Google OAuth login

**400 Bad Request (Already Following):**
```json
{
    "error": "You are already following this user",
    "follow_id": 1
}
```
**Solution:** User is already followed; unfollow first

**400 Bad Request (Self Follow):**
```json
{
    "error": "You cannot follow yourself"
}
```
**Solution:** Cannot follow your own account

**404 Not Found:**
```json
{
    "error": "User not found"
}
```
**Solution:** Check user ID exists

---

## Performance Tips

1. **Use Pagination:** Always use page_size to limit results
2. **Optimal Page Size:** 10-20 items per page for best performance
3. **Following Filter:** More efficient than loading all posts
4. **Prefetching:** The API automatically prefetches likes and comments

---

## Database Model

### Follow Model
```python
class Follow(models.Model):
    follower = ForeignKey(User)      # User who follows
    following = ForeignKey(User)     # User being followed
    created_at = DateTimeField
    
    unique_together = ('follower', 'following')  # Prevent duplicates
```

### Relationships
- **User** → **Follow** (one-to-many via `follower`)
- **User** → **Follow** (one-to-many via `following`)
- **Follow** → **Post** (via author filtering)

---

## Summary

✅ **Implemented Features:**
- News feed with sorting (recent/oldest)
- Pagination with configurable page size
- Filter by followed users
- Follow/unfollow functionality
- View followers and following lists
- Duplicate follow prevention
- Self-follow prevention
- Token-based authentication

🎯 **Use Cases:**
- Social media feed
- Content discovery
- User connections
- Personalized content delivery
