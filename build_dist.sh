#!/usr/bin/env bash
# Sxentrie Build & Distribution Script

set -e

APP_NAME="sxentrie"
VERSION=$(sed -n 's/^version = "\(.*\)"/\1/p' pyproject.toml)
DIST_DIR="dist"
ARCHIVE_NAME="${APP_NAME}-v${VERSION}.zip"
TARGET_PATH="/sdcard/Termux/Archives"

echo "── Starting Build Process for ${APP_NAME} v${VERSION} ──"

# 1. Clean workspace
echo "▸ Cleaning workspace..."
make clean

# 2. Run Tests
echo "▸ Running test suite..."
if ! make test > /dev/null 2>&1; then
    echo "✗ Tests failed. Aborting build."
    exit 1
fi
echo "✓ Tests passed."

# 3. Create distribution directory
mkdir -p "${DIST_DIR}"

# 4. Create Archive
echo "▸ Creating distribution archive..."
# Using git archive if possible to ensure only tracked files are included, 
# but falling back to zip for environments without git or for untracked changes.
if [ -d .git ]; then
    if [ -n "$(git status --porcelain)" ]; then
        echo "! Warning: uncommitted changes will NOT be included in the archive."
        echo "  Commit or stash them before building a release."
    fi
    git archive --format=zip --output="${DIST_DIR}/${ARCHIVE_NAME}" HEAD
else
    zip -r "${DIST_DIR}/${ARCHIVE_NAME}" src/ tests/ pyproject.toml Makefile LICENSE README.md -x "*/__pycache__/*" "*.pyc" ".pytest_cache/*"
fi

# 5. Export to accessible path
if [ -d "${TARGET_PATH}" ]; then
    echo "▸ Exporting to ${TARGET_PATH}..."
    cp "${DIST_DIR}/${ARCHIVE_NAME}" "${TARGET_PATH}/"
    echo "✓ Archive available at: ${TARGET_PATH}/${ARCHIVE_NAME}"
else
    echo "! Warning: Target path ${TARGET_PATH} not found. Archive remains in ${DIST_DIR}/"
fi

echo "── Build Complete ──"
