#!/usr/bin/env python3
"""
Comprehensive backend API testing for Book Content Platform
Tests all endpoints: health check, upload, list works, get work details, search, delete
"""

import requests
import json
import os
from pathlib import Path
import time

# Configuration
BASE_URL = "https://docx-reader-pwa.preview.emergentagent.com/api"
SAMPLE_FILE = "/tmp/sample_book.docx"

def print_test_header(test_name):
    print(f"\n{'='*60}")
    print(f"🧪 TESTING: {test_name}")
    print(f"{'='*60}")

def print_result(success, message):
    status = "✅ PASS" if success else "❌ FAIL"
    print(f"{status}: {message}")
    return success

def test_health_check():
    """Test GET /api/ - Health check endpoint"""
    print_test_header("Health Check API")
    
    try:
        response = requests.get(f"{BASE_URL}/")
        
        if response.status_code == 200:
            data = response.json()
            if "message" in data and "Book Content Platform API" in data["message"]:
                return print_result(True, f"Health check successful: {data}")
            else:
                return print_result(False, f"Unexpected response format: {data}")
        else:
            return print_result(False, f"HTTP {response.status_code}: {response.text}")
            
    except Exception as e:
        return print_result(False, f"Request failed: {str(e)}")

def test_upload_docx():
    """Test POST /api/works/upload - Upload .docx file"""
    print_test_header("Upload DOCX File")
    
    try:
        if not os.path.exists(SAMPLE_FILE):
            return print_result(False, f"Sample file not found: {SAMPLE_FILE}")
        
        with open(SAMPLE_FILE, 'rb') as f:
            files = {'file': ('sample_book.docx', f, 'application/vnd.openxmlformats-officedocument.wordprocessingml.document')}
            response = requests.post(f"{BASE_URL}/works/upload", files=files)
        
        if response.status_code == 200:
            data = response.json()
            required_fields = ['id', 'name', 'language', 'sections_count', 'created_at']
            
            if all(field in data for field in required_fields):
                print_result(True, f"Upload successful - Work ID: {data['id']}")
                print(f"   📚 Work: {data['name']} ({data['language']})")
                print(f"   📊 Sections: {data['sections_count']}")
                return True, data['id']  # Return success and work_id
            else:
                return print_result(False, f"Missing required fields in response: {data}"), None
        else:
            return print_result(False, f"HTTP {response.status_code}: {response.text}"), None
            
    except Exception as e:
        return print_result(False, f"Upload failed: {str(e)}"), None

def test_get_works():
    """Test GET /api/works - List all works"""
    print_test_header("Get All Works")
    
    try:
        response = requests.get(f"{BASE_URL}/works")
        
        if response.status_code == 200:
            data = response.json()
            
            if isinstance(data, list):
                if len(data) > 0:
                    # Check first work structure
                    work = data[0]
                    required_fields = ['id', 'name', 'language', 'sections_count', 'created_at']
                    
                    if all(field in work for field in required_fields):
                        print_result(True, f"Found {len(data)} works")
                        for i, w in enumerate(data[:3]):  # Show first 3 works
                            print(f"   {i+1}. {w['name']} ({w['language']}) - {w['sections_count']} sections")
                        return True
                    else:
                        return print_result(False, f"Work missing required fields: {work}")
                else:
                    return print_result(True, "No works found (empty list)")
            else:
                return print_result(False, f"Expected list, got: {type(data)}")
        else:
            return print_result(False, f"HTTP {response.status_code}: {response.text}")
            
    except Exception as e:
        return print_result(False, f"Request failed: {str(e)}")

def test_get_work_detail(work_id):
    """Test GET /api/works/{id} - Get work details"""
    print_test_header("Get Work Details")
    
    if not work_id:
        return print_result(False, "No work_id provided (upload may have failed)")
    
    try:
        response = requests.get(f"{BASE_URL}/works/{work_id}")
        
        if response.status_code == 200:
            data = response.json()
            required_fields = ['id', 'name', 'language', 'sections', 'created_at']
            
            if all(field in data for field in required_fields):
                print_result(True, f"Work details retrieved successfully")
                print(f"   📚 Work: {data['name']} ({data['language']})")
                print(f"   📊 Sections: {len(data['sections'])}")
                
                # Validate sections structure
                for i, section in enumerate(data['sections'][:2]):  # Check first 2 sections
                    if 'title' in section and 'entries' in section:
                        print(f"   📖 Section {i+1}: '{section['title']}' with {len(section['entries'])} entries")
                    else:
                        return print_result(False, f"Section missing required fields: {section}")
                
                return True
            else:
                return print_result(False, f"Missing required fields in response: {data}")
        elif response.status_code == 404:
            return print_result(False, f"Work not found with ID: {work_id}")
        else:
            return print_result(False, f"HTTP {response.status_code}: {response.text}")
            
    except Exception as e:
        return print_result(False, f"Request failed: {str(e)}")

def test_search_content():
    """Test GET /api/search?q={query} - Search content"""
    print_test_header("Search Content")
    
    # Test 1: Search for existing content
    try:
        response = requests.get(f"{BASE_URL}/search", params={'q': 'fichee'})
        
        if response.status_code == 200:
            data = response.json()
            
            if 'results' in data and 'count' in data:
                if data['count'] > 0:
                    print_result(True, f"Found {data['count']} results for 'fichee'")
                    # Show first result
                    if len(data['results']) > 0:
                        result = data['results'][0]
                        print(f"   📚 Work: {result.get('work_name', 'N/A')}")
                        print(f"   📖 Section: {result.get('section_title', 'N/A')}")
                        print(f"   📝 Entry: {result.get('entry', {}).get('title', 'N/A')}")
                else:
                    print_result(True, "No results found for 'fichee' (may be expected)")
            else:
                return print_result(False, f"Invalid search response format: {data}")
        else:
            return print_result(False, f"HTTP {response.status_code}: {response.text}")
            
    except Exception as e:
        return print_result(False, f"Search request failed: {str(e)}")
    
    # Test 2: Search for non-existent content
    try:
        response = requests.get(f"{BASE_URL}/search", params={'q': 'xyz123'})
        
        if response.status_code == 200:
            data = response.json()
            
            if data['count'] == 0:
                return print_result(True, "Correctly returned no results for 'xyz123'")
            else:
                return print_result(False, f"Expected 0 results for 'xyz123', got {data['count']}")
        else:
            return print_result(False, f"HTTP {response.status_code}: {response.text}")
            
    except Exception as e:
        return print_result(False, f"Search request failed: {str(e)}")

def test_delete_work(work_id):
    """Test DELETE /api/works/{id} - Delete a work"""
    print_test_header("Delete Work")
    
    if not work_id:
        return print_result(False, "No work_id provided (upload may have failed)")
    
    try:
        # First, delete the work
        response = requests.delete(f"{BASE_URL}/works/{work_id}")
        
        if response.status_code == 200:
            data = response.json()
            if 'message' in data and 'deleted successfully' in data['message']:
                print_result(True, f"Work deleted successfully: {data['message']}")
                
                # Verify deletion by trying to get the work (should return 404)
                time.sleep(1)  # Small delay to ensure deletion is processed
                verify_response = requests.get(f"{BASE_URL}/works/{work_id}")
                
                if verify_response.status_code == 404:
                    return print_result(True, "Verified: Work no longer exists (404 as expected)")
                else:
                    return print_result(False, f"Work still exists after deletion: HTTP {verify_response.status_code}")
            else:
                return print_result(False, f"Unexpected delete response: {data}")
        elif response.status_code == 404:
            return print_result(False, f"Work not found for deletion: {work_id}")
        else:
            return print_result(False, f"HTTP {response.status_code}: {response.text}")
            
    except Exception as e:
        return print_result(False, f"Delete request failed: {str(e)}")

def test_upload_validation():
    """Test upload validation for non-.docx files"""
    print_test_header("Upload Validation")
    
    try:
        # Create a fake .txt file to test validation
        fake_file_content = b"This is not a .docx file"
        files = {'file': ('test.txt', fake_file_content, 'text/plain')}
        response = requests.post(f"{BASE_URL}/works/upload", files=files)
        
        if response.status_code == 400:
            data = response.json()
            if 'detail' in data and 'Only .docx files are supported' in data['detail']:
                return print_result(True, "Correctly rejected non-.docx file")
            else:
                return print_result(False, f"Wrong error message: {data}")
        else:
            return print_result(False, f"Should have rejected non-.docx file, got HTTP {response.status_code}")
            
    except Exception as e:
        return print_result(False, f"Validation test failed: {str(e)}")

def run_all_tests():
    """Run all backend API tests in sequence"""
    print("🚀 Starting comprehensive backend API testing...")
    print(f"📍 Base URL: {BASE_URL}")
    
    results = []
    work_id = None
    
    # Test 1: Health Check
    results.append(test_health_check())
    
    # Test 2: Upload Validation
    results.append(test_upload_validation())
    
    # Test 3: Upload DOCX
    upload_success, work_id = test_upload_docx()
    results.append(upload_success)
    
    # Test 4: Get All Works
    results.append(test_get_works())
    
    # Test 5: Get Work Details (needs work_id from upload)
    results.append(test_get_work_detail(work_id))
    
    # Test 6: Search Content
    results.append(test_search_content())
    
    # Test 7: Delete Work (needs work_id from upload)
    results.append(test_delete_work(work_id))
    
    # Summary
    print(f"\n{'='*60}")
    print("📊 TEST SUMMARY")
    print(f"{'='*60}")
    
    passed = sum(results)
    total = len(results)
    
    print(f"✅ Passed: {passed}/{total}")
    print(f"❌ Failed: {total - passed}/{total}")
    
    if passed == total:
        print("🎉 ALL TESTS PASSED! Backend APIs are working correctly.")
    else:
        print("⚠️  Some tests failed. Check the details above.")
    
    return passed == total

if __name__ == "__main__":
    success = run_all_tests()
    exit(0 if success else 1)