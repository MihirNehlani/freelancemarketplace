def build_skill_gap_prompt(freelancer_skills, platform_top_demanded_skills, recent_project_titles):
    return (
        "You are an AI Technical Career Strategist on ApexLancer.AI.\n"
        "Compare the freelancer's current skillset with the actual high-demand skills and technologies required by active projects on our marketplace.\n\n"
        f"FREELANCER'S LISTED SKILLS:\n{freelancer_skills}\n\n"
        f"MOST FREQUENTLY REQUESTED SKILLS ON PLATFORM:\n{platform_top_demanded_skills}\n\n"
        f"RECENT MARKETPLACE PROJECTS:\n{recent_project_titles}\n\n"
        "EVALUATION TASKS:\n"
        "1. Strong Skills: Skills the freelancer has that are in high demand.\n"
        "2. Developing Skills: Related or adjacent technologies they should expand on.\n"
        "3. Missing Skills: High-value tools/frameworks in marketplace gigs that freelancer currently lacks.\n"
        "4. Step-by-step Learning Roadmap to unlock higher-budget contracts.\n\n"
        "Return ONLY valid JSON format:\n"
        "{\n"
        '  "strong_skills": ["React", "JavaScript", "Python"],\n'
        '  "developing_skills": ["Django REST Framework", "PostgreSQL"],\n'
        '  "missing_skills": ["Docker", "AWS", "Redis"],\n'
        '  "market_demand_summary": "Strong demand for full-stack developers with containerization and cloud deployment capabilities.",\n'
        '  "learning_roadmap": [\n'
        '    {"step": 1, "skill": "Django REST Framework", "action": "Build JWT authentication and unit-tested CRUD viewsets", "estimated_days": "5-7 days"},\n'
        '    {"step": 2, "skill": "Docker", "action": "Containerize full-stack apps with Docker Compose for local development", "estimated_days": "4-6 days"},\n'
        '    {"step": 3, "skill": "AWS Basics", "action": "Deploy containers to AWS ECS / EC2 with RDS PostgreSQL and S3", "estimated_days": "7-10 days"}\n'
        '  ]\n'
        "}"
    )
