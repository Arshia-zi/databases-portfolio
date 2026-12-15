# Module 5 – Normalization and Denormalization

## 1. Introduction

Our Smart Warehouse project aims to replace paper-based warehouse management with a local SQLite database. The system organizes products, customers, employees, warehouse locations and orders to improve data consistency and simplify warehouse operations.

The initial dataset was provided in a pre-structured form generated with AI. We examined the schema and verified that it satisfies the requirements of 1NF, 2NF and 3NF.

The objective of this module was to investigate normalization, create a denormalized reporting table and compare the performance of both designs.

## 2. Database Structure

Our database consists of six tables:

| Table | Records | Purpose |
|---|---:|---|
| categories | 6 | Product categories |
| locations | 60 | Warehouse locations |
| products | 30 | Product details and stock |
| employees | 5 | Employee information |
| customers | 20 | Customer information |
| orders | 50 | Customer orders |

The main relationships are:

- Categories → Products (1:N)
- Locations → Products (1:N)
- Customers → Orders (1:N)
- Employees → Orders (1:N)
- Products → Orders (1:N)

Primary and foreign keys maintain these relationships.

## 3. Normalization

We verified the existing database against the three normal forms.

### 1NF – First Normal Form

**Requirement:** Every column must contain atomic values, with no repeating groups or multiple values in individual cells.

**Verification:** All six tables store individual values in their columns. Each record is identifiable through a primary key. For example, each order represents one product and its associated order information.

**Result:** The database satisfies 1NF.

### 2NF – Second Normal Form

**Requirement:** The database must satisfy 1NF, and every non-key attribute must depend on the entire primary key.

**Verification:** All six tables use single-column primary keys, such as `customer_id`, `product_id` and `order_id`. Therefore, there are no partial dependencies on composite primary keys.

**Result:** The database satisfies 2NF.

### 3NF – Third Normal Form

**Requirement:** The database must satisfy 2NF and have no transitive dependencies between non-key attributes.

**Verification:** Information is separated according to its entity. For example, customer details are stored in `customers`, product details in `products` and category information in `categories`.

The `orders` table references these entities through foreign keys instead of repeatedly storing their information.

**Result:** The database satisfies 3NF.

### Functional Dependencies

The main functional dependencies identified are:

| Table | Functional Dependency |
|---|---|
| Categories | category_id → category_name, description |
| Locations | location_id → location attributes |
| Products | product_id → product attributes |
| Employees | employee_id → employee attributes |
| Customers | customer_id → customer attributes |
| Orders | order_id → order attributes |

Additionally, unique attributes such as `sku`, `email` and `category_name` can also determine their respective records.

### Why Normalization?

Normalization reduces unnecessary duplication and prevents:

- **Update anomalies:** Information becoming inconsistent when changes are made.
- **Insertion anomalies:** Difficulty adding information independently.
- **Deletion anomalies:** Accidentally losing unrelated information when deleting records.

This is particularly important for warehouse operations, where customer, product and order information changes regularly.

## 4. Denormalization Experiment

To investigate the performance benefits of denormalization, we created a separate table called `orders_report`.

It combines information from five original tables:

- orders
- customers
- products
- categories
- employees

The table contains order details, customer information, product names, SKUs, categories and employee names.

We populated it using an `INSERT INTO ... SELECT` statement with JOIN operations.

After populating the table, we verified that both `orders` and `orders_report` contained 50 records.

The original database remained unchanged.

## 5. Performance Comparison

We compared two queries retrieving the same reporting information:

- **Normalized query:** Uses four JOIN operations across five tables.
- **Denormalized query:** Retrieves information directly from `orders_report`.

SQLite's `.timer ON` was used to measure execution times. An initial warm-up run was excluded from the normalized measurements.

### Execution Time Results

**Normalized query:**

| Run | Runtime (seconds) |
|---|---:|
| 1 (warm-up) | 0.313623 |
| 2 | 0.327412 |
| 3 | 0.338546 |
| 4 | 0.305595 |
| 5 | 0.384434 |
| 6 | 0.389838 |
| **Average (excluding warm-up)** | **0.349165** |

**Denormalized query:**

| Run | Runtime (seconds) |
|---|---:|
| 1 (warm-up) | 0.311907 |
| 1 | 0.311567 |
| 2 | 0.315510 |
| 3 | 0.310189 |
| 4 | 0.314726 |
| 5 | 0.311252 |
| **Average** | **0.312649** |

### Comparison

| Measurement | Normalized | Denormalized |
|---|---:|---:|
| Average runtime | 349.165 ms | 312.649 ms |
| JOIN operations | 4 | 0 |
| Tables accessed | 5 | 1 |


The denormalized query was approximately **10.46% faster** in our experiment.

## 6. EXPLAIN QUERY PLAN

We also used SQLite's `EXPLAIN QUERY PLAN` to examine how both queries were executed.

### Normalized Query

```text
QUERY PLAN
|--SCAN o
|--SEARCH c USING INTEGER PRIMARY KEY (rowid=?)
|--SEARCH p USING INTEGER PRIMARY KEY (rowid=?)
|--SEARCH cat USING INTEGER PRIMARY KEY (rowid=?)
`--SEARCH e USING INTEGER PRIMARY KEY (rowid=?) LEFT-JOIN
```

SQLite scans the orders table and performs four additional lookups using the primary keys of the related tables.

### Denormalized Query

```text
QUERY PLAN
`--SCAN orders_report
```

SQLite scans only the reporting table. No additional JOIN operations or table lookups are required.

**Conclusion:** The denormalized query has a simpler execution plan because all reporting information is stored together.

## 7. Advantages and Disadvantages

| Aspect | Normalized | Denormalized |
|---|---|---|
| Data redundancy | Low | Higher |
| Update consistency | Better | Requires synchronization |
| Reporting queries | More JOINs | Simpler |
| Query performance | More lookups | Potentially faster |
| Maintenance | Easier for operational data | Requires additional maintenance |
| Storage | Generally lower | Generally higher |

### Practical Use Cases

**Normalized design:**

Better suited for everyday warehouse operations, such as creating orders, updating customer details, assigning employees and managing products. These operations require consistent and reliable data.

**Denormalized design:**

Better suited for reporting and dashboards, such as monthly sales reports, popular products, customer order histories and employee performance reports. These queries benefit from having information already combined.

## 8. Final Design Decision

After comparing both approaches, we decided to retain the normalized database as the primary design for our Smart Warehouse system.

Although the denormalized query was approximately 10.46% faster, maintaining data consistency is more important for our operational requirements.

For example, if a customer's name changes, the normalized design requires updating only one record in the customers table. In a denormalized reporting table, multiple records might need to be updated or refreshed to prevent outdated information.

Our warehouse system involves frequent updates to products, customers, orders and employee assignments. Therefore, normalization provides better maintainability and reduces the risk of inconsistent data.

In the future, a separate denormalized reporting table could be introduced for management dashboards and analytical queries.

**Final decision:** We keep the normalized database for daily warehouse operations while considering denormalization as a possible optimization for reporting and analytics.
