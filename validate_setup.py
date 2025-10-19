#!/usr/bin/env python3
"""
FactFinder AI Setup Validation Script
Checks dependencies, environment, and configuration before running the app.
"""

import sys
import os
import subprocess
from pathlib import Path

# Color codes for terminal output
GREEN = '\033[92m'
YELLOW = '\033[93m'
RED = '\033[91m'
BLUE = '\033[94m'
RESET = '\033[0m'
BOLD = '\033[1m'

def print_header(text):
    print(f"\n{BOLD}{BLUE}{'='*60}{RESET}")
    print(f"{BOLD}{BLUE}{text:^60}{RESET}")
    print(f"{BOLD}{BLUE}{'='*60}{RESET}\n")

def print_success(text):
    print(f"{GREEN}✓{RESET} {text}")

def print_warning(text):
    print(f"{YELLOW}⚠{RESET} {text}")

def print_error(text):
    print(f"{RED}✗{RESET} {text}")

def print_info(text):
    print(f"{BLUE}ℹ{RESET} {text}")

def check_python_version():
    """Check if Python version is 3.8+"""
    print_header("Checking Python Version")
    version = sys.version_info
    if version.major == 3 and version.minor >= 8:
        print_success(f"Python {version.major}.{version.minor}.{version.micro} detected")
        return True
    else:
        print_error(f"Python {version.major}.{version.minor}.{version.micro} detected - requires Python 3.8+")
        return False

def check_required_packages():
    """Check if required packages are installed"""
    print_header("Checking Required Packages")
    # Map package names to their import names
    required_packages = {
        'fastapi': 'fastapi',
        'uvicorn': 'uvicorn',
        'httpx': 'httpx',
        'pydantic': 'pydantic',
        'python-dotenv': 'dotenv',
        'ddgs': 'ddgs',
        'trafilatura': 'trafilatura',
        'beautifulsoup4': 'bs4',
        'tiktoken': 'tiktoken',
        'tenacity': 'tenacity',
        'numpy': 'numpy',
        'scikit-learn': 'sklearn',
        'orjson': 'orjson',
        'streamlit': 'streamlit',
        'pytest': 'pytest'
    }
    
    missing_packages = []
    for package_name, import_name in required_packages.items():
        try:
            __import__(import_name)
            print_success(f"{package_name}")
        except ImportError:
            print_error(f"{package_name} - NOT INSTALLED")
            missing_packages.append(package_name)
    
    if missing_packages:
        print_warning("\nMissing packages detected. Install with:")
        print(f"  pip install -r requirements.txt")
        return False
    return True

def check_project_structure():
    """Verify project directory structure"""
    print_header("Checking Project Structure")
    root = Path(__file__).parent
    
    required_dirs = [
        'backend/app',
        'backend/app/services',
        'frontend/static',
        'tests',
        'migrations',
        '.github/workflows'
    ]
    
    all_exist = True
    for dir_path in required_dirs:
        full_path = root / dir_path
        if full_path.exists():
            print_success(f"{dir_path}/")
        else:
            print_error(f"{dir_path}/ - MISSING")
            all_exist = False
    
    return all_exist

def check_environment_file():
    """Check if .env file exists and has proper structure"""
    print_header("Checking Environment Configuration")
    root = Path(__file__).parent
    env_file = root / '.env'
    env_example = root / '.env.example'
    
    if not env_example.exists():
        print_warning(".env.example not found - creating template")
        return False
    
    if not env_file.exists():
        print_warning(".env file not found")
        print_info("Copy .env.example to .env and configure your API keys:")
        print(f"  cp .env.example .env   (Unix/Mac)")
        print(f"  copy .env.example .env (Windows)")
        return False
    else:
        print_success(".env file exists")
        return True

def check_api_keys():
    """Check which API keys are configured"""
    print_header("Checking API Keys Configuration")
    from dotenv import load_dotenv
    load_dotenv()
    
    keys_to_check = {
        'OPENAI_API_KEY': 'OpenAI (for LLM synthesis and embeddings)',
        'GEMINI_API_KEY': 'Google Gemini (for LLM synthesis)',
        'TAVILY_API_KEY': 'Tavily (for enhanced search)',
        'SERPAPI_API_KEY': 'SerpAPI (for enhanced search)',
        'QDRANT_URL': 'Qdrant (for vector search)',
        'PINECONE_API_KEY': 'Pinecone (for vector search)',
        'PG_DSN': 'PostgreSQL (for metadata logging)'
    }
    
    configured = []
    not_configured = []
    
    for key, description in keys_to_check.items():
        value = os.getenv(key)
        if value and value.strip():
            print_success(f"{description}")
            configured.append(key)
        else:
            print_info(f"{description} - not configured (optional)")
            not_configured.append(key)
    
    if not configured:
        print_warning("\nNo API keys configured - app will run with limited functionality:")
        print_info("  • Basic DuckDuckGo search only")
        print_info("  • Extractive summarization only")
        print_info("  • No semantic/vector search")
        print_info("  • No metadata logging")
    
    return True

def check_port_availability():
    """Check if default port 8000 is available"""
    print_header("Checking Port Availability")
    import socket
    
    port = 8000
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        sock.bind(('127.0.0.1', port))
        sock.close()
        print_success(f"Port {port} is available")
        return True
    except OSError:
        print_warning(f"Port {port} is already in use")
        print_info(f"Use a different port: uvicorn backend.app.main:app --port 8001")
        return True  # Not a fatal error

def run_basic_tests():
    """Run a quick smoke test"""
    print_header("Running Basic Tests")
    try:
        result = subprocess.run(
            [sys.executable, '-m', 'pytest', '-q', '--maxfail=1', '-x'],
            capture_output=True,
            text=True,
            timeout=60
        )
        if result.returncode == 0:
            print_success("All tests passed")
            return True
        else:
            print_error("Some tests failed")
            print(result.stdout)
            return False
    except subprocess.TimeoutExpired:
        print_error("Tests timed out")
        return False
    except Exception as e:
        print_warning(f"Could not run tests: {e}")
        return False

def print_next_steps():
    """Print instructions for running the app"""
    print_header("Next Steps")
    print(f"{BOLD}To start the backend:{RESET}")
    print(f"  python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000\n")
    
    print(f"{BOLD}To start the Streamlit frontend:{RESET}")
    print(f"  streamlit run frontend/app.py\n")
    
    print(f"{BOLD}To access the static frontend:{RESET}")
    print(f"  Open: http://127.0.0.1:8000\n")
    
    print(f"{BOLD}To run tests:{RESET}")
    print(f"  python -m pytest -q\n")
    
    print(f"{BOLD}To run with integration tests:{RESET}")
    print(f"  RUN_INTEGRATION=1 python -m pytest -q  (Unix/Mac)")
    print(f"  $env:RUN_INTEGRATION=\"1\"; python -m pytest -q  (Windows PowerShell)\n")

def main():
    """Run all validation checks"""
    print(f"\n{BOLD}{BLUE}FactFinder AI - Setup Validation{RESET}\n")
    
    checks = [
        ("Python Version", check_python_version),
        ("Required Packages", check_required_packages),
        ("Project Structure", check_project_structure),
        ("Environment File", check_environment_file),
        ("API Keys", check_api_keys),
        ("Port Availability", check_port_availability),
    ]
    
    results = []
    for name, check_func in checks:
        try:
            result = check_func()
            results.append((name, result))
        except Exception as e:
            print_error(f"Error during {name} check: {e}")
            results.append((name, False))
    
    # Run tests only if all critical checks pass
    critical_checks = results[:3]  # Python, Packages, Structure
    if all(r[1] for r in critical_checks):
        try:
            test_result = run_basic_tests()
            results.append(("Basic Tests", test_result))
        except Exception as e:
            print_warning(f"Skipping tests: {e}")
    
    # Summary
    print_header("Validation Summary")
    passed = sum(1 for _, r in results if r)
    total = len(results)
    
    for name, result in results:
        if result:
            print_success(f"{name}")
        else:
            print_error(f"{name}")
    
    print(f"\n{BOLD}Results: {passed}/{total} checks passed{RESET}\n")
    
    if passed == total:
        print_success("All checks passed! Your setup is ready.")
        print_next_steps()
        return 0
    elif passed >= total - 2:
        print_warning("Setup is mostly ready with minor issues.")
        print_next_steps()
        return 0
    else:
        print_error("Setup has critical issues. Please fix them before running.")
        return 1

if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print(f"\n\n{YELLOW}Validation interrupted by user{RESET}")
        sys.exit(1)
