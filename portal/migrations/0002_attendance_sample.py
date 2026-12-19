from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion

class Migration(migrations.Migration):
    dependencies = [('portal', '0001_initial'), migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations = [
        migrations.CreateModel(name='Attendance', fields=[
            ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
            ('protocol', models.CharField(max_length=50, unique=True)),
            ('unit', models.CharField(max_length=120, verbose_name='Unidade solicitante')),
            ('urgent', models.BooleanField(default=False, verbose_name='Urgente')),
            ('collection_date', models.DateField(verbose_name='Data da coleta')),
            ('patient', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='attendances', to=settings.AUTH_USER_MODEL)),
        ]),
        migrations.CreateModel(name='Sample', fields=[
            ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
            ('code', models.CharField(max_length=50, unique=True)),
            ('kind', models.CharField(max_length=100, verbose_name='Tipo de amostra')),
            ('attendance', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='samples', to='portal.attendance')),
        ]),
        migrations.AddField(model_name='exam', name='sample', field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='exams', to='portal.sample')),
    ]
