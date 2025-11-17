from django.db import models
from django.contrib.auth.models import User

class DetectionHistory(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    profile_pic = models.FloatField()
    username_length = models.FloatField()
    fullname_words = models.FloatField()
    fullname_length = models.FloatField()
    username_same = models.FloatField()
    description_length = models.FloatField()
    external_URL = models.FloatField()
    private = models.FloatField()
    posts = models.FloatField()
    followers = models.FloatField()
    follows = models.FloatField()
    result = models.CharField(max_length=20)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username} - {self.result}"
