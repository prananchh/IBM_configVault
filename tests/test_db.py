"""Tests for database models and queries."""

import pytest
from datetime import datetime

from db.models import Course, Lesson, Module


def test_create_course(test_db):
    """Test creating a course."""
    course = Course(
        title="Python Basics",
        description="Introduction to Python",
        tags="python,programming",
    )
    test_db.add(course)
    test_db.commit()

    assert course.id is not None
    assert course.title == "Python Basics"
    assert course.description == "Introduction to Python"
    assert course.tags == "python,programming"


def test_create_module(test_db):
    """Test creating a module."""
    course = Course(title="Test Course", description="Test")
    test_db.add(course)
    test_db.flush()

    module = Module(
        course_id=course.id,
        title="Test Module",
        order=1,
    )
    test_db.add(module)
    test_db.commit()

    assert module.id is not None
    assert module.course_id == course.id
    assert module.title == "Test Module"
    assert module.order == 1


def test_create_lesson(test_db):
    """Test creating a lesson."""
    course = Course(title="Test Course", description="Test")
    test_db.add(course)
    test_db.flush()

    module = Module(course_id=course.id, title="Test Module", order=1)
    test_db.add(module)
    test_db.flush()

    lesson = Lesson(
        module_id=module.id,
        title="Test Lesson",
        slug="test-lesson",
        file_path="/test/lesson.md",
        summary="A test lesson",
        content="# Test",
        html_content="<h1>Test</h1>",
        tags="test",
    )
    test_db.add(lesson)
    test_db.commit()

    assert lesson.id is not None
    assert lesson.module_id == module.id
    assert lesson.title == "Test Lesson"
    assert lesson.slug == "test-lesson"


def test_course_relationships(test_db):
    """Test course relationships with modules and lessons."""
    course = Course(title="Test Course", description="Test")
    test_db.add(course)
    test_db.flush()

    module = Module(course_id=course.id, title="Test Module", order=1)
    test_db.add(module)
    test_db.flush()

    lesson = Lesson(
        module_id=module.id,
        title="Test Lesson",
        slug="test-lesson",
        file_path="/test/lesson.md",
        summary="Test",
    )
    test_db.add(lesson)
    test_db.commit()

    # Test relationships
    assert len(course.modules) == 1
    assert course.modules[0].title == "Test Module"
    assert len(module.lessons) == 1
    assert module.lessons[0].title == "Test Lesson"


def test_query_course_by_id(test_db, sample_course):
    """Test querying a course by ID."""
    course = test_db.query(Course).filter(Course.id == sample_course.id).first()

    assert course is not None
    assert course.title == "Test Course"


def test_query_lessons_by_keyword(test_db, sample_course):
    """Test searching lessons by keyword."""
    from sqlalchemy import or_

    lessons = (
        test_db.query(Lesson)
        .filter(or_(Lesson.title.ilike("%Test%"), Lesson.summary.ilike("%Test%")))
        .all()
    )

    assert len(lessons) > 0
    assert any(lesson.title == "Test Lesson" for lesson in lessons)

