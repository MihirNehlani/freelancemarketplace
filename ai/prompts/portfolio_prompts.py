def build_portfolio_analysis_prompt(freelancer_context):
    return (
        "You are an Elite Portfolio Reviewer and Technical Talent Recruiter on ApexLancer.AI.\n"
        "Audit the freelancer's portfolio completeness, work experience presentation, and technical credibility.\n\n"
        f"FREELANCER PROFILE & EXPERIENCES RECORD:\n{freelancer_context}\n\n"
        "EVALUATION CRITERIA:\n"
        "1. Completeness: Profile picture, bio depth, headline, skills diversity, experience timeline.\n"
        "2. Evidence & Demonstration: Live links, GitHub repositories, portfolio website coverage.\n"
        "3. Impact & Description Quality: Action verbs, concrete metrics, clear technology stacks.\n\n"
        "Return ONLY valid JSON format:\n"
        "{\n"
        '  "portfolio_score": 82,\n'
        '  "completeness_status": "Good",\n'
        '  "strengths": ["Well-documented work experience", "Diverse set of core backend skills"],\n'
        '  "areas_for_improvement": [\n'
        '    "Add live demo links to featured portfolio projects",\n'
        '    "Highlight specific measurable business results in your past experience",\n'
        '    "Add cloud deployment tools (e.g. AWS/Docker) to complement full-stack credentials"\n'
        '  ],\n'
        '  "actionable_recommendations": [\n'
        '    {"priority": "High", "action": "Link GitHub repositories with clean READMEs and test suites"},\n'
        '    {"priority": "Medium", "action": "Expand bio to mention preferred architecture patterns (REST, GraphQL, microservices)"}\n'
        '  ]\n'
        "}"
    )
