import logging
import pytest
from uuid import uuid4
from fastapi import status
from pydantic import BaseModel, Field, UUID4
from typing import Optional

logger = logging.getLogger(__name__)

class UserResponseSchema(BaseModel):
    id: UUID4 = Field(..., description="Уникальный идентификатор пользователя")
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

class UserListResponseSchema(BaseModel):
    data: list[UserResponseSchema]
    count: int = Field(..., ge=0)

class ItemResponseSchema(BaseModel):
    id: UUID4
    user_id: UUID4
    title: str = Field(..., min_length=1, max_length=128)
    description: Optional[str] = Field(None, max_length=500)

class ItemListResponseSchema(BaseModel):
    data: list[ItemResponseSchema]
    count: int = Field(..., ge=0)

class ErrorResponseSchema(BaseModel):
    detail: str

@pytest.mark.api
@pytest.mark.users
@pytest.mark.smoke
@pytest.mark.positive
def test_create_user_api(client, sample_user_data):
    logger.info("=== ТЕСТ: Создание пользователя (POST /users/) ===")
    
    response = client.post("/users/", json=sample_user_data)
    
    assert response.status_code == status.HTTP_200_OK
    
    response_data = response.json()
    assert "id" in response_data
    assert response_data["username"] == sample_user_data["username"]
    assert response_data["is_active"] == sample_user_data["is_active"]
    
    logger.info(f"✓ Пользователь создан с ID: {response_data['id']}")
    logger.info(f"✓ Статус-код: {response.status_code}")
    
    return response_data["id"]

@pytest.mark.api
@pytest.mark.users
@pytest.mark.smoke
@pytest.mark.positive
def test_get_user_by_id_api(client, sample_user_data):
    logger.info("=== ТЕСТ: Получение пользователя по ID (GET /users/{user_id}) ===")
    
    create_response = client.post("/users/", json=sample_user_data)
    user_id = create_response.json()["id"]
    logger.info(f"Создан пользователь для теста: {user_id}")
    
    response = client.get(f"/users/{user_id}")
    
    assert response.status_code == status.HTTP_200_OK
    logger.info(f"✓ Статус-код: {response.status_code}")
    
    try:
        validated_user = UserResponseSchema(**response.json())
        logger.info("✓ JSON-схема валидна")
        logger.info(f"  - ID: {validated_user.id}")
        logger.info(f"  - Username: {validated_user.username}")
        logger.info(f"  - is_active: {validated_user.is_active}")
    except Exception as e:
        pytest.fail(f"Ошибка валидации JSON-схемы: {e}")
    
    assert validated_user.username == sample_user_data["username"]
    assert validated_user.is_active == sample_user_data["is_active"]
    
    logger.info("✓ Все проверки пройдены успешно")

@pytest.mark.api
@pytest.mark.items
@pytest.mark.smoke
@pytest.mark.positive
def test_create_item_api(client, created_user_id, sample_item_data):
    logger.info("=== ТЕСТ: Создание товара (POST /users/{user_id}/items) ===")
    
    response = client.post(
        f"/users/{created_user_id}/items",
        json=sample_item_data
    )
    
    assert response.status_code == status.HTTP_200_OK
    logger.info(f"✓ Статус-код: {response.status_code}")
    
    response_data = response.json()
    assert "id" in response_data
    assert response_data["title"] == sample_item_data["title"]
    assert response_data["description"] == sample_item_data["description"]
    assert response_data["user_id"] == created_user_id
    
    logger.info(f"✓ Товар создан с ID: {response_data['id']}")
    logger.info(f"✓ Название: {response_data['title']}")
    
    return response_data["id"]

@pytest.mark.api
@pytest.mark.items
@pytest.mark.smoke
@pytest.mark.positive
def test_get_items_list_api(client, created_user_id, sample_item_data):
    logger.info("=== ТЕСТ: Получение списка товаров (GET /items/) ===")
    
    create_response = client.post(
        f"/users/{created_user_id}/items",
        json=sample_item_data
    )
    item_id = create_response.json()["id"]
    logger.info(f"Создан тестовый товар: {item_id}")
    
    response = client.get("/items/")
    
    assert response.status_code == status.HTTP_200_OK
    logger.info(f"✓ Статус-код: {response.status_code}")
    
    try:
        validated_items = ItemListResponseSchema(**response.json())
        logger.info("✓ JSON-схема списка товаров валидна")
        logger.info(f"  - Всего товаров: {validated_items.count}")
        logger.info(f"  - Получено в ответе: {len(validated_items.data)}")
    except Exception as e:
        pytest.fail(f"Ошибка валидации JSON-схемы: {e}")
    
    assert validated_items.count >= 1
    assert len(validated_items.data) >= 1
    
    logger.info("✓ Все проверки пройдены успешно")

@pytest.mark.api
@pytest.mark.users
@pytest.mark.regression
@pytest.mark.positive
def test_update_user_api(client, sample_user_data):
    logger.info("=== ТЕСТ: Обновление пользователя (PATCH /users/{user_id}) ===")
    
    create_response = client.post("/users/", json=sample_user_data)
    user_id = create_response.json()["id"]
    logger.info(f"Создан пользователь: {user_id}")
    
    update_data = {
        "username": "updated_username",
        "is_active": False
    }
    
    response = client.patch(f"/users/{user_id}", json=update_data)
    
    assert response.status_code == status.HTTP_200_OK
    logger.info(f"✓ Статус-код: {response.status_code}")
    
    response_data = response.json()
    assert response_data["username"] == update_data["username"]
    assert response_data["is_active"] == update_data["is_active"]
    assert response_data["id"] == user_id
    
    logger.info(f"✓ Username обновлен на: {response_data['username']}")
    logger.info("✓ Все проверки пройдены успешно")

@pytest.mark.api
@pytest.mark.users
@pytest.mark.regression
@pytest.mark.positive
def test_delete_user_api(client, sample_user_data):
    logger.info("=== ТЕСТ: Удаление пользователя (DELETE /users/{user_id}) ===")
    
    create_response = client.post("/users/", json=sample_user_data)
    user_id = create_response.json()["id"]
    logger.info(f"Создан пользователь для удаления: {user_id}")
    
    delete_response = client.delete(f"/users/{user_id}")
    
    assert delete_response.status_code == status.HTTP_200_OK
    logger.info(f"✓ Статус-код удаления: {delete_response.status_code}")
    
    get_response = client.get(f"/users/{user_id}")
    assert get_response.status_code == status.HTTP_404_NOT_FOUND
    logger.info(f"✓ Статус-код при получении удаленного пользователя: {get_response.status_code}")
    
    logger.info("✓ Пользователь успешно удален")

@pytest.mark.api
@pytest.mark.items
@pytest.mark.regression
@pytest.mark.positive
def test_update_item_api(client, created_user_id, sample_item_data):
    logger.info("=== ТЕСТ: Обновление товара (PATCH /items/{item_id}) ===")
    
    create_response = client.post(
        f"/users/{created_user_id}/items",
        json=sample_item_data
    )
    item_id = create_response.json()["id"]
    logger.info(f"Создан товар: {item_id}")
    
    update_data = {
        "title": "Updated Item Title",
        "description": "Updated description text"
    }
    
    response = client.patch(f"/items/{item_id}", json=update_data)
    
    assert response.status_code == status.HTTP_200_OK
    logger.info(f"✓ Статус-код: {response.status_code}")
    
    response_data = response.json()
    assert response_data["title"] == update_data["title"]
    assert response_data["description"] == update_data["description"]
    
    logger.info(f"✓ Название обновлено на: {response_data['title']}")
    logger.info("✓ Все проверки пройдены успешно")

@pytest.mark.api
@pytest.mark.items
@pytest.mark.regression
@pytest.mark.positive
def test_delete_item_api(client, created_user_id, sample_item_data):
    logger.info("=== ТЕСТ: Удаление товара (DELETE /items/{item_id}) ===")
    
    create_response = client.post(
        f"/users/{created_user_id}/items",
        json=sample_item_data
    )
    item_id = create_response.json()["id"]
    logger.info(f"Создан товар для удаления: {item_id}")
    
    delete_response = client.delete(f"/items/{item_id}")
    
    assert delete_response.status_code == status.HTTP_200_OK
    logger.info(f"✓ Статус-код удаления: {delete_response.status_code}")
    
    get_response = client.get(f"/items/{item_id}")
    assert get_response.status_code == status.HTTP_404_NOT_FOUND
    logger.info(f"✓ Статус-код при получении удаленного товара: {get_response.status_code}")
    
    logger.info("✓ Товар успешно удален")

@pytest.mark.api
@pytest.mark.utils
@pytest.mark.smoke
@pytest.mark.positive
def test_health_check_api(client):
    logger.info("=== ТЕСТ: Проверка соединения с БД (GET /utils/check-db) ===")
    
    response = client.get("/utils/check-db")
    
    assert response.status_code == status.HTTP_200_OK
    logger.info(f"✓ Статус-код: {response.status_code}")
    
    assert response.json() == {"status": "OK"}
    
    logger.info("✓ База данных доступна")
    logger.info("✓ Все проверки пройдены успешно")

@pytest.mark.api
@pytest.mark.users
@pytest.mark.boundary
@pytest.mark.equivalence
@pytest.mark.parametrize("username, is_active, expected_status, description", [
    ("a", True, 200, "Минимальная длина (1 символ)"),
    ("a" * 64, True, 200, "Максимальная длина (64 символа)"),
    ("normal_user_123", True, 200, "Нормальное значение (класс эквивалентности)"),
    ("user_with_underscores", False, 200, "Неактивный пользователь"),
    ("", True, 422, "Пустая строка (граничное значение)"),
    ("a" * 65, True, 422, "Превышение максимальной длины (65 символов)"),
    ("a" * 100, True, 422, "Сильное превышение длины"),
    ("123456", True, 200, "Только цифры"),
    ("user@#$%", True, 200, "Специальные символы"),
    ("  spaced  ", True, 200, "С пробелами (если разрешено)"),
    (None, True, 422, "Null значение (если недопустимо)"),
])
def test_create_user_boundary_equivalence(
    client, username, is_active, expected_status, description
):
    logger.info(f"=== ТЕСТ: {description} ===")
    logger.info(f"Параметры: username='{username}', is_active={is_active}")
    logger.info(f"Ожидаемый статус: {expected_status}")
    
    if username is None:
        user_data = {"is_active": is_active}
    else:
        user_data = {"username": username, "is_active": is_active}
    
    response = client.post("/users/", json=user_data)
    
    assert response.status_code == expected_status
    logger.info(f"✓ Статус-код: {response.status_code} (соответствует ожидаемому)")
    
    if expected_status == 200:
        try:
            validated_user = UserResponseSchema(**response.json())
            logger.info(f"✓ JSON-схема валидна")
            logger.info(f"  - Создан пользователь с ID: {validated_user.id}")
            logger.info(f"  - Username: {validated_user.username}")
        except Exception as e:
            logger.error(f"Ошибка валидации: {e}")
            raise
    else:
        error_data = response.json()
        assert "detail" in error_data
        logger.info(f"✓ Сообщение об ошибке: {error_data['detail']}")
    
    logger.info(f"✓ Тест '{description}' пройден\n")

@pytest.mark.api
@pytest.mark.items
@pytest.mark.boundary
@pytest.mark.equivalence
@pytest.mark.parametrize("title, description, expected_status, description", [
    ("A", "Short", 200, "Минимальная длина названия (1 символ)"),
    ("A" * 128, "Normal description", 200, "Максимальная длина названия (128 символов)"),
    ("Normal Title", "Normal description", 200, "Нормальные значения"),
    ("Title with spaces", "", 200, "Пустое описание (разрешено)"),
    ("Title", None, 200, "Null описание (разрешено)"),
    ("Title", "A" * 500, 200, "Максимальная длина описания (500 символов)"),
    ("", "Description", 422, "Пустое название (недопустимо)"),
    ("A" * 129, "Description", 422, "Превышение длины названия (129 символов)"),
    ("Title", "A" * 501, 422, "Превышение длины описания (501 символ)"),
    ("Valid Title", "A" * 1000, 422, "Сильное превышение длины описания"),
    ("   ", "Description", 422, "Только пробелы в названии"),
    ("Title", "   ", 200, "Только пробелы в описании (может быть разрешено)"),
])
def test_create_item_boundary_equivalence(
    client, created_user_id, title, description, expected_status, description
):
    logger.info(f"=== ТЕСТ: {description} ===")
    logger.info(f"Параметры: title='{title[:50] if title else None}', description='{str(description)[:50] if description else None}'")
    logger.info(f"Ожидаемый статус: {expected_status}")
    
    item_data = {"title": title}
    if description is not None:
        item_data["description"] = description
    
    response = client.post(f"/users/{created_user_id}/items", json=item_data)
    
    assert response.status_code == expected_status
    logger.info(f"✓ Статус-код: {response.status_code} (соответствует ожидаемому)")
    
    if expected_status == 200:
        try:
            validated_item = ItemResponseSchema(**response.json())
            logger.info(f"✓ JSON-схема валидна")
            logger.info(f"  - Создан товар с ID: {validated_item.id}")
            logger.info(f"  - Название: {validated_item.title}")
            logger.info(f"  - Описание: {validated_item.description}")
        except Exception as e:
            logger.error(f"Ошибка валидации: {e}")
            raise
    else:
        error_data = response.json()
        assert "detail" in error_data
        logger.info(f"✓ Сообщение об ошибке: {error_data['detail']}")
    
    logger.info(f"✓ Тест '{description}' пройден\n")

@pytest.mark.api
@pytest.mark.regression
@pytest.mark.positive
def test_happy_path_complete_workflow(client):
    logger.info("=" * 60)
    logger.info("HAPPY PATH: ПОЛНЫЙ СЦЕНАРИЙ РАБОТЫ С API")
    logger.info("=" * 60)
    
    logger.info("\n[ШАГ 1] Создание пользователя")
    user_data = {"username": "happy_user", "is_active": True}
    create_user_response = client.post("/users/", json=user_data)
    assert create_user_response.status_code == 200
    user_id = create_user_response.json()["id"]
    logger.info(f"✓ Пользователь создан с ID: {user_id}")
    
    logger.info("\n[ШАГ 2] Получение пользователя по ID")
    get_user_response = client.get(f"/users/{user_id}")
    assert get_user_response.status_code == 200
    get_user_data = get_user_response.json()
    assert get_user_data["username"] == "happy_user"
    logger.info(f"✓ Пользователь получен: {get_user_data['username']}")
    
    logger.info("\n[ШАГ 3] Создание товара для пользователя")
    item_data = {"title": "Happy Item", "description": "Happy Description"}
    create_item_response = client.post(f"/users/{user_id}/items", json=item_data)
    assert create_item_response.status_code == 200
    item_id = create_item_response.json()["id"]
    logger.info(f"✓ Товар создан с ID: {item_id}")
    
    logger.info("\n[ШАГ 4] Получение списка всех товаров")
    get_items_response = client.get("/items/")
    assert get_items_response.status_code == 200
    items_data = get_items_response.json()
    assert items_data["count"] >= 1
    logger.info(f"✓ Получен список товаров (всего: {items_data['count']})")
    
    logger.info("\n[ШАГ 5] Обновление товара")
    update_data = {"title": "Updated Happy Item"}
    update_item_response = client.patch(f"/items/{item_id}", json=update_data)
    assert update_item_response.status_code == 200
    updated_item = update_item_response.json()
    assert updated_item["title"] == "Updated Happy Item"
    logger.info(f"✓ Товар обновлен: {updated_item['title']}")
    
    logger.info("\n[ШАГ 6] Проверка соединения с БД")
    health_response = client.get("/utils/check-db")
    assert health_response.status_code == 200
    assert health_response.json() == {"status": "OK"}
    logger.info("✓ Соединение с БД работает")
    
    logger.info("\n[ШАГ 7] Удаление товара")
    delete_item_response = client.delete(f"/items/{item_id}")
    assert delete_item_response.status_code == 200
    logger.info("✓ Товар удален")
    
    logger.info("\n[ШАГ 8] Удаление пользователя")
    delete_user_response = client.delete(f"/users/{user_id}")
    assert delete_user_response.status_code == 200
    logger.info("✓ Пользователь удален")
    
    logger.info("\n[ШАГ 9] Проверка удаления пользователя")
    get_deleted_response = client.get(f"/users/{user_id}")
    assert get_deleted_response.status_code == 404
    logger.info("✓ Пользователь не найден (корректно)")
    
    logger.info("\n" + "=" * 60)
    logger.info("✓ HAPPY PATH ТЕСТ УСПЕШНО ЗАВЕРШЕН!")
    logger.info("=" * 60)