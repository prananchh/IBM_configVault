"""
Search endpoints for InfraDeck API.

This module provides search functionality across indexed configurations.
Includes both public and protected (authenticated) search endpoints.
"""

from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy import or_
from sqlalchemy.orm import Session

from db.models import Course, Lesson, Module, get_db_session
from security.auth import get_current_user
from security.validation import validate_search_query

router = APIRouter()


class SearchResultResponse(BaseModel):
    """Search result response model."""

    id: int
    title: str
    slug: str
    summary: Optional[str] = None
    tags: Optional[str] = None
    course_title: Optional[str] = None
    module_title: Optional[str] = None
    file_path: str

    class Config:
        """Pydantic config."""

        from_attributes = True


@router.get("", response_model=List[SearchResultResponse])
async def search_lessons(
    query: str = Query(..., min_length=1, max_length=200, description="Search query"),
    skip: int = Query(0, ge=0, description="Number of records to skip"),
    limit: int = Query(20, ge=1, le=100, description="Maximum number of records to return"),
    db: Session = Depends(get_db_session),
) -> List[SearchResultResponse]:
    """
    Search lessons by keyword.

    Searches across lesson titles, summaries, content, and tags.

    Args:
        query: Search query string (validated for security)
        skip: Number of records to skip (pagination)
        limit: Maximum number of records to return
        db: Database session

    Returns:
        List of matching lessons

    Raises:
        HTTPException: If query is invalid
    """
    try:
        # Validate and sanitize search query
        # This prevents SQL injection and XSS attacks
        validated_query = validate_search_query(query)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )

    # Search across lessons
    # Using SQLAlchemy LIKE queries (safe - parameterized)
    # In production, consider full-text search (PostgreSQL tsvector, Elasticsearch, etc.)
    search_term = f"%{validated_query}%"

    lessons = (
        db.query(Lesson)
        .filter(
            or_(
                Lesson.title.ilike(search_term),
                Lesson.summary.ilike(search_term),
                Lesson.content.ilike(search_term),
                Lesson.tags.ilike(search_term),
            )
        )
        .offset(skip)
        .limit(limit)
        .all()
    )

    # Get course and module information for each lesson
    result = []
    for lesson in lessons:
        module = db.query(Module).filter(Module.id == lesson.module_id).first()
        course = (
            db.query(Course).filter(Course.id == module.course_id).first()
            if module
            else None
        )

        result.append(
            SearchResultResponse(
                id=lesson.id,
                title=lesson.title,
                slug=lesson.slug,
                summary=lesson.summary,
                tags=lesson.tags,
                course_title=course.title if course else None,
                module_title=module.title if module else None,
                file_path=lesson.file_path,
            )
        )

    return result


@router.get(
    "/protected",
    response_model=List[SearchResultResponse],
    dependencies=[Depends(get_current_user)],
)
async def search_lessons_protected(
    query: str = Query(..., min_length=1, max_length=200, description="Search query"),
    include_content: bool = Query(False, description="Include full content in results"),
    skip: int = Query(0, ge=0, description="Number of records to skip"),
    limit: int = Query(20, ge=1, le=100, description="Maximum number of records to return"),
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> List[SearchResultResponse]:
    """
    Protected search endpoint (requires authentication).

    This endpoint includes additional features like content search.

    Args:
        query: Search query string
        include_content: Include full content in search (slower but more thorough)
        skip: Number of records to skip
        limit: Maximum number of records to return
        current_user: Current authenticated user
        db: Database session

    Returns:
        List of matching lessons

    Raises:
        HTTPException: If query is invalid
    """
    try:
        validated_query = validate_search_query(query)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )

    search_term = f"%{validated_query}%"

    # Build query with optional content search
    query_filter = or_(
        Lesson.title.ilike(search_term),
        Lesson.summary.ilike(search_term),
        Lesson.tags.ilike(search_term),
    )

    if include_content:
        query_filter = or_(query_filter, Lesson.content.ilike(search_term))

    lessons = (
        db.query(Lesson)
        .filter(query_filter)
        .offset(skip)
        .limit(limit)
        .all()
    )

    result = []
    for lesson in lessons:
        module = db.query(Module).filter(Module.id == lesson.module_id).first()
        course = (
            db.query(Course).filter(Course.id == module.course_id).first()
            if module
            else None
        )

        result.append(
            SearchResultResponse(
                id=lesson.id,
                title=lesson.title,
                slug=lesson.slug,
                summary=lesson.summary,
                tags=lesson.tags,
                course_title=course.title if course else None,
                module_title=module.title if module else None,
                file_path=lesson.file_path,
            )
        )

    return result

