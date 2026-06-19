"""
Simple HTTP server to serve the charting frontend HTML file
"""

import http.server
import socketserver
import webbrowser
import os
import sys

PORT = 8000

class MyHTTPRequestHandler(http.server.SimpleHTTPRequestHandler):
    """Custom handler to serve files with CORS headers"""
    def end_headers(self):
        # Add CORS headers for development
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', '*')
        super().end_headers()

def main():
    """Start HTTP server and open charting tool in browser"""
    # Change to script directory
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    
    # Check if frontend file exists
    if not os.path.exists('charting_frontend.html'):
        print("Error: charting_frontend.html not found!")
        sys.exit(1)
    
    # Start server
    with socketserver.TCPServer(("localhost", PORT), MyHTTPRequestHandler) as httpd:
        url = f"http://localhost:{PORT}/charting_frontend.html"
        print("=" * 60)
        print("TradingView-Style Charting Tool")
        print("=" * 60)
        print(f"Frontend server running at: http://localhost:{PORT}")
        print(f"Charting tool URL: {url}")
        print("=" * 60)
        print("\nMake sure the backend API is running on port 8001")
        print("Start it with: python charting_backend.py")
        print("=" * 60)
        print(f"\nOpening charting tool in your browser...")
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


