# Design: target A

## Problems today
1. leads.py contains database logic together with authentication and business logic.
2. Several methods access db["leads"] directly, making it hard to maintain database logic.
3. The config query does not check for deleted_at and thus can return a deleted configuration.
4. save_data() accepts the entire client payload, which means clients can change private data like deleted_at.
5. Database logic and document handling are duplicated in multiple functions.

## Target design
1. I will create a new file called avatars/leads_repo.py that will be used to implement all database operations with respect to leads.
2. leads.py should remain responsible for handling any authentication, authorization, business logic and API responses.
3. Then I will move all db["leads"] related calls from leads.py to the repository.
4. I will implement specific methods in repository:
a. ConfigRepo.get_live() – Get only live configurations.
b. ConfigRepo.save() – Save/create configurations with protection of internal fields.
c. LeadRepo.add() – Add a new lead.
d. LeadRepo.list() – Get leads from a certain project.
5. I will use same FakeCollection and the same database instance as before.

## Migration plan (small steps, each one keeps tests green)
1. I will add tests for the existing leads module behaviour and identified edge cases.
2. I will create avatars/leads_repo.py with configuration and leads repository methods.
3. Then I will transfer configuration database methods from leads.py to the repository.
4. After that, I will transfer leads insert and list methods to the repository.
5. I will change leads.py to use repository methods without changing public function signatures.
6. At last I will run the full test suite after each step and fix any issues caused by the changes.

## Rollback
1. I will keep each migration step in seperate commit.
2. If any change causes failure , then I will revert it using git revert.
3. There will be no need to change in database schema.

## Trade-offs and what I am not doing
1. This will create one additional file in the repository, but not any merging of database logic and business logic.
2. The existing FakeCollection is left unmodified.
3. No changes to the database, collection structure, routes and responses of the API.
4. No refactoring of any other modules such as Chat, Usage, Gateway etc.
5. No async code or dependencies added.