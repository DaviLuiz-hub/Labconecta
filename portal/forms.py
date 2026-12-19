from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm
from django.utils import timezone
from .models import Exam

class PatientForm(UserCreationForm):
    first_name = forms.CharField(label='Nome', max_length=150)
    last_name = forms.CharField(label='Sobrenome', max_length=150, required=False)
    class Meta(UserCreationForm.Meta):
        model = get_user_model()
        fields = ('first_name', 'last_name', 'username')


def validate_pdf(f):
    if f:
        if f.size > 10*1024*1024:
            raise forms.ValidationError('O PDF deve ter até 10 MB.')
        signature = f.read(5)
        f.seek(0)
        if signature != b'%PDF-':
            raise forms.ValidationError('Arquivo não reconhecido como PDF.')
    return f

class ExamForm(forms.ModelForm):
    class Meta:
        model = Exam
        fields = ['patient','name','protocol','collection_date','report']
        widgets = {'collection_date':forms.DateInput(attrs={'type':'date'}), 'report':forms.ClearableFileInput(attrs={'accept':'.pdf,application/pdf'})}
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self.fields['patient'].queryset = get_user_model().objects.filter(is_staff=False,is_active=True).order_by('first_name','username')
        self.fields['patient'].label_from_instance = lambda u: f'{u.get_full_name() or u.username} ({u.username})'
        self.fields['collection_date'].initial = timezone.localdate()
    def clean_report(self):
        return validate_pdf(self.cleaned_data.get('report'))

class ReportForm(forms.Form):
    report = forms.FileField(label='Laudo PDF',widget=forms.ClearableFileInput(attrs={'accept':'.pdf,application/pdf'}))
    def clean_report(self):
        return validate_pdf(self.cleaned_data['report'])

class AttendanceForm(forms.Form):
    patient = forms.ModelChoiceField(label='Paciente', queryset=get_user_model().objects.none())
    unit = forms.CharField(label='Unidade solicitante', max_length=120)
    urgent = forms.BooleanField(label='Atendimento urgente', required=False)
    observations = forms.CharField(label='Observações internas', required=False, max_length=500, widget=forms.Textarea(attrs={'rows':3}))
    collection_date = forms.DateField(label='Data da coleta', widget=forms.DateInput(attrs={'type':'date'}))
    kind = forms.CharField(label='Tipo da primeira amostra prevista', max_length=100)
    extra_samples = forms.CharField(label='Amostras adicionais (tipo | exame; exame)', required=False, widget=forms.Textarea(attrs={'rows':3,'placeholder':'Urina | Urina tipo I; Urocultura'}), max_length=3000)
    exams = forms.CharField(label='Exames (um por linha)', widget=forms.Textarea(attrs={'rows':4}), max_length=3000)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['patient'].queryset = get_user_model().objects.filter(is_staff=False, is_active=True)
        self.fields['patient'].label_from_instance = lambda u: f'{u.get_full_name() or u.username} ({u.username})'
        self.fields['collection_date'].initial = timezone.localdate()

    def clean_exams(self):
        names = [line.strip() for line in self.cleaned_data['exams'].splitlines() if line.strip()]
        if not names or len(names) > 20 or any(len(name)>150 for name in names):
            raise forms.ValidationError('Informe de 1 a 20 exames, com até 150 caracteres cada.')
        if len(set(n.casefold() for n in names)) != len(names):
            raise forms.ValidationError('Remova os exames duplicados.')
        return names

    def clean_extra_samples(self):
        groups = []
        for line in self.cleaned_data['extra_samples'].splitlines():
            if not line.strip(): continue
            kind, sep, exams = line.partition('|')
            names = [n.strip() for n in exams.split(';') if n.strip()]
            if not sep or not kind.strip() or len(kind.strip())>100 or not names or len(names)>20 or any(len(n)>150 for n in names) or len({n.casefold() for n in names})!=len(names):
                raise forms.ValidationError('Use tipo | exame; exame, sem duplicatas.')
            groups.append((kind.strip(), names))
        if len(groups)>9: raise forms.ValidationError('Máximo de 10 amostras por atendimento.')
        return groups
