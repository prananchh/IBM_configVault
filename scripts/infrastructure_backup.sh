#!/bin/bash
# Infrastructure Configuration Backup Script
# Demonstrates Linux system administration and backup automation

set -euo pipefail

# Configuration
BACKUP_DIR="./backups"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
BACKUP_NAME="infrastructure_backup_${TIMESTAMP}"
CONFIG_DIRS=("/etc/nginx" "/etc/apache2" "/etc/postgresql")

# Create backup directory structure
mkdir -p "${BACKUP_DIR}/${BACKUP_NAME}"

# Logging function
log() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] $1"
}

log "=== Infrastructure Backup Started ==="

# Function to backup directory using tar (Linux archiving)
backup_directory() {
    local source_dir=$1
    local backup_name=$2
    
    if [ ! -d "$source_dir" ]; then
        log "WARNING: Directory does not exist: $source_dir"
        return 1
    fi
    
    log "Backing up: $source_dir"
    
    # Use tar to create compressed archive (Linux backup skill)
    tar -czf "${BACKUP_DIR}/${BACKUP_NAME}/$(basename "$source_dir").tar.gz" \
        -C "$(dirname "$source_dir")" \
        "$(basename "$source_dir")" 2>/dev/null || {
        log "ERROR: Backup failed for $source_dir"
        return 1
    }
    
    # Verify backup integrity (Linux system administration)
    if tar -tzf "${BACKUP_DIR}/${BACKUP_NAME}/$(basename "$source_dir").tar.gz" &> /dev/null; then
        log "OK: Backup verified for $source_dir"
        
        # Get backup size using du (Linux disk usage)
        size=$(du -h "${BACKUP_DIR}/${BACKUP_NAME}/$(basename "$source_dir").tar.gz" | cut -f1)
        log "  Backup size: $size"
    else
        log "ERROR: Backup verification failed for $source_dir"
        return 1
    fi
    
    return 0
}

# Backup each configuration directory
for dir in "${CONFIG_DIRS[@]}"; do
    backup_directory "$dir" "$BACKUP_NAME"
done

# Export InfraDeck database (demonstrates database backup)
log "Exporting InfraDeck database..."
if command -v sqlite3 &> /dev/null && [ -f "infradeck.db" ]; then
    sqlite3 infradeck.db ".backup ${BACKUP_DIR}/${BACKUP_NAME}/infradeck_backup.db" 2>/dev/null || \
        cp infradeck.db "${BACKUP_DIR}/${BACKUP_NAME}/infradeck_backup.db"
    log "OK: Database backed up"
fi

# Create manifest of backed up files (Linux inventory management)
log "Creating backup manifest..."
find "${BACKUP_DIR}/${BACKUP_NAME}" -type f -exec ls -lh {} \; | \
    awk '{print $9, $5, $6, $7, $8}' > "${BACKUP_DIR}/${BACKUP_NAME}/manifest.txt"

# Generate backup summary using awk (Linux text processing)
log "Generating backup summary..."
cat > "${BACKUP_DIR}/${BACKUP_NAME}/summary.txt" << EOF
Infrastructure Backup Summary
=============================
Timestamp: $(date)
Backup Name: $BACKUP_NAME

Directories Backed Up:
$(printf '%s\n' "${CONFIG_DIRS[@]}")

Backup Contents:
$(ls -lh "${BACKUP_DIR}/${BACKUP_NAME}")

Total Backup Size:
$(du -sh "${BACKUP_DIR}/${BACKUP_NAME}" | cut -f1)

Verification:
$(find "${BACKUP_DIR}/${BACKUP_NAME}" -name "*.tar.gz" -exec sh -c 'echo -n "$(basename {}): "; tar -tzf {} 2>&1 | head -1' \;)
EOF

# Display summary using cat (Linux file viewing)
log "=== Backup Summary ==="
cat "${BACKUP_DIR}/${BACKUP_NAME}/summary.txt"

# Cleanup old backups (keep last 10) using find and xargs (Linux cleanup automation)
log "Cleaning up old backups..."
find "$BACKUP_DIR" -name "infrastructure_backup_*" -type d | \
    sort -r | tail -n +11 | \
    xargs rm -rf 2>/dev/null || true

log "=== Infrastructure Backup Completed ==="
log "Backup location: ${BACKUP_DIR}/${BACKUP_NAME}"

exit 0

