import os
import django
from django.test import Client

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ardropify_core.settings')
django.setup()

def run_tests():
    client = Client(SERVER_NAME='localhost')
    urls_to_test = [
        '/',
        '/products/',
        '/login/',
        '/signup/',
        '/forgot-password/',
        '/cart/',
        '/dashboard/',
    ]
    
    print("Running URL Health Checks...")
    errors = 0
    for url in urls_to_test:
        response = client.get(url)
        print(f"{url} -> {response.status_code}")
        if response.status_code >= 500:
            errors += 1
            print(f"ERROR: Server error at {url}")
            
    if errors == 0:
        print("SUCCESS: All major pages returned successful status codes (no 500 errors).")
    else:
        print(f"FAILED: Found {errors} pages with server errors.")

if __name__ == '__main__':
    run_tests()
