from datetime import date, timedelta
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.db.models import Q, Count
from django.http import FileResponse, Http404
from django.shortcuts import render,redirect,get_object_or_404
from django.utils import timezone
from django.views.decorators.http import require_POST
from django.views.decorators.cache import never_cache
from django.contrib import messages
from .models import Exam, Activity
from .forms import ExamForm, PatientForm, ReportForm

@login_required
def home(request):
    return redirect('staff' if request.user.is_staff else 'patient')

def only_staff(request):
    if not request.user.is_staff:
        raise PermissionDenied

def status_filter(qs, status):
    if status == 'released': return qs.filter(released_at__isnull=False).exclude(report='')
    if status == 'pending': return qs.filter(released_at__isnull=True).exclude(report='')
    if status == 'missing': return qs.filter(report='')
    return qs

@never_cache
@login_required
def patient(request):
    if request.user.is_staff:
        return redirect('staff')
    exams = Exam.objects.filter(patient=request.user)
    available = status_filter(exams,'released').count()
    filtered = exams
    status = request.GET.get('status','all')
    if status == 'released': filtered = status_filter(exams,'released')
    elif status == 'waiting': filtered = exams.filter(Q(released_at__isnull=True)|Q(report=''))
    return render(request,'portal/patient.html',{'exams':filtered,'available':available,'pending':exams.count()-available,'total':exams.count(),'status':status,'section':'patient'})

@never_cache
@login_required
def staff(request):
    only_staff(request)
    today = timezone.localdate()
    all_exams = Exam.objects.select_related('patient','sample__attendance').all()
    current = all_exams.filter(collection_date=today)
    q = request.GET.get('q','').strip()[:150]
    period = request.GET.get('period','today')
    raw_date = request.GET.get('date','')
    chosen = None
    if period == 'date':
        try: chosen = date.fromisoformat(raw_date)
        except ValueError:
            period = 'today'
            messages.error(request,'Informe uma data válida para consultar o histórico.')
    if period not in ('today','week','all','date'): period = 'today'
    exams = all_exams
    if period == 'today': exams = exams.filter(collection_date=today)
    elif period == 'week': exams = exams.filter(collection_date__range=(today-timedelta(days=6),today))
    elif period == 'date': exams = exams.filter(collection_date=chosen)
    if q: exams = exams.filter(Q(patient__first_name__icontains=q)|Q(patient__last_name__icontains=q)|Q(patient__username__icontains=q)|Q(protocol__icontains=q)|Q(name__icontains=q)|Q(sample__attendance__protocol__icontains=q))
    status = request.GET.get('status','all')
    exams = status_filter(exams,status)
    unit = request.GET.get('unit','').strip()[:120]
    priority = request.GET.get('priority','all')
    if unit: exams = exams.filter(sample__attendance__unit__icontains=unit)
    if priority == 'urgent': exams = exams.filter(sample__attendance__urgent=True)
    elif priority == 'routine': exams = exams.filter(sample__attendance__urgent=False)
    groups = {}
    for exam in exams:
        key=(exam.collection_date,exam.patient_id,exam.sample.attendance_id if exam.sample_id else None)
        if key not in groups: groups[key]={'date':exam.collection_date,'patient':exam.patient,'exams':[], 'attendance':exam.sample.attendance if exam.sample_id else None}
        groups[key]['exams'].append(exam)
    days=[]
    for i in range(6,-1,-1):
        d=today-timedelta(days=i)
        days.append({'date':d,'count':all_exams.filter(collection_date=d).count()})
    peak=max([d['count'] for d in days]+[1])
    for d in days: d['height']=round(d['count']/peak*100)
    return render(request,'portal/staff.html',{'groups':groups.values(),'unit':unit,'priority':priority,'urgent_count':current.filter(sample__attendance__urgent=True,released_at__isnull=True).count(),'result_count':len(exams),'total':all_exams.count(),'today_count':current.count(),'today_patients':current.values('patient_id').distinct().count(),'released_today':all_exams.filter(released_at__date=today).count(),'waiting':all_exams.filter(released_at__isnull=True).count(),'missing':all_exams.filter(report='').count(),'period':period,'date':raw_date,'q':q,'status':status,'days':days,'today':today,'section':'staff'})

@never_cache
@login_required
def new_exam(request):
    only_staff(request)
    initial={}
    if request.GET.get('patient','').isdigit(): initial['patient']=request.GET['patient']
    form=ExamForm(request.POST or None,request.FILES or None,initial=initial)
    if request.method=='POST' and form.is_valid():
        with transaction.atomic():
            exam=form.save()
            Activity.objects.create(actor=request.user,exam=exam,action='CADASTRO')
        messages.success(request,'Exame cadastrado. Ainda não foi liberado.')
        return redirect('/laboratorio/?period=date&date='+exam.collection_date.isoformat())
    return render(request,'portal/form.html',{'form':form,'heading':'Registrar coleta','subtitle':'Cadastre um exame fictício. O laudo pode ser anexado depois.','submit':'Registrar coleta','back':'staff','section':'new_exam','multipart':True})

@never_cache
@login_required
def patients(request):
    only_staff(request)
    q=request.GET.get('q','').strip()[:150]
    users=get_user_model().objects.filter(is_staff=False).annotate(exam_count=Count('exams')).order_by('first_name','username')
    if q: users=users.filter(Q(first_name__icontains=q)|Q(last_name__icontains=q)|Q(username__icontains=q))
    return render(request,'portal/patients.html',{'patients':users,'q':q,'section':'patients'})

@never_cache
@login_required
def new_patient(request):
    only_staff(request)
    form=PatientForm(request.POST or None)
    if request.method=='POST' and form.is_valid():
        user=form.save()
        messages.success(request,'Conta fictícia criada.')
        return redirect('patient_detail',pk=user.pk)
    return render(request,'portal/form.html',{'form':form,'heading':'Novo paciente','subtitle':'Crie uma conta de demonstração com nome e credenciais fictícias.','submit':'Cadastrar paciente','back':'patients','section':'patients'})

@never_cache
@login_required
def patient_detail(request,pk):
    only_staff(request)
    person=get_object_or_404(get_user_model(),pk=pk,is_staff=False)
    exams=Exam.objects.filter(patient=person)
    return render(request,'portal/patient_detail.html',{'person':person,'exams':exams,'section':'patients'})

@never_cache
@login_required
def attach(request,pk):
    only_staff(request)
    exam=get_object_or_404(Exam,pk=pk,released_at__isnull=True)
    if exam.report or (exam.sample_id and exam.sample.stage != 'processing'): raise Http404
    form=ReportForm(request.POST or None,request.FILES or None)
    if request.method=='POST' and form.is_valid():
        with transaction.atomic():
            locked=get_object_or_404(Exam.objects.select_for_update(),pk=pk,released_at__isnull=True,report='')
            locked.report=form.cleaned_data['report']; locked.save(update_fields=['report'])
            Activity.objects.create(actor=request.user,exam=locked,action='ANEXO')
        messages.success(request,'Laudo anexado. Revise antes de liberar.')
        return redirect('validation')
    return render(request,'portal/form.html',{'form':form,'heading':'Anexar laudo','subtitle':f'{exam.name} · {exam.protocol}','submit':'Anexar PDF','back':'staff','section':'staff','multipart':True})

@login_required
@require_POST
def release(request,pk):
    only_staff(request)
    with transaction.atomic():
        exam=get_object_or_404(Exam.objects.select_for_update(),pk=pk)
        if exam.sample_id and exam.sample.stage != 'processing': messages.error(request,'Confirme coleta e processamento antes da liberação.')
        elif not exam.report: messages.error(request,'É necessário anexar um PDF antes de liberar.')
        elif exam.released_at is None:
            exam.released_at=timezone.now(); exam.save(update_fields=['released_at'])
            Activity.objects.create(actor=request.user,exam=exam,action='LIBERACAO')
            messages.success(request,'Resultado disponibilizado ao paciente.')
    return redirect('staff')

@never_cache
@login_required
def download(request,pk):
    exams=Exam.objects.all() if request.user.is_staff else Exam.objects.filter(patient=request.user,released_at__isnull=False)
    exam=get_object_or_404(exams,pk=pk)
    if not exam.report: raise Http404
    try: file=exam.report.open('rb')
    except FileNotFoundError: raise Http404
    Activity.objects.create(actor=request.user,exam=exam,action='DOWNLOAD')
    response=FileResponse(file,as_attachment=not request.user.is_staff,filename=f'laudo-{exam.pk}.pdf',content_type='application/pdf')
    response['X-Content-Type-Options']='nosniff'
    return response

@never_cache
@login_required
def activity(request):
    only_staff(request)
    events=Activity.objects.select_related('actor','exam','exam__patient').order_by('-created_at')[:100]
    return render(request,'portal/activity.html',{'events':events,'section':'activity'})

@never_cache
@login_required
def new_attendance(request):
    from uuid import uuid4
    from .models import Attendance, Sample
    from .forms import AttendanceForm
    only_staff(request)
    form = AttendanceForm(request.POST or None, initial={'patient':request.GET.get('patient')} if request.GET.get('patient','').isdigit() else {})
    if request.method == 'POST' and form.is_valid():
        data = form.cleaned_data
        with transaction.atomic():
            # A chave primária é alocada pelo banco, inclusive com vários operadores.
            attendance = Attendance.objects.create(patient=data['patient'], protocol='TMP-'+uuid4().hex, unit=data['unit'], urgent=data['urgent'], collection_date=data['collection_date'], observations=data['observations'])
            protocol = f'{data["collection_date"].year}-{attendance.pk:06d}'
            attendance.protocol=protocol
            attendance.save(update_fields=['protocol'])
            counter=0
            for idx,(kind,names) in enumerate([(data['kind'],data['exams'])]+data['extra_samples'],1):
                sample=Sample.objects.create(attendance=attendance,code=f'{protocol}-A{idx:02d}',kind=kind)
                for name in names:
                    counter+=1
                    exam=Exam.objects.create(patient=attendance.patient,sample=sample,name=name,protocol=f'{protocol}-E{counter:02d}',collection_date=attendance.collection_date)
                    Activity.objects.create(actor=request.user,exam=exam,action='CADASTRO')
        messages.success(request, f'Atendimento {protocol} registrado com {counter} exame(s).')
        return redirect('samples')
    return render(request, 'portal/form.html', {'form':form, 'heading':'Novo atendimento', 'subtitle':'Registre os exames e amostras previstos. A coleta será confirmada separadamente.', 'submit':'Registrar atendimento','back':'staff','section':'new_attendance'})

@never_cache
@login_required
def samples(request):
    from .models import Sample
    only_staff(request)
    q=request.GET.get('q','').strip()[:100]
    stage=request.GET.get('stage','')
    rows=Sample.objects.select_related('attendance__patient').prefetch_related('exams').order_by('-attendance__urgent','-id')
    if q: rows=rows.filter(Q(code__icontains=q)|Q(attendance__protocol__icontains=q)|Q(attendance__patient__first_name__icontains=q))
    if stage in ('waiting','collected','processing'): rows=rows.filter(stage=stage)
    return render(request,'portal/samples.html',{'samples':rows[:200],'q':q,'stage':stage,'section':'samples'})

@login_required
@require_POST
def collect_sample(request,pk):
    from .models import Sample
    only_staff(request)
    with transaction.atomic():
        sample=get_object_or_404(Sample.objects.select_for_update(),pk=pk,stage='waiting')
        sample.stage='collected'; sample.collected_at=timezone.now(); sample.save(update_fields=['stage','collected_at'])
        for exam in sample.exams.all(): Activity.objects.create(actor=request.user,exam=exam,action='COLETA')
    return redirect('samples')

@login_required
@require_POST
def process_sample(request,pk):
    from .models import Sample
    only_staff(request)
    with transaction.atomic():
        sample=get_object_or_404(Sample.objects.select_for_update(),pk=pk,stage='collected')
        sample.stage='processing'; sample.save(update_fields=['stage'])
        for exam in sample.exams.all(): Activity.objects.create(actor=request.user,exam=exam,action='PROCESSAMENTO')
    return redirect('samples')

@never_cache
@login_required
def sample_label(request,pk):
    from .models import Sample
    from barcode import Code128
    from barcode.writer import SVGWriter
    from io import BytesIO
    only_staff(request)
    sample=get_object_or_404(Sample,pk=pk)
    buf=BytesIO()
    Code128(sample.code,writer=SVGWriter()).write(buf,options={'write_text':True})
    from django.http import HttpResponse
    response=HttpResponse(buf.getvalue(),content_type='image/svg+xml')
    response['X-Content-Type-Options']='nosniff'
    return response

@login_required
@require_POST
def simulate_result(request,pk):
    from django.core.files.base import ContentFile
    from .management.commands.demo import demo_pdf
    only_staff(request)
    with transaction.atomic():
        exam=get_object_or_404(Exam.objects.select_for_update(),pk=pk,sample__stage='processing',released_at__isnull=True,report='')
        exam.report.save('simulado.pdf',ContentFile(demo_pdf()),save=True)
        Activity.objects.create(actor=request.user,exam=exam,action='SIMULACAO')
    messages.success(request,'Resultado fictício recebido. Exige conferência antes de liberar.')
    return redirect('validation')

@never_cache
@login_required
def validation(request):
    only_staff(request)
    exams=Exam.objects.select_related('patient','sample__attendance').filter(released_at__isnull=True).exclude(report='').order_by('-sample__attendance__urgent','-id')
    return render(request,'portal/validation.html',{'exams':exams[:200],'section':'validation'})
