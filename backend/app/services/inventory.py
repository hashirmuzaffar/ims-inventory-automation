# app/services/inventory.py
from typing import List
import pandas as pd

from app.models import InventoryItem
from app.config import get_settings
from app.database import SessionLocal
from app.db_models import InventoryItemDB

settings = get_settings()


def read_sheet(document_id: str, sheet_name: str) -> pd.DataFrame:
    export_link = f"https://docs.google.com/spreadsheets/d/{document_id}/gviz/tq?tqx=out:csv&sheet={sheet_name}"
    df = pd.read_csv(export_link)
    return df


def sync_inventory_from_sheet() -> List[InventoryItem]:
    """
    Read inventory from Google Sheets and upsert into SQLite.
    """
    df = read_sheet(settings.INVENTORY_DOC_ID, settings.INVENTORY_SHEET_NAME)

    # Adapt to your actual column names
    df = df.rename(
        columns={
            "Product ID": "product_id",
            "Product Name": "name",
            "Description": "description",
            "Qty": "quantity",
            "Price": "price",
        }
    )

    db = SessionLocal()
    try:
        for _, row in df.iterrows():
            product_id = str(row["product_id"])
            name = str(row["name"])
            description = str(row.get("description", "") or "")
            quantity = int(row["quantity"])
            price = float(row["price"])

            existing = (
                db.query(InventoryItemDB)
                .filter(InventoryItemDB.product_id == product_id)
                .first()
            )
            if existing:
                existing.name = name
                existing.description = description
                existing.quantity = quantity
                existing.price = price
            else:
                db_item = InventoryItemDB(
                    product_id=product_id,
                    name=name,
                    description=description,
                    quantity=quantity,
                    price=price,
                )
                db.add(db_item)
        db.commit()
    finally:
        db.close()

    return get_inventory_cache()


def get_inventory_cache() -> List[InventoryItem]:
    """
    Now reads from SQLite instead of in-memory cache.
    """
    db = SessionLocal()
    items: List[InventoryItem] = []
    try:
        rows = db.query(InventoryItemDB).all()
        for r in rows:
            items.append(
                InventoryItem(
                    product_id=r.product_id,
                    name=r.name,
                    description=r.description,
                    quantity=r.quantity,
                    price=r.price,
                )
            )
    finally:
        db.close()
    return items


def update_inventory_on_order(order_items: List[dict]):
    """
    Decrease inventory quantities based on an order.
    order_items: list of {"product_id": "...", "quantity": int}
    """
    if not order_items:
        return
    db = SessionLocal()
    try:
        for ordered in order_items:
            pid = str(ordered.get("product_id"))
            qty = int(ordered.get("quantity", 0))
            item = (
                db.query(InventoryItemDB)
                .filter(InventoryItemDB.product_id == pid)
                .first()
            )
            if item:
                item.quantity = max(item.quantity - qty, 0)
        db.commit()
    finally:
        db.close()