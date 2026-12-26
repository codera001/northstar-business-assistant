from django.contrib import admin
from .models import Workspace, Membership, Invitation


@admin.register(Workspace)
class WorkspaceAdmin(admin.ModelAdmin):
    list_display = ("name", "created_at", "updated_at")
    search_fields = ("name",)


@admin.register(Membership)
class MembershipAdmin(admin.ModelAdmin):
    list_display = ("user", "workspace", "role", "is_active", "joined_at")
    list_filter = ("role", "is_active")
    search_fields = ("user__username", "workspace__name")

@admin.register(Invitation)
class InvitationAdmin(admin.ModelAdmin):
    list_display = (
        "email",
        "workspace",
        "role",
        "status",
        "invited_by",
        "expires_at",
        "created_at",
    )

    list_filter = ("status", "role", "created_at")

    search_fields = ("email", "workspace__name")

    readonly_fields = (
        "token_hash",
        "created_at",
        "accepted_at",
    )