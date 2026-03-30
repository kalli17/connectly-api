import json
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger
from django.core.cache import cache
from django.db.models import Q
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.authentication import TokenAuthentication
from rest_framework.permissions import IsAuthenticated, IsAuthenticatedOrReadOnly
from rest_framework.response import Response
from rest_framework import status
from .models import User, Post, Like, Comment, Follow
from .serializers import (
    UserSerializer, PostSerializer, PostDetailSerializer,
    LikeSerializer, CommentSerializer, FollowSerializer
)


FEED_CACHE_TIMEOUT_SECONDS = 60
FEED_CACHE_VERSION_KEY = 'feed_cache_version'


def get_feed_cache_version():
    # Versioned keys let us invalidate all feed pages in O(1) by bumping one counter.
    version = cache.get(FEED_CACHE_VERSION_KEY)
    if version is None:
        version = 1
        cache.set(FEED_CACHE_VERSION_KEY, version, None)
    return version


def bump_feed_cache_version():
    version = get_feed_cache_version() + 1
    cache.set(FEED_CACHE_VERSION_KEY, version, None)
    return version


def build_feed_cache_key(user_id, filter_type, sort_order, page, page_size):
    version = get_feed_cache_version()
    return f"feed:v{version}:u{user_id}:f{filter_type}:s{sort_order}:p{page}:ps{page_size}"


def get_custom_user_from_request(request):
    if not request.user.is_authenticated:
        return None
    return User.objects.filter(email=request.user.email).first()


def is_admin(custom_user):
    return custom_user and custom_user.role == User.ROLE_ADMIN


def can_view_post(custom_user, post):
    if post.privacy == Post.PRIVACY_PUBLIC:
        return True
    if not custom_user:
        return False
    if is_admin(custom_user):
        return True
    return post.author_id == custom_user.id


# ============= User Views =============
def get_users(request):
    try:
        users = list(User.objects.values('id', 'username', 'email', 'role', 'created_at'))
        return JsonResponse(users, safe=False)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@csrf_exempt
def create_user(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            role = data.get('role', User.ROLE_USER)
            if role not in dict(User.ROLE_CHOICES):
                return JsonResponse({'error': 'Invalid role value'}, status=400)
            user = User.objects.create(username=data['username'], email=data['email'], role=role)
            return JsonResponse({'id': user.id, 'message': 'User created successfully'}, status=201)
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=400)


# ============= Post Views =============
@api_view(['GET'])
def get_posts(request):
    """Get all posts with like and comment counts"""
    try:
        current_user = get_custom_user_from_request(request)

        if current_user and is_admin(current_user):
            posts = Post.objects.all().order_by('-created_at')
        elif current_user:
            posts = Post.objects.filter(
                Q(privacy=Post.PRIVACY_PUBLIC) | Q(author=current_user)
            ).order_by('-created_at')
        else:
            posts = Post.objects.filter(privacy=Post.PRIVACY_PUBLIC).order_by('-created_at')

        serializer = PostSerializer(posts, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)
    except Exception as e:
        return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
def get_post_detail(request, post_id):
    """Get a single post with like_count, comment_count, and recent comments"""
    try:
        post = Post.objects.get(id=post_id)
        custom_user = get_custom_user_from_request(request)
        if not can_view_post(custom_user, post):
            return Response({'error': 'This post is private'}, status=status.HTTP_403_FORBIDDEN)
        serializer = PostDetailSerializer(post)
        return Response(serializer.data, status=status.HTTP_200_OK)
    except Post.DoesNotExist:
        return Response({'error': 'Post not found'}, status=status.HTTP_404_NOT_FOUND)
    except Exception as e:
        return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@csrf_exempt
def create_post(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            author = User.objects.get(id=data['author'])
            privacy = data.get('privacy', Post.PRIVACY_PUBLIC)
            if privacy not in dict(Post.PRIVACY_CHOICES):
                return JsonResponse({'error': 'Invalid privacy value'}, status=400)
            post = Post.objects.create(content=data['content'], author=author, privacy=privacy)
            bump_feed_cache_version()
            return JsonResponse({'id': post.id, 'message': 'Post created successfully'}, status=201)
        except User.DoesNotExist:
            return JsonResponse({'error': 'Author not found'}, status=404)
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=400)


# ============= Like Views =============
@api_view(['POST'])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAuthenticated])
def like_post(request, post_id):
    """Like a post - prevents duplicate likes"""
    try:
        user = get_custom_user_from_request(request)
        if not user:
            return Response({'error': 'User account not found'}, status=status.HTTP_404_NOT_FOUND)
        
        # Check if post exists
        try:
            post = Post.objects.get(id=post_id)
        except Post.DoesNotExist:
            return Response({'error': 'Post not found'}, status=status.HTTP_404_NOT_FOUND)

        if not can_view_post(user, post):
            return Response({'error': 'You cannot like a private post you cannot view'}, status=status.HTTP_403_FORBIDDEN)
        
        # Check if already liked
        existing_like = Like.objects.filter(user=user, post=post).first()
        if existing_like:
            return Response({
                'error': 'You have already liked this post',
                'like_id': existing_like.id
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Create like
        like = Like.objects.create(user=user, post=post)
        bump_feed_cache_version()
        serializer = LikeSerializer(like)
        
        return Response({
            'message': 'Post liked successfully',
            'like': serializer.data,
            'like_count': post.likes.count()
        }, status=status.HTTP_201_CREATED)
        
    except Exception as e:
        return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


# ============= Comment Views =============
@api_view(['POST'])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAuthenticated])
def comment_on_post(request, post_id):
    """Add a comment to a post"""
    try:
        data = request.data
        user = get_custom_user_from_request(request)
        if not user:
            return Response({'error': 'User account not found'}, status=status.HTTP_404_NOT_FOUND)
        
        # Validate required fields
        if 'content' not in data or not data['content'].strip():
            return Response({'error': 'Comment content is required'}, status=status.HTTP_400_BAD_REQUEST)
        
        # Check if post exists
        try:
            post = Post.objects.get(id=post_id)
        except Post.DoesNotExist:
            return Response({'error': 'Post not found'}, status=status.HTTP_404_NOT_FOUND)

        if not can_view_post(user, post):
            return Response({'error': 'You cannot comment on a private post you cannot view'}, status=status.HTTP_403_FORBIDDEN)
        
        # Create comment
        comment = Comment.objects.create(
            user=user,
            post=post,
            content=data['content']
        )
        bump_feed_cache_version()
        serializer = CommentSerializer(comment)
        
        return Response({
            'message': 'Comment added successfully',
            'comment': serializer.data,
            'comment_count': post.comments.count()
        }, status=status.HTTP_201_CREATED)
        
    except Exception as e:
        return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
def get_post_comments(request, post_id):
    """Get all comments for a post with pagination"""
    try:
        custom_user = get_custom_user_from_request(request)
        # Check if post exists
        try:
            post = Post.objects.get(id=post_id)
        except Post.DoesNotExist:
            return Response({'error': 'Post not found'}, status=status.HTTP_404_NOT_FOUND)

        if not can_view_post(custom_user, post):
            return Response({'error': 'This post is private'}, status=status.HTTP_403_FORBIDDEN)
        
        # Get comments
        comments = Comment.objects.filter(post=post).order_by('-created_at')
        
        # Pagination
        page = request.GET.get('page', 1)
        page_size = request.GET.get('page_size', 10)
        
        try:
            page_size = int(page_size)
            if page_size > 100:  # Limit max page size
                page_size = 100
        except ValueError:
            page_size = 10
        
        paginator = Paginator(comments, page_size)
        
        try:
            comments_page = paginator.page(page)
        except PageNotAnInteger:
            comments_page = paginator.page(1)
        except EmptyPage:
            comments_page = paginator.page(paginator.num_pages)
        
        serializer = CommentSerializer(comments_page, many=True)
        
        return Response({
            'post_id': post_id,
            'total_comments': paginator.count,
            'total_pages': paginator.num_pages,
            'current_page': comments_page.number,
            'page_size': page_size,
            'has_next': comments_page.has_next(),
            'has_previous': comments_page.has_previous(),
            'comments': serializer.data
        }, status=status.HTTP_200_OK)
        
    except Exception as e:
        return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


# ============= Feed Views =============
@api_view(['GET'])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAuthenticatedOrReadOnly])
def get_feed(request):
    """
    Get personalized news feed with sorting and pagination.
    
    Query Parameters:
    - page: Page number (default: 1)
    - page_size: Items per page (default: 10, max: 100)
    - filter: 'all' (default) or 'following' (posts from followed users only)
    - sort: 'recent' (default, newest first) or 'oldest' (oldest first)
    """
    try:
        # Get query parameters
        page = request.GET.get('page', 1)
        page_size = request.GET.get('page_size', 10)
        filter_type = request.GET.get('filter', 'all')
        sort_order = request.GET.get('sort', 'recent')
        
        # Validate page_size
        try:
            page_size = int(page_size)
            if page_size > 100:
                page_size = 100
            elif page_size < 1:
                page_size = 10
        except ValueError:
            page_size = 10

        if sort_order not in ['recent', 'oldest']:
            sort_order = 'recent'
        if filter_type not in ['all', 'following']:
            filter_type = 'all'

        try:
            page_number_for_key = int(page)
            if page_number_for_key < 1:
                page_number_for_key = 1
        except (TypeError, ValueError):
            page_number_for_key = 1
        
        current_user = get_custom_user_from_request(request)
        user_id = current_user.id if current_user else 0

        # User-aware key prevents serving private/role-scoped data to other users.
        cache_key = build_feed_cache_key(
            user_id=user_id,
            filter_type=filter_type,
            sort_order=sort_order,
            page=page_number_for_key,
            page_size=page_size,
        )
        cached_payload = cache.get(cache_key)
        if cached_payload is not None:
            cached_payload['cache_status'] = 'hit'
            return Response(cached_payload, status=status.HTTP_200_OK)

        # Privacy is applied before any feed filtering so no private data leaks.
        if current_user and is_admin(current_user):
            posts_query = Post.objects.all()
        elif current_user:
            posts_query = Post.objects.filter(
                Q(privacy=Post.PRIVACY_PUBLIC) | Q(author=current_user)
            )
        else:
            posts_query = Post.objects.filter(privacy=Post.PRIVACY_PUBLIC)
        
        # Apply filter if user is authenticated and wants 'following' filter
        if filter_type == 'following':
            if not request.user.is_authenticated:
                return Response({
                    'error': 'Authentication required for "following" filter'
                }, status=status.HTTP_401_UNAUTHORIZED)
            
            # Get the current user from our custom User model
            if not current_user:
                return Response({'error': 'User account not found'}, status=status.HTTP_404_NOT_FOUND)

            # Get users that the current user follows
            following_users = Follow.objects.filter(
                follower=current_user
            ).values_list('following', flat=True)

            # Include followed users' posts and current user's own posts
            posts_query = posts_query.filter(
                Q(author__in=following_users) | Q(author=current_user)
            )
        
        # Apply sorting
        if sort_order == 'oldest':
            posts_query = posts_query.order_by('created_at')
        else:  # Default to 'recent'
            posts_query = posts_query.order_by('-created_at')
        
        # Reduce N+1 queries when serializing author, likes, and comments.
        posts_query = posts_query.select_related('author').prefetch_related('likes', 'comments')
        
        # Pagination
        paginator = Paginator(posts_query, page_size)
        
        try:
            posts_page = paginator.page(page)
        except PageNotAnInteger:
            posts_page = paginator.page(1)
        except EmptyPage:
            posts_page = paginator.page(paginator.num_pages)
        
        # Serialize posts
        serializer = PostSerializer(posts_page, many=True)
        
        response_payload = {
            'total_posts': paginator.count,
            'total_pages': paginator.num_pages,
            'current_page': posts_page.number,
            'page_size': page_size,
            'has_next': posts_page.has_next(),
            'has_previous': posts_page.has_previous(),
            'filter': filter_type,
            'sort': sort_order,
            'cache_status': 'miss',
            'posts': serializer.data
        }

        cache.set(cache_key, response_payload, FEED_CACHE_TIMEOUT_SECONDS)

        return Response(response_payload, status=status.HTTP_200_OK)
        
    except Exception as e:
        return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


# ============= Follow Views =============
@api_view(['POST'])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAuthenticated])
def follow_user(request, user_id):
    """Follow a user"""
    try:
        # Get the current user - token.user is Django User, we need CustomUser
        # Find custom user by email from the authenticated Django user
        try:
            current_user = User.objects.get(email=request.user.email)
        except User.DoesNotExist:
            # If no match by email, try creating from Django user
            current_user = User.objects.create(
                username=request.user.username,
                email=request.user.email
            )
        
        # Check if user to follow exists
        try:
            user_to_follow = User.objects.get(id=user_id)
        except User.DoesNotExist:
            return Response({'error': 'User not found'}, status=status.HTTP_404_NOT_FOUND)
        
        # Prevent self-follow
        if current_user.id == user_to_follow.id:
            return Response({'error': 'You cannot follow yourself'}, status=status.HTTP_400_BAD_REQUEST)
        
        # Check if already following
        existing_follow = Follow.objects.filter(
            follower=current_user,
            following=user_to_follow
        ).first()
        
        if existing_follow:
            return Response({
                'error': 'You are already following this user',
                'follow_id': existing_follow.id
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Create follow relationship
        follow = Follow.objects.create(
            follower=current_user,
            following=user_to_follow
        )
        bump_feed_cache_version()
        serializer = FollowSerializer(follow)
        
        return Response({
            'message': f'You are now following {user_to_follow.username}',
            'follow': serializer.data
        }, status=status.HTTP_201_CREATED)
        
    except Exception as e:
        return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAuthenticated])
def unfollow_user(request, user_id):
    """Unfollow a user"""
    try:
        # Get the current user from our custom User model
        try:
            current_user = User.objects.get(email=request.user.email)
        except User.DoesNotExist:
            return Response({'error': 'User account not found'}, status=status.HTTP_404_NOT_FOUND)
        
        # Check if user to unfollow exists
        try:
            user_to_unfollow = User.objects.get(id=user_id)
        except User.DoesNotExist:
            return Response({'error': 'User not found'}, status=status.HTTP_404_NOT_FOUND)
        
        # Find follow relationship
        follow = Follow.objects.filter(
            follower=current_user,
            following=user_to_unfollow
        ).first()
        
        if not follow:
            return Response({
                'error': 'You are not following this user'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Delete follow relationship
        follow.delete()
        bump_feed_cache_version()
        
        return Response({
            'message': f'You have unfollowed {user_to_unfollow.username}'
        }, status=status.HTTP_200_OK)
        
    except Exception as e:
        return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
def get_user_followers(request, user_id):
    """Get a user's followers"""
    try:
        try:
            user = User.objects.get(id=user_id)
        except User.DoesNotExist:
            return Response({'error': 'User not found'}, status=status.HTTP_404_NOT_FOUND)
        
        followers = Follow.objects.filter(following=user)
        serializer = FollowSerializer(followers, many=True)
        
        return Response({
            'user_id': user_id,
            'username': user.username,
            'follower_count': followers.count(),
            'followers': serializer.data
        }, status=status.HTTP_200_OK)
        
    except Exception as e:
        return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
def get_user_following(request, user_id):
    """Get users that a user is following"""
    try:
        try:
            user = User.objects.get(id=user_id)
        except User.DoesNotExist:
            return Response({'error': 'User not found'}, status=status.HTTP_404_NOT_FOUND)
        
        following = Follow.objects.filter(follower=user)
        serializer = FollowSerializer(following, many=True)
        
        return Response({
            'user_id': user_id,
            'username': user.username,
            'following_count': following.count(),
            'following': serializer.data
        }, status=status.HTTP_200_OK)
        
    except Exception as e:
        return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['DELETE'])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAuthenticated])
def delete_post(request, post_id):
    """Delete a post (admin only)"""
    try:
        custom_user = get_custom_user_from_request(request)
        if not is_admin(custom_user):
            return Response({'error': 'Admin role required'}, status=status.HTTP_403_FORBIDDEN)

        try:
            post = Post.objects.get(id=post_id)
        except Post.DoesNotExist:
            return Response({'error': 'Post not found'}, status=status.HTTP_404_NOT_FOUND)

        post.delete()
        bump_feed_cache_version()
        return Response({'message': 'Post deleted successfully'}, status=status.HTTP_200_OK)
    except Exception as e:
        return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['DELETE'])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAuthenticated])
def delete_comment(request, comment_id):
    """Delete a comment (admin only)"""
    try:
        custom_user = get_custom_user_from_request(request)
        if not is_admin(custom_user):
            return Response({'error': 'Admin role required'}, status=status.HTTP_403_FORBIDDEN)

        try:
            comment = Comment.objects.get(id=comment_id)
        except Comment.DoesNotExist:
            return Response({'error': 'Comment not found'}, status=status.HTTP_404_NOT_FOUND)

        comment.delete()
        bump_feed_cache_version()
        return Response({'message': 'Comment deleted successfully'}, status=status.HTTP_200_OK)
    except Exception as e:
        return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

