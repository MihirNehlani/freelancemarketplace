from ai.services.ai_client import GeminiClient
from ai.services.context_builder import format_freelancer_context
from ai.prompts.profile_prompts import build_profile_generation_prompt


def generate_fallback_profile(freelancer, target_action='bio'):
    profile = getattr(freelancer, 'freelancer_profile', None)
    skills = [s.name for s in profile.skills.all()] if profile else []
    skills_text = ", ".join(skills) if skills else "Modern Software Engineering"
    title = profile.title if profile and profile.title else "Full-Stack Software Developer"

    bio = (
        f"Experienced software professional specializing in {skills_text}. "
        f"Dedicated to building scalable, robust web architectures and delivering verified milestones with clean code standards. "
        f"Strong focus on responsive design, secure APIs, and client satisfaction."
    )

    return {
        "headline": f"{title} | {', '.join(skills[:3]) if skills else 'Full-Stack Developer'}",
        "bio": bio,
        "skills_summary": f"Core Competencies: {skills_text}",
        "tips": [
            "Add detailed descriptions to your work experience items.",
            "Link GitHub and live portfolio demo projects to boost client trust."
        ]
    }


class ProfileGeneratorService:
    @staticmethod
    def generate_profile_content(freelancer, target_action='bio'):
        freelancer_ctx = format_freelancer_context(freelancer)
        prompt = build_profile_generation_prompt(freelancer_ctx, target_action=target_action)

        result = GeminiClient.generate_json(
            prompt=prompt,
            temperature=0.35,
            user=freelancer,
            feature='profile_generation'
        )

        if not result or not isinstance(result, dict) or not result.get('bio'):
            result = generate_fallback_profile(freelancer, target_action=target_action)

        return result
