from django.contrib import admin
from .models import Profile, Subject, StudySession, Quiz, Question

admin.site.register(Profile)
admin.site.register(Subject)
admin.site.register(StudySession)
admin.site.register(Quiz)
admin.site.register(Question)