from django.conf import settings
from django.db import models
from django.core.validators import FileExtensionValidator
from uuid import uuid4

def private_path(instance, filename):
    return f'laudos/{uuid4().hex}.pdf'

class Exam(models.Model):
    patient = models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT,related_name='exams',verbose_name='Paciente')
    sample = models.ForeignKey('Sample', on_delete=models.PROTECT, null=True, blank=True, related_name='exams')
    name = models.CharField('Exame',max_length=150)
    protocol = models.CharField('Protocolo',max_length=50,unique=True)
    collection_date = models.DateField('Data da coleta')
    report = models.FileField('Laudo PDF',upload_to=private_path,blank=True,validators=[FileExtensionValidator(['pdf'])])
    released_at = models.DateTimeField('Liberado em',null=True,blank=True)
    class Meta:
        ordering = ['-collection_date','-id']
    def __str__(self):
        return f'{self.protocol} - {self.name}'

class Activity(models.Model):
    actor = models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT)
    exam = models.ForeignKey(Exam,on_delete=models.PROTECT)
    action = models.CharField(max_length=30)
    created_at = models.DateTimeField(auto_now_add=True)

class Attendance(models.Model):
    patient = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='attendances')
    protocol = models.CharField(max_length=50, unique=True)
    unit = models.CharField('Unidade solicitante', max_length=120)
    urgent = models.BooleanField('Urgente', default=False)
    observations = models.TextField('Observações', blank=True, default='')
    collection_date = models.DateField('Data da coleta')

    def __str__(self):
        return self.protocol


class Sample(models.Model):
    attendance = models.ForeignKey(Attendance, on_delete=models.PROTECT, related_name='samples')
    code = models.CharField(max_length=50, unique=True)
    kind = models.CharField('Tipo de amostra', max_length=100)
    stage = models.CharField(max_length=20, choices=[('waiting','Aguardando coleta'),('collected','Coletada'),('processing','Em processamento')], default='waiting')
    collected_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return self.code
