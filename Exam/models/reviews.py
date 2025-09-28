from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy import (String, Integer, ForeignKey,
                        CheckConstraint, Boolean, DateTime)

from datetime import datetime

from app.database import Base


class Reviews(Base):
    __tablename__ = "reviews"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("user.id"), nullable=False)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"),
                                            nullable=False)
    comment: Mapped[str] = mapped_column(String, nullable=True)
    comment_date: Mapped[datetime] = mapped_column(DateTime, nullable=False,
                                                   default=datetime.now) 
    grade: Mapped[int] = mapped_column(
        Integer,
        CheckConstraint("grade BETWEEN 1 AND 5", name="grade_check"),
        nullable=False,
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    product: Mapped["Product"] = relationship("Product", back_populates="reviews")

    user: Mapped["User"] = relationship("User", back_populates="reviews")
