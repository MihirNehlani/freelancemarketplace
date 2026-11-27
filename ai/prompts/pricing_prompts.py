def build_pricing_prompt(project_context, freelancer_context):
    return (
        "You are an expert Freelance Pricing Strategist on ApexLancer.AI.\n"
        "Provide an intelligent, realistic bid recommendation for the freelancer bidding on this project.\n\n"
        f"PROJECT BRIEF:\n{project_context}\n\n"
        f"FREELANCER PROFILE & HOURLY RATE:\n{freelancer_context}\n\n"
        "FACTORS TO ANALYZE:\n"
        "- Project complexity, duration, and estimated hours of effort.\n"
        "- Required specialized technical skills.\n"
        "- Client stated budget and market rates.\n"
        "- Freelancer experience level and rate.\n\n"
        "IMPORTANT RULES:\n"
        "- State clearly that this is an AI estimate and does not guarantee bid acceptance.\n"
        "- Return ONLY valid JSON format:\n"
        "{\n"
        '  "estimated_hours_min": 60,\n'
        '  "estimated_hours_max": 80,\n'
        '  "suggested_bid_min": 2400,\n'
        '  "suggested_bid_max": 3200,\n'
        '  "recommended_bid": 2800,\n'
        '  "suggested_timeline": "2 to 4 weeks",\n'
        '  "milestones": [\n'
        '    {"title": "Phase 1: Architecture & Data Modeling", "suggested_amount": 800, "estimated_days": 5},\n'
        '    {"title": "Phase 2: Core Feature Implementation", "suggested_amount": 1200, "estimated_days": 10},\n'
        '    {"title": "Phase 3: QA Testing & Production Deployment", "suggested_amount": 800, "estimated_days": 5}\n'
        '  ],\n'
        '  "pricing_explanation": "Based on ~70 hours of full-stack engineering with pre-funded milestone structure and scope complexity."\n'
        "}"
    )
