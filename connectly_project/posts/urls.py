from django.urls import path
from . import views
from . import auth_views


urlpatterns = [
    # Authentication endpoints
    path('auth/google/login/', auth_views.google_login, name='google_login'),
    path('auth/logout/', auth_views.logout_view, name='logout'),
    path('auth/user/', auth_views.current_user, name='current_user'),
    
    # User endpoints
    path('users/', views.get_users, name='get_users'),
    path('users/create/', views.create_user, name='create_user'),
    
    # Post endpoints
    path('posts/', views.get_posts, name='get_posts'),
    path('posts/create/', views.create_post, name='create_post'),
    path('posts/<int:post_id>/', views.get_post_detail, name='get_post_detail'),
    path('posts/<int:post_id>/delete/', views.delete_post, name='delete_post'),
    
    # Like endpoint
    path('posts/<int:post_id>/like/', views.like_post, name='like_post'),
    
    # Comment endpoints
    path('posts/<int:post_id>/comment/', views.comment_on_post, name='comment_on_post'),
    path('posts/<int:post_id>/comments/', views.get_post_comments, name='get_post_comments'),
    path('comments/<int:comment_id>/delete/', views.delete_comment, name='delete_comment'),
    
    # Feed endpoint
    path('feed/', views.get_feed, name='get_feed'),
    
    # Follow endpoints
    path('users/<int:user_id>/follow/', views.follow_user, name='follow_user'),
    path('users/<int:user_id>/unfollow/', views.unfollow_user, name='unfollow_user'),
    path('users/<int:user_id>/followers/', views.get_user_followers, name='get_user_followers'),
    path('users/<int:user_id>/following/', views.get_user_following, name='get_user_following'),
]