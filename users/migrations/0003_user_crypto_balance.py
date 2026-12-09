from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("users", "0002_userfeedback"),
    ]

    operations = [
        migrations.AddField(
            model_name="user",
            name="crypto_balance",
            field=models.DecimalField(decimal_places=2, default=100000.0, max_digits=14),
        ),
    ]
