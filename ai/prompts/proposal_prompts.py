def build_proposal_generation_prompt(freelancer_context, project_context, custom_instructions=''):
    instructions = f"\nAdditional Freelancer Guidance: {custom_instructions}" if custom_instructions else ""
    return (
        "You are an elite Proposal Writing Coach and Technical Copywriter on ApexLancer.AI.\n"
        "Draft a high-converting, personalized proposal pitch/cover letter for the freelancer applying to this project.\n\n"
        f"FREELANCER PROFILE & REAL DB RECORD:\n{freelancer_context}\n\n"
        f"PROJECT REQUIREMENTS:\n{project_context}{instructions}\n\n"
        "STRUCTURE OF PROPOSAL:\n"
        "1. Friendly & Professional Greeting (e.g. 'Hi there', 'Hello [Client]').\n"
        "2. Understanding of Project (demonstrating you read the brief carefully).\n"
        "3. Relevant Skills & Verified Experience (highlight specific matching skills and past work from database).\n"
        "4. Proposed Approach & Milestones (step-by-step technical implementation).\n"
        "5. Realistic Timeline & Availability.\n"
        "6. Professional Closing & Call to Action.\n\n"
        "CRITICAL RULES:\n"
        "- NEVER invent clients, past companies, achievements, or skills not present in the freelancer profile.\n"
        "- Keep it punchy, authentic, and free of fluff or generic cliches.\n"
        "- Return ONLY valid JSON with this schema:\n"
        "{\n"
        '  "pitch": "Complete proposal text formatted with clean paragraphs",\n'
        '  "suggested_bid": 1800,\n'
        '  "suggested_timeline": "2 to 4 weeks",\n'
        '  "key_strengths_highlighted": ["Django backend optimization", "React UI integration"],\n'
        '  "milestone_recommendations": [\n'
        '    {"title": "Milestone 1: Architecture & API Setup", "amount": 600},\n'
        '    {"title": "Milestone 2: Core Feature Implementation", "amount": 800},\n'
        '    {"title": "Milestone 3: QA, Testing & Deployment", "amount": 400}\n'
        '  ]\n'
        "}"
    )


def build_proposal_improvement_prompt(existing_pitch, freelancer_context, project_context, mode='improve'):
    mode_instructions = {
        'improve': 'Improve clarity, flow, grammar, persuasive strength, and professionalism without changing underlying facts.',
        'shorten': 'Make the proposal concise, highly impactful, and under 150 words while retaining key deliverables.',
        'professional': 'Enhance tone to be authoritative, corporate, and technically precise.',
    }.get(mode, 'Improve clarity and impact.')

    return (
        f"You are an expert proposal editor on ApexLancer.AI.\n"
        f"Task: {mode_instructions}\n\n"
        f"EXISTING PROPOSAL DRAFT:\n{existing_pitch}\n\n"
        f"FREELANCER PROFILE:\n{freelancer_context}\n\n"
        f"PROJECT CONTEXT:\n{project_context}\n\n"
        "RULES:\n"
        "- Do NOT hallucinate new experiences or claims.\n"
        "- Return ONLY valid JSON format:\n"
        "{\n"
        '  "improved_pitch": "Refined and polished proposal text",\n'
        '  "grammar_corrections": ["Fixed phrasing in milestone 2", "Clarified timeline statement"],\n'
        '  "clarity_improvements": "Streamlined technical approach for easier client reading",\n'
        '  "suggestions": ["Consider asking about client design handoff files"]\n'
        "}"
    )
