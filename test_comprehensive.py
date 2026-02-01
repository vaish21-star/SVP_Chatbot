import sys
import json
import time
import threading
import urllib.request
import urllib.parse
from http.cookiejar import CookieJar

# Start server in background
from app import app

def run_server():
    app.run(use_reloader=False, port=5001, debug=False)

thread = threading.Thread(target=run_server, daemon=True)
thread.start()
time.sleep(2)

# Test with cookies
cookie_jar = CookieJar()
opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cookie_jar))

try:
    # 1. Login
    print("1. Testing login...")
    login_data = urllib.parse.urlencode({'email': 'test@svp.com', 'password': 'testpass'}).encode()
    login_resp = opener.open(urllib.request.Request('http://localhost:5001/', data=login_data))
    print(f"   ✓ Login successful (status {login_resp.status})")
    
    # 2. Test greeting
    print("\n2. Testing greeting...")
    msg_data = json.dumps({'message': 'hello'}).encode()
    msg_req = urllib.request.Request(
        'http://localhost:5001/ask', 
        data=msg_data, 
        headers={'Content-Type': 'application/json'}
    )
    msg_resp = opener.open(msg_req).read().decode()
    msg_result = json.loads(msg_resp)
    print(f"   ✓ Bot reply: {msg_result['reply'][:60]}...")
    
    # 3. Test photos
    print("\n3. Testing photo request...")
    photo_data = json.dumps({'message': 'show campus photos'}).encode()
    photo_req = urllib.request.Request(
        'http://localhost:5001/ask', 
        data=photo_data, 
        headers={'Content-Type': 'application/json'}
    )
    photo_resp = opener.open(photo_req).read().decode()
    photo_result = json.loads(photo_resp)
    
    if 'photos' in photo_result and photo_result['photos']:
        print(f"   ✓ Photos found: {len(photo_result['photos'])} photo(s)")
        for i, photo in enumerate(photo_result['photos'][:2]):
            print(f"     Photo {i+1}: {photo['category']}")
    else:
        print(f"   ⚠ No photos returned")
        print(f"   Response: {photo_result}")
        
    print("\n✓ All tests completed!")
    
except Exception as e:
    print(f"\n✗ Error: {type(e).__name__}: {e}")
    import traceback
    traceback.print_exc()
