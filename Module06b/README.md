## Learning Goals

By the end of this module, you can:
1. Store **semi-structured data (JSON)** in SQLite and query it with `json_extract`/`json_each` and an **expression index**.
2. Implement and evaluate a **key-value access pattern** against SQLite.
3. Explain **ACID vs. BASE** and the **CAP theorem** in terms of the systems you actually ran.
4. Choose an engine per workload and **defend the choice with a measurement**.
5. Say what changes — and what gets harder — when the same data lives on a **server**.




## Task 1 — Local vs. Remote Database

**1. What got easier?**

PostgreSQL makes it easier for multiple students to access and update the same database from different computers.

**2. What got harder?**

We now need a server connection, username, password, and network access. We also need to handle connection problems.

**3. What new failure can happen?**

If the PostgreSQL server stops or the network connection fails, all connected students lose access to the database. A local SQLite database does not depend on a separate database server.

**4. Concurrency result (two writers)**

We ran the same UPDATE command from two different connections.

- Initial value: 0 / 2
- Final value: 2 / 4
- Did one student wait? - At first NO, but in the second run YES
- What happened: At the first time the commands worked very fast so the second user hasn't noticed anything. At the second run it was written to wait for the second user until the first one is done with his code. He had to wait exactly until the first user gave a command which tells the compiler that his enter is over and the second user may start the enterings

PostgreSQL uses row locks to prevent conflicting updates from happening at the same time.

The proves are presented on the pictures:

- [Entering the server](https://github.com/Arshia-zi/databases-portfolio/blob/main/Module06b/pictures/Task1.2.png)

- [Adding an additional row into the table](https://github.com/Arshia-zi/databases-portfolio/blob/main/Module06b/pictures/Task1.3.png)

- The 2-windows works are [1 - here](https://github.com/Arshia-zi/databases-portfolio/blob/main/Module06b/pictures/Task1.4a.png) and [2 - here](https://github.com/Arshia-zi/databases-portfolio/blob/main/Module06b/pictures/Task1.4b.png)

- [The denied access to the server](https://github.com/Arshia-zi/databases-portfolio/blob/main/Module06b/pictures/Task1.5.png)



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

