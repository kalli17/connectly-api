# Authentication and Authorization Flow Diagram

## Overview

This document describes the complete authentication and authorization flow for the Connectly API, including traditional user creation and Google OAuth integration.

---

## Complete Authentication System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                    Connectly API Authentication                 │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  ┌──────────────────┐           ┌──────────────────────┐       │
│  │  Traditional     │           │   Google OAuth       │       │
│  │  Registration    │           │   Authentication     │       │
│  └──────────────────┘           └──────────────────────┘       │
│           │                               │                     │
│           └───────────┬───────────────────┘                     │
│                       │                                         │
│                       ▼                                         │
│           ┌──────────────────────┐                             │
│           │   User Profile       │                             │
│           │   Management         │                             │
│           └──────────────────────┘                             │
│                       │                                         │
│                       ▼                                         │
│           ┌──────────────────────┐                             │
│           │   Token-Based        │                             │
│           │   Authorization      │                             │
│           └──────────────────────┘                             │
└─────────────────────────────────────────────────────────────────┘
```

---

## Authentication Flow Types

### 1. Traditional User Registration Flow

```
Client                 API Server              Database
  |                         |                      |
  |--POST /users/create/--->|                      |
  |  {username, email}      |                      |
  |                         |--Create User-------->|
  |                         |<--User ID------------|
  |<--201 Created-----------|                      |
  |  {id, message}          |                      |
```

**Details:**
- No password required (simplified for demo)
- Creates custom User model entry
- Returns user ID immediately
- No authentication token issued

---

### 2. Google OAuth Login Flow (New)

```
┌──────────┐         ┌──────────┐         ┌──────────┐         ┌──────────┐
│  Client  │         │   API    │         │  Google  │         │ Database │
│          │         │  Server  │         │  OAuth   │         │          │
└─────┬────┘         └─────┬────┘         └─────┬────┘         └─────┬────┘
      │                    │                    │                    │
      │ 1. Request login   │                    │                    │
      ├───────────────────>│                    │                    │
      │                    │                    │                    │
      │ 2. Redirect to     │                    │                    │
      │    Google          │                    │                    │
      │<───────────────────┤                    │                    │
      │                    │                    │                    │
      │ 3. User authenticates with Google       │                    │
      ├────────────────────────────────────────>│                    │
      │                    │                    │                    │
      │ 4. Google returns token                 │                    │
      │<────────────────────────────────────────┤                    │
      │                    │                    │                    │
      │ 5. POST /auth/google/login/             │                    │
      │    {token: google_token}                │                    │
      ├───────────────────>│                    │                    │
      │                    │ 6. Verify token    │                    │
      │                    ├───────────────────>│                    │
      │                    │                    │                    │
      │                    │ 7. Token valid +   │                    │
      │                    │    user info       │                    │
      │                    │<───────────────────┤                    │
      │                    │                    │                    │
      │                    │ 8. Check if user exists               │
      │                    │    (by Google UID)                     │
      │                    ├───────────────────────────────────────>│
      │                    │<───────────────────────────────────────┤
      │                    │                    │                    │
      │                    │ 9. Create/Link user & SocialAccount    │
      │                    │    (if needed)                         │
      │                    ├───────────────────────────────────────>│
      │                    │<───────────────────────────────────────┤
      │                    │                    │                    │
      │                    │ 10. Generate auth token                │
      │                    ├───────────────────────────────────────>│
      │                    │<───────────────────────────────────────┤
      │                    │                    │                    │
      │ 11. Return token   │                    │                    │
      │     & user data    │                    │                    │
      │<───────────────────┤                    │                    │
      │                    │                    │                    │
```

---

## Detailed Google OAuth Process

### Step-by-Step Breakdown

#### Phase 1: Client-Side Google Authentication
```
1. User clicks "Login with Google" on frontend
2. Frontend redirects to Google OAuth consent screen
3. User grants permissions (email, profile)
4. Google redirects back with authorization code
5. Frontend exchanges code for ID token (using Google API)
```

#### Phase 2: Server-Side Token Verification
```
POST /posts/auth/google/login/
Body: {
    "token": "<google_id_token>"
}

Server Process:
├── 1. Extract token from request
├── 2. Verify token with Google servers
│   ├── Check signature
│   ├── Validate issuer
│   ├── Check expiration
│   └── Verify audience (CLIENT_ID)
│
├── 3. Extract user info from token:
│   ├── sub (Google User ID)
│   ├── email
│   ├── name
│   └── picture (profile image URL)
│
└── 4. Proceed to user creation/linking
```

#### Phase 3: User Account Management

**Scenario A: New User (No Existing Account)**
```
1. Check SocialAccount table for Google UID
   └── Not found

2. Check CustomUser table for email
   └── Not found

3. Create Django User:
   ├── username: derived from email
   ├── email: from Google
   ├── first_name: from Google
   └── last_name: from Google

4. Create CustomUser (for posts app):
   ├── username: same as Django user
   └── email: from Google

5. Create SocialAccount:
   ├── provider: 'google'
   ├── uid: Google User ID
   ├── user: link to Django User
   └── extra_data: {email, name, picture}

6. Generate auth token
7. Return response with token & user data
```

**Scenario B: Returning User (Existing Social Account)**
```
1. Check SocialAccount table for Google UID
   └── Found!

2. Get linked Django User

3. Get CustomUser by email

4. Get or create auth token

5. Return response with token & user data
```

**Scenario C: Existing Email (Different Auth Method)**
```
1. Check SocialAccount table for Google UID
   └── Not found

2. Check CustomUser table for email
   └── Found!

3. Get or create Django User

4. Link Google account:
   ├── Create SocialAccount
   └── Link to existing user

5. Generate auth token

6. Return response with token & user data
```

---

## Token-Based Authorization Flow

### Making Authenticated Requests

```
Client                    API Server                Database
  |                            |                        |
  |  GET /posts/auth/user/     |                        |
  |  Header: Authorization:    |                        |
  |          Token <auth_token>|                        |
  ├───────────────────────────>│                        │
  |                            │--Verify Token--------->│
  |                            │<--User Found-----------|
  |<--200 OK-------------------|                        │
  |  {user_data}               |                        │
```

### Token Verification Process
```
1. Extract token from Authorization header
   Format: "Token <your_token_here>"

2. Look up token in database
   └── Token.objects.get(key=<token>)

3. Check token validity
   ├── Token exists?
   ├── Associated user active?
   └── Token not expired?

4. If valid:
   └── Set request.user = token.user
   └── Allow request to proceed

5. If invalid:
   └── Return 401 Unauthorized
```

---

## Authorization Levels

### Permission Classes

```
┌─────────────────────────────────────────┐
│        REST Framework Permissions       │
├─────────────────────────────────────────┤
│                                         │
│  AllowAny (No authentication required) │
│  ├── POST /auth/google/login/          │
│  ├── POST /users/create/               │
│  └── GET  /posts/                      │
│                                         │
│  IsAuthenticated (Token required)      │
│  ├── POST /auth/logout/                │
│  ├── GET  /auth/user/                  │
│  ├── POST /posts/{id}/like/            │
│  └── POST /posts/{id}/comment/         │
│                                         │
│  IsAuthenticatedOrReadOnly             │
│  └── (Default for all endpoints)       │
│                                         │
└─────────────────────────────────────────┘
```

---

## Data Models and Relationships

### User-Related Models

```
┌──────────────────┐         ┌──────────────────┐
│  Django User     │         │  CustomUser      │
│  (Built-in)      │         │  (posts.models)  │
├──────────────────┤         ├──────────────────┤
│ • id (PK)        │         │ • id (PK)        │
│ • username       │◄────┐   │ • username       │
│ • email          │     │   │ • email          │
│ • first_name     │     │   │ • created_at     │
│ • last_name      │     │   └──────────────────┘
│ • is_active      │     │            │
└──────────────────┘     │            │ 1:N
         │               │            │
         │ 1:1           │            ▼
         │               │   ┌──────────────────┐
         ▼               │   │  Post            │
┌──────────────────┐    │   ├──────────────────┤
│  Token           │    │   │ • author (FK)    │
├──────────────────┤    │   └──────────────────┘
│ • key (PK)       │    │
│ • user (FK)      │    │
│ • created        │    │
└──────────────────┘    │
                        │
         ┌──────────────┘
         │ 1:N
         ▼
┌──────────────────┐
│  SocialAccount   │
├──────────────────┤
│ • id (PK)        │
│ • user (FK)      │
│ • provider       │  ← 'google'
│ • uid            │  ← Google User ID
│ • extra_data     │  ← {email, name, picture}
└──────────────────┘
```

---

## API Endpoints Summary

### Authentication Endpoints

| Endpoint | Method | Auth Required | Description |
|----------|--------|---------------|-------------|
| `/posts/auth/google/login/` | POST | No | Google OAuth login |
| `/posts/auth/logout/` | POST | Yes | Logout and delete token |
| `/posts/auth/user/` | GET | Yes | Get current user info |

### User Endpoints (Traditional)

| Endpoint | Method | Auth Required | Description |
|----------|--------|---------------|-------------|
| `/posts/users/` | GET | No | List all users |
| `/posts/users/create/` | POST | No | Create new user |

### Protected Endpoints (Token Required)

| Endpoint | Method | Auth Required | Description |
|----------|--------|---------------|-------------|
| `/posts/posts/{id}/like/` | POST | Recommended | Like a post |
| `/posts/posts/{id}/comment/` | POST | Recommended | Comment on post |

---

## Error Handling

### Authentication Errors

```
┌────────────────────────────────────────────────────┐
│            Authentication Error Flow               │
├────────────────────────────────────────────────────┤
│                                                    │
│  Invalid Token                                     │
│  ├── Status: 401 Unauthorized                     │
│  └── Response: {                                   │
│      "error": "Invalid Google token",             │
│      "details": "Token expired"                   │
│     }                                              │
│                                                    │
│  Missing Token                                     │
│  ├── Status: 400 Bad Request                      │
│  └── Response: {                                   │
│      "error": "Google token is required"          │
│     }                                              │
│                                                    │
│  Verification Failed                               │
│  ├── Status: 500 Internal Server Error            │
│  └── Response: {                                   │
│      "error": "Token verification failed",        │
│      "details": "Network error"                   │
│     }                                              │
│                                                    │
│  Email Not Provided                                │
│  ├── Status: 400 Bad Request                      │
│  └── Response: {                                   │
│      "error": "Email not provided by Google"      │
│     }                                              │
│                                                    │
└────────────────────────────────────────────────────┘
```

---

## Security Considerations

### Token Security

```
1. Google ID Token Verification
   ├── Signature validation (using Google's public keys)
   ├── Issuer check (accounts.google.com)
   ├── Audience check (your CLIENT_ID)
   ├── Expiration check (exp claim)
   └── Algorithm check (RS256)

2. Django Auth Token
   ├── Randomly generated 40-character key
   ├── Stored securely in database
   ├── Transmitted via HTTPS only (production)
   └── Include in Authorization header

3. Token Storage (Client)
   ├── Store in secure storage (not localStorage)
   ├── Use HttpOnly cookies (recommended)
   └── Implement token refresh mechanism
```

### Best Practices

1. **Always use HTTPS in production**
2. **Validate all tokens server-side**
3. **Implement token expiration**
4. **Rate limit authentication endpoints**
5. **Log authentication attempts**
6. **Use environment variables for secrets**

---

## Integration Points

### Frontend Integration Example

```javascript
// 1. Get Google ID Token (using Google Sign-In library)
const googleUser = await google.accounts.oauth2.initTokenClient({
    client_id: 'YOUR_CLIENT_ID',
    scope: 'email profile'
});

const token = googleUser.credential;

// 2. Send to your API
const response = await fetch('http://localhost:8000/posts/auth/google/login/', {
    method: 'POST',
    headers: {
        'Content-Type': 'application/json'
    },
    body: JSON.stringify({ token: token })
});

const data = await response.json();

// 3. Store auth token
localStorage.setItem('authToken', data.token);

// 4. Use token for subsequent requests
fetch('http://localhost:8000/posts/auth/user/', {
    headers: {
        'Authorization': `Token ${data.token}`
    }
});
```

---

## Configuration Requirements

### Google Cloud Console Setup

```
1. Create Project
   └── Go to console.cloud.google.com

2. Enable Google+ API
   └── APIs & Services → Library → Google+ API

3. Create OAuth 2.0 Credentials
   ├── APIs & Services → Credentials
   ├── Create Credentials → OAuth client ID
   ├── Application type: Web application
   └── Authorized redirect URIs:
       ├── http://localhost:8000/accounts/google/login/callback/
       └── http://localhost:3000 (your frontend)

4. Get Credentials
   ├── Client ID: Copy to settings.py
   └── Client Secret: Copy to settings.py
```

### Django Configuration

```python
# settings.py
SOCIALACCOUNT_PROVIDERS = {
    'google': {
        'APP': {
            'client_id': '<YOUR_CLIENT_ID>',
            'secret': '<YOUR_CLIENT_SECRET>',
        }
    }
}
```

---

## Testing Flow

### Manual Testing Steps

```
1. Test Google Login
   POST /posts/auth/google/login/
   Body: { "token": "<valid_google_token>" }
   ✓ Expect: 200/201 with auth token

2. Test Current User
   GET /posts/auth/user/
   Header: Authorization: Token <auth_token>
   ✓ Expect: 200 with user data

---

## Access Control Flow (RBAC + Privacy)

### Sensitive Operation Flow (Delete Post/Delete Comment)

```
Client -> API (DELETE)
   |
   +-- Validate Token (TokenAuthentication)
   |      |
   |      +-- invalid/missing -> 401 Unauthorized
   |
   +-- Resolve Custom User from request.user.email
   |      |
   |      +-- not found -> 404 User account not found
   |
   +-- Role Check
   |      |
   |      +-- role != admin -> 403 Admin role required
   |      +-- role == admin -> continue
   |
   +-- Fetch Target Resource
   |      |
   |      +-- not found -> 404 Not found
   |
   +-- Delete Resource -> 200 Success
```

### Data Retrieval Flow (Post Detail / Feed / Comments)

```
Client -> API (GET)
   |
   +-- If authenticated, map token user -> Custom User
   |
   +-- Privacy Check
          |
          +-- post.privacy == public -> allow
          +-- post.privacy == private and requester is owner -> allow
          +-- post.privacy == private and requester role is admin -> allow
          +-- otherwise -> 403 This post is private
```

### Implemented Rules

1. `admin` can delete any post/comment.
2. Non-admin users cannot delete posts/comments.
3. Private posts are visible only to owner and admin.
4. Feed and post list are privacy-filtered (no private post leakage).
5. Likes/comments on private posts are blocked for unauthorized users.

3. Test Logout
   POST /posts/auth/logout/
   Header: Authorization: Token <auth_token>
   ✓ Expect: 200 with success message

4. Test Protected Endpoint
   POST /posts/posts/1/like/
   Header: Authorization: Token <auth_token>
   Body: { "user": 1 }
   ✓ Expect: 201 with like data
```

---

## Comparison: Traditional vs OAuth

| Feature | Traditional | Google OAuth |
|---------|-------------|--------------|
| Password | Not required | Not needed |
| Email Verification | Optional | Verified by Google |
| Profile Data | Manual entry | Auto-filled from Google |
| Security | Basic | Google's security + ours |
| User Experience | Simple | Professional |
| Token Type | None (manual) | Django Token |
| Authentication | None | Token-based |
| Profile Picture | Not supported | From Google |

---

## Migration Path

### Adding OAuth to Existing Users

```
User with email@example.com exists in CustomUser
    │
    ├── User logs in with Google (same email)
    │
    ├── System finds existing CustomUser
    │
    ├── Creates/Links Django User
    │
    ├── Creates SocialAccount link
    │
    └── Returns token for unified account
```

This allows seamless transition from traditional to OAuth authentication!
