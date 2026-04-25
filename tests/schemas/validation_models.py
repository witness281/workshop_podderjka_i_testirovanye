from pydantic import BaseModel, Field, UUID4
from typing import Optional


class UserOutSchema(BaseModel):
    """Схема для валидации ответа пользователя"""
    id: UUID4 = Field(..., description="UUID пользователя")
    username: str = Field(..., min_length=1, max_length=64, description="Имя пользователя")
    is_active: bool = Field(..., description="Статус активности")
    
    class Config:
        json_schema_extra = {
            "example": {
                "id": "123e4567-e89b-12d3-a456-426614174000",
                "username": "john_doe",
                "is_active": True
            }
        }


class UsersOutSchema(BaseModel):
    """Схема для валидации списка пользователей"""
    data: list[UserOutSchema] = Field(..., description="Список пользователей")
    count: int = Field(..., ge=0, description="Общее количество")


class ItemOutSchema(BaseModel):
    """Схема для валидации ответа товара"""
    id: UUID4 = Field(..., description="UUID товара")
    user_id: UUID4 = Field(..., description="UUID владельца")
    title: str = Field(..., min_length=1, max_length=128, description="Название")
    description: Optional[str] = Field(None, max_length=500, description="Описание")
    
    class Config:
        json_schema_extra = {
            "example": {
                "id": "123e4567-e89b-12d3-a456-426614174001",
                "user_id": "123e4567-e89b-12d3-a456-426614174000",
                "title": "Laptop",
                "description": "High performance laptop"
            }
        }


class ItemsOutSchema(BaseModel):
    """Схема для валидации списка товаров"""
    data: list[ItemOutSchema] = Field(..., description="Список товаров")
    count: int = Field(..., ge=0, description="Общее количество")


class ErrorResponseSchema(BaseModel):
    """Схема для валидации ошибок"""
    detail: str = Field(..., description="Сообщение об ошибке")