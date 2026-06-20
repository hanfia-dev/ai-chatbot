from supabase_client import supabase

def signup(email, password):
    return supabase.auth.sign_up({
        "email": email,
        "password": password
    })

def login(email, password):
    return supabase.auth.sign_in_with_password({
        "email": email,
        "password": password
    })

def get_user():
    return supabase.auth.get_user()

def logout():
    supabase.auth.sign_out()