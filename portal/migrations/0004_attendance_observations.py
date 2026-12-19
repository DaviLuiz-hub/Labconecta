from django.db import migrations, models

class Migration(migrations.Migration):
    dependencies = [('portal', '0003_sample_collected_at_sample_stage')]
    operations = [
        migrations.AddField(
            model_name='attendance', name='observations',
            field=models.TextField(blank=True, default='', verbose_name='Observações'),
        ),
    ]
