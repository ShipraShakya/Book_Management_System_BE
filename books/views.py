import csv
import os
import time
from datetime import datetime, timedelta

import jwt
from django.conf import settings
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import csrf_exempt

from .users import authenticate


def make_token(username, role):
    payload = {
        'username': username,
        'role': role,
        'exp': datetime.utcnow() + timedelta(seconds=getattr(settings, 'JWT_EXP_DELTA_SECONDS', 3600))
    }
    token = jwt.encode(payload, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)
    if isinstance(token, bytes):
        token = token.decode('utf-8')
    return token


def decode_token(token):
    try:
        payload = jwt.decode(token, settings.JWT_SECRET, algorithms=[settings.JWT_ALGORITHM])
        return payload
    except jwt.ExpiredSignatureError:
        return None
    except Exception:
        return None


def jwt_required(required_role=None):
    def decorator(func):
        def wrapper(request, *args, **kwargs):
            auth = request.META.get('HTTP_AUTHORIZATION', '')
            if not auth.startswith('Bearer '):
                return JsonResponse({'error': 'Authorization header missing or invalid'}, status=401)
            token = auth.split(' ', 1)[1]
            payload = decode_token(token)
            if not payload:
                return JsonResponse({'error': 'Invalid or expired token'}, status=401)
            role = payload.get('role')
            if required_role and role != required_role:
                return JsonResponse({'error': 'Forbidden: insufficient privileges'}, status=403)
            request.user_payload = payload
            return func(request, *args, **kwargs)

        return wrapper

    return decorator


def data_file(path_name):
    return os.path.join(settings.BASE_DIR, 'data', path_name)


def read_books(include_admin=False):
    books = []
    regular_path = data_file('regularUser.csv')
    if os.path.exists(regular_path):
        with open(regular_path, newline='', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                books.append(row)
    if include_admin:
        admin_path = data_file('adminUser.csv')
        if os.path.exists(admin_path):
            with open(admin_path, newline='', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    books.append(row)
    return books


@csrf_exempt
@require_http_methods(['POST'])
def login_view(request):
    try:
        import json
        body = json.loads(request.body.decode('utf-8') or '{}')
        username = body.get('username')
        password = body.get('password')
    except Exception:
        return JsonResponse({'error': 'Invalid JSON'}, status=400)
    if not username or not password:
        return JsonResponse({'error': 'Missing credentials'}, status=400)
    user = authenticate(username, password)
    if not user:
        return JsonResponse({'error': 'Invalid username or password'}, status=401)
    token = make_token(user['username'], user['role'])
    return JsonResponse({'token': token, 'role': user['role']})


@require_http_methods(['GET'])
@jwt_required()
def home_view(request):
    role = request.user_payload.get('role')
    include_admin = role == 'admin'
    books = read_books(include_admin=include_admin)
    return JsonResponse({'books': books})


@csrf_exempt
@require_http_methods(['POST'])
@jwt_required(required_role='admin')
def add_book_view(request):
    try:
        import json
        body = json.loads(request.body.decode('utf-8') or '{}')
        book_name = body.get('book_name')
        author = body.get('author')
        year = body.get('year')
    except Exception:
        return JsonResponse({'error': 'Invalid JSON'}, status=400)
    if not isinstance(book_name, str) or not isinstance(author, str):
        return JsonResponse({'error': 'Book Name and Author must be strings'}, status=400)
    try:
        year_int = int(year)
        current_year = datetime.utcnow().year
        if year_int < 1000 or year_int > current_year:
            raise ValueError()
    except Exception:
        return JsonResponse({'error': 'Publication year must be a valid year number'}, status=400)
    regular_path = data_file('regularUser.csv')
    file_exists = os.path.exists(regular_path)
    write_header = not file_exists
    # append
    with open(regular_path, 'a', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=['name', 'author', 'year'])
        if write_header:
            writer.writeheader()
        writer.writerow({'name': book_name, 'author': author, 'year': str(year_int)})
    return JsonResponse({'status': 'book added'})


@csrf_exempt
@require_http_methods(['DELETE'])
@jwt_required(required_role='admin')
def delete_book_view(request):
    try:
        import json
        body = json.loads(request.body.decode('utf-8') or '{}')
        book_name = body.get('book_name')
    except Exception:
        return JsonResponse({'error': 'Invalid JSON'}, status=400)
    if not isinstance(book_name, str) or not book_name.strip():
        return JsonResponse({'error': 'Book name must be a non-empty string'}, status=400)
    regular_path = data_file('regularUser.csv')
    if not os.path.exists(regular_path):
        return JsonResponse({'error': 'No books file present'}, status=400)
    # read all rows
    with open(regular_path, newline='', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        rows = [row for row in reader]
    # perform case-insensitive match and remove matching rows
    target = book_name.strip().lower()
    new_rows = []
    deleted_count = 0
    for r in rows:
        name = (r.get('name') or '').strip()
        if name.lower() == target:
            deleted_count += 1
        else:
            new_rows.append(r)
    if deleted_count == 0:
        return JsonResponse({'error': 'Book not found'}, status=404)
    # write back updated rows
    # write to temp file first then replace to avoid data loss
    tmp_path = regular_path + '.tmp'
    with open(tmp_path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=['name', 'author', 'year'])
        writer.writeheader()
        for r in new_rows:
            writer.writerow({'name': r.get('name', ''), 'author': r.get('author', ''), 'year': r.get('year', '')})
    os.replace(tmp_path, regular_path)
    return JsonResponse({'status': 'book deleted', 'deleted': deleted_count})
