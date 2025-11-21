"""
Course/Environment endpoints for InfraDeck API.

This module provides REST endpoints for managing environments, services, and configurations.
All endpoints return JSON responses with appropriate HTTP status codes.
"""

from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from db.models import Course, Lesson, Module, get_db_session
from security.auth import get_current_user

router = APIRouter()


class CourseResponse(BaseModel):
    """Course response model."""

    id: int
    title: str
    description: Optional[str] = None
    tags: Optional[str] = None
    module_count: int = 0
    lesson_count: int = 0

    class Config:
        """Pydantic config."""

        from_attributes = True


class ModuleResponse(BaseModel):
    """Module response model."""

    id: int
    course_id: int
    title: str
    order: int
    lesson_count: int = 0

    class Config:
        """Pydantic config."""

        from_attributes = True


class LessonResponse(BaseModel):
    """Lesson response model."""

    id: int
    module_id: int
    title: str
    slug: str
    summary: Optional[str] = None
    tags: Optional[str] = None
    file_path: str

    class Config:
        """Pydantic config."""

        from_attributes = True


class LessonDetailResponse(LessonResponse):
    """Detailed lesson response model."""

    content: Optional[str] = None
    html_content: Optional[str] = None


@router.get("", response_model=List[CourseResponse])
async def list_courses(
    skip: int = Query(0, ge=0, description="Number of records to skip"),
    limit: int = Query(100, ge=1, le=1000, description="Maximum number of records to return"),
    db: Session = Depends(get_db_session),
) -> List[CourseResponse]:
    """
    List all courses.

    Args:
        skip: Number of records to skip (pagination)
        limit: Maximum number of records to return
        db: Database session

    Returns:
        List of courses
    """
    courses = (
        db.query(Course)
        .order_by(Course.title)
        .offset(skip)
        .limit(limit)
        .all()
    )

    result = []
    for course in courses:
        module_count = db.query(Module).filter(
            Module.course_id == course.id
        ).count()
        lesson_count = (
            db.query(Lesson)
            .join(Module)
            .filter(Module.course_id == course.id)
            .count()
        )

        result.append(
            CourseResponse(
                id=course.id,
                title=course.title,
                description=course.description,
                tags=course.tags,
                module_count=module_count,
                lesson_count=lesson_count,
            )
        )

    return result


@router.get("/{course_id}", response_model=CourseResponse)
async def get_course(course_id: int, db: Session = Depends(get_db_session)) -> CourseResponse:
    """
    Get course by ID.

    Args:
        course_id: Course ID

    Returns:
        Course details

    Raises:
        HTTPException: If course not found
    """
    course = db.query(Course).filter(Course.id == course_id).first()

    if not course:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Course with ID {course_id} not found",
        )

    module_count = db.query(Module).filter(
        Module.course_id == course.id
    ).count()
    lesson_count = (
        db.query(Lesson)
        .join(Module)
        .filter(Module.course_id == course.id)
        .count()
    )

    return CourseResponse(
        id=course.id,
        title=course.title,
        description=course.description,
        tags=course.tags,
        module_count=module_count,
        lesson_count=lesson_count,
    )


@router.get("/{course_id}/modules", response_model=List[ModuleResponse])
async def list_course_modules(course_id: int, db: Session = Depends(get_db_session)) -> List[ModuleResponse]:
    """
    List modules for a course.

    Args:
        course_id: Course ID

    Returns:
        List of modules

    Raises:
        HTTPException: If course not found
    """
    # Verify course exists
    course = db.query(Course).filter(Course.id == course_id).first()
    if not course:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Course with ID {course_id} not found",
        )

    modules = (
        db.query(Module)
        .filter(Module.course_id == course_id)
        .order_by(Module.order, Module.title)
        .all()
    )

    result = []
    for module in modules:
        lesson_count = db.query(Lesson).filter(
            Lesson.module_id == module.id
        ).count()

        result.append(
            ModuleResponse(
                id=module.id,
                course_id=module.course_id,
                title=module.title,
                order=module.order,
                lesson_count=lesson_count,
            )
        )

    return result


@router.get("/{course_id}/lessons", response_model=List[LessonResponse])
async def list_course_lessons(course_id: int, db: Session = Depends(get_db_session)) -> List[LessonResponse]:
    """
    List all lessons for a course.

    Args:
        course_id: Course ID

    Returns:
        List of lessons

    Raises:
        HTTPException: If course not found
    """
    # Verify course exists
    course = db.query(Course).filter(Course.id == course_id).first()
    if not course:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Course with ID {course_id} not found",
        )

    lessons = (
        db.query(Lesson)
        .join(Module)
        .filter(Module.course_id == course_id)
        .order_by(Lesson.title)
        .all()
    )

    return [
        LessonResponse(
            id=lesson.id,
            module_id=lesson.module_id,
            title=lesson.title,
            slug=lesson.slug,
            summary=lesson.summary,
            tags=lesson.tags,
            file_path=lesson.file_path,
        )
        for lesson in lessons
    ]


@router.get(
    "/{course_id}/lessons/{lesson_id}",
    response_model=LessonDetailResponse,
)
async def get_course_lesson(
    course_id: int, lesson_id: int, current_user: dict = Depends(get_current_user), db: Session = Depends(get_db_session)
) -> LessonDetailResponse:
    """
    Get detailed lesson information (requires authentication).

    Args:
        course_id: Course ID
        lesson_id: Lesson ID
        current_user: Current authenticated user

    Returns:
        Detailed lesson information

    Raises:
        HTTPException: If course or lesson not found
    """
    # Verify course exists
    course = db.query(Course).filter(Course.id == course_id).first()
    if not course:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Course with ID {course_id} not found",
        )

    # Get lesson
    lesson = (
        db.query(Lesson)
        .join(Module)
        .filter(Module.course_id == course_id, Lesson.id == lesson_id)
        .first()
    )

    if not lesson:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Lesson with ID {lesson_id} not found in course {course_id}",
        )

    return LessonDetailResponse(
        id=lesson.id,
        module_id=lesson.module_id,
        title=lesson.title,
        slug=lesson.slug,
        summary=lesson.summary,
        tags=lesson.tags,
        file_path=lesson.file_path,
        content=lesson.content,
        html_content=lesson.html_content,
    )

