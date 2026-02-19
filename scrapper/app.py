from flask import Flask, request, jsonify, session, render_template
import os
from flask_cors import CORS
import requests
from bs4 import BeautifulSoup
import base64
from io import BytesIO
import secrets
import uuid
import hashlib

app = Flask(__name__)
# Enable CORS for React frontend with credentials support
CORS(app, supports_credentials=True, origins = [
    "https://ranknest.in",
    "https://www.ranknest.in"
]
)
app.secret_key = os.environ.get('SECRET_KEY', secrets.token_hex(16))

# Configure session for CORS
app.config['SESSION_COOKIE_SAMESITE'] = 'None' if os.environ.get('FLASK_ENV') == 'production' else 'Lax'
app.config['SESSION_COOKIE_SECURE'] = os.environ.get('FLASK_ENV') == 'production'
app.config['SESSION_COOKIE_HTTPONLY'] = True
app.config['SESSION_PERMANENT'] = False
app.config['PERMANENT_SESSION_LIFETIME'] = 3600  # 1 hour session lifetime

BASE_URL = "https://examweb.ggsipu.ac.in/web"

# Store sessions globally
user_sessions = {}

class IPUScraper:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
    
    def get_captcha(self):
        """Fetch captcha image from the server"""
        try:
            response = self.session.get(f"{BASE_URL}/CaptchaServlet")
            if response.status_code == 200:
                # Convert image to base64 for displaying in HTML
                img_base64 = base64.b64encode(response.content).decode('utf-8')
                return img_base64
            return None
        except Exception as e:
            print(f"Error fetching captcha: {e}")
            return None
    
    def hash_password(self, password, salt):
        """Hash password using SHA-256 and Base64 encoding (mimicking client-side JavaScript)"""
        # Combine password and salt (captcha)
        combined = password + salt
        
        # SHA-256 hash
        hash_bytes = hashlib.sha256(combined.encode('utf-8')).digest()
        
        # Base64 encode
        hashed_password = base64.b64encode(hash_bytes).decode('utf-8')
        
        return hashed_password
    
    def fetch_all_results(self):
        """Fetch all semester results after successful login"""
        try:
            print("Fetching all semester results...")
            
            # Submit semester selection form with "ALL" option
            search_data = {
                'euno': '100',  # 100 = ALL semesters
                'searchMode': '2'
            }
            
            response = self.session.post(
                f"{BASE_URL}/student/searchProcess",
                data=search_data,
                allow_redirects=True
            )
            
            print(f"Results fetched. Status: {response.status_code}")
            return response
            
        except Exception as e:
            print(f"Error fetching results: {e}")
            return None
    
    def login_and_get_results(self, username, password, captcha):
        """Login to the portal and fetch results"""
        try:
            print(f"Attempting login for user: {username}")
            
            # Hash the password with captcha as salt (mimicking JavaScript hashPassword function)
            hashed_password = self.hash_password(password, captcha)
            print(f"Password hashed successfully")
            
            # Prepare login data with correct field names
            login_data = {
                'username': username,
                'passwd': hashed_password,  # Send hashed password
                'captcha': captcha
            }
            
            # Form action URL
            form_action = f"{BASE_URL}/Login"
            
            # Submit login form
            print(f"Submitting to: {form_action}")
            print(f"Form data: {login_data}")
            response = self.session.post(
                form_action,
                data=login_data,
                allow_redirects=True
            )
            print(f"Response status: {response.status_code}, URL: {response.url}")
            
            # Check if login was successful
            response_lower = response.text.lower()
            if "invalid" in response_lower or "incorrect" in response_lower or "error" in response_lower:
                # Try to extract specific error message
                error_soup = BeautifulSoup(response.text, 'html.parser')
                error_msg = error_soup.find(string=lambda text: text and ('invalid' in text.lower() or 'error' in text.lower()))
                if error_msg:
                    return {
                        'success': False,
                        'message': error_msg.strip()
                    }
                return {
                    'success': False,
                    'message': 'Invalid credentials or captcha. Please try again.'
                }
            
            # If we got redirected back to login page, authentication failed
            if 'login.jsp' in response.url:
                return {
                    'success': False,
                    'message': 'Login failed. Please check your credentials and try again.'
                }
            
            # If login successful, check if we need semester selection
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Check if semester selection form exists
            semester_form = soup.find('form', {'name': 'searchForm'})
            if semester_form:
                print("Login successful! Returning semester selection page.")
                
                # Return the actual HTML from university
                return {
                    'success': True,
                    'needs_semester_selection': True,
                    'message': 'Login successful!',
                    'html_content': response.text,  # Return full HTML from university
                    'data': {
                        'student_info': {},
                        'marks': [],
                        'semesters': []
                    }
                }
            
            # Extract relevant information from the page
            results_data = self.extract_results(soup, response.text)
            
            return {
                'success': True,
                'data': results_data,
                'html': response.text,
                'url': response.url
            }
            
        except Exception as e:
            import traceback
            print(f"Exception occurred: {str(e)}")
            print(traceback.format_exc())
            return {
                'success': False,
                'message': f'Error: {str(e)}'
            }
    
    def extract_results(self, soup, html):
        """Extract result information from the page"""
        results = {
            'student_info': {},
            'marks': [],
            'semesters': [],
            'raw_html': html
        }
        
        try:
            # Extract student name from navbar/header
            uname = soup.find('span', {'id': 'uname'})
            if uname:
                results['student_info']['University'] = uname.get_text(strip=True)
            
            # Look for student data in tables
            tables = soup.find_all('table')
            
            for table in tables:
                # Check if table has class that indicates result data
                table_class = table.get('class', [])
                
                # Extract all rows
                rows = table.find_all('tr')
                if len(rows) > 0:
                    # Try to identify table type
                    headers = []
                    first_row = rows[0]
                    header_cells = first_row.find_all(['th', 'td'])
                    headers = [cell.get_text(strip=True) for cell in header_cells]
                    
                    # Check if this is a marks/result table
                    is_result_table = any(keyword in ' '.join(headers).lower() 
                                        for keyword in ['subject', 'marks', 'grade', 'paper', 'code', 'credit'])
                    
                    if is_result_table:
                        # This is a result table
                        semester_data = {
                            'headers': headers,
                            'rows': []
                        }
                        
                        for row in rows[1:]:  # Skip header row
                            cells = row.find_all(['td', 'th'])
                            if cells:
                                row_data = [cell.get_text(strip=True) for cell in cells]
                                if any(row_data):  # Only add non-empty rows
                                    semester_data['rows'].append(row_data)
                        
                        if semester_data['rows']:
                            results['semesters'].append(semester_data)
                    else:
                        # This might be student info table
                        for row in rows:
                            cells = row.find_all(['td', 'th'])
                            if len(cells) >= 2:
                                key = cells[0].get_text(strip=True)
                                value = cells[1].get_text(strip=True)
                                if key and value and key not in results['student_info']:
                                    results['student_info'][key] = value
            
            # Also extract any data from dataContainer div
            data_container = soup.find('div', {'id': 'dataContainer'})
            if data_container:
                # Extract tables inside dataContainer
                container_tables = data_container.find_all('table')
                for table in container_tables:
                    rows = table.find_all('tr')
                    if rows:
                        table_data = []
                        for row in rows:
                            cells = row.find_all(['td', 'th'])
                            row_data = [cell.get_text(strip=True) for cell in cells]
                            if any(row_data):
                                table_data.append(row_data)
                        if table_data:
                            results['marks'].append(table_data)
        
        except Exception as e:
            print(f"Error parsing results: {e}")
            results['error'] = str(e)
        
        return results

# Routes
@app.route('/')
def index():
    """Serve the main HTML page"""
    return render_template('index.html')

@app.route('/api')
def api_info():
    """API info endpoint"""
    return jsonify({
        'message': 'Result  API',
        'version': '1.0',
        'endpoints': {
            'GET /get_captcha': 'Get captcha image (base64)',
            'POST /login': 'Login with username, password, captcha',
            'POST /fetch_semester_results': 'Fetch results for selected semester'
        }
    })

@app.route('/get_captcha')
def get_captcha():
    """Get captcha image"""
    # Get or create session ID
    if 'session_id' not in session:
        session['session_id'] = str(uuid.uuid4())
        print(f"Created new session_id: {session['session_id']}")
    
    session_id = session['session_id']
    print(f"Using session_id for captcha: {session_id}")
    
    # Create or reuse scraper instance for this session
    if session_id not in user_sessions:
        user_sessions[session_id] = IPUScraper()
        print(f"Created new scraper instance for session_id: {session_id}")
    
    scraper = user_sessions[session_id]
    captcha_img = scraper.get_captcha()
    
    if captcha_img:
        return jsonify({
            'success': True,
            'captcha': captcha_img,
            'session_id': session_id
        })
    return jsonify({
        'success': False,
        'message': 'Failed to load captcha'
    })

@app.route('/session_status')
def session_status():
    """Check session status for debugging"""
    has_session_id = 'session_id' in session
    session_id = session.get('session_id')
    has_scraper = session_id in user_sessions if session_id else False
    
    return jsonify({
        'has_session_id': has_session_id,
        'session_id': session_id,
        'has_scraper': has_scraper,
        'session_keys': list(session.keys()),
        'user_sessions_count': len(user_sessions)
    })

@app.route('/login', methods=['POST'])
def login():
    """Handle login and fetch results"""
    data = request.json
    username = data.get('username', '').strip()
    password = data.get('password', '').strip()
    captcha = data.get('captcha', '').strip()
    session_id = data.get('session_id') or session.get('session_id')
    
    if not username or not password or not captcha:
        return jsonify({
            'success': False,
            'message': 'Please fill all fields'
        })
    
    print(f"Login request data: {data}")
    print(f"Session_id from request: {data.get('session_id')}, from session: {session.get('session_id')}")
    
    # Get session ID
    if not session_id:
        print(f"Session expired: session_id not found. Session keys: {list(session.keys())}")
        return jsonify({
            'success': False,
            'message': 'Session expired. Please refresh the page and try again.'
        })
    
    print(f"Using session_id: {session_id}")
    
    # Use the same scraper instance that loaded the captcha
    if session_id not in user_sessions:
        print(f"Session not found in user_sessions. Available: {list(user_sessions.keys())}")
        return jsonify({
            'success': False,
            'message': 'Session not found. Please refresh the page and try again.'
        })
    
    scraper = user_sessions[session_id]
    result = scraper.login_and_get_results(username, password, captcha)
    
    # Add debug info if error occurred
    if not result.get('success'):
        print(f"Login failed: {result.get('message')}")
        return jsonify({'success': False, 'message': result.get('message', 'Login failed')}), 401
    
    # After successful login, immediately fetch semester results
    try:
        print("Login successful, now fetching semester results...")
        search_url = f"{BASE_URL}/StudentSearchProcess"
        params = {
            'flag': '2',
            'euno': '100'  # 100 = ALL semesters
        }
        response = scraper.session.get(
            search_url,
            params=params,
            allow_redirects=True
        )
        print(f"Semester results response - Status: {response.status_code}, URL: {response.url}")
        # Try to parse as JSON first
        try:
            json_data = response.json()
            print(f"Semester results JSON: {json_data}")
            # If error in JSON, treat as failure
            if isinstance(json_data, dict) and json_data.get('status') == 'ERROR':
                return jsonify({'success': False, 'message': json_data.get('message', 'Failed to fetch results after login.')}), 401
            # If records are present as a list, transform to dashboard structure
            if isinstance(json_data, list) and len(json_data) > 0:
                # Return raw JSON list so frontend receives all fields (including eugpa)
                return jsonify({'success': True, 'data': json_data})
        except Exception:
            json_data = None
        # Parse HTML if not JSON or no error
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(response.text, 'html.parser')
        results_data = scraper.extract_results(soup, response.text)
        # If no student_info or semesters, treat as failure
        if not results_data.get('student_info') or not results_data.get('semesters'):
            return jsonify({'success': False, 'message': 'Failed to fetch results after login.'}), 401
        return jsonify({'success': True, 'data': results_data})
    except Exception as e:
        print(f"Exception after login when fetching results: {e}")
        return jsonify({'success': False, 'message': 'Failed to fetch results after login.'}), 401

@app.route('/fetch_semester_results', methods=['POST'])
def fetch_semester_results():
    """Fetch results for selected semester using the same session"""
    data = request.json
    semester = data.get('semester', '100')
    session_id = data.get('session_id') or session.get('session_id')
    
    # Get session ID
    if not session_id:
        return jsonify({
            'success': False,
            'message': 'Session expired. Please login again.'
        })
    
    # Use the same scraper instance
    if session_id not in user_sessions:
        return jsonify({
            'success': False,
            'message': 'Session not found. Please login again.'
        })
    
    scraper = user_sessions[session_id]
    
    try:
        print(f"Fetching results for semester: {semester}")
        
        # The actual endpoint is a GET request with query parameters
        # Format: /web/StudentSearchProcess?flag=2&euno=7
        search_url = f"{BASE_URL}/StudentSearchProcess"
        params = {
            'flag': '2',
            'euno': semester
        }
        
        print(f"Fetching from: {search_url} with params: {params}")
        response = scraper.session.get(
            search_url,
            params=params,
            allow_redirects=True
        )
        
        print(f"Semester results response - Status: {response.status_code}, URL: {response.url}")
        print(f"Response preview: {response.text[:500]}")
        
        # Response should be JSON
        try:
            json_data = response.json()
            print(f"JSON data type: {type(json_data)}")
            print(f"JSON data received: {len(json_data) if isinstance(json_data, list) else 'single object'}")
            
            # Extract student info from first record
            results_data = {
                'student_info': {},
                'marks': [],
                'semesters': [],
                'raw_html': response.text,
                'json_data': json_data
            }
            
            # Handle both list and dict responses
            # If JSON is present, return it directly (preserves eugpa and other fields)
            return jsonify({
                'success': True,
                'data': json_data
            })
            
        except ValueError:
            # Not JSON response, parse HTML
            soup = BeautifulSoup(response.text, 'html.parser')
            results_data = scraper.extract_results(soup, response.text)
        
        return jsonify({
            'success': True,
            'data': results_data
        })
        
    except Exception as e:
        import traceback
        print(f"Error fetching semester results: {str(e)}")
        print(traceback.format_exc())
        return jsonify({
            'success': False,
            'message': f'Error: {str(e)}'
        })

@app.route('/debug_form')
def debug_form():
    """Debug endpoint to see form structure"""
    try:
        scraper = IPUScraper()
        response = scraper.session.get(f"{BASE_URL}/login.jsp")
        soup = BeautifulSoup(response.text, 'html.parser')
        
        form = soup.find('form')
        if form:
            form_info = {
                'action': form.get('action'),
                'method': form.get('method'),
                'inputs': []
            }
            
            for input_tag in form.find_all('input'):
                form_info['inputs'].append({
                    'name': input_tag.get('name'),
                    'type': input_tag.get('type'),
                    'value': input_tag.get('value', '')
                })
            
            return jsonify({
                'success': True,
                'form': form_info,
                'html_preview': str(form)[:500]
            })
        
        return jsonify({
            'success': False,
            'message': 'No form found',
            'html_preview': response.text[:1000]
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        })

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
