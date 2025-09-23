from django.db import models


class Property(models.Model):
    property_id = models.IntegerField(unique=True)
    property_name = models.CharField(max_length=255)
    reviews_count = models.IntegerField(null=True, blank=True)
    average_review_score = models.FloatField(null=True, blank=True)

    def __str__(self):
        return self.property_name


class Reservation(models.Model):
    reservation_id = models.IntegerField(unique=True)
    property = models.ForeignKey(
        Property, on_delete=models.CASCADE, related_name="reservations"
    )
    guest_name = models.CharField(max_length=255)
    reservation_date = models.DateField()
    check_in = models.DateField()
    check_out = models.DateField()
    reservation_revenue = models.FloatField()

    def nights(self):
        return (self.check_out - self.check_in).days

    def __str__(self):
        return f"Res {self.reservation_id} - {self.property}"


class Review(models.Model):
    review_id = models.IntegerField(unique=True)
    property = models.ForeignKey(
        Property, on_delete=models.CASCADE, related_name="reviews"
    )
    review_date = models.DateField()
    rating = models.FloatField()

    def __str__(self):
        return f"Review {self.review_id} - {self.property}"


class MaintenanceBlock(models.Model):
    maintenance_id = models.IntegerField(unique=True)
    property = models.ForeignKey(
        Property, on_delete=models.CASCADE, related_name="maintenance_blocks"
    )
    start_date = models.DateField()
    end_date = models.DateField()
    blocked_days = models.IntegerField()

    def __str__(self):
        return f"Maint {self.maintenance_id} - {self.property}"
