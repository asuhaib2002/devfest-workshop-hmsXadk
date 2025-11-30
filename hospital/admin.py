from django.contrib import admin
from .models import Hospital


@admin.register(Hospital)
class HospitalAdmin(admin.ModelAdmin):
    """Admin interface for Hospital model."""

    list_display = ('code', 'name', 'contact_number')
    search_fields = ('code', 'name')
    list_filter = ('code',)

    fieldsets = (
        ('Hospital Information', {
            'fields': ('code', 'name', 'address', 'contact_number')
        }),
    )
