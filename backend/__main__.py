import os

import uvicorn

if __name__ == "__main__":
    host = os.environ.get("MASCOT_HOST", "127.0.0.1")
    if host not in ("127.0.0.1", "::1", "localhost"):
        raise SystemExit("Mascot AI Studio only supports loopback binding")
    uvicorn.run("backend.api:create_app", factory=True, host=host,
                port=int(os.environ.get("MASCOT_PORT", "8765")), log_level="info", access_log=False)
