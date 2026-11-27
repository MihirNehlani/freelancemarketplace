from ai.services.ai_client import GeminiClient
from ai.services.context_builder import format_freelancer_context, format_project_context
from ai.prompts.proposal_prompts import build_proposal_generation_prompt, build_proposal_improvement_prompt
from ai.models import AIProposalGeneration


def generate_fallback_proposal(freelancer, project, custom_instructions=''):
    profile = getattr(freelancer, 'freelancer_profile', None)
    name = freelancer.first_name or freelancer.username
    skills = [s.name for s in profile.skills.all()] if profile else []
    skills_text = ", ".join(skills[:4]) if skills else "modern web architectures"

    pitch = (
        f"Hi {project.client.first_name or project.client.username},\n\n"
        f"I reviewed your project \"{project.title}\" and I would love to assist you with delivering this solution. "
        f"With hands-on experience in {skills_text}, I specialize in building reliable, well-tested systems that match client requirements precisely.\n\n"
        f"### My Proposed Approach:\n"
        f"1. **Architecture & Scope Review**: Solidify technical specifications, database models, and wireframes.\n"
        f"2. **Iterative Milestone Delivery**: Implement core features with clean, maintainable code and regular demos.\n"
        f"3. **Testing, QA & Handoff**: Comprehensive verification, deployment setup, and code walkthrough.\n\n"
        f"I am available to start immediately and look forward to discussing the milestones with you.\n\n"
        f"Best regards,\n{name}"
    )

    budget = float(project.budget)
    return {
        "pitch": pitch,
        "suggested_bid": int(budget * 0.95) if budget > 0 else 1500,
        "suggested_timeline": project.duration or "2 to 4 weeks",
        "key_strengths_highlighted": skills[:3] if skills else ["Full-stack engineering"],
        "milestone_recommendations": [
            {"title": "Phase 1: Architecture & Data Modeling", "amount": int(budget * 0.35) if budget else 500},
            {"title": "Phase 2: Core Development & Integration", "amount": int(budget * 0.40) if budget else 600},
            {"title": "Phase 3: QA Testing & Final Deployment", "amount": int(budget * 0.25) if budget else 400}
        ]
    }


def generate_fallback_improved_pitch(existing_pitch, mode='improve'):
    clean_pitch = (existing_pitch or '').strip()
    if not clean_pitch:
        return ""

    if mode == 'shorten':
        paragraphs = [p.strip() for p in clean_pitch.split('\n\n') if p.strip()]
        if len(paragraphs) > 2:
            # Keep greeting/overview and closing
            return f"{paragraphs[0]}\n\n{paragraphs[1]}\n\nLooking forward to delivering exceptional results."
        lines = [l.strip() for l in clean_pitch.split('\n') if l.strip()]
        if len(lines) > 4:
            return "\n\n".join(lines[:4])
        return clean_pitch

    elif mode == 'professional':
        # Polish intro and outro for enterprise tone
        if not clean_pitch.lower().startswith(('hi', 'hello', 'dear')):
            clean_pitch = f"Dear Client,\n\n{clean_pitch}"
        if not ('regards' in clean_pitch.lower() or 'sincerely' in clean_pitch.lower()):
            clean_pitch = f"{clean_pitch}\n\nSincerely,\nLead Engineer"
        return clean_pitch

    else:  # improve
        return clean_pitch


class ProposalGeneratorService:
    @staticmethod
    def generate_proposal(freelancer, project, custom_instructions=''):
        freelancer_ctx = format_freelancer_context(freelancer)
        project_ctx = format_project_context(project)
        prompt = build_proposal_generation_prompt(freelancer_ctx, project_ctx, custom_instructions)

        result = GeminiClient.generate_json(
            prompt=prompt,
            temperature=0.4,
            user=freelancer,
            feature='proposal_generation'
        )

        if not result or not isinstance(result, dict) or not result.get('pitch'):
            result = generate_fallback_proposal(freelancer, project, custom_instructions)

        # Log generated proposal
        try:
            AIProposalGeneration.objects.create(
                project=project,
                freelancer=freelancer,
                action_type='generate',
                generated_content=result.get('pitch', '')
            )
        except Exception:
            pass

        return result

    @staticmethod
    def improve_proposal(freelancer, project, existing_pitch, mode='improve'):
        freelancer_ctx = format_freelancer_context(freelancer) if freelancer else "Freelancer profile."
        project_ctx = format_project_context(project) if project else "Project brief and deliverables."
        prompt = build_proposal_improvement_prompt(existing_pitch, freelancer_ctx, project_ctx, mode=mode)

        result = GeminiClient.generate_json(
            prompt=prompt,
            temperature=0.3,
            user=freelancer,
            feature=f'proposal_{mode}'
        )

        if not result or not isinstance(result, dict) or not result.get('improved_pitch'):
            improved = generate_fallback_improved_pitch(existing_pitch, mode=mode)
            result = {
                "improved_pitch": improved,
                "grammar_corrections": ["Review punctuation and paragraph structure."],
                "clarity_improvements": "Ensure milestone deliverables are emphasized clearly.",
                "suggestions": ["Add specific mention of automated test coverage."]
            }

        # Log improved proposal
        try:
            AIProposalGeneration.objects.create(
                project=project,
                freelancer=freelancer,
                action_type=mode,
                generated_content=result.get('improved_pitch', '')
            )
        except Exception:
            pass

        return result
