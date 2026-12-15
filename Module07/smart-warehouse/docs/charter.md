# Smart Warehouse — Project Charter

## 1. Organization and Problem

A small electronics warehouse manages its inventory, storage locations, product documentation and customer orders using paper-based records.

Alex Müller, the technical engineer responsible for warehouse operations, wants to digitlize these processes to reduce errors, improve organization and make information easier to access.

## 2. Actors

- Alex Müller — Technical engineer responsible for warehouse operations and stock decisions.
- Sarah — Warehouse employee responsible for locating, moving and picking products.
- Daniel — Warehouse employee responsible for checking and organizing incoming stock.
- Laura — Customer placing product orders.

## 3. Decision and First Query

**Decision:** Can a customer order be fulfilled using the currently available stock, or does the warehouse need to replenish its inventory?

**First query:** Where exactly is the requested product stored, and how many units are available?

## 4. Workflows

**Inventory management:** Locate product → Check quantity and storage location → Validate proposed location → Update storage location or reject invalid operation.

**Order management:** Pending → Picking → Packed → Shipped.

Orders may also be cancelled or returned, subject to the implemented business rules.

## 5. Use Cases and Queries

1. Display products and their categories.
2. Find products, exact storage locations and available quantities.
3. Identify products below their reorder levels.
4. Display orders assigned to each employee.
5. Check occupied and remaining storage capacity.
6. Display customer orders, statuses and total prices.
7. Access product documentation.

## 6. Project Scope

The project uses Modules 1–5:

- Reproducible data generation and ingestion.
- Relational schema, ER diagram and data contracts.
- SQL queries, indexes, query profiling and injection protection.
- Constraints, triggers and error handling.
- Normalization and measured denormalization.

The main end-to-end demonstration focuses on finding a requested product, checking its availability and safely managing its storage location through a usable interface.

## 7. Data Architecture

The main system uses a local SQLite database named `warehouse_v2.db`, containing six tables and one inventory view.

Python scripts generate reproducible synthetic CSV data and validate it before ingestion.

The database runs locally because the project represents a single warehouse and does not require a separate database server.

A separate experimental database copy may be used for normalization and denormalization benchmarks.

## 8. Project Limitations

To keep the project manageable for four students:

- Each product type has one current storage location.
- Each order contains one product type.
- Historical product movements are not recorded.
- Each product has at most one documentation file path.
- Payment processing, supplier management, cloud infrastructure and multiple warehouses are outside the project scope.

## 9. Personal Relevance

The project connects database engineering with Mechatronics and Automation by demonstrating how reliable digital information can support the organization and control of physical industrial processes.