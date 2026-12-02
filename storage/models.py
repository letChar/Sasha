"""Normalized schema: user -> matrix -> cells and operations."""
from datetime import datetime, timezone

from sqlalchemy import CheckConstraint, DateTime, Float, ForeignKey, Integer, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = 'users'
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), unique=True)
    sort_order: Mapped[str] = mapped_column(String(4), default='desc')
    __table_args__ = (CheckConstraint("sort_order IN ('asc', 'desc')"),)


class Matrix(Base):
    __tablename__ = 'matrices'
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey('users.id'), index=True)
    title: Mapped[str] = mapped_column(String(100))
    rows: Mapped[int] = mapped_column(Integer)
    columns: Mapped[int] = mapped_column(Integer)
    __table_args__ = (CheckConstraint('rows > 0 AND columns > 0'),)


class Cell(Base):
    __tablename__ = 'cells'
    matrix_id: Mapped[int] = mapped_column(
        ForeignKey('matrices.id', ondelete='CASCADE'), primary_key=True)
    row_no: Mapped[int] = mapped_column(primary_key=True)
    col_no: Mapped[int] = mapped_column(primary_key=True)
    value: Mapped[float] = mapped_column(Float)
    __table_args__ = (CheckConstraint('row_no >= 0 AND col_no >= 0'),)


class Operation(Base):
    __tablename__ = 'operations'
    id: Mapped[int] = mapped_column(primary_key=True)
    matrix_id: Mapped[int] = mapped_column(
        ForeignKey('matrices.id', ondelete='CASCADE'), index=True)
    min_row: Mapped[int] = mapped_column(Integer)
    max_row: Mapped[int] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
