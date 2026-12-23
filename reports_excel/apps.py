from django.apps import AppConfig


class ReportsExcelConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'reports_excel'
    verbose_name = 'Excel Reporting (OpenPyXL)'
