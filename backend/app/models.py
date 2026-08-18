# app/models.py
from pydantic import BaseModel
from typing import Optional

# -------- Inventory --------

class InventoryItem(BaseModel):
    product_id: str
    name: str
    description: Optional[str] = None
    quantity: int
    price: float


# -------- Emails --------

class EmailRecord(BaseModel):
    email_id: str
    from_address: str
    subject: str
    body: str
    category: Optional[str] = None      # "Order Request" / "Product Inquiry" / "Other"
    status: str = "new"                 # "new" / "processed"
    auto_reply: Optional[str] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None


# -------- Dashboard Summary --------

class DashboardSummary(BaseModel):
    total_inventory_items: int
    total_stock: int
    low_stock_items: int
    total_emails: int
    processed_emails: int
    order_emails: int
    inquiry_emails: int


# -------- Email Processing Response --------

class ProcessEmailsResponse(BaseModel):
    message: str
    processed_count: int


# -------- LLM Product Inquiry Answer --------

class ProductInquiryAnswer(BaseModel):
    email_id: str
    answer: str


# -------- Auth Models (needed by auth_router) --------

class UserLogin(BaseModel):
    email: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"