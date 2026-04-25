import logging
import pytest
from fastapi import status

logger = logging.getLogger(__name__)


@pytest.mark.smoke
@pytest.mark.positive
def test_check_db_connection(client):
    """Позитивный тест: проверка соединения с БД"""
    logger.info("Тест: проверка соединения с БД")
    
    response = client.get("/utils/check-db")
    
    assert response.status_code == status.HTTP_200_OK
    assert response.json() == {"status": "OK"}
    
    logger.info("Соединение с БД работает корректно")


@pytest.mark.negative
def test_nonexistent_endpoint(client):
    """Негативный тест: несуществующий эндпоинт"""
    logger.info("Тест: обращение к несуществующему эндпоинту")
    
    response = client.get("/nonexistent-endpoint")
    
    assert response.status_code == status.HTTP_404_NOT_FOUND
    logger.info("Несуществующий эндпоинт возвращает 404")