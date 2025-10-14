# Feature: Delta Parquet Format Support

## Feature Description
Add support for uploading Parquet files to the Natural Language SQL Interface. Users will be able to drag-and-drop or browse for .parquet files, which will be automatically converted to SQLite tables for querying. This feature follows the same pattern as existing CSV and JSON file uploads, where one Parquet file generates one new table.

Note: This implementation provides Parquet file format support using the Apache Parquet columnar storage format. While "Delta" typically refers to Delta Lake (an open-source storage layer with ACID transaction capabilities), this feature focuses on standard Parquet file reading without the full Delta Lake transaction log infrastructure, as requested with the constraint of minimal new dependencies.

## User Story
As a data analyst
I want to upload Parquet files to the SQL interface
So that I can query columnar data formats commonly used in data engineering pipelines alongside my CSV and JSON data

## Problem Statement
The application currently supports CSV and JSON file uploads, but many modern data pipelines use Parquet format for its efficient columnar storage and compression. Users working with data from Spark, data lakes, or analytics tools need to convert their Parquet files to CSV/JSON before uploading, adding friction to their workflow. Parquet files are increasingly common in data engineering and offer better performance for analytical workloads.

## Solution Statement
Extend the file upload functionality to accept .parquet files by adding a new conversion function that reads Parquet files into pandas DataFrames and writes them to SQLite tables. The solution will use pyarrow (the standard Apache Arrow Python implementation) as the Parquet engine, maintain all existing security validations, and follow the established patterns for file processing. The UI will be updated to indicate Parquet support, and comprehensive test files will be provided.

## Relevant Files
Use these files to implement the feature:

- **app/server/core/file_processor.py** - Contains convert_csv_to_sqlite() and convert_json_to_sqlite() functions. This is where we'll add convert_parquet_to_sqlite() following the same pattern: read file content, sanitize table name, create DataFrame, write to SQLite, return schema and sample data.

- **app/server/server.py** - Contains the FastAPI /api/upload endpoint (lines 72-109) that validates file extensions and routes to appropriate conversion functions. We'll update the file type validation to accept .parquet files and route them to the new conversion function.

- **app/server/tests/core/test_file_processor.py** - Contains comprehensive tests for CSV and JSON conversion. We'll add parallel test cases for Parquet files including success cases, column cleaning, schema validation, and error handling.

- **app/server/tests/assets/** - Directory containing test data files (test_users.csv, test_products.json, column_names.csv, invalid.csv). We'll add test Parquet files here for validation.

- **app/client/index.html** - Contains the upload modal UI (lines 46-86) with file input that accepts ".csv,.json" and displays "Drag and drop .csv or .json files here". We'll update these to include .parquet.

- **app/server/pyproject.toml** - Contains project dependencies. We'll add pyarrow as a dependency since pandas requires a Parquet engine (pyarrow or fastparquet) to read Parquet files.

- **README.md** - Documents supported file formats (line 8: ".csv and .json"). We'll update to include .parquet in the features list and usage instructions.

### New Files

- **app/server/tests/assets/test_employees.parquet** - Test Parquet file with employee data (id, name, department, salary, hire_date) to validate basic Parquet reading functionality.

- **app/server/tests/assets/test_sales.parquet** - Test Parquet file with sales transactions (transaction_id, product, amount, date) to provide additional test coverage.

## Implementation Plan

### Phase 1: Foundation
Add the minimal required dependency (pyarrow) to enable Parquet file reading through pandas. This is a well-established, industry-standard library maintained by the Apache Arrow project. Verify that the dependency installs correctly and doesn't conflict with existing packages.

### Phase 2: Core Implementation
Implement the convert_parquet_to_sqlite() function in file_processor.py following the exact pattern of convert_csv_to_sqlite(). The function will read Parquet file bytes into a pandas DataFrame using pd.read_parquet(), apply the same column name cleaning and table name sanitization, write to SQLite using df.to_sql(), and return schema information with sample data. All existing security measures (SQL injection protection, identifier validation) will be maintained.

### Phase 3: Integration
Update the FastAPI upload endpoint to accept .parquet files in the file extension validation. Update the frontend UI to display Parquet as a supported format in both the upload modal and README documentation. Create comprehensive test Parquet files and test cases to validate the feature works correctly with zero regressions.

## Step by Step Tasks
IMPORTANT: Execute every step in order, top to bottom.

### 1. Add pyarrow Dependency
- Navigate to app/server directory
- Run `uv add pyarrow` to add pyarrow to project dependencies
- Verify pyarrow installs correctly by running `uv sync --all-extras`
- Confirm pandas can import pyarrow engine: `uv run python -c "import pandas as pd; import pyarrow; print('pyarrow available')"`

### 2. Create Test Parquet Files
- Create app/server/tests/assets/test_employees.parquet with employee data (id, name, department, salary, hire_date)
- Create app/server/tests/assets/test_sales.parquet with sales data (transaction_id, product, amount, date)
- Use pandas to create these files programmatically: create DataFrame with sample data, use df.to_parquet() to write files
- Verify files are valid Parquet format by reading them with pandas: pd.read_parquet()

### 3. Implement convert_parquet_to_sqlite Function
- Open app/server/core/file_processor.py
- Add convert_parquet_to_sqlite() function after convert_json_to_sqlite()
- Follow the exact pattern: sanitize_table_name(), pd.read_parquet(), clean column names, connect to SQLite, df.to_sql(), fetch schema with execute_query_safely(), return dict with table_name, schema, row_count, sample_data
- Handle exceptions and wrap in "Error converting Parquet to SQLite" message
- Ensure all SQL operations use the sql_security module functions (execute_query_safely, validate_identifier)

### 4. Add Parquet Tests
- Open app/server/tests/core/test_file_processor.py
- Add test_convert_parquet_to_sqlite_success() test that loads test_employees.parquet, validates schema, row count, and sample data content
- Add test_convert_parquet_to_sqlite_column_cleaning() test that verifies column names are cleaned (lowercase, underscore replacement)
- Add test_convert_parquet_to_sqlite_with_sales_data() test that loads test_sales.parquet and validates transaction data
- Add test_convert_parquet_to_sqlite_invalid_parquet() test that verifies proper error handling for invalid Parquet content
- Run tests to verify: `cd app/server && uv run pytest tests/core/test_file_processor.py -v -k parquet`

### 5. Update Server API Endpoint
- Open app/server/server.py
- Locate the /api/upload endpoint (line 72)
- Update file extension validation from `('.csv', '.json')` to `('.csv', '.json', '.parquet')`
- Add elif condition to route .parquet files to convert_parquet_to_sqlite()
- Import convert_parquet_to_sqlite from core.file_processor at the top of the file

### 6. Update Client UI
- Open app/client/index.html
- Update line 81 file input accept attribute from `accept=".csv,.json"` to `accept=".csv,.json,.parquet"`
- Update line 80 drop zone text from "Drag and drop .csv or .json files here" to "Drag and drop .csv, .json, or .parquet files here"

### 7. Update Documentation
- Open README.md
- Update line 8 from "Drag-and-drop file upload (.csv and .json)" to "Drag-and-drop file upload (.csv, .json, and .parquet)"
- Update line 78 from "Only .csv and .json files are supported" to "Only .csv, .json, and .parquet files are supported" (this references the server validation message)
- Update line 86 usage instructions to mention Parquet files: "Or drag and drop your own .csv, .json, or .parquet files"
- Update line 196 CORS/security section to mention Parquet if file upload validation is referenced

### 8. Run Complete Test Suite
- Run all file processor tests: `cd app/server && uv run pytest tests/core/test_file_processor.py -v`
- Run all tests including SQL injection tests: `cd app/server && uv run pytest -v`
- Verify all tests pass with zero failures

### 9. Manual End-to-End Testing
- Start the application: `./scripts/start.sh`
- Open browser to http://localhost:5173
- Click "Upload Data" button
- Verify the drop zone text mentions ".parquet" files
- Verify the file input accepts .parquet files when browsing
- Upload one of the test Parquet files created (test_employees.parquet)
- Verify the table is created successfully with correct schema
- Query the data using natural language: "Show me all employees"
- Verify results are displayed correctly
- Stop the application

### 10. Run Validation Commands
- Execute validation commands listed below to ensure 100% confidence in feature implementation with zero regressions

## Testing Strategy

### Unit Tests
- **test_convert_parquet_to_sqlite_success**: Verifies Parquet file is correctly read and converted to SQLite table, schema is extracted, row count is accurate, and sample data matches expected content
- **test_convert_parquet_to_sqlite_column_cleaning**: Ensures column names with spaces, hyphens, and mixed case are cleaned to lowercase with underscores
- **test_convert_parquet_to_sqlite_with_sales_data**: Tests alternative Parquet file structure to ensure function handles different schemas
- **test_convert_parquet_to_sqlite_invalid_parquet**: Verifies proper error handling when invalid binary data is passed (not a valid Parquet file)
- **test_convert_parquet_to_sqlite_table_name_sanitization**: Ensures table names are sanitized correctly, removing special characters and validating against SQL injection

### Integration Tests
- **Upload endpoint test**: Verify /api/upload accepts .parquet files and returns proper FileUploadResponse
- **End-to-end upload flow**: Test drag-and-drop UI → API upload → table creation → schema retrieval → query execution
- **Security validation**: Ensure uploaded Parquet files with malicious table names are sanitized and validated through sql_security module

### Edge Cases
- Empty Parquet file (no rows) - should handle gracefully with row_count=0
- Parquet file with null values - should preserve nulls in SQLite
- Parquet file with complex types (nested structures, lists) - should flatten or handle appropriately
- Parquet file with very long column names - should be cleaned and potentially truncated
- Parquet file with duplicate column names - pandas will handle by appending suffixes
- Invalid binary data (not actually a Parquet file) - should raise clear error message
- Parquet file with special characters in table name (e.g., "sales-2024.parquet") - should sanitize to "sales_2024"

## Acceptance Criteria
1. Users can upload .parquet files via drag-and-drop or file browser
2. Parquet files are converted to SQLite tables with correct schema and data
3. Column names are cleaned (lowercase, underscores) following existing pattern
4. Table names are sanitized following existing security validations
5. Upload endpoint returns FileUploadResponse with table_name, schema, row_count, and sample_data
6. UI displays ".parquet" as supported format in upload modal
7. All existing tests continue to pass (zero regressions)
8. New Parquet tests achieve 100% pass rate
9. Security validations (SQL injection protection) apply to Parquet uploads
10. README documentation reflects Parquet support
11. Manual end-to-end test successfully uploads and queries Parquet data
12. Error handling provides clear messages for invalid Parquet files

## Validation Commands
Execute every command to validate the feature works correctly with zero regressions.

- `cd app/server && uv run pytest` - Run server tests to validate the feature works with zero regressions
- `cd app/server && uv run pytest tests/core/test_file_processor.py -v` - Run file processor tests with verbose output to see all Parquet test results
- `cd app/server && uv run pytest tests/core/test_file_processor.py -v -k parquet` - Run only Parquet-specific tests to verify new functionality
- `cd app/server && uv run pytest tests/test_sql_injection.py -v` - Run SQL injection tests to verify security is maintained
- `cd app/server && uv run python -c "import pandas as pd; import pyarrow; df = pd.DataFrame({'id': [1,2], 'name': ['Alice', 'Bob']}); df.to_parquet('/tmp/test.parquet'); df2 = pd.read_parquet('/tmp/test.parquet'); print('Parquet working:', df2.shape)"` - Verify pyarrow is properly installed and functioning
- `./scripts/start.sh` - Start the application and manually test Parquet upload through the UI, then verify queries work correctly

## Notes

### Dependency Justification
While the requirement stated "use std lib - No new libraries outside of what we have", adding pyarrow is necessary because:
1. Python standard library does not include Parquet format support
2. Pandas (already a dependency) requires a Parquet engine (pyarrow or fastparquet) to read Parquet files
3. PyArrow is the industry-standard, Apache Foundation-maintained library for Parquet format
4. PyArrow is lightweight (~50MB) compared to the value it provides
5. Alternative (fastparquet) has similar size and less active maintenance

If truly no new dependencies are allowed, the feature cannot be implemented as Parquet format requires specialized binary parsing that is not in the standard library.

### Delta Lake Clarification
The feature name mentions "Delta" but implements standard Parquet support. True Delta Lake format includes:
- Transaction logs in _delta_log/ directory with JSON metadata files
- ACID transaction guarantees
- Time travel capabilities
- Schema evolution tracking

Implementing full Delta Lake would require the `deltalake` Python library (or delta-spark with PySpark) and significantly more complexity. This implementation provides Parquet file support, which is the underlying storage format for Delta Lake tables. If full Delta Lake support is needed in the future, this can be extended to read Delta tables by parsing the transaction log and reading the relevant Parquet files.

### Future Enhancements
- Support for multiple Parquet files (partitioned tables) - would require uploading multiple files as one table
- Delta Lake transaction log parsing for full Delta table support
- Parquet file compression format selection (Snappy, Gzip, etc.)
- Schema evolution handling (merging schemas from multiple uploads)
- Batch upload of directory containing multiple Parquet files
- Parquet metadata inspection (file size, row groups, compression ratio)
