"""Atomic user approval helpers backed by AbstractUser.is_active + Django LogEntry.

No extra columns are added to User, keeping 100% alignment with assets/database/database.xml.
"""
from django.contrib.admin.models import CHANGE, LogEntry
from django.contrib.contenttypes.models import ContentType
from django.db import transaction

from .models import User

APPROVAL_PENDING = "PENDING"
APPROVAL_APPROVED = "APPROVED"
APPROVAL_REJECTED = "REJECTED"

_APPROVED_PREFIX = "[Litéra:APPROVED]"
_REJECTED_PREFIX = "[Litéra:REJECTED]"


def _user_content_type():
    return ContentType.objects.get_for_model(User)


def get_latest_decision_entry(user):
    """Return the most recent approval/rejection LogEntry for a user, if any."""
    return (
        LogEntry.objects.filter(
            content_type=_user_content_type(),
            object_id=str(user.pk),
            action_flag=CHANGE,
        )
        .filter(change_message__startswith="[Litéra:")
        .select_related("user")
        .order_by("-action_time", "-id")
        .first()
    )


def get_rejected_user_ids():
    """Return UUID strings of inactive users whose latest decision was REJECTED."""
    entries = (
        LogEntry.objects.filter(
            content_type=_user_content_type(),
            action_flag=CHANGE,
            change_message__startswith="[Litéra:",
        )
        .order_by("object_id", "-action_time", "-id")
        .values_list("object_id", "change_message")
    )
    latest_by_user = {}
    for object_id, message in entries:
        if object_id not in latest_by_user:
            latest_by_user[object_id] = message
    return {
        object_id
        for object_id, message in latest_by_user.items()
        if message.startswith(_REJECTED_PREFIX)
    }


def get_user_approval_status(user):
    """Compute PENDING / APPROVED / REJECTED from is_active and audit LogEntry."""
    if user.is_active:
        return APPROVAL_APPROVED
    entry = get_latest_decision_entry(user)
    if entry and entry.change_message.startswith(_REJECTED_PREFIX):
        return APPROVAL_REJECTED
    return APPROVAL_PENDING


def get_approval_metadata(user):
    """Return {status, reviewed_by, reviewed_at} for Django Admin display."""
    status = get_user_approval_status(user)
    entry = get_latest_decision_entry(user)
    return {
        "status": status,
        "reviewed_by": entry.user.email if entry and entry.user_id else None,
        "reviewed_at": entry.action_time if entry else None,
    }


def approve_user_account(user, actor=None):
    """Atomically approve a user account so they can immediately log in."""
    with transaction.atomic():
        user.is_active = True
        user.save(update_fields=["is_active"])
        if actor is not None:
            LogEntry.objects.create(
                user_id=actor.pk,
                content_type_id=_user_content_type().pk,
                object_id=str(user.pk),
                object_repr=str(user)[:200],
                action_flag=CHANGE,
                change_message=f"{_APPROVED_PREFIX} Обліковий запис підтверджено адміністратором.",
            )
    return user


def reject_user_account(user, actor=None):
    """Atomically reject/revoke a user account so they cannot log in."""
    with transaction.atomic():
        user.is_active = False
        user.save(update_fields=["is_active"])
        if actor is not None:
            LogEntry.objects.create(
                user_id=actor.pk,
                content_type_id=_user_content_type().pk,
                object_id=str(user.pk),
                object_repr=str(user)[:200],
                action_flag=CHANGE,
                change_message=f"{_REJECTED_PREFIX} Заявку відхилено або доступ відкликано адміністратором.",
            )
    return user
