import importlib

import pytest

PACKAGES = ["fastapi", "uvicorn", "dotenv", "requests", "sqlalchemy", "mysql.connector", "pandas",
            "numpy", "streamlit", "plotly", "sklearn", "pytest", "httpx"]


@pytest.mark.parametrize("name", PACKAGES)
def test_package_is_installed(name):
    importlib.import_module(name)


def test_settings_load():
    from Backend.config import settings
    assert isinstance(settings.DB_PORT, int)
    assert settings.database_url.startswith("mysql+mysqlconnector://")
