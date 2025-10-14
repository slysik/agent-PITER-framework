import pytest
import json
import pandas as pd
import sqlite3
import os
import io
from pathlib import Path
from unittest.mock import patch
from core.file_processor import convert_csv_to_sqlite, convert_json_to_sqlite, convert_parquet_to_sqlite


@pytest.fixture
def test_db():
    """Create an in-memory test database"""
    # Create in-memory database
    conn = sqlite3.connect(':memory:')
    
    # Patch the database connection to use our in-memory database
    with patch('core.file_processor.sqlite3.connect') as mock_connect:
        mock_connect.return_value = conn
        yield conn
    
    conn.close()


@pytest.fixture
def test_assets_dir():
    """Get the path to test assets directory"""
    return Path(__file__).parent.parent / "assets"


class TestFileProcessor:
    
    def test_convert_csv_to_sqlite_success(self, test_db, test_assets_dir):
        # Load real CSV file
        csv_file = test_assets_dir / "test_users.csv"
        with open(csv_file, 'rb') as f:
            csv_data = f.read()
        
        table_name = "users"
        result = convert_csv_to_sqlite(csv_data, table_name)
        
        # Verify return structure
        assert result['table_name'] == table_name
        assert 'schema' in result
        assert 'row_count' in result
        assert 'sample_data' in result
        
        # Test the returned data
        assert result['row_count'] == 4  # 4 users in test file
        assert len(result['sample_data']) <= 5  # Should return up to 5 samples
        
        # Verify schema has expected columns (cleaned names)
        assert 'name' in result['schema']
        assert 'age' in result['schema'] 
        assert 'city' in result['schema']
        assert 'email' in result['schema']
        
        # Verify sample data structure and content
        john_data = next((item for item in result['sample_data'] if item['name'] == 'John Doe'), None)
        assert john_data is not None
        assert john_data['age'] == 25
        assert john_data['city'] == 'New York'
        assert john_data['email'] == 'john@example.com'
    
    def test_convert_csv_to_sqlite_column_cleaning(self, test_db, test_assets_dir):
        # Test column name cleaning with real file
        csv_file = test_assets_dir / "column_names.csv"
        with open(csv_file, 'rb') as f:
            csv_data = f.read()
        
        table_name = "test_users"
        result = convert_csv_to_sqlite(csv_data, table_name)
        
        # Verify columns were cleaned in the schema
        assert 'full_name' in result['schema']
        assert 'birth_date' in result['schema']
        assert 'email_address' in result['schema']
        assert 'phone_number' in result['schema']
        
        # Verify sample data has cleaned column names and actual content
        sample = result['sample_data'][0]
        assert 'full_name' in sample
        assert 'birth_date' in sample
        assert 'email_address' in sample
        assert sample['full_name'] == 'John Doe'
        assert sample['birth_date'] == '1990-01-15'
    
    def test_convert_csv_to_sqlite_with_inconsistent_data(self, test_db, test_assets_dir):
        # Test with CSV that has inconsistent row lengths - should raise error
        csv_file = test_assets_dir / "invalid.csv"
        with open(csv_file, 'rb') as f:
            csv_data = f.read()
        
        table_name = "inconsistent_table"
        
        # Pandas will fail on inconsistent CSV data
        with pytest.raises(Exception) as exc_info:
            convert_csv_to_sqlite(csv_data, table_name)
        
        assert "Error converting CSV to SQLite" in str(exc_info.value)
    
    def test_convert_json_to_sqlite_success(self, test_db, test_assets_dir):
        # Load real JSON file
        json_file = test_assets_dir / "test_products.json"
        with open(json_file, 'rb') as f:
            json_data = f.read()
        
        table_name = "products"
        result = convert_json_to_sqlite(json_data, table_name)
        
        # Verify return structure
        assert result['table_name'] == table_name
        assert 'schema' in result
        assert 'row_count' in result
        assert 'sample_data' in result
        
        # Test the returned data
        assert result['row_count'] == 3  # 3 products in test file
        assert len(result['sample_data']) == 3
        
        # Verify schema has expected columns
        assert 'id' in result['schema']
        assert 'name' in result['schema']
        assert 'price' in result['schema']
        assert 'category' in result['schema']
        assert 'in_stock' in result['schema']
        
        # Verify sample data structure and content
        laptop_data = next((item for item in result['sample_data'] if item['name'] == 'Laptop'), None)
        assert laptop_data is not None
        assert laptop_data['price'] == 999.99
        assert laptop_data['category'] == 'Electronics'
        assert laptop_data['in_stock'] == True
    
    def test_convert_json_to_sqlite_invalid_json(self):
        # Test with invalid JSON
        json_data = b'invalid json'
        table_name = "test_table"
        
        with pytest.raises(Exception) as exc_info:
            convert_json_to_sqlite(json_data, table_name)
        
        assert "Error converting JSON to SQLite" in str(exc_info.value)
    
    def test_convert_json_to_sqlite_not_array(self):
        # Test with JSON that's not an array
        json_data = b'{"name": "John", "age": 25}'
        table_name = "test_table"
        
        with pytest.raises(Exception) as exc_info:
            convert_json_to_sqlite(json_data, table_name)
        
        assert "JSON must be an array of objects" in str(exc_info.value)
    
    def test_convert_json_to_sqlite_empty_array(self):
        # Test with empty JSON array
        json_data = b'[]'
        table_name = "test_table"

        with pytest.raises(Exception) as exc_info:
            convert_json_to_sqlite(json_data, table_name)

        assert "JSON array is empty" in str(exc_info.value)

    def test_convert_parquet_to_sqlite_success(self, test_db, test_assets_dir):
        # Load real Parquet file
        parquet_file = test_assets_dir / "test_employees.parquet"
        with open(parquet_file, 'rb') as f:
            parquet_data = f.read()

        table_name = "employees"
        result = convert_parquet_to_sqlite(parquet_data, table_name)

        # Verify return structure
        assert result['table_name'] == table_name
        assert 'schema' in result
        assert 'row_count' in result
        assert 'sample_data' in result

        # Test the returned data
        assert result['row_count'] == 5  # 5 employees in test file
        assert len(result['sample_data']) == 5

        # Verify schema has expected columns (cleaned names)
        assert 'id' in result['schema']
        assert 'name' in result['schema']
        assert 'department' in result['schema']
        assert 'salary' in result['schema']
        assert 'hire_date' in result['schema']

        # Verify sample data structure and content
        alice_data = next((item for item in result['sample_data'] if item['name'] == 'Alice Johnson'), None)
        assert alice_data is not None
        assert alice_data['id'] == 1
        assert alice_data['department'] == 'Engineering'
        assert alice_data['salary'] == 95000

    def test_convert_parquet_to_sqlite_column_cleaning(self, test_db, test_assets_dir):
        # Create a Parquet file with column names that need cleaning
        df = pd.DataFrame({
            'Employee ID': [1, 2],
            'Full-Name': ['Alice Johnson', 'Bob Smith'],
            'Department Name': ['Engineering', 'Sales']
        })
        parquet_bytes = io.BytesIO()
        df.to_parquet(parquet_bytes, engine='pyarrow', index=False)
        parquet_data = parquet_bytes.getvalue()

        table_name = "test_employees"
        result = convert_parquet_to_sqlite(parquet_data, table_name)

        # Verify columns were cleaned in the schema
        assert 'employee_id' in result['schema']
        assert 'full_name' in result['schema']
        assert 'department_name' in result['schema']

        # Verify sample data has cleaned column names
        sample = result['sample_data'][0]
        assert 'employee_id' in sample
        assert 'full_name' in sample
        assert 'department_name' in sample
        assert sample['full_name'] == 'Alice Johnson'

    def test_convert_parquet_to_sqlite_with_sales_data(self, test_db, test_assets_dir):
        # Load real sales Parquet file
        parquet_file = test_assets_dir / "test_sales.parquet"
        with open(parquet_file, 'rb') as f:
            parquet_data = f.read()

        table_name = "sales"
        result = convert_parquet_to_sqlite(parquet_data, table_name)

        # Verify return structure
        assert result['table_name'] == table_name
        assert result['row_count'] == 6  # 6 sales in test file

        # Verify schema
        assert 'transaction_id' in result['schema']
        assert 'product' in result['schema']
        assert 'amount' in result['schema']
        assert 'date' in result['schema']

        # Verify sample data content
        laptop_sale = next((item for item in result['sample_data'] if item['transaction_id'] == 101), None)
        assert laptop_sale is not None
        assert laptop_sale['product'] == 'Laptop'
        assert laptop_sale['amount'] == 1299.99

    def test_convert_parquet_to_sqlite_invalid_parquet(self, test_db):
        # Test with invalid Parquet data
        parquet_data = b'invalid parquet data'
        table_name = "test_table"

        with pytest.raises(Exception) as exc_info:
            convert_parquet_to_sqlite(parquet_data, table_name)

        assert "Error converting Parquet to SQLite" in str(exc_info.value)

    def test_convert_parquet_to_sqlite_table_name_sanitization(self, test_db):
        # Create a simple Parquet file
        df = pd.DataFrame({'id': [1, 2], 'name': ['Alice', 'Bob']})
        parquet_bytes = io.BytesIO()
        df.to_parquet(parquet_bytes, engine='pyarrow', index=False)
        parquet_data = parquet_bytes.getvalue()

        # Test with table name that needs sanitization
        table_name = "sales-2024.parquet"
        result = convert_parquet_to_sqlite(parquet_data, table_name)

        # Verify table name was sanitized (special characters replaced with underscores)
        assert result['table_name'] == 'sales_2024'
        assert result['row_count'] == 2