def format_freelancer_context(user):
    """
    Builds a factual string summary of the authenticated freelancer's database record.
    Never invents details.
    """
    profile = getattr(user, 'freelancer_profile', None)
    if not profile:
        return f"User: @{user.username} (Freelancer with basic account)"

    skills = [s.name for s in profile.skills.all()]
    skills_str = ", ".join(skills) if skills else "None listed yet"

    languages = [f"{l.language_name} ({l.proficiency})" for l in profile.languages.all()]
    languages_str = ", ".join(languages) if languages else "None listed"

    experiences = []
    for exp in profile.experiences.all():
        period = f"{exp.start_date} to {'Present' if exp.currently_working else exp.end_date}"
        experiences.append(f"- {exp.title} at {exp.company} ({period}): {exp.description}")
    exp_str = "\n".join(experiences) if experiences else "No past work experience recorded."

    educations = []
    for edu in profile.educations.all():
        educations.append(f"- {edu.degree} in {edu.field_of_study} from {edu.institution} ({edu.start_year}-{edu.end_year or 'Ongoing'})")
    edu_str = "\n".join(educations) if educations else "No education history recorded."

    # Past proposals / projects on platform
    proposals_count = user.proposals.count()
    accepted_count = user.proposals.filter(status='accepted').count()

    context = (
        f"Username: @{user.username}\n"
        f"Full Name: {user.first_name} {user.last_name}\n"
        f"Professional Title: {profile.title or 'Freelancer'}\n"
        f"Bio Summary: {profile.bio or 'Not provided'}\n"
        f"Hourly Rate: ₹{profile.hourly_rate or 0}/hr (INR)\n"
        f"Experience Level: {profile.get_experience_level_display()} ({profile.get_years_of_experience_display() if profile.years_of_experience else 'N/A'})\n"
        f"Location: {profile.city or ''}, {profile.country or ''}\n"
        f"Skills: {skills_str}\n"
        f"Languages: {languages_str}\n"
        f"Work Experience History:\n{exp_str}\n"
        f"Education History:\n{edu_str}\n"
        f"Links: Portfolio: {profile.portfolio_website or 'N/A'}, GitHub: {profile.github_profile or 'N/A'}, LinkedIn: {profile.linkedin_profile or 'N/A'}\n"
        f"Platform Activity: {proposals_count} submitted proposals, {accepted_count} awarded contracts."
    )
    return context


def format_project_context(project):
    """
    Builds a factual string summary of a project.
    """
    milestones = [f"- {m.title}: ₹{m.amount}" for m in project.milestones.all()]
    milestones_str = "\n".join(milestones) if milestones else "Single-phase fixed price contract."

    context = (
        f"Project ID: #{project.id}\n"
        f"Title: {project.title}\n"
        f"Category: {project.category}\n"
        f"Client: @{project.client.username}\n"
        f"Budget: ₹{project.budget} INR ({project.payment_model})\n"
        f"Duration: {project.duration}\n"
        f"Required Skills: {project.skills_required or 'General'}\n"
        f"Description:\n{project.description}\n"
        f"Milestones:\n{milestones_str}"
    )
    return context