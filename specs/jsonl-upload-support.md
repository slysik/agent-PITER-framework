# Feature: JSONL (JSON Lines) Upload Support

## Feature Description
Add support for uploading JSON Lines (.jsonl) files to the Natural Language SQL Interface application. JSONL files contain newline-delimited JSON objects, where each line is a valid JSON object representing one record. The feature will parse JSONL files, flatten nested structures using a configurable delimiter, denote list items with indices, and create SQLite tables just like the existing CSV and JSON upload functionality.

## User Story
As a data analyst or developer
I want to upload JSONL (JSON Lines) files to the SQL interface
So that I can query newline-delimited JSON data using natural language without manual conversion

## Problem Statement
The application currently supports only CSV and JSON file uploads. However, JSONL (JSON Lines) is a popular format for streaming data, log files, and large datasets where each line represents a complete JSON object. Users with JSONL data must manually convert their files to JSON or CSV before uploading, creating unnecessary friction and potential data loss during conversion.

## Solution Statement
Implement JSONL file processing in the backend by:
1. Creating a new `convert_jsonl_to_sqlite()` function that reads the entire JSONL file to discover all possible fields across all records
2. Flattening nested JSON objects and arrays using a configurable delimiter (`__`) stored in a constants file
3. Using index notation (`_0`, `_1`, etc.) for list items to preserve array data
4. Updating the UI to accept `.jsonl` file extensions and inform users about JSONL support
5. Creating test JSONL files to validate the implementation
6. Following the existing architectural patterns for CSV and JSON processing

## Relevant Files
Use these files to implement the feature:

- **app/server/core/file_processor.py** - Contains `convert_csv_to_sqlite()` and `convert_json_to_sqlite()` functions. This is where we'll add `convert_jsonl_to_sqlite()` function to handle JSONL parsing, field discovery, nested structure flattening, and SQLite table creation.

- **app/server/server.py** - Contains the `/api/upload` endpoint (lines 72-109) that validates file types and routes to appropriate converter functions. We'll update the file validation to accept `.jsonl` extensions and route to the new converter.

- **app/server/core/data_models.py** - Defines Pydantic models including `FileUploadResponse`. No changes needed but referenced for understanding response structure.

- **app/server/tests/core/test_file_processor.py** - Contains unit tests for CSV and JSON converters. We'll add comprehensive tests for JSONL processing including nested objects, arrays, and edge cases.

- **app/server/tests/assets/** - Directory containing test files (test_users.csv, test_products.json). We'll add JSONL test files here.

- **app/client/index.html** - Contains the upload modal UI with file type descriptions (line 80-81). We'll update the text to include `.jsonl` in the accepted file types.

- **app/client/src/main.ts** - Contains the `handleFileUpload()` function. No changes needed as it's generic enough to handle any file type.

- **app/client/src/api/client.ts** - Contains the `uploadFile()` API method. No changes needed as it handles FormData generically.

- **README.md** - Documents supported file formats (line 8). We'll update to mention `.jsonl` support.

### New Files

- **app/server/core/constants.py** - New constants file to store configurable settings including:
  - `NESTED_FIELD_DELIMITER` = `"__"` for joining nested field names
  - `LIST_INDEX_PREFIX` = `"_"` for denoting list item indices
  - Other potential file processing constants

- **app/server/tests/assets/test_events.jsonl** - Sample JSONL file with nested objects for testing

- **app/server/tests/assets/test_logs.jsonl** - Sample JSONL file with arrays and mixed data types for testing

## Implementation Plan

### Phase 1: Foundation
Create the constants file and helper functions to support field flattening and nested structure handling. This provides the reusable foundation for JSONL processing without modifying existing functionality.

### Phase 2: Core Implementation
Implement the `convert_jsonl_to_sqlite()` function that:
1. Reads all JSONL records to discover the complete field schema
2. Flattens nested objects and arrays using the delimiter and index notation
3. Creates a unified DataFrame with all discovered fields
4. Generates the SQLite table following existing patterns

### Phase 3: Integration
Update the API endpoint validation, UI elements, tests, and documentation to expose JSONL functionality to users and ensure it works seamlessly with existing features.

## Step by Step Tasks

### 1. Create Constants File
- Create `app/server/core/constants.py` with delimiter constants
- Define `NESTED_FIELD_DELIMITER = "__"` for nested field concatenation
- Define `LIST_INDEX_PREFIX = "_"` for list item indexing
- Add docstrings explaining the purpose and usage of each constant

### 2. Create Helper Functions for Flattening
- In `app/server/core/file_processor.py`, add `flatten_json_object()` function
- Function should recursively flatten nested dictionaries using the delimiter
- Function should handle lists by creating indexed fields (e.g., `items_0`, `items_1`)
- Function should handle None/null values appropriately
- Add unit tests for `flatten_json_object()` covering:
  - Simple nested objects
  - Deeply nested objects (3+ levels)
  - Lists of primitives
  - Lists of objects
  - Mixed nested structures
  - Edge cases (empty objects, null values)

### 3. Implement Field Discovery
- Add `discover_jsonl_fields()` function to collect all unique fields from JSONL file
- Function should iterate through all lines in the JSONL file
- Function should flatten each record and collect all unique field names
- Function should maintain field order for consistency
- Add unit tests for `discover_jsonl_fields()` covering:
  - Files with consistent schema
  - Files with evolving schema across records
  - Files with sparse fields (some records missing fields)

### 4. Implement Core JSONL Converter
- Add `convert_jsonl_to_sqlite()` function in `app/server/core/file_processor.py`
- Function signature: `convert_jsonl_to_sqlite(jsonl_content: bytes, table_name: str) -> Dict[str, Any]`
- Parse JSONL content line by line (each line is a separate JSON object)
- Call `discover_jsonl_fields()` to get complete field schema
- Flatten each record using `flatten_json_object()`
- Create pandas DataFrame with all discovered fields
- Clean column names using existing pattern (lowercase, replace spaces/hyphens)
- Use existing sanitization function `sanitize_table_name()` for table naming
- Write to SQLite using `df.to_sql()` with `if_exists='replace'`
- Return schema, row count, and sample data following `FileUploadResponse` structure
- Add comprehensive error handling with descriptive messages

### 5. Create Test JSONL Files
- Create `app/server/tests/assets/test_events.jsonl` with nested objects:
  - Sample events with nested user objects
  - Fields like: `event_id`, `event_type`, `user.id`, `user.name`, `user.settings.theme`
  - At least 5 diverse records
- Create `app/server/tests/assets/test_logs.jsonl` with arrays:
  - Sample log entries with arrays of tags or items
  - Fields like: `timestamp`, `message`, `tags_0`, `tags_1`, `metadata.source`
  - Records with varying array lengths
  - At least 5 diverse records

### 6. Write Comprehensive Unit Tests
- In `app/server/tests/core/test_file_processor.py`, add test class for JSONL
- Test `test_convert_jsonl_to_sqlite_success()` - basic JSONL parsing
- Test `test_convert_jsonl_to_sqlite_nested_objects()` - verify field flattening with `__` delimiter
- Test `test_convert_jsonl_to_sqlite_arrays()` - verify list indexing with `_0`, `_1` notation
- Test `test_convert_jsonl_to_sqlite_mixed_schema()` - records with different fields
- Test `test_convert_jsonl_to_sqlite_sparse_fields()` - some records missing fields (should fill with NULL)
- Test `test_convert_jsonl_to_sqlite_invalid_jsonl()` - malformed JSONL content
- Test `test_convert_jsonl_to_sqlite_empty_file()` - empty JSONL file
- Test `test_flatten_json_object()` - verify helper function behavior
- All tests should verify schema, row count, and sample data correctness
- Run tests: `cd app/server && uv run pytest tests/core/test_file_processor.py -v`

### 7. Update Server API Endpoint
- In `app/server/server.py`, update `/api/upload` endpoint (line 77)
- Change validation: `if not file.filename.endswith(('.csv', '.json', '.jsonl')):`
- Update error message: `"Only .csv, .json, and .jsonl files are supported"`
- Add elif branch for JSONL processing (line 90):
  ```python
  elif file.filename.endswith('.jsonl'):
      result = convert_jsonl_to_sqlite(content, table_name)
  ```
- Import the new function at top of file
- Test the endpoint manually with sample JSONL files

### 8. Update Client UI - File Upload Section
- In `app/client/index.html`, update file input accept attribute (line 81)
- Change: `accept=".csv,.json,.jsonl"`
- Update drop zone text (line 80) to: `"Drag and drop .csv, .json, or .jsonl files here"`

### 9. Update README Documentation
- In `README.md`, update the Features section (line 8)
- Change: `"📁 Drag-and-drop file upload (.csv, .json, and .jsonl)"`
- Update Usage section (line 86) to mention `.jsonl` files
- Add a brief note explaining JSONL format benefits (streaming data, logs, etc.)

### 10. Integration Testing
- Start the application: `./scripts/start.sh`
- Test uploading `test_events.jsonl` through the UI
- Verify table creation with flattened nested fields
- Verify field names use `__` delimiter for nested objects
- Verify list items use `_0`, `_1` notation
- Test querying the uploaded JSONL data with natural language
- Test uploading `test_logs.jsonl` and verify array handling
- Test uploading a JSONL file with the same name (should overwrite)
- Test error handling with invalid JSONL files

### 11. Run Full Test Suite
- Execute: `cd app/server && uv run pytest -v`
- Verify all existing tests still pass (zero regressions)
- Verify all new JSONL tests pass
- Fix any failing tests
- Ensure test coverage is comprehensive

## Testing Strategy

### Unit Tests
- **Flattening Logic**: Test `flatten_json_object()` with various nested structures, arrays, primitives, and edge cases (null, empty objects, deeply nested)
- **Field Discovery**: Test `discover_jsonl_fields()` with consistent schemas, evolving schemas, and sparse fields
- **JSONL Converter**: Test `convert_jsonl_to_sqlite()` with valid JSONL, nested objects, arrays, invalid formats, empty files, and mixed schemas
- **Column Name Cleaning**: Verify nested fields are properly cleaned and sanitized
- **Schema Validation**: Verify returned schema matches expected structure with flattened field names

### Integration Tests
- **End-to-End Upload**: Upload JSONL files through the API endpoint and verify database table creation
- **Query Integration**: Verify uploaded JSONL data can be queried using natural language
- **UI Integration**: Verify file upload UI accepts JSONL files and displays success messages
- **Multiple Records**: Test JSONL files with 100+ records to ensure performance is acceptable

### Edge Cases
- **Empty JSONL file**: Should return appropriate error message
- **Single-line JSONL**: Should work as single record
- **Malformed JSON on one line**: Should fail with clear error indicating which line is problematic
- **Inconsistent schemas**: Different fields across records - should create unified schema with NULL values
- **Deeply nested objects**: 5+ levels of nesting - should flatten correctly with multiple `__` delimiters
- **Large arrays**: Arrays with 20+ items - should create indexed fields `_0` through `_19`
- **Mixed types in arrays**: Arrays containing different types - should handle with type coercion
- **Unicode and special characters**: Field names with non-ASCII characters - should be sanitized properly
- **Very large files**: 10MB+ JSONL files - should process without memory errors
- **Duplicate field names after flattening**: e.g., `user.id` and `user_id` both flatten similarly - should handle uniqueness

## Acceptance Criteria
- [ ] Users can drag-and-drop `.jsonl` files into the upload modal
- [ ] JSONL files are successfully parsed with all records loaded into SQLite
- [ ] Nested JSON objects are flattened using `__` delimiter (e.g., `user.settings.theme` becomes `user__settings__theme`)
- [ ] Arrays are converted to indexed columns (e.g., `tags: ["a", "b"]` becomes `tags_0: "a"`, `tags_1: "b"`)
- [ ] The delimiter `__` and list prefix `_` are stored in `constants.py` for easy configuration
- [ ] Mixed schemas across JSONL records are handled correctly with NULL values for missing fields
- [ ] UI displays success message after JSONL upload with table name and row count
- [ ] Upload modal and file input accept `.jsonl` extensions
- [ ] README documentation is updated to mention JSONL support
- [ ] All existing CSV and JSON tests continue to pass (zero regressions)
- [ ] Comprehensive unit tests cover JSONL parsing, flattening, arrays, nested objects, and edge cases
- [ ] Test JSONL files exist in `tests/assets/` for validation
- [ ] Error handling provides clear messages for invalid JSONL files
- [ ] JSONL-generated tables can be queried using natural language just like CSV/JSON tables
- [ ] Performance is acceptable for JSONL files up to 10MB in size

## Validation Commands
Execute every command to validate the feature works correctly with zero regressions.

- `cd app/server && uv run pytest tests/core/test_file_processor.py::TestFileProcessor::test_flatten_json_object -v` - Test JSON flattening helper function
- `cd app/server && uv run pytest tests/core/test_file_processor.py::TestFileProcessor::test_discover_jsonl_fields -v` - Test field discovery function
- `cd app/server && uv run pytest tests/core/test_file_processor.py::TestFileProcessor::test_convert_jsonl_to_sqlite_success -v` - Test basic JSONL conversion
- `cd app/server && uv run pytest tests/core/test_file_processor.py::TestFileProcessor::test_convert_jsonl_to_sqlite_nested_objects -v` - Test nested object flattening
- `cd app/server && uv run pytest tests/core/test_file_processor.py::TestFileProcessor::test_convert_jsonl_to_sqlite_arrays -v` - Test array indexing
- `cd app/server && uv run pytest tests/core/test_file_processor.py::TestFileProcessor::test_convert_jsonl_to_sqlite_mixed_schema -v` - Test mixed schemas
- `cd app/server && uv run pytest tests/core/test_file_processor.py -v` - Run all file processor tests
- `cd app/server && uv run pytest -v` - Run all server tests to validate zero regressions
- `./scripts/start.sh` - Start the application and manually test JSONL upload through UI
- `curl -X POST http://localhost:8000/api/upload -F "file=@app/server/tests/assets/test_events.jsonl"` - Test JSONL upload via API
- `curl http://localhost:8000/api/schema` - Verify JSONL table appears in schema with flattened fields

## Notes

### Design Decisions
- **Standard Library Only**: Using Python's built-in `json` module for parsing (no new dependencies)
- **Two-Pass Approach**: First pass discovers all fields across all records, second pass creates DataFrame with unified schema. This ensures sparse fields are handled correctly with NULL values.
- **Delimiter Choice**: Using `__` (double underscore) as it's uncommon in field names and visually distinct
- **List Indexing**: Using `_0`, `_1` notation keeps field names clean and SQLite-compatible
- **Constants File**: Centralizing delimiters in `constants.py` allows future customization without changing core logic

### Future Enhancements
- **Configurable Delimiters**: Allow users to customize delimiter and list prefix via UI or config
- **Type Inference**: Implement smarter type detection for flattened fields
- **Nested Query Support**: Teach LLM about field naming convention for better natural language queries
- **Compression Support**: Support `.jsonl.gz` compressed files
- **Streaming Parser**: For very large files, implement streaming parser to reduce memory usage

### Security Considerations
- File name sanitization already handled by existing `sanitize_table_name()` function
- SQL injection protection via existing `sql_security.py` module
- Column name validation using existing identifier validation
- No new security vulnerabilities introduced

### Performance Notes
- For large JSONL files (100K+ records), the two-pass approach may be slower than single-pass
- Consider adding progress indicators for files > 1MB in future iterations
- DataFrame creation may consume significant memory for wide schemas (100+ fields)
- Indexed array fields create many columns - warn users if array length > 50 items
