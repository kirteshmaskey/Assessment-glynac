from fastapi import FastAPI, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from database import get_db, engine, Base
from models.customer import Customer
from services.ingestion import run_ingestion
import math

import time
from sqlalchemy.exc import OperationalError

# Retry logic for database connection
def init_db():
    retries = 5
    while retries > 0:
        try:
            Base.metadata.create_all(bind=engine)
            print("Database tables created successfully.")
            break
        except OperationalError as e:
            retries -= 1
            print(f"Database not ready, retrying... ({retries} retries left)")
            time.sleep(5)
    else:
        print("Could not connect to database after several retries.")

init_db()

app = FastAPI(title="Pipeline Service API")

@app.post("/api/ingest")
def ingest_data():
    try:
        count = run_ingestion()
        return {
            "status": "success", 
            "records_processed": count
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/customers")
def get_customers(
    page: int = Query(1, ge=1), 
    limit: int = Query(10, ge=1, le=100), 
    db: Session = Depends(get_db)
):
    offset = (page - 1) * limit
    total = db.query(Customer).count()
    customers = db.query(Customer).offset(offset).limit(limit).all()
    
    return {
        "data": customers,
        "total": total,
        "page": page,
        "limit": limit,
        "total_pages": math.ceil(total / limit)
    }

@app.get("/api/customers/{customer_id}")
def get_customer(customer_id: str, db: Session = Depends(get_db)):
    customer = db.query(Customer).filter(Customer.customer_id == customer_id).first()
    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found")
    return customer
