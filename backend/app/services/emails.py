# app/services/emails.py
from typing import List
from datetime import datetime
import pandas as pd

from app.models import EmailRecord
from app.config import get_settings
from app.database import SessionLocal
from app.db_models import EmailRecordDB
from app.services.llm import classify_email, answer_product_inquiry, generate_auto_reply
from app.services.inventory import update_inventory_on_order

settings = get_settings()


def read_emails_from_sheet() -> List[EmailRecord]:
    """
    Reads email records from a Google Sheet.
    Expected columns in sheet: Email ID, From, Subject, Message
    """
    document_id = settings.INVENTORY_DOC_ID  # same doc ID, different sheet name
    sheet_name = settings.EMAILS_SHEET_NAME

    export_link = f"https://docs.google.com/spreadsheets/d/{document_id}/gviz/tq?tqx=out:csv&sheet={sheet_name}"
    df = pd.read_csv(export_link)

    df = df.rename(
        columns={
            "Email ID": "email_id",
            "From": "from_address",
            "Subject": "subject",
            "Message": "body",
        }
    )

    records: List[EmailRecord] = []
    for _, row in df.iterrows():
        email_id = str(row["email_id"])
        rec = EmailRecord(
            email_id=email_id,
            from_address=str(row["from_address"]),
            subject=str(row["subject"]),
            body=str(row["body"]),
            status="new",
            created_at=datetime.utcnow().isoformat(),
            updated_at=datetime.utcnow().isoformat(),
        )
        records.append(rec)
    return records


def process_new_emails() -> int:
    """
    Pipeline:
    - load emails from sheet
    - skip ones already in DB
    - classify each email via LLM
    - for inquiries -> answer via FAISS+LLM
    - generate auto-reply
    - store in SQLite
    """
    db = SessionLocal()
    processed_count = 0
    try:
        sheet_emails = read_emails_from_sheet()

        for email in sheet_emails:
            # Check if email_id already exists
            existing = (
                db.query(EmailRecordDB)
                .filter(EmailRecordDB.email_id == email.email_id)
                .first()
            )
            if existing:
                continue  # already processed/stored

            # 1) classify
            _, category = classify_email(email.email_id, email.subject, email.body)
            email.category = category

            # 2) if product inquiry -> retrieve product answer
            answer_text = None
            if category == "Product Inquiry":
                answer_text = answer_product_inquiry(email.body)

            # 3) if order request -> (optional) update inventory
            if category == "Order Request":
                # TODO: plug in your order-extraction logic here.
                order_items = []  # e.g. [{"product_id": "P001", "quantity": 2}]
                update_inventory_on_order(order_items)

            # 4) generate auto reply text
            reply = generate_auto_reply(category, email.subject, email.body, answer_text)
            email.auto_reply = reply
            email.status = "processed"
            now_iso = datetime.utcnow().isoformat()
            email.updated_at = now_iso

            # 5) store in DB
            db_email = EmailRecordDB(
                email_id=email.email_id,
                from_address=email.from_address,
                subject=email.subject,
                body=email.body,
                category=email.category,
                status=email.status,
                auto_reply=email.auto_reply,
            )
            db.add(db_email)
            processed_count += 1

        db.commit()
    finally:
        db.close()

    return processed_count


def get_emails_cache() -> List[EmailRecord]:
    """
    Read all emails from SQLite and map to Pydantic models.
    """
    db = SessionLocal()
    emails: List[EmailRecord] = []
    try:
        rows = db.query(EmailRecordDB).all()
        for r in rows:
            emails.append(
                EmailRecord(
                    email_id=r.email_id,
                    from_address=r.from_address,
                    subject=r.subject,
                    body=r.body,
                    category=r.category,
                    status=r.status,
                    auto_reply=r.auto_reply,
                    created_at=r.created_at.isoformat() if r.created_at else None,
                    updated_at=r.updated_at.isoformat() if r.updated_at else None,
                )
            )
    finally:
        db.close()
    return emails