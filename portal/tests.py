from django.test import TestCase,override_settings
from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile
from django.urls import reverse
from django.utils import timezone
from tempfile import TemporaryDirectory
from datetime import date
from .models import Exam,Activity
from .management.commands.demo import demo_pdf

class AccessTests(TestCase):
    def setUp(self):
        self.tmp=TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.settings=override_settings(MEDIA_ROOT=self.tmp.name); self.settings.enable(); self.addCleanup(self.settings.disable)
        U=get_user_model(); self.a=U.objects.create_user('a',password='abc'); self.b=U.objects.create_user('b',password='abc'); self.staff=U.objects.create_user('staff',password='abc',is_staff=True)
        self.exam=Exam.objects.create(patient=self.a,name='Teste',protocol='T1',collection_date=timezone.localdate()); self.exam.report.save('a.pdf',ContentFile(demo_pdf()))
    def test_requires_login(self):
        self.assertEqual(self.client.get(reverse('download',args=[self.exam.pk])).status_code,302)
    def test_pending_and_cross_patient_denied(self):
        self.client.force_login(self.a); self.assertEqual(self.client.get(reverse('download',args=[self.exam.pk])).status_code,404)
        self.exam.released_at=timezone.now(); self.exam.save()
        self.client.force_login(self.b); self.assertEqual(self.client.get(reverse('download',args=[self.exam.pk])).status_code,404)
    def test_release_permissions_and_download(self):
        self.client.force_login(self.a); self.assertEqual(self.client.post(reverse('release',args=[self.exam.pk])).status_code,403)
        self.client.force_login(self.staff); self.assertEqual(self.client.get(reverse('release',args=[self.exam.pk])).status_code,405); self.assertEqual(self.client.post(reverse('release',args=[self.exam.pk])).status_code,302)
        self.client.force_login(self.a); response=self.client.get(reverse('download',args=[self.exam.pk])); self.assertEqual(response.status_code,200); self.assertTrue(b''.join(response.streaming_content).startswith(b'%PDF-')); response.close(); self.assertEqual(Activity.objects.filter(action='DOWNLOAD').count(),1)
    def test_patient_dashboard_and_staff_dashboard(self):
        self.client.force_login(self.a); self.assertContains(self.client.get(reverse('patient')),'Teste'); self.assertEqual(self.client.get(reverse('staff')).status_code,403)
        self.client.force_login(self.staff); self.assertContains(self.client.get(reverse('staff')),'Teste')
    def test_cross_patient_dashboard_and_private_media(self):
        self.exam.released_at=timezone.now(); self.exam.save()
        self.client.force_login(self.b)
        self.assertNotContains(self.client.get(reverse('patient')),self.exam.protocol)
        self.assertEqual(self.client.get(reverse('download',args=[self.exam.pk])).status_code,404)
        self.assertEqual(self.client.get(self.exam.report.url).status_code,404)
        self.assertEqual(self.client.get(reverse('patient_detail',args=[self.a.pk])).status_code,403)
        self.assertFalse(Activity.objects.filter(actor=self.b,action='DOWNLOAD').exists())
    def test_staff_history_and_filters(self):
        from datetime import timedelta
        old=Exam.objects.create(patient=self.b,name='Antigo',protocol='OLD-1',collection_date=timezone.localdate()-timedelta(days=2))
        self.client.force_login(self.staff)
        self.assertNotContains(self.client.get(reverse('staff')),'OLD-1')
        self.assertContains(self.client.get(reverse('staff'),{'period':'all'}),'OLD-1')
        self.assertContains(self.client.get(reverse('staff'),{'period':'date','date':old.collection_date.isoformat()}),'OLD-1')
        self.assertNotContains(self.client.get(reverse('staff'),{'period':'all','q':'OLD-1'}),'T1')
        self.assertContains(self.client.get(reverse('patient_detail',args=[self.b.pk])),'OLD-1')
    def test_attach_and_create_permissions(self):
        from django.core.files.uploadedfile import SimpleUploadedFile
        exam=Exam.objects.create(patient=self.a,name='Novo',protocol='NEW-1',collection_date=timezone.localdate())
        self.client.force_login(self.a)
        for route in ('new_exam','new_patient','patients','activity'):
            self.assertEqual(self.client.get(reverse(route)).status_code,403)
        self.assertEqual(self.client.get(reverse('attach',args=[exam.pk])).status_code,403)
        self.client.force_login(self.staff)
        response=self.client.post(reverse('attach',args=[exam.pk]),{'report':SimpleUploadedFile('demo.pdf',demo_pdf(),content_type='application/pdf')})
        self.assertEqual(response.status_code,302)
        exam.refresh_from_db(); self.assertTrue(exam.report); self.assertIsNone(exam.released_at)
        self.assertEqual(self.client.post(reverse('release',args=[exam.pk])).status_code,302)
        self.assertEqual(self.client.get(reverse('attach',args=[exam.pk])).status_code,404)
    def test_create_patient_and_collect(self):
        self.client.force_login(self.staff)
        r=self.client.post(reverse('new_patient'),{'first_name':'Nome Fictício','last_name':'Demo','username':'nova.demo','password1':'LabDemo!934521','password2':'LabDemo!934521'})
        self.assertEqual(r.status_code,302)
        user=get_user_model().objects.get(username='nova.demo')
        self.assertFalse(user.is_staff); self.assertTrue(user.check_password('LabDemo!934521'))
        r=self.client.post(reverse('new_exam'),{'patient':user.pk,'name':'Exame novo','protocol':'NOVO-1','collection_date':timezone.localdate().isoformat()})
        self.assertEqual(r.status_code,302)
        exam=Exam.objects.get(protocol='NOVO-1'); self.assertEqual(exam.patient,user); self.assertFalse(exam.report)
        self.assertTrue(Activity.objects.filter(exam=exam,action='CADASTRO').exists())

    def test_attendance_group_and_filters(self):
        from .models import Attendance, Sample
        data={'patient':self.a.pk,'unit':'UBS Demo Norte','urgent':'on','collection_date':timezone.localdate().isoformat(),'kind':'Sangue','exams':'Hemograma\nGlicemia','observations':'Nota interna de teste'}
        self.client.force_login(self.a)
        self.assertEqual(self.client.post(reverse('new_attendance'),data).status_code,403)
        self.client.force_login(self.staff)
        self.assertEqual(self.client.post(reverse('new_attendance'),data).status_code,302)
        a=Attendance.objects.get()
        s=Sample.objects.get(attendance=a)
        self.assertEqual(s.exams.count(),2)
        self.assertEqual(s.exams.filter(patient=self.a,released_at__isnull=True).count(),2)
        response=self.client.get(reverse('staff'),{'priority':'urgent','unit':'Norte'})
        self.assertContains(response,a.protocol)
        self.assertContains(response,'URGENTE')
        self.assertEqual(a.observations,'Nota interna de teste')
        self.assertContains(response,a.observations)
        self.assertContains(self.client.get(reverse('samples')),a.observations)
        self.assertNotContains(response,'T1')
        self.client.force_login(self.b)
        self.assertNotContains(self.client.get(reverse('patient')),a.protocol)
        self.client.force_login(self.a)
        self.assertNotContains(self.client.get(reverse('patient')),a.observations)

    def test_attendance_duplicate_names_rejected(self):
        from .models import Attendance
        self.client.force_login(self.staff)
        self.client.post(reverse('new_attendance'),{'patient':self.a.pk,'unit':'UBS Demo','collection_date':timezone.localdate().isoformat(),'kind':'Sangue','exams':'Hemograma\nhemograma'})
        self.assertFalse(Attendance.objects.exists())

    def test_full_sample_workflow(self):
        from .models import Attendance, Sample
        self.client.force_login(self.staff)
        data={'patient':self.a.pk,'unit':'UBS Demo','collection_date':timezone.localdate().isoformat(),'kind':'Sangue','exams':'Hemograma','extra_samples':'Urina | Urina tipo I; Urocultura'}
        self.assertEqual(self.client.post(reverse('new_attendance'),data).status_code,302)
        attendance=Attendance.objects.get()
        self.assertEqual(attendance.samples.count(),2)
        sample=attendance.samples.get(kind='Sangue')
        exam=sample.exams.get()
        self.assertEqual(sample.stage,'waiting')
        self.assertEqual(self.client.post(reverse('simulate_result',args=[exam.pk])).status_code,404)
        self.assertEqual(self.client.post(reverse('process_sample',args=[sample.pk])).status_code,404)
        self.assertContains(self.client.get(reverse('samples')),sample.code)
        self.assertEqual(self.client.get(reverse('sample_label',args=[sample.pk])).status_code,200)
        self.assertEqual(self.client.post(reverse('collect_sample',args=[sample.pk])).status_code,302)
        self.assertEqual(self.client.post(reverse('process_sample',args=[sample.pk])).status_code,302)
        self.assertEqual(self.client.post(reverse('simulate_result',args=[exam.pk])).status_code,302)
        self.assertContains(self.client.get(reverse('validation')),exam.protocol)
        exam.refresh_from_db(); self.assertIsNone(exam.released_at)
        self.client.force_login(self.a)
        self.assertEqual(self.client.get(reverse('download',args=[exam.pk])).status_code,404)
        self.assertEqual(self.client.get(reverse('sample_label',args=[sample.pk])).status_code,403)
        self.client.force_login(self.staff)
        self.assertEqual(self.client.post(reverse('release',args=[exam.pk])).status_code,302)
        self.client.force_login(self.a)
        response=self.client.get(reverse('download',args=[exam.pk])); self.assertEqual(response.status_code,200); response.close()

    @override_settings(EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend')
    def test_password_reset_token(self):
        from django.core import mail
        from django.contrib.auth.tokens import default_token_generator
        from django.utils.http import urlsafe_base64_encode
        from django.utils.encoding import force_bytes
        self.a.email='a@example.invalid'; self.a.save()
        self.assertEqual(self.client.post(reverse('password_reset'),{'email':self.a.email}).status_code,302)
        self.assertEqual(len(mail.outbox),1)
        token=default_token_generator.make_token(self.a)
        url=reverse('password_reset_confirm',args=[urlsafe_base64_encode(force_bytes(self.a.pk)),token])
        response=self.client.get(url)
        self.assertEqual(response.status_code,302)
        self.assertEqual(self.client.post(response.url,{'new_password1':'NovaSenha!9327','new_password2':'NovaSenha!9327'}).status_code,302)
        self.a.refresh_from_db(); self.assertTrue(self.a.check_password('NovaSenha!9327'))
        self.assertFalse(default_token_generator.check_token(self.a,token))
