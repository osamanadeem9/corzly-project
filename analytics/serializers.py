from rest_framework import serializers

from .models import MaintenanceBlock, Property, Reservation, Review


class PropertySerializer(serializers.ModelSerializer):
    class Meta:
        model = Property
        fields = "__all__"


class ReservationSerializer(serializers.ModelSerializer):
    property = PropertySerializer(read_only=True)

    class Meta:
        model = Reservation
        fields = "__all__"


class ReviewSerializer(serializers.ModelSerializer):
    property = PropertySerializer(read_only=True)

    class Meta:
        model = Review
        fields = "__all__"


class MaintenanceBlockSerializer(serializers.ModelSerializer):
    property = PropertySerializer(read_only=True)

    class Meta:
        model = MaintenanceBlock
        fields = "__all__"
