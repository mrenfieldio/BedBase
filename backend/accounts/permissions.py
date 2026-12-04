from rest_framework.permissions import BasePermission
from memberships.models import PropertyMembership
from properties.models import PGProperty


class IsPlatformAdmin(BasePermission):

    def has_permission(self, request, view):

        return (
            request.user
            and request.user.is_authenticated
            and request.user.account_type == "PLATFORM_ADMIN"
        )

class IsPropertyOwner(BasePermission):

    def has_object_permission(self, request, view, obj):

        if isinstance(obj, PGProperty):
            property_obj = obj
        else:
            property_obj = getattr(obj, "property", None)

        if not property_obj:
            return False

        return (
            property_obj.owner_id == request.user.id
            and request.user.account_type == "OWNER"
        )
        
class IsPropertyManager(BasePermission):

    def has_object_permission(self, request, view, obj):

        if isinstance(obj, PGProperty):
            property_obj = obj
        else:
            property_obj = getattr(obj, "property", None)

        if not property_obj:
            return False

        return PropertyMembership.objects.filter(
            user=request.user,
            property=property_obj,
            role=PropertyMembership.Role.MANAGER,
            is_active=True
        ).exists()
        
class IsPropertyAccountant(BasePermission):

    def has_object_permission(self, request, view, obj):

        if isinstance(obj, PGProperty):
            property_obj = obj
        else:
            property_obj = getattr(obj, "property", None)

        if not property_obj:
            return False

        return PropertyMembership.objects.filter(
            user=request.user,
            property=property_obj,
            role=PropertyMembership.Role.ACCOUNTANT,
            is_active=True
        ).exists()
        
class IsResident(BasePermission):

    def has_permission(self, request, view):

        return (
            request.user
            and request.user.is_authenticated
            and request.user.account_type == "RESIDENT"
        )
        
from rest_framework.permissions import BasePermission


class IsPGOwner(BasePermission):

    def has_permission(self, request, view):

        return (
            request.user
            and request.user.is_authenticated
            and request.user.account_type == "OWNER"
        )