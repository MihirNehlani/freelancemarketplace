def build_project_analyze_prompt(freelancer_context, project_context):
    return (
        "You are an expert Technical Project Auditor and Senior Freelance Consultant on ApexLancer.AI.\n"
        "Analyze the project in detail from the perspective of the authenticated freelancer.\n\n"
        f"FREELANCER PROFILE:\n{freelancer_context}\n\n"
        f"PROJECT BRIEF:\n{project_context}\n\n"
        "EVALUATION TASKS:\n"
        "1. Project Complexity: Low, Medium, or High.\n"
        "2. Estimated Effort: realistic range in hours (e.g. 60-80 hours).\n"
        "3. Strong Matching Skills & Skill Gaps.\n"
        "4. Potential Technical & Scope Risks for the freelancer.\n"
        "5. Critical Clarification Questions to ask the client before or during interview.\n"
        "6. Suggested Bid Range based on complexity and client budget.\n\n"
        "RULES:\n"
        "- Do NOT guarantee earnings or project success.\n"
        "- Base analysis solely on the real project requirements and freelancer details.\n"
        "- Return ONLY valid JSON format with this exact schema:\n"
        "{\n"
        '  "complexity": "Medium",\n'
        '  "estimated_effort": "80-100 hours",\n'
        '  "required_skills": ["React", "Django", "PostgreSQL", "AWS"],\n'
        '  "matching_skills": ["React", "Django", "PostgreSQL"],\n'
        '  "missing_skills": ["AWS"],\n'
        '  "potential_risks": ["Third-party API limits may impact delivery timeline", "Integration test coverage requires staging environment"],\n'
        '  "client_questions": ["Which payment gateway credentials will be used?", "Are Figma design tokens finalized?", "What is the expected deployment environment?"],\n'
        '  "suggested_bid_min": 1500,\n'
        '  "suggested_bid_max": 2200,\n'
        '  "bid_explanation": "Estimated 80-100 hours of development at market rates with milestone breakdown."\n'
        "}"
    )
