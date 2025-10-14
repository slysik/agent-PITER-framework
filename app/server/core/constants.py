"""
Constants for file processing operations.

This module defines constants used throughout the file processing pipeline,
particularly for handling nested structures in JSON and JSONL files.
"""

# Delimiter used to join nested field names when flattening JSON objects
# Example: {"user": {"name": "John"}} becomes {"user__name": "John"}
NESTED_FIELD_DELIMITER = "__"

# Prefix used to denote list item indices when flattening arrays
# Example: {"tags": ["python", "django"]} becomes {"tags_0": "python", "tags_1": "django"}
LIST_INDEX_PREFIX = "_"
