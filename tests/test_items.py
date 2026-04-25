import logging
import pytest
from uuid import uuid4
from fastapi import status

from tests.schemas.validation_models import (
    ItemOutSchema, ItemsOutSchema, 
    UserOutSchema, ErrorResponseSchema
)

logger = logging.getLogger(__name__)


@pytest.fixture(scope="function")
def created_user(client, sample_user_data):
    """Фикстура для создания тестового пользователя"""
    response = client.post("/users/", json=sample_user_data)
    assert response.status_code == status.HTTP_200_OK
    user_data = response.json()
    validated_user = UserOutSchema(**user_data)
    return validated_user


@pytest.mark.smoke
@pytest.mark.positive
def test_create_item(client, created_user, sample_item_data):
    """Позитивный тест: создание товара"""
    logger.info("Тест: создание товара")
    
    response = client.post(
        f"/users/{created_user.id}/items",
        json=sample_item_data
    )
    
    assert response.status_code == status.HTTP_200_OK
    
    item_data = response.json()
    validated_item = ItemOutSchema(**item_data)
    
    assert validated_item.title == sample_item_data["title"]
    assert validated_item.description == sample_item_data["description"]
    assert validated_item.user_id == created_user.id
    
    logger.info(f"Товар создан с ID: {validated_item.id}")
    return validated_item.id


@pytest.mark.smoke
@pytest.mark.positive
def test_get_items(client, created_user, sample_item_data):
    """Позитивный тест: получение списка товаров"""
    logger.info("Тест: получение списка товаров")
    
    # Создаем товар
    create_response = client.post(
        f"/users/{created_user.id}/items",
        json=sample_item_data
    )
    assert create_response.status_code == status.HTTP_200_OK
    
    # Получаем список товаров
    response = client.get("/items/")
    
    assert response.status_code == status.HTTP_200_OK
    
    items_data = response.json()
    validated_items = ItemsOutSchema(**items_data)
    
    assert validated_items.count >= 1
    assert isinstance(validated_items.data, list)
    
    logger.info(f"Получено товаров: {validated_items.count}")


@pytest.mark.smoke
@pytest.mark.positive
def test_get_item_by_id(client, created_user, sample_item_data):
    """Позитивный тест: получение товара по ID"""
    logger.info("Тест: получение товара по ID")
    
    # Создаем товар
    create_response = client.post(
        f"/users/{created_user.id}/items",
        json=sample_item_data
    )
    item_id = create_response.json()["id"]
    
    # Получаем товар по ID
    response = client.get(f"/items/{item_id}")
    
    assert response.status_code == status.HTTP_200_OK
    
    item_data = response.json()
    validated_item = ItemOutSchema(**item_data)
    
    assert validated_item.id == item_id
    assert validated_item.title == sample_item_data["title"]
    
    logger.info(f"Товар найден: {validated_item.title}")


@pytest.mark.smoke
@pytest.mark.positive
def test_update_item(client, created_user, sample_item_data):
    """Позитивный тест: обновление товара"""
    logger.info("Тест: обновление товара")
    
    # Создаем товар
    create_response = client.post(
        f"/users/{created_user.id}/items",
        json=sample_item_data
    )
    item_id = create_response.json()["id"]
    
    # Обновляем товар
    update_data = {
        "title": "Updated Item Title",
        "description": "Updated description"
    }
    
    response = client.patch(f"/items/{item_id}", json=update_data)
    
    assert response.status_code == status.HTTP_200_OK
    
    item_data = response.json()
    validated_item = ItemOutSchema(**item_data)
    
    assert validated_item.title == update_data["title"]
    assert validated_item.description == update_data["description"]
    
    logger.info("Товар обновлен")


@pytest.mark.smoke
@pytest.mark.positive
def test_delete_item(client, created_user, sample_item_data):
    """Позитивный тест: удаление товара"""
    logger.info("Тест: удаление товара")
    
    # Создаем товар
    create_response = client.post(
        f"/users/{created_user.id}/items",
        json=sample_item_data
    )
    item_id = create_response.json()["id"]
    
    # Удаляем товар
    delete_response = client.delete(f"/items/{item_id}")
    assert delete_response.status_code == status.HTTP_200_OK
    
    # Проверяем, что товар удален
    get_response = client.get(f"/items/{item_id}")
    assert get_response.status_code == status.HTTP_404_NOT_FOUND
    
    logger.info("Товар удален")


@pytest.mark.regression
@pytest.mark.equivalence
@pytest.mark.parametrize("title, description, should_succeed", [
    ("A", "Short", True),  # Минимальная длина названия
    ("A" * 128, "Long" * 100, True),  # Максимальная длина названия
    ("Normal Title", "Normal description", True),  # Нормальные значения
    ("", "Description", False),  # Пустое название
    ("A" * 129, "Description", False),  # Слишком длинное название
    ("Title", "", True),  # Пустое описание (разрешено)
    ("Title", None, True),  # Null описание (разрешено)
    ("Title", "A" * 501, False),  # Слишком длинное описание
])
def test_create_item_boundary_values(
    client, created_user, title, description, should_succeed
):
    """Тест граничных значений: создание товара"""
    logger.info(f"Тест границ: title='{title[:20]}...', success={should_succeed}")
    
    item_data = {
        "title": title,
        "description": description
    }
    
    response = client.post(
        f"/users/{created_user.id}/items",
        json=item_data
    )
    
    if should_succeed:
        assert response.status_code == status.HTTP_200_OK
        item_response = response.json()
        validated_item = ItemOutSchema(**item_response)
        assert validated_item.title == title
        logger.info("Товар создан")
    else:
        assert response.status_code in [status.HTTP_422_UNPROCESSABLE_ENTITY]
        logger.info("Создание товара отклонено (корректно)")


@pytest.mark.negative
@pytest.mark.regression
def test_create_item_for_nonexistent_user(client, sample_item_data):
    """Негативный тест: создание товара для несуществующего пользователя"""
    logger.info("Тест: создание товара для несуществующего пользователя")
    
    fake_user_id = uuid4()
    response = client.post(
        f"/users/{fake_user_id}/items",
        json=sample_item_data
    )
    
    assert response.status_code == status.HTTP_404_NOT_FOUND
    
    error_data = response.json()
    validated_error = ErrorResponseSchema(**error_data)
    
    assert "not found" in validated_error.detail.lower()
    logger.info("Создание товара для несуществующего пользователя отклонено")


@pytest.mark.negative
@pytest.mark.regression
def test_get_nonexistent_item(client):
    """Негативный тест: получение несуществующего товара"""
    logger.info("Тест: получение несуществующего товара")
    
    fake_item_id = uuid4()
    response = client.get(f"/items/{fake_item_id}")
    
    assert response.status_code == status.HTTP_404_NOT_FOUND
    
    error_data = response.json()
    validated_error = ErrorResponseSchema(**error_data)
    
    assert "not found" in validated_error.detail.lower()
    logger.info("Несуществующий товар корректно не найден")


@pytest.mark.negative
@pytest.mark.regression
def test_create_item_empty_payload(client, created_user):
    """Негативный тест: создание товара с пустым payload"""
    logger.info("Тест: создание товара с пустым payload")
    
    response = client.post(f"/users/{created_user.id}/items", json={})
    
    assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
    logger.info("Пустой payload для товара корректно отклонен")


@pytest.mark.negative
@pytest.mark.regression
def test_create_item_missing_required_field(client, created_user):
    """Негативный тест: создание товара без обязательного поля"""
    logger.info("Тест: создание товара без обязательного поля")
    
    response = client.post(
        f"/users/{created_user.id}/items",
        json={"description": "No title here"}
    )
    
    assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
    logger.info("Отсутствие обязательного поля для товара корректно обработано")


@pytest.mark.regression
@pytest.mark.positive
def test_happy_path_item_workflow(client, created_user):
    """Happy Path: полный workflow работы с товарами"""
    logger.info("=== Начало Happy Path теста товаров ===")
    
    # 1. Создание товара
    item_data = {"title": "Happy Item", "description": "Happy Description"}
    create_response = client.post(
        f"/users/{created_user.id}/items",
        json=item_data
    )
    assert create_response.status_code == status.HTTP_200_OK
    item_id = create_response.json()["id"]
    logger.info(f"1. Товар создан: {item_id}")
    
    # 2. Получение списка товаров пользователя
    user_items_response = client.get(f"/users/{created_user.id}/items")
    assert user_items_response.status_code == status.HTTP_200_OK
    user_items = ItemsOutSchema(**user_items_response.json())
    assert user_items.count == 1
    logger.info("2. Получен список товаров пользователя")
    
    # 3. Получение товара по ID
    get_response = client.get(f"/items/{item_id}")
    assert get_response.status_code == status.HTTP_200_OK
    assert get_response.json()["title"] == "Happy Item"
    logger.info("3. Товар получен по ID")
    
    # 4. Обновление товара
    update_data = {"title": "Updated Happy Item"}
    patch_response = client.patch(f"/items/{item_id}", json=update_data)
    assert patch_response.status_code == status.HTTP_200_OK
    assert patch_response.json()["title"] == "Updated Happy Item"
    logger.info("4. Товар обновлен")
    
    # 5. Получение общего списка товаров
    all_items_response = client.get("/items/")
    assert all_items_response.status_code == status.HTTP_200_OK
    all_items = ItemsOutSchema(**all_items_response.json())
    assert all_items.count >= 1
    logger.info(f"5. Получен общий список из {all_items.count} товаров")
    
    # 6. Удаление товара
    delete_response = client.delete(f"/items/{item_id}")
    assert delete_response.status_code == status.HTTP_200_OK
    
    # 7. Проверка удаления
    get_deleted_response = client.get(f"/items/{item_id}")
    assert get_deleted_response.status_code == status.HTTP_404_NOT_FOUND
    logger.info("6. Товар удален")
    
    logger.info("=== Happy Path тест товаров успешно завершен ===")


@pytest.mark.regression
def test_cascade_delete_user_with_items(client, created_user, sample_item_data):
    """Тест: каскадное удаление товаров при удалении пользователя"""
    logger.info("Тест: каскадное удаление пользователя с товарами")
    
    # Создаем несколько товаров
    for i in range(3):
        response = client.post(
            f"/users/{created_user.id}/items",
            json={**sample_item_data, "title": f"Item {i}"}
        )
        assert response.status_code == status.HTTP_200_OK
    
    # Проверяем, что товары созданы
    items_response = client.get(f"/users/{created_user.id}/items")
    assert items_response.json()["count"] == 3
    
    # Удаляем пользователя
    delete_response = client.delete(f"/users/{created_user.id}")
    assert delete_response.status_code == status.HTTP_200_OK
    
    # Проверяем, что товары также удалены (не должны находиться по user_id)
    items_response_after = client.get(f"/users/{created_user.id}/items")
    assert items_response_after.status_code == status.HTTP_404_NOT_FOUND
    
    logger.info("Каскадное удаление работает корректно")