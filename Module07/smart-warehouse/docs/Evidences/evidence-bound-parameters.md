# Evidence – Bound Parameters

**Responsible:** Arshia Ziaee

**Related module:** Module 2 – Data Ingestion

## Problem

Directly inserting incoming data into SQL statements can cause syntax errors and introduce security vulnerabilities. For example, a customer's name may contain an apostrophe, such as O'Connor.

## Experiment

Two insertion methods were tested using identical customer information and a temporary in-memory copy of the warehouse database.

### Without bound parameters

Values were inserted directly into the SQL statement using Python string formatting. The insertion failed because the apostrophe was interpreted as part of the SQL syntax.

### With bound parameters

The SQL statement used question mark placeholders (`?`), with the values supplied separately. The insertion succeeded, and the customer's name was stored correctly.

## Results

| Measurement | Without bound parameters | With bound parameters |
|---|---|---|
| Input | O'Connor | O'Connor |
| Insertion | Failed | Successful |
| Records inserted | 0 | 1 |
| Correct data handling | No | Yes |

## Decision

Bound parameters are used in our ingestion process to separate SQL instructions from incoming data. This ensures correct handling of special characters and helps protect against SQL injection.

## Reproduction

Run `python scripts/test_bound_parameters.py` from the smart-warehouse directory.

- [Test script](../../scripts/test_bound_parameters.py)
- [Terminal output](bound-parameters-output.txt)

The experiment uses an in-memory copy of the warehouse database. No original data is modified.