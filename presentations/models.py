from django.db import models
from django.conf import settings


class Presentation(models.Model):
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                              related_name='presentations', null=True, blank=True)
    title = models.CharField(max_length=200, default="Untitled Presentation")
    content = models.TextField()

    # Generated slide content
    slides = models.JSONField(default=list)

    # Presentation appearance
    font = models.CharField(max_length=50, default="Arial")
    font_size = models.PositiveIntegerField(default=36)
    background = models.CharField(max_length=30, default="black")
    text_color = models.CharField(max_length=30, default="white")
    font_opacity = models.PositiveSmallIntegerField(default=100)
    background_image = models.TextField(blank=True, default='')

    # Timestamps
    created_at = models.DateField(auto_now_add=True)
    updated_at = models.DateField(auto_now=True)

    def __str__(self):
        return self.title
