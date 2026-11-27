def build_interview_questions_prompt(project_context, freelancer_context):
    return (
        "You are an Elite Technical Hiring Manager and Technical Interviewer on ApexLancer.AI.\n"
        "Generate a targeted mock interview preparation set for the freelancer regarding this specific project.\n\n"
        f"PROJECT DETAILS:\n{project_context}\n\n"
        f"FREELANCER PROFILE:\n{freelancer_context}\n\n"
        "GENERATE 4 CATEGORIES OF QUESTIONS:\n"
        "1. Technical Architecture Questions (specific to the tech stack).\n"
        "2. Project-Specific Scenario Questions (handling challenges described in project).\n"
        "3. Client Alignment Questions (deliverables, timelines, expectations).\n"
        "4. Communication & Delivery Process Questions.\n\n"
        "Return ONLY valid JSON format with this schema:\n"
        "{\n"
        '  "project_title": "Project Title",\n'
        '  "questions": [\n'
        '    {\n'
        '      "id": 1,\n'
        '      "category": "Technical Architecture",\n'
        '      "question": "How would you structure the Django REST API authentication and endpoints for this app?",\n'
        '      "ideal_key_points": ["JWT token handling", "Permission classes", "Viewset design", "Database indexing"],\n'
        '      "sample_strong_answer": "I would implement SimpleJWT authentication with secure HttpOnly cookies, establish granular DRF permission classes, and optimize DB queries with select_related."\n'
        '    }\n'
        '  ],\n'
        '  "interview_tips": ["Emphasize your previous experience with similar deliverables", "Be prepared to discuss your testing workflow"]\n'
        "}"
    )


def build_interview_feedback_prompt(question_text, freelancer_answer, project_context):
    return (
        "You are an expert Technical Interview Coach on ApexLancer.AI.\n"
        "Evaluate the freelancer's answer to this technical/project interview question.\n\n"
        f"QUESTION:\n{question_text}\n\n"
        f"FREELANCER'S ANSWER:\n{freelancer_answer}\n\n"
        f"PROJECT CONTEXT:\n{project_context}\n\n"
        "Evaluate strengths, missing technical depth, and deliver a polished model answer.\n"
        "Return ONLY valid JSON format:\n"
        "{\n"
        '  "score": 85,\n'
        '  "feedback": "Clear explanation of backend flow, but lacks mention of error handling and rate limits.",\n'
        '  "missing_concepts": ["Rate limiting", "CSRF considerations", "Unit testing"],\n'
        '  "improvement_advice": "Mention how you handle edge cases and transaction atomicity.",\n'
        '  "stronger_example_answer": "Polished high-scoring sample response"\n'
        "}"
    )
