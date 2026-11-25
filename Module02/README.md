# Module 2

Module description

## Learning Goals

<a id="lg1"></a>
### LG1 — `Reconstruction`

Reconstruct an ER/EER model (entities, attributes, keys, relationships, cardinalities) from an undocumented SQL schema.

**Evidence:** [LG1](#task-reconstruction)

<a id="lg2"></a>
### LG2 — `Identification`

Identify integrity defects — missing foreign keys, orphan rows, redundant data, normalization violations — with queries, not intuition.

**Evidence:** [LG2](#task-identification)

<a id="lg3"></a>
### LG3 — `Relationship`

Distinguish an entity relationship from an attribute, and a surrogate key from a natural key, and justify the choice.

**Evidence:** [LG3](#task-relationship)

<a id="task-reconstruction"></a>
## Task Reconstruction

**Proves:** [LG1](#lg1) - Was made by my own

- Preparations were done in the file [study-log.mb](https://github.com/Asckord/HSBI-Databases/blob/main/Module02/study-log.md)

- List of the entities primary keys are [here](https://github.com/Asckord/HSBI-Databases/blob/main/Module02/er-audit.md)

- The made ER-diagram can be found [here](https://github.com/Asckord/HSBI-Databases/blob/main/Module02/pictures/Made%20ER-diagram.png)

- The determination of the cardinalities is [here](https://github.com/Asckord/HSBI-Databases/blob/main/Module02/pictures/Determination%20of%20the%20cardinalities.png)

- 1:1: The legacy schema does not explicitly model a one-to-one relationship because it contains no separate Nameplate entity or uniqueness constraints to enforce such a relationship (doesn't exist in our situation)

- 1:N: The schema implicitly represents one-to-many relationships between Machine and MaintenanceJob, and between Technician and MaintenanceJob, through the machine_name and technician columns, but it does not enforce these relationships with foreign keys

- M:N: The relationship between MaintenanceJob and Part is hidden in the parts_used text column, which stores multiple part numbers in a single field instead of using a junction table

<a id="task-identification"></a>
## Task Identification

**Proves:** [LG2](#lg2) - Was made by my own

All the [defects](https://github.com/Asckord/HSBI-Databases/blob/main/Module02/pictures/Defects.png):

- Maintenance work for machine cnc-05 may be omitted from machine-specific maintenance reports, causing required service work to be overlooked

- Duplicate part number P-1003 may cause incorrect inventory counts, duplicate join results, and inaccurate maintenance cost calculations

- Text-based price comparisons may return incorrect results, leading to inaccurate cost reports and purchasing decisions

- The invalid installation date for RANDOM-NAME prevents reliable calculation of machine age and may distort maintenance planning

- Maintenance job 1 is omitted from the join because it lists two parts in one text field, resulting in incomplete records of parts used and potentially inaccurate maintenance reports

<a id="task-relationship"></a>
## Task Relationship

**Proves:** [LG3](#lg3) - Was made by my own

- The [file](https://github.com/Asckord/HSBI-Databases/blob/main/Module02/contract.py) was successfully made and the [result was received](https://github.com/Asckord/HSBI-Databases/blob/main/Module02/contract.sql)

- Pydantic validates that machine_id is at least 1 and serial_no starts with SN-, providing immediate feedback on invalid input. The database enforces primary keys, foreign keys, non-null constraints, and unique serial numbers to protect data integrity, even when data bypasses Pydantic validation. This separates input validation from database-level integrity guarantees

## Reflection 2

[Reflection 2](../Reflections/ref02.md)
