from django.contrib import admin
from .models import AdministradorAutorizado, HubUser, Setor

admin.site.register(HubUser)
admin.site.register(AdministradorAutorizado)
admin.site.register(Setor)
