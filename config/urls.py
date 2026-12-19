from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import path
from portal import views
urlpatterns = [
    path('admin/',admin.site.urls),
    path('entrar/',auth_views.LoginView.as_view(template_name='portal/login.html'),name='login'),
    path('recuperar/',auth_views.PasswordResetView.as_view(template_name='portal/reset_form.html',email_template_name='portal/reset_email.txt',subject_template_name='portal/reset_subject.txt'),name='password_reset'),
    path('recuperar/enviado/',auth_views.PasswordResetDoneView.as_view(template_name='portal/reset_done.html'),name='password_reset_done'),
    path('recuperar/<uidb64>/<token>/',auth_views.PasswordResetConfirmView.as_view(template_name='portal/reset_confirm.html'),name='password_reset_confirm'),
    path('recuperar/concluido/',auth_views.PasswordResetCompleteView.as_view(template_name='portal/reset_complete.html'),name='password_reset_complete'),
    path('laboratorio/amostras/',views.samples,name='samples'),
    path('laboratorio/amostras/<int:pk>/coletar/',views.collect_sample,name='collect_sample'),
    path('laboratorio/amostras/<int:pk>/processar/',views.process_sample,name='process_sample'),
    path('laboratorio/amostras/<int:pk>/etiqueta/',views.sample_label,name='sample_label'),
    path('laboratorio/exames/<int:pk>/simular/',views.simulate_result,name='simulate_result'),
    path('laboratorio/validacao/',views.validation,name='validation'),
    path('sair/',auth_views.LogoutView.as_view(),name='logout'),
    path('',views.home,name='home'),
    path('paciente/',views.patient,name='patient'),
    path('laboratorio/',views.staff,name='staff'),
    path('laboratorio/atendimentos/novo/',views.new_attendance,name='new_attendance'),
    path('laboratorio/coletas/nova/',views.new_exam,name='new_exam'),
    path('laboratorio/pacientes/',views.patients,name='patients'),
    path('laboratorio/pacientes/novo/',views.new_patient,name='new_patient'),
    path('laboratorio/pacientes/<int:pk>/',views.patient_detail,name='patient_detail'),
    path('laboratorio/atividades/',views.activity,name='activity'),
    path('laboratorio/<int:pk>/anexar/',views.attach,name='attach'),
    path('laboratorio/<int:pk>/liberar/',views.release,name='release'),
    path('exame/<int:pk>/pdf/',views.download,name='download'),
]
