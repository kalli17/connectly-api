# API Testing Guide - Postman Documentation

## Setup

### Base URL
```
http://localhost:8000/posts/
```

### Prerequisites
1. Run migrations: `python manage.py makemigrations` and `python manage.py migrate`
2. Start server: `python manage.py runserver`
3. Ensure virtual environment is activated

---

## Test Sequence

Follow this order to test all endpoints properly:

1. Create Users
2. Create Posts
3. Like Posts
4. Comment on Posts
5. Get Post Details
6. Get Paginated Comments
7. Test Error Cases

---

## RBAC and Privacy Test Plan (Postman)

### Prerequisite Data Setup

1. Create three users:
   - `admin_user` (set role to `admin` in DB)
   - `normal_user_a`
   - `normal_user_b`
2. Create tokens for all users via Google login flow.
3. Create posts:
   - Public post by user A
   - Private post by user A (`"privacy": "private"`)
4. Create one comment on public post for delete testing.

### Environment Variables

Store the following in Postman environment:
1. `base_url` = `http://localhost:8000/posts`
2. `admin_token`
3. `user_a_token`
4. `user_b_token`
5. `public_post_id`
6. `private_post_id`
7. `comment_id`

### Successful Requests

| Test ID | Endpoint | Actor | Expected |
|---|---|---|---|
| RBAC-S-01 | DELETE `/posts/{public_post_id}/delete/` | Admin | `200` |
| RBAC-S-02 | DELETE `/comments/{comment_id}/delete/` | Admin | `200` |
| PRIV-S-01 | GET `/posts/{private_post_id}/` | Owner (user A) | `200` |
| PRIV-S-02 | GET `/feed/` | User A | Includes own private posts |
| PRIV-S-03 | POST `/posts/{private_post_id}/comment/` | Owner (user A) | `201` |

### Failed Requests (Invalid Permissions/Privacy)

| Test ID | Endpoint | Actor | Expected |
|---|---|---|---|
| RBAC-F-01 | DELETE `/posts/{public_post_id}/delete/` | User B | `403` |
| RBAC-F-02 | DELETE `/comments/{comment_id}/delete/` | User B | `403` |
| RBAC-F-03 | DELETE `/posts/{public_post_id}/delete/` | No token | `401` |
| PRIV-F-01 | GET `/posts/{private_post_id}/` | User B | `403` |
| PRIV-F-02 | POST `/posts/{private_post_id}/like/` | User B | `403` |
| PRIV-F-03 | POST `/posts/{private_post_id}/comment/` | User B | `403` |

### Edge Cases

| Test ID | Endpoint | Input | Expected |
|---|---|---|---|
| EDGE-01 | DELETE `/posts/999999/delete/` | Valid admin token | `404` |
| EDGE-02 | DELETE `/comments/999999/delete/` | Valid admin token | `404` |
| EDGE-03 | POST `/posts/create/` | Invalid privacy value | `400` |
| EDGE-04 | POST `/users/create/` | Invalid role value | `400` |
| EDGE-05 | GET `/feed/` | Anonymous | Only public posts |

### Example Postman Tests (Permission Assertions)

Use these in the Tests tab:

```javascript
pm.test("Status is expected", function () {
    pm.expect(pm.response.code).to.be.oneOf([200, 201, 400, 401, 403, 404]);
});
```

For a specific negative test (RBAC non-admin delete):

```javascript
pm.test("Non-admin delete blocked", function () {
    pm.response.to.have.status(403);
    const jsonData = pm.response.json();
    pm.expect(jsonData.error).to.include("Admin role required");
});
```

For private post access denied:

```javascript
pm.test("Private post access denied for non-owner", function () {
    pm.response.to.have.status(403);
    const jsonData = pm.response.json();
    pm.expect(jsonData.error).to.include("private");
});
```

---

## Performance Testing (Pagination + Caching)

### A. Validate Pagination

1. Create at least 15 posts.
2. Send:
    - `GET /feed/?page=1&page_size=5`
    - `GET /feed/?page=2&page_size=5`
    - `GET /feed/?page=3&page_size=5`
3. Verify:
    - `current_page` changes correctly.
    - `posts` lengths match expected page size.
    - No duplicate post IDs across different pages.

Postman test example:

```javascript
pm.test("Pagination metadata is valid", function () {
     const body = pm.response.json();
     pm.expect(body).to.have.property('current_page');
     pm.expect(body).to.have.property('total_pages');
     pm.expect(body).to.have.property('posts');
});
```

### B. Validate Caching

1. Send the same request twice:
    - `GET /feed/?page=1&page_size=5&filter=all&sort=recent`
2. Expected behavior:
    - First response: `cache_status = "miss"`
    - Second response: `cache_status = "hit"`
3. Trigger cache invalidation:
    - Create a post or add a comment/like.
4. Send the same feed request again.
5. Expect: `cache_status = "miss"` and updated data present.

Postman test example:

```javascript
pm.test("Feed response includes cache status", function () {
     const body = pm.response.json();
     pm.expect(body).to.have.property('cache_status');
     pm.expect(['hit', 'miss']).to.include(body.cache_status);
});
```

### C. Measure Response Time Improvement

1. Capture response time from Postman for first request (miss).
2. Capture response time for immediate repeated request (hit).
3. Document both in table:

| Request | Cache Status | Response Time (ms) | Notes |
|---|---|---|---|
| `GET /feed/?page=1&page_size=5` | miss | (record value) | Initial fetch |
| same request again | hit | (record value) | Cached response |

Expected result: cache hit is usually faster than miss.

---

## 1. User Endpoints

### 1.1 Create User (Success)

**POST** `/users/create/`

**Request:**
```json
{
    "username": "john_doe",
    "email": "john@example.com"
}
```

**Response (201 Created):**
```json
{
    "id": 1,
    "message": "User created successfully"
}
```

**Postman Test:**
```javascript
pm.test("Status code is 201", function () {
    pm.response.to.have.status(201);
});
pm.test("Returns user ID", function () {
    var jsonData = pm.response.json();
    pm.expect(jsonData).to.have.property('id');
});
```

---

### 1.2 Create Another User

**POST** `/users/create/`

**Request:**
```json
{
    "username": "jane_smith",
    "email": "jane@example.com"
}
```

**Response (201 Created):**
```json
{
    "id": 2,
    "message": "User created successfully"
}
```

---

### 1.3 Get All Users

**GET** `/users/`

**Response (200 OK):**
```json
[
    {
        "id": 1,
        "username": "john_doe",
        "email": "john@example.com",
        "created_at": "2026-01-22T10:30:00Z"
    },
    {
        "id": 2,
        "username": "jane_smith",
        "email": "jane@example.com",
        "created_at": "2026-01-22T10:31:00Z"
    }
]
```

**Postman Test:**
```javascript
pm.test("Status code is 200", function () {
    pm.response.to.have.status(200);
});
pm.test("Returns array of users", function () {
    var jsonData = pm.response.json();
    pm.expect(jsonData).to.be.an('array');
    pm.expect(jsonData.length).to.be.greaterThan(0);
});
```

---

### 1.4 Create User - Error (Duplicate Email)

**POST** `/users/create/`

**Request:**
```json
{
    "username": "another_john",
    "email": "john@example.com"
}
```

**Response (400 Bad Request):**
```json
{
    "error": "UNIQUE constraint failed: posts_user.email"
}
```

---

## 2. Post Endpoints

### 2.1 Create Post (Success)

**POST** `/posts/create/`

**Request:**
```json
{
    "content": "This is my first post! Excited to share my thoughts here.",
    "author": 1
}
```

**Response (201 Created):**
```json
{
    "id": 1,
    "message": "Post created successfully"
}
```

**Postman Test:**
```javascript
pm.test("Status code is 201", function () {
    pm.response.to.have.status(201);
});
pm.test("Returns post ID", function () {
    var jsonData = pm.response.json();
    pm.expect(jsonData).to.have.property('id');
    pm.environment.set("post_id", jsonData.id);
});
```

---

### 2.2 Create More Posts

**POST** `/posts/create/`

**Request:**
```json
{
    "content": "Django REST Framework is amazing!",
    "author": 2
}
```

**Response (201 Created):**
```json
{
    "id": 2,
    "message": "Post created successfully"
}
```

---

### 2.3 Get All Posts (With Counts)

**GET** `/posts/`

**Response (200 OK):**
```json
[
    {
        "id": 2,
        "content": "Django REST Framework is amazing!",
        "author": 2,
        "author_username": "jane_smith",
        "created_at": "2026-01-22T10:35:00Z",
        "like_count": 0,
        "comment_count": 0
    },
    {
        "id": 1,
        "content": "This is my first post! Excited to share my thoughts here.",
        "author": 1,
        "author_username": "john_doe",
        "created_at": "2026-01-22T10:32:00Z",
        "like_count": 0,
        "comment_count": 0
    }
]
```

**Postman Test:**
```javascript
pm.test("Status code is 200", function () {
    pm.response.to.have.status(200);
});
pm.test("Posts have like_count and comment_count", function () {
    var jsonData = pm.response.json();
    pm.expect(jsonData[0]).to.have.property('like_count');
    pm.expect(jsonData[0]).to.have.property('comment_count');
});
```

---

### 2.4 Get Post Detail

**GET** `/posts/1/`

**Response (200 OK):**
```json
{
    "id": 1,
    "content": "This is my first post! Excited to share my thoughts here.",
    "author": 1,
    "author_username": "john_doe",
    "created_at": "2026-01-22T10:32:00Z",
    "like_count": 0,
    "comment_count": 0,
    "recent_comments": []
}
```

**Postman Test:**
```javascript
pm.test("Status code is 200", function () {
    pm.response.to.have.status(200);
});
pm.test("Has recent_comments array", function () {
    var jsonData = pm.response.json();
    pm.expect(jsonData).to.have.property('recent_comments');
    pm.expect(jsonData.recent_comments).to.be.an('array');
});
```

---

### 2.5 Get Post - Error (Not Found)

**GET** `/posts/999/`

**Response (404 Not Found):**
```json
{
    "error": "Post not found"
}
```

---

## 3. Like Endpoints

### 3.1 Like a Post (Success)

**POST** `/posts/1/like/`

**Request:**
```json
{
    "user": 2
}
```

**Response (201 Created):**
```json
{
    "message": "Post liked successfully",
    "like": {
        "id": 1,
        "user": 2,
        "username": "jane_smith",
        "post": 1,
        "created_at": "2026-01-22T10:40:00Z"
    },
    "like_count": 1
}
```

**Postman Test:**
```javascript
pm.test("Status code is 201", function () {
    pm.response.to.have.status(201);
});
pm.test("Like count updated", function () {
    var jsonData = pm.response.json();
    pm.expect(jsonData.like_count).to.equal(1);
});
```

---

### 3.2 Like Same Post Again (Error - Duplicate)

**POST** `/posts/1/like/`

**Request:**
```json
{
    "user": 2
}
```

**Response (400 Bad Request):**
```json
{
    "error": "You have already liked this post",
    "like_id": 1
}
```

**Postman Test:**
```javascript
pm.test("Status code is 400", function () {
    pm.response.to.have.status(400);
});
pm.test("Error message indicates duplicate", function () {
    var jsonData = pm.response.json();
    pm.expect(jsonData.error).to.include("already liked");
});
```

---

### 3.3 Like Non-Existent Post (Error)

**POST** `/posts/999/like/`

**Request:**
```json
{
    "user": 1
}
```

**Response (404 Not Found):**
```json
{
    "error": "Post not found"
}
```

---

### 3.4 Like with Invalid User (Error)

**POST** `/posts/1/like/`

**Request:**
```json
{
    "user": 999
}
```

**Response (404 Not Found):**
```json
{
    "error": "User not found"
}
```

---

### 3.5 Like without User ID (Error)

**POST** `/posts/1/like/`

**Request:**
```json
{}
```

**Response (400 Bad Request):**
```json
{
    "error": "User ID is required"
}
```

---

## 4. Comment Endpoints

### 4.1 Add Comment (Success)

**POST** `/posts/1/comment/`

**Request:**
```json
{
    "user": 2,
    "content": "Great post! Really enjoyed reading this."
}
```

**Response (201 Created):**
```json
{
    "message": "Comment added successfully",
    "comment": {
        "id": 1,
        "user": 2,
        "username": "jane_smith",
        "post": 1,
        "content": "Great post! Really enjoyed reading this.",
        "created_at": "2026-01-22T10:45:00Z"
    },
    "comment_count": 1
}
```

**Postman Test:**
```javascript
pm.test("Status code is 201", function () {
    pm.response.to.have.status(201);
});
pm.test("Comment count updated", function () {
    var jsonData = pm.response.json();
    pm.expect(jsonData.comment_count).to.equal(1);
});
```

---

### 4.2 Add Another Comment

**POST** `/posts/1/comment/`

**Request:**
```json
{
    "user": 1,
    "content": "Thanks for the feedback! Glad you liked it."
}
```

**Response (201 Created):**
```json
{
    "message": "Comment added successfully",
    "comment": {
        "id": 2,
        "user": 1,
        "username": "john_doe",
        "post": 1,
        "content": "Thanks for the feedback! Glad you liked it.",
        "created_at": "2026-01-22T10:46:00Z"
    },
    "comment_count": 2
}
```

---

### 4.3 Comment on Non-Existent Post (Error)

**POST** `/posts/999/comment/`

**Request:**
```json
{
    "user": 1,
    "content": "This won't work"
}
```

**Response (404 Not Found):**
```json
{
    "error": "Post not found"
}
```

---

### 4.4 Comment with Empty Content (Error)

**POST** `/posts/1/comment/`

**Request:**
```json
{
    "user": 1,
    "content": "   "
}
```

**Response (400 Bad Request):**
```json
{
    "error": "Comment content is required"
}
```

---

### 4.5 Comment without User ID (Error)

**POST** `/posts/1/comment/`

**Request:**
```json
{
    "content": "Missing user"
}
```

**Response (400 Bad Request):**
```json
{
    "error": "User ID is required"
}
```

---

### 4.6 Get Post Comments (Paginated)

**GET** `/posts/1/comments/`

**Response (200 OK):**
```json
{
    "post_id": 1,
    "total_comments": 2,
    "total_pages": 1,
    "current_page": 1,
    "page_size": 10,
    "has_next": false,
    "has_previous": false,
    "comments": [
        {
            "id": 2,
            "user": 1,
            "username": "john_doe",
            "post": 1,
            "content": "Thanks for the feedback! Glad you liked it.",
            "created_at": "2026-01-22T10:46:00Z"
        },
        {
            "id": 1,
            "user": 2,
            "username": "jane_smith",
            "post": 1,
            "content": "Great post! Really enjoyed reading this.",
            "created_at": "2026-01-22T10:45:00Z"
        }
    ]
}
```

**Postman Test:**
```javascript
pm.test("Status code is 200", function () {
    pm.response.to.have.status(200);
});
pm.test("Has pagination metadata", function () {
    var jsonData = pm.response.json();
    pm.expect(jsonData).to.have.property('total_comments');
    pm.expect(jsonData).to.have.property('total_pages');
    pm.expect(jsonData).to.have.property('has_next');
    pm.expect(jsonData).to.have.property('has_previous');
});
```

---

### 4.7 Get Comments with Pagination Parameters

**GET** `/posts/1/comments/?page=1&page_size=1`

**Response (200 OK):**
```json
{
    "post_id": 1,
    "total_comments": 2,
    "total_pages": 2,
    "current_page": 1,
    "page_size": 1,
    "has_next": true,
    "has_previous": false,
    "comments": [
        {
            "id": 2,
            "user": 1,
            "username": "john_doe",
            "post": 1,
            "content": "Thanks for the feedback! Glad you liked it.",
            "created_at": "2026-01-22T10:46:00Z"
        }
    ]
}
```

---

### 4.8 Get Comments Page 2

**GET** `/posts/1/comments/?page=2&page_size=1`

**Response (200 OK):**
```json
{
    "post_id": 1,
    "total_comments": 2,
    "total_pages": 2,
    "current_page": 2,
    "page_size": 1,
    "has_next": false,
    "has_previous": true,
    "comments": [
        {
            "id": 1,
            "user": 2,
            "username": "jane_smith",
            "post": 1,
            "content": "Great post! Really enjoyed reading this.",
            "created_at": "2026-01-22T10:45:00Z"
        }
    ]
}
```

---

## 5. Post Detail with Counts (Verification)

### 5.1 Get Updated Post Detail

**GET** `/posts/1/`

**Response (200 OK):**
```json
{
    "id": 1,
    "content": "This is my first post! Excited to share my thoughts here.",
    "author": 1,
    "author_username": "john_doe",
    "created_at": "2026-01-22T10:32:00Z",
    "like_count": 1,
    "comment_count": 2,
    "recent_comments": [
        {
            "id": 2,
            "user": 1,
            "username": "john_doe",
            "post": 1,
            "content": "Thanks for the feedback! Glad you liked it.",
            "created_at": "2026-01-22T10:46:00Z"
        },
        {
            "id": 1,
            "user": 2,
            "username": "jane_smith",
            "post": 1,
            "content": "Great post! Really enjoyed reading this.",
            "created_at": "2026-01-22T10:45:00Z"
        }
    ]
}
```

**Postman Test:**
```javascript
pm.test("Status code is 200", function () {
    pm.response.to.have.status(200);
});
pm.test("Like count is correct", function () {
    var jsonData = pm.response.json();
    pm.expect(jsonData.like_count).to.equal(1);
});
pm.test("Comment count is correct", function () {
    var jsonData = pm.response.json();
    pm.expect(jsonData.comment_count).to.equal(2);
});
pm.test("Recent comments included", function () {
    var jsonData = pm.response.json();
    pm.expect(jsonData.recent_comments.length).to.be.at.most(3);
});
```

---

## Edge Cases to Test

### 1. Multiple Users Like Same Post
- User 1 likes Post 1 ✓
- User 2 likes Post 1 ✓
- User 1 tries to like Post 1 again ✗ (400)

### 2. Large Comment Set Pagination
- Add 25 comments to a post
- Test `GET /posts/{id}/comments/?page_size=10`
- Verify total_pages = 3

### 3. Invalid Page Number
- `GET /posts/1/comments/?page=999`
- Should return last page with empty comments array

### 4. Maximum Page Size
- `GET /posts/1/comments/?page_size=200`
- Should cap at 100 items

---

## Postman Collection Setup

### Environment Variables
Create these variables in Postman environment:
```
base_url = http://localhost:8000/api
user_id_1 = 1
user_id_2 = 2
post_id = 1
```

### Pre-request Script (Global)
```javascript
// Set content type
pm.request.headers.add({
    key: 'Content-Type',
    value: 'application/json'
});
```

### Tests Script (Global)
```javascript
// Log response for debugging
console.log(pm.response.json());

// Check response time
pm.test("Response time is less than 500ms", function () {
    pm.expect(pm.response.responseTime).to.be.below(500);
});
```

---

## Summary of Status Codes

| Code | Meaning | Use Case |
|------|---------|----------|
| 200 | OK | Successful GET request |
| 201 | Created | Successful POST creation |
| 400 | Bad Request | Invalid input, duplicate action, empty content |
| 404 | Not Found | User/Post/Resource doesn't exist |
| 500 | Internal Server Error | Unexpected server error |

---

## Quick Test Checklist

- [ ] Create 2 users successfully
- [ ] Create 2 posts successfully
- [ ] List all users
- [ ] List all posts (verify counts are 0)
- [ ] Like post 1 by user 2
- [ ] Try to like same post again (should fail)
- [ ] Add 2 comments to post 1
- [ ] Get post detail (verify counts)
- [ ] Get paginated comments
- [ ] Test all error cases (404, 400)
- [ ] Verify duplicate like prevention
- [ ] Verify empty comment rejection
