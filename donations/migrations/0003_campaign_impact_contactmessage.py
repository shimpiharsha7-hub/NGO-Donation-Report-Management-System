from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("donations", "0002_donation_user"),
    ]

    operations = [
        migrations.AddField(
            model_name="campaign",
            name="impact_update",
            field=models.TextField(
                blank=True, help_text="Shown to donors after the goal is reached: how the funds were used."
            ),
        ),
        migrations.CreateModel(
            name="ContactMessage",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("name", models.CharField(max_length=100)),
                ("email", models.EmailField(max_length=254)),
                ("phone", models.CharField(blank=True, max_length=15)),
                ("subject", models.CharField(max_length=150)),
                ("message", models.TextField()),
                ("is_resolved", models.BooleanField(default=False)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
            ],
            options={"ordering": ["-created_at"]},
        ),
    ]
