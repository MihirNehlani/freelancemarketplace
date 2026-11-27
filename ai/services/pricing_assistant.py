from ai.services.ai_client import GeminiClient
from ai.services.context_builder import format_freelancer_context, format_project_context
from ai.prompts.pricing_prompts import build_pricing_prompt


def generate_fallback_pricing(freelancer, project):
    profile = getattr(freelancer, 'freelancer_profile', None)
    hourly_rate = float(profile.hourly_rate) if profile and profile.hourly_rate else 45.0
    budget = float(project.budget)

    if budget >= 4000:
        est_hours_min = 70
        est_hours_max = 90
        suggested_bid = int(budget * 0.95)
    elif budget >= 1500:
        est_hours_min = 35
        est_hours_max = 50
        suggested_bid = int(budget * 0.95)
    else:
        est_hours_min = 15
        est_hours_max = 25
        suggested_bid = int(max(200, budget * 0.95))

    bid_min = int(suggested_bid * 0.9)
    bid_max = int(suggested_bid * 1.1)

    return {
        "estimated_hours_min": est_hours_min,
        "estimated_hours_max": est_hours_max,
        "suggested_bid_min": bid_min,
        "suggested_bid_max": bid_max,
        "recommended_bid": suggested_bid,
        "suggested_timeline": project.duration or "2 to 4 weeks",
        "milestones": [
            {"title": "Phase 1: Architecture & Setup", "suggested_amount": int(suggested_bid * 0.35), "estimated_days": 5},
            {"title": "Phase 2: Core Development & Integration", "suggested_amount": int(suggested_bid * 0.40), "estimated_days": 10},
            {"title": "Phase 3: QA Testing & Final Deployment", "suggested_amount": int(suggested_bid * 0.25), "estimated_days": 5}
        ],
        "pricing_explanation": f"Estimated ~{(est_hours_min+est_hours_max)//2} hours of development with milestone escrow schedule."
    }


class PricingAssistantService:
    @staticmethod
    def get_pricing_estimate(freelancer, project):
        freelancer_ctx = format_freelancer_context(freelancer)
        project_ctx = format_project_context(project)
        prompt = build_pricing_prompt(project_ctx, freelancer_ctx)

        result = GeminiClient.generate_json(
            prompt=prompt,
            temperature=0.3,
            user=freelancer,
            feature='pricing_estimation'
        )

        if not result or not isinstance(result, dict) or not result.get('recommended_bid'):
            result = generate_fallback_pricing(freelancer, project)

        return result