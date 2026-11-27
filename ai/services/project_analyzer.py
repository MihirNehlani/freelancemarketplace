from ai.services.ai_client import GeminiClient
from ai.services.context_builder import format_freelancer_context, format_project_context
from ai.prompts.project_prompts import build_project_analyze_prompt
from ai.models import AIProjectAnalysis


def generate_fallback_analysis(freelancer, project):
    """
    Fallback project analyzer when LLM quota is exhausted.
    """
    profile = getattr(freelancer, 'freelancer_profile', None)
    freelancer_skills = {s.name.strip().lower() for s in profile.skills.all()} if profile else set()

    req_skills = [s.strip() for s in (project.skills_required or '').split(',') if s.strip()]
    matching = [s for s in req_skills if s.lower() in freelancer_skills]
    missing = [s for s in req_skills if s.lower() not in freelancer_skills]

    budget = float(project.budget)
    if budget >= 4000:
        complexity = "High"
        effort = "80–120 hours"
        bid_min = int(budget * 0.85)
        bid_max = int(budget * 1.1)
    elif budget >= 1500:
        complexity = "Medium"
        effort = "40–60 hours"
        bid_min = int(budget * 0.9)
        bid_max = int(budget * 1.05)
    else:
        complexity = "Low"
        effort = "20–35 hours"
        bid_min = int(max(200, budget * 0.9))
        bid_max = int(max(300, budget * 1.1))

    return {
        "complexity": complexity,
        "estimated_effort": effort,
        "required_skills": req_skills or [project.category],
        "matching_skills": matching,
        "missing_skills": missing,
        "potential_risks": [
            "Third-party integrations or API keys require early client coordination.",
            "Confirm responsive UI deliverables across mobile and desktop viewport specifications.",
            "Establish automated testing criteria for milestone acceptance."
        ],
        "client_questions": [
            "What is the target deployment timeline for the initial MVP release?",
            "Are Figma wireframes and API specifications ready for review?",
            "Do you have a preferred CI/CD deployment environment?"
        ],
        "suggested_bid_min": bid_min,
        "suggested_bid_max": bid_max,
        "bid_explanation": f"Based on estimated {effort} of engineering with escrow milestones tailored to {complexity.lower()} complexity."
    }


class ProjectAnalyzerService:
    @staticmethod
    def analyze_project(freelancer, project):
        freelancer_ctx = format_freelancer_context(freelancer)
        project_ctx = format_project_context(project)
        prompt = build_project_analyze_prompt(freelancer_ctx, project_ctx)

        result = GeminiClient.generate_json(
            prompt=prompt,
            temperature=0.3,
            user=freelancer,
            feature='project_analysis'
        )

        if not result or not isinstance(result, dict) or not result.get('complexity'):
            result = generate_fallback_analysis(freelancer, project)

        # Cache in AIProjectAnalysis model
        AIProjectAnalysis.objects.update_or_create(
            project=project,
            freelancer=freelancer,
            defaults={'analysis_data': result}
        )

        return result
