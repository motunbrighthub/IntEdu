from typing import Callable

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.jwt import decode_access_token
from app.database.session import get_db
from app.models import ClassEnrollment, ParentStudent, Parent, Student, Teacher, TeachingAssignment, User

bearer = HTTPBearer(auto_error=False)


class CurrentUser:
    def __init__(self, user: User, role: str):
        self.user = user
        self.role = role

    @property
    def id(self) -> int:
        return self.user.id


def get_current_user(
    creds: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: Session = Depends(get_db),
) -> CurrentUser:
    unauthorized = HTTPException(
        status.HTTP_401_UNAUTHORIZED, "Not authenticated", headers={"WWW-Authenticate": "Bearer"}
    )
    if creds is None:
        raise unauthorized
    try:
        payload = decode_access_token(creds.credentials)
        user_id = int(payload["sub"])
    except (jwt.PyJWTError, KeyError, ValueError):
        raise unauthorized
    user = db.get(User, user_id)
    if user is None or not user.is_active:
        raise unauthorized
    # Role comes from the database, never trusted from the token alone.
    return CurrentUser(user, user.role.name)


def require_roles(*roles: str) -> Callable[[CurrentUser], CurrentUser]:
    def dep(current: CurrentUser = Depends(get_current_user)) -> CurrentUser:
        if current.role not in roles:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Insufficient permissions")
        return current

    return dep


def ensure_class_access(db: Session, current: CurrentUser, class_id: int) -> None:
    """Teachers may only see classes they teach; admins see all."""
    if current.role == "admin":
        return
    if current.role == "teacher":
        allowed = db.scalar(
            select(TeachingAssignment.id)
            .join(Teacher, Teacher.id == TeachingAssignment.teacher_id)
            .where(Teacher.user_id == current.id, TeachingAssignment.class_id == class_id)
            .limit(1)
        )
        if allowed:
            return
    raise HTTPException(status.HTTP_403_FORBIDDEN, "You do not have access to this class")


def ensure_student_access(db: Session, current: CurrentUser, student_id: int) -> Student:
    """Student: self. Parent: own children. Teacher: students in their classes. Admin: all."""
    student = db.get(Student, student_id)
    if student is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Student not found")
    if current.role == "admin":
        return student
    if current.role == "student" and student.user_id == current.id:
        return student
    if current.role == "parent":
        linked = db.scalar(
            select(ParentStudent.id)
            .join(Parent, Parent.id == ParentStudent.parent_id)
            .where(Parent.user_id == current.id, ParentStudent.student_id == student_id)
            .limit(1)
        )
        if linked:
            return student
    if current.role == "teacher":
        shared = db.scalar(
            select(ClassEnrollment.id)
            .join(TeachingAssignment, TeachingAssignment.class_id == ClassEnrollment.class_id)
            .join(Teacher, Teacher.id == TeachingAssignment.teacher_id)
            .where(Teacher.user_id == current.id, ClassEnrollment.student_id == student_id)
            .limit(1)
        )
        if shared:
            return student
    raise HTTPException(status.HTTP_403_FORBIDDEN, "You do not have access to this student")
