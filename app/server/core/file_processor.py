import json
import pandas as pd
import sqlite3
import io
import re
from typing import Dict, Any, List, Set
from .sql_security import (
    execute_query_safely,
    validate_identifier,
    SQLSecurityError
)
from .constants import NESTED_FIELD_DELIMITER, LIST_INDEX_PREFIX

def sanitize_table_name(table_name: str) -> str:
    """
    Sanitize table name for SQLite by removing/replacing bad characters
    and validating against SQL injection
    """
    # Remove file extension if present
    if '.' in table_name:
        table_name = table_name.rsplit('.', 1)[0]
    
    # Replace bad characters with underscores
    sanitized = re.sub(r'[^a-zA-Z0-9_]', '_', table_name)
    
    # Ensure it starts with a letter or underscore
    if sanitized and not sanitized[0].isalpha() and sanitized[0] != '_':
        sanitized = '_' + sanitized
    
    # Ensure it's not empty
    if not sanitized:
        sanitized = 'table'
    
    # Validate the sanitized name
    try:
        validate_identifier(sanitized, "table")
    except SQLSecurityError:
        # If validation fails, use a safe default
        sanitized = f"table_{hash(table_name) % 100000}"
    
    return sanitized

def convert_csv_to_sqlite(csv_content: bytes, table_name: str) -> Dict[str, Any]:
    """
    Convert CSV file content to SQLite table
    """
    try:
        # Sanitize table name
        table_name = sanitize_table_name(table_name)
        
        # Read CSV into pandas DataFrame
        df = pd.read_csv(io.BytesIO(csv_content))
        
        # Clean column names
        df.columns = [col.lower().replace(' ', '_').replace('-', '_') for col in df.columns]
        
        # Connect to SQLite database
        conn = sqlite3.connect("db/database.db")
        
        # Write DataFrame to SQLite
        df.to_sql(table_name, conn, if_exists='replace', index=False)
        
        # Get schema information using safe query execution
        cursor_info = execute_query_safely(
            conn,
            "PRAGMA table_info({table})",
            identifier_params={'table': table_name}
        )
        columns_info = cursor_info.fetchall()
        
        schema = {}
        for col in columns_info:
            schema[col[1]] = col[2]  # column_name: data_type
        
        # Get sample data using safe query execution
        cursor_sample = execute_query_safely(
            conn,
            "SELECT * FROM {table} LIMIT 5",
            identifier_params={'table': table_name}
        )
        sample_rows = cursor_sample.fetchall()
        column_names = [col[1] for col in columns_info]
        sample_data = [dict(zip(column_names, row)) for row in sample_rows]
        
        # Get row count using safe query execution
        cursor_count = execute_query_safely(
            conn,
            "SELECT COUNT(*) FROM {table}",
            identifier_params={'table': table_name}
        )
        row_count = cursor_count.fetchone()[0]
        
        conn.close()
        
        return {
            'table_name': table_name,
            'schema': schema,
            'row_count': row_count,
            'sample_data': sample_data
        }
        
    except Exception as e:
        raise Exception(f"Error converting CSV to SQLite: {str(e)}")

def convert_json_to_sqlite(json_content: bytes, table_name: str) -> Dict[str, Any]:
    """
    Convert JSON file content to SQLite table
    """
    try:
        # Sanitize table name
        table_name = sanitize_table_name(table_name)
        
        # Parse JSON
        data = json.loads(json_content.decode('utf-8'))
        
        # Ensure it's a list of objects
        if not isinstance(data, list):
            raise ValueError("JSON must be an array of objects")
        
        if not data:
            raise ValueError("JSON array is empty")
        
        # Convert to pandas DataFrame
        df = pd.DataFrame(data)
        
        # Clean column names
        df.columns = [col.lower().replace(' ', '_').replace('-', '_') for col in df.columns]
        
        # Connect to SQLite database
        conn = sqlite3.connect("db/database.db")
        
        # Write DataFrame to SQLite
        df.to_sql(table_name, conn, if_exists='replace', index=False)
        
        # Get schema information using safe query execution
        cursor_info = execute_query_safely(
            conn,
            "PRAGMA table_info({table})",
            identifier_params={'table': table_name}
        )
        columns_info = cursor_info.fetchall()
        
        schema = {}
        for col in columns_info:
            schema[col[1]] = col[2]  # column_name: data_type
        
        # Get sample data using safe query execution
        cursor_sample = execute_query_safely(
            conn,
            "SELECT * FROM {table} LIMIT 5",
            identifier_params={'table': table_name}
        )
        sample_rows = cursor_sample.fetchall()
        column_names = [col[1] for col in columns_info]
        sample_data = [dict(zip(column_names, row)) for row in sample_rows]
        
        # Get row count using safe query execution
        cursor_count = execute_query_safely(
            conn,
            "SELECT COUNT(*) FROM {table}",
            identifier_params={'table': table_name}
        )
        row_count = cursor_count.fetchone()[0]
        
        conn.close()
        
        return {
            'table_name': table_name,
            'schema': schema,
            'row_count': row_count,
            'sample_data': sample_data
        }
        
    except Exception as e:
        raise Exception(f"Error converting JSON to SQLite: {str(e)}")

def flatten_json_object(obj: Any, parent_key: str = '', delimiter: str = NESTED_FIELD_DELIMITER) -> Dict[str, Any]:
    """
    Recursively flatten a nested JSON object into a flat dictionary.

    Args:
        obj: The object to flatten (dict, list, or primitive)
        parent_key: The parent key prefix for nested fields
        delimiter: Delimiter to join nested field names (default: NESTED_FIELD_DELIMITER)

    Returns:
        A flattened dictionary with concatenated keys

    Examples:
        >>> flatten_json_object({"user": {"name": "John", "age": 30}})
        {"user__name": "John", "user__age": 30}

        >>> flatten_json_object({"tags": ["python", "django"]})
        {"tags_0": "python", "tags_1": "django"}
    """
    flattened = {}

    if isinstance(obj, dict):
        for key, value in obj.items():
            new_key = f"{parent_key}{delimiter}{key}" if parent_key else key
            if isinstance(value, (dict, list)):
                flattened.update(flatten_json_object(value, new_key, delimiter))
            else:
                flattened[new_key] = value
    elif isinstance(obj, list):
        for i, item in enumerate(obj):
            new_key = f"{parent_key}{LIST_INDEX_PREFIX}{i}"
            if isinstance(item, (dict, list)):
                flattened.update(flatten_json_object(item, new_key, delimiter))
            else:
                flattened[new_key] = item
    else:
        # Primitive value
        flattened[parent_key] = obj

    return flattened

def discover_jsonl_fields(jsonl_content: bytes) -> List[str]:
    """
    Discover all unique fields across all records in a JSONL file.

    This function performs a first pass through the JSONL file to collect
    all unique field names after flattening each record. This ensures we
    have a complete schema even if records have different structures.

    Args:
        jsonl_content: Raw JSONL file content as bytes

    Returns:
        List of unique field names in order of discovery

    Examples:
        For JSONL with records:
        {"name": "John", "age": 30}
        {"name": "Jane", "email": "jane@example.com"}

        Returns: ["name", "age", "email"]
    """
    fields: List[str] = []
    seen_fields: Set[str] = set()

    lines = jsonl_content.decode('utf-8').strip().split('\n')

    for line_num, line in enumerate(lines, 1):
        line = line.strip()
        if not line:
            continue

        try:
            record = json.loads(line)
            flattened = flatten_json_object(record)

            for field in flattened.keys():
                if field not in seen_fields:
                    fields.append(field)
                    seen_fields.add(field)
        except json.JSONDecodeError as e:
            raise ValueError(f"Invalid JSON on line {line_num}: {str(e)}")

    return fields

def convert_jsonl_to_sqlite(jsonl_content: bytes, table_name: str) -> Dict[str, Any]:
    """
    Convert JSONL (JSON Lines) file content to SQLite table.

    JSONL format consists of newline-delimited JSON objects where each line
    is a complete, valid JSON object. This function:
    1. Discovers all fields across all records
    2. Flattens nested objects using NESTED_FIELD_DELIMITER
    3. Converts arrays to indexed fields using LIST_INDEX_PREFIX
    4. Creates a unified DataFrame with all fields
    5. Writes to SQLite database

    Args:
        jsonl_content: Raw JSONL file content as bytes
        table_name: Desired table name (will be sanitized)

    Returns:
        Dictionary containing:
        - table_name: Sanitized table name
        - schema: Dictionary of column names to SQLite types
        - row_count: Number of records inserted
        - sample_data: List of up to 5 sample records

    Raises:
        ValueError: If JSONL content is invalid or empty
        Exception: For other processing errors

    Examples:
        Input JSONL:
        {"user": {"name": "John"}, "tags": ["python", "sql"]}
        {"user": {"name": "Jane", "age": 30}, "tags": ["javascript"]}

        Creates table with columns:
        user__name, user__age, tags_0, tags_1
    """
    try:
        # Sanitize table name
        table_name = sanitize_table_name(table_name)

        # Parse JSONL content
        lines = jsonl_content.decode('utf-8').strip().split('\n')

        if not lines or (len(lines) == 1 and not lines[0].strip()):
            raise ValueError("JSONL file is empty")

        # First pass: discover all fields
        all_fields = discover_jsonl_fields(jsonl_content)

        if not all_fields:
            raise ValueError("No valid fields found in JSONL file")

        # Second pass: create records with all fields
        records = []
        for line_num, line in enumerate(lines, 1):
            line = line.strip()
            if not line:
                continue

            try:
                record = json.loads(line)
                flattened = flatten_json_object(record)

                # Create record with all fields (missing fields get None)
                complete_record = {field: flattened.get(field, None) for field in all_fields}
                records.append(complete_record)
            except json.JSONDecodeError as e:
                raise ValueError(f"Invalid JSON on line {line_num}: {str(e)}")

        if not records:
            raise ValueError("No valid records found in JSONL file")

        # Convert to pandas DataFrame
        df = pd.DataFrame(records)

        # Clean column names
        df.columns = [col.lower().replace(' ', '_').replace('-', '_') for col in df.columns]

        # Connect to SQLite database
        conn = sqlite3.connect("db/database.db")

        # Write DataFrame to SQLite
        df.to_sql(table_name, conn, if_exists='replace', index=False)

        # Get schema information using safe query execution
        cursor_info = execute_query_safely(
            conn,
            "PRAGMA table_info({table})",
            identifier_params={'table': table_name}
        )
        columns_info = cursor_info.fetchall()

        schema = {}
        for col in columns_info:
            schema[col[1]] = col[2]  # column_name: data_type

        # Get sample data using safe query execution
        cursor_sample = execute_query_safely(
            conn,
            "SELECT * FROM {table} LIMIT 5",
            identifier_params={'table': table_name}
        )
        sample_rows = cursor_sample.fetchall()
        column_names = [col[1] for col in columns_info]
        sample_data = [dict(zip(column_names, row)) for row in sample_rows]

        # Get row count using safe query execution
        cursor_count = execute_query_safely(
            conn,
            "SELECT COUNT(*) FROM {table}",
            identifier_params={'table': table_name}
        )
        row_count = cursor_count.fetchone()[0]

        conn.close()

        return {
            'table_name': table_name,
            'schema': schema,
            'row_count': row_count,
            'sample_data': sample_data
        }

    except ValueError as e:
        # Re-raise ValueError as-is for better error messages
        raise Exception(f"Error converting JSONL to SQLite: {str(e)}")
    except Exception as e:
        raise Exception(f"Error converting JSONL to SQLite: {str(e)}")