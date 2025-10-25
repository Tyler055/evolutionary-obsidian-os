#!/bin/bash
# Automated deployment script for Evolutionary ObsidianOS
# Usage: ./deploy.sh [production|staging|development] [--force] [--skip-backup] [--dry-run]

set -euo pipefail

# Default values
ENVIRONMENT="pr