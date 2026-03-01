import os
import sys
from pathlib import Path

# Add the project root to sys.path so we can import app modules
sys.path.insert(0, str(Path(__file__).parent))

from app.integrations.supabase_client import supabase_client

def test_supabase():
    print("Testing Supabase Connection...")
    
    # Test 1: Try a fake login to see if the server responds with a 400 (Bad Request)
    # This means the API key is valid, but the credentials are wrong.
    # If the API key was invalid, it would return a 401 Unauthorized or 403 Forbidden.
    try:
        print("Attempting to authenticate with dummy credentials...")
        supabase_client.login('nonexistent@example.com', 'fakepassword123')
    except Exception as e:
        error_str = str(e)
        if "400" in error_str and "invalid_credentials" in error_str:
            print("✅ Connection is working! The server rejected the fake login as expected, proving the API key is valid.")
        elif "401" in error_str or "403" in error_str:
            print("❌ Authentication failed due to invalid API key. Please check your Supabase Anon Key in .env.")
            print(f"Error details: {e}")
            return
        else:
            print(f"⚠️ Unexpected error during authentication test: {e}")

if __name__ == "__main__":
    test_supabase()
