from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [
        ('presentations', '0002_presentation_owner_background_image_font_opacity'),
    ]

    operations = [
        migrations.RenameField(
            model_name='presentation',
            old_name='lyrics',
            new_name='content',
        ),
    ]
