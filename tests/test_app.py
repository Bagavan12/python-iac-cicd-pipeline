"""Tests for the Flask application's HTTP endpoints.

These check the integration requirements in README.md:
- GET /       returns HTTP 200 and shows the menu.
- GET /health returns HTTP 200 and {"status": "ok"}.
"""

import pytest

from app import MENU

ALL_ITEMS = [item for group in MENU for item in group["items"]]


def test_menu_data_is_not_empty():
    assert MENU, "MENU has no categories"
    assert ALL_ITEMS, "MENU has no items"


# ---- GET / ---------------------------------------------------------------

def test_home_returns_200_html(client):
    response = client.get("/")
    assert response.status_code == 200
    assert response.mimetype == "text/html"


def test_home_shows_restaurant_name(client):
    page = client.get("/").get_data(as_text=True)
    assert "Selera Corner" in page


@pytest.mark.parametrize("category", [group["category"] for group in MENU])
def test_home_shows_every_category(client, category):
    page = client.get("/").get_data(as_text=True)
    assert category in page


@pytest.mark.parametrize("item", ALL_ITEMS, ids=lambda item: item["name"])
def test_home_shows_every_item_with_price(client, item):
    page = client.get("/").get_data(as_text=True)
    assert item["name"] in page
    assert f"RM {item['price']:.2f}" in page


def test_home_links_stylesheet(client):
    page = client.get("/").get_data(as_text=True)
    assert "/static/style.css" in page


def test_stylesheet_is_served(client):
    response = client.get("/static/style.css")
    assert response.status_code == 200
    assert response.mimetype == "text/css"
    response.close()


# ---- GET /health -----------------------------------------------------------

def test_health_returns_200_ok(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.is_json
    assert response.get_json() == {"status": "ok"}


# ---- Error handling --------------------------------------------------------

def test_unknown_page_returns_404(client):
    assert client.get("/does-not-exist").status_code == 404


@pytest.mark.parametrize("path", ["/", "/health"])
def test_post_is_not_allowed(client, path):
    assert client.post(path).status_code == 405
