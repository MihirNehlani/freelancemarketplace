from ai.services.ai_client import GeminiClient
from ai.services.context_builder import format_freelancer_context, format_project_context
from ai.prompts.matching_prompts import build_project_match_prompt


def calculate_rule_based_match(freelancer, project):
    """
    Deterministic rule-based fallback matcher that analyzes skill overlap and profile match.
    """
    profile = getattr(freelancer, 'freelancer_profile', None)
    freelancer_skills = set()
    if profile:
        freelancer_skills = {s.name.strip().lower() for s in profile.skills.all()}

    project_skills = [s.strip() for s in (project.skills_required or '').split(',') if s.strip()]
    if not project_skills:
        # Fallback to category or description keywords
        project_skills = [project.category]

    matched_skills = []
    missing_skills = []

    for req_skill in project_skills:
        req_lower = req_skill.lower()
        if any(req_lower in f_skill or f_skill in req_lower for f_skill in freelancer_skills):
            matched_skills.append(req_skill)
        else:
            missing_skills.append(req_skill)

    total_req = len(project_skills)
    matched_count = len(matched_skills)

    if total_req > 0:
        base_pct = int((matched_count / total_req) * 80)
    else:
        base_pct = 60

    # Boost based on experience level
    if profile:
        if profile.experience_level == 'expert':
            base_pct += 15
        elif profile.experience_level == 'intermediate':
            base_pct += 10
        else:
            base_pct += 5

    # Check category affinity
    if profile and profile.title and any(k in profile.title.lower() for k in project.category.lower().split()):
        base_pct += 5

    match_percentage = min(98, max(25, base_pct))

    if matched_skills:
        reason = f"High compatibility: {', '.join(matched_skills[:3])} match your listed profile skills."
    else:
        reason = f"Project requires {', '.join(project_skills[:2])}. You can expand your skillset to bid competitively."

    return {
        "match_percentage": match_percentage,
        "matched_skills": matched_skills,
        "missing_skills": missing_skills,
        "reason": reason
    }


class ProjectMatchingService:
    @staticmethod
    def match_project(freelancer, project):
        """
        Calculates match score between freelancer and a project.
        """
        freelancer_ctx = format_freelancer_context(freelancer)
        project_ctx = format_project_context(project)
        prompt = build_project_match_prompt(freelancer_ctx, project_ctx)

        result = GeminiClient.generate_json(
            prompt=prompt,
            temperature=0.2,
            user=freelancer,
            feature='project_matching'
        )

        if result and isinstance(result, dict) and 'match_percentage' in result:
            return result

        # Fallback to deterministic matcher
        return calculate_rule_based_match(freelancer, project)

    @staticmethod
    def match_projects_batch(freelancer, projects):
        """
        Batch match multiple projects efficiently.
        """
        results = {}
        for p in projects:
            # We can use the fast rule-based matcher for batch feed to keep latency instant
            match_data = calculate_rule_based_match(freelancer, p)
            match_data['project_id'] = p.id
            results[p.id] = match_data
        return results
