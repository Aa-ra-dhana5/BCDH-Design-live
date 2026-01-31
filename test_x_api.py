#!/usr/bin/env python3
"""Test X API with Bearer Token only"""

import os
import requests

# Load credentials from .env manually
env_path = os.path.join(os.path.dirname(__file__), '.env')
credentials = {}
if os.path.exists(env_path):
    with open(env_path) as f:
        for line in f:
            line = line.strip()
            if '=' in line and not line.startswith('#'):
                key, value = line.split('=', 1)
                credentials[key.strip()] = value.strip()

bearer_token = credentials.get('TWITTER_BEARER_TOKEN')

print("=" * 50)
print("X API Test (Bearer Token)")
print("=" * 50)
print(f"Bearer Token: {bearer_token[:30]}..." if bearer_token else "Bearer Token: MISSING")

if not bearer_token:
    print("No bearer token found!")
    exit(1)

base_url = "https://api.twitter.com/2"
headers = {"Authorization": f"Bearer {bearer_token}"}

# Test 1: Get user by username
print("\n--- Test 1: Lookup User ---")
try:
    username = "bryzant"  # Change this to your X username
    url = f"{base_url}/users/by/username/{username}?user.fields=public_metrics"
    response = requests.get(url, headers=headers)
    print(f"Status: {response.status_code}")
    print(f"Response: {response.text[:500]}")
except Exception as e:
    print(f"Error: {e}")

# Test 2: Search recent tweets
print("\n--- Test 2: Search Posts ---")
try:
    url = f"{base_url}/tweets/search/recent?query=AI&max_results=10"
    response = requests.get(url, headers=headers)
    print(f"Status: {response.status_code}")
    print(f"Response: {response.text[:500]}")
except Exception as e:
    print(f"Error: {e}")

print("\n" + "=" * 50)
