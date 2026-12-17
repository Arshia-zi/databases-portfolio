# Smart Warehouse


## 1. Project Story

Alex Müller, a technical engineer responsible for an electronics warehouse, faces increasing difficulties managing inventory, storage locations, product documentation and customer orders through paper-based records. To improve warehouse efficiency and reduce human errors, Alex hires a team of four database developers. Each developer works with warehouse employees to identify operational problems and implement appropriate solutions.

### Database Design and Data Management
Daniel Weber, a warehouse manager, struggles to access reliable information about product availability, storage locations and customer orders because records are maintained separately.

The first developer addresses this problem by designing a relational SQLite database consisting of six interconnected tables. A reproducible data generator, automated ingestion process, ER diagram and data contract are developed. The initial system is successfully tested with 171 records, 19 validation tests and seven SQL queries.

### Normalization and Denormalization
Mina Wagner, another warehouse manager, questions whether the newly introduced database structure provides the most efficient way of organizing and retrieving information.

The second developer analyzes the existing database structure, investigates normalization and evaluates alternative denormalized structures. Experimental comparisons are conducted to assess the trade-off between data redundancy, consistency and query performance.

### Warehouse Operations and User Interface
Jonas Klein, an order picker, explains that employees can now access inventory information but still lack a practical way to manage and track physical warehouse operations.

The third developer extends the database with a movements table and implements INBOUND, MOVE and OUTBOUND operations. Database transactions ensure consistent updates, bound parameters protect against SQL injection, and indexes support efficient queries. These mechanisms are evaluated through functional tests and performance measurements.

A Streamlit application is developed to allow employees to manage inventory, prepare and ship orders, inspect movement history and access diagnostic tools without programming knowledge.

### Data Integrity and Error Prevention
Lena Schmidt, a warehouse worker, reports that employees occasionally place products in incorrect locations, exceed storage capacities or make mistakes during order processing. Newly employed workers are particularly vulnerable to these errors.

The fourth developer introduces database constraints and triggers to enforce storage restrictions, capacity limits, employee assignments and order status transitions. Additional triggers control stock deduction during shipments, stock restoration after returns and modifications to closed orders.

By combining these four contributions, the team develops a digital warehouse management system that connects reliable data organization, efficient queries, practical warehouse operations and automated error prevention.

## 2. Team and Project Plan

### Arshia:

- Database schema design
- SQLite database creation
- Primary and foreign key relationships
- ER diagram
- Reproducible data generation
- Automated CSV data ingestion
- Pydantic data validation
- SQLAlchemy schema verification
- Data contract
- Bound parameters
- SQL query testing


### Hadi:

- Database normalization analysis (1NF, 2NF, and 3NF)
- Identification of functional dependencies
- Evaluation of database table relationships and normalization
- Denormalization strategy for reporting
- Creation and population of the `orders_report` table
- Development of equivalent SQL queries for normalized and denormalized databases
- SQL query performance benchmarking
- Execution plan analysis using `EXPLAIN QUERY PLAN`
- Comparison of query execution times and averages
- Evaluation of normalization and denormalization trade-offs
- Documentation of Module 5 results and conclusions

### Artem:

- Movement history as a Table
- INBOUND
- MOVE
- OUTBOUND
- Bound parameters
- Indexes
- Quary plan 
- Timings
- Performance testing
- Streamlit interface

### Ian:

- Review of existing database constraints (CHECK, NOT NULL, UNIQUE, foreign keys)
- Storage restriction trigger (product category must match the location)
- Storage capacity trigger
- Protection of locations that already contain stock
- Employee assignment rule (only active employees)
- Order status workflow rules
- Stock deduction on shipment and stock restoration on return
- Protection of closed orders
- Clear error messages for rejected operations

## 3. Implementation and Evidence

### Arshia:

- Database design - Created the initial SQLite database with six interconnected tables: categories, products, locations, employees, customers and orders.

- Database relationships - Implemented primary keys, foreign keys and database constraints to maintain relationships and data consistency.

- ER diagram - Created an Entity-Relationship diagram representing the database structure and relationships.

- Data generation - Developed a Python script to generate reproducible synthetic warehouse data using a fixed random seed.

- Data ingestion - Implemented an automated CSV ingestion process to validate and import records into SQLite without creating duplicates.

- Data contract - Created Pydantic models to validate incoming records, data types, required fields and values.

- Schema verification - Used SQLAlchemy to inspect and verify the database structure.

- Bound parameters - Implemented parameterized SQL statements during data ingestion to handle input safely and prevent SQL injection.

- SQL query testing - Developed and tested seven SQL queries to verify product information, stock availability, storage locations, reorder levels, employee assignments and customer orders.

- Validation testing - Successfully passed all 19 data contract tests.

- Data verification - Successfully generated and imported 171 records across the six core tables.

- Duplicate prevention - Verified that repeated execution of the ingestion process does not create duplicate records.

### Hadi:

- **Normalization analysis** - Analysed the six core database tables against 1NF, 2NF and 3NF, explaining how the design reduces redundancy and maintains data consistency.

- **Functional dependencies** - Identified the functional dependencies between primary keys and their associated attributes in each table.

- **Denormalized table creation** - Created an additional `orders_report` table combining data from orders, customers, products, categories and employees.

- **Data population** - Populated `orders_report` using SQL JOIN operations and verified that it contained all 50 order records.

- **SQL query development** - Developed two equivalent reporting queries: one using JOINs across the normalized tables and another querying the denormalized table.

- **Performance benchmarking** - Executed both queries multiple times, excluded the normalized query's initial warm-up run and calculated the average execution times.

- **Performance results** - Measured an average execution time of 349.165 ms for the normalized query and 312.649 ms for the denormalized query, representing an approximately 10.46% improvement.

- **Execution plan analysis** - Used `EXPLAIN QUERY PLAN` to examine how SQLite executes both queries, identifying four JOIN lookups in the normalized query compared with a single table scan in the denormalized query.

- **Comparative evaluation** - Evaluated the advantages and disadvantages of normalization and denormalization, including query performance, data redundancy and update consistency.

- **Documentation** - Documented the implementation, SQL statements, benchmark results, execution plans and final conclusions for Module 5.

### Artem:

- Database extension - Extended the existing SQLite database by adding the movements table to record warehouse operations. 

- Diagram extension - Updated the SQL schema, ER diagram, data contract and schema validation to reflect the new table and its relationships while preserving compatibility with the existing data generation and ingestion processes.

- Data contract extension - Extended the existing database schema validation to include the new movements table while preserving the original CSV validation and ingestion processes.

- Inventory management — Product search, stock availability, exact storage locations, reorder levels and storage capacity calculations.

- INBOUND operations — Registration of incoming stock with employee, category, location and capacity validation.
- MOVE operations — Transfer of products between warehouse locations, including movement to packing areas and order packing confirmation.

- OUTBOUND operations — Shipment of packed customer orders, stock deduction and automatic order status updates.
- Movement history — Recording of completed warehouse operations, including employees, products, quantities, locations, timestamps and related orders.

- Transaction management — Atomic execution of warehouse operations using COMMIT and ROLLBACK to prevent incomplete database changes.

- Bound parameters — Parameterized SQL queries to separate user input from SQL instructions.

- SQL injection testing — Experimental demonstration in which an unsafe query returned 30 records, while the parameterized query returned zero records for the same injection attempt.

- Index optimization — Implementation of idx_products_location to support efficient product searches by storage location.

- Query execution analysis — Comparison of execution strategies using EXPLAIN QUERY PLAN, demonstrating the difference between full table scans and indexed searches.

- Performance benchmarking — Measurement of query execution and transaction times, including 1,000 query executions with and without the index. The results confirmed index usage, although performance improvements varied between measurements.

- Streamlit interface — A browser-based application providing warehouse operations, inventory monitoring, database exploration, movement history and interactive diagnostic tests.

- Business rule validation — Prevention of invalid warehouse operations involving insufficient stock, incompatible categories, insufficient capacity and incorrect order statuses.

- Data consistency management — Detection and controlled correction of inconsistencies between packed orders and product locations.

- CSV export — Export of completed warehouse operations for external analysis and documentation.

- Functional testing and evidence — Verification of warehouse operations through both the terminal and Streamlit, supported by screenshots, exported records, execution plans and measured performance results.

- Data persistence — Permanent storage of successful warehouse operations in SQLite, with data retained after restarting the application.

### Ian:

- Constraint review - Reviewed the constraints already defined in schema.sql (integer and non-negative stock, positive capacity, valid roles, location types and order statuses, foreign keys) and identified the rules that cannot be expressed as a column constraint because they depend on other rows or tables.

- Storage restriction trigger - Prevents a product from being inserted into, or moved to, a storage location whose allowed category differs from the product's category. Packing locations have no allowed category and accept any product.

- Capacity trigger - Prevents the total quantity of all products in a location from exceeding its capacity, both when a product is added and when its quantity or location is updated. On updates, the product's own previous quantity is not counted twice.

- Location protection - Prevents a location from being shrunk below the stock it currently holds or being assigned a different category while it still contains products of other categories.

- Employee assignment rule - Prevents orders from being assigned to inactive employees. An order without an employee cannot move to picking.

- Order status workflow - Only allows PENDING → PICKING → PACKED → SHIPPED, cancellation before shipping and return after shipping. Skipped steps and changes to CANCELLED or RETURNED orders are rejected.

- Shipment trigger - Rejects a shipment larger than the current stock. When an order becomes SHIPPED, the shipped quantity is deducted from the product exactly once.

- Return trigger - When a shipped order becomes RETURNED, the quantity is restored exactly once. If the restored stock would exceed the location capacity, the return is rejected.

- Closed order protection - Prevents the product and quantity of shipped, returned or cancelled orders from being changed, so that deducted or restored stock always matches the order.

- Readable error messages - Every trigger rejects the operation with a message that names the broken rule, for example "Wrong storage section", "Over capacity" or "Not enough stock".

- Atomic rejection - A rejected operation is rolled back completely, including stock changes made by other triggers, so the database is never left half-updated.

## 4. Cut List and Scope Limitations

### Arshia:

- Separate Order Items Table - Each order directly references one product and its quantity instead of using a separate order_items table.

- Separate Documents Table - Product documentation is represented by file paths stored in the products table instead of a separate documents table.

- Movement History - The initial database design did not include a dedicated movements table. This functionality was introduced later as part of Artem's database extension.

- Large-Scale Dataset - The initial implementation focused on a small, reproducible dataset of 171 records rather than a large-scale dataset.

### Hadi:

- **Storage Size Comparison** - A quantitative comparison of database storage sizes before and after denormalization was not performed, as the focus was placed on query performance and database structure.

- **Update Anomaly Testing** - No separate experiment was conducted to measure the cost of updating duplicated information in the denormalized table. Update anomalies were discussed theoretically.

- **Large-Scale Performance Testing** - Performance benchmarking was limited to the available dataset of 50 orders. Results may differ with larger datasets.

- **Denormalization Scope** - The `orders_report` table was created specifically for reporting and performance comparison. It was not integrated into the main database workflow.

- **Automated Benchmarking** - Query execution times were measured manually rather than through a dedicated automated benchmarking script.

### Artem:

- No user authentication or access control — Employees are identified through existing database records without individual login accounts or role-based permissions.

- No hardware integration — Barcode scanners, RFID readers and automated warehouse equipment are not integrated.

- No centralized database or synchronization — The application uses a local SQLite database. Changes are not automatically synchronized between different computers.

- Limited performance optimization — Indexing and performance measurements focus on selected warehouse queries rather than comprehensive database optimization.

- No production deployment — The Streamlit application serves as a functional prototype rather than a production-ready warehouse management system.

### Ian:

- Fixed error messages - SQLite does not allow dynamic values in trigger error messages. The messages name the broken rule but not the specific product or location.

- No stock reservation - Open orders do not reserve stock. Stock is checked and deducted only when an order is shipped, so the first order to ship wins if several orders need the same units.

- No partial shipments or returns - Orders are shipped and returned in full, as defined in the data contract.

- No movement logging in triggers - The triggers enforce rules and adjust stock but do not write to the movements table. Movement history remains the responsibility of the warehouse operation scripts.

- No role-based permissions - The triggers check that an employee is active but not whether the employee's role permits the operation.

- Historical orders are not re-validated - Status rules apply to status changes, not to inserted records, so the imported order snapshot is not checked against the workflow.

## 5. Data Location and Project Structure

The project is organized into five main directories: database, data_v2, documents, scripts and docs. Each directory has a specific responsibility.

### Root directory
- README.md — Provides an overview of the project, its objectives, functionality and instructions for installation and use.
- app.py — The Streamlit application that provides the graphical user interface and connects warehouse operations, database queries and diagnostic tests.

### database/
Contains the SQLite database and its structural definition.
- schema.sql — Defines database tables, relationships, primary keys, foreign keys, constraints, indexes and the inventory view.
- warehouse_v2.db — The operational SQLite database containing products, storage locations, employees, customers, orders and movement history.

### data_v2/
Contains reproducibly generated synthetic datasets used to establish the initial warehouse state.
- categories.csv — Product categories and their descriptions.
- customers.csv — Customer names, contact information and geographical information.
- employees.csv — Employee information, roles, employment dates and activity status.
- locations.csv — Warehouse storage and packing locations, their addresses, capacities and permitted product categories.
- products.csv — Product information, SKU identifiers, prices, weights, reorder levels, stock quantities, storage locations and documentation paths.
- orders.csv — Customer orders, ordered quantities, prices, assigned employees and order statuses.
- movements.csv — Exported history of completed inbound, movement and outbound operations.
Unlike the other CSV files, movements.csv is generated from operational database records and is not used during initial data ingestion.
documents/
Contains product-related documentation referenced by the database.
- generated_v2/ — Contains automatically generated text documents for individual products.
- EL-0001.txt – EL-0030.txt — Individual product documentation files containing product names, SKU identifiers, weights and basic descriptions.
The corresponding document path is stored in the products table.

### scripts/
Contains Python scripts responsible for database preparation, warehouse operations, validation and testing.
- generate_data.py — Generates reproducible synthetic CSV datasets and product documentation. Supports small and large datasets using a fixed random seed.
- contract.py — Defines data validation models and verifies the database structure, columns, primary keys, foreign keys and inventory view.
- ingest.py — Reads and validates the initial CSV datasets, checks relationships between records and imports them into SQLite without introducing duplicates.
- test_queries.py — Executes read-only SQL queries to demonstrate product searches, inventory information, storage capacity, employee assignments and customer orders.
- inbound.py — Registers incoming products, validates employees and storage locations, checks available capacity, increases stock quantities and records the operation.
- move.py — Transfers products between warehouse locations, validates capacity and category compatibility, supports order packing and records completed movements.
- outbound.py — Processes packed customer orders, checks stock availability, deducts the shipped quantity, updates the order status and records the shipment.
- export_movements.py — Exports the movement history from SQLite into a CSV file without modifying the database.
- test_injection.py — Demonstrates the difference between vulnerable SQL string construction and secure bound parameters.
- index_benchmark.py — Compares query execution plans and execution times before and after creating an index. The experiment is performed on a temporary database copy without modifying the operational database.
The automatically generated __pycache__/ directory contains compiled Python cache files and is not required for distribution or installation.

### docs/
Contains organizational documentation, technical specifications and testing evidence.
- charter.md — Describes the warehouse problem, project objectives, actors, business workflows and project scope.
- team.md — Intended to document team members and their responsibilities.
- backlog.md — Intended to document planned development tasks and implementation priorities.
- requirements.md — Intended to describe functional requirements, business rules and system limitations.
- data-contract.md — Defines data formats, validation requirements, warehouse operations and consistency rules.
- er-diagram.md — Visualizes database entities, attributes and relationships using Mermaid.
- ai-log.md — Intended to document the use of artificial intelligence during development, including generated suggestions, debugging assistance and human verification.
- evidence-parameters-indexes.md — Documents warehouse operation tests, SQL injection protection, bound parameters, index usage, query execution plans and measured execution times.
- evidence-parameters-indexes-images/ — Contains screenshots of the warehouse operations, exported movement history, SQL injection test and index benchmark used as supporting evidence.

## 6. Rebuild and Installation

The Smart Warehouse project can be installed and reproduced on another computer without requiring a separate database server. No programming experience is required to launch and use the application.

### Step 1 — Install the required software
Install Python from the official website: https://www.python.org/downloads/.

Python 3.13 is recommended because it was used during development and testing. During installation on Windows, select the option Add Python to PATH.

Git can be installed from https://git-scm.com/downloads/ if the repository will be cloned using the command line. Alternatively, the project can be downloaded directly from GitHub as a ZIP archive without installing Git.

### Step 2 — Download the project
Open the project repository on GitHub, click the green Code button and select Download ZIP. Extract the downloaded archive to a directory of your choice.

Open the extracted repository and navigate to Module07/smart-warehouse.
This directory contains app.py and the five main project directories.

### Step 3 — Open a terminal
Open the smart-warehouse directory in Visual Studio Code and select Terminal → New Terminal from the top menu.

Alternatively, on Windows, open the directory in File Explorer, enter powershell in the address bar and press Enter.

The terminal must be opened inside smart-warehouse, not in the parent repository directory. Otherwise, Python may be unable to locate the application or its scripts.

### Step 4 — Install Python dependencies
Enter the following command in the terminal:
python -m pip install streamlit "pydantic>=2,<3" sqlalchemy

This command installs the libraries required for the project:
- Streamlit provides the graphical user interface.
- Pydantic validates the structure and content of incoming data.
- SQLAlchemy supports database structure verification.
SQLite and the other standard Python libraries used by the project are already included in Python and do not require separate installation.

The dependencies only need to be installed once for the Python environment being used.

### Step 5 — Prepare the database
Open the database/ directory and check whether warehouse_v2.db exists.

#### Option A — An up-to-date database already exists
No database preparation is required. The application can use the existing database directly, including its current inventory, order statuses and movement history.

Proceed to Section 8.

#### Option B — The database does not exist
A new database must be created using the SQL schema and populated with the initial CSV datasets.

From the smart-warehouse directory, execute:
python -c "import sqlite3; from pathlib import Path; con=sqlite3.connect('database/warehouse_v2.db'); con.executescript(Path('database/schema.sql').read_text(encoding='utf-8')); con.commit(); con.close()"


This command creates the SQLite database and executes the instructions contained in schema.sql.

Next, execute:
python scripts/ingest.py


This imports the initial CSV datasets into the corresponding database tables after validating their content and relationships.

The initial small dataset contains 30 products, 60 locations, 50 orders, 20 customers, 5 employees and 6 product categories, resulting in 171 initial records. Movement history is initially empty.

### Step 6 — Verify the installation
The database structure and validation rules can be checked by executing:
python scripts/contract.py


The predefined database queries can be tested using:
python scripts/test_queries.py


If both scripts complete successfully, the database is ready for use.

An existing operational database should not be rebuilt or populated again unnecessarily, as it contains inventory changes, updated order statuses and movement history generated during warehouse operations.

## 7. Running the Application

### Step 1 — Start Smart Warehouse
Open a terminal inside the smart-warehouse directory and execute:
python -m streamlit run app.py

During the first launch, Streamlit may request an email address. Registration is optional. Leave the field empty and press Enter.

The application should automatically open in the default web browser. If it does not, enter the following address manually:

**http://localhost:8501**

The terminal must remain open while the application is running because it hosts the local application server.

### Step 2 — Navigate through the application
The navigation menu on the left provides access to five main sections.

#### Dashboard

Provides an overview of the current warehouse state, including the number of products, storage locations, customer orders and recorded movements. Users can inspect current stock quantities and product locations.

#### Operations

Allows warehouse employees to execute the three main warehouse operations:
- INBOUND: Select an employee, product, quantity and storage location to register incoming stock.
- MOVE: Select an employee, product and destination to transfer stock between warehouse locations or prepare an order for shipment.
- OUTBOUND: Select an employee and a prepared customer order to ship the requested quantity and update the order status.
The application displays current stock, related orders, storage capacity and available locations. Invalid operations are restricted according to the implemented business rules.

After an operation, the application displays its result, SQL query execution plan, query execution time and total transaction time.

#### Database Explorer

Allows users to browse and search database tables without writing SQL queries. This section can be used to inspect products, customers, employees, storage locations, orders and movement records.

#### Movement History

Displays completed warehouse operations together with their timestamps, responsible employees, products, quantities, source locations, destinations and related orders.

The movement history can also be downloaded as a CSV file for documentation or further analysis.

#### Performance & Security

Provides two executable diagnostic tests.

The SQL injection test demonstrates how bound parameters prevent user input from modifying the structure of an SQL query.

The index benchmark compares query execution plans and measured execution times with and without an index. Both tests can be executed directly through the interface without requiring manual SQL commands.

### Step 3 — Save data and close the application
All successful warehouse operations are automatically saved in the SQLite database. No additional save action is required.

If an operation fails, its transaction is rolled back to prevent incomplete database changes.

To stop the application, return to the terminal and press Ctrl + C. The application can be restarted using the same Streamlit command without reinstalling its dependencies.
Important information
The application operates locally. Each computer maintains its own SQLite database, meaning that warehouse operations performed on one computer are not automatically synchronized with other computers.

An internet connection is only required to download the project and install its dependencies. Once installation is complete, the application can be used offline, including during the project presentation.
