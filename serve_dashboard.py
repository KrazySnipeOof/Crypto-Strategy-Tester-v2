"""
Simple HTTP Server to serve the dashboard on localhost
"""

import http.server
import socketserver
import webbrowser
import os
import sys

PORT = 8000

class MyHTTPRequestHandler(http.server.SimpleHTTPRequestHandler):
    """Custom handler to serve files"""
    def end_headers(self):
        # Add CORS headers for development
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', '*')
        super().end_headers()

def main():
    """Start HTTP server and open dashboard in browser"""
    # Find dashboard file
    dashboard_file = None
    for symbol in ['BTC', 'ETH', 'SOL', 'XRP']:
        filename = f'trading_dashboard_{symbol}.html'
        if os.path.exists(filename):
            dashboard_file = filename
            break
    
    if dashboard_file is None:
        print("Error: No dashboard HTML file found!")
        print("Please run: python main.py BTC")
        sys.exit(1)
    
    # Change to script directory
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    
    # Start server
    with socketserver.TCPServer(("localhost", PORT), MyHTTPRequestHandler) as httpd:
        url = f"http://localhost:{PORT}/{dashboard_file}"
        print("=" * 60)
        print(f"Dashboard Server Started")
        print("=" * 60)
        print(f"Server running at: http://localhost:{PORT}")
        print(f"Dashboard URL: {url}")
        print("=" * 60)
        print(f"\nOpening {dashboard_file} in your browser...")
        print("Press Ctrl+C to stop the server")
        print("=" * 60)
        
        # Open browser
        try:
            webbrowser.open(url)
        except:
            print(f"\nCould not open browser automatically.")
            print(f"Please manually open: {url}")
        
        # Serve files
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\n\nServer stopped.")

if __name__ == "__main__":
    main()



