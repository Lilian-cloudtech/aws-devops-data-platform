"""
Simple Flask application — deployed via CI/CD pipeline to AWS.
Demonstrates containerised deployment with health checks and metadata endpoint.
"""

from flask import Flask, jsonify
import os
import platform
from datetime import datetime

app = Flask(__name__)

APP_VERSION = os.environ.get("APP_VERSION", "1.0.0")
ENVIRONMENT = os.environ.get("ENVIRONMENT", "dev")


@app.route("/")
def index():
    return jsonify({
        "service": "aws-devops-app",
        "version": APP_VERSION,
        "environment": ENVIRONMENT,
        "status": "running"
    })


@app.route("/health")
def health():
    """Health check endpoint — used by ALB and ECS task health checks."""
    return jsonify({
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "hostname": platform.node()
    }), 200


@app.route("/metadata")
def metadata():
    """Returns deployment metadata for observability."""
    return jsonify({
        "version": APP_VERSION,
        "environment": ENVIRONMENT,
        "python_version": platform.python_version(),
        "deployed_at": os.environ.get("DEPLOY_TIME", "unknown")
    })


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8080))
    app.run(host="0.0.0.0", port=port)
