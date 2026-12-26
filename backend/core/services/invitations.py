
import hashlib
import secrets

from datetime import timedelta

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.utils import timezone

from core.models import Invitation


def create_invitation(*, workspace, email, role, invited_by):
    """
    Create a secure invitation for a workspace.
    """

    # Normalize the email address.  
    email = email.strip().lower()

    # Validate the role and the inviting user.
    if role not in Invitation.Role.values:
        raise ValidationError("Invalid invitation role.")

    if invited_by is None:
        raise ValidationError("An inviting user is required.")

    membership = invited_by.workspace_memberships.filter(
        workspace=workspace,
        is_active=True,
    ).first()

    if membership is None or membership.role not in [
        "owner",
        "admin",
    ]:
        raise ValidationError(
            "You do not have permission to invite users to this workspace."
    )

    # Check whether this person already has a pending invitation.
    existing_invitation = Invitation.objects.filter(
        workspace=workspace,
        email__iexact=email,
        status=Invitation.Status.PENDING,
    ).exists()

    if existing_invitation:
        raise ValidationError(
            "A pending invitation already exists for this email."
        )

    # Generate a cryptographically secure random token.
    raw_token = secrets.token_urlsafe(32)

    # Store only the SHA-256 hash, never the original token.
    token_hash = hashlib.sha256(
        raw_token.encode("utf-8")
    ).hexdigest()

    # Invitations expire after seven days.
    expires_at = timezone.now() + timedelta(days=7)

    try:
        with transaction.atomic():
            invitation = Invitation.objects.create(
                workspace=workspace,
                email=email,
                role=role,
                invited_by=invited_by,
                token_hash=token_hash,
                expires_at=expires_at,
            )

    except IntegrityError as exc:
        raise ValidationError(
            "A pending invitation already exists for this email."
        ) from exc

    # Return the invitation and original token.
    # The original token will be needed to construct the email link.
    return invitation, raw_token
