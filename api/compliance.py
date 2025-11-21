"""
Compliance and audit endpoints for ConfigVault API.

This module provides endpoints for compliance status checking and audit logging.
All endpoints require authentication via JWT tokens.
"""

from datetime import datetime
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from db.models import Course, Lesson, Module, get_db_session
from security.auth import get_current_user

router = APIRouter()


class ComplianceStatusResponse(BaseModel):
    """Compliance status response model."""

    environment_id: int
    environment_name: str
    total_configs: int
    compliant_configs: int
    non_compliant_configs: int
    compliance_percentage: float
    last_audit: Optional[datetime] = None

    class Config:
        """Pydantic config."""

        from_attributes = True


class AuditLogResponse(BaseModel):
    """Audit log response model."""

    id: int
    action: str
    resource_type: Optional[str] = None
    resource_id: Optional[int] = None
    user_id: Optional[str] = None
    timestamp: datetime

    class Config:
        """Pydantic config."""

        from_attributes = True


@router.get("/status", response_model=List[ComplianceStatusResponse])
async def get_compliance_status(
    db: Session = Depends(get_db_session),
    current_user: dict = Depends(get_current_user),
) -> List[ComplianceStatusResponse]:
    """
    Get compliance status for all environments (requires authentication).

    Returns compliance statistics for each environment.

    Args:
        db: Database session
        current_user: Current authenticated user

    Returns:
        List of compliance status for each environment
    """
    environments = db.query(Course).all()

    results = []
    for env in environments:
        # Count all configurations
        total_configs = (
            db.query(Lesson)
            .join(Module)
            .filter(Module.course_id == env.id)
            .count()
        )

        # Simple compliance check: configs with proper tags/metadata
        # In production, this would check against compliance rules
        compliant_configs = (
            db.query(Lesson)
            .join(Module)
            .filter(
                Module.course_id == env.id,
                Lesson.tags.isnot(None),
                Lesson.tags != "",
            )
            .count()
        )

        non_compliant_configs = total_configs - compliant_configs
        compliance_percentage = (
            (compliant_configs / total_configs * 100) if total_configs > 0 else 0.0
        )

        results.append(
            ComplianceStatusResponse(
                environment_id=env.id,
                environment_name=env.title,
                total_configs=total_configs,
                compliant_configs=compliant_configs,
                non_compliant_configs=non_compliant_configs,
                compliance_percentage=round(compliance_percentage, 2),
                last_audit=datetime.utcnow(),
            )
        )

    return results


@router.get("/audit", response_model=List[AuditLogResponse])
async def get_audit_logs(
    skip: int = Query(0, ge=0, description="Number of records to skip"),
    limit: int = Query(100, ge=1, le=1000, description="Maximum number of records"),
    db: Session = Depends(get_db_session),
    current_user: dict = Depends(get_current_user),
) -> List[AuditLogResponse]:
    """
    Get audit logs (requires authentication).

    Returns audit trail of infrastructure changes and access.

    Args:
        skip: Number of records to skip
        limit: Maximum number of records
        db: Database session
        current_user: Current authenticated user

    Returns:
        List of audit log entries
    """
    # In production, this would query actual audit log table
    # For demo, return empty list
    return []

