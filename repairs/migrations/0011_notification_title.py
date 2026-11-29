from django.db import migrations, models


class Migration(migrations.Migration):
    """Member 3: add a short title to in-app notifications.

    Existing notifications keep their message and get an empty title, so no
    data is lost or changed.
    """

    dependencies = [('repairs', '0010_notificationdelivery_email_payload')]

    operations = [
        migrations.AddField(
            model_name='notification',
            name='title',
            field=models.CharField(blank=True, default='', max_length=120),
        ),
    ]
