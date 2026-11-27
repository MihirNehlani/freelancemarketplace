from ai.services.ai_client import GeminiClient
from ai.services.context_builder import format_freelancer_context
from ai.prompts.portfolio_prompts import build_portfolio_analysis_prompt


def generate_fallback_portfolio_audit(freelancer):
    profile = getattr(freelancer, 'freelancer_profile', None)
    score = 70
    strengths = []
    improvements = []
    actions = []

    if profile:
        if profile.bio and len(profile.bio) > 120:
            score += 10
            strengths.append("Detailed developer summary provided")
        else:
            improvements.append("Expand your bio with core technical specializations and past project impact.")
            actions.append({"priority": "High", "action": "Write a 2-3 paragraph overview of your technical stack."})

        if profile.skills.count() >= 4:
            score += 10
            strengths.append(f"Strong skill tags ({profile.skills.count()} skills listed)")
        else:
            improvements.append("Add at least 5 relevant technical skills to increase search visibility.")
            actions.append({"priority": "High", "action": "Add key frameworks and libraries to your skills list."})

        if profile.portfolio_website or profile.github_profile:
            score += 10
            strengths.append("External portfolio/code repository link connected")
        else:
            improvements.append("Add your GitHub profile or live portfolio website URL.")
            actions.append({"priority": "High", "action": "Link GitHub or live portfolio project demos."})

        if profile.experiences.exists():
            score += 10
            strengths.append("Verified work experience history included")
        else:
            improvements.append("Add recent work experiences with clear descriptions of your responsibilities.")
            actions.append({"priority": "Medium", "action": "List past projects or client contracts with key outcomes."})

    score = min(100, score)
    completeness_status = "Excellent" if score >= 90 else ("Good" if score >= 75 else "Needs Attention")

    return {
        "portfolio_score": score,
        "completeness_status": completeness_status,
        "strengths": strengths or ["Basic account configured"],
        "areas_for_improvement": improvements or ["Keep your profile updated with newly mastered frameworks."],
        "actionable_recommendations": actions or [{"priority": "Low", "action": "Periodically refresh portfolio demo links."}]
    }


class PortfolioAnalyzerService:
    @staticmethod
    def analyze_portfolio(freelancer):
        freelancer_ctx = format_freelancer_context(freelancer)
        prompt = build_portfolio_analysis_prompt(freelancer_ctx)

        result = GeminiClient.generate_json(
            prompt=prompt,
            temperature=0.3,
            user=freelancer,
            feature='portfolio_analysis'
        )

        if not result or not isinstance(result, dict) or not result.get('portfolio_score'):
            result = generate_fallback_portfolio_audit(freelancer)

        return result