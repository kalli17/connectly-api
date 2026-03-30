# CRUD Interaction Flow Diagram

## API Endpoints Overview

### Base URL
```
http://localhost:8000/posts/
```

## Complete API Endpoint Map

```
API Endpoints Structure
│
├── /auth/
│   ├── POST   /auth/google/login/    # Google OAuth login
│   ├── POST   /auth/logout/          # Logout user
│   └── GET    /auth/user/            # Get current user info
│
├── /users/
│   ├── GET    /users/                # List all users
│   ├── POST   /users/create/         # Create new user
│   ├── POST   /users/{id}/follow/    # Follow a user
│   ├── POST   /users/{id}/unfollow/  # Unfollow a user
│   ├── GET    /users/{id}/followers/ # Get user's followers
│   └── GET    /users/{id}/following/ # Get user's following list
│
├── /posts/
│   ├── GET    /posts/                # List all posts (with counts)
│   ├── POST   /posts/create/         # Create new post
│   ├── GET    /posts/{id}/           # Get post detail (with counts & recent comments)
│   │
│   ├── POST   /posts/{id}/like/      # Like a post
│   │
│   ├── POST   /posts/{id}/comment/   # Add comment to post
│   └── GET    /posts/{id}/comments/  # Get all comments (paginated)
│
└── /feed/
    └── GET    /feed/                 # Get personalized news feed (sorted, filtered, paginated)
```

---

## Detailed Endpoint Flows

### 1. User Management

#### 1.1 Create User
```
POST /users/create/

Flow:
1. Client sends username and email
2. Server validates uniqueness
3. User created in database
4. Returns user ID and success message

Request → Validation → DB Insert → Response
```

#### 1.2 List Users
```
GET /users/

Flow:
1. Client requests user list
2. Server queries all users
3. Returns array of user objects

Request → DB Query → Response
```

---

### 2. Post Management

#### 2.1 Create Post
```
POST /posts/create/

Flow:
1. Client sends content and author ID
2. Server validates author exists
3. Post created in database
4. Returns post ID and success message

Request → Validate Author → DB Insert → Response
```

#### 2.2 List All Posts
```
GET /posts/

Flow:
1. Client requests post list
2. Server queries all posts
3. For each post:
   - Count likes (Post.likes.count())
   - Count comments (Post.comments.count())
4. Returns array with counts

Request → DB Query → Count Aggregations → Response
```

#### 2.3 Get Post Detail
```
GET /posts/{id}/

Flow:
1. Client requests specific post
2. Server fetches post by ID
3. Aggregate data:
   - Count likes
   - Count comments
   - Fetch 3 recent comments
4. Returns detailed post object

Request → DB Query → Count + Join Comments → Response
```

---

### 3. Like Interactions

#### 3.1 Like a Post
```
POST /posts/{id}/like/

Flow:
1. Client sends user ID in body
2. Server validates:
   - Post exists (404 if not)
   - User exists (404 if not)
   - Not already liked (400 if duplicate)
3. Create Like record
4. Return like details + updated count

Request → Validate Post → Validate User → Check Duplicate
         ↓
    DB Insert → Count Likes → Response

Error Handling:
- 404: Post not found
- 404: User not found
- 400: Already liked
- 500: Server error
```

---

### 4. Comment Interactions

#### 4.1 Add Comment to Post
```
POST /posts/{id}/comment/

Flow:
1. Client sends user ID and content
2. Server validates:
   - Post exists (404 if not)
   - User exists (404 if not)
   - Content not empty (400 if empty)
3. Create Comment record
4. Return comment details + updated count

Request → Validate Post → Validate User → Validate Content
         ↓
    DB Insert → Count Comments → Response

Error Handling:
- 404: Post not found
- 404: User not found
- 400: Content required
- 500: Server error
```

#### 4.2 Get Post Comments (Paginated)
```
GET /posts/{id}/comments/?page=1&page_size=10

Flow:
1. Client requests comments with pagination params
2. Server validates:
   - Post exists (404 if not)
   - Page number valid
   - Page size valid (max 100)
3. Query comments with pagination
4. Return paginated results with metadata

Request → Validate Post → Parse Pagination → DB Query
         ↓
    Paginate → Serialize → Response

Response includes:
- post_id
- total_comments
- total_pages
- current_page
- page_size
- has_next
- has_previous
- comments array

Pagination Parameters:
- page: Page number (default: 1)
- page_size: Items per page (default: 10, max: 100)
```

---

## Interaction Sequence Diagrams

### Like Post Sequence
```
Client          API Server      Database
  |                |               |
  |--POST like---->|               |
  |                |--Check Post-->|
  |                |<--Post OK-----|
  |                |--Check User-->|
  |                |<--User OK-----|
  |                |--Check Dup--->|
  |                |<--No Dup------|
  |                |--Insert Like->|
  |                |<--Like ID-----|
  |                |--Count Likes->|
  |                |<--Count-------|
  |<--Response-----|               |
```

### Comment on Post Sequence
```
Client          API Server      Database
  |                |               |
  |--POST comment->|               |
  |                |--Check Post-->|
  |                |<--Post OK-----|
  |                |--Check User-->|
  |                |<--User OK-----|
  |                |--Insert Cmt-->|
  |                |<--Comment ID--|
  |                |--Count Cmts-->|
  |                |<--Count-------|
  |<--Response-----|               |
```

### Get Comments (Paginated) Sequence
```
Client          API Server      Database
  |                |               |
  |--GET /cmts--->|               |
  |  ?page=2       |               |
  |  &page_size=10 |               |
  |                |--Check Post-->|
  |                |<--Post OK-----|
  |                |--Query Cmts-->|
  |                |  LIMIT 10     |
  |                |  OFFSET 10    |
  |                |<--Comments----|
  |<--Paginated----|               |
  |    Response    |               |
```

---

## State Transitions

### Post State
```
Created → Can be Liked → Like Count Increases
       → Can be Commented → Comment Count Increases
```

### Like State
```
Not Liked → POST /like → Liked (Cannot like again)
```

### Comment State
```
No Comments → POST /comment → Comment Added → More Comments...
                                            → GET /comments (paginated)
```

---

## Data Flow Summary

### Write Operations (POST)
1. **Validation Phase**: Check all references exist
2. **Business Logic**: Apply rules (e.g., no duplicate likes)
3. **Persistence**: Insert into database
4. **Aggregation**: Calculate counts
5. **Response**: Return created object + metadata

### Read Operations (GET)
1. **Validation Phase**: Check resource exists
2. **Query Phase**: Fetch from database
3. **Aggregation**: Join related data, calculate counts
4. **Pagination**: Apply for large datasets

---

## RBAC and Privacy Extensions

### Admin-Only Delete Flow

```
DELETE /posts/{id}/delete/
DELETE /comments/{id}/delete/

Flow:
1. Validate token (401 if missing/invalid)
2. Resolve authenticated custom user
3. Check role == admin (403 if not admin)
4. Check target exists (404 if missing)
5. Delete target (200 success)
```

### Post Privacy Read Flow

```
Applied on:
- GET /posts/
- GET /posts/{id}/
- GET /posts/{id}/comments/
- GET /feed/

Privacy Rules:
1. public post -> always visible
2. private post -> visible only to owner
3. admin -> can view all private posts
4. others -> 403 for direct private access
```

### Like/Comment Privacy Guard

```
POST /posts/{id}/like/
POST /posts/{id}/comment/

Flow:
1. Validate token and resolve user
2. Validate target post exists
3. Enforce privacy visibility check
4. Create like/comment if authorized
5. Return 403 when private post is inaccessible
```
5. **Serialization**: Format response
6. **Response**: Return formatted data

---

## Error Handling Flow

```
Request → Validation Failed? → 400 Bad Request
       → Resource Not Found? → 404 Not Found
       → Unauthorized? → 401 Unauthorized
       → Server Error? → 500 Internal Server Error
       → Success → 200 OK / 201 Created
```

### HTTP Status Codes Used
- **200 OK**: Successful GET request
- **201 Created**: Successful POST creation
- **400 Bad Request**: Invalid input or duplicate action
- **401 Unauthorized**: Missing or invalid authentication token
- **404 Not Found**: Resource doesn't exist
- **500 Internal Server Error**: Unexpected error

---

## 7. News Feed & Follow System

### 7.1 Get News Feed
```
GET /feed/?page=1&page_size=10&filter=all&sort=recent

Flow:
1. Parse query parameters (page, page_size, filter, sort)
2. Validate page_size (max 100) and normalize page/sort/filter
3. Build user-aware cache key based on:
    - cache version
    - user id
    - filter, sort, page, page_size
4. Check cache:
    a. Cache hit -> return cached response
    b. Cache miss -> continue to database query
5. If filter=following:
   a. Check authentication
   b. Get current user from token
   c. Query Follow table for followed users
   d. Filter posts by followed users
6. Apply sorting (recent or oldest)
7. Optimize ORM query using select_related/prefetch_related
8. Apply pagination
9. Serialize posts with counts
10. Write response to cache (TTL 60 seconds)
11. Return posts with pagination metadata

Request → Cache Check → Auth Check → Follow Query → Post Filter → Sort → Paginate → Cache Write → Response

Response Example:
{
    "total_posts": 25,
    "total_pages": 3,
    "current_page": 1,
    "page_size": 10,
    "has_next": true,
    "has_previous": false,
    "filter": "following",
    "sort": "recent",
        "cache_status": "miss",
    "posts": [...]
}
```

    ### 7.4 Feed Cache Invalidation Flow
    ```
    Write operation occurs (create/like/comment/follow/unfollow/delete)
        ↓
    Increment feed cache version
        ↓
    Existing feed keys become stale automatically
        ↓
    Next GET /feed request rebuilds cache with new version key
    ```

### 7.2 Follow User
```
POST /users/{id}/follow/

Flow:
1. Authenticate user via token
2. Get current user from custom User model
3. Check if target user exists
4. Validate not self-following
5. Check if already following (unique constraint)
6. Create Follow record
7. Return success with follow details

Request → Auth → Get Current User → Validate → Check Duplicate → Create → Response

Validations:
- User must be authenticated
- Target user must exist
- Cannot follow yourself
- Cannot follow same user twice

Response Example:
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

### 7.3 Unfollow User
```
POST /users/{id}/unfollow/

Flow:
1. Authenticate user via token
2. Get current user from custom User model
3. Check if target user exists
4. Find existing Follow relationship
5. Delete Follow record
6. Return success message

Request → Auth → Get Current User → Find Follow → Delete → Response

Validations:
- User must be authenticated
- Target user must exist
- Must be currently following

Response Example:
{
    "message": "You have unfollowed alice"
}
```

### 7.4 Get User's Followers
```
GET /users/{id}/followers/

Flow:
1. Check if user exists
2. Query Follow table where following=user_id
3. Serialize follow relationships
4. Return followers list with count

Request → Validate User → Query Follows → Serialize → Response

Response Example:
{
    "user_id": 1,
    "username": "alice",
    "follower_count": 3,
    "followers": [...]
}
```

### 7.5 Get User's Following
```
GET /users/{id}/following/

Flow:
1. Check if user exists
2. Query Follow table where follower=user_id
3. Serialize follow relationships
4. Return following list with count

Request → Validate User → Query Follows → Serialize → Response

Response Example:
{
    "user_id": 1,
    "username": "alice",
    "following_count": 2,
    "following": [...]
}
```

---

## 8. Authentication Flow (Google OAuth)

### 8.1 Google Login
```
POST /auth/google/login/

Flow:
1. Receive Google id_token from client
2. Verify token with Google's servers
3. Extract user info (email, name, Google ID)
4. Check if SocialAccount exists
5. If exists: Get linked user
6. If not: Create/link Django User and CustomUser
7. Generate Django auth token
8. Return token and user info

Request → Verify Google Token → Find/Create User → Generate Token → Response

Response Example:
{
    "token": "7e0b68f8311cdbab8f50a4ca57e980065cd3909a",
    "user": {
        "id": 2,
        "email": "kate@example.com",
        "username": "kate"
    },
    "created": false
}
```

### 8.2 Logout
```
POST /auth/logout/

Flow:
1. Authenticate user via token
2. Delete user's auth token
3. Return success message

Request → Auth → Delete Token → Response
```

### 8.3 Get Current User
```
GET /auth/user/

Flow:
1. Authenticate user via token
2. Get user info from token
3. Return user details

Request → Auth → Get User → Response
```

