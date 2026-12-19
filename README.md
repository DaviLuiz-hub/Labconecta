# LabConecta

Protótipo independente de um portal laboratorial desenvolvido com assistência de IA em Python, Django e SQLite. A equipe cadastra pacientes, atendimentos e amostras e libera laudos. Pacientes consultam os próprios resultados. Projeto de demonstração local.

## Executar no Windows (PowerShell)

Com Python 3.12 instalado, abra o PowerShell na pasta que contém manage.py. Execute:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:DJANGO_SECRET_KEY = (.\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(50))")
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py createsuperuser
.\.venv\Scripts\python.exe manage.py runserver
```

Abra http://127.0.0.1:8000/ e use a conta criada para explorar o fluxo da equipe. Use apenas dados fictícios. A variável de ambiente vale para a sessão atual do PowerShell. A recuperação de senha imprime o e-mail no console durante a demonstração.

## Testes

Com as dependências instaladas e a chave definida, execute `.\.venv\Scripts\python.exe manage.py test`.
