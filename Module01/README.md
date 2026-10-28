# Module 1: Introduction and Local-First

## Learning Goals

By the end of this module, I can:

1. Explain how this class works: the CBL/PBL philosophy, the portfolio-based *Kombinationsprüfung*, and the "moving bar" of a first-time course.
2. Set up my personal GitHub portfolio from the course template, with a clean first commit and a `.gitignore` that keeps databases and secrets out of Git.
3. Set up the entire toolchain reproducibly with `uv`: one fixed Python plus SQLite, DuckDB, Datasette, and more, on Windows, macOS, or Linux, and verify it.
4. Explain, with a measurement and not a slide, the difference between an embedded database and a client/server database, and why most local apps should not run a server.
5. Load real rows into SQLite and query them from Python using bound parameters.
6. Take a first LLM-generated query, run it, and begin the habit that defines this course: verify before you trust.



**What I plan to explore:** how embedded databases like SQLite work, and how they differ from client/server databases.



## Task Personal Profile
Module description

## Task Inspirations

- Inspiration 1
- Inspiration 2

## Task Personal Profile

## Task What is IoT

Domains and included areas:

-
-


Commonly used (data) protocols:

-
-

Typical devices (appliance or micro controller):

-
-

Challenges:

-
-


## Task sqlite3 shell tour

Files: [shell-tour.txt](shell-tour.txt), [tour.sql](tour.sql)

The dot-command I found most useful was: 
.schema: because it shows exactly how a table was created (its columns and types) without having to run a query.

.tables: because it lists every table in the database right away, so I know what I’m working with.

.timer on: because it shows how long a query takes, which I can use to compare queries later.

.output: because it saves results straight into a file, which is handy as evidence for my portfolio.

.dump: because it exports the whole database as SQL text, so I can rebuild it or put it in Git.


## Reflection 1
[Reflection 1](/Reflections/ref01.md)
