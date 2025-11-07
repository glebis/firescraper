"""
Posts endpoints for reading and updating social media posts
"""
from fastapi import APIRouter, HTTPException, Path, Body
from typing import List, Literal
from models import PostsResponse, Post
from services import FileService

router = APIRouter()

@router.get("/{post_type}/dates", response_model=List[str])
async def get_post_dates(
    post_type: Literal["long", "short"] = Path(..., description="Type of posts: long or short")
):
    """Get all available dates with posts of specified type"""
    try:
        dates = FileService.get_available_post_dates(post_type)
        return dates
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error reading post dates: {str(e)}")

@router.get("/{post_type}/{date}", response_model=PostsResponse)
async def get_posts(
    post_type: Literal["long", "short"] = Path(..., description="Type of posts: long or short"),
    date: str = Path(..., description="Date in YYYY-MM-DD format")
):
    """Get all posts for a specific date and type"""
    try:
        posts = FileService.parse_posts_file(post_type, date)
        if not posts:
            raise HTTPException(
                status_code=404,
                detail=f"No {post_type} posts found for date {date}"
            )

        return PostsResponse(date=date, type=post_type, posts=posts)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error reading posts: {str(e)}")

@router.put("/{post_type}/{date}", response_model=dict)
async def update_posts(
    post_type: Literal["long", "short"] = Path(..., description="Type of posts: long or short"),
    date: str = Path(..., description="Date in YYYY-MM-DD format"),
    posts: List[Post] = Body(..., description="Updated posts")
):
    """Update posts for a specific date and type"""
    try:
        success = FileService.update_posts_file(post_type, date, posts)
        if not success:
            raise HTTPException(status_code=500, detail="Failed to update posts file")

        return {
            "status": "success",
            "message": f"Updated {len(posts)} {post_type} posts"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error updating posts: {str(e)}")

@router.delete("/{post_type}/{date}")
async def delete_post(
    post_type: Literal["long", "short"] = Path(..., description="Type of posts: long or short"),
    date: str = Path(..., description="Date in YYYY-MM-DD format"),
    theme: str = Body(..., embed=True, description="Theme of post to delete")
):
    """Delete a specific post by theme"""
    try:
        posts = FileService.parse_posts_file(post_type, date)
        filtered_posts = [post for post in posts if post.theme != theme]

        if len(filtered_posts) == len(posts):
            raise HTTPException(status_code=404, detail="Post not found")

        FileService.update_posts_file(post_type, date, filtered_posts)
        return {"status": "success", "message": "Post deleted"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error deleting post: {str(e)}")
