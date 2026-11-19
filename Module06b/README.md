



## Task 1 — Local vs. Remote Database

**1. What got easier?**

PostgreSQL makes it easier for multiple students to access and update the same database from different computers.

**2. What got harder?**

We now need a server connection, username, password, and network access. We also need to handle connection problems.

**3. What new failure can happen?**

If the PostgreSQL server stops or the network connection fails, all connected students lose access to the database. A local SQLite database does not depend on a separate database server.

**4. Concurrency result (two writers)**

We ran the same UPDATE command from two different connections.

- Initial value: [write your value]
- Final value: [write your value]
- Did one student wait? [Yes / No]
- What happened: [briefly describe what you observed]

PostgreSQL uses row locks to prevent conflicting updates from happening at the same time.

The proves are presented on the pictures:

- [Entering the server]()

- [Adding an additional row into the table]()

- The 2-windows works are [1 - here]() and [2 - here]()

- [The denied access to the server]()



## Task 2 — The Shape (schemaless)

**1. What does EXPLAIN QUERY PLAN do?**

It shows us how SQLite plans to execute a query, instead of simply returning the matching machines.

Our program produced these two outputs:

SEARCH device USING INDEX ix_device_vendor

1 - SQLite uses the index.

SCAN device

2 - SQLite checks the table rather than using that index.

**2. Why does this happen?**

SQLite matches expression indexes based on the expression written in the query.

So:
- json_extract(meta, '$.vendor') matches the index.
- meta ->> 'vendor' does not match that index.
Both can return the same results, but SQLite chooses different execution plans.

**3. What's the difference?**

A key-value store is useful for simple lookups, such as finding a dashboard session using its ID.

SQLite supports key lookups but also allows SQL queries, filtering, and relationships between tables.

Our preliminary choice: SQLite for dashboard sessions because it is flexible and supports more complex queries.

