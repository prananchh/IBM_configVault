"""
SQLAlchemy database models for InfraDeck.

This module defines the database schema using SQLAlchemy ORM:
- Course (alias: Environment): Infrastructure environments
- Module (alias: Service): Services within environments
- Lesson (alias: Configuration): Configuration files

The module also provides database session management and initialization functions.
"""

from datetime import datetime
from typing import Optional

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    create_engine,
)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship, sessionmaker

from core.config import settings

Base = declarative_base()


class Course(Base):
    """Course model (represents infrastructure Environment: Production, Staging, Development)."""

    __tablename__ = "courses"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=False, index=True)
    description = Column(Text, nullable=True)
    tags = Column(String(500), nullable=True)  # Comma-separated tags (e.g., "production,cloud,aws")
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )

    # Relationships
    modules = relationship("Module", back_populates="course", cascade="all, delete-orphan")

    @property
    def name(self) -> str:
        """
        Property alias for title.
        
        Provides infrastructure terminology compatibility.
        Allows code to use .name instead of .title for clarity.
        
        Returns:
            The environment title/name
        """
        return self.title

    def __repr__(self) -> str:
        """String representation for debugging."""
        return f"<Course(id={self.id}, title='{self.title}')>"


# Alias for infrastructure terminology
# Allows code to use "Environment" instead of "Course" for clarity
Environment = Course


class Module(Base):
    """Module model (represents infrastructure Service: Web Server, Database, Load Balancer)."""

    __tablename__ = "modules"

    id = Column(Integer, primary_key=True, index=True)
    course_id = Column(Integer, ForeignKey("courses.id"), nullable=False, index=True)
    title = Column(String(255), nullable=False, index=True)
    order = Column(Integer, default=0, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )

    # Relationships
    course = relationship("Course", back_populates="modules")
    lessons = relationship(
        "Lesson", back_populates="module", cascade="all, delete-orphan"
    )

    @property
    def name(self) -> str:
        """Alias for title (infrastructure naming)."""
        return self.title

    @property
    def environment_id(self) -> int:
        """Alias for course_id (infrastructure naming)."""
        return self.course_id

    def __repr__(self) -> str:
        """String representation of Module."""
        return f"<Module(id={self.id}, course_id={self.course_id}, title='{self.title}')>"

# Alias for infrastructure naming
Service = Module


class Lesson(Base):
    """
    Lesson/Configuration model representing individual configuration files.
    
    This model stores the actual configuration file data including:
    - File path and name
    - Raw file content
    - Parsed/formatted content
    - Metadata (tags, summary, etc.)
    
    Each configuration belongs to one service within one environment.
    
    Table name: lessons (maintained for backward compatibility)
    Alias: Configuration (for infrastructure terminology)
    """

    __tablename__ = "lessons"

    # Primary key
    id = Column(Integer, primary_key=True, index=True)
    
    # Foreign key to the parent service
    # References the modules table (services)
    module_id = Column(Integer, ForeignKey("modules.id"), nullable=False, index=True)
    
    # Configuration file name (e.g., "nginx.conf", "database.yml")
    title = Column(String(255), nullable=False, index=True)
    
    # URL-friendly identifier (unique)
    # Used for creating human-readable URLs
    slug = Column(String(255), nullable=False, index=True, unique=True)
    
    # Full file system path where the configuration file is located
    file_path = Column(String(500), nullable=False)
    
    # Brief summary/description of the configuration
    summary = Column(Text, nullable=True)
    
    # Raw file content as stored in the file system
    content = Column(Text, nullable=True)
    
    # HTML-formatted version of the content (if applicable)
    # Used for display in web interface
    html_content = Column(Text, nullable=True)
    
    # Comma-separated tags for categorization (e.g., "nginx,ssl,proxy")
    tags = Column(String(500), nullable=True)
    
    # Timestamp of last indexing operation
    # Tracks when the file was last scanned and indexed
    last_indexed_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )

    # Relationships
    # Many-to-one: many configurations belong to one service
    module = relationship("Module", back_populates="lessons")

    @property
    def name(self) -> str:
        """Alias for title (infrastructure naming)."""
        return self.title

    @property
    def service_id(self) -> int:
        """Alias for module_id (infrastructure naming)."""
        return self.module_id

    def __repr__(self) -> str:
        """String representation of Lesson."""
        return f"<Lesson(id={self.id}, module_id={self.module_id}, title='{self.title}')>"

# Alias for infrastructure naming
Configuration = Lesson


# Database engine and session factory
def get_engine():
    """
    Create SQLAlchemy engine from settings.

    Returns:
        SQLAlchemy engine
    """
    return create_engine(
        settings.db_url,
        connect_args={"check_same_thread": False} if "sqlite" in settings.db_url else {},
        echo=False,  # Set to True for SQL query logging
    )


def get_session_factory():
    """
    Create SQLAlchemy session factory.

    Returns:
        Session factory
    """
    engine = get_engine()
    return sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db_session():
    """
    Get a database session (context manager).

    Yields:
        Database session
    """
    SessionLocal = get_session_factory()
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


def init_db() -> None:
    """
    Initialize database by creating all tables.

    Note: This uses SQLAlchemy's create_all() which is fine for development.
    For production, use Alembic migrations.
    """
    engine = get_engine()
    Base.metadata.create_all(bind=engine)


def drop_db() -> None:
    """
    Drop all database tables (use with caution!).

    Note: This is destructive and should only be used in development/testing.
    """
    engine = get_engine()
    Base.metadata.drop_all(bind=engine)

