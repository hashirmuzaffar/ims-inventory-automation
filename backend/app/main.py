# app/main.py
from fastapi import FastAPI, BackgroundTasks, Depends
from typing import List

from app.models import InventoryItem, EmailRecord, DashboardSummary, ProcessEmailsResponse
from app.services.inventory import get_inventory_cache, sync_inventory_from_sheet
from app.services.emails import get_emails_cache, process_new_emails
from app.config import get_settings
from app.services.llm import build_product_vector_store
from app.database import engine
from app.db_models import Base, InventoryItemDB, EmailRecordDB
from app.routes.auth_router import router as auth_router
from app.auth.jwt_handler import verify_access_token
settings = get_settings()

app = FastAPI(
    title="Inventory & Email Automation API",
    description="FastAPI backend for inventory (Google Sheets) + email LLM automation with SQLite persistence.",
    version="1.1.0",
)
app.include_router(auth_router)
@app.on_event("startup")
def on_startup():
    print("[startup] Creating tables (if not exist)...")
    Base.metadata.create_all(bind=engine)
    print("[startup] Syncing inventory and initializing product vector store...")
    sync_inventory_from_sheet()
    build_product_vector_store()
    print("[startup] Ready.")


@app.get("/inventory", response_model=List[InventoryItem])
def get_inventory(user=Depends(verify_access_token)):
    """
    Return current inventory list.
    """
    return get_inventory_cache()


@app.post("/inventory/sync", response_model=List[InventoryItem])
def sync_inventory(user=Depends(verify_access_token)):
    """
    Force re-sync inventory from Google Sheets.
    """
    return sync_inventory_from_sheet()


@app.get("/emails", response_model=List[EmailRecord])
def list_emails(user=Depends(verify_access_token)):
    """
    Return all emails currently stored in SQLite.
    """
    return get_emails_cache()


@app.post("/emails/process", response_model=ProcessEmailsResponse)
def process_emails(background_tasks: BackgroundTasks, user=Depends(verify_access_token)):
    """
    Trigger processing of new emails (loads from sheet, classifies, answers inquiries,
    generates auto-replies, and stores to SQLite).
    """
    def bg_task():
        count = process_new_emails()
        print(f"[emails] Processed {count} new emails.")

    background_tasks.add_task(bg_task)
    return ProcessEmailsResponse(
        message="Email processing started in background.",
        processed_count=0,
    )


@app.get("/dashboard/summary", response_model=DashboardSummary)
def dashboard_summary(user=Depends(verify_access_token)):
    """
    Return basic stats for your dashboard, using SQLite data.
    """
    from app.database import SessionLocal
    from app.db_models import InventoryItemDB, EmailRecordDB

    db = SessionLocal()
    try:
        total_items = db.query(InventoryItemDB).count()
        total_stock = sum(i.quantity for i in db.query(InventoryItemDB).all())
        low_stock_items = (
            db.query(InventoryItemDB)
            .filter(InventoryItemDB.quantity < settings.LOW_STOCK_THRESHOLD)
            .count()
        )

        total_emails = db.query(EmailRecordDB).count()
        processed_emails = (
            db.query(EmailRecordDB)
            .filter(EmailRecordDB.status == "processed")
            .count()
        )
        order_emails = (
            db.query(EmailRecordDB)
            .filter(EmailRecordDB.category == "Order Request")
            .count()
        )
        inquiry_emails = (
            db.query(EmailRecordDB)
            .filter(EmailRecordDB.category == "Product Inquiry")
            .count()
        )
    finally:
        db.close()

    return DashboardSummary(
        total_inventory_items=total_items,
        total_stock=total_stock,
        low_stock_items=low_stock_items,
        total_emails=total_emails,
        processed_emails=processed_emails,
        order_emails=order_emails,
        inquiry_emails=inquiry_emails,
    )