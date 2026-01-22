# Google OAuth Setup and Testing Guide

## Prerequisites

Before you can test Google OAuth, you need to:

1. ✅ Install required packages (already done)
2. ⚙️ Set up Google Cloud Console
3. 🔑 Configure your Django application
4. 🧪 Test the OAuth flow

---

## Part 1: Google Cloud Console Setup

### Step 1: Create a Google Cloud Project

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Click "Select a project" → "New Project"
3. Enter project name: `Connectly API`
4. Click "Create"

### Step 2: Enable Google APIs

1. In the left sidebar, go to "APIs & Services" → "Library"
2. Search for "Google+ API"
3. Click on it and press "Enable"

### Step 3: Create OAuth 2.0 Credentials

1. Go to "APIs & Services" → "Credentials"
2. Click "Create Credentials" → "OAuth client ID"
3. If prompted, configure the OAuth consent screen first:
   - Click "Configure Consent Screen"
   - Choose "External" (unless you have a Google Workspace)
   - Fill in required fields:
     - App name: `Connectly API`
     - User support email: your email
     - Developer contact: your email
   - Click "Save and Continue"
   - Skip "Scopes" for now (click "Save and Continue")
   - Add test users (your Gmail account)
   - Click "Save and Continue"

4. Now create OAuth client ID:
   - Application type: "Web application"
   - Name: `Connectly Web Client`
   - Authorized JavaScript origins:
     - `http://localhost:8000`
     - `http://localhost:3000` (if using React/frontend)
   - Authorized redirect URIs:
     - `http://localhost:8000/accounts/google/login/callback/`
   - Click "Create"

5. **Copy your credentials:**
   - Client ID: `xxxxx.apps.googleusercontent.com`
   - Client Secret: `xxxxx`

---

## Part 2: Configure Django Application

### Update settings.py

Open `connectly_project/settings.py` and update these values:

```python
# Find this section (around line 120):
SOCIALACCOUNT_PROVIDERS = {
    'google': {
        'SCOPE': [
            'profile',
            'email',
        ],
        'AUTH_PARAMS': {
            'access_type': 'online',
        },
        'APP': {
            'client_id': 'YOUR_GOOGLE_CLIENT_ID',  # Replace this
            'secret': 'YOUR_GOOGLE_CLIENT_SECRET',  # Replace this
            'key': ''
        }
    }
}
```

Replace:
- `YOUR_GOOGLE_CLIENT_ID` with your actual Client ID
- `YOUR_GOOGLE_CLIENT_SECRET` with your actual Client Secret

### Update auth_views.py

Open `posts/auth_views.py` and update line 49:

```python
# Find this line (around line 49):
CLIENT_ID = 'YOUR_GOOGLE_CLIENT_ID'

# Replace with your actual Client ID:
CLIENT_ID = 'xxxxx.apps.googleusercontent.com'
```

---

## Part 3: Run Migrations

In your terminal:

```powershell
cd connectly_project
python manage.py makemigrations
python manage.py migrate
```

This will create the necessary database tables for:
- `authtoken_token` - Authentication tokens
- `socialaccount_socialaccount` - Google account links
- `socialaccount_socialapp` - Social app configuration
- `django_site` - Site framework

---

## Part 4: Start the Server

```powershell
python manage.py runserver
```

---

## Part 5: Testing with Postman

### Important Note About Google Tokens

For testing, you have two options:

#### Option A: Use Google OAuth Playground (Recommended for Testing)

1. Go to [Google OAuth 2.0 Playground](https://developers.google.com/oauthplayground/)
2. Click the gear icon (⚙️) in the top right
3. Check "Use your own OAuth credentials"
4. Enter your Client ID and Client Secret
5. In "Step 1", select:
   - `https://www.googleapis.com/auth/userinfo.email`
   - `https://www.googleapis.com/auth/userinfo.profile`
6. Click "Authorize APIs"
7. Sign in with your Google account
8. Click "Exchange authorization code for tokens"
9. Copy the `id_token` value (not the access_token!)

#### Option B: Create a Simple Frontend (For Production)

You'll need to create an HTML file with Google Sign-In button:

```html
<!DOCTYPE html>
<html>
<head>
    <title>Google OAuth Test</title>
    <script src="https://accounts.google.com/gsi/client" async defer></script>
</head>
<body>
    <div id="g_id_onload"
         data-client_id="YOUR_CLIENT_ID"
         data-callback="handleCredentialResponse">
    </div>
    <div class="g_id_signin" data-type="standard"></div>

    <script>
        function handleCredentialResponse(response) {
            console.log("ID Token: " + response.credential);
            // This is your Google ID token - use it in Postman
        }
    </script>
</body>
</html>
```

---

### Test 1: Google OAuth Login (New User)

**POST** `http://localhost:8000/posts/auth/google/login/`

**Headers:**
```
Content-Type: application/json
```

**Body (raw JSON):**
```json
{
    "token": "<paste_your_google_id_token_here>"
}
```

**Expected Response (201 Created):**
```json
{
    "token": "9944b09199c62bcf9418ad846dd0e4bbdfc6ee4b",
    "user": {
        "id": 1,
        "username": "john_doe",
        "email": "john@gmail.com",
        "created_at": "2026-01-22T12:00:00Z"
    },
    "created": true,
    "message": "Account created and logged in"
}
```

✅ **What Happened:**
- Token verified with Google
- New Django User created
- New CustomUser created
- SocialAccount link created
- Auth token generated

**Postman Test Script:**
```javascript
pm.test("Status code is 201", function () {
    pm.response.to.have.status(201);
});

pm.test("Returns auth token", function () {
    var jsonData = pm.response.json();
    pm.expect(jsonData).to.have.property('token');
    pm.environment.set("auth_token", jsonData.token);
});

pm.test("User was created", function () {
    var jsonData = pm.response.json();
    pm.expect(jsonData.created).to.be.true;
});
```

---

### Test 2: Google OAuth Login (Returning User)

**POST** `http://localhost:8000/posts/auth/google/login/`

Use the same Google token again (or get a new one from the same Google account)

**Expected Response (200 OK):**
```json
{
    "token": "9944b09199c62bcf9418ad846dd0e4bbdfc6ee4b",
    "user": {
        "id": 1,
        "username": "john_doe",
        "email": "john@gmail.com",
        "created_at": "2026-01-22T12:00:00Z"
    },
    "created": false,
    "message": "Login successful"
}
```

✅ **What Happened:**
- Token verified with Google
- Existing user found by Google UID
- Same auth token returned
- No new user created

---

### Test 3: Get Current User

**GET** `http://localhost:8000/posts/auth/user/`

**Headers:**
```
Authorization: Token 9944b09199c62bcf9418ad846dd0e4bbdfc6ee4b
Content-Type: application/json
```

**Expected Response (200 OK):**
```json
{
    "id": 1,
    "username": "john_doe",
    "email": "john@gmail.com",
    "created_at": "2026-01-22T12:00:00Z",
    "is_authenticated": true
}
```

**Postman Test Script:**
```javascript
pm.test("Status code is 200", function () {
    pm.response.to.have.status(200);
});

pm.test("User is authenticated", function () {
    var jsonData = pm.response.json();
    pm.expect(jsonData.is_authenticated).to.be.true;
});
```

---

### Test 4: Use Auth Token for Protected Actions

**POST** `http://localhost:8000/posts/posts/1/like/`

**Headers:**
```
Authorization: Token 9944b09199c62bcf9418ad846dd0e4bbdfc6ee4b
Content-Type: application/json
```

**Body:**
```json
{
    "user": 1
}
```

**Expected Response (201 Created):**
```json
{
    "message": "Post liked successfully",
    "like": {
        "id": 1,
        "user": 1,
        "username": "john_doe",
        "post": 1,
        "created_at": "2026-01-22T12:05:00Z"
    },
    "like_count": 1
}
```

✅ **Token authentication works!**

---

### Test 5: Logout

**POST** `http://localhost:8000/posts/auth/logout/`

**Headers:**
```
Authorization: Token 9944b09199c62bcf9418ad846dd0e4bbdfc6ee4b
Content-Type: application/json
```

**Expected Response (200 OK):**
```json
{
    "message": "Successfully logged out"
}
```

✅ **Token deleted from database**

---

## Error Cases to Test

### Test 6: Invalid Google Token

**POST** `http://localhost:8000/posts/auth/google/login/`

**Body:**
```json
{
    "token": "invalid_token_12345"
}
```

**Expected Response (401 Unauthorized):**
```json
{
    "error": "Invalid Google token",
    "details": "Token verification failed"
}
```

---

### Test 7: Missing Token

**POST** `http://localhost:8000/posts/auth/google/login/`

**Body:**
```json
{}
```

**Expected Response (400 Bad Request):**
```json
{
    "error": "Google token is required"
}
```

---

### Test 8: Expired Google Token

**POST** `http://localhost:8000/posts/auth/google/login/`

**Body:**
```json
{
    "token": "<expired_google_token>"
}
```

**Expected Response (401 Unauthorized):**
```json
{
    "error": "Invalid Google token",
    "details": "Token expired"
}
```

---

### Test 9: Accessing Protected Endpoint Without Token

**POST** `http://localhost:8000/posts/posts/1/like/`

**No Authorization header**

**Body:**
```json
{
    "user": 1
}
```

**Expected Response (401 Unauthorized):**
```json
{
    "detail": "Authentication credentials were not provided."
}
```

---

### Test 10: Accessing Protected Endpoint With Invalid Token

**GET** `http://localhost:8000/posts/auth/user/`

**Headers:**
```
Authorization: Token invalid_token_here
```

**Expected Response (401 Unauthorized):**
```json
{
    "detail": "Invalid token."
}
```

---

## Postman Collection Setup

### Environment Variables

Create a Postman environment with these variables:

```
base_url = http://localhost:8000
auth_token = (will be set automatically after login)
google_token = (paste your Google ID token here)
```

### Pre-request Script (for authenticated requests)

```javascript
// Automatically add auth token to requests
if (pm.environment.get("auth_token")) {
    pm.request.headers.add({
        key: 'Authorization',
        value: 'Token ' + pm.environment.get("auth_token")
    });
}
```

---

## Troubleshooting

### Issue: "Invalid Google token"

**Causes:**
1. Token has expired (Google tokens expire after 1 hour)
2. Wrong CLIENT_ID in verification
3. Token is access_token instead of id_token

**Solution:**
- Get a fresh token from Google OAuth Playground
- Make sure you're using the `id_token`, not `access_token`
- Verify CLIENT_ID matches in settings.py and auth_views.py

---

### Issue: "Email not provided by Google"

**Cause:** Email scope not included in token

**Solution:**
- In OAuth Playground, make sure you selected email scope
- Check that `email` is in SCOPE in settings.py

---

### Issue: "Token verification failed"

**Causes:**
1. Network connection issues
2. Google API services down
3. Invalid CLIENT_ID configuration

**Solution:**
- Check internet connection
- Verify CLIENT_ID and CLIENT_SECRET are correct
- Try regenerating credentials in Google Cloud Console

---

### Issue: Database error when creating user

**Cause:** Migrations not run or missing allauth tables

**Solution:**
```powershell
python manage.py makemigrations
python manage.py migrate
```

---

## Security Best Practices

### Production Checklist

- [ ] Use HTTPS only (no HTTP)
- [ ] Store CLIENT_SECRET in environment variables
- [ ] Enable token expiration
- [ ] Implement rate limiting on auth endpoints
- [ ] Add logging for authentication attempts
- [ ] Validate redirect URIs strictly
- [ ] Use secure cookies for token storage
- [ ] Implement CORS properly
- [ ] Add CSP headers
- [ ] Regular security audits

### Environment Variables (Production)

```python
# settings.py
import os

SOCIALACCOUNT_PROVIDERS = {
    'google': {
        'APP': {
            'client_id': os.environ.get('GOOGLE_CLIENT_ID'),
            'secret': os.environ.get('GOOGLE_CLIENT_SECRET'),
        }
    }
}
```

---

## Testing Checklist

- [ ] New user login with Google
- [ ] Returning user login with Google
- [ ] Get current user info
- [ ] Use token for protected actions
- [ ] Logout
- [ ] Invalid token error
- [ ] Missing token error
- [ ] Expired token error
- [ ] Access without authentication
- [ ] Link existing email to Google account

---

## Next Steps

### Optional Enhancements

1. **Profile Pictures**
   - Store Google profile picture URL
   - Display in user profiles
   - Upload custom pictures to Cloudinary

2. **Token Refresh**
   - Implement token expiration
   - Auto-refresh mechanism
   - Refresh token endpoint

3. **Multiple OAuth Providers**
   - Add Facebook login
   - Add GitHub login
   - Add Twitter login

4. **Enhanced User Profiles**
   - Bio field
   - Location
   - Website URL
   - Social links

5. **Email Notifications**
   - Welcome email on signup
   - Password reset (for non-OAuth users)
   - Activity notifications

---

## Quick Start Summary

1. **Setup Google Cloud:**
   - Create project
   - Enable Google+ API
   - Create OAuth credentials
   - Copy Client ID and Secret

2. **Configure Django:**
   - Update settings.py with credentials
   - Update auth_views.py with Client ID

3. **Run Migrations:**
   ```powershell
   python manage.py migrate
   ```

4. **Get Google Token:**
   - Use Google OAuth Playground
   - Copy ID token

5. **Test in Postman:**
   - POST to `/posts/auth/google/login/`
   - Use returned token for other requests

**That's it! You now have Google OAuth integrated! 🎉**
