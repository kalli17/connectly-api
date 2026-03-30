# System Architecture Diagram (Performance Enhanced)

## Overview

This diagram shows the performance-focused architecture for feed retrieval with pagination, caching, and query optimization.

```
Client (Postman/Web/Mobile)
        |
        v
+---------------------------+
| Django REST API Layer     |
| - Auth/Permission checks  |
| - Privacy and RBAC checks |
+---------------------------+
        |
        v
+---------------------------+
| Feed Service Logic        |
| - Parse page/page_size    |
| - Build cache key         |
| - Apply sorting/filtering |
+---------------------------+
        |
        +------------------------------+
        |                              |
        v                              v
+---------------------------+   +---------------------------+
| Cache Layer               |   | Database Layer            |
| (Django Cache backend)    |   | SQLite / ORM              |
| - user-aware feed cache   |   | - posts, likes, comments  |
| - TTL: 60s                |   | - follows, users          |
+---------------------------+   +---------------------------+
        |                              |
        | cache hit                    | cache miss
        |                              |
        +--------------+---------------+
                       |
                       v
             +-------------------+
             | Response Builder  |
             | - paginated data  |
             | - cache_status    |
             +-------------------+
                       |
                       v
                    Client
```

## Request Flow for GET /posts/feed/

1. Request reaches API layer and applies authentication/authorization rules.
2. Feed logic validates pagination params and computes a cache key using:
   - user id
   - filter
   - sort
   - page
   - page_size
   - feed cache version
3. If cached payload exists, return immediately (`cache_status = hit`).
4. If not cached, query database (`cache_status = miss`) with optimized ORM access:
   - `select_related('author')`
   - `prefetch_related('likes', 'comments')`
5. Build paginated payload and write it to cache (TTL 60 seconds).
6. Return response.

## Cache Invalidation Strategy

The system uses versioned cache keys:

1. On write operations (`create_post`, `like_post`, `comment_on_post`, `follow_user`, `unfollow_user`, `delete_post`, `delete_comment`), increment feed cache version.
2. Old cache keys become stale automatically.
3. Next feed request builds new cache entries using the latest version.

## Benefits

1. Lower database load for repeated feed requests.
2. Faster repeated responses from cache.
3. Scalable feed access with controlled page size.
4. Privacy-safe caching because keys are user-aware.
