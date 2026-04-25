import logging
import pytest
from uuid import uuid4
from fastapi import status

from tests.schemas.validation_models import UserOutSchema, UsersOutSchema, ErrorResponseSchema

logger = logging.getLogger(__name__)


@pytest.mark.smoke
@pytest.mark.positive
def test_create_user(client, sample_user_data):
    """Позитивный тест: создание пользователя"""
    logger.info("Тест: создание пользователя")
    
    response = client.post("/users/", json=sample_user_data)
    
    assert response.status_code == status.HTTP_200_OK
    
    # Валидация JSON-схемы
    user_data = response.json()
    validated_user = UserOutSchema(**user_data)
    
    assert validated_user.username == sample_user_data["username"]
    assert validated_user.is_active == sample_user_data["is_active"]
    assert validated_user.id is not None
    
    logger.info(f"Пользователь создан с ID: {validated_user.id}")
    
    # Сохраняем ID для других тестов
    return validated_user.id


@pytest.mark.smoke
@pytest.mark.positive
def test_create_duplicate_user(client, sample_user_data):
    """Позитивный тест: создание дубликата пользователя"""
    logger.info("Тест: создание дубликата пользователя")
    
    # Создаем первого пользователя
    response1 = client.post("/users/", json=sample_user_data)
    assert response1.status_code == status.HTTP_200_OK
    
    # Пытаемся создать дубликат
    response2 = client.post("/users/", json=sample_user_data)
    assert response2.status_code == status.HTTP_409_CONFLICT
    
    error_data = response2.json()
    validated_error = ErrorResponseSchema(**error_data)
    
    assert "already exists" in validated_error.detail.lower()
    logger.info("Дубликат успешно отклонен")


@pytest.mark.smoke
@pytest.mark.positive
def test_get_users(client):
    """Позитивный тест: получение списка пользователей"""
    logger.info("Тест: получение списка пользователей")
    
    response = client.get("/users/")
    
    assert response.status_code == status.HTTP_200_OK
    
    users_data = response.json()
    validated_users = UsersOutSchema(**users_data)
    
    assert validated_users.count >= 0
    assert isinstance(validated_users.data, list)
    
    logger.info(f"Получено пользователей: {validated_users.count}")


@pytest.mark.smoke
@pytest.mark.positive
def test_get_user_by_id(client, sample_user_data):
    """Позитивный тест: получение пользователя по ID"""
    logger.info("Тест: получение пользователя по ID")
    
    # Создаем пользователя
    create_response = client.post("/users/", json=sample_user_data)
    user_id = create_response.json()["id"]
    
    # Получаем пользователя по ID
    response = client.get(f"/users/{user_id}")
    
    assert response.status_code == status.HTTP_200_OK
    
    user_data = response.json()
    validated_user = UserOutSchema(**user_data)
    
    assert validated_user.id == user_id
    assert validated_user.username == sample_user_data["username"]
    
    logger.info(f"Пользователь найден: {validated_user.username}")


@pytest.mark.smoke
@pytest.mark.positive
def test_update_user(client, sample_user_data):
    """Позитивный тест: обновление пользователя"""
    logger.info("Тест: обновление пользователя")
    
    # Создаем пользователя
    create_response = client.post("/users/", json=sample_user_data)
    user_id = create_response.json()["id"]
    
    # Обновляем пользователя
    update_data = {
        "username": "updated_username",
        "is_active": False
    }
    
    response = client.patch(f"/users/{user_id}", json=update_data)
    
    assert response.status_code == status.HTTP_200_OK
    
    user_data = response.json()
    validated_user = UserOutSchema(**user_data)
    
    assert validated_user.username == update_data["username"]
    assert validated_user.is_active == update_data["is_active"]
    
    logger.info("Пользователь обновлен")


@pytest.mark.smoke
@pytest.mark.positive
def test_delete_user(client, sample_user_data):
    """Позитивный тест: удаление пользователя"""
    logger.info("Тест: удаление пользователя")
    
    # Создаем пользователя
    create_response = client.post("/users/", json=sample_user_data)
    user_id = create_response.json()["id"]
    
    # Удаляем пользователя
    delete_response = client.delete(f"/users/{user_id}")
    assert delete_response.status_code == status.HTTP_200_OK
    
    # Проверяем, что пользователь удален
    get_response = client.get(f"/users/{user_id}")
    assert get_response.status_code == status.HTTP_404_NOT_FOUND
    
    logger.info("Пользователь удален")


@pytest.mark.regression
@pytest.mark.equivalence
@pytest.mark.parametrize("username, is_active, should_succeed", [
    ("a", True, True),  # Минимальная длина
    ("a" * 64, True, True),  # Максимальная длина
    ("valid_user", True, True),  # Нормальный username
    ("", True, False),  # Пустой username
    ("a" * 65, True, False),  # Слишком длинный
    ("user_with_@#$%", True, True),  # Спецсимволы (допустимы, если без ограничений)
])
def test_create_user_boundary_values(client, username, is_active, should_succeed):
    """Тест граничных значений: создание пользователя"""
    logger.info(f"Тест границ: username='{username}', success={should_succeed}")
    
    user_data = {
        "username": username,
        "is_active": is_active
    }
    
    response = client.post("/users/", json=user_data)
    
    if should_succeed:
        assert response.status_code == status.HTTP_200_OK
        user_data_response = response.json()
        validated_user = UserOutSchema(**user_data_response)
        assert validated_user.username == username
        logger.info(f"Пользователь создан с username: {username}")
    else:
        assert response.status_code in [status.HTTP_422_UNPROCESSABLE_ENTITY]
        logger.info(f"Создание пользователя отклонено (корректно)")


@pytest.mark.negative
@pytest.mark.regression
def test_get_nonexistent_user(client):
    """Негативный тест: получение несуществующего пользователя"""
    logger.info("Тест: получение несуществующего пользователя")
    
    fake_id = uuid4()
    response = client.get(f"/users/{fake_id}")
    
    assert response.status_code == status.HTTP_404_NOT_FOUND
    
    error_data = response.json()
    validated_error = ErrorResponseSchema(**error_data)
    
    assert "not found" in validated_error.detail.lower()
    logger.info("Несуществующий пользователь корректно не найден")


@pytest.mark.negative
@pytest.mark.regression
def test_create_user_empty_payload(client):
    """Негативный тест: создание пользователя с пустым payload"""
    logger.info("Тест: создание пользователя с пустым payload")
    
    response = client.post("/users/", json={})
    
    assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
    logger.info("Пустой payload корректно отклонен")


@pytest.mark.negative
@pytest.mark.regression
def test_create_user_missing_required_field(client):
    """Негативный тест: создание пользователя без обязательного поля"""
    logger.info("Тест: создание пользователя без обязательного поля")
    
    response = client.post("/users/", json={"is_active": True})
    
    assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
    logger.info("Отсутствие обязательного поля корректно обработано")


@pytest.mark.regression
@pytest.mark.positive
def test_happy_path_user_workflow(client):
    """Happy Path: полный workflow работы с пользователем"""
    logger.info("=== Начало Happy Path теста пользователей ===")
    
    # 1. Создание пользователя
    user_data = {"username": "happy_user", "is_active": True}
    create_response = client.post("/users/", json=user_data)
    assert create_response.status_code == status.HTTP_200_OK
    user_id = create_response.json()["id"]
    logger.info(f"1. Пользователь создан: {user_id}")
    
    # 2. Получение пользователя
    get_response = client.get(f"/users/{user_id}")
    assert get_response.status_code == status.HTTP_200_OK
    assert get_response.json()["username"] == "happy_user"
    logger.info("2. Пользователь получен")
    
    # 3. Обновление пользователя
    update_data = {"username": "happy_user_updated", "is_active": False}
    patch_response = client.patch(f"/users/{user_id}", json=update_data)
    assert patch_response.status_code == status.HTTP_200_OK
    assert patch_response.json()["username"] == "happy_user_updated"
    logger.info("3. Пользователь обновлен")
    
    # 4. Получение списка пользователей
    list_response = client.get("/users/")
    assert list_response.status_code == status.HTTP_200_OK
    users_data = UsersOutSchema(**list_response.json())
    assert users_data.count > 0
    logger.info(f"4. Получен список из {users_data.count} пользователей")
    
    # 5. Удаление пользователя
    delete_response = client.delete(f"/users/{user_id}")
    assert delete_response.status_code == status.HTTP_200_OK
    
    # 6. Проверка удаления
    get_deleted_response = client.get(f"/users/{user_id}")
    assert get_deleted_response.status_code == status.HTTP_404_NOT_FOUND
    logger.info("5. Пользователь удален")
    
    logger.info("=== Happy Path тест пользователей успешно завершен ===")