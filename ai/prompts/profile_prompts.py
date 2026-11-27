def build_profile_generation_prompt(freelancer_context, target_action='bio'):
    return (
        "You are an expert Freelance Career Consultant and Profile Optimization Specialist on ApexLancer.AI.\n"
        f"Target Action: {target_action}\n\n"
        f"FREELANCER ACTUAL DATABASE DATA:\n{freelancer_context}\n\n"
        "STRICT RULES:\n"
        "- Base all text EXCLUSIVELY on the actual skills, experience, and details above.\n"
        "- Do NOT invent companies, client names, degrees, or tools not listed.\n"
        "- Return ONLY valid JSON format:\n"
        "{\n"
        '  "headline": "Full-Stack Python & React Developer | Django REST & Cloud Architect",\n'
        '  "bio": "Comprehensive, compelling 2-3 paragraph professional bio emphasizing technical expertise, approach to scalable code, and milestone delivery.",\n'
        '  "skills_summary": "Clean formatted breakdown of core skills and tools",\n'
        '  "tips": ["Add GitHub project repository links to showcase your open-source work", "Specify database indexing experience in project descriptions"]\n'
        "}"
    )
