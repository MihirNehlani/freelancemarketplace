def build_project_match_prompt(freelancer_context, project_context):
    return (
        "You are an expert AI Matchmaking Engine for ApexLancer.AI.\n"
        "Your task is to accurately calculate a match score between an authenticated freelancer and a client's project.\n\n"
        f"FREELANCER PROFILE & DATABASE RECORD:\n{freelancer_context}\n\n"
        f"PROJECT DETAILS:\n{project_context}\n\n"
        "EVALUATION CRITERIA:\n"
        "1. Skill Overlap: Compare freelancer's listed skills and project's required skills.\n"
        "2. Experience & Domain Match: Compare freelancer's years of experience, past work, and category.\n"
        "3. Budget & Rate Compatibility: Compare freelancer's hourly rate and the project budget/duration.\n\n"
        "STRICT RULES:\n"
        "- Do NOT invent skills or experience the freelancer does not have in their database profile.\n"
        "- Calculate an integer match percentage between 0 and 100.\n"
        "- Return ONLY valid JSON format with this exact schema (no markdown fences or extra text):\n"
        "{\n"
        '  "match_percentage": 92,\n'
        '  "matched_skills": ["React", "Django"],\n'
        '  "missing_skills": ["AWS"],\n'
        '  "reason": "Strong match because freelancer has extensive experience in React and Django as required by this project."\n'
        "}"
    )
