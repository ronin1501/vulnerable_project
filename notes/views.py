import base64
import pickle
import json
from django.shortcuts import render, redirect
from django.http import HttpResponse, HttpResponseRedirect
from django.contrib.auth import login, authenticate
from django.contrib.auth.forms import UserCreationForm
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth.decorators import login_required
from django.db import connection
from django.http import JsonResponse
from .models import Note

@login_required
def index(request):
    search_query = request.GET.get('q', '')
    
    if search_query:
        # УЯЗВИМОСТЬ 1: SQL-инъекция (A03:2021 Injection)
        # Уязвимый запрос, который позволяет обойти проверку владельца (user_id) с помощью инъекции.
        notes = Note.objects.raw(f"SELECT * FROM notes_note WHERE user_id = {request.user.id} AND content LIKE '%%{search_query}%%'")
        
        # ИСПРАВЛЕНИЕ (закомментировано):
        # notes = Note.objects.filter(user=request.user, content__icontains=search_query)
    else:
        # Отображаем только заметки текущего пользователя
        notes = Note.objects.filter(user=request.user)

    # УЯЗВИМОСТЬ 5: Insecure Deserialization (A08:2021)
    # Настройки темы (cookie) загружаются через pickle, что позволяет выполнить произвольный код
    theme = 'light'
    if 'theme_prefs' in request.COOKIES:
        try:
            prefs_bytes = base64.b64decode(request.COOKIES['theme_prefs'])
            # Уязвимый код:
            prefs = pickle.loads(prefs_bytes)
            # ИСПРАВЛЕНИЕ (закомментировано):
            # prefs = json.loads(prefs_bytes.decode('utf-8'))
            
            theme = prefs.get('theme', 'light')
        except Exception:
            pass

    response = render(request, 'notes/index.html', {'notes': notes, 'theme': theme, 'query': search_query})
    
    # Установка дефолтной куки, если ее нет
    if 'theme_prefs' not in request.COOKIES:
        # Уязвимый код (использует pickle):
        default_prefs = base64.b64encode(pickle.dumps({'theme': 'light'})).decode('utf-8')
        # ИСПРАВЛЕНИЕ (закомментировано):
        # default_prefs = base64.b64encode(json.dumps({'theme': 'light'}).encode('utf-8')).decode('utf-8')
        
        response.set_cookie('theme_prefs', default_prefs)

    return response

# УЯЗВИМОСТЬ 2: CSRF 
# Отключена проверка CSRF (разрешено по условиям задания)
@csrf_exempt
# ИСПРАВЛЕНИЕ: удалить декоратор @csrf_exempt выше
@login_required
def add_note(request):
    if request.method == 'POST':
        content = request.POST.get('content', '')
        if content:
            Note.objects.create(user=request.user, content=content)
        return redirect('/')
    return render(request, 'notes/add.html')

@login_required
def delete_note(request, note_id):
    # УЯЗВИМОСТЬ 3: Broken Access Control (A01:2021) / IDOR
    # Любой авторизованный пользователь может удалить любую заметку, зная ее ID
    try:
        note = Note.objects.get(id=note_id)
        # ИСПРАВЛЕНИЕ (закомментировано):
        # note = Note.objects.get(id=note_id, user=request.user)
        
        note.delete()
    except Note.DoesNotExist:
        pass
    return redirect('/')

def register(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect('/')
    else:
        form = UserCreationForm()
    return render(request, 'registration/register.html', {'form': form})

# УЯЗВИМОСТЬ 4: Broken Access Control (A01:2021) / Forced Browsing
# Страница админ-панели доступна любому авторизованному пользователю, а не только персоналу (staff)
@login_required
def admin_panel(request):
    # ИСПРАВЛЕНИЕ (закомментировано):
    # if not request.user.is_staff:
    #     return HttpResponse("Доступ запрещен", status=403)
    return HttpResponse("<h1>СЕКРЕТНАЯ АДМИН ПАНЕЛЬ</h1><p>Здесь можно удалить базу данных.</p>")

# УЯЗВИМОСТЬ 5: Cryptographic Failures / Sensitive Data Exposure (A02:2021)
# Бэкап скачивается в открытом виде (без шифрования) и доступен всем, раскрывая секреты проекта.
def backup(request):
    # ИСПРАВЛЕНИЕ (закомментировано):
    # return HttpResponse("Бэкапы должны быть зашифрованы и недоступны через веб!", status=403)
    
    from django.conf import settings
    return JsonResponse({
        "status": "backup_complete",
        "exposed_secret_key": settings.SECRET_KEY,
        "message": "В реальном мире здесь были бы пароли и ключи API в открытом виде."
    })

