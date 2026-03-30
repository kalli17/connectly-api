# Testing Evidence

## Scope

This file compiles execution evidence for:
1. RBAC and privacy edge cases
2. Feed pagination behavior
3. Feed caching effectiveness
4. Postman collection artifacts

## Evidence Artifacts

1. Postman collection: [POSTMAN_RBAC_PRIVACY_COLLECTION.json](POSTMAN_RBAC_PRIVACY_COLLECTION.json)
2. Postman environment: [POSTMAN_RBAC_PRIVACY_ENVIRONMENT.json](POSTMAN_RBAC_PRIVACY_ENVIRONMENT.json)
3. API testing reference: [API_TESTING_GUIDE.md](API_TESTING_GUIDE.md)

## RBAC and Privacy Evidence

### Test fixtures generated

- ADMIN_TOKEN: generated via Django token model
- USER_TOKEN: generated via Django token model
- PUBLIC_POST_ID: 8
- PRIVATE_POST_ID: 9
- COMMENT_ID: 2

### Captured API results

| Test | Endpoint | Expected | Actual |
|---|---|---|---|
| Non-admin delete blocked | `DELETE /posts/posts/8/delete/` (user token) | 403 | 403 |
| Admin can view private post | `GET /posts/posts/9/` (admin token) | 200 | 200 |
| Non-owner cannot view private post | `GET /posts/posts/9/` (user token) | 403 | 403 |
| Admin delete comment | `DELETE /posts/comments/2/delete/` (admin token) | 200 | 200 |
| Delete without token | `DELETE /posts/posts/8/delete/` | 401 | 401 |
| Following filter without auth | `GET /posts/feed/?filter=following` | 401 | 401 |

### Sample successful private-post response (owner/admin)

```json
{
  "id": 9,
  "content": "Evidence private post",
  "author": 9,
  "author_username": "evidence_admin",
  "privacy": "private",
  "created_at": "2026-03-30T15:14:29.006691Z",
  "like_count": 0,
  "comment_count": 0,
  "recent_comments": []
}
```

## Pagination Evidence

Request set:
1. `GET /posts/feed/?page=1&page_size=3&filter=all&sort=recent`
2. `GET /posts/feed/?page=2&page_size=3&filter=all&sort=recent`

Captured results:
- PAGE 1 IDs: `10,8,7`
- PAGE 2 IDs: `6,5,4`
- PAGE 1 metadata: `current_page=1`, `total_pages=3`, `page_size=3`

Conclusion:
1. Pagination returns correct subsets per page.
2. Adjacent pages return different IDs (no overlap in this sample).

## Cache Evidence

Procedure:
1. Triggered cache invalidation by creating a new post.
2. Called identical feed request twice.

Request:
- `GET /posts/feed/?page=1&page_size=5&filter=all&sort=recent`

Captured timing and cache status:

| Attempt | cache_status | Response Time (ms) |
|---|---|---|
| First call | miss | 34 |
| Second call | hit | 28 |

Conclusion:
1. First call repopulates cache (`miss`).
2. Immediate repeated call uses cache (`hit`).
3. Hit response is faster in this run.

## Notes

1. `manage.py check` passed after implementation.
2. Existing warnings are deprecation warnings from allauth settings and do not block runtime.
3. No automated unit tests exist yet for these new scenarios; evidence is compiled from live API execution and Postman artifacts.
