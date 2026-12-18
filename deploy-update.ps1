# Script to force update Lambda deployment

# Clean build artifacts
Write-Host "Cleaning build artifacts..."
if (Test-Path -Path ".aws-sam") { Remove-Item -Recurse -Force ".aws-sam" }
if (Test-Path -Path "build") { Remove-Item -Recurse -Force "build" }

# Warn (without stopping: a deploy may be the fix) when a model in use is about to be retired.
python check_model_retirement.py
if ($LASTEXITCODE -ne 0) { Write-Warning "Model retirement check did not pass (a model in use is retiring soon, or the check could not run); see above." }

# Build the application
Write-Host "Building the application..."
sam build
# Stop if the build failed. Otherwise sam deploy falls back to uploading the bare source folder
# (CodeUri: .) without any of the libraries in requirements.txt, and every character fails with
# "No module named 'openai'".
if ($LASTEXITCODE -ne 0) { throw "sam build failed; not deploying" }
if (-not (Test-Path ".aws-sam/build/MySimpleLambda/openai")) { throw "build is missing its libraries; not deploying" }

# Deploy with force-upload flag to ensure code changes are pushed
Write-Host "Deploying with force-upload..."
sam deploy --force-upload --no-fail-on-empty-changeset

Write-Host "Deployment completed"
