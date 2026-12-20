from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from interface.frontend import create_frontend_router


@pytest.fixture
def dist_dir(tmp_path: Path) -> Path:
    dist_dir = tmp_path / "dist"
    (dist_dir / "assets").mkdir(parents=True)
    (dist_dir / "index.html").write_text("<html>app</html>")
    (dist_dir / "assets" / "app.js").write_text("console.log('app')")
    (tmp_path / "secret.txt").write_text("secret")
    return dist_dir


@pytest.fixture
def client(dist_dir: Path) -> TestClient:
    app = FastAPI()
    app.include_router(create_frontend_router(dist_dir))
    return TestClient(app)


def test_serves_built_files(client: TestClient):
    assert client.get("/assets/app.js").text == "console.log('app')"


@pytest.mark.parametrize("path", ["/", "/blend", "/login/success?user_id=jelle"])
def test_pages_get_the_react_app(client: TestClient, path: str):
    assert client.get(path).text == "<html>app</html>"


def test_missing_asset_is_not_found(client: TestClient):
    assert client.get("/assets/gone.js").status_code == 404


@pytest.mark.parametrize("path", ["/../secret.txt", "/%2e%2e/secret.txt", "/assets/..%2f..%2fsecret.txt"])
def test_files_outside_the_build_are_never_served(client: TestClient, path: str):
    assert client.get(path).text != "secret"


def test_without_a_build_pages_are_not_found(tmp_path: Path):
    app = FastAPI()
    app.include_router(create_frontend_router(tmp_path / "missing"))

    assert TestClient(app).get("/blend").status_code == 404
