import dlt
import requests
import os

FLASK_API_URL = os.getenv("FLASK_API_URL", "http://mock-server:5000/api/customers")

def fetch_flask_data():
    """Generator that fetches all data from Flask API handling pagination."""
    page = 1
    limit = 10
    while True:
        response = requests.get(f"{FLASK_API_URL}?page={page}&limit={limit}")
        response.raise_for_status()
        res_data = response.json()
        
        data = res_data.get("data", [])
        if not data:
            break
            
        yield data
        
        if len(data) < limit:
            break
        page += 1

def run_ingestion():
    """Ingests data from Flask to PostgreSQL using dlt."""
    total_records = 0
    def counting_generator():
        nonlocal total_records
        for data in fetch_flask_data():
            total_records += len(data)
            yield data

    try:
        pipeline = dlt.pipeline(
            pipeline_name="customer_ingestion",
            destination="postgres",
            dataset_name="public"
        )
        
        info = pipeline.run(
            counting_generator(),
            table_name="customers",
            write_disposition="merge",
            primary_key="customer_id",
            columns={
                "account_balance": {"data_type": "double"},
                "date_of_birth": {"data_type": "date"},
                "created_at": {"data_type": "timestamp"}
            }
        )
        print(f"Ingestion info: {info}")
        return total_records
    except Exception as e:
        print(f"Error during ingestion: {str(e)}")
        raise e
