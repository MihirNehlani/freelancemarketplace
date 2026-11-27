from projects.models import Project
from proposals.models import Proposal


class DashboardInsightsService:
    @staticmethod
    def get_freelancer_insights(freelancer):
        profile = getattr(freelancer, 'freelancer_profile', None)
        freelancer_skills = [s.name for s in profile.skills.all()] if profile else []
        f_skills_lower = {s.lower() for s in freelancer_skills}

        insights = []

        # 1. Check open matching projects
        open_projects = Project.objects.filter(status='open')
        matched_projects = []
        for p in open_projects:
            req_skills = [s.strip().lower() for s in (p.skills_required or '').split(',') if s.strip()]
            if any(s in f_skills_lower for s in req_skills):
                matched_projects.append(p)

        if matched_projects:
            top_skills = ", ".join(freelancer_skills[:2]) if freelancer_skills else "your profile"
            insights.append({
                "type": "opportunity",
                "icon": "bi-lightning-charge-fill",
                "title": f"{len(matched_projects)} New Matching Gigs",
                "message": f"Found {len(matched_projects)} active projects looking for {top_skills} skills.",
                "action_label": "Browse Gigs",
                "action_tab": "browse-jobs"
            })

        # 2. Profile completion audit
        if profile:
            if not profile.portfolio_website and not profile.github_profile:
                insights.append({
                    "type": "profile",
                    "icon": "bi-link-45deg",
                    "title": "Add Portfolio Link",
                    "message": "Linking a GitHub or portfolio website increases client proposal acceptance by 35%.",
                    "action_label": "Update Settings",
                    "action_tab": "settings"
                })
            elif not profile.bio or len(profile.bio) < 100:
                insights.append({
                    "type": "profile",
                    "icon": "bi-pencil-square",
                    "title": "Enhance Bio Summary",
                    "message": "Use Apex AI to generate a high-impact developer bio from your experience.",
                    "action_label": "Enhance Bio",
                    "action_tab": "settings"
                })

        # 3. Proposal status update
        pending_proposals = Proposal.objects.filter(freelancer=freelancer, status='pending')
        if pending_proposals.exists():
            insights.append({
                "type": "status",
                "icon": "bi-clock-history",
                "title": f"{pending_proposals.count()} Active Proposals Under Review",
                "message": "Clients are actively reviewing your submitted pitches and milestone estimates.",
                "action_label": "View Proposals",
                "action_tab": "my-proposals"
            })

        # 4. Skill recommendation insight
        if len(freelancer_skills) < 4:
            insights.append({
                "type": "skill",
                "icon": "bi-award-fill",
                "title": "Add More Skill Tags",
                "message": "Adding 4+ skills helps our AI Matchmaking Engine recommend higher-paying contracts.",
                "action_label": "Add Skills",
                "action_tab": "settings"
            })
        else:
            insights.append({
                "type": "skill",
                "icon": "bi-cpu-fill",
                "title": "AI Skill Gap Analysis Ready",
                "message": "Explore emerging marketplace tech stacks and your step-by-step learning roadmap.",
                "action_label": "Analyze Skills",
                "action_tab": "settings"
            })

        return insights[:4]