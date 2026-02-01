import sys
import json
import socket
import time
import urllib.request
from http.cookiejar import CookieJar

# Check if port is open
sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
result = sock.connect_ex(('127.0.0.1', 5000))
sock.close()

if result != 0:
    print("✗ Port 5000 not responding")
    sys.exit(1)

print("✓ Port 5000 is open")

# Create a cookie jar to maintain session
cookie_jar = CookieJar()
opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cookie_jar))

try:
    # First, try to login
    print("\n1. Attempting login...")
    login_data = urllib.parse.urlencode({'email': 'test@svp.com', 'password': 'testpass'}).encode('utf-8')
    login_req = urllib.request.Request(
        'http://localhost:5000/',
        data=login_data
    )
    login_resp = opener.open(login_req)
    print(f"   Login status: {login_resp.status}")
    
    # Now try /ask with photos request
    print("\n3. Calling /ask for photos...")
    photos_data = json.dumps({"message": "show photos"}).encode('utf-8')
    photos_req = urllib.request.Request(
        'http://localhost:5000/ask',
        data=photos_data,
        headers={'Content-Type': 'application/json'}
    )
    photos_resp = opener.open(photos_req)
    print(f"   Photos status: {photos_resp.status}")
    response_data = json.loads(photos_resp.read().decode())
    print(f"   Photos returned: {'photos' in response_data}")
    if 'photos' in response_data:
        print(f"   Number of photos: {len(response_data['photos'])}")
        if response_data['photos']:
            print(f"   First photo: {json.dumps(response_data['photos'][0], indent=6)}")
    print(f"   Response: {json.dumps(response_data, indent=4)}")
    
except Exception as e:
    print(f"Error: {type(e).__name__}: {e}")
    import traceback
    traceback.print_exc()

import urllib.parse
