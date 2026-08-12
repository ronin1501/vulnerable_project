from django.shortcuts import render, redirect
from django.http import HttpResponse, HttpResponseForbidden
from django.contrib.auth.decorators import login_required
from django.views.decorators.csrf import csrf_exempt
from django.db import connection
from .models import Message, Profile

def index(request):
    # FLAW 1: Injection (SQL Injection)
    # Using raw SQL string formatting makes it vulnerable to SQLi
    query = request.GET.get('q', '')
    if query:
        with connection.cursor() as cursor:
            # Vulnerable query
            cursor.execute(f"SELECT id, text, is_private, owner_id FROM core_message WHERE text LIKE '%{query}%'")
            messages_data = cursor.fetchall()
            messages = [{'id': row[0], 'text': row[1]} for row in messages_data]
            
        # FIX 1: Use Django ORM or parameterized queries
        # messages = Message.objects.filter(text__icontains=query)
    else:
        messages = Message.objects.all()

    # FLAW 3: XSS is in the template (using |safe)
    return render(request, 'core/index.html', {'messages': messages, 'query': query})

@login_required
def view_message(request, msg_id):
    # FLAW 2: Broken Access Control (IDOR)
    # The view fetches the message by ID but does not check if the user is authorized to view it if it's private
    try:
        msg = Message.objects.get(id=msg_id)
    except Message.DoesNotExist:
        return HttpResponse("Message not found", status=404)
        
    # FIX 2: Check authorization
    # if msg.is_private and msg.owner != request.user:
    #     return HttpResponseForbidden("You are not allowed to view this message.")
        
    return render(request, 'core/message.html', {'message': msg})

# FLAW 5: Security Misconfiguration (CSRF Disabled)
# Disabling CSRF protection allows Cross-Site Request Forgery attacks on state-changing actions
@csrf_exempt
@login_required
def delete_message(request, msg_id):
    if request.method == 'POST':
        try:
            msg = Message.objects.get(id=msg_id, owner=request.user)
            msg.delete()
        except Message.DoesNotExist:
            pass
    return redirect('index')

# FIX 5: Remove @csrf_exempt and rely on Django's built-in CSRF middleware
# @login_required
# def delete_message_fixed(request, msg_id):
#     if request.method == 'POST':
#         try:
#             msg = Message.objects.get(id=msg_id, owner=request.user)
#             msg.delete()
#         except Message.DoesNotExist:
#             pass
#     return redirect('index')

@login_required
def update_profile(request):
    profile, created = Profile.objects.get_or_create(user=request.user)
    if request.method == 'POST':
        pin = request.POST.get('pin')
        # FLAW 4: Cryptographic Failures
        # Storing sensitive data (PIN) in plaintext
        profile.secret_pin = pin
        profile.save()
        
        # FIX 4: Hash the password before saving
        # from django.contrib.auth.hashers import make_password
        # profile.secret_pin = make_password(pin)
        # profile.save()
        return redirect('index')
    return render(request, 'core/profile.html', {'profile': profile})
