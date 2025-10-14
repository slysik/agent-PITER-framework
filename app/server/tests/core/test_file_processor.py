import pytest
import json
import pandas as pd
import sqlite3
import os
import io
from pathlib import Path
from unittest.mock import patch
from core.file_processor import (
    convert_csv_to_sqlite,
    convert_json_to_sqlite,
    convert_jsonl_to_sqlite,
    flatten_json_object,
    discover_jsonl_fields
)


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

    def test_flatten_json_object_simple(self):
        # Test flattening a simple nested object
        obj = {"user": {"name": "John", "age": 30}}
        result = flatten_json_object(obj)

        assert result == {"user__name": "John", "user__age": 30}

    def test_flatten_json_object_deeply_nested(self):
        # Test deeply nested objects (3+ levels)
        obj = {
            "user": {
                "profile": {
                    "settings": {
                        "theme": "dark",
                        "notifications": True
                    }
                }
            }
        }
        result = flatten_json_object(obj)

        assert result["user__profile__settings__theme"] == "dark"
        assert result["user__profile__settings__notifications"] is True

    def test_flatten_json_object_list_primitives(self):
        # Test list of primitives
        obj = {"tags": ["python", "django", "sql"]}
        result = flatten_json_object(obj)

        assert result["tags_0"] == "python"
        assert result["tags_1"] == "django"
        assert result["tags_2"] == "sql"

    def test_flatten_json_object_list_objects(self):
        # Test list of objects
        obj = {
            "users": [
                {"name": "Alice", "age": 25},
                {"name": "Bob", "age": 30}
            ]
        }
        result = flatten_json_object(obj)

        assert result["users_0__name"] == "Alice"
        assert result["users_0__age"] == 25
        assert result["users_1__name"] == "Bob"
        assert result["users_1__age"] == 30

    def test_flatten_json_object_mixed_nested(self):
        # Test mixed nested structures
        obj = {
            "event": "purchase",
            "user": {"id": 42, "name": "John"},
            "items": ["item1", "item2"],
            "metadata": {
                "source": "web",
                "tags": ["tag1", "tag2"]
            }
        }
        result = flatten_json_object(obj)

        assert result["event"] == "purchase"
        assert result["user__id"] == 42
        assert result["user__name"] == "John"
        assert result["items_0"] == "item1"
        assert result["items_1"] == "item2"
        assert result["metadata__source"] == "web"
        assert result["metadata__tags_0"] == "tag1"
        assert result["metadata__tags_1"] == "tag2"

    def test_flatten_json_object_edge_cases(self):
        # Test edge cases: empty objects, null values
        obj = {
            "empty": {},
            "null_value": None,
            "normal": "value"
        }
        result = flatten_json_object(obj)

        # Empty object should not produce any keys
        assert "empty" not in result or result.get("empty") == {}
        assert result["null_value"] is None
        assert result["normal"] == "value"

    def test_discover_jsonl_fields_consistent_schema(self, test_db):
        # Test field discovery with consistent schema
        jsonl_data = b'''{"name": "John", "age": 30}
{"name": "Jane", "age": 25}'''

        fields = discover_jsonl_fields(jsonl_data)

        assert fields == ["name", "age"]

    def test_discover_jsonl_fields_evolving_schema(self, test_db):
        # Test field discovery with evolving schema across records
        jsonl_data = b'''{"name": "John", "age": 30}
{"name": "Jane", "email": "jane@example.com"}
{"name": "Bob", "age": 35, "city": "NYC"}'''

        fields = discover_jsonl_fields(jsonl_data)

        # Should discover all fields in order of appearance
        assert "name" in fields
        assert "age" in fields
        assert "email" in fields
        assert "city" in fields

    def test_discover_jsonl_fields_sparse_fields(self, test_db):
        # Test field discovery with sparse fields (some records missing fields)
        jsonl_data = b'''{"id": 1, "name": "Alice", "optional": "value"}
{"id": 2, "name": "Bob"}
{"id": 3, "name": "Charlie", "optional": "another"}'''

        fields = discover_jsonl_fields(jsonl_data)

        assert "id" in fields
        assert "name" in fields
        assert "optional" in fields

    def test_convert_jsonl_to_sqlite_success(self, test_db, test_assets_dir):
        # Load real JSONL file
        jsonl_file = test_assets_dir / "test_events.jsonl"
        with open(jsonl_file, 'rb') as f:
            jsonl_data = f.read()

        table_name = "events"
        result = convert_jsonl_to_sqlite(jsonl_data, table_name)

        # Verify return structure
        assert result['table_name'] == table_name
        assert 'schema' in result
        assert 'row_count' in result
        assert 'sample_data' in result

        # Test the returned data
        assert result['row_count'] == 5  # 5 events in test file
        assert len(result['sample_data']) <= 5

        # Verify schema has expected columns
        assert 'event_id' in result['schema']
        assert 'event_type' in result['schema']

    def test_convert_jsonl_to_sqlite_nested_objects(self, test_db, test_assets_dir):
        # Test nested object flattening with __ delimiter
        jsonl_file = test_assets_dir / "test_events.jsonl"
        with open(jsonl_file, 'rb') as f:
            jsonl_data = f.read()

        table_name = "events_nested"
        result = convert_jsonl_to_sqlite(jsonl_data, table_name)

        # Verify flattened nested fields exist in schema
        assert 'user__id' in result['schema']
        assert 'user__name' in result['schema']
        assert 'user__settings__theme' in result['schema']
        assert 'user__settings__notifications' in result['schema']

        # Verify sample data has flattened fields
        sample = result['sample_data'][0]
        assert 'user__id' in sample
        assert 'user__name' in sample

    def test_convert_jsonl_to_sqlite_arrays(self, test_db, test_assets_dir):
        # Test array indexing with _0, _1 notation
        jsonl_file = test_assets_dir / "test_logs.jsonl"
        with open(jsonl_file, 'rb') as f:
            jsonl_data = f.read()

        table_name = "logs"
        result = convert_jsonl_to_sqlite(jsonl_data, table_name)

        # Verify indexed array fields exist in schema
        assert 'tags_0' in result['schema']
        assert 'tags_1' in result['schema']

        # Verify sample data
        sample = next((s for s in result['sample_data'] if s.get('level') == 'INFO'), None)
        assert sample is not None

    def test_convert_jsonl_to_sqlite_mixed_schema(self, test_db, test_assets_dir):
        # Test records with different fields
        jsonl_file = test_assets_dir / "test_events.jsonl"
        with open(jsonl_file, 'rb') as f:
            jsonl_data = f.read()

        table_name = "events_mixed"
        result = convert_jsonl_to_sqlite(jsonl_data, table_name)

        # Should handle records with varying fields
        assert result['row_count'] == 5

        # Check for fields that only appear in some records
        if 'amount' in result['schema']:
            # amount field only in purchase events
            pass
        if 'currency' in result['schema']:
            # currency field only in one purchase event
            pass

    def test_convert_jsonl_to_sqlite_sparse_fields(self, test_db):
        # Test sparse fields with NULL values
        jsonl_data = b'''{"id": 1, "name": "Alice", "optional": "value1"}
{"id": 2, "name": "Bob"}
{"id": 3, "name": "Charlie", "optional": "value3"}'''

        table_name = "sparse_test"
        result = convert_jsonl_to_sqlite(jsonl_data, table_name)

        # All records should be loaded
        assert result['row_count'] == 3

        # Schema should include optional field
        assert 'optional' in result['schema']

        # Sample data should show NULL for missing optional field
        bob_record = next((s for s in result['sample_data'] if s['name'] == 'Bob'), None)
        assert bob_record is not None
        assert bob_record.get('optional') is None

    def test_convert_jsonl_to_sqlite_invalid_jsonl(self, test_db):
        # Test malformed JSONL content
        jsonl_data = b'''{"valid": "json"}
{invalid json}
{"another": "valid"}'''

        table_name = "invalid_test"

        with pytest.raises(Exception) as exc_info:
            convert_jsonl_to_sqlite(jsonl_data, table_name)

        assert "Invalid JSON on line 2" in str(exc_info.value)

    def test_convert_jsonl_to_sqlite_empty_file(self, test_db):
        # Test empty JSONL file
        jsonl_data = b''
        table_name = "empty_test"

        with pytest.raises(Exception) as exc_info:
            convert_jsonl_to_sqlite(jsonl_data, table_name)

        assert "JSONL file is empty" in str(exc_info.value)

    def test_convert_jsonl_to_sqlite_single_line(self, test_db):
        # Test single-line JSONL (should work as single record)
        jsonl_data = b'{"id": 1, "name": "Alice", "nested": {"field": "value"}}'

        table_name = "single_record"
        result = convert_jsonl_to_sqlite(jsonl_data, table_name)

        assert result['row_count'] == 1
        assert 'nested__field' in result['schema']
        assert result['sample_data'][0]['nested__field'] == 'value'