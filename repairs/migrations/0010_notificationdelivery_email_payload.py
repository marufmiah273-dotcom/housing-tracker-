from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [('repairs', '0009_notificationdelivery')]

    operations = [
        migrations.AddField(
            model_name='notificationdelivery',
            name='email_subject',
            field=models.CharField(blank=True, max_length=200),
        ),
        migrations.AddField(
            model_name='notificationdelivery',
            name='email_body',
            field=models.TextField(blank=True),
        ),
    ]
