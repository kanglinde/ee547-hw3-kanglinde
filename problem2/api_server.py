import sys
import argparse
import json
from urllib.parse import urlparse, parse_qs
from http.server import HTTPServer, BaseHTTPRequestHandler
import subprocess
from datetime import datetime

def parse_arg():
    parser = argparse.ArgumentParser()
    parser.add_argument('port', nargs='?', default=8080, type=int)
    return parser.parse_args()

class MyHTTPHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        # parse url/endpoint
        parsed = urlparse(self.path)
        endpoint = [s for s in parsed.path.split('/') if s]
        query = parse_qs(parsed.query)

        # helper functions
        def not_found(): self.send_error(404, "Not Found")
        def invalid_param(): self.send_error(400, "Invalid parameter")
        def miss_param(param): self.send_error(400, f"Missing {param}")
        def exec(cmd): return json.loads(subprocess.run(cmd, capture_output=True, text=True).stdout)
        def check_date_format(date):
            if date is None: return False
            try:
                datetime.strptime(date, "%Y-%m-%dT%H:%M:%SZ")
                return True
            except ValueError:
                return False
        def recover_space(param): return param.replace("%20", " ")
        
        # check /papers
        if len(endpoint) < 2 or endpoint[0] != 'papers':
            not_found()
            return
        
        try:
            # /recent?category={category}&limit={limit}
            if endpoint[1] == 'recent':
                category = query.get('category', [None])[0]
                if category is None:
                    miss_param('category')
                    return
                limit = int(query.get('limit', [20])[0])
                category = recover_space(category)
                # query
                cmd = [sys.executable, "query_papers.py", str(endpoint[1]), str(category), "--limit", str(limit), "--table", "arxiv-papers"]
                response = exec(cmd)
                if len(response) == 0:
                    not_found()
                    return

            # /author/{author_name}
            elif endpoint[1] == 'author':
                if len(endpoint) < 3:
                    miss_param('author_name')
                    return
                author = endpoint[2]
                author = recover_space(author)
                # query
                cmd = [sys.executable, "query_papers.py", str(endpoint[1]), str(author), "--table", "arxiv-papers"]
                response = exec(cmd)
                if len(response) == 0:
                    not_found()
                    return

            # /keyword/{keyword}?limit={limit}
            elif endpoint[1] == 'keyword':
                if len(endpoint) < 3:
                    miss_param('keyword')
                    return
                keyword = endpoint[2]
                limit = int(query.get('limit', [20])[0])
                # query
                cmd = [sys.executable, "query_papers.py", str(endpoint[1]), str(keyword), "--limit", str(limit), "--table", "arxiv-papers"]
                response = exec(cmd)
                if len(response) == 0:
                    not_found()
                    return
                
            # /search?category={category}&start={date}&end={date}
            elif endpoint[1] == 'search':
                category = query.get('category', [None])[0]
                if category is None:
                    miss_param('category')
                    return
                start_date = query.get('start', [None])[0]
                if check_date_format(start_date) == False:
                    invalid_param()
                    return 
                end_date = query.get('end', [None])[0]
                if check_date_format(end_date) == False:
                    invalid_param()
                    return
                category = recover_space(category)
                # query
                cmd = [sys.executable, "query_papers.py", "daterange", str(category), str(start_date), str(end_date), "--table", "arxiv-papers"]
                response = exec(cmd)
                if len(response) == 0:
                    not_found()
                    return

            # /{arxiv_id}
            elif len(endpoint) > 1:
                arxiv_id = endpoint[1]
                # query
                cmd = [sys.executable, "query_papers.py", "get", str(endpoint[1]), "--table", "arxiv-papers"]
                response = exec(cmd)
                if len(response) == 0:
                    not_found()
                    return

            # invalid
            else:
                not_found()
                return
        except ValueError:
            # catch int() conversion error
            invalid_param()
            return
        
        # send response
        body = json.dumps(response).encode('utf-8')
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.end_headers()
        self.wfile.write(body)

def main():
    # optional [port] number
    args = parse_arg()
    print(args.port)

    # Launch server
    print(f'Starting server...\n', flush=True)
    server_address = ("", args.port)
    server = HTTPServer(server_address, MyHTTPHandler)
    server.serve_forever()

if __name__ == "__main__":
    main()