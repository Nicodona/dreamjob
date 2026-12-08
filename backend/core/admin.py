from django.contrib import admin

from . import models

for model in (models.User, models.Profile, models.WeeklyRun, models.Job, models.Application, models.FollowUp,
              models.InterviewQuestion, models.PracticeAnswer, models.Assessment, models.FrenchLesson,
              models.DailyPlan, models.Message, models.AiCall):
    admin.site.register(model)
