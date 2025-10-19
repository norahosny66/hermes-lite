#!/bin/bash
# Safe Lambda build script with isolated venvs and reproducible packaging
set -euo pipefail

echo " Building AWS Lambda deployment packages..."

# Common Python runtime for Lambdas
PYTHON_VERSION="python3"

# Build function
build_lambda() {
    local lambda_name="$1"
    local lambda_dir="$lambda_name"
    local build_dir="build_${lambda_name}"

    echo " Building $lambda_name..."
    cd "$lambda_dir"

    # Clean previous artifacts
    rm -rf "$build_dir" "${lambda_name}.zip"

    # Create venv to isolate dependencies
    echo " Creating virtual environment..."
    $PYTHON_VERSION -m venv .venv
    source .venv/bin/activate

    mkdir -p "$build_dir"

    # Install dependencies if requirements.txt exists
    if [ -f "requirements.txt" ]; then
        echo " Installing dependencies for $lambda_name..."
        # Exclude boto3/botocore to rely on AWS preinstalled versions
        grep -v -E '^(boto3|botocore)' requirements.txt > _req.txt || true
        pip install --upgrade pip >/dev/null
        pip install -r _req.txt -t "$build_dir" --no-cache-dir --quiet
        rm _req.txt
    fi

    # Copy Lambda source
    cp main.py "$build_dir/"

    # Package into ZIP
    echo " Creating ZIP package..."
    (cd "$build_dir" && zip -r9 "../${lambda_name}.zip" . >/dev/null)

    # Deactivate and clean
    deactivate
    rm -rf "$build_dir" .venv

    echo " Built ${lambda_name}.zip"
    cd ..
}

# Build both functions
build_lambda "agent_runner"
build_lambda "canary_action"

echo ""
echo " All Lambda packages built successfully!"
ls -lh agent_runner/agent_runner.zip canary_action/canary_action.zip
