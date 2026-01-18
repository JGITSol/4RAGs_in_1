import subprocess
import os
import time
import sys
import signal
import http.server
import socketserver
import threading

# Configuration
SERVERS = [
    {"name": "RLM (Professional)", "path": "newe/local_dev_rlm_server.py", "port": 8000},
    {"name": "RAG Solution 1", "path": "olde/rag1_server.py", "port": 8001},
    {"name": "RAG Solution 2", "path": "olde/rag2_server.py", "port": 8002},
    {"name": "RAG Solution 3", "path": "olde/rag3_server.py", "port": 8003},
]

PROCESSES = []

def start_backend(server):
    print(f"[*] Starting {server['name']} on port {server['port']}...")
    try:
        # Use sys.executable to ensure we use the same python environment
        process = subprocess.Popen(
            [sys.executable, server['path']],
            env=os.environ.copy()
        )
        PROCESSES.append(process)
        return process
    except Exception as e:
        print(f"[!] Failed to start {server['name']}: {e}")
        return None

def start_frontend(port=8080):
    print(f"[*] Serving Frontend Hub on http://localhost:{port}...")
    handler = http.server.SimpleHTTPRequestHandler
    
    # Run in a separate thread because socketserver.serve_forever is blocking
    def run_server():
        with socketserver.TCPServer(("", port), handler) as httpd:
            httpd.serve_forever()
            
    thread = threading.Thread(target=run_server, daemon=True)
    thread.start()
    return thread

def cleanup(sig, frame):
    print("\n[!] Shutting down all servers...")
    for p in PROCESSES:
        p.terminate()
    sys.exit(0)

if __name__ == "__main__":
    signal.signal(signal.SIGINT, cleanup)
    
    print("="*60)
    print(" RAG SOLUTIONS HUB - UNIFIED STARTER ")
    print("="*60)

    # Start backends
    for s in SERVERS:
        if os.path.exists(s['path']):
            start_backend(s)
        else:
            print(f"[?] File not found: {s['path']}")

    # Start frontend server
    start_frontend(8080)

    print("\n[✓] All systems operational!")
    print("[-] View Dashboard: http://localhost:8080")
    print("[-] Press Ctrl+C to stop all servers.")
    
    # Keep main thread alive
    while True:
        time.sleep(1)
