from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import (
    User,
    Skill,
    ClientProfile,
    ClientPaymentMethod,
    FreelancerProfile,
    FreelancerLanguage,
    WorkExperience,
    Education,
    PayoutMethod,
)


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    list_display = (
        "username",
        "email",
        "first_name",
        "last_name",
        "role",
        "email_verified",
        "is_staff",
    )
    list_filter = ("role", "email_verified", "is_staff", "is_active")
    search_fields = ("username", "email", "first_name", "last_name", "phone_number")

    fieldsets = UserAdmin.fieldsets + (
        (
            "Additional Profile Info",
            {
                "fields": (
                    "role",
                    "phone_number",
                    "profile_picture",
                    "email_verified",
                    "two_factor_enabled",
                )
            },
        ),
    )

    add_fieldsets = UserAdmin.add_fieldsets + (
        (
            None,
            {
                "fields": (
                    "role",
                    "phone_number",
                    "profile_picture",
                )
            },
        ),
    )


@admin.register(Skill)
class SkillAdmin(admin.ModelAdmin):
    list_display = ("name",)
    search_fields = ("name",)


class ClientPaymentMethodInline(admin.TabularInline):
    model = ClientPaymentMethod
    extra = 0


@admin.register(ClientProfile)
class ClientProfileAdmin(admin.ModelAdmin):
    list_display = (
        "user",
        "company_name",
        "job_title",
        "industry",
        "location",
        "rating",
        "total_spent",
        "onboarding_completed",
        "created_at",
    )
    list_filter = ("onboarding_completed", "industry", "company_type")
    search_fields = ("user__username", "user__email", "company_name", "location", "job_title")
    filter_horizontal = ("preferred_skills",)
    inlines = [ClientPaymentMethodInline]


class FreelancerLanguageInline(admin.TabularInline):
    model = FreelancerLanguage
    extra = 1


class WorkExperienceInline(admin.TabularInline):
    model = WorkExperience
    extra = 1


class EducationInline(admin.TabularInline):
    model = Education
    extra = 1


@admin.register(FreelancerProfile)
class FreelancerProfileAdmin(admin.ModelAdmin):
    list_display = (
        "user",
        "title",
        "hourly_rate",
        "currency",
        "experience_level",
        "rating",
        "total_earnings",
        "verification_status",
        "payout_status",
        "onboarding_completed",
    )
    list_filter = (
        "verification_status",
        "payout_status",
        "onboarding_completed",
        "experience_level",
    )
    search_fields = ("user__username", "user__email", "title", "skills__name", "country", "city")
    filter_horizontal = ("skills",)
    inlines = [FreelancerLanguageInline, WorkExperienceInline, EducationInline]


@admin.register(ClientPaymentMethod)
class ClientPaymentMethodAdmin(admin.ModelAdmin):
    list_display = ("client_profile", "provider", "card_brand", "last_four", "status", "created_at")
    list_filter = ("provider", "status")
    search_fields = ("client_profile__user__username", "last_four")


@admin.register(PayoutMethod)
class PayoutMethodAdmin(admin.ModelAdmin):
    list_display = ("user", "payout_type", "country", "currency", "status", "created_at")
    list_filter = ("payout_type", "status", "currency")
    search_fields = ("user__username", "bank_name", "paypal_email", "account_holder_name")
    readonly_fields = ("masked_account_number", "encrypted_details")
