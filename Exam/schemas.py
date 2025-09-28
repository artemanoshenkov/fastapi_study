from pydantic import BaseModel, Field, ConfigDict
from typing import Optional
from datetime import datetime

# *********************Отзывы*******************************
class ReviewsCreate(BaseModel):
    product_id: int = Field(..., description="Уникальный идентификатор товара")
    comment: Optional[str] = Field(None, description="Коментарий")
    grade: int = Field(..., le=5, ge=1, description="Оценка")


class Review(BaseModel):
    id: int = Field(..., description="Уникальный идентификатор отзыва")
    user_id: int = Field(..., description="Уникальный идентификатор пользователя")
    product_id: int = Field(..., description="Уникальный идентификатор товара")
    comment: Optional[str] = Field(None, description="Коментарий")
    comment_date: datetime = Field(...,
                                   description="Дата написания")
    grade: int = Field(..., le=5, ge=1, description="Оценка")
    is_active: bool = Field(..., description="Активность товара")

    model_config = ConfigDict(from_attributes=True)
