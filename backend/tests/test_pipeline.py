import json
from decimal import Decimal

import pytest

from app.pipeline.collectors.base import Collector, Listing
from app.pipeline.collectors.html_cards import HtmlCardsCollector, parse_cards
from app.pipeline.collectors.http_json import HttpJsonCollector, to_decimal
from app.pipeline.collectors.mock import MockCollector
from app.pipeline.matching import extract_size, find_fuzzy_match, match_key
from app.pipeline.refresh import run_refresh
from app.models import MarketProduct, ProductPrice
from tests.conftest import auth


@pytest.mark.parametrize("text,size", [
    ("Amul Milk 500 ml", "500ml"), ("Oil (1 Ltr)", "1l"), ("Oil 1000ml", "1l"),
    ("Atta 5kg", "5kg"), ("Salt 1000 g", "1kg"), ("Bread 400gm", "400g"), ("No size here", ""),
])
def test_extract_size(text, size):
    assert extract_size(text) == size


def test_same_product_with_different_names_gets_same_key():
    assert match_key("Amul Taaza Toned Fresh Milk 500 ml", "Amul") == match_key("Amul Taaza Toned Milk (500ml)", "Amul")
    assert match_key("Tata Salt 1kg", "Tata") != match_key("Tata Salt 500g", "Tata")


def test_fuzzy_match_needs_same_brand_and_size():
    candidates = {match_key("Parle-G Original Glucose Biscuits 800 g", "Parle"): "Parle-G Original Glucose Biscuits 800 g"}
    key = match_key("Parle G Glucose Biscuits Original (800g)", "Parle")
    assert find_fuzzy_match(key, "Parle G Glucose Biscuits Original (800g)", candidates) is not None
    other_size = match_key("Parle G Glucose Biscuits (250g)", "Parle")
    assert find_fuzzy_match(other_size, "Parle G Glucose Biscuits (250g)", candidates) is None


def test_mock_collector_reads_sample_feed():
    listings = MockCollector("blinkit").collect()
    milk = next(item for item in listings if "Milk" in item.name)
    assert milk.price == Decimal("34") and milk.platform == "blinkit"


class FakeResponse:
    def __init__(self, payload, status=200):
        self.payload, self.status_code = payload, status

    def json(self):
        return self.payload

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(f"HTTP {self.status_code}")


class FakeSession:
    def __init__(self, pages):
        self.pages, self.calls = pages, []

    def get(self, url, params, timeout):
        self.calls.append(params)
        return FakeResponse(self.pages[params["page"] - 1] if params["page"] <= len(self.pages) else {"data": {"items": []}})


def test_http_collector_paginates_maps_fields_and_rate_limits():
    pages = [
        {"data": {"items": [{"title": "Tata Salt 1 kg", "pricing": {"sp": "₹26", "mrp": "30"}, "stock": True, "eta": 9},
                            {"title": "Broken row without price", "pricing": {}}]}},
        {"data": {"items": [{"title": "Maggi 70g", "pricing": {"sp": 15}, "stock": False}]}},
    ]
    sleeps = []
    collector = HttpJsonCollector(
        "zepto", "https://partner.example/api", session=FakeSession(pages), sleep=sleeps.append, min_interval=0.5,
        fields={"items": "data.items", "name": "title", "price": "pricing.sp", "mrp": "pricing.mrp",
                "in_stock": "stock", "eta": "eta"},
    )
    listings = collector.collect()
    assert [(item.name, item.price, item.in_stock) for item in listings] == [
        ("Tata Salt 1 kg", Decimal("26"), True), ("Maggi 70g", Decimal("15"), False)]
    assert listings[0].mrp == Decimal("30") and listings[0].delivery_minutes == 9
    assert [c["page"] for c in collector.session.calls] == [1, 2, 3]
    assert sleeps == [0.5, 0.5]


def test_to_decimal_handles_rupee_strings():
    assert to_decimal("₹1,299.50") == Decimal("1299.50")
    assert to_decimal("abc") is None and to_decimal(None) is None


def test_html_parser_reads_product_cards():
    html = """
    <div data-product><span class="name">Amul Butter 100 g</span><span class="price">₹57</span>
      <s class="mrp">₹60</s><img src="/b.png"></div>
    <div data-product><span class="name">Curd 400g</span><span class="price">₹45</span><em class="out-of-stock"></em></div>
    <div data-product><span class="name">No price</span></div>"""
    listings = HtmlCardsCollector("instamart", lambda: html).collect()
    assert [(item.name, item.price, item.in_stock) for item in listings] == [
        ("Amul Butter 100 g", Decimal("57"), True), ("Curd 400g", Decimal("45"), False)]
    assert listings[0].mrp == Decimal("60") and listings[0].image_url == "/b.png"
    assert parse_cards("<p>nothing</p>", "x") == []


class BrokenCollector(Collector):
    platform = "zepto"

    def collect(self):
        raise ConnectionError("blocked")


class OneItem(Collector):
    def __init__(self, platform, name, price, in_stock=True):
        self.platform, self.name, self.price, self.in_stock = platform, name, price, in_stock

    def collect(self):
        return [Listing(platform=self.platform, name=self.name, brand="Amul", price=Decimal(self.price),
                        mrp=Decimal("40"), in_stock=self.in_stock, delivery_minutes=10)]


def test_refresh_matches_upserts_and_survives_a_failing_source(db):
    report = run_refresh(db, [OneItem("blinkit", "Amul Taaza Toned Milk 500 ml", "34"),
                              OneItem("instamart", "Amul Taaza Toned Milk (500ml)", "33"),
                              BrokenCollector()])
    assert report["products_upserted"] == 1 and report["prices_upserted"] == 2
    assert {c["platform"]: c["status"] for c in report["collectors"]} == {
        "blinkit": "ok", "instamart": "ok", "zepto": "error"}

    run_refresh(db, [OneItem("blinkit", "Amul Taaza Toned Milk 500 ml", "31")])  # price changes
    assert db.query(MarketProduct).count() == 1
    assert sorted(p.price for p in db.query(ProductPrice)) == [Decimal("31"), Decimal("33")]


def test_compare_api_highlights_lowest_and_filters(client, db):
    run_refresh(db)  # full sample feed: 14 products on 3 platforms
    r = client.get("/api/compare?q=amul milk")
    assert r.status_code == 200
    [milk] = r.json()
    assert milk["lowest_price"] == "32.00" and milk["lowest_platform"] == "Zepto" and milk["max_saving"] == "2.00"
    prices = {p["platform"]["slug"]: p for p in milk["prices"]}
    assert prices["zepto"]["is_lowest"] and not prices["blinkit"]["is_lowest"]
    assert prices["blinkit"]["fetched_at"].endswith("+00:00")

    # Out-of-stock prices never count as the lowest.
    [maggi] = client.get("/api/compare?q=maggi").json()
    assert maggi["lowest_price"] == "14.00"
    instamart = next(p for p in maggi["prices"] if p["platform"]["slug"] == "instamart")
    assert instamart["in_stock"] is False and instamart["is_lowest"] is False
    assert len(client.get("/api/compare?q=maggi&in_stock_only=true").json()[0]["prices"]) == 2

    lowest = [Decimal(p["lowest_price"]) for p in client.get("/api/compare?sort=price_asc").json()]
    assert lowest == sorted(lowest) and len(lowest) == 14
    assert all(Decimal(p["lowest_price"]) <= 30 for p in client.get("/api/compare?max_price=30").json())
    assert [p["name"] for p in client.get("/api/compare?category=Oils").json()] == [
        "Fortune Sunlite Refined Sunflower Oil 1 L"]
    only_zepto = client.get("/api/compare?platform=zepto").json()
    assert all(len(p["prices"]) == 1 for p in only_zepto)
    assert client.get("/api/compare?min_price=50&max_price=10").status_code == 400
    assert {p["slug"] for p in client.get("/api/compare/platforms").json()} == {"blinkit", "zepto", "instamart"}
    assert "Dairy" in client.get("/api/compare/categories").json()


def test_admin_can_trigger_price_refresh(client, admin, customer):
    assert client.post("/api/admin/prices/refresh", headers=auth(customer)).status_code == 403
    r = client.post("/api/admin/prices/refresh", headers=auth(admin))
    assert r.status_code == 200 and r.json()["products_upserted"] == 14
