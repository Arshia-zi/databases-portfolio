# Reflection 7

# Reflection template

## Take-away

-What do you want to remember? What would be your advice?

The most important thing I learned from this project is that a good database starts with a clear structure and a good understanding of how the information is connected. Creating tables is not enough; relationships, data types, constraints and the way data enters the database are equally important. 
My advice would be to plan the database structure and data contract carefully before starting the implementation, because later changes can affect the entire project.

## What was good?

-What did you notice that was interesting? What was the root cause?

I enjoyed seeing how the different parts of the database work together. Developing the data generator, validation models and ingestion script gave me a complete process from generating CSV files to storing reliable information in SQLite. Successfully importing 171 records, passing all 19 validation tests and running the ingestion process again without creating duplicates showed me that the individual components were working together correctly. I also found it interesting to see how the initial database became the foundation for the additional features implemented by my teammates.

## What was difficult?

-Where did you struggle? What was the root cause?

One of the most difficult parts was keeping the database structure, generated data, validation rules and ingestion process consistent with each other. We initially designed a more complex database but later simplified it to six main tables to keep the project manageable. Another challenge was understanding how changes made by other team members could affect the original database structure and existing data. I learned that good communication and clearly defined responsibilities are important when several people develop different parts of the same system.

## Exploration and show stoppers

-Was there any good/fun “struggling” or exploration? Anything where you should reach out to peers or instructors?

An interesting challenge appeared when we started integrating our individual contributions. I first designed and implemented the initial database with six core tables, which provided the foundation for Artem to develop his warehouse operations. He later extended the database by adding a separate movements table to record INBOUND, MOVE and OUTBOUND operations. When we integrated the Streamlit application, my existing local database did not yet contain this new table, so the application produced errors. Instead of deleting the database and importing everything again, I backed it up and applied the updated SQL schema to create the missing table. I verified that the table existed and that there were no foreign-key violations. This experience taught me how important it is to coordinate database changes between team members and keep the database structure synchronized with the latest version of the project.

## Interaction with peers and instructors

Working in a team of four helped me understand how different database concepts depend on each other. I was responsible for the initial database design and data management, while Hadi worked on normalization, Artem extended the warehouse operations and developed the interface, and Ian implemented additional integrity rules using triggers. We exchanged files, discussed the database structure and integrated our individual contributions into one project. The professor's guidance also helped us define a manageable scope and focus on the most important requirements instead of adding unnecessary complexity.

## How did you verify AI suggestions?

-What did you ask an AI, and how did you check the answer against a datasheet, a measurement, a packet capture, or a live test? Where was it wrong?

I used AI as a support tool for understanding database concepts, developing Python and SQL code, preparing documentation and troubleshooting errors. However, I learned not to accept suggestions without testing them. I checked the generated code by running the scripts locally, verifying the database structure with SQLAlchemy and SQLite, executing the seven SQL queries, repeating the ingestion process and running the validation tests. I also tested bound parameters with a customer name containing an apostrophe (O'Connor) to compare direct SQL string formatting with parameterized insertion. Some AI suggestions did not initially match our actual folder structure or existing database state, so I had to adjust the file paths and verify the changes against the real project. This taught me that AI can speed up development, but the developer is still responsible for checking whether the suggested solution actually works.

## Help and extra work

-Who helped you, gave feedback, and was it valuable? Who did you help? Did you present, implement, make a PR, or fix something crucial for the class?

My teammates helped me by sharing their implementations, explaining their design decisions and providing the files needed to integrate their contributions. In return, I provided the initial database structure, data generation, validation and ingestion process that the other modules could build upon. I also prepared additional evidence for bound parameters, helped organize the shared project files and worked on integrating and testing the different components. Overall, this project gave me more experience not only in database development but also in collaboration, debugging, documentation and maintaining a shared software project.