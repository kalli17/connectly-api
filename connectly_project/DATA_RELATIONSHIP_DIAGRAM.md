# Data Relationship Diagram (ER Diagram)

## Entity Relationship Overview

```
┌─────────────────┐
│      User       │◄────────────────────────────────┐
├─────────────────┤                                 │
│ • id (PK)       │                                 │
│ • username      │                                 │
│ • email         │                                 │
│ • created_at    │                                 │
└────────┬────────┘                                 │
         │                                          │
         │ 1:N (author)                             │
         │                                          │
         ├──────────────────────────────────┐      │
         │                                  │      │
         │ 1:N (likes)                      │      │ 1:N (comments)
         │                                  │      │
┌────────▼────────┐                ┌───────▼──────┴─┐
│      Post       │                │     Like       │
├─────────────────┤                ├────────────────┤
│ • id (PK)       │◄───────────────┤ • id (PK)      │
│ • content       │    N:1 (post)  │ • user_id (FK) │
│ • author_id(FK) │                │ • post_id (FK) │
│ • created_at    │                │ • created_at   │
└────────┬────────┘                └────────────────┘
         │                         
         │ 1:N (comments)
         │
┌────────▼────────┐                ┌────────────────┐
│    Comment      │                │     Follow     │
├─────────────────┤                ├────────────────┤
│ • id (PK)       │                │ • id (PK)      │
│ • user_id (FK)  │                │ • follower(FK) │───┐
│ • post_id (FK)  │                │ • following(FK)│───┤
│ • content       │                │ • created_at   │   │
│ • created_at    │                └────────────────┘   │
└─────────────────┘                         │           │
                                            └───────────┘
                                            Both FKs reference User
                                            (self-referential relationship)
```

## Relationships Detailed

### 1. User → Post (One-to-Many)
- **Relationship**: A User can create multiple Posts
- **Foreign Key**: `Post.author` references `User.id`
- **Cascade**: When a User is deleted, all their Posts are deleted

### 2. User → Like (One-to-Many)
- **Relationship**: A User can like multiple Posts
- **Foreign Key**: `Like.user` references `User.id`
- **Cascade**: When a User is deleted, all their Likes are deleted
- **Constraint**: Unique together (user, post) - prevents duplicate likes

### 3. Post → Like (One-to-Many)
- **Relationship**: A Post can have multiple Likes
- **Foreign Key**: `Like.post` references `Post.id`
- **Cascade**: When a Post is deleted, all its Likes are deleted

### 4. User → Comment (One-to-Many)
- **Relationship**: A User can write multiple Comments
- **Foreign Key**: `Comment.user` references `User.id`
- **Cascade**: When a User is deleted, all their Comments are deleted

### 5. Post → Comment (One-to-Many)
- **Relationship**: A Post can have multiple Comments
- **Foreign Key**: `Comment.post` references `Post.id`
- **Cascade**: When a Post is deleted, all its Comments are deleted

### 6. User → Follow (Self-Referential Many-to-Many)
- **Relationship**: A User can follow multiple Users, and be followed by multiple Users
- **Foreign Keys**: 
  - `Follow.follower` references `User.id` (the user who follows)
  - `Follow.following` references `User.id` (the user being followed)
- **Cascade**: When a User is deleted, all Follow relationships involving them are deleted
- **Constraint**: Unique together (follower, following) - prevents duplicate follows
- **Related Names**:
  - `User.following` - QuerySet of Follow objects for users this user follows
  - `User.followers` - QuerySet of Follow objects for users following this user

## Key Features

### Unique Constraints
- **User**: `username` and `email` must be unique
- **Like**: Combination of `user` and `post` must be unique (prevents multiple likes)
- **Follow**: Combination of `follower` and `following` must be unique (prevents duplicate follows)

### Ordering
- **Like**: Default ordering by `-created_at` (newest first)
- **Comment**: Default ordering by `-created_at` (newest first)
- **Follow**: Default ordering by `-created_at` (newest first)

### Related Names
- `User.likes` - Get all likes by this user
- `User.comments` - Get all comments by this user
- `Post.likes` - Get all likes on this post
- `Post.comments` - Get all comments on this post

## Cardinality Summary

| Relationship | From | To | Type | Description |
|--------------|------|----|----|-------------|
| Author | User | Post | 1:N | One user authors many posts |
| Liker | User | Like | 1:N | One user can like many posts |
| Liked Post | Post | Like | 1:N | One post can have many likes |
| Commenter | User | Comment | 1:N | One user can write many comments |
| Commented Post | Post | Comment | 1:N | One post can have many comments |
