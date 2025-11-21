"""Tests for FastAPI endpoints."""

import pytest
from fastapi import status


def test_health_check(test_client):
    """Test health check endpoint."""
    response = test_client.get("/health")

    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["status"] == "healthy"
    assert "version" in data


def test_root_endpoint(test_client):
    """Test root endpoint."""
    response = test_client.get("/")

    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["name"] == "CourseDeck API"
    assert "docs" in data


def test_list_courses_empty(test_client):
    """Test listing courses with empty database."""
    response = test_client.get("/courses")

    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert isinstance(data, list)


def test_list_courses_with_data(test_client, sample_course):
    """Test listing courses with data."""
    response = test_client.get("/courses")

    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert len(data) > 0
    assert any(course["title"] == "Test Course" for course in data)


def test_get_course_by_id(test_client, sample_course):
    """Test getting a course by ID."""
    response = test_client.get(f"/courses/{sample_course.id}")

    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["id"] == sample_course.id
    assert data["title"] == "Test Course"


def test_get_nonexistent_course(test_client):
    """Test getting a non-existent course."""
    response = test_client.get("/courses/99999")

    assert response.status_code == status.HTTP_404_NOT_FOUND


def test_list_course_modules(test_client, sample_course):
    """Test listing modules for a course."""
    response = test_client.get(f"/courses/{sample_course.id}/modules")

    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert isinstance(data, list)


def test_search_lessons(test_client, sample_course):
    """Test searching lessons."""
    response = test_client.get("/search?query=test")

    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert isinstance(data, list)


def test_search_lessons_empty_query(test_client):
    """Test searching with empty query."""
    response = test_client.get("/search?query=")

    assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY


def test_login_success(test_client):
    """Test successful login."""
    response = test_client.post(
        "/auth/login",
        json={"username": "demo", "password": "demo"},
    )

    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"


def test_login_invalid_credentials(test_client):
    """Test login with invalid credentials."""
    response = test_client.post(
        "/auth/login",
        json={"username": "invalid", "password": "invalid"},
    )

    assert response.status_code == status.HTTP_401_UNAUTHORIZED


def test_protected_endpoint_without_token(test_client):
    """Test accessing protected endpoint without token."""
    response = test_client.get("/courses/1/lessons/1")

    assert response.status_code == status.HTTP_403_FORBIDDEN


def test_protected_endpoint_with_token(test_client, sample_course):
    """Test accessing protected endpoint with valid token."""
    # First, login to get token
    login_response = test_client.post(
        "/auth/login",
        json={"username": "demo", "password": "demo"},
    )
    token = login_response.json()["access_token"]

    # Get a lesson ID
    lessons_response = test_client.get(f"/courses/{sample_course.id}/lessons")
    if lessons_response.status_code == 200 and lessons_response.json():
        lesson_id = lessons_response.json()[0]["id"]

        # Access protected endpoint
        response = test_client.get(
            f"/courses/{sample_course.id}/lessons/{lesson_id}",
            headers={"Authorization": f"Bearer {token}"},
        )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert "content" in data or "html_content" in data

