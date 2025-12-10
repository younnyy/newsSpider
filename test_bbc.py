import requests
import json

url = "https://www.bbc.com/search?q=China"
headers = {
    'User-Agent': "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    'Accept': '*/*',
}

print(f"Testing {url}...")
try:
    # Use Session to handle cookies/redirects
    s = requests.Session()
    response = s.get(url, headers=headers, timeout=10, allow_redirects=True)
    
    print(f"Status Code: {response.status_code}")
    print(f"Redirect History: {[r.status_code for r in response.history]}")
    print(f"Torn URLs: {[r.url for r in response.history]}")
    print(f"Final URL: {response.url}")
    
    if response.status_code == 200:
        print("Success!")
        if "__NEXT_DATA__" in response.text:
            print("Found __NEXT_DATA__")
        else:
            print("No NEXT_DATA found")
    else:
        print("Failed.")
        print(response.text[:500])

except Exception as e:
    print(f"Error: {e}")
