
from rest_framework import serializers
from .models import ResidentProfile
from invitations.models import ResidentInvitation

class ResidentProfileSerializer(serializers.ModelSerializer):

    full_name = serializers.CharField(
        source="user.full_name",
        read_only=True
    )

    email = serializers.EmailField(
        source="user.email",
        read_only=True
    )

    phone = serializers.CharField(
        source="user.phone",
        read_only=True
    )

    property_name = serializers.SerializerMethodField()
    room_number = serializers.SerializerMethodField()
    bed_number = serializers.SerializerMethodField()
    stay_status = serializers.SerializerMethodField()
    stay_id = serializers.SerializerMethodField()
    move_in_date = serializers.SerializerMethodField()
    expected_move_out_date = serializers.SerializerMethodField()
    
    def get_latest_stay(self, obj):
        prefetched_stays = getattr(
            obj,
            "owner_filtered_stays",
            None
        )

        if prefetched_stays is not None:
            return prefetched_stays[0] if prefetched_stays else None

        return obj.stays.select_related(
            "property",
            "bed__room"
        ).order_by(
            "-move_in_date",
            "-id"
        ).first()
        
    def get_stay_id(self, obj):
        stay = self.get_latest_stay(obj)
        return stay.id if stay else None    

    def get_latest_invitation(self, obj):
        request = self.context.get("request")

        invitations = ResidentInvitation.objects.filter(
            accepted_by=obj.user,
            status=ResidentInvitation.Status.ACCEPTED,
            property__is_active=True
        )

        if request and request.user.is_authenticated:
            invitations = invitations.filter(
                property__owner=request.user
            )

        property_id = (
            request.query_params.get("property_id")
            if request else None
        )

        if property_id:
            invitations = invitations.filter(
                property_id=property_id
            )

        return invitations.select_related(
            "property"
        ).order_by(
            "-accepted_at",
            "-id"
        ).first()

    def get_property_name(self, obj):
        stay = self.get_latest_stay(obj)

        if stay:
            return stay.property.name

        invitation = self.get_latest_invitation(obj)

        return invitation.property.name if invitation else None

    def get_room_number(self, obj):
        stay = self.get_latest_stay(obj)
        return stay.bed.room.room_number if stay else None

    def get_bed_number(self, obj):
        stay = self.get_latest_stay(obj)
        return stay.bed.bed_number if stay else None

    def get_stay_status(self, obj):
        stay = self.get_latest_stay(obj)

        if stay:
            return stay.status

        invitation = self.get_latest_invitation(obj)

        if invitation:
            return "REGISTERED_NOT_ALLOCATED"

        return None

    def get_move_in_date(self, obj):
        stay = self.get_latest_stay(obj)
        return stay.move_in_date if stay else None

    def get_expected_move_out_date(self, obj):
        stay = self.get_latest_stay(obj)
        return stay.expected_move_out_date if stay else None

    class Meta:
        model = ResidentProfile

        fields = [
            "id",
            "stay_id",
            "full_name",
            "email",
            "phone",
            "property_name",
            "room_number",
            "bed_number",
            "stay_status",
            "move_in_date",
            "expected_move_out_date",
            "date_of_birth",
            "emergency_contact_name",
            "emergency_contact_phone",
            "permanent_address",
            "created_at",
            "updated_at",
        ]

        read_only_fields = [
            "id",
            "stay_id",
            "full_name",
            "email",
            "phone",
            "property_name",
            "room_number",
            "bed_number",
            "stay_status",
            "move_in_date",
            "expected_move_out_date",
            "created_at",
            "updated_at",
        ]

