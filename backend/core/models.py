from django.conf import settings
from django.db import models
from django.db.models import Q

# Create your models here.

class Workspace(models.Model): 
    # represents a business  
    name = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
            ordering = ["name"]
            verbose_name = "Workspace"
            verbose_name = "Workspaces"

    def __str__(self):
          return self.name

class Membership(models.Model):
    #   connects a user to a workspace and defines their role

    class Role(models.TextChoices):
          OWNER = "owner", "Owner"
          ADMIN = "admin", "Admin"
          MEMBER = "member", "Member"

    user = models.ForeignKey(
          settings.AUTH_USER_MODEL,
          on_delete=models.CASCADE,
          related_name = "workspace_memberships",
    )

    workspace = models.ForeignKey(
          Workspace,
          on_delete=models.CASCADE,
          related_name="memberships",
    )

    role = models.CharField(
          max_length=20,
          choices = Role.choices,
          default = Role.MEMBER,
    )

    is_active = models.BooleanField(default=True)

    joined_at = models.DateTimeField(auto_now_add=True)

    class Meta:
          ordering = ["joined_at"]

          constraints = [
                models.UniqueConstraint(
                    fields=["user", "workspace"],
                    name = "unique_user_workspace_membership",
                ),
          ]

          indexes = [
              models.Index(
                fields=["workspace", "is_active"],
                name="mship_ws_active_idx",
              ),
          ]

    def __str__(self):
          return (
                f"{self.user} - {self.workspace}"
                f"( { self.get_role_display()})"
          )
      

class Invitation(models.Model):

    class Role(models.TextChoices):
        ADMIN = "admin", "Admin"
        MEMBER = "member", "Member"

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        ACCEPTED = "accepted", "Accepted"
        REVOKED = "revoked", "Revoked"

    workspace = models.ForeignKey(
        Workspace,
        on_delete=models.CASCADE,
        related_name="invitations",
    )

    email = models.EmailField()

    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.MEMBER,
    )

    invited_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="sent_invitations",
    )

    token_hash = models.CharField(
        max_length=64,
        unique=True,
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
    )

    expires_at = models.DateTimeField()

    accepted_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["workspace", "email"],
                condition=Q(status="pending"),
                name="unique_pending_workspace_invitation",
            ),
        ]
         

    def __str__(self):
        return f"{self.email} - {self.workspace} ({self.status})"
