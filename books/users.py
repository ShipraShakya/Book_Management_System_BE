"""Sample in-memory users for authentication"""
USERS = {
    'alice': {'password': 'alicepass', 'role': 'regular'},
    'charlie': {'password': 'charliepass', 'role': 'regular'},
    'bob': {'password': 'bobpass', 'role': 'admin'},
}

def authenticate(username, password):
    u = USERS.get(username)
    if not u:
        return None
    if u.get('password') == password:
        return {'username': username, 'role': u.get('role')}
    return None
