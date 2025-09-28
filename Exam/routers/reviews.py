from fastapi import APIRouter, HTTPException, Depends, status

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, func

from app.auth import get_current_seller, get_current_user
from app.db_depends import get_async_db
from app.models import (
    Reviews as ReviewsModel,
    User as UserModel,
    Product as ProductModel,
)
from app.schemas import Review as ReviewSchema, ReviewsCreate


router = APIRouter(prefix="/reviews", tags=["reviews"])


@router.get("/", response_model=list[ReviewSchema])
async def get_all_products(db: AsyncSession = Depends(get_async_db)):
    """Возвращает список всех активных отзывов"""

    result = await db.scalars(
        select(ReviewsModel).where(ReviewsModel.is_active == True)
    )
    reviews = result.all()
    return reviews


@router.get("/products/{product_id}", response_model=list[ReviewSchema])
async def get_products_by_id(product_id: int,
                             db: AsyncSession = Depends(get_async_db)):
    """Возвращает список активных отзывов для указанного товара"""

    result_product = await db.scalars(
        select(ProductModel).where(
            ProductModel.id == product_id, ProductModel.is_active == True
        )
    )
    product = result_product.first()
    if product is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found or inactive",
        )

    result_reviews = await db.scalars(
        select(ReviewsModel).where(
            ReviewsModel.product_id == product_id, ReviewsModel.is_active == True
        )
    )
    reviews = result_reviews.all()
    return reviews


@router.post("/", status_code=status.HTTP_201_CREATED,
             response_model=ReviewSchema)
async def create_new_review(
    review_create: ReviewsCreate,
    db: AsyncSession = Depends(get_async_db),
    current_user: UserModel = Depends(get_current_user),
):
    """Создаёт новый отзыв для указанного товара.
    После добавления отзыва пересчитывает средний рейтинг товара"""
    if current_user is None or current_user.role not in ["buyer", "seller"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You need to authenticate yourself",
        )

    result_product = await db.scalars(
        select(ProductModel).where(
            ProductModel.id == review_create.product_id,
            ProductModel.is_active == True
        )
    )
    product = result_product.first()
    if product is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Product not found"
        )

    result_user_review = await db.scalars(
        select(ReviewsModel).where(
            ReviewsModel.user_id == current_user.id,
            ReviewsModel.product_id == review_create.product_id,
            ReviewsModel.is_active == True,
        )
    )
    user_review = result_user_review.first()
    if user_review is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An attempt to leave a second review",
        )

    new_review = ReviewsModel(**review_create.model_dump(), user_id=current_user.id)

    db.add(new_review)

    # Отправляем в БД
    await db.flush()

    # Пересчитываем — с учётом нового отзыва
    avg_grade = await db.scalar(
        select(func.avg(ReviewsModel.grade)).where(
            ReviewsModel.product_id == review_create.product_id,
            ReviewsModel.is_active.is_(True),
        )
    )
    product.rating = round(float(avg_grade), 1) if avg_grade is not None else 0.0

    await db.commit()
    return new_review


@router.delete("/{review_id}")
async def delete_review_by_id(
    review_id: int,
    db: AsyncSession = Depends(get_async_db),
    current_user: UserModel = Depends(get_current_user),
):

    if current_user.role != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="No access")

    result_review = await db.scalars(
        select(ReviewsModel).where(
            ReviewsModel.id == review_id, ReviewsModel.is_active == True
        )
    )

    review = result_review.first()
    if review is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Reviews not found"
        )

    result_product = await db.scalars(
        select(ProductModel).where(
            ProductModel.id == review.product_id, ProductModel.is_active == True
        )
    )
    product = result_product.first()
    if product is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Product not found"
        )

    await db.execute(
        update(ReviewsModel).where(ReviewsModel.id == review_id).values(is_active=False)
    )

    # Отправляем в БД
    await db.flush()

    # Пересчитываем — с учётом нового отзыва
    avg_grade = await db.scalar(
        select(func.avg(ReviewsModel.grade)).where(
            ReviewsModel.product_id == product.id, ReviewsModel.is_active == (True)
        )
    )
    product.rating = round(float(avg_grade), 1) if avg_grade is not None else 0.0

    await db.commit()

    return {"message": "Review deleted"}
