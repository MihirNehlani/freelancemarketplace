from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.forms import AuthenticationForm
from django.views.decorators.csrf import csrf_protect, ensure_csrf_cookie
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
import json
import base64
from datetime import datetime

from .models import (
    User,
    FreelancerProfile,
    ClientProfile,
    ClientPaymentMethod,
    Skill,
    FreelancerLanguage,
    WorkExperience,
    Education,
    PayoutMethod,
)
from .forms import UserRegistrationForm


def get_user_redirect_url(user):
    """
    Determine where to send the user based on role and onboarding completion.
    """
    if not user or not user.is_authenticated:
        return 'login'

    if user.is_superuser and not user.role:
        return 'admin:index'
        
    role = getattr(user, 'role', '')
    if role == 'client':
        profile, _ = ClientProfile.objects.get_or_create(user=user)
        if not profile.onboarding_completed:
            return 'client_onboarding'
        return 'client_dashboard'
        
    elif role == 'freelancer':
        profile, _ = FreelancerProfile.objects.get_or_create(user=user)
        if not profile.onboarding_completed:
            return 'freelancer_onboarding'
        return 'freelancer_dashboard'

    # If role is unset, auto-detect or default to freelancer
    if ClientProfile.objects.filter(user=user).exists():
        user.role = 'client'
        user.save(update_fields=['role'])
        profile = user.client_profile
        if not profile.onboarding_completed:
            return 'client_onboarding'
        return 'client_dashboard'
    else:
        user.role = 'freelancer'
        user.save(update_fields=['role'])
        profile, _ = FreelancerProfile.objects.get_or_create(user=user)
        if not profile.onboarding_completed:
            return 'freelancer_onboarding'
        return 'freelancer_dashboard'


@ensure_csrf_cookie
@csrf_protect
def register(request):
    """
    Register a new Client or Freelancer.
    """
    if request.user.is_authenticated:
        return redirect(get_user_redirect_url(request.user))

    if request.method == "POST":
        form = UserRegistrationForm(request.POST)

        if form.is_valid():
            user = form.save()
            login(request, user, backend='django.contrib.auth.backends.ModelBackend')

            messages.success(
                request,
                "Registration successful! Let's get your profile set up."
            )

            return redirect(get_user_redirect_url(user))

        else:
            messages.error(
                request,
                "Please correct the errors below."
            )

    else:
        form = UserRegistrationForm()

    context = {
        "form": form
    }

    return render(request, "accounts/register.html", context)


@ensure_csrf_cookie
@csrf_protect
def login_view(request):
    """
    Log in an existing user with username OR email.
    """
    if request.user.is_authenticated:
        return redirect(get_user_redirect_url(request.user))

    redirect_to = request.POST.get('next') or request.GET.get('next')

    if request.method == "POST":
        login_input = request.POST.get('username', '').strip()
        password = request.POST.get('password', '').strip()

        user = None

        # 1. Try direct authenticate with login_input as username
        user = authenticate(request, username=login_input, password=password)

        # 2. If not found, check if login_input is an email (case-insensitive)
        if user is None and login_input:
            matched_user = User.objects.filter(email__iexact=login_input).first()
            if matched_user:
                user = authenticate(request, username=matched_user.username, password=password)

        # 3. If still not found, check if login_input is case-insensitive username
        if user is None and login_input:
            matched_user = User.objects.filter(username__iexact=login_input).first()
            if matched_user:
                user = authenticate(request, username=matched_user.username, password=password)

        if user is not None:
            if not user.is_active:
                messages.error(request, "This account has been disabled.")
                return render(request, "accounts/login.html", {"next": redirect_to})

            login(request, user, backend='django.contrib.auth.backends.ModelBackend')
            messages.success(request, f"Welcome back, {user.first_name or user.username}!")
            if redirect_to:
                return redirect(redirect_to)
            return redirect(get_user_redirect_url(user))
        else:
            messages.error(request, "Invalid username/email or password.")
            form = AuthenticationForm(request, data=request.POST)
    else:
        form = AuthenticationForm(request)
    
    return render(request, "accounts/login.html", {"form": form, "next": redirect_to})


def logout_view(request):
    """
    Log out the current user.
    """
    logout(request)
    messages.success(request, "You have been logged out successfully.")
    return redirect('home')


def set_role_session(request):
    """
    Save the selected signup role in the session for Google OAuth auto signup.
    """
    role = request.GET.get('role', 'client')
    if role in ['client', 'freelancer']:
        request.session['social_signup_role'] = role
        return JsonResponse({'status': 'success'})
    return JsonResponse({'status': 'error', 'message': 'Invalid role'}, status=400)


def calculate_completion(profile):
    score = 0
    total_weight = 0
    
    # Profile Picture (User model)
    total_weight += 15
    if profile.user.profile_picture:
        score += 15
        
    # Title
    total_weight += 15
    if profile.title:
        score += 15
        
    # Bio
    total_weight += 15
    if profile.bio:
        score += 15
        
    # Skills
    total_weight += 15
    if profile.skills.exists():
        score += 15
        
    # Experience Level
    total_weight += 10
    if profile.experience_level:
        score += 10
        
    # Hourly Rate
    total_weight += 10
    if profile.hourly_rate:
        score += 10
        
    # Location
    total_weight += 10
    if profile.country and profile.city:
        score += 10
        
    # Languages
    total_weight += 5
    if profile.languages.exists():
        score += 5
        
    # Portfolio/Links
    total_weight += 5
    if profile.portfolio_website or profile.github_profile or profile.linkedin_profile:
        score += 5
        
    return int((score / total_weight) * 100) if total_weight > 0 else 0


DEFAULT_SKILLS = [
    "React", "Next.js", "Node.js", "Python", "Django", "PHP", "WordPress", 
    "Flutter", "UI/UX", "Figma", "Java", "C++", "MySQL", "PostgreSQL", 
    "AWS", "Docker", "TypeScript", "JavaScript", "HTML", "CSS", 
    "Tailwind CSS", "Bootstrap", "Git", "Machine Learning", "Data Science"
]


@login_required
def freelancer_onboarding(request):
    if request.user.role != 'freelancer' and not request.user.is_superuser:
        messages.error(request, "Only freelancers can access the freelancer onboarding flow.")
        return redirect('home')

    profile, created = FreelancerProfile.objects.get_or_create(user=request.user)

    if profile.onboarding_completed:
        return redirect('freelancer_dashboard')

    # Seed default skills if none exist
    if Skill.objects.count() == 0:
        for name in DEFAULT_SKILLS:
            Skill.objects.get_or_create(name=name)

    all_skills = Skill.objects.all().order_by('name')

    if request.method == 'POST':
        action = request.POST.get('action') # 'continue' or 'save_later'
        step = request.POST.get('step', profile.onboarding_step)

        if step == 'profile':
            # Profile Photo Upload
            if 'profile_photo' in request.FILES:
                photo = request.FILES['profile_photo']
                ext = photo.name.split('.')[-1].lower()
                if ext not in ['jpg', 'jpeg', 'png', 'webp']:
                    if action != 'save_later':
                        messages.error(request, "Invalid image format. Allowed: JPG, PNG, WEBP.")
                        return render_onboarding_page(request, profile, all_skills, step)
                if photo.size > 5 * 1024 * 1024:
                    if action != 'save_later':
                        messages.error(request, "Image file size exceeds the 5MB limit.")
                        return render_onboarding_page(request, profile, all_skills, step)
                
                request.user.profile_picture = photo
                request.user.save()
            elif request.POST.get('remove_photo') == 'true':
                request.user.profile_picture = None
                request.user.save()

            # Save basic profile fields
            profile.title = request.POST.get('title', '').strip()
            profile.bio = request.POST.get('bio', '').strip()
            profile.experience_level = request.POST.get('experience_level', 'intermediate')
            profile.years_of_experience = request.POST.get('years_of_experience', '')
            profile.country = request.POST.get('country', '').strip()
            profile.city = request.POST.get('city', '').strip()
            profile.timezone = request.POST.get('timezone', '').strip()
            profile.portfolio_website = request.POST.get('portfolio_website', '').strip()
            profile.github_profile = request.POST.get('github_profile', '').strip()
            profile.linkedin_profile = request.POST.get('linkedin_profile', '').strip()
            
            hourly_rate_raw = request.POST.get('hourly_rate', '')
            if hourly_rate_raw:
                try:
                    profile.hourly_rate = float(hourly_rate_raw)
                except ValueError:
                    profile.hourly_rate = None
            else:
                profile.hourly_rate = None

            # Validation for "Continue" action
            if action == 'continue':
                if not profile.title:
                    messages.error(request, "Professional Title is required.")
                    return render_onboarding_page(request, profile, all_skills, step)
                if not profile.bio or len(profile.bio) < 100:
                    messages.error(request, "Bio must be at least 100 characters.")
                    return render_onboarding_page(request, profile, all_skills, step)
                if not profile.hourly_rate or profile.hourly_rate <= 0:
                    messages.error(request, "Hourly rate must be a valid number greater than 0.")
                    return render_onboarding_page(request, profile, all_skills, step)
                if not profile.country or not profile.city:
                    messages.error(request, "Country and City are required.")
                    return render_onboarding_page(request, profile, all_skills, step)

            profile.save()

            # Save Skills
            selected_skill_ids = request.POST.getlist('skills')
            if selected_skill_ids:
                profile.skills.set(selected_skill_ids)
            elif action == 'continue':
                messages.error(request, "Please select at least one skill.")
                return render_onboarding_page(request, profile, all_skills, step)

            # Process Languages
            languages_json = request.POST.get('languages_json', '[]')
            try:
                languages_data = json.loads(languages_json)
                profile.languages.all().delete()
                for lang in languages_data:
                    FreelancerLanguage.objects.create(
                        freelancer_profile=profile,
                        language_name=lang.get('name'),
                        proficiency=lang.get('proficiency')
                    )
            except json.JSONDecodeError:
                pass

            if action == 'continue' and not profile.languages.exists():
                messages.error(request, "Please add at least one language.")
                return render_onboarding_page(request, profile, all_skills, step)

            # Process Experience
            experience_json = request.POST.get('experience_json', '[]')
            try:
                experience_data = json.loads(experience_json)
                profile.experiences.all().delete()
                for exp in experience_data:
                    start_dt = datetime.strptime(exp.get('start_date'), '%Y-%m-%d').date() if exp.get('start_date') else None
                    end_dt = datetime.strptime(exp.get('end_date'), '%Y-%m-%d').date() if exp.get('end_date') else None
                    
                    WorkExperience.objects.create(
                        freelancer_profile=profile,
                        title=exp.get('title'),
                        company=exp.get('company'),
                        start_date=start_dt,
                        end_date=end_dt,
                        currently_working=exp.get('currently_working', False),
                        description=exp.get('description', '')
                    )
            except (json.JSONDecodeError, ValueError):
                pass

            # Process Education
            education_json = request.POST.get('education_json', '[]')
            try:
                education_data = json.loads(education_json)
                profile.educations.all().delete()
                for edu in education_data:
                    Education.objects.create(
                        freelancer_profile=profile,
                        degree=edu.get('degree'),
                        institution=edu.get('institution'),
                        field_of_study=edu.get('field'),
                        start_year=int(edu.get('start_year')),
                        end_year=int(edu.get('end_year')) if edu.get('end_year') else None
                    )
            except (json.JSONDecodeError, ValueError):
                pass

            profile.profile_completion_percentage = calculate_completion(profile)
            if action == 'continue':
                profile.onboarding_step = 'verification'
                profile.save()
                return redirect('freelancer_onboarding')
            else:
                profile.save()
                messages.success(request, "Your onboarding progress has been saved.")
                return redirect('freelancer_dashboard')

        elif step == 'verification':
            if action == 'continue':
                profile.onboarding_step = 'payout'
                profile.profile_completion_percentage = calculate_completion(profile)
                profile.save()
                return redirect('freelancer_onboarding')
            else:
                messages.success(request, "Your onboarding progress has been saved.")
                return redirect('freelancer_dashboard')

        elif step == 'payout':
            if action == 'continue' or action == 'skip':
                if action == 'continue':
                    payout_type = request.POST.get('payout_type')
                    if payout_type == 'bank':
                        bank_name = request.POST.get('bank_name', '').strip()
                        account_holder_name = request.POST.get('account_holder_name', '').strip()
                        account_number = request.POST.get('account_number', '').strip()
                        confirm_account_number = request.POST.get('confirm_account_number', '').strip()
                        country = request.POST.get('payout_country', '').strip()
                        currency = request.POST.get('payout_currency', '').strip()
                        
                        if not bank_name or not account_holder_name or not account_number:
                            messages.error(request, "Please fill in all bank details.")
                            return render_onboarding_page(request, profile, all_skills, step)
                        if account_number != confirm_account_number:
                            messages.error(request, "Account numbers do not match.")
                            return render_onboarding_page(request, profile, all_skills, step)
                        
                        masked = "•••• " + account_number[-4:] if len(account_number) >= 4 else "••••"
                        
                        payout_method, pm_created = PayoutMethod.objects.get_or_create(user=request.user)
                        payout_method.payout_type = 'bank'
                        payout_method.bank_name = bank_name
                        payout_method.account_holder_name = account_holder_name
                        payout_method.masked_account_number = masked
                        payout_method.country = country
                        payout_method.currency = currency
                        payout_method.status = 'pending'
                        
                        # Store masked/mock encrypted representation
                        payout_method.encrypted_details = base64.b64encode(f"bank_name:{bank_name}|holder:{account_holder_name}|acc:{account_number}".encode()).decode()
                        payout_method.save()
                        
                        profile.payout_status = 'pending'
                        
                    elif payout_type == 'paypal':
                        paypal_email = request.POST.get('paypal_email', '').strip()
                        if not paypal_email:
                            messages.error(request, "Please enter a valid PayPal email address.")
                            return render_onboarding_page(request, profile, all_skills, step)
                        
                        payout_method, pm_created = PayoutMethod.objects.get_or_create(user=request.user)
                        payout_method.payout_type = 'paypal'
                        payout_method.paypal_email = paypal_email
                        payout_method.status = 'verified'
                        payout_method.save()
                        
                        profile.payout_status = 'verified'
                
                profile.onboarding_step = 'complete'
                profile.profile_completion_percentage = calculate_completion(profile)
                profile.save()
                return redirect('freelancer_onboarding')
            else:
                messages.success(request, "Your onboarding progress has been saved.")
                return redirect('freelancer_dashboard')

        elif step == 'complete':
            profile.onboarding_completed = True
            profile.profile_completion_percentage = calculate_completion(profile)
            profile.save()
            messages.success(request, "Welcome to ApexLancer! Your onboarding is complete.")
            return redirect('freelancer_dashboard')

    return render_onboarding_page(request, profile, all_skills, profile.onboarding_step)


def render_onboarding_page(request, profile, all_skills, step):
    languages_list = []
    for lang in profile.languages.all():
        languages_list.append({'name': lang.language_name, 'proficiency': lang.proficiency})
        
    experiences_list = []
    for exp in profile.experiences.all():
        experiences_list.append({
            'title': exp.title,
            'company': exp.company,
            'start_date': exp.start_date.strftime('%Y-%m-%d') if exp.start_date else '',
            'end_date': exp.end_date.strftime('%Y-%m-%d') if exp.end_date else '',
            'currently_working': exp.currently_working,
            'description': exp.description
        })
        
    educations_list = []
    for edu in profile.educations.all():
        educations_list.append({
            'degree': edu.degree,
            'institution': edu.institution,
            'field': edu.field_of_study,
            'start_year': edu.start_year,
            'end_year': edu.end_year or ''
        })

    payout_method = getattr(request.user, 'payout_method', None)

    context = {
        'profile': profile,
        'user': request.user,
        'all_skills': all_skills,
        'step': step,
        'languages_json_str': json.dumps(languages_list),
        'experiences_json_str': json.dumps(experiences_list),
        'educations_json_str': json.dumps(educations_list),
        'payout_method': payout_method,
    }
    return render(request, 'accounts/onboarding.html', context)


@login_required
@require_POST
def submit_identity_verification(request):
    if request.user.role != 'freelancer':
        return JsonResponse({'status': 'error', 'message': 'Access denied.'}, status=403)
    profile = get_object_or_404(FreelancerProfile, user=request.user)
    profile.verification_status = 'pending'
    profile.profile_completion_percentage = calculate_completion(profile)
    profile.save()
    return JsonResponse({'status': 'success', 'verification_status': 'pending'})


def freelancer_profile_view(request, username):
    user = get_object_or_404(User, username=username)
    if user.role != 'freelancer':
        messages.error(request, "Requested profile is not a freelancer.")
        return redirect('home')
        
    profile = get_object_or_404(FreelancerProfile, user=user)
    
    connection_status = 'none'
    connection_request = None
    if request.user.is_authenticated:
        if request.user.id == user.id:
            connection_status = 'self'
        elif request.user.role == 'client' or request.user.is_superuser:
            from chat.models import ConnectionRequest
            connection_request = ConnectionRequest.objects.filter(client=request.user, freelancer=user).first()
            if connection_request:
                connection_status = connection_request.status

    context = {
        'freelancer': user,
        'profile': profile,
        'connection_status': connection_status,
        'connection_request': connection_request,
    }
    return render(request, 'accounts/freelancer_profile.html', context)


@login_required
@require_POST
def update_freelancer_profile(request):
    if request.user.role != 'freelancer' and not request.user.is_superuser:
        return JsonResponse({'status': 'error', 'message': 'Access denied.'}, status=403)
        
    try:
        data = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({'status': 'error', 'message': 'Invalid data format.'}, status=400)
        
    profile = get_object_or_404(FreelancerProfile, user=request.user)
    
    # Update User fields
    user = request.user
    first_name = data.get('first_name', '').strip()
    last_name = data.get('last_name', '').strip()
    user.first_name = first_name
    user.last_name = last_name
    user.save()
    
    # Update Profile fields
    profile.title = data.get('title', '').strip()
    profile.bio = data.get('bio', '').strip()
    
    # Hourly rate validation
    hourly_rate_raw = data.get('hourly_rate')
    if hourly_rate_raw != '' and hourly_rate_raw is not None:
        try:
            profile.hourly_rate = float(hourly_rate_raw)
        except ValueError:
            return JsonResponse({'status': 'error', 'message': 'Hourly rate must be a valid number.'}, status=400)
    else:
        profile.hourly_rate = None
        
    profile.experience_level = data.get('experience_level', 'intermediate')
    profile.years_of_experience = data.get('years_of_experience', '')
    profile.country = data.get('country', '').strip()
    profile.city = data.get('city', '').strip()
    profile.timezone = data.get('timezone', '').strip()
    profile.portfolio_website = data.get('portfolio_website', '').strip()
    profile.github_profile = data.get('github_profile', '').strip()
    profile.linkedin_profile = data.get('linkedin_profile', '').strip()
    
    # Save skills
    skills_str = data.get('skills', '')
    skill_names = [s.strip() for s in skills_str.split(',') if s.strip()]
    skill_objects = []
    for name in skill_names:
        skill, _ = Skill.objects.get_or_create(name=name)
        skill_objects.append(skill)
    profile.skills.set(skill_objects)
    
    # Recalculate profile completion percentage
    profile.profile_completion_percentage = calculate_completion(profile)
    profile.save()
    
    return JsonResponse({'status': 'success'})


def calculate_client_completion(profile):
    score = 0
    total_weight = 0
    
    # Profile Picture (User model)
    total_weight += 15
    if profile.user.profile_picture:
        score += 15
        
    # Job Title
    total_weight += 10
    if profile.job_title:
        score += 10
        
    # Company Name
    total_weight += 10
    if profile.company_name:
        score += 10
        
    # Company Type & Size
    total_weight += 10
    if profile.company_type and profile.company_size:
        score += 10
        
    # Industry
    total_weight += 10
    if profile.industry:
        score += 10
        
    # Location (Country & City)
    total_weight += 15
    if profile.country and profile.city:
        score += 15
        
    # Bio / Description
    total_weight += 15
    if profile.bio:
        score += 15
        
    # Talent Categories / Preferences
    total_weight += 10
    if profile.talent_categories:
        score += 10
        
    # Payment Method (Optional/Extra but included in score if set)
    total_weight += 5
    if profile.payment_methods.exists():
        score += 5
        
    return int((score / total_weight) * 100) if total_weight > 0 else 0


@login_required
def client_onboarding(request):
    if request.user.role != 'client' and not request.user.is_superuser:
        messages.error(request, "Only clients can access the client onboarding flow.")
        return redirect('home')

    profile, created = ClientProfile.objects.get_or_create(user=request.user)

    if profile.onboarding_completed:
        return redirect('client_dashboard')

    all_skills = Skill.objects.all().order_by('name')

    if request.method == 'POST':
        action = request.POST.get('action') # 'continue' or 'save_later'
        step = request.POST.get('step', profile.onboarding_step)

        if step == 'profile':
            # Profile Photo Upload
            if 'profile_photo' in request.FILES:
                photo = request.FILES['profile_photo']
                ext = photo.name.split('.')[-1].lower()
                if ext not in ['jpg', 'jpeg', 'png', 'webp']:
                    if action != 'save_later':
                        messages.error(request, "Invalid image format. Allowed: JPG, PNG, WEBP.")
                        return render_client_onboarding_page(request, profile, all_skills, step)
                if photo.size > 5 * 1024 * 1024:
                    if action != 'save_later':
                        messages.error(request, "Image file size exceeds the 5MB limit.")
                        return render_client_onboarding_page(request, profile, all_skills, step)
                
                request.user.profile_picture = photo
                request.user.save()
            elif request.POST.get('remove_photo') == 'true':
                request.user.profile_picture = None
                request.user.save()

            # First and Last Name
            request.user.first_name = request.POST.get('first_name', '').strip()
            request.user.last_name = request.POST.get('last_name', '').strip()
            request.user.save()

            # Save basic profile fields
            profile.job_title = request.POST.get('job_title', '').strip()
            profile.company_name = request.POST.get('company_name', '').strip()
            profile.company_type = request.POST.get('company_type', '').strip()
            profile.industry = request.POST.get('industry', '').strip()
            profile.company_size = request.POST.get('company_size', '').strip()
            profile.company_website = request.POST.get('company_website', '').strip()
            profile.country = request.POST.get('country', '').strip()
            profile.city = request.POST.get('city', '').strip()
            profile.timezone = request.POST.get('timezone', '').strip()
            profile.bio = request.POST.get('bio', '').strip()

            # Validation for "Continue" action
            if action == 'continue':
                if not profile.job_title:
                    messages.error(request, "Your Job Title is required.")
                    return render_client_onboarding_page(request, profile, all_skills, step)
                if not profile.company_name:
                    messages.error(request, "Company or Organization name is required.")
                    return render_client_onboarding_page(request, profile, all_skills, step)
                if not profile.country or not profile.city:
                    messages.error(request, "Country and City are required.")
                    return render_client_onboarding_page(request, profile, all_skills, step)
                if not profile.bio or len(profile.bio) < 50:
                    messages.error(request, "Tell freelancers about your company (at least 50 characters).")
                    return render_client_onboarding_page(request, profile, all_skills, step)

            profile.save()

            profile.profile_completion_percentage = calculate_client_completion(profile)
            if action == 'continue':
                profile.onboarding_step = 'preferences'
                profile.save()
                return redirect('client_onboarding')
            else:
                profile.save()
                messages.success(request, "Your onboarding progress has been saved.")
                return redirect('client_dashboard')

        elif step == 'preferences':
            if action == 'continue' or action == 'skip':
                if action == 'continue':
                    # Talent Categories
                    categories = request.POST.getlist('talent_categories')
                    profile.talent_categories = ", ".join(categories)
                    
                    # Typical Project Types
                    project_types = request.POST.getlist('typical_project_type')
                    profile.typical_project_type = ", ".join(project_types)
                    
                    profile.typical_project_budget = request.POST.get('typical_project_budget', '').strip()
                    profile.hiring_frequency = request.POST.get('hiring_frequency', '').strip()
                    profile.primary_goal = request.POST.get('primary_goal', '').strip()
                    
                    # Preferred Skills
                    preferred_skills = request.POST.getlist('preferred_skills')
                    if preferred_skills:
                        profile.preferred_skills.set(preferred_skills)
                    
                    profile.save()
                    
                profile.onboarding_step = 'payment'
                profile.profile_completion_percentage = calculate_client_completion(profile)
                profile.save()
                return redirect('client_onboarding')
            else:
                messages.success(request, "Your onboarding progress has been saved.")
                return redirect('client_dashboard')

        elif step == 'payment':
            if action == 'continue' or action == 'skip':
                profile.onboarding_step = 'complete'
                profile.profile_completion_percentage = calculate_client_completion(profile)
                profile.save()
                return redirect('client_onboarding')
            else:
                messages.success(request, "Your onboarding progress has been saved.")
                return redirect('client_dashboard')

        elif step == 'complete':
            profile.onboarding_completed = True
            profile.profile_completion_percentage = calculate_client_completion(profile)
            profile.save()
            messages.success(request, "Welcome to ApexLancer! Your client profile is ready.")
            return redirect('client_dashboard')

    return render_client_onboarding_page(request, profile, all_skills, profile.onboarding_step)


def render_client_onboarding_page(request, profile, all_skills, step):
    preferred_skills_ids = list(profile.preferred_skills.values_list('id', flat=True))
    categories_list = [c.strip() for c in (profile.talent_categories or "").split(',') if c.strip()]
    project_types_list = [t.strip() for t in (profile.typical_project_type or "").split(',') if t.strip()]

    categories_choices = [
        "Web Development", "Mobile Development", "UI/UX Design", "Graphic Design",
        "WordPress Development", "Software Development", "AI & Machine Learning",
        "Data & Analytics", "DevOps & Cloud", "Digital Marketing", "SEO", "Content Writing"
    ]
    project_types_choices = [
        "One-time Project", "Long-term Project", "Ongoing Maintenance",
        "Full-time Contract", "Part-time Contract", "Consulting", "Multiple Projects"
    ]

    context = {
        'profile': profile,
        'user': request.user,
        'all_skills': all_skills,
        'step': step,
        'preferred_skills_ids': preferred_skills_ids,
        'categories_list': categories_list,
        'project_types_list': project_types_list,
        'has_payment_method': profile.payment_methods.exists(),
        'categories_choices': categories_choices,
        'project_types_choices': project_types_choices,
    }
    return render(request, 'accounts/client_onboarding.html', context)


@login_required
@require_POST
def save_client_payment_method(request):
    if request.user.role != 'client' and not request.user.is_superuser:
        return JsonResponse({'status': 'error', 'message': 'Access denied.'}, status=403)
        
    try:
        data = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({'status': 'error', 'message': 'Invalid data format.'}, status=400)
        
    profile = get_object_or_404(ClientProfile, user=request.user)
    
    provider = data.get('provider', 'card')
    card_brand = data.get('brand', 'Visa')
    last_four = data.get('last_four', '4242')
    
    # Save securely in database without sensitive details
    payment_method = ClientPaymentMethod.objects.create(
        client_profile=profile,
        provider=provider,
        provider_reference=f"ref_{datetime.now().timestamp()}",
        last_four=last_four,
        card_brand=card_brand,
        status='active'
    )
    
    # Recalculate percentage
    profile.profile_completion_percentage = calculate_client_completion(profile)
    profile.save()
    
    return JsonResponse({'status': 'success', 'last_four': last_four, 'brand': card_brand})


def client_profile_view(request, username):
    user = get_object_or_404(User, username=username)
    if user.role != 'client':
        messages.error(request, "Requested profile is not a client.")
        return redirect('home')
        
    profile = get_object_or_404(ClientProfile, user=user)
    
    # Calculate stats
    projects_posted = user.posted_projects.count()
    projects_completed = user.posted_projects.filter(status='completed').count()
    
    context = {
        'client': user,
        'profile': profile,
        'projects_posted': projects_posted,
        'projects_completed': projects_completed,
    }
    return render(request, 'accounts/client_profile.html', context)