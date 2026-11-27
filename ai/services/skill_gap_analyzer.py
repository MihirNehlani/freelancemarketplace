from collections import Counter
from ai.services.ai_client import GeminiClient
from ai.prompts.skillgap_prompts import build_skill_gap_prompt
from projects.models import Project


class SkillGapAnalyzerService:
    @staticmethod
    def analyze_skill_gap(freelancer):
        profile = getattr(freelancer, 'freelancer_profile', None)
        freelancer_skills = [s.name for s in profile.skills.all()] if profile else []

        # Aggregate skills required across open projects
        open_projects = Project.objects.filter(status='open')
        all_req_skills = []
        recent_titles = []

        for p in open_projects[:25]:
            recent_titles.append(p.title)
            if p.skills_required:
                all_req_skills.extend([s.strip() for s in p.skills_required.split(',') if s.strip()])

        skill_counts = Counter(all_req_skills)
        top_demanded_skills = [skill for skill, count in skill_counts.most_common(12)]

        if not top_demanded_skills:
            top_demanded_skills = ["React", "Django", "PostgreSQL", "Node.js", "Docker", "AWS", "Python", "TypeScript"]

        freelancer_skills_str = ", ".join(freelancer_skills) if freelancer_skills else "No skills listed yet"
        top_demanded_str = ", ".join(top_demanded_skills)
        recent_titles_str = "\n".join([f"- {t}" for t in recent_titles[:8]])

        prompt = build_skill_gap_prompt(freelancer_skills_str, top_demanded_str, recent_titles_str)

        result = GeminiClient.generate_json(
            prompt=prompt,
            temperature=0.3,
            user=freelancer,
            feature='skill_gap_analysis'
        )

        if not result or not isinstance(result, dict) or not result.get('learning_roadmap'):
            # Fallback deterministic gap analysis
            f_skills_lower = {s.lower() for s in freelancer_skills}
            strong = [s for s in top_demanded_skills if s.lower() in f_skills_lower]
            missing = [s for s in top_demanded_skills if s.lower() not in f_skills_lower][:4]
            developing = [s for s in freelancer_skills if s not in strong][:3]

            roadmap = []
            for idx, skill in enumerate(missing[:3], start=1):
                roadmap.append({
                    "step": idx,
                    "skill": skill,
                    "action": f"Master core fundamentals and build a mini-project with {skill} to showcase in your portfolio.",
                    "estimated_days": f"{idx * 4}-{idx * 6} days"
                })

            result = {
                "strong_skills": strong or freelancer_skills,
                "developing_skills": developing,
                "missing_skills": missing,
                "market_demand_summary": f"High demand detected for {', '.join(top_demanded_skills[:4])} across active gigs.",
                "learning_roadmap": roadmap
            }

        return result
