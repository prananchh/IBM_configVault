"""Pytest configuration and fixtures."""

import os
import tempfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from api.main import app
from core.config import settings
from db.models import Base, Course, Lesson, Module

# Use in-memory SQLite for testing
TEST_DB_URL = "sqlite:///:memory:"


@pytest.fixture(scope="function")
def test_db():
    """Create a test database."""
    # Create in-memory SQLite database
    engine = create_engine(TEST_DB_URL, connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)

    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    # Create session
    session = TestingSessionLocal()

    yield session

    # Cleanup
    session.close()
    Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="function")
def test_client(test_db):
    """Create a test client for the FastAPI app."""
    # Override database dependency
    def override_get_db():
        try:
            yield test_db
        finally:
            pass

    app.dependency_overrides = {}

    with TestClient(app) as client:
        yield client


@pytest.fixture(scope="function")
def sample_course(test_db):
    """Create a sample course for testing."""
    course = Course(
        title="Test Course",
        description="A test course",
        tags="test,python",
    )
    test_db.add(course)
    test_db.flush()

    module = Module(
        course_id=course.id,
        title="Test Module",
        order=1,
    )
    test_db.add(module)
    test_db.flush()

    lesson = Lesson(
        module_id=module.id,
        title="Test Lesson",
        slug="test-course-test-module-test-lesson",
        file_path="/test/lesson.md",
        summary="A test lesson",
        content="# Test Lesson\n\nThis is a test lesson.",
        html_content="<h1>Test Lesson</h1><p>This is a test lesson.</p>",
        tags="test,lesson",
    )
    test_db.add(lesson)
    test_db.commit()

    return course


@pytest.fixture(scope="function")
def temp_dir():
    """Create a temporary directory for testing."""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield Path(tmpdir)

