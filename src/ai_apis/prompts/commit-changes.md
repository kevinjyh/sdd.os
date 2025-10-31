Commit all changes with a descriptive message:

1. Stage all files
2. Create a commit with message that titles:
   - step type (test | feature)
   - feature scope
   - scenario name
3. And the message body that includes:
   - Brief description of what was fixed/implemented
   - Any important implementation details
4. Follow the Angular commit message conventions

Example:
"""
test(Greeting): Greeting with username - Add entity and repository

- Add entity and repository
- Created Greeting entities with JPA annotations
- Implemented GreetingRepository interface
- Added step definitions for Greeting scenarios
   - Greeting_Scenario_Greeting_With_Name: set up initial game state
"""

"""
feature(Greeting): Greeting with username - Implement service and controller

- Implemented GreetingService with greet(username) logic
- Created GreetingController REST endpoint `/api/greeting/{username}`
- Integrated service into controller to return personalized greeting
- Added exception handling for empty or null username
"""
