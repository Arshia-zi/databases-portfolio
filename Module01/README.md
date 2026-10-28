# Module 1: Introduction and Local-First

## Learning Goals

By the end of this module, I can:

1. Explain how this class works — the CBL/PBL philosophy, the portfolio-based project work assessment, and the "moving bar" of a first-time course.
2. Set up my personal GitHub portfolio from the course template, with a clean first commit and a `.gitignore` that keeps databases and secrets out of Git.
3. Set up the entire toolchain reproducibly with `uv`: one fixed Python plus SQLite, DuckDB, Datasette, and more, on Windows, macOS, or Linux, and verify it.
4. Explain, with a measurement and not a slide, the difference between an embedded database and a client/server database, and why most local apps should not run a server.
5. Load real rows into SQLite and query them from Python using bound parameters.
6. Take a first LLM-generated query, run it, and begin the habit that defines this course: verify before you trust.



**What I plan to explore:** how embedded databases like SQLite work, and how they differ from client/server databases.



## Task Personal Profile

- **Studies:** Mechatronics and Automation (B.Eng.) at HSBI.
- **Programming:** In this course I am using Python for the first time with `uv`.
- **Databases / SQL:** no previous experience or what I have used before.
- **Command line and Git:** basic, first time using GitHub
- **Expectations:** I want to learn how to design a database, write correct SQL, and build a small working project with my pod. I also want to learn how to check AI-generated queries before trusting them.



## Task What is IoT

The Internet of Things (IoT) means physical devices with sensors that collect data and send it over a network. Much of that data ends up in a database.

Domains and included areas:

- Industrial automation (machine monitoring, predictive maintenance)
- Smart home and buildings (heating, lighting, security)
- Agriculture, healthcare and logistics (soil sensors, wearables, tracking)

Commonly used (data) protocols:

- MQTT (lightweight publish/subscribe messaging)
- HTTP / REST
- Bluetooth Low Energy, Zigbee, LoRaWAN, Modbus, OPC UA

Typical devices (appliance or micro controller):

- Microcontrollers such as the ESP32 and Arduino
- Raspberry Pi as a small gateway or local server
- Sensors (temperature, vibration, humidity) and smart plugs or thermostats

Challenges:

- Security and privacy (many devices have weak protection)
- Different standards that don't work together
- Large amounts of data that must be stored and queried (which is where this course comes in)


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
