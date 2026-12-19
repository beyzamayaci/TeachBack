# TeachBack — Additional mock dataset

An independent extension to the earlier TeachBack demo package. Course identifiers start at course-6 to avoid conflicting with the earlier course-1 through course-5 identifiers. All student identities are fictional, and university/department details are illustrative.

## Files
- demo_data.json: 5 students, 6 courses, 11 assessment test scenarios.
- materials/: 12 original, English-language, searchable PDF lecture notes.

## Using the dataset
1. Register each student with a development-only password chosen locally.
2. Add assigned courses by title and description via the existing Add Lecture flow.
3. Upload each course's two PDF materials through the existing material-processing workflow.
4. Open a TeachBack session, choose a relevant topic and submit the student_explanation.
5. Compare actual AI assessment against the expected_status for the target_concept (a test expectation, not a stored assessment result).
6. Try follow-up and transfer prompts, then submit reassessment_example.

This is portable mock data, not an API-specific request or database seed. Check the existing application's schema and accepted status enum before import. Keep all users and materials isolated; do not overwrite existing records. No passwords or fabricated evaluation histories are provided.
