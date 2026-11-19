



## Task 1.6 — Local vs. Remote Database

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