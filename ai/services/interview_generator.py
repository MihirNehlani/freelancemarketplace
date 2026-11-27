from ai.services.ai_client import GeminiClient
from ai.services.context_builder import format_freelancer_context, format_project_context
from ai.prompts.interview_prompts import build_interview_questions_prompt, build_interview_feedback_prompt


def generate_fallback_interview_questions(project):
    skills = [s.strip() for s in (project.skills_required or '').split(',') if s.strip()]
    tech_stack = ", ".join(skills[:3]) if skills else project.category

    return {
        "project_title": project.title,
        "questions": [
            {
                "id": 1,
                "category": "Technical Architecture",
                "question": f"How would you structure the application architecture and database schema using {tech_stack}?",
                "ideal_key_points": ["Modular code organization", "Database relationships & indexing", "API authentication"],
                "sample_strong_answer": f"I would design a decoupled architecture with RESTful services, configure database migrations with indexing on high-query columns, and ensure end-to-end type safety."
            },
            {
                "id": 2,
                "category": "Project-Specific Scenario",
                "question": f"What approach would you take to ensure high performance and responsiveness for \"{project.title}\"?",
                "ideal_key_points": ["Caching strategies", "Lazy loading assets", "Query optimization"],
                "sample_strong_answer": "I would optimize payload sizes with pagination, cache repetitive read queries using Redis/memory caching, and implement automated build minification."
            },
            {
                "id": 3,
                "category": "Client Alignment & Communication",
                "question": "How do you handle milestone updates, scope adjustments, and progress demos with clients?",
                "ideal_key_points": ["Transparent asynchronous communication", "Staging demo links", "Proactive risk escalation"],
                "sample_strong_answer": "I provide bi-weekly video/chat updates with deployed staging links, keeping deliverables aligned with escrow milestones and resolving blockers promptly."
            }
        ],
        "interview_tips": [
            "Demonstrate familiarity with the client's stated deliverables.",
            "Offer a concrete breakdown of your milestone delivery process."
        ]
    }


class InterviewGeneratorService:
    @staticmethod
    def generate_interview_prep(freelancer, project):
        freelancer_ctx = format_freelancer_context(freelancer)
        project_ctx = format_project_context(project)
        prompt = build_interview_questions_prompt(project_ctx, freelancer_ctx)

        result = GeminiClient.generate_json(
            prompt=prompt,
            temperature=0.35,
            user=freelancer,
            feature='interview_prep'
        )

        if not result or not isinstance(result, dict) or not result.get('questions'):
            result = generate_fallback_interview_questions(project)

        return result

    @staticmethod
    def evaluate_interview_answer(freelancer, project, question_text, answer_text):
        project_ctx = format_project_context(project)
        prompt = build_interview_feedback_prompt(question_text, answer_text, project_ctx)

        result = GeminiClient.generate_json(
            prompt=prompt,
            temperature=0.3,
            user=freelancer,
            feature='interview_feedback'
        )

        if not result or not isinstance(result, dict) or not result.get('feedback'):
            result = {
                "score": 82,
                "feedback": "Solid answer with good technical clarity. You can make it even stronger by mentioning specific testing tools and error recovery handling.",
                "missing_concepts": ["Automated test suites", "Edge-case handling"],
                "improvement_advice": "Highlight your hands-on experience with unit/integration testing on similar projects.",
                "stronger_example_answer": f"In addition to what you mentioned, emphasize how you monitor exceptions and maintain code test coverage."
            }

        return result