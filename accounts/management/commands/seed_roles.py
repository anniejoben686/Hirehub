from django.core.management.base import BaseCommand
from accounts.models import Permission, Role


class Command(BaseCommand):

    help = "Create default HireHub roles and permissions"

    def handle(self, *args, **options):

        # Permission definitions:
        # codename: (display name, module)

        permissions = {
            "users.view": ("View users", "users"),
            "users.create": ("Create users", "users"),
            "users.update": ("Update users", "users"),
            "users.deactivate": ("Activate or deactivate users", "users"),

            "roles.view": ("View roles", "roles"),
            "roles.create": ("Create roles", "roles"),
            "roles.update": ("Update roles", "roles"),
            "roles.delete": ("Delete roles", "roles"),
            "roles.assign": ("Assign roles to users", "roles"),

            "companies.view": ("View companies", "companies"),
            "companies.verify": ("Verify companies", "companies"),
            "companies.suspend": ("Suspend companies", "companies"),

            "team.view": ("View company team", "team"),
            "team.invite": ("Invite team members", "team"),
            "team.remove": ("Remove team members", "team"),

            "jobs.view": ("View jobs", "jobs"),
            "jobs.create": ("Create jobs", "jobs"),
            "jobs.update": ("Update jobs", "jobs"),
            "jobs.delete": ("Delete jobs", "jobs"),
            "jobs.publish": ("Publish jobs", "jobs"),

            "applications.view": ("View applications", "applications"),
            "applications.apply": ("Apply for jobs", "applications"),
            "applications.withdraw": ("Withdraw applications", "applications"),
            "applications.manage": ("Manage applications", "applications"),
            "applications.update_status": ("Update application status", "applications"),

            "interviews.view": ("View interviews", "interviews"),
            "interviews.schedule": ("Schedule interviews", "interviews"),
            "interviews.update": ("Update interviews", "interviews"),
            "interviews.feedback": ("Submit interview feedback", "interviews"),

            "offers.view": ("View offers", "offers"),
            "offers.create": ("Create offers", "offers"),
            "offers.respond": ("Accept or decline offers", "offers"),

            "profile.view": ("View profile", "profile"),
            "profile.update": ("Update profile", "profile"),

            "saved_jobs.manage": ("Save or remove jobs", "saved_jobs"),
            "job_alerts.manage": ("Manage job alerts", "job_alerts"),

            "messages.view": ("View messages", "messages"),
            "messages.send": ("Send messages", "messages"),

            "reports.view": ("View reports", "reports"),
            "reports.manage": ("Review and manage reports", "reports"),

            "notifications.view": ("View notifications", "notifications"),
        }

        permission_objects = {}

        for codename, (name, module) in permissions.items():
            permission, created = Permission.objects.update_or_create(
                codename=codename,
                defaults={
                    "name": name,
                    "module": module,
                }
            )

            permission_objects[codename] = permission

        # Role definitions and their permissions

        role_permissions = {
            "ADMIN": list(permissions.keys()),

            "MODERATOR": [
                "users.view",
                "companies.view",
                "reports.view",
                "reports.manage",
                "jobs.view",
                "notifications.view",
            ],

            "COMPANY_ADMIN": [
                "companies.view",
                "team.view",
                "team.invite",
                "team.remove",
                "jobs.view",
                "jobs.create",
                "jobs.update",
                "jobs.delete",
                "jobs.publish",
                "applications.view",
                "applications.manage",
                "applications.update_status",
                "interviews.view",
                "interviews.schedule",
                "interviews.update",
                "offers.view",
                "offers.create",
                "messages.view",
                "messages.send",
                "notifications.view",
            ],

            "RECRUITER": [
                "jobs.view",
                "jobs.create",
                "jobs.update",
                "jobs.delete",
                "jobs.publish",
                "applications.view",
                "applications.manage",
                "applications.update_status",
                "interviews.view",
                "interviews.schedule",
                "interviews.update",
                "offers.view",
                "offers.create",
                "messages.view",
                "messages.send",
                "notifications.view",
            ],

            "INTERVIEWER": [
                "applications.view",
                "interviews.view",
                "interviews.update",
                "interviews.feedback",
                "messages.view",
                "messages.send",
                "notifications.view",
            ],

            "CANDIDATE": [
                "jobs.view",
                "applications.view",
                "applications.apply",
                "applications.withdraw",
                "offers.view",
                "offers.respond",
                "profile.view",
                "profile.update",
                "saved_jobs.manage",
                "job_alerts.manage",
                "messages.view",
                "messages.send",
                "notifications.view",
            ],
        }

        role_descriptions = {
            "ADMIN": "Full system administrator access",
            "MODERATOR": "Reviews reports and moderates platform content",
            "COMPANY_ADMIN": "Manages a company's hiring team and recruitment",
            "RECRUITER": "Manages job listings and recruitment activities",
            "INTERVIEWER": "Conducts interviews and submits feedback",
            "CANDIDATE": "Searches and applies for jobs",
        }

        for role_name, codenames in role_permissions.items():

            role, created = Role.objects.update_or_create(
                name=role_name,
                defaults={
                    "description": role_descriptions[role_name],
                    "is_system": True,
                }
            )

            role.permissions.set([
                permission_objects[codename]
                for codename in codenames
            ])

            self.stdout.write(
                self.style.SUCCESS(
                    f"{'Created' if created else 'Updated'} role: {role_name}"
                )
            )

        self.stdout.write(
            self.style.SUCCESS(
                f"Successfully seeded {len(permissions)} permissions "
                f"and {len(role_permissions)} roles."
            )
        )
