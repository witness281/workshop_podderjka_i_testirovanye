import asyncio
import logging
from typing import Generator, AsyncGenerator
from pathlib import Path
import sys

import pytest
from fastapi.testclient import TestClient
from sqlmodel import SQLModel
from sqlmodel.ext.asyncio.session import AsyncSession
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker

sys.path.append(str(Path(__file__).parent.parent))

from app.main import app
from app.database import get_session

logger = logging.getLogger(__name__)

def pytest_addoption(parser):
    parser.addoption(
        "--base-url",
        action="store",
        default="http://localhost:8000",
        help="Базовый URL для тестируемого API"
    )
    parser.addoption(
        "--db-url",
        action="store",
        default="postgresql+asyncpg://postgres:1234@localhost:5432/Test",
        help="URL для подключения к тестовой базе данных"
    )

@pytest.fixture(scope="session")
def base_url(request):
    url = request.config.getoption("--base-url")
    logger.info(f"Используется базовый URL: {url}")
    return url

@pytest.fixture(scope="session")
def test_db_url(request):
    db_url = request.config.getoption("--db-url")
    logger.info(f"Используется база данных: {db_url}")
    return db_url

@pytest.fixture(scope="session")
def event_loop():
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()

@pytest.fixture(scope="session")
async def test_engine(test_db_url: str):
    engine = create_async_engine(test_db_url, echo=True)
    
    async with engine.begin() as conn:
        await conn.run_sync(SQLModel.metadata.create_all)
    
    logger.info("Тестовые таблицы созданы")
    
    yield engine
    
    async with engine.begin() as conn:
        await conn.run_sync(SQLModel.metadata.drop_all)
    
    logger.info("Тестовые таблицы удалены")
    await engine.dispose()

@pytest.fixture(scope="function")
async def db_session(test_engine) -> AsyncGenerator[AsyncSession, None]:
    async_session = async_sessionmaker(
        test_engine, 
        class_=AsyncSession, 
        expire_on_commit=False
    )
    
    async with async_session() as session:
        try:
            yield session
            await session.commit()
            logger.info("Транзакция успешно завершена")
        except Exception as e:
            await session.rollback()
            logger.error(f"Ошибка транзакции, выполнен откат: {e}")
            raise
        finally:
            await session.close()

@pytest.fixture(scope="function")
def client(db_session) -> Generator:
    async def override_get_session():
        yield db_session
    
    app.dependency_overrides[get_session] = override_get_session
    
    with TestClient(app) as test_client:
        logger.info("TestClient создан")
        yield test_client
    
    app.dependency_overrides.clear()
    logger.info("TestClient закрыт")

def pytest_sessionfinish(session, exitstatus):
    if exitstatus != 0:
        logger.warning(f"Сессия тестов завершилась с ошибкой (статус: {exitstatus})")
        logger.warning("Некоторые тесты могли оставить данные в БД")
        
        async def cleanup():
            from app.database import engine
            async with engine.begin() as conn:
                for table in reversed(SQLModel.metadata.sorted_tables):
                    await conn.execute(table.delete())
                logger.info("База данных очищена из-за ошибок в тестах")
        
        try:
            loop = asyncio.get_event_loop()
            if loop.is_running():
                asyncio.create_task(cleanup())
            else:
                loop.run_until_complete(cleanup())
        except Exception as e:
            logger.error(f"Не удалось очистить БД: {e}")
    else:
        logger.info("Все тесты успешно пройдены")

@pytest.fixture(scope="function")
def sample_user_data():
    return {
        "username": "testuser",
        "is_active": True
    }

@pytest.fixture(scope="function")
def sample_item_data():
    return {
        "title": "Test Item",
        "description": "This is a test item description"
    }

@pytest.fixture(scope="function")
def created_user_id(client, sample_user_data):
    response = client.post("/users/", json=sample_user_data)
    assert response.status_code == 200
    user_id = response.json()["id"]
    logger.info(f"Создан тестовый пользователь с ID: {user_id}")
    yield user_id
    client.delete(f"/users/{user_id}")
    logger.info(f"Тестовый пользователь {user_id} удален")