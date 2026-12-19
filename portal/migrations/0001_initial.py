from django.conf import settings
from django.db import migrations,models
import django.db.models.deletion
import django.core.validators
import portal.models
class Migration(migrations.Migration):
    initial=True
    dependencies=[migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations=[
        migrations.CreateModel(name='Exam',fields=[('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),('name',models.CharField(max_length=150,verbose_name='Exame')),('protocol',models.CharField(max_length=50,unique=True,verbose_name='Protocolo')),('collection_date',models.DateField(verbose_name='Data da coleta')),('report',models.FileField(blank=True,upload_to=portal.models.private_path,validators=[django.core.validators.FileExtensionValidator(['pdf'])],verbose_name='Laudo PDF')),('released_at',models.DateTimeField(blank=True,null=True,verbose_name='Liberado em')),('patient',models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,related_name='exams',to=settings.AUTH_USER_MODEL,verbose_name='Paciente'))],options={'ordering':['-collection_date','-id']}),
        migrations.CreateModel(name='Activity',fields=[('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),('action',models.CharField(max_length=30)),('created_at',models.DateTimeField(auto_now_add=True)),('actor',models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,to=settings.AUTH_USER_MODEL)),('exam',models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,to='portal.exam'))]),
    ]
