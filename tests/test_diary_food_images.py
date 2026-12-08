"""Diary photos follow exact food identity and never cross account boundaries."""
from datetime import date
from io import BytesIO

import pytest
from PIL import Image
from sqlalchemy.orm import Session

from app import food_media
from app.core.config import Settings
from app.models import Food, FoodLog
from test_integration import api, body, TODAY


@pytest.fixture
def photos(api, tmp_path, monkeypatch):
    settings = Settings(_env_file=None, food_media_dir=str(tmp_path))
    monkeypatch.setattr(food_media, "get_settings", lambda: settings)
    return api


def upload(client, path, color, user=1):
    photo = BytesIO()
    Image.new("RGB", (24, 18), color).save(photo, format="PNG")
    body(client.put(path, headers=client.user_headers(user), files={
        "image": ("food.png", photo.getvalue(), "image/png")}))


def log_food(client, **source):
    return body(client.post("/api/v1/food-logs", json={
        **source, "grams": 100, "meal_type": "lunch", "log_date": TODAY}), 201)


def personal_food(client, user=1):
    return body(client.post("/api/v1/custom-foods", headers=client.user_headers(user), json={
        "name": "Rice", "calories_per_100g": 200, "protein_per_100g": 10,
        "carb_per_100g": 30, "fat_per_100g": 3}), 201)


def test_existing_catalog_log_uses_photo_without_rewriting_snapshot(photos):
    # Old catalog logs already have food_id; adding an image later also works.
    log = log_food(photos, food_id=1)
    image_url = f"/api/v1/food-logs/{log['id']}/image"
    assert photos.get(image_url).status_code == 404
    upload(photos, "/api/v1/admin/foods/1/image", "red", user=3)
    expected = photos.get("/api/v1/foods/1/image").content
    actual = photos.get(image_url)
    assert actual.status_code == 200 and actual.content == expected
    assert actual.headers["content-type"] == "image/jpeg"
    assert actual.headers["cache-control"] == "private, no-store"
    assert photos.get(image_url, headers=photos.user_headers(2)).status_code == 404
    assert photos.get(image_url, headers={"Authorization": ""}).status_code == 401
    with Session(photos.test_engine) as db:
        food = db.get(Food, 1)
        food.name = "Renamed rice"
        food.calories_per_100g = 999
        food.is_active = False
        db.commit()
    assert photos.get("/api/v1/foods/1/image").status_code == 404
    assert photos.get(image_url).content == expected
    saved = body(photos.get("/api/v1/food-logs", params={"date": TODAY}))[0]
    assert saved["food_name"] == "Rice" and saved["calories_kcal"] == 100


def test_personal_source_survives_reload_and_cannot_collide_with_catalog(photos):
    personal = personal_food(photos)
    assert personal["id"] == 1  # Same numeric ID, different source table.
    upload(photos, "/api/v1/admin/foods/1/image", "red", user=3)
    upload(photos, "/api/v1/custom-foods/1/image", "blue")
    catalog_log = log_food(photos, food_id=1)
    personal_log = log_food(photos, custom_food_id=personal["id"])
    assert personal_log["food_id"] is None and personal_log["custom_food_id"] == 1
    personal_bytes = photos.get("/api/v1/custom-foods/1/image").content
    catalog_bytes = photos.get("/api/v1/foods/1/image").content
    assert personal_bytes != catalog_bytes
    assert photos.get(f"/api/v1/food-logs/{personal_log['id']}/image").content == personal_bytes
    assert photos.get(f"/api/v1/food-logs/{catalog_log['id']}/image").content == catalog_bytes
    for logs in (
        body(photos.get("/api/v1/food-logs", params={"date": TODAY})),
        body(photos.get("/api/v1/dashboard/daily", params={"date": TODAY}))["food_logs"],
        body(photos.get("/api/v1/history/daily", params={"date": TODAY}))["dashboard"]["food_logs"],
    ):
        assert next(row for row in logs if row["id"] == personal_log["id"])["custom_food_id"] == 1
    # Editing log quantity keeps the source link and the stored nutrition basis.
    edited = body(photos.put(f"/api/v1/food-logs/{personal_log['id']}", json={
        "grams": 50, "meal_type": "dinner", "meal_time": "18:30"}))
    assert edited["custom_food_id"] == 1 and edited["calories_kcal"] == 100
    assert photos.get(f"/api/v1/food-logs/{personal_log['id']}/image",
                      headers=photos.user_headers(2)).status_code == 404


def test_deleted_personal_food_preserves_diary_and_falls_back_safely(photos):
    food = personal_food(photos)
    upload(photos, f"/api/v1/custom-foods/{food['id']}/image", "blue")
    log = log_food(photos, custom_food_id=food["id"])
    assert photos.delete(f"/api/v1/custom-foods/{food['id']}").status_code == 204
    saved = body(photos.get("/api/v1/food-logs", params={"date": TODAY}))[0]
    assert saved["custom_food_id"] is None
    assert saved["food_name"] == log["food_name"]
    assert saved["calories_kcal"] == log["calories_kcal"]
    assert photos.get(f"/api/v1/food-logs/{log['id']}/image").status_code == 404


def test_legacy_snapshot_is_not_matched_by_name_and_foreign_personal_source_is_private(photos):
    foreign = personal_food(photos, user=2)
    upload(photos, f"/api/v1/custom-foods/{foreign['id']}/image", "blue", user=2)
    upload(photos, "/api/v1/admin/foods/1/image", "red", user=3)
    with Session(photos.test_engine) as db:
        for custom_id in (None, foreign["id"]):
            db.add(FoodLog(user_id=1, food_id=None, custom_food_id=custom_id,
                log_date=date.fromisoformat(TODAY), meal_type="lunch", grams=100,
                food_name="Rice", calories_kcal=100, protein_g=5, carb_g=20, fat_g=1))
        db.commit()
    for log in body(photos.get("/api/v1/food-logs", params={"date": TODAY})):
        assert photos.get(f"/api/v1/food-logs/{log['id']}/image").status_code == 404
    assert photos.get("/api/v1/food-logs/99999/image").status_code == 404


def test_saved_catalog_meal_has_diary_photo(photos):
    upload(photos, "/api/v1/admin/foods/1/image", "red", user=3)
    meal = body(photos.post("/api/v1/saved-meals", json={
        "name": "Rice lunch", "items": [{"food_id": 1, "grams": 120}]}), 201)
    log = body(photos.post(f"/api/v1/saved-meals/{meal['id']}/log", json={
        "meal_type": "lunch", "log_date": TODAY}))[0]
    assert log["food_id"] == 1 and log["custom_food_id"] is None
    assert photos.get(f"/api/v1/food-logs/{log['id']}/image").content == photos.get(
        "/api/v1/foods/1/image").content
